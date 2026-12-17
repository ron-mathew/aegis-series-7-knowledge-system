"""Repository layer for structured knowledge CRUD and queries in SQLite."""

from __future__ import annotations

import json
import sqlite3
from typing import Any, Optional

from knowledge.schemas import (
    AliasRecord,
    DocumentRecord,
    EntityRecord,
    EvidenceRecord,
    FactRecord,
    RelationshipRecord,
)


class KnowledgeRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    # --- Upserts (idempotent) ---
    def upsert_document(self, doc: DocumentRecord) -> None:
        self.conn.execute(
            """
            INSERT INTO documents (
                document_id, filename, document_type, document_number, revision,
                publication_date, effective_date, trust_level, file_hash,
                extraction_method, extraction_status, metadata_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(document_id) DO UPDATE SET
                filename=excluded.filename,
                document_type=excluded.document_type,
                document_number=excluded.document_number,
                revision=excluded.revision,
                publication_date=excluded.publication_date,
                effective_date=excluded.effective_date,
                trust_level=excluded.trust_level,
                file_hash=excluded.file_hash,
                extraction_method=excluded.extraction_method,
                extraction_status=excluded.extraction_status,
                metadata_json=excluded.metadata_json
            """,
            (
                doc.document_id,
                doc.filename,
                doc.document_type,
                doc.document_number,
                doc.revision,
                doc.publication_date,
                doc.effective_date,
                doc.trust_level,
                doc.file_hash,
                doc.extraction_method,
                doc.extraction_status,
                json.dumps(doc.metadata),
            ),
        )

    def upsert_entity(self, entity: EntityRecord) -> None:
        self.conn.execute(
            """
            INSERT INTO entities (
                entity_id, canonical_name, entity_type, description, location,
                lifecycle_status, metadata_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(entity_id) DO UPDATE SET
                canonical_name=excluded.canonical_name,
                entity_type=excluded.entity_type,
                description=COALESCE(excluded.description, entities.description),
                location=COALESCE(excluded.location, entities.location),
                lifecycle_status=excluded.lifecycle_status,
                metadata_json=excluded.metadata_json
            """,
            (
                entity.entity_id,
                entity.canonical_name,
                entity.entity_type,
                entity.description,
                entity.location,
                entity.lifecycle_status,
                json.dumps(entity.metadata),
            ),
        )

    def upsert_alias(self, alias: AliasRecord) -> None:
        self.conn.execute(
            """
            INSERT INTO aliases (
                alias_id, entity_id, original_identifier, normalized_identifier,
                resolution_method, resolution_confidence, supporting_evidence
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(alias_id) DO UPDATE SET
                entity_id=excluded.entity_id,
                original_identifier=excluded.original_identifier,
                normalized_identifier=excluded.normalized_identifier,
                resolution_method=excluded.resolution_method,
                resolution_confidence=excluded.resolution_confidence,
                supporting_evidence=excluded.supporting_evidence
            """,
            (
                alias.alias_id,
                alias.entity_id,
                alias.original_identifier,
                alias.normalized_identifier,
                alias.resolution_method,
                alias.resolution_confidence,
                alias.supporting_evidence,
            ),
        )

    def insert_unresolved_alias(
        self,
        unresolved_id: str,
        original_identifier: str,
        normalized_identifier: str,
        candidate_entity_ids: list[str],
        source_document_id: str,
        source_location: str,
        reason: str,
    ) -> None:
        self.conn.execute(
            """
            INSERT OR REPLACE INTO unresolved_aliases (
                unresolved_id, original_identifier, normalized_identifier,
                candidate_entity_ids_json, source_document_id, source_location, reason
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                unresolved_id,
                original_identifier,
                normalized_identifier,
                json.dumps(candidate_entity_ids),
                source_document_id,
                source_location,
                reason,
            ),
        )

    def upsert_fact(self, fact: FactRecord) -> None:
        self.conn.execute(
            """
            INSERT INTO facts (
                fact_id, subject_entity_id, predicate, object_value, value_type,
                unit, valid_from, valid_to, applicable_revision, firmware_scope,
                source_document_id, source_location, extraction_method,
                extraction_confidence, verification_status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(fact_id) DO UPDATE SET
                object_value=excluded.object_value,
                applicable_revision=excluded.applicable_revision,
                firmware_scope=excluded.firmware_scope,
                verification_status=excluded.verification_status
            """,
            (
                fact.fact_id,
                fact.subject_entity_id,
                fact.predicate,
                fact.object_value,
                fact.value_type,
                fact.unit,
                fact.valid_from,
                fact.valid_to,
                fact.applicable_revision,
                fact.firmware_scope,
                fact.source_document_id,
                fact.source_location,
                fact.extraction_method,
                fact.extraction_confidence,
                fact.verification_status,
            ),
        )

    def upsert_relationship(self, rel: RelationshipRecord) -> None:
        self.conn.execute(
            """
            INSERT INTO relationships (
                relationship_id, source_entity_id, relationship_type, target_entity_id,
                source_document_id, source_location, confidence, metadata_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(relationship_id) DO UPDATE SET
                confidence=excluded.confidence,
                metadata_json=excluded.metadata_json
            """,
            (
                rel.relationship_id,
                rel.source_entity_id,
                rel.relationship_type,
                rel.target_entity_id,
                rel.source_document_id,
                rel.source_location,
                rel.confidence,
                json.dumps(rel.metadata),
            ),
        )

    def upsert_evidence(self, ev: EvidenceRecord) -> None:
        self.conn.execute(
            """
            INSERT INTO evidence (
                evidence_id, fact_id, relationship_id, document_id,
                page_number, section, table_name, row_number, column_name,
                slide_number, bounding_box_json, raw_text, extraction_method,
                verification_status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(evidence_id) DO UPDATE SET
                raw_text=excluded.raw_text,
                verification_status=excluded.verification_status
            """,
            (
                ev.evidence_id,
                ev.fact_id,
                ev.relationship_id,
                ev.document_id,
                ev.page_number,
                ev.section,
                ev.table_name,
                ev.row_number,
                ev.column_name,
                ev.slide_number,
                json.dumps(ev.bounding_box) if ev.bounding_box is not None else None,
                ev.raw_text,
                ev.extraction_method,
                ev.verification_status,
            ),
        )

    def upsert_revision_entry(
        self,
        revision_id: str,
        software_revision: str,
        release_date: Optional[str],
        summary_of_changes: str,
        related_documents: Optional[str],
        status: str,
        source_document_id: str,
    ) -> None:
        self.conn.execute(
            """
            INSERT OR REPLACE INTO revision_timeline (
                revision_id, software_revision, release_date, summary_of_changes,
                related_documents, status, source_document_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                revision_id,
                software_revision,
                release_date,
                summary_of_changes,
                related_documents,
                status,
                source_document_id,
            ),
        )

    def upsert_chunk(
        self,
        chunk_id: str,
        document_id: str,
        chunk_index: int,
        source_location: str,
        text: str,
        trust_level: str,
        revision: Optional[str],
        metadata: dict[str, Any] | None = None,
    ) -> None:
        self.conn.execute(
            """
            INSERT OR REPLACE INTO document_chunks (
                chunk_id, document_id, chunk_index, source_location, text,
                trust_level, revision, metadata_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                chunk_id,
                document_id,
                chunk_index,
                source_location,
                text,
                trust_level,
                revision,
                json.dumps(metadata or {}),
            ),
        )

    # --- Read Queries ---
    def list_documents(self) -> list[dict[str, Any]]:
        rows = self.conn.execute("SELECT * FROM documents ORDER BY filename").fetchall()
        return [dict(r) for r in rows]

    def list_entities(self) -> list[dict[str, Any]]:
        rows = self.conn.execute("SELECT * FROM entities ORDER BY entity_id").fetchall()
        return [dict(r) for r in rows]

    def list_aliases(self) -> list[dict[str, Any]]:
        rows = self.conn.execute("SELECT * FROM aliases ORDER BY entity_id, original_identifier").fetchall()
        return [dict(r) for r in rows]

    def list_unresolved_aliases(self) -> list[dict[str, Any]]:
        rows = self.conn.execute("SELECT * FROM unresolved_aliases").fetchall()
        return [dict(r) for r in rows]

    def list_revisions(self) -> list[dict[str, Any]]:
        rows = self.conn.execute("SELECT * FROM revision_timeline ORDER BY revision_id").fetchall()
        return [dict(r) for r in rows]

    def get_facts_for_entity(self, entity_id: str) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            """
            SELECT f.*, d.filename, d.document_number, d.revision AS doc_revision, d.trust_level,
                   e.raw_text AS evidence_text
            FROM facts f
            JOIN documents d ON f.source_document_id = d.document_id
            LEFT JOIN evidence e ON e.fact_id = f.fact_id
            WHERE f.subject_entity_id = ?
            ORDER BY f.predicate, d.trust_level
            """,
            (entity_id,),
        ).fetchall()
        return [dict(r) for r in rows]

    def get_all_facts(self) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            """
            SELECT f.*, d.filename, d.document_number, d.revision AS doc_revision, d.trust_level,
                   e.raw_text AS evidence_text
            FROM facts f
            JOIN documents d ON f.source_document_id = d.document_id
            LEFT JOIN evidence e ON e.fact_id = f.fact_id
            ORDER BY f.subject_entity_id, f.predicate
            """
        ).fetchall()
        return [dict(r) for r in rows]

    def get_relationships_for_entity(self, entity_id: str) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            """
            SELECT r.*, d.filename, d.document_number, d.revision AS doc_revision, d.trust_level,
                   (SELECT e.raw_text FROM evidence e WHERE e.relationship_id = r.relationship_id
                    ORDER BY e.evidence_id LIMIT 1) AS evidence_text,
                   se.canonical_name AS source_name, te.canonical_name AS target_name
            FROM relationships r
            JOIN documents d ON r.source_document_id = d.document_id
            JOIN entities se ON r.source_entity_id = se.entity_id
            JOIN entities te ON r.target_entity_id = te.entity_id
            WHERE r.source_entity_id = ? OR r.target_entity_id = ?
            """,
            (entity_id, entity_id),
        ).fetchall()
        return [dict(r) for r in rows]

    def get_all_relationships(self) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            """
            SELECT r.*, d.filename, d.document_number, d.revision AS doc_revision, d.trust_level,
                   (SELECT e.raw_text FROM evidence e WHERE e.relationship_id = r.relationship_id
                    ORDER BY e.evidence_id LIMIT 1) AS evidence_text,
                   se.canonical_name AS source_name, te.canonical_name AS target_name
            FROM relationships r
            JOIN documents d ON r.source_document_id = d.document_id
            JOIN entities se ON r.source_entity_id = se.entity_id
            JOIN entities te ON r.target_entity_id = te.entity_id
            """
        ).fetchall()
        return [dict(r) for r in rows]

    def get_stats(self) -> dict[str, Any]:
        def count(table: str) -> int:
            return int(self.conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])

        docs = self.list_documents()
        return {
            "total_documents": len(docs),
            "successful_extractions": sum(1 for d in docs if d["extraction_status"] == "success"),
            "partial_extractions": sum(1 for d in docs if d["extraction_status"] == "partial"),
            "failed_extractions": sum(1 for d in docs if d["extraction_status"] == "failed"),
            "total_entities": count("entities"),
            "total_aliases": count("aliases"),
            "unresolved_aliases": count("unresolved_aliases"),
            "total_facts": count("facts"),
            "total_relationships": count("relationships"),
            "total_evidence": count("evidence"),
            "total_chunks": count("document_chunks"),
        }
