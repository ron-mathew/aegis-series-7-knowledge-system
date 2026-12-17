"""Excel (.xlsx) extractor using openpyxl."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import openpyxl

from knowledge.schemas import ExtractedBlock, ExtractedTable, UnifiedDocument


def extract_excel(file_path: Path, meta: dict[str, Any]) -> UnifiedDocument:
    wb = openpyxl.load_workbook(str(file_path), data_only=True)
    tables: list[ExtractedTable] = []
    blocks: list[ExtractedBlock] = []

    for s_idx, sheet_name in enumerate(wb.sheetnames):
        ws = wb[sheet_name]
        rows: list[list[str]] = []
        for r in range(1, ws.max_row + 1):
            row_vals = [
                str(ws.cell(r, c).value).strip() if ws.cell(r, c).value is not None else ""
                for c in range(1, ws.max_column + 1)
            ]
            if any(row_vals):
                rows.append(row_vals)
        if len(rows) >= 2:
            headers = rows[0]
            data_rows = rows[1:]
            tables.append(
                ExtractedTable(
                    table_id=f"{meta['document_id']}_s{s_idx}",
                    table_name=sheet_name,
                    sheet_name=sheet_name,
                    headers=headers,
                    rows=data_rows,
                    confidence=1.0,
                )
            )
            for r_idx, row in enumerate(data_rows, start=2):
                kv_text = "; ".join(f"{h}: {v}" for h, v in zip(headers, row) if v)
                blocks.append(
                    ExtractedBlock(
                        block_id=f"{meta['document_id']}_s{s_idx}_r{r_idx}",
                        block_type="table_row",
                        text=kv_text,
                        section=f"Sheet '{sheet_name}' Row {r_idx}",
                        confidence=1.0,
                    )
                )

    return UnifiedDocument(
        document_id=meta["document_id"],
        filename=file_path.name,
        relative_path=meta["relative_path"],
        file_format="xlsx",
        document_type=meta["document_type"],
        document_number=meta.get("document_number"),
        revision=meta.get("revision"),
        publication_date=meta.get("publication_date"),
        effective_date=meta.get("effective_date"),
        trust_level=meta["trust_level"],
        file_hash=meta["file_hash"],
        extraction_method="openpyxl",
        extraction_status="success",
        blocks=blocks,
        tables=tables,
        metadata=meta.get("extra_metadata", {}),
    )
