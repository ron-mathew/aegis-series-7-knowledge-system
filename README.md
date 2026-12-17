# Aegis Series-7 Knowledge System

**An Evidence-Grounded, Revision-Aware Industrial Knowledge Assistant**

Aegis is an industrial document intelligence system designed to ingest heterogeneous engineering documentation, extract structured knowledge, preserve source provenance, and answer technical questions using evidence-backed retrieval.

It combines format-specific document ingestion, Pydantic intermediate documents, SQLite structured knowledge storage, a complementary FAISS semantic index, FastAPI, and Streamlit.

The system supports entity and relationship retrieval, revision-aware reasoning, source-level evidence tracking, conflict handling, and deterministic abstention when the supplied documentation does not establish the requested information.

---

## 1. Key Features

- **Multi-format ingestion:** Processes engineering documents across 8 formats, including PDF, HTML, DOCX, XLSX, PPTX, JSON, and images.
- **Structured knowledge extraction:** Extracts entities, aliases, facts, relationships, and supporting evidence.
- **Provenance preservation:** Maintains source document references, page or section locations, revision metadata, and evidence excerpts.
- **Entity resolution:** Identifies component references while preserving distinctions between separate engineering entities.
- **Relationship retrieval:** Supports directed relationships such as `SUPERSEDES`, with exact endpoint matching and source-backed evidence.
- **Revision-aware reasoning:** Distinguishes historical specifications from current values based on documented revision boundaries.
- **Hybrid retrieval:** Combines structured database queries, relationship retrieval, and FAISS semantic search.
- **Evidence-grounded answers:** Displays supporting source excerpts and citations.
- **Conflict handling:** Retains conflicting observations while considering source authority and reliability.
- **Deterministic abstention:** Returns `insufficient_evidence` when the available evidence does not establish the requested predicate.
- **Interactive interface:** Provides query, evidence, knowledge exploration, and dataset dashboard views.

---

## 2. System Architecture

The system follows a modular architecture:

```text
             Engineering Documents
                      |
                      v
             Document Ingestion
                      |
          Format-Specific Extractors
                      |
                      v
          Pydantic Unified Documents
                      |
                      v
              Knowledge Extraction
                      |
          +-----------+-----------+
          |           |           |
       Entities     Facts    Relationships
          |           |           |
          +-----------+-----------+
                      |
                      v
              Structured Storage
                   SQLite
                      |
                      +-------------------+
                      |                   |
                      v                   v
              Structured Retrieval   Semantic Index
                                      FAISS
                      |                   |
                      +---------+---------+
                                |
                                v
                       Hybrid Retrieval
                                |
                     Evidence and Provenance
                                |
                                v
                         Answer Engine
                                |
                     +----------+----------+
                     |                     |
                     v                     v
                  FastAPI               Streamlit
```

### Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| Data validation | Pydantic |
| Structured database | SQLite |
| Semantic indexing | FAISS |
| API backend | FastAPI |
| User interface | Streamlit |
| Document processing | Format-specific extraction libraries |
| OCR | RapidOCR |
| Testing | Pytest |

---

## 3. Repository Structure

```text
aegis-knowledge-system/
│
├── api/                    # FastAPI backend
├── ui/                     # Streamlit application
├── ingestion/              # Document extraction and ingestion
├── knowledge/              # Knowledge representation and processing
├── retrieval/              # Query routing and answer generation
├── storage/                # SQLite and repository operations
├── data/                   # Generated data and knowledge resources
├── tests/                  # Automated regression tests
├── evaluation/             # Evaluation datasets, results, and audits
├── scripts/                # Build, evaluation, and demo scripts
├── reports/                # Architecture and extraction reports
│
├── run.py                  # Application launcher
├── requirements.txt        # Python dependencies
├── README.md
└── FINAL_SUBMISSION_REPORT.md
```

---

## 4. Reproducible Setup

### Requirements

- Windows with PowerShell
- Python 3.13
- Original Aegis engineering document dataset, or previously processed UnifiedDocument JSON files
- Internet access for initial dependency installation

### Create a virtual environment

Run these commands from the project root:

```powershell
py -3.13 -m venv .venv

.venv\Scripts\python.exe -m pip install --upgrade pip

.venv\Scripts\python.exe -m pip install -r requirements.txt

.venv\Scripts\python.exe -m pip check
```

### Configure the dataset

Set `AEGIS_DATASET_DIR` to the directory containing the original engineering documents.

Example:

```powershell
$env:AEGIS_DATASET_DIR = "C:\path\to\aegis-dataset"
```

The following environment variables configure generated data and index locations:

| Variable | Purpose |
|---|---|
| `AEGIS_DATASET_DIR` | Original source document directory |
| `AEGIS_DATA_DIR` | Generated data directory |
| `AEGIS_DB_PATH` | SQLite database location |
| `AEGIS_FAISS_PATH` | FAISS index location |
| `AEGIS_FAISS_META_PATH` | FAISS metadata location |

If the original documents are unavailable, the build pipeline can consume previously processed UnifiedDocument JSON files, provided they are available in the expected input location.

---

## 5. Build the Knowledge Base

Run the full ingestion and knowledge-base rebuild:

```powershell
.venv\Scripts\python.exe scripts\build_knowledge_base.py --reingest
```

The rebuild processes the source documents, extracts knowledge, regenerates the SQLite database, and rebuilds the FAISS semantic index.

### Final Rebuild Statistics

| Metric | Result |
|---|---:|
| Source documents processed | 20/20 |
| File formats | 8 |
| Entities | 21 |
| Aliases | 53 |
| Facts | 56 |
| Relationships | 32 |
| Evidence records | 88 |
| Semantic chunks | 83 |

SQLite integrity validation completed successfully, with no foreign-key violations.

---

## 6. Run Tests and Evaluations

### Automated tests

```powershell
.venv\Scripts\python.exe -m pytest tests\test_aegis_system.py -v
```

**Latest reported result: 34 tests passed.**

### Original evaluation

```powershell
.venv\Scripts\python.exe scripts\run_evaluation.py
```

### Held-out evaluation

```powershell
.venv\Scripts\python.exe scripts\run_evaluation.py --questions evaluation\heldout_questions.json --output evaluation\heldout_results.json
```

### API demonstration

```powershell
.venv\Scripts\python.exe scripts\demo.py
```

The demonstration script submits eight representative questions to the local API.

---

## 7. Run the Application

The project includes a launcher that supports separate API and UI processes.

### Start the API

Open a PowerShell terminal in the project root:

```powershell
.venv\Scripts\python.exe run.py api
```

The FastAPI service runs on:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/docs`

### Start the Streamlit UI

Open a second PowerShell terminal in the project root:

```powershell
.venv\Scripts\python.exe run.py ui
```

The Streamlit application runs on:

`http://localhost:8501`

Keep both terminal windows open while using the application.

---

## 8. User Interface

The Streamlit application provides three primary sections.

### Query & Evidence

Allows users to submit natural-language engineering questions and inspect:
- Generated answers.
- Answer status.
- Overall confidence.
- Extraction confidence.
- Entity resolution confidence.
- Evidence confidence.
- Supporting document excerpts.
- Source and location information.
- Missing-information explanations.
- Relevant conflicts.

### Knowledge Explorer

Provides access to extracted entities and structured engineering knowledge.

### Dataset Dashboard

Provides an overview of the ingested dataset and knowledge-base information.

---

## 9. Example Queries

The following questions demonstrate the system's intended capabilities.

### Basic factual retrieval

- What is the current normal operating pressure of the HPU?
- What does alarm A17 indicate?
- What is the function of PS-04A?

### Revision-aware retrieval

- What was the HPU operating pressure before ECN-1042?
- What is the current HPU operating pressure?
- What changes were introduced by ECN-1042?

### Relationship retrieval

- What is the relationship between PS-04 and PS-04A?
- Which pressure sensor replaced PS-04?
- What is the relationship between PS-04 and PS-04A according to ECN-1042?

The expected relationship is:

`PS-04A --[SUPERSEDES]--> PS-04`

PS-04A supersedes PS-04 as of software revision 3.2. The two components remain distinct entities, not aliases.

### Troubleshooting

- What could cause alarm A17?
- What should an operator do if A17 persists for more than 10 seconds?
- Can a partially closed IV-21 cause low hydraulic pressure?

### Conflict handling

- Why do the documents mention both 180 bar and 200 bar?
- Does the site survey confirm the current HPU pressure?
- Is the site survey measurement verified?

### Abstention

- What is the maximum continuous operating temperature of PS-04A?
- What is the calibration interval of the voltage sensor?
- Who approved ECN-1058?
- What is the MTBF of IV-21?
- Is the machine compatible with a three-phase 400V supply?

The system should return `insufficient_evidence` when the supplied documentation does not establish the requested information.

---

## 10. Evaluation Results

Both deterministic rubric evaluation suites completed successfully.

### Original Evaluation

| Metric | Result |
|---|---:|
| Questions | 23 |
| Deterministic rubric outcomes | 23/23 |
| Rubric answer accuracy | 1.0000 |
| Evidence precision | 0.8333 |
| Evidence recall | 0.9722 |
| Required-fact precision | 0.7935 |
| Required-fact recall | 0.7935 |
| Abstention precision | 1.0000 |
| Abstention recall | 1.0000 |

### Held-out Evaluation

| Metric | Result |
|---|---:|
| Questions | 26 |
| Deterministic rubric outcomes | 26/26 |
| Rubric answer accuracy | 1.0000 |
| Evidence precision | 0.7407 |
| Evidence recall | 0.9722 |
| Required-fact precision | 0.7244 |
| Required-fact recall | 0.7244 |
| Abstention precision | 1.0000 |
| Abstention recall | 1.0000 |

**Important:** These are deterministic rubric results, not independent measurements of semantic accuracy. Evidence precision and required-fact recall remain below 1.0.

---

## 11. Independent Claim Review

An independent claim-to-evidence review covered:

- 49 saved response records.
- 81 claim-evidence mappings.

The review classified the mappings as follows:

| Classification | Count |
|---|---:|
| Verified | 76 |
| Partially verified | 3 |
| Unsupported citation associations | 2 |
| Total | 81 |

The review also identified response relevance or answer-scope limitations in Q12, Q17, H19, H22, and H25.

These findings are documented in `evaluation/independent_claim_review.md`.

No external domain-expert sign-off was obtained.

---

## 12. Known Limitations

- **Citation quality:** Some claim-evidence associations remain partial or off-target.
- **Semantic accuracy:** Deterministic evaluation scores do not establish perfect semantic correctness.
- **Evidence precision:** Evidence precision and required-fact recall are below 1.0.
- **Domain validation:** No external industrial domain expert has reviewed every claim.
- **OCR:** RapidOCR is used because Tesseract was unavailable on the validated system PATH.
- **Diagram interpretation:** Visual inspection may still be required for engineering topology and connection claims.
- **Corpus coverage:** An abstention means the supplied documents did not establish a fact; it does not prove that the information does not exist elsewhere.

### Q23: 400V compatibility

The electrical diagram identifies Q1 as the Main Disconnect and T1 as a 480:120V transformer. The Component Register identifies Q1 as the 480V incoming supply.

Neither source establishes compatibility with a three-phase 400V supply. The system therefore correctly abstains.

---

## 13. Reports and Supporting Documentation

Additional project documentation:

| File | Description |
|---|---|
| `FINAL_SUBMISSION_REPORT.md` | Complete technical and submission report |
| `evaluation/EVALUATION_REPORT.md` | Original and held-out evaluation results |
| `evaluation/independent_claim_review.md` | Claim-to-evidence audit |
| `reports/ARCHITECTURE_REPORT.md` | System architecture |
| `reports/EXTRACTION_REPORT.md` | Document extraction and ingestion details |

---

## 14. Final Project Status

| Area | Status |
|---|---|
| Multi-format ingestion | Completed |
| Structured knowledge extraction | Completed |
| Entity and alias resolution | Implemented |
| Relationship retrieval | Fixed and regression-tested |
| Revision-aware retrieval | Implemented |
| Hybrid structured and semantic retrieval | Implemented |
| Evidence provenance | Implemented |
| Conflict handling | Implemented |
| Deterministic abstention | Implemented |
| FastAPI backend | Live-verified |
| Streamlit UI | Live-verified |
| Automated tests | 34 passed |
| Original evaluation | 23/23 rubric outcomes |
| Held-out evaluation | 26/26 rubric outcomes |
| Independent claim review | Completed with documented findings |

**Overall acceptance remains subject to the documented citation-quality limitations and the absence of external domain-expert sign-off.**

Aegis demonstrates a reproducible, evidence-oriented approach to industrial knowledge ingestion and retrieval, with its measured capabilities and limitations explicitly reported.

---
For a source-by-source analysis of the 23 original evaluation answers, see [the question-by-question evaluation analysis](evaluation/QUESTION_BY_QUESTION_ANALYSIS.md).
