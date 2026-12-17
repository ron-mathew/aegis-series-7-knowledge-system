# Entity Inventory — Aegis Series-7 Hydraulic Control System

This inventory lists all canonical entities identified across the 20 dataset files, their types, known aliases/identifier variants, and resolution boundaries.

---

## 1. Physical Components & Assemblies

| Canonical ID | Canonical Name | Entity Type | Known Aliases / Variants | Location | Lifecycle Status | Source Evidence |
|---|---|---|---|---|---|---|
| `HPU` | Hydraulic Power Unit | Assembly | `Hydraulic Unit`, `HP unit`, `Hydraulic Power Pack`, `hydraulic pack`, `the unit` | Skid A, Bay 2 | Active | AEG-CR-700, AEG-OM-700, AEG-GL-700, `legacy_manual_v1.html`, `screen_01_home.png`, `training_slide_excerpt.pptx` |
| `PLC-03` | HCS Controller | Controller | `Controller`, `Aegis Controller`, `PLC-03 I/O RACK` (sub-assembly) | Control Cabinet 1 | Active | AEG-CR-700, AEG-OM-700, AEG-GL-700, AEG-DWG-H01, AEG-DWG-W03, `configuration_export.json` |
| `IV-21` | Isolation Valve 21 | Valve | `Isolation Valve`, `IV21`, `IV-21 SOLENOID` (actuator), `IV-21 VALVE DRIVER` (driver) | Hydraulic Module | Active | AEG-CR-700, AEG-OM-700, AEG-DWG-H01, AEG-DWG-W03, AEG-DWG-E02 |
| `PS-04` | Pressure Sensor 04 | Sensor | `PRESSURE SENSOR 04`, `P04`, `PS04` | HPU discharge line | **Superseded** (SW < 3.2 only) | AEG-CR-700, ECN-1042, `legacy_manual_v1.html` |
| `PS-04A` | Pressure Sensor 04A | Sensor | `P04A`, `PS04A`, `P.S.04-A` (HMI Diagnostics), `PRESSURE XDCR` (Wiring Diagram), `sensor_ps04a` (Config) | HPU discharge line | **Active** (SW >= 3.2) | AEG-CR-700, ECN-1042, AEG-DWG-W03, `screen_03_diagnostics.png`, `scanned_appendix_calibration.pdf`, `configuration_export.json` |
| `PS-40` | Pressure Sensor 40 | Sensor | `P40`, `PS40`, `sensor_ps40` | Coolant Loop, Skid B | Active (**Unrelated** to HPU discharge) | AEG-CR-700, `configuration_export.json` |
| `MAIN_RESERVOIR` | Main Reservoir | Reservoir | `Main Reservoir` | HPU / Press System | Active | AEG-DWG-H01, `training_slide_excerpt.pptx` |
| `AUX_RESERVOIR` | Auxiliary Reservoir | Reservoir | `Auxiliary Reservoir` | Line 4/5 configuration | Active (Line 4/5 only) | AEG-DWG-H01, `training_slide_excerpt.pptx` (Slide 2) |
| `PRESS_CIRCUIT` | Press Circuit | Subsystem | `Press Circuit`, `press circuit` | Downstream of HPU/IV-21 | Active | AEG-DWG-H01, AEG-OM-700 |
| `TB-7` | Terminal Block 7 | Electrical Terminal | `Terminal Block TB-7`, `TB-7 REF` | Control Cabinet 1 | Active | AEG-CR-700, AEG-DWG-W03, AEG-DWG-E02 |
| `J-14` | Connector J-14 | Electrical Connector | `Connector J-14` | TB-7 to PS-04A | Active | AEG-DWG-W03 |
| `J-15` | Connector J-15 | Electrical Connector | `Connector J-15` | TB-7 to IV-21 Solenoid | Active | AEG-DWG-W03 |
| `Q1` | Main Disconnect | Electrical Switch | `MAIN DISCONNECT Q1` | Control Cabinet 1 | Active | AEG-CR-700, AEG-DWG-E02 |
| `T1` | Control Transformer | Electrical Transformer | `CONTROL XFMR T1 480:120V` | Control Cabinet 1 | Active | AEG-CR-700, AEG-DWG-E02 |
| `KA1` | E-Stop Safety Relay | Safety Relay | `E-STOP SAFETY RELAY KA1` | Control Cabinet 1 | Active | AEG-DWG-E02 |
| `PSU-24V` | PLC-03 24VDC Power Supply | Power Supply | `PLC-03 24VDC POWER SUPPLY` | Control Cabinet 1 | Active | AEG-DWG-E02 |
| `LOOP-24V` | Sensor Loop Power 24VDC | Power Supply | `SENSOR LOOP POWER 24VDC` | Control Cabinet 1 | Active | AEG-DWG-E02 |

---

## 2. Alarms & Software/Document Entities

| Canonical ID | Canonical Name | Entity Type | Source Evidence |
|---|---|---|---|
| `A17` | Alarm A17: Hydraulic Pressure Low | Alarm | AEG-AL-700, AEG-CR-700, ECN-1058, `screen_02_alarms.png`, `configuration_export.json` |
| `A18` | Alarm A18: Hydraulic Pressure High | Alarm | AEG-AL-700, AEG-CR-700, `screen_02_alarms.png`, `configuration_export.json` |
| `A19` | Alarm A19: Pressure Sensor Signal Invalid | Alarm | AEG-AL-700, AEG-CR-700, ECN-1042, `screen_02_alarms.png`, `configuration_export.json` |
| `HYDROFLUID-32` | Aegis HydroFluid-32 | Consumable / Fluid | `safety_data_sheet_hydraulic_fluid.pdf` (HF32-SDS-06) |

---

## 3. Non-Obvious Entity Resolution Boundaries (Do NOT Merge)

1. **`PS-04` vs `PS-04A`**: Distinct physical sensors. `PS-04A` **SUPERSEDES** `PS-04` as of SW rev 3.2 (ECN-1042). They have different signal conditioning circuits and are NOT form-fit-function replacements. Must NOT be merged as aliases.
2. **`PS-04` / `PS-04A` vs `PS-40`**: Completely distinct sensors in different subsystems (`HPU discharge line` vs `Coolant Loop, Skid B`). Explicitly warned in AEG-CR-700 and `configuration_export.json`.
3. **`P.S.04-A` (`screen_03_diagnostics.png`) -> `PS-04A`**: Punctuation/hyphenation variant of `PS-04A` printed on the physical unit label; same entity.
4. **`PRESSURE XDCR` (`AEG-DWG-W03`) -> `PS-04A`**: Wiring designation mapped explicitly by footnote in `wiring_diagram.pdf` and `AEG-CR-700` (`TB-7`).
5. **`HP unit` (`screen_01_home.png`, `site_survey_notes.docx`) / `Hydraulic Power Pack` (`legacy_manual_v1.html`) / `Hydraulic Unit` (`AEG-GL-700`) -> `HPU`**: All explicitly documented as aliases for `Hydraulic Power Unit` (`AEG-OM-700` Sec 1, `AEG-CR-700`).
