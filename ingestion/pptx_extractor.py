"""PowerPoint (.pptx) extractor using python-pptx."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pptx

from knowledge.schemas import ExtractedBlock, ExtractedTable, UnifiedDocument


def extract_pptx(file_path: Path, meta: dict[str, Any]) -> UnifiedDocument:
    prs = pptx.Presentation(str(file_path))
    blocks: list[ExtractedBlock] = []
    tables: list[ExtractedTable] = []

    for s_idx, slide in enumerate(prs.slides, start=1):
        for sh_idx, shape in enumerate(slide.shapes):
            if shape.has_text_frame:
                txt = shape.text_frame.text.strip()
                if txt:
                    blocks.append(
                        ExtractedBlock(
                            block_id=f"{meta['document_id']}_sl{s_idx}_sh{sh_idx}",
                            block_type="slide_text",
                            text=txt,
                            slide_number=s_idx,
                            section=f"Slide {s_idx}",
                            confidence=1.0,
                        )
                    )
            if shape.has_table:
                rows = []
                for row in shape.table.rows:
                    cells = [" ".join(c.text.strip().split()) for c in row.cells]
                    if any(cells):
                        rows.append(cells)
                if len(rows) >= 2:
                    tables.append(
                        ExtractedTable(
                            table_id=f"{meta['document_id']}_sl{s_idx}_t{sh_idx}",
                            table_name=f"Slide {s_idx} Table",
                            slide_number=s_idx,
                            headers=rows[0],
                            rows=rows[1:],
                            confidence=1.0,
                        )
                    )

    return UnifiedDocument(
        document_id=meta["document_id"],
        filename=file_path.name,
        relative_path=meta["relative_path"],
        file_format="pptx",
        document_type=meta["document_type"],
        document_number=meta.get("document_number"),
        revision=meta.get("revision"),
        publication_date=meta.get("publication_date"),
        effective_date=meta.get("effective_date"),
        trust_level=meta["trust_level"],
        file_hash=meta["file_hash"],
        extraction_method="python-pptx",
        extraction_status="success",
        blocks=blocks,
        tables=tables,
        metadata=meta.get("extra_metadata", {}),
    )
