# Architecture Report — Final Submission Hardening

## Preserved architecture

The implementation was repaired in place. Format-specific extractors and Pydantic intermediate documents feed SQLite, which remains the source of truth for documents, entities, aliases, facts, relationships, revisions, and evidence. FAISS over `all-MiniLM-L6-v2` is complementary semantic retrieval. FastAPI serves query and knowledge endpoints; Streamlit provides query/evidence panels, conflict views, and a knowledge explorer.

The answer engine uses query intent, entity and predicate identification, structured/graph/semantic retrieval, revision applicability, conflict handling, premise validation, claim-to-evidence mapping, and deterministic abstention. No benchmark-specific answer branches were introduced.

## Reproducibility and data integrity

A clean virtual environment installed `requirements.txt`; `pip check` returned no dependency conflicts. Full reingestion rebuilt SQLite and FAISS from the configured originals: 20/20 successful documents, 21 entities, 53 aliases, 56 facts, 32 relationships, 88 evidence records, and 83 chunks. SQLite `PRAGMA integrity_check` returned `ok`; foreign-key check returned no rows. Rebuild supports original files via `AEGIS_DATASET_DIR` and processed UnifiedDocument JSON as a fallback.

## Relationship retrieval fix

The stored edge is `PS-04A --[SUPERSEDES]--> PS-04`, sourced from ECN-1042 Section 1, with `effective_revision=3.2`. Query planning now routes natural-language pair relationship questions to graph retrieval. Replacement wording is matched against the typed edge while preserving its direction. Relationship retrieval carries the persisted source passage rather than only a synthetic identifier triple. Exact pair constraints exclude unrelated edges. The existing relevance floor is unchanged; the source passage supplies the query relevance signal.

The direct responses now say `PS-04A supersedes PS-04 as of software revision 3.2` and cite ECN-1042.pdf, Page 1, Section 1. The broad ECN question continues to cite operator_manual.pdf, Page 1, whose passage directly states the revision-dependent supersession. The unrelated PS-40/IV-21 pair abstains.

## Verification

- Regression suite: 34 passed.
- Original deterministic rubric: 23/23 expected outcomes; held-out: 26/26 expected outcomes.
- Live API matched the in-process engine on answer, status, and exact evidence for all three relationship query phrasings.
- The eight-question API demo completed.
- The restarted Streamlit UI rendered all three query results and their source panels.
- API and Streamlit were restarted from the project virtual environment; listeners on ports 8000/8501 corresponded to the current project launch commands.

## Engineering caveats

Automated rubric scores are not semantic accuracy. The claim review records incomplete or off-target citation associations and answer relevance gaps. Visual diagrams require visual review for topology. Q23's image labels Q1 “Main Disconnect” and T1 “480:120V”; the 480V incoming value comes from Component Register row 12. Neither source establishes 400V compatibility. No external domain expert has signed off, so overall semantic acceptance remains withheld.
