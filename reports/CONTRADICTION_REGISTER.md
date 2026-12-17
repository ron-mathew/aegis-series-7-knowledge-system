# Contradiction & Version Register — Aegis Series-7 HCS

This register documents all conflicting values, version-scoped specifications, incomplete mappings, and low-trust observations identified across the 20 dataset files.

---

## 1. Version-Scoped Specification Changes (Resolved via Revision Applicability)

| ID | Subject | Legacy Value / State | Current Value / State | Transition Point | Authoritative Source | Resolution Rule |
|---|---|---|---|---|---|---|
| `C-01` | HPU Normal Discharge Pressure Setpoint | `180 bar` (`legacy_manual_v1.html`, `AEG-OM-700` Sec 5 historical note, `configuration_export.json` `sensor_ps04_legacy_threshold_bar`) | `200 bar` (`AEG-OM-700` Rev 4 Sec 4.3 & 5, `ECN-1042`, `configuration_export.json` `sensor_ps04a_threshold_bar`, `screen_01_home.png`) | Software Revision `3.2` (2025-09-30) | `ECN-1042`, `revision_history.xlsx` | Retain both with `applicable_revision` (`< 3.2` vs `>= 3.2`). Never overwrite 180 bar or compare 3.2+ units to 180 bar. |
| `C-02` | Active HPU Discharge Pressure Sensor | `PS-04` (`legacy_manual_v1.html`, `AEG-CR-700` Status: Superseded) | `PS-04A` (`AEG-OM-700` Rev 4, `ECN-1042`, `AEG-CR-700` Status: Active) | Software Revision `3.2` (2025-09-30) | `ECN-1042`, `revision_history.xlsx` | `PS-04A` `SUPERSEDES` `PS-04` for SW >= 3.2 (`REQUIRES_FIRMWARE >= 3.2`). `PS-04` remains active on SW < 3.2. |
| `C-03` | Alarm A17 Evaluated Sensor Reference | Named `PS-04` explicitly (prior to `AEG-AL-700` Rev 5) | Evaluated against active sensor (`PS-04` for `< 3.2`, `PS-04A` for `>= 3.2`) | `ECN-1058` / SW `3.2.1` (2025-11-18) | `ECN-1058`, `AEG-AL-700` Rev 5 | Documentation correction only; 150 bar low threshold and 220 bar high threshold unchanged. |

---

## 2. Low-Trust / Unverified Observations vs Official Specifications

| ID | Subject | Conflicting Observation | Official Specification | Source & Trust Level | Resolution |
|---|---|---|---|---|---|
| `C-04` | Line 4 HPU Operating Pressure | Local gauge read `~175 bar`; notes say manual specifies `180 bar` | `200 bar` (SW >= 3.2) or `180 bar` (SW < 3.2) | `site_survey_notes.docx` (`low_trust_observation`, undated, unreviewed, uncalibrated gauge, unknown SW rev) | Flag as low-trust unverified field observation. Do NOT override official specs; note unknown SW revision and uncalibrated gauge. |

---

## 3. Incomplete / Asymmetric Documentation & Potential Traps

| ID | Issue | Details | Impact on Retrieval / QA |
|---|---|---|---|
| `G-01` | Incomplete Terminology Glossary | `terminology_glossary.docx` (AEG-GL-700 Rev 2) omits `HP unit` and `PS-04`. | Must NOT rely solely on glossary for entity resolution; cross-check `component_register.xlsx` and `operator_manual.pdf` Sec 1. |
| `G-02` | Line 4/5 Auxiliary Reservoir | `training_slide_excerpt.pptx` (Slide 2) and `system_diagram_hydraulic.pdf` show `Auxiliary Reservoir`, which is NOT in `operator_manual.pdf`. | Training slides add valid Line 4/5 topology detail; must surface both manual and training/diagram evidence. |
| `G-03` | Similar Sensor IDs (`PS-04`, `PS-04A`, `PS-40`) | `PS-40` is in Coolant Loop, Skid B (`component_register.xlsx`, `configuration_export.json`). | Strict token boundary & negative guard against fuzzy-merging `PS-04` with `PS-40` or `PS-04A`. |
| `G-04` | Deliberately Missing Information | 1) Maximum continuous operating temp of `PS-04A` (not in dataset)<br>2) Calibration interval for `PS-04A` (explicitly absent in `scanned_appendix_calibration.pdf`) and no voltage sensor in `AEG-DWG-E02`<br>3) Approver of `ECN-1058` (not listed in `ECN-1058.pdf`)<br>4) MTBF of `IV-21` (not in dataset)<br>5) 3-phase 400V compatibility (only `480:120V` transformer `T1` shown in `AEG-DWG-E02`; 400V compatibility unspecified)<br>6) Alarms A01–A16, A20–A34 (`AEG-AL-701` not in package) | System MUST abstain with `insufficient_evidence` and explain what was checked and whether explicitly unspecified vs absent. |


## Audit note — independent review (2026-12-17)

The final deterministic runs report 5/5 original and 7/7 held-out expected abstentions; both sets also retain all revision-scoped facts and the low-trust ~175 bar observation separately. These are rubric results, not semantic entailment. Original gold answers were not edited; see `evaluation/gold_source_audit.md` for source review and `evaluation/EVALUATION_REPORT.md` for measured proxy metrics and limitations. The electrical diagram's Q1 label does not itself specify 480V; the Component Register states the incoming 480V rating, while the diagram labels T1 as 480:120V. No evidence establishes 400V compatibility.
