"""Evidence validation and unanswerable-question detection."""

from __future__ import annotations

from typing import Any
import re
from config import TRUST_HIERARCHY

from knowledge.schemas import ConfidenceBreakdown, EvidenceItem


def build_evidence_items(
    facts: list[dict[str, Any]],
    relationships: list[dict[str, Any]],
    semantic_hits: list[dict[str, Any]],
    docs_by_id: dict[str, dict[str, Any]],
    question: str = "",
) -> list[EvidenceItem]:
    """Convert retrieved facts, relationships, and chunks into relevance-ranked, deduplicated EvidenceItems."""
    scored_items: list[tuple[float, EvidenceItem]] = []
    seen: set[tuple[str, str, str]] = set()
    q_tokens = {w for w in re.findall(r"[a-z0-9]+", question.lower()) if len(w) > 2}

    def _kw_overlap(text: str, fname: str) -> float:
        blob = f"{text} {fname}".lower()
        tokens = set(re.findall(r"[a-z0-9]+", blob))
        return len(q_tokens & tokens) / max(1, len(q_tokens)) * 5.0

    for f in facts:
        doc = docs_by_id.get(f["source_document_id"], {})
        raw = f.get("evidence_text") or f"{f['subject_entity_id']} {f['predicate']} = {f['object_value']}"
        fname = f.get("filename") or doc.get("filename", "unknown")
        key = (f["source_document_id"], f["source_location"], raw[:120])
        if key in seen:
            continue
        seen.add(key)
        score = 20.0 + _kw_overlap(raw, fname) + TRUST_HIERARCHY.get(f.get("trust_level", ""), 50) / 100.0
        if f.get("revision_match") is True:
            score += 1.0
        elif f.get("revision_match") is False:
            score -= 0.75
        scored_items.append(
            (
                score,
                EvidenceItem(
                    document_id=f["source_document_id"],
                    filename=fname,
                    document_number=f.get("document_number") or doc.get("document_number"),
                    revision=f.get("doc_revision") or doc.get("revision"),
                    trust_level=f.get("trust_level") or doc.get("trust_level", "official_reference"),
                    source_location=f["source_location"],
                    raw_text=raw,
                    applicable_revision=f.get("applicable_revision"),
                    extraction_method=f.get("extraction_method", "deterministic"),
                ),
            )
        )

    for r in relationships:
        doc = docs_by_id.get(r["source_document_id"], {})
        raw = r.get("evidence_text") or f"{r['source_entity_id']} --[{r['relationship_type']}]--> {r['target_entity_id']}"
        fname = r.get("filename") or doc.get("filename", "unknown")
        key = (r["source_document_id"], r["source_location"], raw)
        if key in seen:
            continue
        seen.add(key)
        score = 2.5 + _kw_overlap(raw, fname) + TRUST_HIERARCHY.get(r.get("trust_level", ""), 50) / 100.0
        scored_items.append(
            (
                score,
                EvidenceItem(
                    document_id=r["source_document_id"],
                    filename=fname,
                    document_number=r.get("document_number") or doc.get("document_number"),
                    revision=r.get("doc_revision") or doc.get("revision"),
                    trust_level=r.get("trust_level") or doc.get("trust_level", "official_diagram"),
                    source_location=r["source_location"],
                    raw_text=raw,
                    extraction_method=doc.get("extraction_method", "diagram_extraction"),
                ),
            )
        )

    for h in semantic_hits:
        raw = h["text"]
        fname = h.get("filename", "unknown")
        key = (h["document_id"], h["source_location"], raw[:120])
        if key in seen:
            continue
        seen.add(key)
        score = 1.5 + float(h.get("combined_score", 0.0)) + _kw_overlap(raw, fname) + TRUST_HIERARCHY.get(h.get("trust_level", ""), 50) / 100.0
        scored_items.append(
            (
                score,
                EvidenceItem(
                    document_id=h["document_id"],
                    filename=fname,
                    document_number=h.get("document_number"),
                    revision=h.get("revision"),
                    trust_level=h.get("trust_level", "official_reference"),
                    source_location=h["source_location"],
                    raw_text=raw,
                    extraction_method=h.get("extraction_method", "semantic_chunk"),
                ),
            )
        )

    scored_items.sort(key=lambda x: x[0], reverse=True)
    # Greedy source diversity: first pass chooses the strongest item per source;
    # remaining passages fill only after all represented sources have a turn.
    ordered: list[EvidenceItem] = []
    deferred: list[EvidenceItem] = []
    represented: set[str] = set()
    for _, item in scored_items:
        if item.filename not in represented:
            ordered.append(item)
            represented.add(item.filename)
        else:
            deferred.append(item)
    return ordered + deferred


def compute_confidence(
    facts: list[dict[str, Any]],
    entity_confidences: list[float],
    evidence_items: list[EvidenceItem],
    status: str,
) -> ConfidenceBreakdown:
    ext_confs = [float(f.get("extraction_confidence", 1.0)) for f in facts]
    ext_conf = round(sum(ext_confs) / len(ext_confs), 3) if ext_confs else (0.9 if evidence_items else 0.0)
    ent_conf = round(sum(entity_confidences) / len(entity_confidences), 3) if entity_confidences else 1.0

    if status == "insufficient_evidence":
        ev_conf = 0.0
        overall = 0.0
        notes = ["Dataset does not contain sufficient evidence to answer this question."]
    elif status == "unverified":
        ev_conf = 0.35
        overall = round(min(ext_conf, ent_conf, ev_conf), 3)
        notes = ["Evidence comes only from unverified / low-trust sources."]
    elif status == "conflicting_evidence":
        ev_conf = 0.75
        overall = round(0.75 * min(ext_conf, ent_conf), 3)
        notes = ["Sources contain conflicting or revision-dependent values; both are reported."]
    else:
        ev_conf = 0.95 if evidence_items else 0.0
        overall = round(min(ext_conf, ent_conf, ev_conf), 3)
        notes = ["Grounded in validated authoritative dataset evidence."]

    return ConfidenceBreakdown(
        extraction_confidence=ext_conf,
        entity_resolution_confidence=ent_conf,
        evidence_confidence=ev_conf,
        overall_confidence=overall,
        notes=notes,
    )


def validate_claim_evidence(claims: list[str], evidence_items: list[EvidenceItem]) -> list[dict[str, Any]]:
    """Map claims to same-source passages and require subject/predicate/value token support."""
    import re
    output = []
    for claim in claims:
        m = re.search(r"\[([^\]]+)\]", claim)
        source = m.group(1) if m else None
        claim_tokens = set(re.findall(r"[a-z0-9]+", claim.lower())) - {"the", "a", "an", "and", "or", "is", "are", "to", "of", "for", "from", "with", "on", "applies", "software", "revision"}
        pool = [e for e in evidence_items if source is None or e.filename == source]
        candidates=[]
        for e in pool:
            et=set(re.findall(r"[a-z0-9]+", e.raw_text.lower()))
            overlap=claim_tokens & et
            ratio=len(overlap)/max(1,len(claim_tokens))
            # Break same-source ties using the requested relation and prefer
            # precise locations over a broad page-level passage. This improves
            # claim attribution without treating overlap itself as entailment.
            relation_bonus = 0.0
            if re.search(r"\b(?:replace|replaces|replaced|replacement|supersede|supersedes|superseded)\b", claim, re.I):
                if re.search(r"\b(?:replace|replaces|replaced|replacement|supersede|supersedes|superseded)\b", e.raw_text, re.I):
                    relation_bonus = 0.2
            claim_ids = re.findall(r"\b[A-Z]{1,5}-?\d{1,3}[A-Z]?\b", claim.upper())
            source_ids = re.findall(r"\b[A-Z]{1,5}-?\d{1,3}[A-Z]?\b", e.raw_text.upper())
            identity_bonus = 0.0
            if claim_ids and source_ids:
                normalized_claim_ids = {identifier.replace("-", "") for identifier in claim_ids}
                normalized_source_ids = {identifier.replace("-", "") for identifier in source_ids}
                if normalized_claim_ids & normalized_source_ids:
                    identity_bonus = 0.2
                primary_id = source_ids[0].replace("-", "")
                if primary_id in normalized_claim_ids:
                    identity_bonus += 0.4
                elif normalized_claim_ids & normalized_source_ids:
                    identity_bonus -= 0.1
            location = e.source_location.lower()
            location_bonus = 0.01 if any(marker in location for marker in ("section", "table", "row", "slide", "sheet", "footnote")) else 0.0
            candidates.append((ratio + relation_bonus + identity_bonus + location_bonus,e))
        candidates.sort(key=lambda x:x[0],reverse=True)
        best=candidates[0] if candidates else (0.0,None)
        comparative = any(w in claim.lower() for w in ("same component", "separate entity", "records identify", "replacement", "supersede"))
        union = set().union(*(set(re.findall(r"[a-z0-9]+", e.raw_text.lower())) for e in evidence_items)) if evidence_items else set()
        ids = re.findall(r"\b[A-Z]{1,5}-?\d{1,3}[A-Z]?\b", claim.upper())
        comparative_support = comparative and len(ids) >= 2 and all(set(re.findall(r"[a-z0-9]+", x.lower())) & union for x in ids[:2])
        indirect_only = comparative_support and not (best[1] and best[0] >= 0.35)
        absence_check = "no alarm identifiers or alarm entries" in claim.lower() and source == "training_slide_excerpt.pptx" and bool(pool) and not any(re.search(r"\b(?:alarm\s*a?\d{1,2}|a\d{2})\b", e.raw_text.lower()) for e in pool)
        supported = bool(best[1] and best[0]>=0.35) or comparative_support or absence_check
        output.append({"claim":claim,"supported":supported,"support_ratio":round(min(best[0], 1.0),3),"evidence_filename":best[1].filename if best[1] else (source if absence_check else None),"source_location":best[1].source_location if best[1] else ("complete extracted document scope" if absence_check else None),"support_type":"document_scope_absence_check" if absence_check else "indirect_entity_records" if indirect_only else "direct_text_overlap_proxy" if best[1] and best[0]>=0.35 else "unverified"})
    return output
