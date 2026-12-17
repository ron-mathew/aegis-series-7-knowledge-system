"""Word (.docx) extractor using python-docx."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import docx

from knowledge.schemas import ExtractedBlock, ExtractedTable, UnifiedDocument


def extract_docx(file_path: Path, meta: dict[str, Any]) -> UnifiedDocument:
    doc = docx.Document(str(file_path))
    blocks: list[ExtractedBlock] = []
    tables: list[ExtractedTable] = []
    current_section = "Body"

    for p_idx, para in enumerate(doc.paragraphs):
        txt = para.text.strip()
        if not txt:
            continue
        style_name = para.style.name if para.style else ""
        btype = "heading" if "Heading" in style_name or "Title" in style_name else "paragraph"
        if btype == "heading":
            current_section = txt
        blocks.append(
            ExtractedBlock(
                block_id=f"{meta['document_id']}_p{p_idx}",
                block_type=btype,
                text=txt,
                section=current_section,
                confidence=1.0,
            )
        )

    for t_idx, tbl in enumerate(doc.tables):
        rows = []
        for row in tbl.rows:
            cells = [" ".join(c.text.strip().split()) for c in row.cells]
            if any(cells):
                rows.append(cells)
        if len(rows) >= 2:
            tables.append(
                ExtractedTable(
                    table_id=f"{meta['document_id']}_t{t_idx}",
                    table_name=f"DOCX Table {t_idx + 1}",
                    headers=rows[0],
                    rows=rows[1:],
                    confidence=1.0,
                )
            )

    return UnifiedDocument(
        document_id=meta["document_id"],
        filename=file_path.name,
        relative_path=meta["relative_path"],
        file_format="docx",
        document_type=meta["document_type"],
        document_number=meta.get("document_number"),
        revision=meta.get("revision"),
        publication_date=meta.get("publication_date"),
        effective_date=meta.get("effective_date"),
        trust_level=meta["trust_level"],
        file_hash=meta["file_hash"],
        extraction_method="python-docx",
        extraction_status="success",
        blocks=blocks,
        tables=tables,
        metadata=meta.get("extra_metadata", {}),
    )
