"""HTML document extractor using BeautifulSoup."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from bs4 import BeautifulSoup

from knowledge.schemas import ExtractedBlock, ExtractedTable, UnifiedDocument


def extract_html(file_path: Path, meta: dict[str, Any]) -> UnifiedDocument:
    raw_html = file_path.read_text(encoding="utf-8", errors="replace")
    soup = BeautifulSoup(raw_html, "html.parser")

    blocks: list[ExtractedBlock] = []
    tables: list[ExtractedTable] = []
    current_section = "Header"
    b_idx = 0

    for elem in soup.find_all(["h1", "h2", "h3", "p", "li", "div"]):
        # Avoid duplicating nested div/p text
        if elem.name == "div" and elem.find(["p", "ul", "ol", "table"]):
            continue
        txt = " ".join(elem.get_text(" ", strip=True).split())
        if not txt:
            continue
        if elem.name in ("h1", "h2", "h3"):
            current_section = txt
            btype = "heading"
        elif "warn" in (elem.get("class") or []):
            btype = "warning"
        elif "banner" in (elem.get("class") or []) or "meta" in (elem.get("class") or []):
            btype = "note"
        else:
            btype = "paragraph"

        blocks.append(
            ExtractedBlock(
                block_id=f"{meta['document_id']}_b{b_idx}",
                block_type=btype,
                text=txt,
                section=current_section,
                confidence=1.0,
            )
        )
        b_idx += 1

    for t_idx, tbl in enumerate(soup.find_all("table")):
        rows = []
        for tr in tbl.find_all("tr"):
            cells = [" ".join(c.get_text(" ", strip=True).split()) for c in tr.find_all(["th", "td"])]
            if any(cells):
                rows.append(cells)
        if len(rows) >= 2:
            tables.append(
                ExtractedTable(
                    table_id=f"{meta['document_id']}_t{t_idx}",
                    table_name=f"HTML Table {t_idx + 1}",
                    headers=rows[0],
                    rows=rows[1:],
                    confidence=1.0,
                )
            )

    return UnifiedDocument(
        document_id=meta["document_id"],
        filename=file_path.name,
        relative_path=meta["relative_path"],
        file_format="html",
        document_type=meta["document_type"],
        document_number=meta.get("document_number"),
        revision=meta.get("revision"),
        publication_date=meta.get("publication_date"),
        effective_date=meta.get("effective_date"),
        trust_level=meta["trust_level"],
        file_hash=meta["file_hash"],
        extraction_method="beautifulsoup4",
        extraction_status="success",
        blocks=blocks,
        tables=tables,
        metadata=meta.get("extra_metadata", {}),
    )
