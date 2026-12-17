"""SQLite database initialization and connection management."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from contextlib import contextmanager
from typing import Iterator

from config import DB_PATH


SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS documents (
    document_id TEXT PRIMARY KEY,
    filename TEXT NOT NULL,
    document_type TEXT NOT NULL,
    document_number TEXT,
    revision TEXT,
    publication_date TEXT,
    effective_date TEXT,
    trust_level TEXT NOT NULL,
    file_hash TEXT NOT NULL,
    extraction_method TEXT NOT NULL,
    extraction_status TEXT NOT NULL CHECK (extraction_status IN ('success', 'partial', 'failed')),
    metadata_json TEXT NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS entities (
    entity_id TEXT PRIMARY KEY,
    canonical_name TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    description TEXT,
    location TEXT,
    lifecycle_status TEXT NOT NULL DEFAULT 'Active',
    metadata_json TEXT NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS aliases (
    alias_id TEXT PRIMARY KEY,
    entity_id TEXT NOT NULL,
    original_identifier TEXT NOT NULL,
    normalized_identifier TEXT NOT NULL,
    resolution_method TEXT NOT NULL,
    resolution_confidence REAL NOT NULL CHECK (resolution_confidence >= 0.0 AND resolution_confidence <= 1.0),
    supporting_evidence TEXT NOT NULL,
    FOREIGN KEY (entity_id) REFERENCES entities(entity_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS unresolved_aliases (
    unresolved_id TEXT PRIMARY KEY,
    original_identifier TEXT NOT NULL,
    normalized_identifier TEXT NOT NULL,
    candidate_entity_ids_json TEXT NOT NULL DEFAULT '[]',
    source_document_id TEXT NOT NULL,
    source_location TEXT NOT NULL,
    reason TEXT NOT NULL,
    FOREIGN KEY (source_document_id) REFERENCES documents(document_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS facts (
    fact_id TEXT PRIMARY KEY,
    subject_entity_id TEXT NOT NULL,
    predicate TEXT NOT NULL,
    object_value TEXT NOT NULL,
    value_type TEXT NOT NULL DEFAULT 'string',
    unit TEXT,
    valid_from TEXT,
    valid_to TEXT,
    applicable_revision TEXT,
    firmware_scope TEXT,
    source_document_id TEXT NOT NULL,
    source_location TEXT NOT NULL,
    extraction_method TEXT NOT NULL,
    extraction_confidence REAL NOT NULL DEFAULT 1.0 CHECK (extraction_confidence >= 0.0 AND extraction_confidence <= 1.0),
    verification_status TEXT NOT NULL DEFAULT 'verified',
    FOREIGN KEY (subject_entity_id) REFERENCES entities(entity_id) ON DELETE CASCADE,
    FOREIGN KEY (source_document_id) REFERENCES documents(document_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS relationships (
    relationship_id TEXT PRIMARY KEY,
    source_entity_id TEXT NOT NULL,
    relationship_type TEXT NOT NULL,
    target_entity_id TEXT NOT NULL,
    source_document_id TEXT NOT NULL,
    source_location TEXT NOT NULL,
    confidence REAL NOT NULL DEFAULT 1.0 CHECK (confidence >= 0.0 AND confidence <= 1.0),
    metadata_json TEXT NOT NULL DEFAULT '{}',
    FOREIGN KEY (source_entity_id) REFERENCES entities(entity_id) ON DELETE CASCADE,
    FOREIGN KEY (target_entity_id) REFERENCES entities(entity_id) ON DELETE CASCADE,
    FOREIGN KEY (source_document_id) REFERENCES documents(document_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS evidence (
    evidence_id TEXT PRIMARY KEY,
    fact_id TEXT,
    relationship_id TEXT,
    document_id TEXT NOT NULL,
    page_number INTEGER,
    section TEXT,
    table_name TEXT,
    row_number INTEGER,
    column_name TEXT,
    slide_number INTEGER,
    bounding_box_json TEXT,
    raw_text TEXT NOT NULL,
    extraction_method TEXT NOT NULL,
    verification_status TEXT NOT NULL DEFAULT 'verified',
    FOREIGN KEY (fact_id) REFERENCES facts(fact_id) ON DELETE CASCADE,
    FOREIGN KEY (relationship_id) REFERENCES relationships(relationship_id) ON DELETE CASCADE,
    FOREIGN KEY (document_id) REFERENCES documents(document_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS revision_timeline (
    revision_id TEXT PRIMARY KEY,
    software_revision TEXT NOT NULL,
    release_date TEXT,
    summary_of_changes TEXT NOT NULL,
    related_documents TEXT,
    status TEXT NOT NULL DEFAULT 'released',
    source_document_id TEXT NOT NULL,
    FOREIGN KEY (source_document_id) REFERENCES documents(document_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS document_chunks (
    chunk_id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL,
    chunk_index INTEGER NOT NULL,
    source_location TEXT NOT NULL,
    text TEXT NOT NULL,
    trust_level TEXT NOT NULL,
    revision TEXT,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    FOREIGN KEY (document_id) REFERENCES documents(document_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_aliases_norm ON aliases(normalized_identifier);
CREATE INDEX IF NOT EXISTS idx_aliases_orig ON aliases(original_identifier);
CREATE INDEX IF NOT EXISTS idx_facts_subject ON facts(subject_entity_id);
CREATE INDEX IF NOT EXISTS idx_facts_predicate ON facts(predicate);
CREATE INDEX IF NOT EXISTS idx_rel_source ON relationships(source_entity_id);
CREATE INDEX IF NOT EXISTS idx_rel_target ON relationships(target_entity_id);
CREATE INDEX IF NOT EXISTS idx_evidence_fact ON evidence(fact_id);
CREATE INDEX IF NOT EXISTS idx_chunks_doc ON document_chunks(document_id);
"""


def get_connection(db_path: Path | str | None = None) -> sqlite3.Connection:
    path = Path(db_path) if db_path else DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def db_session(db_path: Path | str | None = None) -> Iterator[sqlite3.Connection]:
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path | str | None = None, reset: bool = False) -> Path:
    path = Path(db_path) if db_path else DB_PATH
    if reset and path.exists():
        path.unlink()
    with db_session(path) as conn:
        conn.executescript(SCHEMA_SQL)
    return path
