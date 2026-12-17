"""FastAPI backend for the Aegis Series-7 Knowledge System."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import DB_PATH
from knowledge.conflict_resolver import resolve_fact_conflicts
from knowledge.schemas import QueryRequest, QueryResponse
from retrieval.answer_engine import AegisQueryEngine
from storage.database import db_session
from storage.repositories import KnowledgeRepository

app = FastAPI(
    title="Aegis Series-7 Knowledge System API",
    version="1.0.0",
    description="Provenance-preserving industrial knowledge ingestion and evidence-first query API.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

_engine: AegisQueryEngine | None = None


def get_engine() -> AegisQueryEngine:
    global _engine
    if _engine is None:
        _engine = AegisQueryEngine()
    return _engine


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "db_exists": DB_PATH.exists()}


@app.post("/query", response_model=QueryResponse)
def query_knowledge(req: QueryRequest) -> QueryResponse:
    return get_engine().answer(
        question=req.question,
        firmware_revision=req.firmware_revision,
        include_low_trust=req.include_low_trust,
    )


@app.get("/stats")
def get_stats() -> dict:
    with db_session(DB_PATH) as conn:
        repo = KnowledgeRepository(conn)
        stats = repo.get_stats()
        _, conflicts = resolve_fact_conflicts(repo.get_all_facts())
        stats["conflicting_fact_groups"] = len(conflicts)
        return stats


@app.get("/documents")
def list_documents() -> list[dict]:
    with db_session(DB_PATH) as conn:
        return KnowledgeRepository(conn).list_documents()


@app.get("/entities")
def list_entities() -> list[dict]:
    with db_session(DB_PATH) as conn:
        return KnowledgeRepository(conn).list_entities()


@app.get("/aliases")
def list_aliases() -> list[dict]:
    with db_session(DB_PATH) as conn:
        return KnowledgeRepository(conn).list_aliases()


@app.get("/facts")
def list_facts() -> list[dict]:
    with db_session(DB_PATH) as conn:
        return KnowledgeRepository(conn).get_all_facts()


@app.get("/relationships")
def list_relationships() -> list[dict]:
    with db_session(DB_PATH) as conn:
        return KnowledgeRepository(conn).get_all_relationships()


@app.get("/revisions")
def list_revisions() -> list[dict]:
    with db_session(DB_PATH) as conn:
        return KnowledgeRepository(conn).list_revisions()


@app.get("/conflicts")
def list_conflicts() -> list[dict]:
    with db_session(DB_PATH) as conn:
        facts = KnowledgeRepository(conn).get_all_facts()
        _, conflicts = resolve_fact_conflicts(facts)
        return [c.model_dump() for c in conflicts]
