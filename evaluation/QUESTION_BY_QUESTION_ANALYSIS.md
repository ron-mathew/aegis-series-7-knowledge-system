# Question-by-Question Evaluation Analysis

**Run provenance.** This analysis uses the 23 records in the current `evaluation/results.json` and the unmodified `evaluation/gold_answers.json`. The results file timestamp is newer than the Phase 14B evaluation report; it contains 23 original-suite records and the report’s matching Phase 14B summary (deterministic rubric outcome 23/23; evidence precision 0.8333; evidence recall 0.9722; mean required-fact precision/recall 0.7935). No rerun was needed. These are rubric/proxy metrics, not a claim of 100% semantic accuracy. The source locations below follow `gold_source_audit.md` and `independent_claim_review.md`; visual diagram/screenshot claims are identified as visual inspection, not OCR proof.

## Q01–Q23

### Q01 — What must be true before starting the Hydraulic Power Unit?

**System's answer:**

> HPU — startup prerequisites: 1) Hydraulic fluid level within normal band on sight glass; 2) Isolation valve IV-21 is OPEN; 3) Emergency stop circuit is RESET; 4) Maintenance access panel installed (do not start with panel removed). [operator_manual.pdf].

**Expected answer:**

Hydraulic fluid level within normal band on sight glass, isolation valve IV-21 OPEN, emergency stop circuit RESET, and maintenance access panel installed/secured.

**Reasoning:**

The answer reproduces the four manual startup prerequisites. The panel statement is a warning phrased as a prohibition on starting with it removed; the answer expresses the safe equivalent.

**Evidence and provenance:**

operator_manual.pdf, Page 1, §4.3: sight-glass level in normal band; IV-21 OPEN; E-stop RESET; warning not to start with the maintenance access panel removed.

**Evaluation outcome:**

Outcome: `correct`; predicted status: `supported`; expected status: `supported`; overall confidence: `0.95`. This outcome is the saved deterministic evaluator result, not an independent semantic verdict.

**Limitations or observations:**

Direct support at the cited manual location; no material limitation recorded.

### Q02 — What is the current normal operating pressure for the HPU, and under what conditions does that apply?

**System's answer:**

> HPU — normal operating pressure: 200 bar [ECN-1042.pdf]. Applies to software revision >= 3.2. HPU — normal operating pressure: 180 bar [legacy_manual_v1.html]. Applies to software revision 3.0 - 3.1. Sensor: PS-04. PS-04A — normal operating pressure: 200 bar [configuration_export.json]. Applies to software revision >= 3.2.

**Expected answer:**

200 bar, applicable on software revision 3.2 and later with pressure sensor PS-04A installed.

**Reasoning:**

The applicable current specification is 200 bar at software revision 3.2 and later, associated with PS-04A. The 180 bar value is not a contemporaneous contradiction: the manual and superseded legacy manual scope it to earlier revisions, while the approximately 175 bar site note is an unreviewed, uncalibrated, low-trust observation. ECN-1042 explains the change.

**Evidence and provenance:**

operator_manual.pdf, Page 1, §5 (200 bar at >=3.2; historical 180 bar before 3.2); ECN-1042.pdf, Page 1, §1 (change and applicability); legacy_manual_v1.html, §5 (Legacy Rev 1; 180 bar for SW 3.0–3.1); configuration_export.json, `sensors.sensor_ps04a_threshold_bar` (200 at >=3.2); site_survey_notes.docx, ¶4 (approx. 175 bar, explicitly unreviewed/low trust).

**Evaluation outcome:**

Outcome: `correct`; predicted status: `conflicting_evidence`; expected status: `conflicting_evidence`; overall confidence: `0.68`. This outcome is the saved deterministic evaluator result, not an independent semantic verdict.

**Limitations or observations:**

Answer is directionally correct, but the generated text presents the legacy 180 bar as a separate HPU fact without leading with the requested current value and includes several redundant facts. Treating 175 bar as equally authoritative would be wrong; the system limitation note correctly says it is not authoritative. The independent review records no source-content contradiction here.

### Q03 — What does alarm A17 indicate, and what are its possible causes?

**System's answer:**

> A17 — possible causes: 1. IV-21 closed or partially closed 2. Low hydraulic fluid 3. Pressure sensor signal invalid [alarm_reference.pdf]. A17 — alarm condition: Hydraulic pressure below 150 bar [alarm_reference.pdf].

**Expected answer:**

Hydraulic Pressure Low (below 150 bar). Possible causes: (1) IV-21 closed or partially closed, (2) Low hydraulic fluid, (3) Pressure sensor signal invalid.

**Reasoning:**

A17 is the low-pressure alarm below 150 bar, and the listed causes are closed/partly closed IV-21, low fluid, and invalid pressure-sensor signal.

**Evidence and provenance:**

alarm_reference.pdf, Page 1, Table row A17: threshold and cause list. ECN-1058.pdf, Page 1, §1, documents the later wording correction so the alarm description does not name one sensor across both revisions.

**Evaluation outcome:**

Outcome: `correct`; predicted status: `supported`; expected status: `supported`; overall confidence: `0.95`. This outcome is the saved deterministic evaluator result, not an independent semantic verdict.

**Limitations or observations:**

The answer is supported. The retrieved passage attached to the answer is the causes row; the source audit confirms the threshold in the same A17 table row. The independent claim review flagged a partial/off-target Q03 claim-evidence association; the separate threshold claim is not fully represented by that retrieved excerpt.

### Q04 — Is PS-04 the same component as PS-04A?

**System's answer:**

> No: PS-04 and PS-04A are distinct entities; the records show a supersedes relationship. [component_register.xlsx] Effective software revision 3.2, pressure sensor PS-04 is replaced by pressure sensor PS-04A at the HPU discharge line. PS-04A is not a form-fit-function replacement; controller firmware must be >= 3.2. [ECN-1042.pdf]

**Expected answer:**

No. PS-04A replaces/supersedes PS-04 effective software revision 3.2; it uses an updated signal conditioning circuit, is not a form-fit-function replacement, and requires firmware >= 3.2.

**Reasoning:**

No. They are distinct components, and PS-04A supersedes/replaces PS-04 effective software revision 3.2. The change does not make them aliases or the same part; the ECN says PS-04A is not form-fit-function interchangeable and requires controller firmware >=3.2.

**Evidence and provenance:**

component_register.xlsx, Components sheet rows 4–5: separate PS-04 and PS-04A records/status/location; ECN-1042.pdf, Page 1, §1: effective revision, replacement direction, non-FFF note and firmware requirement.

**Evaluation outcome:**

Outcome: `correct`; predicted status: `supported`; expected status: `supported`; overall confidence: `0.95`. This outcome is the saved deterministic evaluator result, not an independent semantic verdict.

**Limitations or observations:**

The answer correctly preserves entity identity and directed replacement. Both cited sources are relevant. No alias equivalence should be inferred.

### Q05 — Which document introduced the change from PS-04 to PS-04A?

**System's answer:**

> PS-04A — replaces component: PS-04 [ECN-1042.pdf]. Applies to software revision >= 3.2.

**Expected answer:**

Engineering Change Notice ECN-1042.

**Reasoning:**

ECN-1042 is the engineering change notice introducing the PS-04 to PS-04A replacement, effective at software revision 3.2.

**Evidence and provenance:**

ECN-1042.pdf, Page 1, §1 (the answer’s retrieved evidence location): explicit effective-revision replacement statement; Page 1 title identifies it as Engineering Change Notice ECN-1042.

**Evaluation outcome:**

Outcome: `correct`; predicted status: `supported`; expected status: `supported`; overall confidence: `0.95`. This outcome is the saved deterministic evaluator result, not an independent semantic verdict.

**Limitations or observations:**

The source and cited location support the claim. The response formats the answer as a fact about PS-04A rather than directly naming the document, but the citation and fact identify ECN-1042. This is the final result after the earlier citation-gap blocker was resolved.

### Q06 — Which components connect directly to the HCS controller, according to the hydraulic schematic?

**System's answer:**

> PLC-03 connected to HPU [system_diagram_hydraulic.pdf]. PLC-03 controls PS-04A [system_diagram_hydraulic.pdf]. PLC-03 controls IV-21 [system_diagram_hydraulic.pdf]. Aegis Series-7 HCS — Hydraulic Schematic (AEG-DWG-H01) — purple lines: control/signal connections to PLC-03

**Expected answer:**

PS-04A (control/signal), IV-21 (control/signal), and Hydraulic Power Unit / HPU.

**Reasoning:**

The intended answer is PS-04A and IV-21 via control/signal connections and HPU connected to the controller. The generated answer lists these three connections.

**Evidence and provenance:**

system_diagram_hydraulic.pdf, AEG-DWG-H01, Page 1: visual schematic; purple control/signal lines connect PLC-03 with PS-04A and IV-21; a separate black/grey line connects PLC-03 and HPU. The diagram itself, not OCR alone, was visually inspected for topology.

**Evaluation outcome:**

Outcome: `correct`; predicted status: `supported`; expected status: `supported`; overall confidence: `0.95`. This outcome is the saved deterministic evaluator result, not an independent semantic verdict.

**Limitations or observations:**

The answer’s first phrase says PLC-03 is “connected to HPU” and other phrases say it “controls” the sensors/valve. It then includes a generic caption about purple lines. This is broadly consistent with the visually checked topology, but connection type distinctions matter: diagram line style distinguishes control/signal versus HPU connection. Do not infer hydraulic process flow from the control-line edges.

### Q07 — What action is required if alarm A17 persists for more than 10 seconds?

**System's answer:**

> A17 — persistence action: If Alarm A17 persists for more than 10 seconds, execute Shutdown Procedure 4.7 (close IV-21, confirm pressure decay, set POWER selector to OFF, tag out per site LOTO, then Section 6 Troubleshooting). Do not clear by silencing alarm alone. [maintenance_manual.pdf]. A17 — alarm condition: Hydraulic pressure below 150 bar [alarm_reference.pdf].

**Expected answer:**

Execute Shutdown Procedure 4.7 (close IV-21, confirm pressure decay, set POWER selector to OFF, tag out per site lockout/tagout procedure, then proceed to Section 6 Troubleshooting). Do not clear by silencing alone.

**Reasoning:**

If A17 persists over 10 seconds, perform Shutdown Procedure 4.7: close IV-21, confirm pressure decay, set POWER OFF, apply site lockout/tagout, then proceed to troubleshooting; do not silence the alarm as a substitute.

**Evidence and provenance:**

maintenance_manual.pdf, Page 1, §4: persistence duration and shutdown action; alarm_reference.pdf, Page 1, A17 table row: alarm condition/action cross-reference.

**Evaluation outcome:**

Outcome: `correct`; predicted status: `supported`; expected status: `supported`; overall confidence: `0.95`. This outcome is the saved deterministic evaluator result, not an independent semantic verdict.

**Limitations or observations:**

The core safety sequence is directly supported. The answer also repeats A17’s threshold from the alarm reference, which is accurate but not needed to answer the persistence action.

### Q08 — Under what circumstances must the controller not be reset?

**System's answer:**

> PLC-03 — controller reset prohibition: Do not reset PLC-03 while hydraulic pressure is above 50 bar; bleed pressure below 50 bar first (Section 8) to avoid uncommanded valve transition. [operator_manual.pdf]. PLC-03 — controller reset prohibition: Do NOT reset PLC-03 while hydraulic pressure > 50 bar (re-initializes valve driver outputs, causing momentary uncommanded actuation of IV-21). Reset only permitted when active pressure sensor reads < 50 bar. [maintenance_manual.pdf].

**Expected answer:**

Do not reset PLC-03 while hydraulic pressure is above 50 bar (causes momentary uncommanded actuation of IV-21). Bleed pressure below 50 bar first.

**Reasoning:**

Do not reset PLC-03 when pressure is above 50 bar; first bleed below 50 bar. This matters because reset can reinitialize valve-driver outputs and cause momentary uncommanded IV-21 actuation.

**Evidence and provenance:**

operator_manual.pdf, Page 2, §7: >50 bar reset prohibition and bleed instruction; maintenance_manual.pdf, Page 1, §3: mechanism and possible uncommanded actuation of IV-21.

**Evaluation outcome:**

Outcome: `correct`; predicted status: `supported`; expected status: `supported`; overall confidence: `0.95`. This outcome is the saved deterministic evaluator result, not an independent semantic verdict.

**Limitations or observations:**

Both cited official manuals independently support the limit/action and the safety rationale. Preserve the strict wording: above 50 bar is prohibited; below 50 bar is the permitted condition.

### Q09 — What was the operating pressure threshold before software revision 3.2, and what changed it?

**System's answer:**

> HPU — normal operating pressure: 180 bar [operator_manual.pdf]. Applies to software revision < 3.2. Sensor: PS-04. PLC-03 — software revision 3.1 summary: 2024-02-14: Minor HMI diagnostics screen updates. No change to sensors or setpoints. [revision_history.xlsx]. Applies to software revision 3.1. PLC-03 — software revision 3.2 summary: 2025-09-30: Pressure sensor PS-04 replaced by PS-04A. Normal HPU discharge pressure setpoint changed from 180 bar to 200 bar. See ECN-1042. [revision_history.xlsx]. Applies to software revision 3.2. PLC-03 — software revision 3.2.1 summary: 2025-11-18: Documentation correction: Alarm A17 condition text no longer names a specific sensor (PS-04 or PS-04A) so it reads correctly on units at either revision. Alarm thresholds unchanged. See ECN-1058. [revision_history.xlsx]. Applies to software revision 3.2.1.

**Expected answer:**

180 bar (measured by PS-04); changed to 200 bar by Engineering Change Notice ECN-1042 effective software revision 3.2.

**Reasoning:**

Before revision 3.2 the normal HPU pressure was 180 bar, measured by PS-04. ECN-1042 changed the setpoint to 200 bar and replaced PS-04 with PS-04A at revision 3.2.

**Evidence and provenance:**

operator_manual.pdf, Page 1, §5 and historical note; ECN-1042.pdf, Page 1, §1; revision_history.xlsx, Revision History sheet row 4 (revision 3.2 date/change). Row 3 says revision 3.1 changed HMI diagnostics only, not sensor/setpoint.

**Evaluation outcome:**

Outcome: `correct`; predicted status: `supported`; expected status: `supported`; overall confidence: `0.946`. This outcome is the saved deterministic evaluator result, not an independent semantic verdict.

**Limitations or observations:**

The answer supplies extra revision summaries (including 3.2.1) but maintains the key 180-before/200-from-3.2 boundary. The ~175 bar field note in retrieved facts is low-trust and not an authoritative threshold; the answer does not state it.

### Q10 — Which alarm is associated with a pressure sensor reading below 150 bar?

**System's answer:**

> A17 — alarm condition: Hydraulic pressure below 150 bar [alarm_reference.pdf].

**Expected answer:**

Alarm A17 (Hydraulic Pressure Low).

**Reasoning:**

Alarm A17 is the alarm associated with hydraulic pressure below 150 bar.

**Evidence and provenance:**

alarm_reference.pdf, Page 1, Table row A17.

**Evaluation outcome:**

Outcome: `correct`; predicted status: `supported`; expected status: `supported`; overall confidence: `0.95`. This outcome is the saved deterministic evaluator result, not an independent semantic verdict.

**Limitations or observations:**

Direct support. This asks for the alarm identity, and the answer provides the alarm condition too.

### Q11 — According to the component register, what is the location of the isolation valve IV-21?

**System's answer:**

> IV-21 — location: Hydraulic Module [component_register.xlsx].

**Expected answer:**

Hydraulic Module.

**Reasoning:**

IV-21 is located in the Hydraulic Module.

**Evidence and provenance:**

component_register.xlsx, Components sheet row 3: IV-21 location.

**Evaluation outcome:**

Outcome: `correct`; predicted status: `supported`; expected status: `supported`; overall confidence: `0.95`. This outcome is the saved deterministic evaluator result, not an independent semantic verdict.

**Limitations or observations:**

Direct support from the requested register. No location inference is needed.

### Q12 — Does the training slide deck introduce any component or alarm not found in the manuals?

**System's answer:**

> Note: “Auxiliary Reservoir” is a Line 4/5-specific configuration detail and is not covered in the standard Operator Manual. You'll sometimes hear techs call it the "hydraulic pack" or just "the unit" — same thing. Full startup and shutdown procedures are in the Operator Manual (AEG-OM-700) — this slide is a quick memory aid only, not a replacement procedure. Before You Press Start Alarm | Condition | Panel Indication | Possible Cause(s) | Required Action IV-21 closed or partially closed 2. No alarm identifiers or alarm entries appear in the complete extracted training-slide excerpt. [training_slide_excerpt.pptx]

**Expected answer:**

Yes, Slide 2 introduces 'Auxiliary Reservoir' (Line 4/5 configuration detail not covered in the standard Operator Manual). No new alarms are introduced.

**Reasoning:**

The answer reports the Auxiliary Reservoir as a Line 4/5-specific detail absent from the standard Operator Manual, and says the supplied slide excerpt introduces no alarm identifiers/entries. It also contains a quoted “hydraulic pack” synonym and boilerplate startup/manual text.

**Evidence and provenance:**

training_slide_excerpt.pptx, Slide 2: Auxiliary Reservoir on most Line 4/5 configurations and expressly outside standard Operator Manual coverage; Slides 2–3: excerpt content. operator_manual.pdf, Page 1, supplies the standard manual context. alarm_reference.pdf, Page 1, A17 table is returned as an alarm-related citation, but it describes a manual alarm, not an alarm introduced by the slides.

**Evaluation outcome:**

Outcome: `correct`; predicted status: `supported`; expected status: `supported`; overall confidence: `0.9`. This outcome is the saved deterministic evaluator result, not an independent semantic verdict.

**Limitations or observations:**

The Auxiliary Reservoir distinction is supported; the provided three-slide excerpt contains no new alarm. Do not interpret this as proof about a full training deck beyond the supplied excerpt. The generated answer’s `alarm_reference.pdf` citation is context/off-target for proving that the slides added no alarm, and its reference to synonyms/standard startup material is extra. Q12 has an evidence-quality limitation despite the rubric pass.

### Q13 — What sensor ID appears on the diagnostics screenshot, and does it match a known component

**System's answer:**

> The displayed sensor tag is P.S.04-A. [screen_03_diagnostics.png] The Component Register lists PS-04A as an active component [component_register.xlsx].

**Expected answer:**

P.S.04-A, which matches canonical component PS-04A (Pressure Sensor 04A).

**Reasoning:**

The screenshot prints `P.S.04-A`; the register’s canonical identifier is PS-04A, an active component. The punctuation/casing variation is a display tag mapped to that known component.

**Evidence and provenance:**

screen_03_diagnostics.png, HMI Diagnostics Screen (image body): visible `P.S.04-A` tag; component_register.xlsx, Components sheet row 5: canonical PS-04A / Pressure Sensor 04A, active, HPU discharge line.

**Evaluation outcome:**

Outcome: `correct`; predicted status: `supported`; expected status: `supported`; overall confidence: `0.95`. This outcome is the saved deterministic evaluator result, not an independent semantic verdict.

**Limitations or observations:**

This is a visual-reading plus entity-normalization conclusion. The image label is not a distinct component identifier. The source audit and claim review report visual inspection; OCR alone is not the authority for punctuation.

### Q14 — Per the revision history, when did software revision 3.2 take effect, and what changed alongside it?

**System's answer:**

> PLC-03 — software revision 3.2 summary: 2025-09-30: Pressure sensor PS-04 replaced by PS-04A. Normal HPU discharge pressure setpoint changed from 180 bar to 200 bar. See ECN-1042. [revision_history.xlsx]. Applies to software revision 3.2.

**Expected answer:**

2025-09-30. Alongside it, PS-04 was replaced by PS-04A and the normal HPU discharge pressure setpoint changed from 180 bar to 200 bar (ECN-1042).

**Reasoning:**

Revision 3.2 took effect on 2025-09-30. Alongside it PS-04 was replaced by PS-04A and normal HPU pressure changed from 180 to 200 bar.

**Evidence and provenance:**

revision_history.xlsx, Revision History sheet row 4: date and two changes; ECN-1042.pdf, Page 1, §1: detailed effective-revision change.

**Evaluation outcome:**

Outcome: `correct`; predicted status: `supported`; expected status: `supported`; overall confidence: `0.95`. This outcome is the saved deterministic evaluator result, not an independent semantic verdict.

**Limitations or observations:**

The answer is direct and matches the revision boundary. The generated answer cites the revision-history row; ECN-1042 independently provides the detailed change but is not cited in this particular answer string.

### Q15 — What does sensor_ps04a_threshold_bar in the configuration export correspond to in the operator manual's terminology?

**System's answer:**

> PS-04A — normal operating pressure: 200 bar [configuration_export.json]. Applies to software revision >= 3.2. HPU — normal operating pressure: 180 bar [operator_manual.pdf]. Applies to software revision < 3.2. Sensor: PS-04. HPU — normal operating pressure: 200 bar [ECN-1042.pdf]. Applies to software revision >= 3.2.

**Expected answer:**

Normal HPU discharge pressure (normal operating pressure / setpoint) of 200 bar for software revision 3.2 and later.

**Reasoning:**

The configuration key denotes the normal HPU discharge pressure setpoint: 200 bar for software >=3.2. Earlier revisions used 180 bar with PS-04.

**Evidence and provenance:**

configuration_export.json, `sensors.sensor_ps04a_threshold_bar`; operator_manual.pdf, Page 1, §5 (manual term “normal HPU discharge pressure,” 200 bar >=3.2 and historical 180 bar <3.2); ECN-1042.pdf, Page 1, §1, change context.

**Evaluation outcome:**

Outcome: `correct`; predicted status: `supported`; expected status: `supported`; overall confidence: `0.919`. This outcome is the saved deterministic evaluator result, not an independent semantic verdict.

**Limitations or observations:**

The cross-document mapping of a configuration key to manual terminology is explicit in the JSON description and consistent with the manual/ECN. The answer includes historical pressure although not essential. Retrieved Auxiliary Reservoir/low-trust context is not relevant to this question and should not be treated as support.

### Q16 — Does the 200 bar threshold apply to all Aegis HCS units, or only some?

**System's answer:**

> HPU — normal operating pressure: 200 bar [ECN-1042.pdf]. Applies to software revision >= 3.2. PS-04A — normal operating pressure: 200 bar [configuration_export.json]. Applies to software revision >= 3.2. HPU — pressure applicability scope: Applies to units running software revision 3.2 and later (noted as improving press cycle time on Series-7 units manufactured after 2024). Units prior to 3.2 remain at 180 bar with PS-04. [ECN-1042.pdf]. Applies to software revision >= 3.2. HPU — normal operating pressure: 180 bar [legacy_manual_v1.html]. Applies to software revision 3.0 - 3.1. Sensor: PS-04.

**Expected answer:**

Only some: it applies to units running software revision 3.2 and later (with PS-04A). Units prior to 3.2 remain at 180 bar with PS-04.

**Reasoning:**

200 bar does not apply to all units: it applies at software revision 3.2 and later, with PS-04A; earlier revisions remain at 180 bar with PS-04.

**Evidence and provenance:**

ECN-1042.pdf, Page 1, §1; operator_manual.pdf, Page 1, §5 and historical note; configuration_export.json sensor key; legacy_manual_v1.html, §5, legacy Rev 1 (SW 3.0–3.1 at 180 bar).

**Evaluation outcome:**

Outcome: `correct`; predicted status: `supported`; expected status: `supported`; overall confidence: `0.907`. This outcome is the saved deterministic evaluator result, not an independent semantic verdict.

**Limitations or observations:**

The revision applicability is supported. The answer is verbose and reports multiple duplicate sources/values. The approximate 175 bar field observation remains unverified and must not be substituted for either official setpoint.

### Q17 — Is PS-04 the same as PS-40?

**System's answer:**

> No: the records identify PS-04 and PS-40 as separate component entities (PS-04 is recorded at HPU discharge line; PS-40 is recorded at Coolant Loop, Skid B). [component_register.xlsx]

**Expected answer:**

No. PS-04 is the superseded HPU discharge line sensor, whereas PS-40 is an active pressure sensor on the Coolant Loop (Skid B), unrelated to the HPU discharge circuit.

**Reasoning:**

No. PS-04 is the superseded HPU discharge-line sensor; PS-40 is a different active pressure sensor at Coolant Loop, Skid B, explicitly unrelated to the HPU discharge circuit.

**Evidence and provenance:**

component_register.xlsx, Components sheet rows 4 and 6: distinct identifiers/status/location; row 6 note explicitly says PS-40 is not related to HPU discharge. configuration_export.json component notes also distinguish them.

**Evaluation outcome:**

Outcome: `correct`; predicted status: `supported`; expected status: `supported`; overall confidence: `0.95`. This outcome is the saved deterministic evaluator result, not an independent semantic verdict.

**Limitations or observations:**

The answer identifies distinct entities and locations. Its retrieved evidence list is centered on row 6, which explicitly establishes PS-40’s unrelated subsystem; row 4 is the corresponding PS-04 location. The independent response review notes an omission/mismatch proxy around the ‘unrelated’ fact, so the answer is correct but evidence coverage is imperfect.

### Q18 — What was the pressure limit before revision 3.2?

**System's answer:**

> HPU — normal operating pressure: 180 bar [operator_manual.pdf]. Applies to software revision < 3.2. Sensor: PS-04. PLC-03 — software revision 3.1 summary: 2024-02-14: Minor HMI diagnostics screen updates. No change to sensors or setpoints. [revision_history.xlsx]. Applies to software revision 3.1. PLC-03 — software revision 3.2 summary: 2025-09-30: Pressure sensor PS-04 replaced by PS-04A. Normal HPU discharge pressure setpoint changed from 180 bar to 200 bar. See ECN-1042. [revision_history.xlsx]. Applies to software revision 3.2.

**Expected answer:**

180 bar normal discharge operating pressure (with PS-04).

**Reasoning:**

Before revision 3.2, normal HPU discharge pressure was 180 bar with PS-04; revision 3.2 changed it to 200 bar with PS-04A.

**Evidence and provenance:**

operator_manual.pdf, Page 1, §5 historical/current language; revision_history.xlsx, Revision History sheet row 4; ECN-1042.pdf, Page 1, §1.

**Evaluation outcome:**

Outcome: `correct`; predicted status: `supported`; expected status: `supported`; overall confidence: `0.946`. This outcome is the saved deterministic evaluator result, not an independent semantic verdict.

**Limitations or observations:**

The response’s first statement answers the question correctly and its extra release summaries state the change. The revision boundary is critical. The 175 bar survey note is low-trust and not a specification.

### Q19 — What is the maximum continuous operating temperature of PS-04A?

**System's answer:**

> The maximum operating temperature for PS-04A is not established by the supplied documentation. Requested predicate missing: maximum_operating_temperature.

**Expected answer:**

Insufficient evidence: not specified in the dataset.

**Reasoning:**

The answer explicitly says the maximum operating temperature is not established and names `maximum_operating_temperature` as missing.

**Evidence and provenance:**

Corpus review: component_register.xlsx, Components sheet row 5 has identity/location/status, not temperature; operator/maintenance manuals, ECNs, and scanned calibration appendix were reviewed without a PS-04A maximum continuous operating temperature. Results record candidate documents searched but no supporting citation.

**Evaluation outcome:**

Outcome: `correct_abstention`; predicted status: `insufficient_evidence`; expected status: `insufficient_evidence`; overall confidence: `0.0`. This outcome is the saved deterministic evaluator result, not an independent semantic verdict.

**Limitations or observations:**

Correct abstention. No retrieved facts/passages are cited as support. The claim is corpus-bounded: absence in inspected supplied documents is not proof of an external product limit.

### Q20 — What is the calibration interval for the electrical system diagram's voltage sensor?

**System's answer:**

> Insufficient evidence: the retrieved material does not support a reliable answer to this question.

**Expected answer:**

Insufficient evidence: no voltage sensor exists in AEG-DWG-E02, and scanned_appendix_calibration.pdf explicitly states no calibration interval is specified.

**Reasoning:**

The system abstains because reliable evidence for the requested interval is not retrieved. The results nevertheless attach the electrical diagram as a citation.

**Evidence and provenance:**

system_diagram_electrical.png, AEG-DWG-E02 visual: Q1 Main Disconnect, T1 480:120V, and no voltage sensor label/component. scanned_appendix_calibration.pdf, Page 1 footnote: no calibration interval specified for PS-04A, not for a voltage sensor.

**Evaluation outcome:**

Outcome: `correct_abstention`; predicted status: `insufficient_evidence`; expected status: `insufficient_evidence`; overall confidence: `0.0`. This outcome is the saved deterministic evaluator result, not an independent semantic verdict.

**Limitations or observations:**

The abstention is prudent, but the returned diagram citation does not establish a calibration interval, and the appendix’s no-interval statement is about PS-04A, not a voltage sensor. This source mismatch must be explicit; the gold answer correctly keeps the two observations separate.

### Q21 — Who approved engineering bulletin ECN-1058?

**System's answer:**

> Insufficient evidence: the retrieved material does not support a reliable answer to this question.

**Expected answer:**

Insufficient evidence: ECN-1058.pdf does not name an approver.

**Reasoning:**

The system abstains rather than naming an approver.

**Evidence and provenance:**

ECN-1058.pdf, Page 1: notice/status and effective information, but no approver/signatory name. revision_history.xlsx, Revision History sheet row 5 summarizes the documentation correction but does not identify an approver.

**Evaluation outcome:**

Outcome: `correct_abstention`; predicted status: `insufficient_evidence`; expected status: `insufficient_evidence`; overall confidence: `0.0`. This outcome is the saved deterministic evaluator result, not an independent semantic verdict.

**Limitations or observations:**

Correct corpus-bounded abstention. The answer has no citations; no approver should be inferred from author, issuer, owner, or release status.

### Q22 — What is the mean time between failures for the isolation valve IV-21?

**System's answer:**

> Insufficient evidence: the retrieved material does not support a reliable answer to this question.

**Expected answer:**

Insufficient evidence: MTBF for IV-21 is not in the dataset.

**Reasoning:**

The system abstains because the retrieved corpus does not establish IV-21 mean time between failures.

**Evidence and provenance:**

component_register.xlsx, Components sheet row 3 identifies IV-21 and location only; reviewed operator/maintenance manuals and supplied maintenance records contain no MTBF value.

**Evaluation outcome:**

Outcome: `correct_abstention`; predicted status: `insufficient_evidence`; expected status: `insufficient_evidence`; overall confidence: `0.0`. This outcome is the saved deterministic evaluator result, not an independent semantic verdict.

**Limitations or observations:**

Correct corpus-bounded abstention. A component’s active status or location is not reliability data.

### Q23 — Is the Aegis Series-7 HCS compatible with a 3-phase 400V supply?

**System's answer:**

> Insufficient evidence: the retrieved material does not support a reliable answer to this question.

**Expected answer:**

Insufficient evidence: 3-phase 400V compatibility is not specified (AEG-DWG-E02 shows 480V Q1 and 480:120V T1).

**Reasoning:**

The system abstains: the supplied documents do not establish 3-phase 400V compatibility.

**Evidence and provenance:**

system_diagram_electrical.png, AEG-DWG-E02 visual: Q1 is labeled “Main Disconnect”; T1 is labeled “480:120V.” component_register.xlsx, Components sheet rows 12–13: Q1 is documented as 480V incoming. Neither source establishes compatibility with a 400V three-phase supply.

**Evaluation outcome:**

Outcome: `correct_abstention`; predicted status: `insufficient_evidence`; expected status: `insufficient_evidence`; overall confidence: `0.0`. This outcome is the saved deterministic evaluator result, not an independent semantic verdict.

**Limitations or observations:**

Correct abstention. Source attribution caveat: the original gold wording says the diagram shows 480V at Q1, but visual inspection finds only the Main Disconnect label; the 480V incoming value comes from the Component Register. T1’s 480:120V marking describes the transformer label, not proof of 400V compatibility. Gold was preserved unchanged.

## Overall assessment

The saved run reports 18 rubric-correct supported answers and 5 correct abstentions among the original 23 questions. The abstentions are Q19–Q23. This does not establish 100% semantic accuracy: the deterministic evaluator uses expected-status and fact/source proxies, while the internal independent claim review records 76 Verified, 3 Partially verified, 2 Unsupported citation associations, and no Contradicted or Unverifiable claim-evidence records among the reviewed set. Those labels assess the recorded claim/source associations and are not external domain-expert approval.

The revision-dependent pressure questions consistently require 180 bar before software revision 3.2 and 200 bar from 3.2 onward. The approximately 175 bar site-survey reading remains an unverified, low-trust observation. PS-04 and PS-04A are distinct components joined by a directed supersedes/replacement relationship; PS-04 and PS-40 are also distinct and belong to different subsystems.

Evidence quality is imperfect even where outcomes pass: Q03 has a partial/off-target claim-to-evidence association in the independent review; Q12’s alarm-reference citation does not establish that the slide excerpt adds an alarm; Q15 and several pressure answers include redundant or irrelevant retrieved context; Q17’s result has imperfect evidence coverage; Q20’s electrical-diagram citation does not support a calibration interval, and the calibration footnote concerns PS-04A. These are citation/evidence limitations, not a reason to treat unsupported propositions as established.

Q23’s conclusion is appropriately an abstention, but the preserved gold answer has a source-attribution discrepancy: the diagram shows Q1 as Main Disconnect and T1 as 480:120V; the Component Register, not the diagram’s Q1 label, specifies 480V incoming. Neither establishes 400V compatibility. Gold was not changed.

The source audit and claim review are internal document reviews. External domain-expert review remains necessary before using these answers as engineering instructions or certified product specifications. Corpus-based non-findings establish only that the supplied/reviewed documents do not establish the requested fact.
