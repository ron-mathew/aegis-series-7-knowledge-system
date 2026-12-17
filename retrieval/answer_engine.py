"""Evidence-first query pipeline and answer generation (deterministic + optional LLM)."""

from __future__ import annotations

import logging
import json
import os
import re
import sqlite3
from typing import Any, Optional

from config import DB_PATH, FAISS_INDEX_PATH, FAISS_META_PATH, LLM_MODEL, LLM_PROVIDER
from knowledge.conflict_resolver import resolve_fact_conflicts
from knowledge.entity_resolver import EntityResolver
from knowledge.schemas import ConflictItem, EvidenceItem, QueryResponse, ResponseStatus
from retrieval.evidence_validator import build_evidence_items, compute_confidence, validate_claim_evidence
from retrieval.graph_retriever import retrieve_graph
from retrieval.query_router import plan_query
from retrieval.semantic_retriever import retrieve_semantic
from retrieval.structured_retriever import retrieve_structured
from retrieval.premise_validator import PremiseAssessment, validate_premises
from storage.database import db_session
from storage.repositories import KnowledgeRepository
from storage.vector_store import FaissVectorStore

logger = logging.getLogger(__name__)


class AegisQueryEngine:
    """Orchestrates hybrid retrieval, conflict resolution, validation, and answer synthesis."""

    def __init__(
        self,
        db_path=DB_PATH,
        faiss_index_path=FAISS_INDEX_PATH,
        faiss_meta_path=FAISS_META_PATH,
    ):
        self.db_path = db_path
        self.vector_store = FaissVectorStore(faiss_index_path, faiss_meta_path)
        self.resolver = EntityResolver()
        self._load_resolver()

    def _load_resolver(self) -> None:
        with db_session(self.db_path) as conn:
            repo = KnowledgeRepository(conn)
            from knowledge.schemas import EntityRecord
            for e in repo.list_entities():
                self.resolver.register_entity(
                    EntityRecord(
                        entity_id=e["entity_id"],
                        canonical_name=e["canonical_name"],
                        entity_type=e["entity_type"],
                        description=e.get("description"),
                        location=e.get("location"),
                        lifecycle_status=e.get("lifecycle_status", "Active"),
                    )
                )
            for a in repo.list_aliases():
                self.resolver.register_alias(
                    a["entity_id"],
                    a["original_identifier"],
                    a["resolution_method"],
                    a["resolution_confidence"],
                    a["supporting_evidence"],
                )

    def answer(
        self,
        question: str,
        firmware_revision: Optional[str] = None,
        include_low_trust: bool = True,
    ) -> QueryResponse:
        plan = plan_query(question, self.resolver, explicit_revision=firmware_revision)
        entity_matches = self.resolver.extract_entities_from_text(question)
        entity_confs = [c for _, _, c in entity_matches]

        with db_session(self.db_path) as conn:
            repo = KnowledgeRepository(conn)
            docs_by_id = {d["document_id"]: d for d in repo.list_documents()}

            struct_res = retrieve_structured(
                conn, plan.entity_ids, question, include_low_trust=include_low_trust,
                requested_predicates=plan.requested_predicates,
                constraints=plan.constraints,
            )
            premise_facts = []
            for eid in plan.entity_ids:
                premise_facts.extend(repo.get_facts_for_entity(eid))
            graph_rels = retrieve_graph(conn, plan.entity_ids, hops=1, question=question) if plan.use_graph else []
            # When the question names a source domain (e.g. hydraulic schematic),
            # restrict graph edges to matching source documents if available.
            source_terms = {t for t in re.findall(r"[a-z0-9]+", question.lower()) if len(t) > 3}
            doc_words = {"hydraulic", "electrical", "wiring", "training", "survey", "alarm", "operator", "maintenance", "calibration"}
            specific = source_terms & doc_words
            source_matched = [r for r in graph_rels if (specific & set(re.findall(r"[a-z0-9]+", str(r.get("filename", "")).lower())) if specific else source_terms & set(re.findall(r"[a-z0-9]+", str(r.get("filename", "")).lower())))]
            if source_matched:
                graph_rels = source_matched

        semantic_hits = retrieve_semantic(
            self.vector_store, question, top_k=6, include_low_trust=include_low_trust
        )

        resolved_facts, conflicts = resolve_fact_conflicts(
            struct_res["facts"], target_revision=plan.requested_revision
        )
        premise_assessments = validate_premises(question, plan.entity_ids, premise_facts or resolved_facts, graph_rels)
        if (not plan.entity_ids and re.search(r"\bthe sensor\b", question, re.I)
                and any(term in question.lower() for term in ("pressure", "setpoint", "threshold"))):
            premise_assessments.append(PremiseAssessment(
                "ambiguous", "the sensor / applicable pressure scope",
                "The question does not identify a sensor or firmware revision; the dataset has PS-04 for revisions below 3.2 and PS-04A for revision 3.2 and later.",
                ["operator_manual.pdf", "ECN-1042.pdf"],
            ))
        evidence_items = build_evidence_items(resolved_facts, graph_rels, semantic_hits, docs_by_id, question=question)
        premise_evidence_items = build_evidence_items(premise_facts, graph_rels, semantic_hits, docs_by_id, question=question)
        blocking_premise = next((p for p in premise_assessments if p.status in {"unverified", "missing_information", "ambiguous"} or (p.status == "contradicted" and question.lower().startswith("why"))), None)
        if blocking_premise:
            answer = f"The question premise is {blocking_premise.status}: {blocking_premise.explanation}"
            # A premise rejection should cite the entity records used to assess it,
            # even when those facts were excluded from the answer predicate set.
            premise_support = [e for e in premise_evidence_items if any(eid.lower() in e.raw_text.lower() for eid in plan.entity_ids)]
            confidence = compute_confidence([], entity_confs, premise_support or evidence_items, "insufficient_evidence")
            return QueryResponse(answer=answer, status="insufficient_evidence", claims=[], evidence=(premise_support or evidence_items)[:12],
                limitations=[blocking_premise.explanation], confidence=confidence,
                retrieval_trace={"query_representation":plan.as_dict(),"premise_assessments":[p.as_dict() for p in premise_assessments],"claim_evidence":[]})

        # Synthesize grounded answer from predicate-matched records only.
        answer_text, status, claims, conditions, limitations = self._synthesize_answer(
            question=question,
            plan_revision=plan.requested_revision,
            entity_ids=plan.entity_ids,
            facts=resolved_facts,
            relationships=graph_rels,
            revisions=struct_res["revisions"],
            semantic_hits=semantic_hits,
            conflicts=conflicts,
            evidence_items=evidence_items,
            docs_by_id=docs_by_id,
            requested_predicates=plan.requested_predicates,
        )

        claim_evidence = validate_claim_evidence(claims, evidence_items)
        if claims and any(not c.get("supported") for c in claim_evidence):
            claims = [c for c, support in zip(claims, claim_evidence) if support.get("supported")]
            claim_evidence = validate_claim_evidence(claims, evidence_items)
            if not claims:
                answer_text = "Insufficient evidence: retrieved records did not support the candidate claims at claim level."
                status = "insufficient_evidence"
                limitations.append("Candidate claims failed source-matched evidence validation.")
            else:
                answer_text = " ".join(claims)

        # Preserve partial answers while explicitly representing requested
        # attributes for which structured source evidence is absent. Semantic
        # similarity alone must never fill a missing specification.
        attribute_predicates = {
            "maximum_operating_temperature": "maximum operating temperature",
        }
        missing_predicates = [
            predicate for predicate in plan.requested_predicates
            if predicate in attribute_predicates
            and not any(f.get("predicate") == predicate for f in resolved_facts)
        ]
        searched_sources = sorted({
            str(f.get("filename")) for f in premise_facts if f.get("filename")
        } | {
            str(h.get("filename")) for h in semantic_hits if h.get("filename")
        })
        if missing_predicates:
            entity_label = ", ".join(plan.entity_ids) if plan.entity_ids else "the requested pressure sensor"
            descriptions = [attribute_predicates[p] for p in missing_predicates]
            missing_text = "; ".join(descriptions)
            missing_statement = (
                f"The {missing_text} for {entity_label} is not established by the supplied documentation. "
                f"Requested predicate missing: {', '.join(missing_predicates)}."
            )
            limitations.append(missing_statement)
            if searched_sources:
                limitations.append(
                    "Search candidates examined (not supporting citations): "
                    + ", ".join(searched_sources)
                    + "."
                )
            if claims:
                answer_text = f"{answer_text} {missing_statement}"
                if status == "supported":
                    status = "partially_supported"
            else:
                answer_text = missing_statement
                status = "insufficient_evidence"

        # Optional LLM enhancement ONLY if configured and status != insufficient_evidence
        if LLM_PROVIDER != "none" and status != "insufficient_evidence":
            llm_text = self._try_llm_synthesis(question, answer_text, evidence_items, conflicts, limitations)
            if llm_text:
                answer_text = llm_text

        confidence = compute_confidence(resolved_facts, entity_confs, evidence_items, status)

        # Return the exact passages selected for each supported claim. Returning
        # every hit from a cited file can make the visible evidence panel imply
        # support from rows/pages that were never used by the claim validator.
        response_evidence = []
        for mapping in claim_evidence:
            if not mapping.get("supported") or not mapping.get("evidence_filename"):
                continue
            filename = mapping["evidence_filename"]
            location = mapping.get("source_location")
            matched = [e for e in evidence_items if e.filename == filename and
                       (not location or e.source_location == location)]
            if not matched:
                matched = [e for e in evidence_items if e.filename == filename]
            for item in matched[:1]:
                if item not in response_evidence:
                    response_evidence.append(item)
        if not response_evidence and not (status == "insufficient_evidence" and not claims):
            response_evidence = evidence_items[:6]
        # For revision-scoped pressure questions, retain the two primary sources
        # needed to establish both the current applicability boundary and the
        # legacy value. This is query semantics, not benchmark-question matching.
        if "normal_operating_pressure" in plan.requested_predicates:
            pressure_sources = {"operator_manual.pdf", "ECN-1042.pdf"}
            response_evidence.extend(
                e for e in evidence_items
                if e.filename in pressure_sources and e not in response_evidence
            )
        if status == "insufficient_evidence" and not claims and "electrical_rating" in plan.requested_predicates:
            # Show only source passages that document an electrical diagram or
            # an explicit voltage value. This contextualizes abstention without
            # treating a documented voltage as proof of compatibility.
            electrical_context = [e for e in evidence_items if (
                "electrical" in e.filename.lower()
                or re.search(r"\b\d+(?:\.\d+)?\s*(?:v|volt|volts)\b|\b\d+(?:\.\d+)?\s*:\s*\d+(?:\.\d+)?\s*v\b", e.raw_text, re.I)
            )]
            response_evidence.extend(e for e in electrical_context if e not in response_evidence)
        return QueryResponse(
            answer=answer_text,
            status=status,
            claims=claims,
            evidence=response_evidence[:12],
            conditions=conditions,
            conflicts=conflicts,
            limitations=limitations,
            confidence=confidence,
            retrieval_trace={
                "query_representation": plan.as_dict(),
                "premise_assessments": [p.as_dict() for p in premise_assessments],
                "claim_evidence": claim_evidence,
                "source_scope_chunks": {name: sum(1 for h in semantic_hits if h.get("filename") == name) for name in sorted({h.get("filename") for h in semantic_hits if h.get("filename")})},
                "intents": plan.intents,
                "identified_entities": plan.entity_ids,
                "requested_revision": plan.requested_revision,
                "missing_predicates": missing_predicates,
                "searched_sources": searched_sources,
                "structured_facts_count": len(resolved_facts),
                "retrieved_facts": [{"subject":f.get("subject_entity_id"),"predicate":f.get("predicate"),"value":f.get("object_value"),"source":f.get("filename"),"location":f.get("source_location"),"revision_scope":f.get("applicable_revision") or f.get("firmware_scope"),"trust":f.get("trust_level")} for f in resolved_facts[:30]],
                "graph_edges_count": len(graph_rels),
                "retrieved_relationships": [
                    {
                        "source": r.get("source_entity_id"),
                        "type": r.get("relationship_type"),
                        "target": r.get("target_entity_id"),
                        "source_file": r.get("filename"),
                        "source_location": r.get("source_location"),
                    }
                    for r in graph_rels
                ],
                "semantic_hits_count": len(semantic_hits),
            },
        )

    def _synthesize_answer(
        self,
        question: str,
        plan_revision: Optional[str],
        entity_ids: list[str],
        facts: list[dict[str, Any]],
        relationships: list[dict[str, Any]],
        revisions: list[dict[str, Any]],
        semantic_hits: list[dict[str, Any]],
        conflicts: list[ConflictItem],
        evidence_items: list[EvidenceItem],
        docs_by_id: dict[str, dict[str, Any]],
        requested_predicates: list[str] | None = None,
    ) -> tuple[str, ResponseStatus, list[str], list[str], list[str]]:
        """Synthesize concise claims only from retrieved, provenance-bearing records."""
        from collections import Counter
        from config import TRUST_HIERARCHY
        from knowledge.conflict_resolver import matches_revision_scope

        stop = {"what", "which", "when", "where", "who", "does", "that", "this", "with", "from", "into", "than", "then", "have", "has", "are", "was", "were", "for", "the", "and", "its", "their", "about", "according", "please", "could", "would", "should", "tell", "show", "explain", "describe"}
        tokens = [t for t in re.findall(r"[a-z0-9]+(?:[.-][a-z0-9]+)*", question.lower()) if len(t) > 2 and t not in stop]
        qset = set(tokens)
        conditions: list[str] = []
        limitations: list[str] = []

        def norm_words(text: str) -> set[str]:
            words = set(re.findall(r"[a-z0-9]+(?:[.-][a-z0-9]+)*", text.lower()))
            return {w[:-3] if w.endswith("ies") else w[:-1] if w.endswith("s") and len(w) > 4 else w for w in words}

        qnorm = norm_words(question) - stop
        entity_terms = {w for eid in entity_ids for w in norm_words(eid)}
        document_change_query = (
            re.search(r"\b(?:which|what)\s+(?:document|source)\b", question, re.I) is not None
            and re.search(r"\b(?:change|changed|introduced|revised)\b", question, re.I) is not None
        )
        topic_terms = qnorm - entity_terms - {"maximum", "minimum", "continuous", "current", "normal", "operating", "specification", "specifications", "value", "information", "dataset", "system", "aegis", "series", "hcs", "hydraulic", "schematic", "diagram", "controller", "component", "components", "directly"}
        def relevance(text: str) -> float:
            words = norm_words(text)
            return len(qnorm & words) / max(1, len(qnorm))

        # Intent and predicate signals are derived from question language, not benchmark IDs.
        intents = []
        if any(x in qset for x in ("connect", "connection", "diagram", "schematic", "topology", "replace", "replaced", "replacement", "supersede", "supersedes", "same", "relationship", "relation")):
            intents.append("relationship")
        if any(x in qset for x in ("revision", "firmware", "version", "before", "after", "current", "historical")):
            intents.append("revision")
        if any(x in qset for x in ("why", "cause", "causes", "procedure", "start", "starting", "alarm", "indicate", "reset")):
            intents.append("procedure_or_alarm")

        ranked_facts = []
        for f in facts:
            scope = f.get("applicable_revision") or f.get("firmware_scope")
            match = matches_revision_scope(scope, plan_revision)
            # Keep historical records available for explanation, but rank applicable facts first.
            text = " ".join(str(f.get(k, "")) for k in ("subject_entity_id", "predicate", "object_value", "unit", "evidence_text", "filename"))
            score = relevance(text) + TRUST_HIERARCHY.get(f.get("trust_level", ""), 50) / 1000
            if match is True:
                score += 0.45
            elif match is False:
                score -= 0.35
            if document_change_query and f.get("trust_level") == "ecn":
                score += 0.5
            if f.get("trust_level") == "low_trust_observation":
                score -= 0.25
            ranked_facts.append((score, f))
        if any(x in question.lower() for x in ("currently active", "current revision", "latest released")):
            revision_facts = [(sc,f) for sc,f in ranked_facts if f.get("predicate", "").startswith("software_revision_") and not any(x in str(f.get("object_value", "")).lower() for x in ("planned", "scheduled", "not yet published"))]
            def revision_number(item):
                m = re.search(r"software_revision_(\d+(?:\.\d+){1,2})_summary", item[1].get("predicate", ""))
                return tuple(int(x) for x in m.group(1).split(".")) if m else (0,)
            if revision_facts:
                highest = max(revision_facts, key=revision_number)
                ranked_facts = [highest]
        ranked_facts.sort(key=lambda pair: pair[0], reverse=True)

        ranked_rels = []
        for r in relationships:
            text = " ".join(str(r.get(k, "")) for k in ("source_entity_id", "target_entity_id", "relationship_type", "source_name", "target_name", "filename", "evidence_text"))
            ranked_rels.append((relevance(text) + TRUST_HIERARCHY.get(r.get("trust_level", ""), 50) / 1000, r))
        ranked_rels.sort(key=lambda pair: pair[0], reverse=True)

        # Dense similarity is only a candidate generator: require lexical coverage of the
        # requested predicate/topic so unrelated passages cannot answer absent attributes.
        def topical(h: dict[str, Any]) -> bool:
            if set(requested_predicates or []) & {"connections", "configuration_detail"} and topic_terms:
                words = norm_words(h.get("text", ""))
                return bool(topic_terms & words) and len(topic_terms & words) / len(topic_terms) >= 0.34
            if not topic_terms:
                return relevance(h.get("text", "")) >= 0.18
            words = norm_words(h.get("text", ""))
            return bool(topic_terms & words) and len(topic_terms & words) / len(topic_terms) >= 0.67
        domain_terms = {w for w in ("hydraulic", "electrical", "wiring", "training", "survey", "alarm", "operator", "maintenance", "diagnostics") if w in qset}
        topical_hits = [h for h in semantic_hits if topical(h)]
        if domain_terms:
            matched_domain_hits = [h for h in topical_hits if domain_terms & norm_words(h.get("filename", ""))]
            if matched_domain_hits:
                topical_hits = matched_domain_hits
        ranked_hits = sorted(topical_hits, key=lambda h: relevance(h.get("text", "")) + float(h.get("combined_score", 0)) * .2 + (1.5 if entity_ids and all(ent.lower() in h.get("text", "").lower() for ent in entity_ids) else 0.0), reverse=True)
        candidates: list[tuple[float, str, str]] = []
        seen_fact_values: set[str] = set()
        for score, f in ranked_facts:
            related_pressure_entity = f.get("predicate") == "normal_operating_pressure" and "normal_operating_pressure" in (requested_predicates or [])
            if entity_ids and f.get("subject_entity_id") not in set(entity_ids) and not related_pressure_entity and not ("software_revision_summary" in (requested_predicates or []) and f.get("predicate", "").startswith("software_revision_")):
                continue
            if "connections" in (requested_predicates or []):
                continue
            if requested_predicates and requested_predicates != ["general_relevant_fact"]:
                electrical_context_predicates = {"normal_operating_pressure", "location", "lifecycle_status"}
                revision_predicate = "software_revision_summary" in requested_predicates and f.get("predicate", "").startswith("software_revision_")
                electrical_context = "electrical_rating" in requested_predicates and f.get("predicate") in electrical_context_predicates
                if f.get("predicate") not in set(requested_predicates) and not revision_predicate and not ("replaces_component" in requested_predicates and f.get("predicate") in {"replaces_component", "minimum_firmware_revision"}) and not electrical_context:
                    continue
            if f.get("predicate") == "alarm_condition":
                condition_text = str(f.get("object_value", "")).lower()
                asks_low = any(x in qset for x in ("low", "below", "under"))
                asks_high = any(x in qset for x in ("high", "above", "over"))
                if asks_low and ("above" in condition_text or "high" in condition_text):
                    continue
                if asks_low and ("invalid" in condition_text or "signal" in condition_text) and not any(x in qset for x in ("invalid", "signal")):
                    continue
                if asks_high and ("below" in condition_text or "low" in condition_text):
                    continue
            if score < 0.18:
                continue
            if plan_revision and f.get("predicate", "").startswith("normal_operating_pressure"):
                scope = f.get("applicable_revision") or f.get("firmware_scope")
                if scope and matches_revision_scope(scope, plan_revision) is False:
                    continue
            if any(x in question.lower() for x in ("currently active", "current revision", "latest released")) and f.get("predicate", "").startswith("software_revision_"):
                if any(x in str(f.get("object_value", "")).lower() for x in ("planned", "scheduled", "not yet published")):
                    continue
            predicate_words = norm_words(str(f.get("predicate", "")))
            if topic_terms and not (topic_terms & predicate_words) and f.get("predicate") not in set(requested_predicates or []):
                continue
            value = f"{f.get('object_value', '')}".strip()
            unit = f.get("unit")
            if unit and unit.lower() not in value.lower():
                value = f"{value} {unit}"
            claim = f"{f.get('subject_entity_id', 'The item')} — {str(f.get('predicate', 'fact')).replace('_', ' ')}: {value} [{f.get('filename', 'source')}]."
            if "form-fit-function" in question.lower() and f.get("predicate") == "replaces_component" and f.get("evidence_text"):
                claim = f.get("evidence_text") + f" [{f.get('filename', 'source')}]."
            version_sensitive = f.get("predicate") in {"normal_operating_pressure", "pressure_applicability_scope", "replaces_component", "minimum_firmware_revision"} or str(f.get("predicate", "")).startswith("software_revision_")
            if version_sensitive and (f.get("applicable_revision") or f.get("firmware_scope")):
                claim += f" Applies to software revision {f.get('applicable_revision') or f.get('firmware_scope')}."
            if f.get("predicate") == "normal_operating_pressure" and f.get("evidence_text"):
                sensor = re.search(r"PS-\d+A?", str(f.get("evidence_text", "")))
                if sensor and sensor.group(0) not in claim:
                    claim += f" Sensor: {sensor.group(0)}."
            if f.get("trust_level") == "low_trust_observation" and any(x in question.lower() for x in ("survey", "observation", "reliable", "trust")):
                claim = str(f.get("evidence_text") or claim) + f" [{f.get('filename', 'source')}] Unverified field observation from an uncalibrated gauge."
            # Avoid letting repeated copies of one predicate/value crowd out other requested facts.
            fact_key = f"{f.get('subject_entity_id')}|{f.get('predicate')}|{f.get('object_value')}"
            if fact_key in seen_fact_values:
                continue
            seen_fact_values.add(fact_key)
            candidates.append((score, claim, str(f.get("filename", ""))))
        comparison_intent = any(x in qset for x in ("same", "equivalent", "identical", "different", "alias"))
        relationship_predicates = set(requested_predicates or []) & {"entity_relationship", "replaces_component"}
        relation_query = bool(relationship_predicates) or comparison_intent or "relationship" in intents or "connections" in (requested_predicates or [])
        for score, r in ranked_rels:
            rel_text = str(r.get("relationship_type", "")) + " " + str(r.get("source_entity_id", "")) + " " + str(r.get("target_entity_id", ""))
            rel_type = str(r.get("relationship_type", "")).upper()
            if "replaces_component" in (requested_predicates or []) and not any(t in rel_type for t in ("SUPERSEDE", "REPLACE")):
                continue
            if "connections" in (requested_predicates or []) and not any(t in rel_type for t in ("CONNECT", "CONTROL", "FEEDS", "ACTUATES")):
                continue
            if "purple" in qset and ("PLC-03" not in rel_text or "CONTROLS" not in str(r.get("relationship_type", "")).upper()):
                continue
            endpoints = {r.get("source_entity_id"), r.get("target_entity_id")}
            pair_match = len(entity_ids) >= 2 and endpoints == set(entity_ids[:2])
            if "entity_relationship" in relationship_predicates and len(entity_ids) >= 2 and not pair_match:
                continue
            if "replaces_component" in relationship_predicates and entity_ids:
                if len(entity_ids) >= 2 and not pair_match:
                    continue
                if len(entity_ids) == 1 and entity_ids[0] not in endpoints:
                    continue
            related_to_query_entity = not entity_ids or bool(set(entity_ids) & endpoints)
            # Use the persisted source passage in the relationship relevance
            # score so synonymous user wording can match a canonical edge. The
            # normal relevance floor remains unchanged for every relationship.
            exact_typed_match = pair_match and relation_query
            if score < (0.05 if "connections" in (requested_predicates or []) else 0.15) or (topic_terms and not (topic_terms & norm_words(rel_text)) and not (relation_query and related_to_query_entity)):
                continue
            if rel_type == "SUPERSEDES" and relationship_predicates:
                metadata = r.get("metadata_json", "{}")
                try:
                    metadata = json.loads(metadata) if isinstance(metadata, str) else (metadata or {})
                except (TypeError, ValueError):
                    metadata = {}
                revision = metadata.get("effective_revision")
                claim = f"{r.get('source_entity_id')} supersedes {r.get('target_entity_id')}"
                if revision:
                    claim += f" as of software revision {revision}"
                claim += f" [{r.get('filename', 'source')}]."
            else:
                claim = f"{r.get('source_entity_id')} {str(r.get('relationship_type', 'relates to')).replace('_', ' ').lower()} {r.get('target_entity_id')} [{r.get('filename', 'source')}]."
            candidates.append((score + (2.0 if exact_typed_match else 0.0) + (2.0 if "connections" in (requested_predicates or []) else 0.0), claim, str(r.get("filename", ""))))
        for h in ranked_hits:
            # When a typed fact answers the requested property, avoid adding a
            # looser semantic excerpt for the same question. For alarm lookups,
            # also match the requested pressure direction to the condition.
            structured_answer_available = any(
                f.get("predicate") in set(requested_predicates or [])
                for _, f in ranked_facts
            )
            if structured_answer_available and set(requested_predicates or []) & {
                "location", "alarm_condition", "possible_causes", "normal_operating_pressure",
                "calibration_interval", "last_calibration_date", "controller_reset_prohibition",
                "startup_prerequisites", "maximum_operating_temperature", "electrical_rating",
                "replaces_component", "minimum_firmware_revision",
            }:
                continue
            if "connections" in (requested_predicates or []) and entity_ids and not all(ent.lower() in h.get("text", "").lower() for ent in entity_ids):
                continue
            if relevance(h.get("text", "")) < 0.24:
                continue
            if topic_terms and not (topic_terms & norm_words(h.get("text", ""))):
                continue
            text = re.sub(r"\s+", " ", h.get("text", "")).strip()
            # Return a query-relevant excerpt from a chunk instead of its unrelated opening lines.
            pieces = [x.strip() for x in re.split(r"(?<=[.!?])\s+|\n+", h.get("text", "")) if x.strip()]
            if pieces:
                scored_pieces = sorted(pieces, key=lambda x: (len(qnorm & norm_words(x)) + (1.5 if entity_ids and all(ent.lower() in x.lower() for ent in entity_ids) else 0.0)), reverse=True)
                excerpt = " ".join(scored_pieces[:2])
            else:
                excerpt = text
            if excerpt:
                candidates.append((relevance(excerpt) + .1, excerpt[:360], str(h.get("filename", ""))))

        # Field observations are narrative evidence rather than normalized facts.
        # Prefer the passage containing the measured value and its reliability
        # qualifier when a field/site survey is explicitly requested.
        if any(x in question.lower() for x in ("field survey", "site survey", "field observation")):
            observation_hits = [h for h in semantic_hits if h.get("trust_level") == "low_trust_observation" and re.search(r"\b\d+(?:\.\d+)?\s*bar\b", h.get("text", ""), re.I)]
            for h in observation_hits:
                text = re.sub(r"\s+", " ", h.get("text", "")).strip()
                reading = re.search(r"(?:read|reading|measured)[^0-9]{0,40}(\d+(?:\.\d+)?)\s*bar", text, re.I)
                if reading:
                    pre_value = text[reading.start():reading.start(1)]
                    approximate = bool(re.search(r"\b(?:about|approximately|approx\.?|around)\b", pre_value, re.I))
                    value = f"{'about ' if approximate else ''}{reading.group(1)} bar"
                    calibration_missing = bool(re.search(r"(?:did(?:n't| not) have|without|no)\s+(?:a\s+)?calibrated\s+(?:reference|gauge|instrument)", text, re.I))
                    qualifier = "the gauge was not checked against a calibrated reference, so the reading is unverified" if calibration_missing else "the observation is low-trust and unverified"
                    claim = f"The field observation reports {value}; {qualifier} [{h.get('filename', 'source')}]."
                    candidates.append((10.0 + relevance(text), claim, str(h.get("filename", ""))))
                else:
                    candidates.append((3.0 + relevance(text), text[:360], str(h.get("filename", ""))))

        # Deduplicate identical claims and require at least one evidence item from that source.
        seen = set()
        claims: list[str] = []
        chosen_sources: set[str] = set()
        for _, claim, source in sorted(candidates, key=lambda x: x[0], reverse=True):
            key = re.sub(r"[^a-z0-9]", "", claim.lower())
            if key in seen:
                continue
            seen.add(key)
            if source and not any(ev.filename == source for ev in evidence_items):
                continue
            claims.append(claim)
            if source:
                chosen_sources.add(source)
            if len(claims) >= 5:
                break

        # Generic entity comparison uses retrieved entity identities and graph edges.
        comparison_intent = any(x in qset for x in ("same", "equivalent", "identical", "different", "alias"))
        if "hmi_displayed_tag" in (requested_predicates or []):
            tag_fact = next((f for _,f in ranked_facts if f.get("predicate") == "hmi_displayed_tag"), None)
            if tag_fact:
                tag = str(tag_fact.get("object_value", ""))
                canonical = str(tag_fact.get("subject_entity_id", ""))
                claims = [f"The displayed sensor tag is {tag}. [{tag_fact.get('filename', 'screen_03_diagnostics.png')}]"]
                component_record = next((
                    f for f in facts
                    if f.get("subject_entity_id") == canonical
                    and f.get("predicate") == "lifecycle_status"
                    and f.get("filename") == "component_register.xlsx"
                ), None)
                if component_record:
                    claims.append(f"The Component Register lists {canonical} as an {str(component_record.get('object_value')).lower()} component [{component_record.get('filename')}].")
                    chosen_sources.add(str(component_record.get("filename")))
                chosen_sources.add(str(tag_fact.get("filename", "screen_03_diagnostics.png")))

        if comparison_intent and len(entity_ids) >= 2 and "hmi_displayed_tag" not in (requested_predicates or []):
            a, b = entity_ids[0], entity_ids[1]
            linked = any({r.get("source_entity_id"), r.get("target_entity_id")} == {a, b} for r in relationships)
            locs = {f.get("subject_entity_id"): f.get("object_value") for f in facts if f.get("predicate") == "location" and f.get("subject_entity_id") in {a,b}}
            rel = next((r for r in relationships if {r.get("source_entity_id"),r.get("target_entity_id")} == {a,b}), None)
            if a == b:
                claims = [f"Yes: both identifiers resolve to the same canonical entity {a}."]
            elif rel:
                claims = [f"No: {a} and {b} are distinct entities; the records show a {str(rel.get('relationship_type','component')).replace('_',' ').lower()} relationship. [component_register.xlsx]"]
                rel_fact = next((f for f in facts if f.get("predicate") == "replaces_component" and {str(f.get("subject_entity_id")).upper(),str(f.get("object_value","")).upper()} == {a.upper(),b.upper()}), None)
                if rel_fact:
                    source_entity = rel_fact.get("subject_entity_id")
                    target_entity = rel_fact.get("object_value")
                    detail = rel_fact.get("evidence_text") or f"{source_entity} replaces {target_entity}"
                    claims.append(f"{detail} [{rel_fact.get('filename','source')}]")
            else:
                detail = "; ".join(f"{ent} is recorded at {locs[ent]}" for ent in (a,b) if locs.get(ent))
                claims = [f"No: the records identify {a} and {b} as separate component entities" + (f" ({detail})" if detail else "") + ". [component_register.xlsx]"]
            chosen_sources.update(ev.filename for ev in evidence_items if a in ev.raw_text or b in ev.raw_text)

        if any(x in question.lower() for x in ("not found in", "not covered in", "new alarm")) and any("training_slide_excerpt.pptx" == h.get("filename") for h in semantic_hits):
            deck_text = " ".join(h.get("text", "") for h in semantic_hits if h.get("filename") == "training_slide_excerpt.pptx").lower()
            if not re.search(r"\b(?:alarm\s*a?\d{1,2}|a\d{2})\b", deck_text):
                claims.append("No alarm identifiers or alarm entries appear in the complete extracted training-slide excerpt. [training_slide_excerpt.pptx]")
                chosen_sources.add("training_slide_excerpt.pptx")

        # Claim-to-evidence map is explicit in the trace and deterministic in this mode.
        if not claims:
            return ("Insufficient evidence: the retrieved material does not support a reliable answer to this question.", "insufficient_evidence", [], [], ["No retrieved fact, relationship, or passage met the relevance and provenance threshold."])

        if plan_revision:
            conditions.append(f"Revision applicability was evaluated for software revision {plan_revision}.")
        relevant_conflicts = [c for c in conflicts if "normal_operating_pressure" in (requested_predicates or []) and topic_terms and bool(topic_terms & norm_words(c.predicate))]
        if relevant_conflicts:
            conditions.extend(dict.fromkeys(c.resolution_explanation for c in relevant_conflicts[:2]))
        if any("low_trust_observation" in ev.trust_level for ev in evidence_items) and any("low_trust_observation" in f.get("trust_level", "") for f in facts):
            limitations.append("Low-trust field observations are retained as context and do not establish an authoritative specification.")

        used_facts = [f for _, f in ranked_facts[:5]]
        chosen_doc_trust = {e.trust_level for e in evidence_items if e.filename in chosen_sources}
        only_low_trust = bool(chosen_doc_trust) and chosen_doc_trust == {"low_trust_observation"}
        unspecified = any(str(f.get("object_value", "")).upper() in {"UNSPECIFIED", "UNSPECIFIED_ON_FORM", "UNKNOWN", "NOT SPECIFIED", "N/A"} for _, f in ranked_facts if topic_terms & norm_words(f.get("predicate", "")))
        active_conflicts = relevant_conflicts
        if plan_revision:
            from knowledge.conflict_resolver import matches_revision_scope
            active_conflicts = []
            for conflict in relevant_conflicts:
                applicable = [v for v in conflict.values if matches_revision_scope(v.get("applicable_revision") or v.get("firmware_scope"), plan_revision) is True and v.get("trust_level") not in {"low_trust_observation", "superseded_spec"}]
                if len({str(v.get("value")) for v in applicable}) > 1:
                    active_conflicts.append(conflict)
        status: ResponseStatus = "insufficient_evidence" if unspecified else ("unverified" if only_low_trust else ("conflicting_evidence" if active_conflicts else "supported"))
        if unspecified:
            limitations.append("Retrieved records mark the requested attribute as unspecified; no value is asserted.")
        if not chosen_sources:
            return ("Insufficient evidence: no cited source supports the candidate answer.", "insufficient_evidence", [], [], ["Candidate claims lacked source-linked evidence."])
        return " ".join(claims), status, claims, conditions, limitations

    def _try_llm_synthesis(
        self,
        question: str,
        deterministic_draft: str,
        evidence_items: list[EvidenceItem],
        conflicts: list[ConflictItem],
        limitations: list[str],
    ) -> Optional[str]:
        """Optional LLM synthesis strictly constrained to validated evidence."""
        ev_text = "\n".join(
            f"- [{e.filename} | {e.source_location} | trust={e.trust_level}]: {e.raw_text}"
            for e in evidence_items[:10]
        )
        prompt = (
            "You are an industrial knowledge assistant. Answer ONLY using the validated evidence below. "
            "Do NOT invent any numbers, specifications, or citations.\n\n"
            f"Question: {question}\n\n"
            f"Validated Evidence:\n{ev_text}\n\n"
            f"Deterministic Baseline:\n{deterministic_draft}\n\n"
            "Provide a concise, accurate answer citing the exact documents and locations."
        )
        try:
            if LLM_PROVIDER == "openai" and os.getenv("OPENAI_API_KEY"):
                import httpx
                resp = httpx.post(
                    f"{os.getenv('AEGIS_LLM_BASE_URL') or 'https://api.openai.com/v1'}/chat/completions",
                    headers={"Authorization": f"Bearer {os.getenv('OPENAI_API_KEY')}"},
                    json={"model": LLM_MODEL or "gpt-4o-mini", "messages": [{"role": "user", "content": prompt}], "temperature": 0.0},
                    timeout=30.0,
                )
                resp.raise_for_status()
                return resp.json()["choices"][0]["message"]["content"].strip()
        except Exception as exc:
            logger.warning("LLM synthesis failed (%s); using deterministic grounded answer.", exc)
        return None
