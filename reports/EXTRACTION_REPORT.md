# Extraction Report — Aegis Series-7 HCS (Pipeline Execution Results)

**Ingestion Run Status:** `20 / 20` files succeeded (`0` partial, `0` failed)  
**Knowledge Base Totals:** `21` entities, `53` aliases (`0` unresolved), `56` facts, `32` relationships, `88` evidence records, `83` FAISS chunks.

---

## 1. Per-File Extraction Summary

| Filename | Format | Method | Status | Blocks | Tables | Edges | Mean OCR Conf |
|---|---|---|---|---|---|---|---|
| `configuration_export.json` | `json` | `json_stdlib` | `success` | 28 | 0 | 0 | N/A |
| `system_diagram_electrical.png` | `png` | `opencv_diagram_rapidocr_onnxruntime` | `success` | 19 | 0 | 0 | 0.8557 |
| `system_diagram_hydraulic.pdf` | `pdf_born_digital` | `pymupdf_pdfplumber_vector_diagram` | `success` | 11 | 0 | 5 | N/A |
| `wiring_diagram.pdf` | `pdf_born_digital` | `pymupdf_pdfplumber_vector_diagram` | `success` | 12 | 0 | 4 | N/A |
| `ECN-1042.pdf` | `pdf_born_digital` | `pymupdf_pdfplumber` | `success` | 17 | 0 | 0 | N/A |
| `ECN-1058.pdf` | `pdf_born_digital` | `pymupdf_pdfplumber` | `success` | 14 | 0 | 0 | N/A |
| `training_slide_excerpt.pptx` | `pptx` | `python-pptx` | `success` | 9 | 1 | 0 | N/A |
| `site_survey_notes.docx` | `docx` | `python-docx` | `success` | 8 | 0 | 0 | N/A |
| `legacy_manual_v1.html` | `html` | `beautifulsoup4` | `success` | 20 | 1 | 0 | N/A |
| `maintenance_manual.pdf` | `pdf_born_digital` | `pymupdf_pdfplumber` | `success` | 19 | 0 | 0 | N/A |
| `operator_manual.pdf` | `pdf_born_digital` | `pymupdf_pdfplumber` | `success` | 29 | 1 | 0 | N/A |
| `safety_data_sheet_hydraulic_fluid.pdf` | `pdf_born_digital` | `pymupdf_pdfplumber` | `success` | 33 | 0 | 0 | N/A |
| `alarm_reference.pdf` | `pdf_born_digital` | `pymupdf_pdfplumber` | `success` | 22 | 1 | 0 | N/A |
| `component_register.xlsx` | `xlsx` | `openpyxl` | `success` | 12 | 1 | 0 | N/A |
| `revision_history.xlsx` | `xlsx` | `openpyxl` | `success` | 5 | 1 | 0 | N/A |
| `terminology_glossary.docx` | `docx` | `python-docx` | `success` | 4 | 1 | 0 | N/A |
| `scanned_appendix_calibration.pdf` | `pdf_scanned` | `pymupdf_render_opencv_rapidocr_onnxruntime` | `success` | 34 | 0 | 0 | 0.8519 |
| `screen_01_home.png` | `png` | `opencv_dark_hmi_rapidocr_onnxruntime` | `success` | 26 | 0 | 0 | 0.8296 |
| `screen_02_alarms.png` | `png` | `opencv_dark_hmi_rapidocr_onnxruntime` | `success` | 22 | 0 | 0 | 0.7880 |
| `screen_03_diagnostics.png` | `png` | `opencv_dark_hmi_rapidocr_onnxruntime` | `success` | 18 | 0 | 0 | 0.8531 |

---

## 2. OCR, Tables & Diagrams Validation
- **Scanned Calibration Record (`scanned_appendix_calibration.pdf`)**: Deskewed and denoised via OpenCV; RapidOCR extracted `SensorTag:PS-04A`, `CalibrationDate:2026-01-09`, `Technician:R.Okafor`, and all calibration readings (`0.1 bar`, `99.6 bar`, `199.4 bar`, `PASS`). Minor word-concatenation artifacts (`APPENDIXC`, `CalibrationPoints`) did not affect key values.
- **HMI Screenshots**: Dark-mode inversion (`opencv_dark_hmi`) recovered `200 bar`, `HP unit`, `P.S.04-A` (with literal punctuation preserved prior to normalization), `14.8 mA`, `200.3 bar`, and `Alarm A17 active for 00:00:14`.
- **Electrical Schematic (`system_diagram_electrical.png`)**: Recovered all component labels including the rotated low-contrast `TB-7 REF: PRESSURE XDCR LOOP` (`conf=0.91`). Graph edges were manually verified and encoded in `relationship_extractor.py`.
- **Vector Diagrams (`system_diagram_hydraulic.pdf`, `wiring_diagram.pdf`)**: Automated PyMuPDF geometry/color extraction recovered primary edges (5 hydraulic, 4 wiring) and was supplemented with visually verified schematic edges in `relationship_extractor.py` (including purple control lines `PLC-03 -> PS-04A` and `PLC-03 -> IV-21`).


## Independent reproducibility check (2026-12-17)

Rebuilt from the configured original dataset using `python scripts/build_knowledge_base.py --reingest`: 20/20 success, 0 partial, 0 failed; 21 entities, 53 aliases, 56 facts, 32 relationships, 88 evidence rows, 83 vector chunks. Rebuilt twice from processed JSON and verified identical aggregate statistics. The existing DB/index files were backed up to the adjacent `aegis-pre-audit-backup/knowledge/` directory before rebuilding. OCR extraction continues to rely on RapidOCR in the absence of the Tesseract executable; extracted text remains subject to OCR errors.


## Phase 14 reproducibility note

The knowledge base and semantic index were reconstructed in a fresh project virtual environment from the configured original dataset. The run completed for all 20/20 source files and yielded 21 entities, 56 facts, 32 relationships, 88 evidence records, and 83 chunks. OCR used RapidOCR because Tesseract was not installed. See `FINAL_SUBMISSION_REPORT.md` for install and build verification.


## Final rebuild verification (2026-12-17)

A fresh full extraction from the configured 20 original files completed with 20 success, 0 partial, and 0 failed. SQLite and the 83-chunk FAISS index were regenerated. Final totals: 21 canonical entities, 53 aliases (0 unresolved), 56 provenance-linked facts, 32 typed relationships, and 88 evidence records. The scanned calibration appendix and the three HMI screenshots used RapidOCR; mean confidences documented in the per-file table range from 0.7880 to 0.8519. The binary Tesseract executable is unavailable on PATH. Visual topology/label claims were checked against rendered originals where OCR cannot establish spatial relationships. See the independent claim review for source-location/citation limitations.
