"""Structured SQLite retriever for facts, entity profiles, aliases, and revision timeline."""

from __future__ import annotations

import sqlite3
import re
from typing import Any

from storage.repositories import KnowledgeRepository


def retrieve_structured(
    conn: sqlite3.Connection,
    entity_ids: list[str],
    question: str,
    include_low_trust: bool = True,
    requested_predicates: list[str] | None = None,
    constraints: list[str] | None = None,
) -> dict[str, Any]:
    repo = KnowledgeRepository(conn)
    facts: list[dict[str, Any]] = []
    entities: list[dict[str, Any]] = []
    aliases: list[dict[str, Any]] = []

    all_entities = {e["entity_id"]: e for e in repo.list_entities()}
    all_aliases = repo.list_aliases()

    for eid in entity_ids:
        if eid in all_entities:
            entities.append(all_entities[eid])
        efacts = repo.get_facts_for_entity(eid)
        if not include_low_trust:
            efacts = [f for f in efacts if f.get("trust_level") != "low_trust_observation"]
        facts.extend(efacts)
        aliases.extend([a for a in all_aliases if a["entity_id"] == eid])

    # Keyword-based fallback on facts if no entity matched or question is about revision history / config / calibration
    q_lower = question.lower()
    if not entity_ids or any(k in q_lower for k in ("revision", "pressure", "threshold", "calibration", "reset", "alarm", "training", "400v", "approved")):
        all_facts = repo.get_all_facts()
        seen_ids = {f["fact_id"] for f in facts}
        keywords = [w for w in q_lower.replace("?", "").split() if len(w) > 3 or w.strip(".,") .isdigit()]
        for f in all_facts:
            if f["fact_id"] in seen_ids:
                continue
            if not include_low_trust and f.get("trust_level") == "low_trust_observation":
                continue
            blob = f"{f['subject_entity_id']} {f['predicate']} {f['object_value']} {f.get('evidence_text', '')}".lower()
            if any(k in blob for k in keywords):
                facts.append(f)
                seen_ids.add(f["fact_id"])

    if "source:training" in (constraints or []):
        facts = [f for f in facts if "training" in str(f.get("filename", "")).lower()]
    if "source:field" in (constraints or []):
        field_facts = [f for f in repo.get_all_facts() if f.get("trust_level") == "low_trust_observation"]
        facts = [f for f in field_facts if f.get("fact_id") not in {x.get("fact_id") for x in facts}] + [f for f in facts if f.get("trust_level") == "low_trust_observation"]
    if requested_predicates:
        mapped = set(requested_predicates) - {"general_relevant_fact", "entity_relationship", "connections", "electrical_rating", "maximum_operating_temperature", "software_revision_summary"}
        if mapped or "software_revision_summary" in requested_predicates:
            relevant = [f for f in facts if f.get("predicate") in mapped or ("software_revision_summary" in requested_predicates and f.get("predicate", "").startswith("software_revision_"))]
            # Keep empty when the requested properties are not represented; never substitute
            # unrelated facts just because their entity identifier matched.
            facts = relevant
    if constraints:
        for constraint in constraints:
            m = re.search(r"(above|below|at least|at most)\s+(\d+(?:\.\d+)?)", constraint)
            if m and any(p in (requested_predicates or []) for p in ("alarm_condition", "low_pressure_threshold")):
                direction, value = m.groups()
                facts = [f for f in facts if str(value) in str(f.get("object_value", "")) and ("below" in str(f.get("object_value", "")).lower() if direction == "below" else "above" in str(f.get("object_value", "")).lower() if direction == "above" else True)]
    if "hmi_displayed_tag" in (requested_predicates or []):
        for f in repo.get_all_facts():
            if f.get("predicate") == "hmi_displayed_tag" and f.get("fact_id") not in {x.get("fact_id") for x in facts}:
                facts.append(f)
        tag_entities = {f.get("subject_entity_id") for f in facts if f.get("predicate") == "hmi_displayed_tag"}
        for f in repo.get_all_facts():
            if (f.get("subject_entity_id") in tag_entities
                    and f.get("predicate") in {"location", "lifecycle_status"}
                    and f.get("filename") == "component_register.xlsx"
                    and f.get("fact_id") not in {x.get("fact_id") for x in facts}):
                facts.append(f)
    if "software_revision_summary" in (requested_predicates or []):
        for f in repo.get_all_facts():
            if f.get("predicate", "").startswith("software_revision_") and f.get("fact_id") not in {x.get("fact_id") for x in facts}:
                facts.append(f)
    if requested_predicates and "normal_operating_pressure" in requested_predicates:
        for f in repo.get_all_facts():
            if f.get("predicate") in {"normal_operating_pressure", "pressure_applicability_scope"} and f.get("fact_id") not in {x.get("fact_id") for x in facts}:
                if include_low_trust or f.get("trust_level") != "low_trust_observation":
                    facts.append(f)
    revisions = repo.list_revisions() if "revision" in q_lower or "3.2" in q_lower else []

    return {
        "entities": entities,
        "aliases": aliases,
        "facts": facts,
        "revisions": revisions,
    }
