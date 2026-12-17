"""Born-digital PDF and vector diagram extractor using PyMuPDF + pdfplumber."""

from __future__ import annotations

import logging
import math
from pathlib import Path
from typing import Any

import fitz
import pdfplumber

from knowledge.schemas import (
    DiagramEdge,
    ExtractedBlock,
    ExtractedTable,
    UnifiedDocument,
)

logger = logging.getLogger(__name__)


def _dist(p1: tuple[float, float], p2: tuple[float, float]) -> float:
    return math.hypot(p1[0] - p2[0], p1[1] - p2[1])


def _point_to_box_dist(pt: tuple[float, float], box: tuple[float, float, float, float]) -> float:
    x, y = pt
    x0, y0, x1, y1 = box
    dx = max(x0 - x, 0.0, x - x1)
    dy = max(y0 - y, 0.0, y - y1)
    return math.hypot(dx, dy)


def _extract_vector_diagram_edges(page: fitz.Page) -> list[DiagramEdge]:
    """Recover topology from vector lines/rectangles and nearby text labels in schematic PDFs."""
    drawings = page.get_drawings()
    text_dict = page.get_text("dict")

    # Identify rounded/rectangular node boxes and their contained text
    node_boxes: list[tuple[tuple[float, float, float, float], str]] = []
    text_spans: list[tuple[tuple[float, float, float, float], str]] = []

    for block in text_dict.get("blocks", []):
        if block.get("type") != 0:
            continue
        bbox = tuple(block["bbox"])
        lines = []
        for line in block.get("lines", []):
            line_txt = "".join(span.get("text", "") for span in line.get("spans", [])).strip()
            if line_txt:
                lines.append(line_txt)
        if lines:
            text_spans.append((bbox, " ".join(lines)))

    # Collect filled/stroked boxes (width > 40, height > 20)
    candidate_rects: list[tuple[float, float, float, float]] = []
    line_segments: list[tuple[tuple[float, float], tuple[float, float], str]] = []

    for d in drawings:
        rect = d.get("rect")
        color = d.get("color")
        hex_color = None
        if color and len(color) >= 3:
            r, g, b = [int(max(0, min(255, c * 255))) for c in color[:3]]
            hex_color = f"#{r:02x}{g:02x}{b:02x}"

        items = d.get("items", [])
        if rect and rect.width > 50 and rect.height > 20 and len(items) >= 3:
            candidate_rects.append((rect.x0, rect.y0, rect.x1, rect.y1))
        else:
            for item in items:
                if item[0] == "l":
                    p1, p2 = item[1], item[2]
                    if _dist((p1.x, p1.y), (p2.x, p2.y)) > 10:
                        line_segments.append(((p1.x, p1.y), (p2.x, p2.y), hex_color or "#000000"))

    # Deduplicate overlapping rects
    unique_rects: list[tuple[float, float, float, float]] = []
    for r in candidate_rects:
        if not any(
            abs(r[0] - u[0]) < 5 and abs(r[1] - u[1]) < 5 and abs(r[2] - u[2]) < 5 and abs(r[3] - u[3]) < 5
            for u in unique_rects
        ):
            unique_rects.append(r)

    for r in unique_rects:
        labels = [
            txt
            for tb, txt in text_spans
            if tb[0] >= r[0] - 5 and tb[1] >= r[1] - 5 and tb[2] <= r[2] + 5 and tb[3] <= r[3] + 5
        ]
        if labels:
            node_boxes.append((r, " ".join(labels)))

    edges: list[DiagramEdge] = []
    seen_pairs: set[tuple[str, str, str]] = set()
    for p1, p2, hex_color in line_segments:
        # Find nearest node boxes to p1 and p2 within 25pt
        best1 = min(node_boxes, key=lambda nb: _point_to_box_dist(p1, nb[0]), default=None)
        best2 = min(node_boxes, key=lambda nb: _point_to_box_dist(p2, nb[0]), default=None)
        if best1 and best2:
            d1 = _point_to_box_dist(p1, best1[0])
            d2 = _point_to_box_dist(p2, best2[0])
            if d1 < 25.0 and d2 < 25.0 and best1[1] != best2[1]:
                # Classify edge type by color (hydraulic schematic uses purple/grey/tan)
                edge_type = "CONNECTED_TO"
                if hex_color.lower() in {"#7b2cbf", "#6a1b9a", "#7e2f8e", "#800080", "#6f42c1"} or (
                    hex_color.startswith("#") and int(hex_color[1:3], 16) > 80 and int(hex_color[5:7], 16) > 80 and int(hex_color[3:5], 16) < 80
                ):
                    edge_type = "CONTROL_SIGNAL"
                pair = tuple(sorted([best1[1], best2[1]])) + (edge_type,)
                if pair not in seen_pairs:
                    seen_pairs.add(pair)
                    edges.append(
                        DiagramEdge(
                            source_label=best1[1],
                            target_label=best2[1],
                            edge_type=edge_type,
                            color_hex=hex_color,
                            confidence=0.9,
                            needs_manual_verification=False,
                        )
                    )
    return edges


def extract_born_digital_pdf(
    file_path: Path,
    meta: dict[str, Any],
) -> UnifiedDocument:
    """Extract text blocks, tables, and vector diagram edges from a born-digital PDF."""
    blocks: list[ExtractedBlock] = []
    tables: list[ExtractedTable] = []
    diagram_edges: list[DiagramEdge] = []
    warnings: list[str] = []

    is_diagram = meta.get("document_type", "").lower().endswith("diagram") or "diagram" in file_path.stem.lower()

    with fitz.open(str(file_path)) as doc:
        for page_idx, page in enumerate(doc, start=1):
            text_dict = page.get_text("dict")
            for b_idx, block in enumerate(text_dict.get("blocks", [])):
                if block.get("type") != 0:
                    continue
                lines = []
                for line in block.get("lines", []):
                    line_txt = "".join(span.get("text", "") for span in line.get("spans", [])).strip()
                    if line_txt:
                        lines.append(line_txt)
                txt = "\n".join(lines).strip()
                if not txt:
                    continue
                btype = "diagram_label" if is_diagram else "paragraph"
                if "WARNING" in txt.upper() or "DO NOT RESET" in txt.upper():
                    btype = "warning"
                blocks.append(
                    ExtractedBlock(
                        block_id=f"{meta['document_id']}_p{page_idx}_b{b_idx}",
                        block_type=btype,
                        text=txt,
                        page_number=page_idx,
                        bounding_box=[round(float(x), 2) for x in block["bbox"]],
                        confidence=1.0,
                    )
                )

            if is_diagram:
                edges = _extract_vector_diagram_edges(page)
                diagram_edges.extend(edges)

    # Extract tables using pdfplumber
    try:
        with pdfplumber.open(str(file_path)) as pdf:
            for page_idx, page in enumerate(pdf.pages, start=1):
                extracted_tables = page.extract_tables() or []
                for t_idx, raw_table in enumerate(extracted_tables):
                    cleaned = [
                        [(cell or "").replace("\n", " ").strip() for cell in row]
                        for row in raw_table
                        if any((cell or "").strip() for cell in row)
                    ]
                    if len(cleaned) >= 2:
                        tables.append(
                            ExtractedTable(
                                table_id=f"{meta['document_id']}_p{page_idx}_t{t_idx}",
                                table_name=f"Page {page_idx} Table {t_idx + 1}",
                                page_number=page_idx,
                                headers=cleaned[0],
                                rows=cleaned[1:],
                                confidence=0.98,
                            )
                        )
    except Exception as exc:
        warnings.append(f"pdfplumber table extraction warning: {exc}")

    return UnifiedDocument(
        document_id=meta["document_id"],
        filename=file_path.name,
        relative_path=meta["relative_path"],
        file_format="pdf_born_digital",
        document_type=meta["document_type"],
        document_number=meta.get("document_number"),
        revision=meta.get("revision"),
        publication_date=meta.get("publication_date"),
        effective_date=meta.get("effective_date"),
        trust_level=meta["trust_level"],
        file_hash=meta["file_hash"],
        extraction_method="pymupdf_pdfplumber" + ("_vector_diagram" if is_diagram else ""),
        extraction_status="success",
        extraction_warnings=warnings,
        blocks=blocks,
        tables=tables,
        diagram_edges=diagram_edges,
        metadata=meta.get("extra_metadata", {}),
    )
