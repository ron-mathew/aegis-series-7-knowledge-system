"""Build the authoritative SQLite knowledge base and complementary FAISS index."""

from __future__ import annotations

import hashlib
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import DB_PATH, FAISS_INDEX_PATH, FAISS_META_PATH, PROCESSED_DIR, RAW_DATASET_DIR
from ingestion.document_router import ingest_directory
from knowledge.entity_resolver import EntityResolver
from knowledge.fact_extractor import extract_facts_from_documents
from knowledge.relationship_extractor import extract_relationships_from_documents
from knowledge.schemas import DocumentRecord, UnifiedDocument
from storage.database import db_session, init_db
from storage.repositories import KnowledgeRepository
from storage.vector_store import FaissVectorStore

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger(__name__)


def _build_chunks(docs: list[UnifiedDocument]) -> list[dict]:
    """Create provenance-preserving text chunks from blocks and tables for FAISS."""
    chunks: list[dict] = []
    for doc in docs:
        # Group blocks into ~500 char chunks per page/section
        buf: list[str] = []
        cur_loc = ""
        idx = 0
        for b in doc.blocks:
            loc = f"Page {b.page_number}" if b.page_number else (f"Slide {b.slide_number}" if b.slide_number else (b.section or "Body"))
            if b.section and b.page_number:
                loc = f"Page {b.page_number}, {b.section}"
            if buf and (sum(len(x) for x in buf) + len(b.text) > 550 or loc != cur_loc):
                text = "\n".join(buf).strip()
                if text:
                    cid = f"chk_{hashlib.md5(f'{doc.document_id}_{idx}_{cur_loc}'.encode()).hexdigest()[:12]}"
                    chunks.append(
                        {
                            "chunk_id": cid,
                            "document_id": doc.document_id,
                            "filename": doc.filename,
                            "document_number": doc.document_number,
                            "revision": doc.revision,
                            "trust_level": doc.trust_level,
                            "chunk_index": idx,
                            "source_location": cur_loc or "Body",
                            "text": text,
                            "extraction_method": doc.extraction_method,
                        }
                    )
                    idx += 1
                buf = []
            cur_loc = loc
            buf.append(b.text)

        if buf:
            text = "\n".join(buf).strip()
            if text:
                cid = f"chk_{hashlib.md5(f'{doc.document_id}_{idx}_{cur_loc}'.encode()).hexdigest()[:12]}"
                chunks.append(
                    {
                        "chunk_id": cid,
                        "document_id": doc.document_id,
                        "filename": doc.filename,
                        "document_number": doc.document_number,
                        "revision": doc.revision,
                        "trust_level": doc.trust_level,
                        "chunk_index": idx,
                        "source_location": cur_loc or "Body",
                        "text": text,
                        "extraction_method": doc.extraction_method,
                    }
                )
                idx += 1

        for t_idx, tbl in enumerate(doc.tables):
            loc = tbl.table_name or f"Table {t_idx + 1}"
            if tbl.page_number:
                loc = f"Page {tbl.page_number}, {loc}"
            lines = [" | ".join(tbl.headers)]
            for r in tbl.rows:
                lines.append(" | ".join(r))
            text = "\n".join(lines).strip()
            cid = f"chk_{hashlib.md5(f'{doc.document_id}_tbl_{t_idx}'.encode()).hexdigest()[:12]}"
            chunks.append(
                {
                    "chunk_id": cid,
                    "document_id": doc.document_id,
                    "filename": doc.filename,
                    "document_number": doc.document_number,
                    "revision": doc.revision,
                    "trust_level": doc.trust_level,
                    "chunk_index": idx,
                    "source_location": loc,
                    "text": text,
                    "extraction_method": doc.extraction_method,
                }
            )
            idx += 1
    return chunks


def build_all(reingest: bool = False, reset_db: bool = True) -> dict:
    if reingest or not list(PROCESSED_DIR.glob("*.json")):
        docs = ingest_directory(RAW_DATASET_DIR, PROCESSED_DIR)
    else:
        docs = [
            UnifiedDocument.model_validate_json(p.read_text(encoding="utf-8"))
            for p in sorted(PROCESSED_DIR.glob("*.json"))
        ]

    init_db(DB_PATH, reset=reset_db)

    resolver = EntityResolver()
    resolver.build_from_documents(docs)

    facts, fact_evidences, revisions = extract_facts_from_documents(docs)
    relationships, rel_evidences = extract_relationships_from_documents(docs, resolver)
    chunks = _build_chunks(docs)

    with db_session(DB_PATH) as conn:
        repo = KnowledgeRepository(conn)
        for d in docs:
            repo.upsert_document(
                DocumentRecord(
                    document_id=d.document_id,
                    filename=d.filename,
                    document_type=d.document_type,
                    document_number=d.document_number,
                    revision=d.revision,
                    publication_date=d.publication_date,
                    effective_date=d.effective_date,
                    trust_level=d.trust_level,
                    file_hash=d.file_hash,
                    extraction_method=d.extraction_method,
                    extraction_status=d.extraction_status,
                    metadata=d.metadata,
                )
            )
        for ent in resolver.entities.values():
            repo.upsert_entity(ent)
        for al in resolver.aliases.values():
            repo.upsert_alias(al)
        for rev in revisions:
            repo.upsert_revision_entry(**rev)
        for f in facts:
            repo.upsert_fact(f)
        for r in relationships:
            repo.upsert_relationship(r)
        for ev in fact_evidences + rel_evidences:
            repo.upsert_evidence(ev)
        for ch in chunks:
            repo.upsert_chunk(
                chunk_id=ch["chunk_id"],
                document_id=ch["document_id"],
                chunk_index=ch["chunk_index"],
                source_location=ch["source_location"],
                text=ch["text"],
                trust_level=ch["trust_level"],
                revision=ch["revision"],
            )
        stats = repo.get_stats()

    vs = FaissVectorStore(FAISS_INDEX_PATH, FAISS_META_PATH)
    vs.build_and_save(chunks)
    logger.info("Knowledge base built successfully: %s", stats)
    return stats


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Rebuild the Aegis SQLite and semantic indexes")
    parser.add_argument("--reingest", action="store_true", help="Extract from AEGIS_DATASET_DIR instead of processed JSON")
    parser.add_argument("--keep-db", action="store_true", help="Upsert into the existing DB instead of resetting it")
    args = parser.parse_args()
    stats = build_all(reingest=args.reingest, reset_db=not args.keep_db)
    print("\nKnowledge Base Build Summary:")
    for k, v in stats.items():
        print(f"  {k}: {v}")
