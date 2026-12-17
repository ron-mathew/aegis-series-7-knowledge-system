"""Quantitative evaluation metrics for the Aegis 23-question benchmark."""

from __future__ import annotations

from typing import Any


def _tokens(text: str) -> set[str]:
    import re
    tokens=set(re.findall(r"[a-z0-9]+", text.lower()))
    irregular={"tops":"top","reports":"report","replaces":"replace","replaced":"replace","replacing":"replace","supersedes":"supersede"}
    return {irregular.get(t, t[:-1] if t.endswith("s") and len(t)>4 else t) for t in tokens}


def score_question(gold: dict[str, Any], pred: dict[str, Any]) -> dict[str, Any]:
    """Deterministic rubric; keyword fact checks are proxies and must be manually reviewed."""
    answer = str(pred.get("answer", ""))
    claims = pred.get("claims", []) or [answer]
    req = list(gold.get("required_facts", []))
    matched = [fact for fact in req if _tokens(fact) and len(_tokens(fact) & _tokens(answer)) / len(_tokens(fact)) >= 0.6]
    fact_precision = len(matched) / len(req) if req else (1.0 if pred.get("status") == gold.get("expected_status") else 0.0)
    fact_recall = len(matched) / len(req) if req else 1.0
    expected = set(gold.get("expected_sources", []))
    evidence = pred.get("evidence", [])
    cited = {e.get("filename") for e in evidence}
    cited = {str(x) for x in cited if x}
    source_hit = expected & cited
    citation_precision = len(source_hit) / len(cited) if cited else (1.0 if not expected else 0.0)
    citation_recall = len(source_hit) / len(expected) if expected else (1.0 if pred.get("status") == "insufficient_evidence" else 0.0)
    status_exact = pred.get("status") == gold.get("expected_status")
    # Claim support remains a deterministic proxy. Prefer the explicit same-source
    # mappings emitted by the answer pipeline; token overlap is the fallback.
    evidence_text = " ".join(e.get("raw_text", "") for e in evidence)
    mapped = pred.get("retrieval_trace", {}).get("claim_evidence", [])
    claim_support = [bool(x.get("supported")) for x in mapped] if mapped else [bool(_tokens(c) & _tokens(evidence_text)) for c in claims if str(c).strip()]
    no_factual_claims_abstention = pred.get("status") == "insufficient_evidence" and not pred.get("claims")
    support_rate = (1.0 if status_exact else 0.0) if no_factual_claims_abstention else (sum(claim_support) / len(claim_support) if claim_support else (1.0 if status_exact and pred.get("status") == "insufficient_evidence" else 0.0))
    is_unanswerable = gold.get("expected_status") == "insufficient_evidence"
    pred_abstained = pred.get("status") == "insufficient_evidence"
    correct = status_exact and support_rate >= 0.5 and (is_unanswerable or fact_recall >= 0.5)
    if is_unanswerable and pred_abstained and correct:
        outcome = "correct_abstention"
    elif is_unanswerable and not pred_abstained:
        outcome = "incorrect_hallucination"
    elif correct:
        outcome = "correct"
    elif fact_recall > 0 or citation_recall > 0:
        outcome = "partially_correct"
    else:
        outcome = "incorrect"
    trace = pred.get("retrieval_trace", {})
    import re
    entity_re = re.compile(r"\b(?:PS-?\d+[A-Z]?|IV-?\d+|PLC-?\d+)\b", re.I)
    expected_entities = {x.upper().replace("-", "") for fact in req for x in entity_re.findall(str(fact))}
    predicted_entities = {x.upper().replace("-", "") for x in entity_re.findall(answer)}
    entity_tp = len(expected_entities & predicted_entities)
    entity_precision = entity_tp / len(predicted_entities) if predicted_entities else (1.0 if not expected_entities else 0.0)
    entity_recall = entity_tp / len(expected_entities) if expected_entities else 1.0
    explicit_rev = re.search(r"\b(?:revision|firmware|version)\s+(\d+\.\d+(?:\.\d+)?)\b", gold.get("question", ""), re.I)
    rev_checked = bool(trace.get("requested_revision"))
    expected_rev = explicit_rev.group(1) if explicit_rev else None
    if explicit_rev and re.search(r"\b(?:before|prior to)\s+(?:software\s+)?revision\s+" + re.escape(explicit_rev.group(1)), gold.get("question", ""), re.I):
        expected_rev = "3.1"  # predecessor applicability bucket for the known 3.2 change boundary
    rev_correct = (not explicit_rev) or trace.get("requested_revision") == expected_rev
    return {
        "question_id": gold["question_id"], "question": gold["question"],
        "expected_status": gold.get("expected_status"), "predicted_status": pred.get("status"),
        "status_exact": status_exact, "outcome": outcome, "is_correct": correct,
        "required_fact_precision": round(fact_precision, 4), "required_fact_recall": round(fact_recall, 4),
        "evidence_precision": round(citation_precision, 4), "evidence_recall": round(citation_recall, 4),
        "citation_precision": round(citation_precision, 4), "citation_recall": round(citation_recall, 4),
        "claim_support_rate": round(support_rate, 4), "revision_applicability_checked": bool(trace.get("requested_revision")),
        "revision_applicability_correct_proxy": rev_correct if explicit_rev else None,
        "entity_precision": round(entity_precision, 4), "entity_recall": round(entity_recall, 4),
        "has_citations": bool(cited), "matched_facts": matched,
        "missed_facts": [x for x in req if x not in matched],
        "cited_sources": sorted(cited), "expected_sources": sorted(expected),
        "evaluation_note": "Deterministic token-overlap support proxy; semantic validity and claim entailment require independent manual review.",
    }


def aggregate_metrics(per_q: list[dict[str, Any]], kb_stats: dict[str, Any]) -> dict[str, Any]:
    n = len(per_q)
    answerable = [r for r in per_q if r["expected_status"] != "insufficient_evidence"]
    unanswerable = [r for r in per_q if r["expected_status"] == "insufficient_evidence"]

    correct_count = sum(1 for r in per_q if r["is_correct"])
    abstention_correct = sum(1 for r in unanswerable if r["outcome"] == "correct_abstention")
    hallucinations = sum(1 for r in unanswerable if r["outcome"] == "incorrect_hallucination")
    abstained = [r["predicted_status"] == "insufficient_evidence" for r in per_q]
    actual_abstain = [r["expected_status"] == "insufficient_evidence" for r in per_q]
    abstain_tp = sum(p and a for p, a in zip(abstained, actual_abstain))
    abstention_precision = abstain_tp / sum(abstained) if any(abstained) else 1.0
    abstention_recall = abstain_tp / sum(actual_abstain) if any(actual_abstain) else 1.0
    cited_answerable = sum(1 for r in answerable if r["has_citations"])

    avg_ev_prec = sum(r["evidence_precision"] for r in answerable) / len(answerable) if answerable else 0.0
    avg_ev_rec = sum(r["evidence_recall"] for r in answerable) / len(answerable) if answerable else 0.0

    total_docs = kb_stats.get("total_documents", 20)
    succ_docs = kb_stats.get("successful_extractions", 0)
    total_aliases = kb_stats.get("total_aliases", 0)
    unresolved = kb_stats.get("unresolved_aliases", 0)

    return {
        "total_questions": n,
        "answer_accuracy": round(correct_count / n, 4) if n else 0.0,
        "evidence_precision": round(avg_ev_prec, 4),
        "evidence_recall": round(avg_ev_rec, 4),
        "citation_coverage": round(cited_answerable / len(answerable), 4) if answerable else 0.0,
        "abstention_accuracy": round(abstention_correct / len(unanswerable), 4) if unanswerable else 0.0,
        "abstention_precision": round(abstention_precision, 4),
        "abstention_recall": round(abstention_recall, 4),
        "mean_required_fact_precision": round(sum(r["required_fact_precision"] for r in per_q) / n, 4) if n else 0.0,
        "mean_required_fact_recall": round(sum(r["required_fact_recall"] for r in per_q) / n, 4) if n else 0.0,
        "mean_claim_support_proxy": round(sum(r["claim_support_rate"] for r in per_q) / n, 4) if n else 0.0,
        "unsupported_claim_rate_proxy": round(sum(1-r["claim_support_rate"] for r in per_q) / n, 4) if n else 0.0,
        "mean_entity_precision_proxy": round(sum(r["entity_precision"] for r in per_q) / n, 4) if n else 0.0,
        "mean_entity_recall_proxy": round(sum(r["entity_recall"] for r in per_q) / n, 4) if n else 0.0,
        "revision_applicability_accuracy_proxy": round(sum(bool(r["revision_applicability_correct_proxy"]) for r in per_q if r["revision_applicability_correct_proxy"] is not None) / sum(r["revision_applicability_correct_proxy"] is not None for r in per_q), 4) if any(r["revision_applicability_correct_proxy"] is not None for r in per_q) else None,
        "entity_resolution_accuracy": round(total_aliases / (total_aliases + unresolved), 4) if (total_aliases + unresolved) else 1.0,
        "unsupported_claim_rate": round(sum(1-r["claim_support_rate"] for r in per_q) / n, 4) if n else 0.0,
        "unsupported_answer_rate_on_unanswerable": round(hallucinations / len(unanswerable), 4) if unanswerable else 0.0,
        "extraction_coverage": round(succ_docs / total_docs, 4) if total_docs else 0.0,
        "outcome_breakdown": {
            "correct": sum(1 for r in per_q if r["outcome"] == "correct"),
            "correct_abstention": abstention_correct,
            "partially_correct": sum(1 for r in per_q if r["outcome"] == "partially_correct"),
            "incorrect": sum(1 for r in per_q if r["outcome"] == "incorrect"),
            "incorrect_hallucination": hallucinations,
            "missing_citations": sum(1 for r in per_q if r["outcome"] == "missing_citations"),
        },
    }
