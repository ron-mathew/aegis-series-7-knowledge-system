"""Complementary semantic retriever using FAISS + trust-level filtering."""

from __future__ import annotations

from typing import Any
import re

from config import TRUST_HIERARCHY
from storage.vector_store import FaissVectorStore


def retrieve_semantic(
    vector_store: FaissVectorStore,
    question: str,
    top_k: int = 8,
    include_low_trust: bool = True,
) -> list[dict[str, Any]]:
    raw_hits = vector_store.search(question, top_k=top_k * 2)
    # Query-specific lexical pass across the indexed chunk metadata recovers focused
    # sources when dense similarity favors broad, high-volume manuals.
    q_lower = question.lower()
    q_tokens = {t for t in re.findall(r"[a-z0-9]+", q_lower) if len(t) > 2}
    stop = {"what", "which", "does", "do", "the", "and", "for", "from", "with", "this", "that", "their", "your", "about", "into", "when", "where", "who", "how", "any", "not", "found", "according", "manual", "manuals"}
    q_tokens -= stop
    query_identifiers = set(re.findall(r"\b[A-Z]{1,5}-?\d+[A-Z]?\b", question.upper())) | {x for x in ("HPU", "PLC-03", "IV-21") if x in question.upper()}
    known_ids = {h.get("chunk_id") for h in raw_hits}
    source_cues = {"screen", "screenshot", "diagnostics", "slide", "training", "survey", "electrical", "hydraulic", "schematic", "diagram", "wiring"}
    explicit_sources = {item.get("filename") for item in vector_store.metadata if len(q_tokens & set(re.findall(r"[a-z0-9]+", str(item.get("filename", "")).lower()))) >= 2 or ((q_tokens & source_cues) and (q_tokens & set(re.findall(r"[a-z0-9]+", str(item.get("filename", "")).lower()))))}
    lexical = []
    for item in vector_store.metadata:
        words = set(re.findall(r"[a-z0-9]+", (str(item.get("text", "")) + " " + str(item.get("filename", ""))).lower()))
        overlap = q_tokens & words
        filename_words = set(re.findall(r"[a-z0-9]+", str(item.get("filename", "")).lower()))
        filename_overlap = q_tokens & filename_words
        coverage = len(overlap) / max(1, len(q_tokens))
        if filename_overlap or (overlap and coverage >= 0.25):
            cand = dict(item)
            cand["semantic_score"] = 0.0
            chunk_identifiers = set(re.findall(r"\b[A-Z]{1,5}-?\d+[A-Z]?\b", str(item.get("text", "")).upper())) | {x for x in ("HPU", "PLC-03", "IV-21") if x in str(item.get("text", "")).upper()}
            cand["lexical_score"] = coverage + 0.6 * len(filename_overlap) + 0.8 * len(query_identifiers & chunk_identifiers)
            lexical.append(cand)
    lexical.sort(key=lambda x: x.get("lexical_score", 0), reverse=True)
    raw_hits.extend(h for h in lexical[:max(top_k * 3, 1)] if h.get("chunk_id") not in known_ids)
    fluid_query = any(w in q_lower for w in ("fluid", "hydrofluid", "msds", "sds", "flash point", "viscosity", "pour point"))

    filtered: list[dict[str, Any]] = []
    for hit in raw_hits:
        tl = hit.get("trust_level", "official_reference")
        if tl == "low_trust_observation" and not include_low_trust:
            continue
        # Suppress irrelevant MSDS noise unless the query is explicitly about hydraulic fluid
        if tl == "irrelevant_noise" and not fluid_query:
            continue
        trust_bonus = TRUST_HIERARCHY.get(tl, 50) / 1000.0
        hit["combined_score"] = round(float(hit.get("semantic_score", 0.0)) + float(hit.get("lexical_score", 0.0)) * 0.5 + trust_bonus, 4)
        filtered.append(hit)

    filtered.sort(key=lambda x: x["combined_score"], reverse=True)
    if explicit_sources and (q_tokens & source_cues):
        scoped = [h for h in filtered if h.get("filename") in explicit_sources]
        if scoped:
            return scoped
    filtered.sort(key=lambda h: (h.get("filename") or "", -h["combined_score"]))
    # Deduplicate highly overlapping chunks from a single source before filling the cap.
    diverse = []
    counts = {}
    for hit in sorted(filtered, key=lambda h: h["combined_score"], reverse=True):
        fname = hit.get("filename", "unknown")
        if counts.get(fname, 0) >= 1:
            continue
        diverse.append(hit)
        counts[fname] = counts.get(fname, 0) + 1
        if len(diverse) >= top_k:
            break
    return diverse

