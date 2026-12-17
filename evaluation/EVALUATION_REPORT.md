# Evaluation Report — Phase 14B final run

## Method and interpretation

The original suite preserves all 23 gold questions and answers; the held-out suite contains 26 separately authored questions. The CLI now writes each suite to its requested output. The deterministic rubric checks exact expected status, required fact indicators, expected source sets, entity markers, revision proxies, citations, and abstention. These remain automated rubric outcomes, not independently verified semantic accuracy. Citation coverage means the response returned citations; it does not prove every claim is entailed by the cited passage.

The claim-level review is `independent_claim_review.md`. It inspects all 49 saved responses and 81 claim-evidence records against their cited source locations. That internal review is distinct from an independent engineering/domain expert sign-off. Gold-source review is in `gold_source_audit.md`; gold answers were not modified.

## Latest measured results

| Suite | n | Deterministic answer/rubric accuracy | Evidence precision | Evidence recall | Required fact precision | Required fact recall | Abstention precision / recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original (n=23) | 1.0000 | 0.8333 | 0.9722 | 0.7935 | 0.7935 | 1.0000 / 1.0000 |
| Held-out (n=26) | 1.0000 | 0.7407 | 0.9722 | 0.7244 | 0.7244 | 1.0000 / 1.0000 |

- Citation coverage: 1.0000 original; 1.0000 held-out.
- Claim-support proxy: 1.0000 / 1.0000; this is lexical/source matching, not semantic proof.
- Unsupported claim-rate proxy: 0.0000 / 0.0000; not an independent entailment measure.
- Outcome counts, original: `{"correct": 18, "correct_abstention": 5, "partially_correct": 0, "incorrect": 0, "incorrect_hallucination": 0, "missing_citations": 0}`.
- Outcome counts, held-out: `{"correct": 18, "correct_abstention": 8, "partially_correct": 0, "incorrect": 0, "incorrect_hallucination": 0, "missing_citations": 0}`.
- Independent claim records: 76 Verified, 3 Partially verified, 2 Unsupported citation associations, 0 Contradicted, 0 Unverifiable. The two unsupported records are mappings, not a conclusion that the intended factual statement is false; see H01 in the claim review.

Q05 now cites ECN-1042.pdf, Page 1, Section 1; its latest citation recall is 1.0000. Earlier Q05 citation gaps are superseded by the final run.

## Reproduction

```powershell
.\venv\Scripts\python.exe -m pytest tests\test_aegis_system.py -v
.\venv\Scripts\python.exe scripts\build_knowledge_base.py --reingest
.\venv\Scripts\python.exe scripts\run_evaluation.py
.\venv\Scripts\python.exe scripts\run_evaluation.py --questions evaluation\heldout_questions.json --output evaluation\heldout_results.json
.\venv\Scripts\python.exe scripts\demo.py
```

## Limitations

Evidence precision and required-fact recall are below 1.0 on both suites. Some saved claim mappings are partial or off-target despite broader source support; see Q03, H01, H10, Q12 and the response-level findings. The official-source applicability distinctions are preserved (180 bar below 3.2; 200 bar at/above 3.2); the approximately 175 bar site reading remains low-trust and revision-unknown. OCR uses RapidOCR because Tesseract was not on PATH. No third-party domain expert has signed off on the generated answers. Do not report 100% semantic accuracy.
Question-level generated answers, rationale, exact provenance and per-question limitations are documented in [Question-by-question analysis](QUESTION_BY_QUESTION_ANALYSIS.md).
