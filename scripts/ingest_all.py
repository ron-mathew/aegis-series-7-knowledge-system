"""CLI script to run format-specific ingestion across all 20 dataset files."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import PROCESSED_DIR, RAW_DATASET_DIR
from ingestion.document_router import ingest_directory

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")


def main() -> None:
    docs = ingest_directory(RAW_DATASET_DIR, PROCESSED_DIR)
    print(f"\nIngested {len(docs)} documents:")
    for d in docs:
        mean_conf = d.metadata.get("mean_ocr_confidence", "N/A")
        print(
            f"  - {d.filename:42s} | {d.file_format:16s} | {d.extraction_status:7s} "
            f"| blocks={len(d.blocks):3d} tables={len(d.tables):2d} edges={len(d.diagram_edges):2d} "
            f"| ocr_conf={mean_conf}"
        )


if __name__ == "__main__":
    main()
