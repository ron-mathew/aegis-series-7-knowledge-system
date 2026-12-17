"""Graph retriever over explicit SQLite relationship edges."""

from __future__ import annotations

import sqlite3
import re
from typing import Any

from storage.repositories import KnowledgeRepository


def retrieve_graph(
    conn: sqlite3.Connection,
    entity_ids: list[str],
    hops: int = 1,
    question: str = "",
) -> list[dict[str, Any]]:
    repo = KnowledgeRepository(conn)
    if not entity_ids:
        if any(w in question.lower() for w in ("connect", "connection", "diagram", "schematic", "topology", "wiring", "purple line")):
            rels = repo.get_all_relationships()
            terms = {w for w in question.lower().replace("?", "").split() if len(w) > 3}
            files = {r.get("filename", "") for r in rels}
            domains = terms & {"hydraulic", "electrical", "wiring", "training", "survey", "alarm", "operator", "maintenance", "calibration"}
            matched = [r for r in rels if (domains & set(re.sub(r"[^a-z0-9]", " ", str(r.get("filename", "")).lower()).split()) if domains else terms & set(re.sub(r"[^a-z0-9]", " ", str(r.get("filename", "")).lower()).split()))]
            return matched or rels
        return []

    visited_nodes = set(entity_ids)
    frontier = set(entity_ids)
    collected: dict[str, dict[str, Any]] = {}

    for _ in range(hops):
        next_frontier: set[str] = set()
        for nid in frontier:
            rels = repo.get_relationships_for_entity(nid)
            for r in rels:
                collected[r["relationship_id"]] = r
                for end in (r["source_entity_id"], r["target_entity_id"]):
                    if end not in visited_nodes:
                        visited_nodes.add(end)
                        next_frontier.add(end)
        frontier = next_frontier
        if not frontier:
            break

    return list(collected.values())
