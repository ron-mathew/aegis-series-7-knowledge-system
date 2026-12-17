# Dataset Audit — Aegis Series-7 Hydraulic Control System

**Audit Date:** 2026-12-17  
**Dataset Root:** `aegis-dataset/aegis-dataset/`  
**Total Files Inspected:** 20 across 8 formats (`PDF born-digital`, `PDF scanned`, `HTML`, `XLSX`, `DOCX`, `PNG`, `JSON`, `PPTX`)

---

## 1. Complete 20-File Inventory

| # | Relative Path | Format | Document Type | Doc ID / Number | Revision | Date | Trust Level | Primary Extraction Method |
|---|---|---|---|---|---|---|---|---|
| 1 | `manuals/operator_manual.pdf` | Born-digital PDF | Official Operator Manual | AEG-OM-700 | Rev 4 | N/A (applies SW >= 3.2) | `official_spec` | PyMuPDF + pdfplumber |
| 2 | `manuals/maintenance_manual.pdf` | Born-digital PDF | Official Maintenance Manual | AEG-MM-700 | Rev 3 | N/A | `official_spec` | PyMuPDF + pdfplumber |
| 3 | `manuals/legacy_manual_v1.html` | HTML | Legacy Operator Manual (Superseded) | AEG-OM-700 | Rev 1 | 2024-03-01 (export) | `superseded_spec` | BeautifulSoup |
| 4 | `engineering_bulletins/ECN-1042.pdf` | Born-digital PDF | Engineering Change Notice | ECN-1042 | Released | Effective SW 3.2 (2025-09-30 per rev history) | `ecn` | PyMuPDF |
| 5 | `engineering_bulletins/ECN-1058.pdf` | Born-digital PDF | Engineering Change Notice | ECN-1058 | Released | Effective upon pub (2025-11-18 per rev history) | `ecn` | PyMuPDF |
| 6 | `reference/alarm_reference.pdf` | Born-digital PDF | Official Alarm Reference | AEG-AL-700 | Rev 5 | Incorporates ECN-1058 | `official_reference` | PyMuPDF + pdfplumber |
| 7 | `reference/component_register.xlsx` | Excel (XLSX) | Component Register | AEG-CR-700 | Current (reflects ECN-1042) | N/A | `official_reference` | openpyxl |
| 8 | `reference/revision_history.xlsx` | Excel (XLSX) | Software Revision History | N/A | Covers 3.0–3.3 | 2023-06-02 to 2026-04-07 (planned) | `official_reference` | openpyxl |
| 9 | `reference/terminology_glossary.docx` | Word (DOCX) | Terminology Glossary (Incomplete) | AEG-GL-700 | Rev 2 | N/A | `official_reference` | python-docx |
| 10 | `diagrams/system_diagram_hydraulic.pdf` | Vector PDF | Hydraulic Schematic | AEG-DWG-H01 | Current (shows PS-04A) | N/A | `official_diagram` | PyMuPDF vector/drawing + visual verification |
| 11 | `diagrams/system_diagram_electrical.png` | Raster PNG | Electrical Schematic | AEG-DWG-E02 | Current | N/A | `official_diagram` | OpenCV + OCR + visual verification |
| 12 | `diagrams/wiring_diagram.pdf` | Vector PDF | Instrumentation Wiring Diagram | AEG-DWG-W03 | Current (notes PS-04A) | N/A | `official_diagram` | PyMuPDF vector/drawing + visual verification |
| 13 | `screenshots/screen_01_home.png` | Raster PNG | HMI Home Screenshot | N/A | SW REV 3.2 | N/A | `hmi_observation` | OCR + visual verification |
| 14 | `screenshots/screen_02_alarms.png` | Raster PNG | HMI Alarm List Screenshot | N/A | SW REV 3.2 | N/A | `hmi_observation` | OCR + visual verification |
| 15 | `screenshots/screen_03_diagnostics.png` | Raster PNG | HMI Diagnostics Screenshot | N/A | SW REV 3.2 / FW 3.2.1 | 2026-01-09 (last cal) | `hmi_observation` | OCR + visual verification |
| 16 | `scans/scanned_appendix_calibration.pdf` | Scanned PDF | Calibration Record (Appendix C) | Appendix C | Uncontrolled copy | 2026-01-09 | `field_record` | PyMuPDF render + OpenCV deskew/denoise + OCR |
| 17 | `configuration/configuration_export.json` | JSON | Controller Configuration Dump | N/A | FW 3.2.1 | 2026-02-03T09:14:22Z | `config_export` | json stdlib |
| 18 | `low_trust/site_survey_notes.docx` | Word (DOCX) | Informal Field Survey Notes | N/A | Unreviewed / No rev control | Undated | `low_trust_observation` | python-docx |
| 19 | `extra/training_slide_excerpt.pptx` | PowerPoint (PPTX) | Training Slides (Slides 4–6) | N/A | Memory aid only | N/A | `training_material` | python-pptx |
| 20 | `noise/safety_data_sheet_hydraulic_fluid.pdf` | Born-digital PDF | Material Safety Data Sheet (MSDS) | HF32-SDS-06 | Rev Date 2025-02-11 | 2025-02-11 | `irrelevant_noise` | PyMuPDF |

---

## 2. Key Findings by Document Group

### A. Manuals (`operator_manual.pdf`, `maintenance_manual.pdf`, `legacy_manual_v1.html`)
- **Operator Manual (AEG-OM-700 Rev 4)**: Applies to SW rev >= 3.2. Defines HPU startup prerequisites (fluid level normal on sight glass, IV-21 OPEN, E-stop RESET, maintenance access panel installed), startup sequence (POWER ON, START, verify 200 bar via PS-04A), normal operating pressure (200 bar on >= 3.2 vs 180 bar on < 3.2 via PS-04), and controller reset rule (do not reset PLC-03 while pressure > 50 bar).
- **Maintenance Manual (AEG-MM-700 Rev 3)**: Supplements AEG-OM-700. Details controller reset prohibition (> 50 bar causes momentary uncommanded actuation of IV-21), Alarm A17 response (> 10 s persistence -> Shutdown Procedure 4.7: close IV-21, confirm pressure decay, POWER OFF, LOTO, then Section 6 troubleshooting), and component access.
- **Legacy Manual v1 (`legacy_manual_v1.html`)**: AEG-OM-700 Rev 1, applies to SW rev 3.0 and 3.1 only. Uses "Hydraulic Power Pack", references `PS-04` and `180 bar`. Explicitly states it is superseded for SW >= 3.2.

### B. Engineering Change Notices (`ECN-1042.pdf`, `ECN-1058.pdf`)
- **ECN-1042**: Effective SW rev 3.2. Replaces `PS-04` with `PS-04A` at HPU discharge line (not form-fit-function; requires FW >= 3.2). Revises normal HPU discharge pressure setpoint from `180 bar` to `200 bar` (deliberate process change for press cycle time on units manufactured after 2024). Reason: PS-04 drift after ~18 months caused nuisance Alarm A19. PS-04 remains supported on SW < 3.2.
- **ECN-1058**: Effective immediately upon publication, references ECN-1042. Documentation correction only: Alarm A17 in AEG-AL-700 previously named PS-04; now evaluated against whichever sensor is active for the installed SW revision (`PS-04` for < 3.2, `PS-04A` for >= 3.2). Thresholds (150 bar low, 220 bar high) and setpoint (200 bar) unchanged.

### C. Reference Files (`alarm_reference.pdf`, `component_register.xlsx`, `revision_history.xlsx`, `terminology_glossary.docx`)
- **Alarm Reference (AEG-AL-700 Rev 5)**:
  - `A17`: Hydraulic pressure below 150 bar | RED | Causes: (1) IV-21 closed/partially closed, (2) Low hydraulic fluid, (3) Pressure sensor signal invalid | Action: Maintenance Manual Sec 4; if > 10 s, Shutdown Proc 4.7.
  - `A18`: Hydraulic pressure above 220 bar | AMBER | Causes: (1) Relief valve fault, (2) Setpoint misconfiguration | Action: Stop HPU, verify pressure relief before restart.
  - `A19`: Pressure sensor signal invalid | RED | Causes: (1) Sensor wiring fault, (2) Sensor drift beyond tolerance (ECN-1042) | Action: Replace sensor per Maintenance Manual Sec 6.
  - Page 2 explicitly notes Alarms A01–A16 and A20–A34 are in AEG-AL-701, which is **not part of this package**.
- **Component Register (AEG-CR-700)**: 12 entries (`HPU`, `IV-21`, `PS-04` [Superseded], `PS-04A` [Active], `PS-40` [Active, Coolant Loop Skid B — explicitly NOT related to HPU discharge], `PLC-03`, `A17`, `A18`, `A19`, `TB-7`, `Q1`, `T1`).
- **Revision History**: 3.0 (2023-06-02), 3.1 (2024-02-14), 3.2 (2025-09-30 — PS-04->PS-04A, 180->200 bar), 3.2.1 (2025-11-18 — ECN-1058 doc correction), 3.3 (2026-04-07 planned).
- **Terminology Glossary (AEG-GL-700 Rev 2)**: 9 terms; explicitly notes it is incomplete (omits `HP unit` and `PS-04`).

### D. Diagrams (`system_diagram_hydraulic.pdf`, `system_diagram_electrical.png`, `wiring_diagram.pdf`)
- **Hydraulic Schematic (AEG-DWG-H01)**:
  - Control/signal (purple): `PLC-03` <-> `PS-04A`, `PLC-03` <-> `IV-21`.
  - Hydraulic fluid path (grey): `PLC-03`? Wait: there is a grey line between `PLC-03` and `HPU` (actually in the diagram, a vertical grey/dark line connects `PLC-03` to `HPU`, `PS-04A` to `HPU`, `HPU` to `IV-21`, `HPU` to `Main Reservoir`, `Main Reservoir` to `Press Circuit`, and `IV-21` to `Press Circuit`).
  - Reservoir interconnect (tan): `Main Reservoir` <-> `Auxiliary Reservoir`.
  - Direct connections to `PLC-03` shown: `PS-04A` (purple), `IV-21` (purple), and `HPU` (vertical line).
- **Electrical Schematic (AEG-DWG-E02)**:
  - `MAIN DISCONNECT Q1` -> `CONTROL XFMR T1 480:120V` (shows 480V primary, NOT 3-phase 400V).
  - `CONTROL XFMR T1` -> `PLC-03 24VDC POWER SUPPLY` & `PLC-03 I/O RACK`.
  - `PLC-03 24VDC POWER SUPPLY` -> `SENSOR LOOP POWER 24VDC` (note: feeds pressure transducer loop, see AEG-DWG-W03) & `PLC-03 I/O RACK`.
  - `PLC-03 I/O RACK` -> `E-STOP SAFETY RELAY KA1` & `IV-21 VALVE DRIVER`.
  - Rotated low-contrast annotation: `TB-7 REF: PRESSURE XDCR LOOP`.
  - **No voltage sensor** is present in AEG-DWG-E02.
- **Wiring Diagram (AEG-DWG-W03)**:
  - `PLC-03` -> `Terminal Block TB-7` -> `Connector J-14` -> `PRESSURE XDCR (field device)` (footnote: corresponds to `PS-04A`).
  - `Terminal Block TB-7` -> `Connector J-15` -> `IV-21 SOLENOID`.

### E. Screenshots, Scans, Config, Low-Trust, Extra, Noise
- **Screenshots**: `screen_01_home.png` (200 bar, RUNNING, 4 interlocks, `HP unit`), `screen_02_alarms.png` (A17 active 14s > 10s threshold), `screen_03_diagnostics.png` (`P.S.04-A` variant, 14.8 mA, 200.3 bar, calibrated 2026-01-09, FW 3.2.1).
- **Scanned Calibration Appendix**: `PS-04A` calibrated 2026-01-09 by R. Okafor (0->0.1, 100->99.6, 200->199.4 bar, PASS). Explicitly states **no calibration interval is specified on this form**.
- **Configuration Export**: FW 3.2.1, `sensor_ps04a_threshold_bar: 200`, `sensor_ps40_zone: coolant_loop`, `max_pressure_bar_allowed_for_reset: 50`.
- **Site Survey Notes**: Low-trust, undated, unreviewed; J. Torres observed ~175 bar on uncalibrated local gauge on Line 4 and compared to 180 bar without checking SW revision.
- **Training Slides**: Mentions `Auxiliary Reservoir` (Line 4/5 specific, not in Operator Manual) and informal aliases `"hydraulic pack"`, `"the unit"`. No new alarms.
- **Safety Data Sheet (HF32-SDS-06)**: HydroFluid-32 MSDS; Section 16 explicitly states it does not describe equipment operation, maintenance, alarms, or electronic control.
