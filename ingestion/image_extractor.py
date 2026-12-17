"""Raster PNG image extractor (HMI screenshots & electrical schematic) using OpenCV + OCR."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import cv2

from ingestion.ocr_utils import run_ocr
from knowledge.schemas import ExtractedBlock, UnifiedDocument


def extract_image(file_path: Path, meta: dict[str, Any]) -> UnifiedDocument:
    img = cv2.imread(str(file_path))
    if img is None:
        return UnifiedDocument(
            document_id=meta["document_id"],
            filename=file_path.name,
            relative_path=meta["relative_path"],
            file_format="png",
            document_type=meta["document_type"],
            trust_level=meta["trust_level"],
            file_hash=meta["file_hash"],
            extraction_method="opencv_ocr",
            extraction_status="failed",
            extraction_warnings=[f"Failed to load image: {file_path}"],
        )

    is_hmi = "screen" in file_path.stem.lower()
    ocr_mode = "dark_hmi" if is_hmi else "diagram"

    ocr_lines, engine = run_ocr(img, mode=ocr_mode)
    blocks: list[ExtractedBlock] = []
    for idx, line in enumerate(ocr_lines):
        blocks.append(
            ExtractedBlock(
                block_id=f"{meta['document_id']}_ocr{idx}",
                block_type="ocr_line",
                text=line["text"],
                bounding_box=line["bbox"],
                confidence=line["confidence"],
                metadata={"ocr_engine": engine, "preprocess_mode": ocr_mode},
            )
        )

    avg_conf = round(sum(b.confidence for b in blocks) / len(blocks), 4) if blocks else 0.0
    warnings = [] if blocks else ["OCR extracted no text from image."]

    return UnifiedDocument(
        document_id=meta["document_id"],
        filename=file_path.name,
        relative_path=meta["relative_path"],
        file_format="png",
        document_type=meta["document_type"],
        document_number=meta.get("document_number"),
        revision=meta.get("revision"),
        publication_date=meta.get("publication_date"),
        effective_date=meta.get("effective_date"),
        trust_level=meta["trust_level"],
        file_hash=meta["file_hash"],
        extraction_method=f"opencv_{ocr_mode}_{engine}",
        extraction_status="success" if blocks else "failed",
        extraction_warnings=warnings,
        blocks=blocks,
        metadata={
            **meta.get("extra_metadata", {}),
            "image_width": int(img.shape[1]),
            "image_height": int(img.shape[0]),
            "mean_ocr_confidence": avg_conf,
        },
    )
