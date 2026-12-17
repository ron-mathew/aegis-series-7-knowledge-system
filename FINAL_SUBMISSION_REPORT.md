# Aegis Phase 14B — Final Submission Report

## Status

The relationship retrieval failure is resolved and verified through tests, live API, and the restarted Streamlit UI. Overall submission acceptance remains **not fully cleared** because separate citation-quality findings and external semantic sign-off remain outstanding.

## Relationship retrieval investigation and repair

SQLite contains the directed, provenance-linked edge `PS-04A --[SUPERSEDES]--> PS-04` in ECN-1042 Section 1, with effective revision 3.2. The failure had two causes: “relationship between” did not route to graph retrieval; and replacement questions retrieved the edge but predicate ranking rejected `replaced` wording against the canonical `SUPERSEDES` label. The evidence builder also exposed only a generated edge triple instead of the persisted source text.

The general fix adds graph intent for pair-relationship questions, requires exact endpoints for pair queries, ranks relationship evidence using its stored provenance passage, and synthesizes the direction and revision from the typed edge. The existing evidence relevance floor was not lowered. PS-04 and PS-04A remain separate entities, never aliases. An unrelated PS-40/IV-21 pair abstains.

- “What is the relationship between PS-04 and PS-04A according to ECN-1042?” → supported; `PS-04A supersedes PS-04 as of software revision 3.2`; citation: ECN-1042.pdf, Page 1, Section 1.
- “Which pressure sensor replaced PS-04?” → same source-grounded relationship answer and citation.
- “What changes were introduced by ECN-1042?” → supported by operator_manual.pdf, Page 1, which directly states the supersession at revision 3.2. ECN-1042 is not cited for this broad query unless selected as supporting evidence.

## Verification

- Clean virtual environment installation: succeeded; `pip check`: no dependency conflicts.
- Full rebuild from originals: 20/20 successful; 21 entities, 53 aliases, 56 facts, 32 relationships, 88 evidence records, 83 chunks.
- SQLite integrity: `ok`; foreign-key check: no violations.
- Pytest: **34 passed**.
- Original deterministic rubric: **23/23 outcomes**, answer/rubric accuracy 1.0000; evidence precision/recall 0.8333/0.9722; required-fact precision/recall 0.7935/0.7935; abstention precision/recall 1.0000/1.0000.
- Held-out deterministic rubric: **26/26 outcomes**, answer/rubric accuracy 1.0000; evidence precision/recall 0.7407/0.9722; required-fact precision/recall 0.7244/0.7244; abstention precision/recall 1.0000/1.0000.
- Both evaluations were rerun after the code changes. Rubric outcomes remain unchanged; these are not independent semantic-accuracy scores.
- The eight-question API demo completed. After restarting both services from the project virtual environment, live API responses matched the in-process engine for all three phrasings. The reloaded Streamlit UI displayed the supported answers and exact source panels for all three queries. Ports 8000/8501 were served by the current project processes.

## Remaining limitations

- The prior 49-response/81-mapping review identifies separate partial or off-target citation associations and response relevance gaps; see `evaluation/independent_claim_review.md`.
- Deterministic rubric outcomes do not establish semantic correctness. No external domain expert has reviewed every claim.
- Evidence precision and required-fact recall are below 1.0.
- OCR uses RapidOCR because Tesseract is not on PATH; visual topology claims require image inspection.
- Corpus-based abstention cannot prove that a specification does not exist outside the supplied documents.
- Q23 remains correctly unanswered: the drawing labels Q1 Main Disconnect and T1 480:120V; the register states Q1 is 480V incoming. Neither proves 400V compatibility.

## Reproduction

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe -m pip check
.\venv\Scripts\python.exe scripts\build_knowledge_base.py --reingest
.\venv\Scripts\python.exe -m pytest tests\test_aegis_system.py -v
.\venv\Scripts\python.exe scripts\run_evaluation.py
.\venv\Scripts\python.exe scripts\run_evaluation.py --questions evaluation\heldout_questions.json --output evaluation\heldout_results.json
.\venv\Scripts\python.exe scripts\demo.py
```

**Acceptance decision:** the relationship retrieval failure is fixed and regression-covered. Overall submission acceptance remains withheld for the separate documented citation-quality issues and missing external domain-expert sign-off.
