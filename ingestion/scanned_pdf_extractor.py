"""Scanned PDF extractor using PyMuPDF rendering, OpenCV preprocessing, and OCR."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import cv2
import fitz
import numpy as np

from ingestion.ocr_utils import run_ocr
from knowledge.schemas import ExtractedBlock, UnifiedDocument


def is_scanned_pdf(file_path: Path, min_chars_per_page: int = 30) -> bool:
    """Detect whether a PDF lacks a digital text layer and requires OCR."""
    with fitz.open(str(file_path)) as doc:
        if len(doc) == 0:
            return False
        total_chars = sum(len(page.get_text("text").strip()) for page in doc)
        return (total_chars / len(doc)) < min_chars_per_page


def extract_scanned_pdf(file_path: Path, meta: dict[str, Any], dpi: int = 300) -> UnifiedDocument:
    """Render scanned PDF pages to images, preprocess (deskew/denoise), and run OCR."""
    blocks: list[ExtractedBlock] = []
    warnings: list[str] = []
    engines_used: set[str] = set()

    with fitz.open(str(file_path)) as doc:
        zoom = dpi / 72.0
        matrix = fitz.Matrix(zoom, zoom)
        for page_idx, page in enumerate(doc, start=1):
            pix = page.get_pixmap(matrix=matrix, alpha=False)
            img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
            img_bgr = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)

            ocr_lines, engine = run_ocr(img_bgr, mode="scanned")
            engines_used.add(engine)

            for l_idx, line in enumerate(ocr_lines):
                blocks.append(
                    ExtractedBlock(
                        block_id=f"{meta['document_id']}_p{page_idx}_ocr{l_idx}",
                        block_type="ocr_line",
                        text=line["text"],
                        page_number=page_idx,
                        bounding_box=line["bbox"],
                        confidence=line["confidence"],
                        metadata={"ocr_engine": engine, "dpi": dpi},
                    )
                )

    if not blocks:
        warnings.append("OCR produced zero text blocks from scanned PDF.")

    avg_conf = round(sum(b.confidence for b in blocks) / len(blocks), 4) if blocks else 0.0

    return UnifiedDocument(
        document_id=meta["document_id"],
        filename=file_path.name,
        relative_path=meta["relative_path"],
        file_format="pdf_scanned",
        document_type=meta["document_type"],
        document_number=meta.get("document_number"),
        revision=meta.get("revision"),
        publication_date=meta.get("publication_date"),
        effective_date=meta.get("effective_date"),
        trust_level=meta["trust_level"],
        file_hash=meta["file_hash"],
        extraction_method=f"pymupdf_render_opencv_{'+'.join(sorted(engines_used)) or 'ocr'}",
        extraction_status="success" if blocks else "failed",
        extraction_warnings=warnings,
        blocks=blocks,
        metadata={**meta.get("extra_metadata", {}), "mean_ocr_confidence": avg_conf},
    )
