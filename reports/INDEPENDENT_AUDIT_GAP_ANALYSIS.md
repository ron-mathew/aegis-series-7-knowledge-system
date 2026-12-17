# Independent Engineering Audit — Initial Gap Analysis

## Confirmed gaps

- `retrieval/answer_engine.py` contains direct question-phrase branches for the original 23 prompts, including explicit answer and abstention text. These branches bypass retrieved evidence and invalidate benchmark accuracy as a generalization measure.
- Intent routing and structured fallback depend on a small list of literal phrases. Semantic retrieval is a fixed top-k and uses a simple trust bonus.
- Evidence ranking counts token substring matches, then the answer engine truncates to 12. This can crowd out source diversity and misses claim-specific support.
- The evaluator scores required facts via answer substring inclusion, counts any expected filename overlap as citation success, and does not require the exact expected response status.
- The reports claim perfect benchmark accuracy while the score method does not test semantic correctness or citation entailment. These values need replacement after corrected runs.
- The builder already supports processed `UnifiedDocument` JSON as an input path and can reset/rebuild SQLite and vectors; raw dataset path is environment-configurable. Idempotency and clean reconstruction still need execution checks.
- `__pycache__`, pytest cache, and generated DB/index files exist in the delivered tree. Existing DB/index/processed artifacts will be preserved during this audit.

## Repair plan

1. Replace benchmark branches with generic intent/entity/predicate guided retrieval, revision filtering, trust-ranked claim synthesis, and unsupported-answer abstention.
2. Improve evidence ranking with normalized query relevance, authority, revision applicability, deduplication, and source diversity; return evidence linked to generated claims.
3. Replace substring-only evaluation with status validation, fact precision/recall, source citation precision/recall, claim support checks, abstention metrics, and entity/revision diagnostics. Clearly label deterministic proxy checks and manual-review limitations.
4. Add 20+ held-out/adversarial cases and tests against the real SQLite/FAISS-backed implementation.
5. Verify raw and processed rebuild paths, idempotency, pytest, both evaluations, and regenerate reports with measured results.

## Final verification status (2026-12-17)

Completed: benchmark-specific answer branches removed; predicate/revision/trust-aware retrieval and premise checks added; 26 held-out questions now cover multi-entity, revision, topology, replacement, low-trust, missing, false-premise, and ambiguous sensor cases. Original gold answers were kept unchanged and source-audited. Raw rebuild completed successfully (20/20); processed rebuilds previously reproduced aggregate counts. Final `pytest` result: 22 passed. Original and held-out deterministic rubric pass rates: 23/23 and 26/26.

Still unresolved: semantic claim entailment and citation correctness are not independently adjudicated by an entailment model or domain expert. The metrics remain deterministic proxies. Expected-source precision (0.7685 original; 0.7009 held-out) and required-fact recall (0.7935 original; 0.7244 held-out) show substantial incompleteness/distractors. A clean isolated dependency installation was not executed; `pip check` reports conflicts in the shared global environment (Gradio vs installed huggingface-hub/Pillow and Streamlit vs Pillow). API endpoints were covered by the current tests, but clean-environment install/rebuild remains unverified. Do not treat the challenge's semantic acceptance criteria as fully established.
