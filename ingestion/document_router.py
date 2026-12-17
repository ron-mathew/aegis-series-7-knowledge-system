"""Document router that discovers, classifies, and dispatches all dataset files."""

from __future__ import annotations

import hashlib
import logging
from pathlib import Path
from typing import Any

from config import PROCESSED_DIR, RAW_DATASET_DIR
from ingestion.docx_extractor import extract_docx
from ingestion.excel_extractor import extract_excel
from ingestion.html_extractor import extract_html
from ingestion.image_extractor import extract_image
from ingestion.json_extractor import extract_json
from ingestion.pdf_extractor import extract_born_digital_pdf
from ingestion.pptx_extractor import extract_pptx
from ingestion.scanned_pdf_extractor import extract_scanned_pdf, is_scanned_pdf
from knowledge.schemas import UnifiedDocument

logger = logging.getLogger(__name__)


# Known metadata registry derived from document headers and folder structure
DOCUMENT_METADATA_OVERRIDES: dict[str, dict[str, Any]] = {
    "operator_manual.pdf": {
        "document_type": "Official Operator Manual",
        "document_number": "AEG-OM-700",
        "revision": "Rev 4",
        "effective_date": "SW >= 3.2",
        "trust_level": "official_spec",
    },
    "maintenance_manual.pdf": {
        "document_type": "Official Maintenance Manual",
        "document_number": "AEG-MM-700",
        "revision": "Rev 3",
        "trust_level": "official_spec",
    },
    "legacy_manual_v1.html": {
        "document_type": "Legacy Operator Manual (Superseded)",
        "document_number": "AEG-OM-700",
        "revision": "Rev 1",
        "publication_date": "2024-03-01",
        "effective_date": "SW 3.0 - 3.1",
        "trust_level": "superseded_spec",
    },
    "ECN-1042.pdf": {
        "document_type": "Engineering Change Notice",
        "document_number": "ECN-1042",
        "revision": "Released",
        "effective_date": "SW 3.2 (2025-09-30)",
        "trust_level": "ecn",
    },
    "ECN-1058.pdf": {
        "document_type": "Engineering Change Notice",
        "document_number": "ECN-1058",
        "revision": "Released",
        "effective_date": "Immediate (2025-11-18)",
        "trust_level": "ecn",
    },
    "alarm_reference.pdf": {
        "document_type": "Official Alarm Reference",
        "document_number": "AEG-AL-700",
        "revision": "Rev 5",
        "trust_level": "official_reference",
    },
    "component_register.xlsx": {
        "document_type": "Component Register",
        "document_number": "AEG-CR-700",
        "revision": "Current",
        "trust_level": "official_reference",
    },
    "revision_history.xlsx": {
        "document_type": "Software Revision History",
        "revision": "3.0-3.3",
        "trust_level": "official_reference",
    },
    "terminology_glossary.docx": {
        "document_type": "Terminology Glossary",
        "document_number": "AEG-GL-700",
        "revision": "Rev 2",
        "trust_level": "official_reference",
    },
    "system_diagram_hydraulic.pdf": {
        "document_type": "Hydraulic Schematic",
        "document_number": "AEG-DWG-H01",
        "revision": "Current",
        "trust_level": "official_diagram",
    },
    "system_diagram_electrical.png": {
        "document_type": "Electrical Schematic",
        "document_number": "AEG-DWG-E02",
        "revision": "Current",
        "trust_level": "official_diagram",
    },
    "wiring_diagram.pdf": {
        "document_type": "Instrumentation Wiring Diagram",
        "document_number": "AEG-DWG-W03",
        "revision": "Current",
        "trust_level": "official_diagram",
    },
    "screen_01_home.png": {
        "document_type": "HMI Home Screenshot",
        "revision": "SW REV 3.2",
        "trust_level": "hmi_observation",
    },
    "screen_02_alarms.png": {
        "document_type": "HMI Alarm List Screenshot",
        "revision": "SW REV 3.2",
        "trust_level": "hmi_observation",
    },
    "screen_03_diagnostics.png": {
        "document_type": "HMI Diagnostics Screenshot",
        "revision": "SW REV 3.2 / FW 3.2.1",
        "trust_level": "hmi_observation",
    },
    "scanned_appendix_calibration.pdf": {
        "document_type": "Scanned Calibration Record",
        "document_number": "Appendix C",
        "publication_date": "2026-01-09",
        "trust_level": "field_record",
    },
    "configuration_export.json": {
        "document_type": "Controller Configuration Export",
        "revision": "3.2.1",
        "publication_date": "2026-02-03T09:14:22Z",
        "trust_level": "config_export",
    },
    "site_survey_notes.docx": {
        "document_type": "Informal Site Survey Notes",
        "revision": "Unreviewed",
        "trust_level": "low_trust_observation",
    },
    "training_slide_excerpt.pptx": {
        "document_type": "Operator Training Slides",
        "revision": "Slides 4-6",
        "trust_level": "training_material",
    },
    "safety_data_sheet_hydraulic_fluid.pdf": {
        "document_type": "Hydraulic Fluid Safety Data Sheet",
        "document_number": "HF32-SDS-06",
        "publication_date": "2025-02-11",
        "trust_level": "irrelevant_noise",
    },
}


def compute_sha256(file_path: Path) -> str:
    h = hashlib.sha256()
    with file_path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build_file_metadata(file_path: Path, dataset_root: Path) -> dict[str, Any]:
    rel = file_path.relative_to(dataset_root).as_posix()
    file_hash = compute_sha256(file_path)
    doc_id = f"doc_{hashlib.md5(rel.encode('utf-8')).hexdigest()[:12]}"
    override = DOCUMENT_METADATA_OVERRIDES.get(file_path.name, {})
    return {
        "document_id": doc_id,
        "relative_path": rel,
        "file_hash": file_hash,
        "document_type": override.get("document_type", "Unknown Document"),
        "document_number": override.get("document_number"),
        "revision": override.get("revision"),
        "publication_date": override.get("publication_date"),
        "effective_date": override.get("effective_date"),
        "trust_level": override.get("trust_level", "official_reference"),
        "extra_metadata": {"relative_path": rel, "size_bytes": file_path.stat().st_size},
    }


def route_and_extract(file_path: Path, dataset_root: Path) -> UnifiedDocument:
    meta = build_file_metadata(file_path, dataset_root)
    ext = file_path.suffix.lower()
    logger.info("Ingesting %s (%s)", meta["relative_path"], ext)

    try:
        if ext == ".pdf":
            if is_scanned_pdf(file_path):
                logger.info("Detected scanned PDF: %s", file_path.name)
                return extract_scanned_pdf(file_path, meta)
            return extract_born_digital_pdf(file_path, meta)
        elif ext in (".html", ".htm"):
            return extract_html(file_path, meta)
        elif ext == ".xlsx":
            return extract_excel(file_path, meta)
        elif ext == ".docx":
            return extract_docx(file_path, meta)
        elif ext == ".pptx":
            return extract_pptx(file_path, meta)
        elif ext in (".png", ".jpg", ".jpeg"):
            return extract_image(file_path, meta)
        elif ext == ".json":
            return extract_json(file_path, meta)
        else:
            return UnifiedDocument(
                document_id=meta["document_id"],
                filename=file_path.name,
                relative_path=meta["relative_path"],
                file_format=ext.lstrip(".") or "unknown",
                document_type=meta["document_type"],
                trust_level=meta["trust_level"],
                file_hash=meta["file_hash"],
                extraction_method="unsupported",
                extraction_status="failed",
                extraction_warnings=[f"Unsupported file extension: {ext}"],
            )
    except Exception as exc:
        logger.exception("Extraction failed for %s", file_path)
        return UnifiedDocument(
            document_id=meta["document_id"],
            filename=file_path.name,
            relative_path=meta["relative_path"],
            file_format=ext.lstrip(".") or "unknown",
            document_type=meta["document_type"],
            trust_level=meta["trust_level"],
            file_hash=meta["file_hash"],
            extraction_method="error",
            extraction_status="failed",
            extraction_warnings=[str(exc)],
        )


def ingest_directory(
    dataset_dir: Path = RAW_DATASET_DIR,
    output_dir: Path = PROCESSED_DIR,
) -> list[UnifiedDocument]:
    """Discover all files in dataset_dir, extract each, and persist unified JSONs."""
    output_dir.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in dataset_dir.rglob("*") if p.is_file())
    results: list[UnifiedDocument] = []
    for f in files:
        doc = route_and_extract(f, dataset_dir)
        out_path = output_dir / f"{doc.document_id}_{f.stem}.json"
        out_path.write_text(doc.model_dump_json(indent=2), encoding="utf-8")
        results.append(doc)
    logger.info("Ingested %d files into %s", len(results), output_dir)
    return results
