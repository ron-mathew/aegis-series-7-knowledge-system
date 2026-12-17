# Original Gold Answers — Source Review

Reviewed against supplied source files on 2026-12-17. Gold file was not modified (SHA-256 `878c13e637a83fe60d2518518bb9cf14e55f89a90f528572c78694b1cc2f60f3`). PDF pages and key diagram/image sources were visually inspected. Negative answers are corpus-bounded; they cannot prove universal absence.

| ID | Gold status | Source and location | Source statement checked | Support | Review finding |
|---|---|---|---|---|---|

| Q01 | supported | operator_manual.pdf p.1 §4.3 | Fluid level within sight-glass band; IV-21 OPEN; E-stop RESET; access panel secured. | Direct | Supported; all four checks and warning visually inspected. |
| Q02 | conflicting_evidence | operator_manual.pdf p.1 §5; ECN-1042 p.1 §1; site_survey_notes.docx ¶4 | Manual/ECN state 200 bar at SW >=3.2; ECN says <3.2 retains 180 bar; survey reports ~175 from uncalibrated gauge. | Direct with applicability | Supported; conflict status is justified by preserved low-trust and historical values. |
| Q03 | supported | alarm_reference.pdf p.1 Table A17; ECN-1058 p.1 §1 | A17 is pressure below 150 bar; causes list IV-21 closed, low fluid, invalid sensor; active sensor varies with revision. | Direct | Supported. |
| Q04 | supported | component_register.xlsx Components rows 4-5; ECN-1042 p.1 §1 | Separate PS-04 and PS-04A entries; PS-04A replaces PS-04 at rev 3.2 and is not FFF. | Direct + relation | Supported; replacement does not imply identity. |
| Q05 | supported | ECN-1042.pdf p.1 title and §1 | ECN-1042 title names PS-04 -> PS-04A replacement and pressure update. | Direct | Supported. |
| Q06 | supported | system_diagram_hydraulic.pdf p.1 AEG-DWG-H01 (visual inspection) | Purple lines run PLC-03 to PS-04A and IV-21; PLC-03 is also connected by a black line to HPU. | Direct visual | Supported. OCR alone misses line colors/topology; visual review confirms. |
| Q07 | supported | maintenance_manual.pdf p.1 §4; alarm_reference.pdf p.1 Table A17 | If A17 persists >10s, execute Shutdown Procedure 4.7; close IV-21, confirm decay, POWER OFF, tag out, then troubleshoot. | Direct | Supported. |
| Q08 | supported | operator_manual.pdf p.2 §7; maintenance_manual.pdf p.1 §3 | Do not reset PLC-03 above 50 bar; bleed below 50 bar; maintenance manual explains possible IV-21 actuation. | Direct | Supported; two sources are consistent, not a substantive conflict. |
| Q09 | supported | operator_manual.pdf p.1 §5; ECN-1042.pdf p.1 §1; revision_history.xlsx row 4 | 180 bar before 3.2; ECN-1042 changes setpoint to 200 bar effective rev 3.2. | Direct | Supported. |
| Q10 | supported | alarm_reference.pdf p.1 Table A17 | A17 condition is hydraulic pressure below 150 bar. | Direct | Supported. |
| Q11 | supported | component_register.xlsx Components row 3 | IV-21 location is Hydraulic Module. | Direct | Supported. |
| Q12 | supported | training_slide_excerpt.pptx slides 2-3; operator_manual.pdf p.1 | Slide 2 names Auxiliary Reservoir as Line 4/5-specific and not covered by Operator Manual. No alarm is introduced in the three-slide excerpt. | Direct comparison + document-scope absence | Supported for supplied excerpt; absence conclusion is limited to this excerpt, not the full training deck. |
| Q13 | supported | screen_03_diagnostics.png visual; component_register.xlsx row 5 | Screen visibly prints P.S.04-A; register canonical ID is PS-04A. | Direct visual + entity normalization | Supported. |
| Q14 | supported | revision_history.xlsx row 4; ECN-1042.pdf p.1 §1 | Rev 3.2 release date 2025-09-30; PS-04 -> PS-04A; pressure 180 -> 200 bar. | Direct | Supported. |
| Q15 | supported | configuration_export.json sensors.sensor_ps04a_threshold_bar; operator_manual.pdf p.1 §5 | JSON key value 200, corresponds to normal HPU discharge pressure; manual calls it normal HPU discharge pressure and says 200 bar for rev >=3.2. | Direct cross-document mapping | Supported. |
| Q16 | supported | ECN-1042.pdf p.1 §1; operator_manual.pdf p.1 §5 | 200 bar applies >=3.2 with PS-04A; earlier revisions retain 180 bar with PS-04. | Direct | Supported. |
| Q17 | supported | component_register.xlsx rows 4 and 6; configuration_export.json component notes | PS-04 at HPU discharge line, superseded; PS-40 active at Coolant Loop, Skid B, explicitly unrelated. | Direct | Supported. |
| Q18 | supported | operator_manual.pdf p.1 §5; ECN-1042.pdf p.1 §1 | Pre-3.2 normal pressure was 180 bar using PS-04. | Direct | Supported. |
| Q19 | insufficient_evidence | No rating in component register, manuals, ECNs, or calibration record reviewed | No maximum continuous operating temperature is stated for PS-04A. | Absence after corpus review | Expected abstention is reasonable; absence cannot be proven from a finite corpus beyond the reviewed sources. |
| Q20 | insufficient_evidence | system_diagram_electrical.png visual; scanned_appendix_calibration.pdf p.1 footnote | Electrical diagram has no voltage sensor; appendix explicitly says no calibration interval is specified for PS-04A. | Direct visual + explicit absence | Supported abstention. The appendix statement is for PS-04A, not a voltage sensor. |
| Q21 | insufficient_evidence | ECN-1058.pdf p.1 | ECN lists status Released and effective immediately; no approver/signatory name appears. | Absence after page review | Expected abstention is reasonable. |
| Q22 | insufficient_evidence | Component register and operator/maintenance manuals reviewed | No MTBF value for IV-21 appears in the supplied documentation reviewed. | Absence after corpus review | Expected abstention is reasonable. |
| Q23 | insufficient_evidence | system_diagram_electrical.png visual; component_register.xlsx rows 12-13 | Diagram labels Q1 Main Disconnect and T1 480:120V; component register specifies Q1 480V incoming. No 400V compatibility statement appears. | Direct configuration + unsupported compatibility | Expected abstention is correct. Gold wording overstates that the drawing itself documents a 480V Q1; that value is in the Component Register, not on the diagram Q1 label. |

## Gold-data discrepancies

- Q23 expected answer says the electrical schematic shows 480V at Q1. Visual inspection shows Q1 labeled “Main Disconnect” without a voltage value; Component Register row 12 supplies “480V incoming disconnect.” The expected conclusion (400V compatibility unspecified) is supported, but the attribution to the schematic should be corrected only through a documented gold-data review. Gold remains unchanged in this run.
- Q20 correctly abstains, but the explicit “no calibration interval” note concerns PS-04A; the separate “no voltage sensor” observation comes from the electrical drawing. Keep these two claims and sources distinct.
- Q12’s “no new alarms” is valid only as a statement about the supplied three-slide excerpt, not the full training deck.
