"""Evaluation runner for all 23 Aegis Series-7 evaluation questions."""

from __future__ import annotations

import json
from pathlib import Path

from config import DB_PATH
from evaluation.metrics import aggregate_metrics, score_question
from retrieval.answer_engine import AegisQueryEngine
from storage.database import db_session
from storage.repositories import KnowledgeRepository

EVAL_DIR = Path(__file__).resolve().parent


def run_evaluation(
    gold_path: Path = EVAL_DIR / "gold_answers.json",
    results_path: Path = EVAL_DIR / "results.json",
) -> dict:
    gold_items = json.loads(gold_path.read_text(encoding="utf-8"))
    engine = AegisQueryEngine()

    with db_session(DB_PATH) as conn:
        kb_stats = KnowledgeRepository(conn).get_stats()

    per_question = []
    for gold in gold_items:
        resp = engine.answer(gold["question"])
        pred_dict = resp.model_dump()
        scored = score_question(gold, pred_dict)
        scored["predicted_answer"] = resp.answer
        scored["retrieved_evidence"] = [e.model_dump() for e in resp.evidence]
        scored["retrieved_facts"] = resp.retrieval_trace.get("retrieved_facts", [])
        scored["claim_evidence"] = resp.retrieval_trace.get("claim_evidence", [])
        scored["premise_assessments"] = resp.retrieval_trace.get("premise_assessments", [])
        scored["retrieved_relationships"] = resp.retrieval_trace.get("retrieved_relationships", [])
        scored["query_representation"] = resp.retrieval_trace.get("query_representation", {})
        scored["limitations"] = resp.limitations
        scored["confidence"] = resp.confidence.model_dump()
        per_question.append(scored)

    summary = aggregate_metrics(per_question, kb_stats)
    output = {"summary": summary, "per_question": per_question}
    results_path.write_text(json.dumps(output, indent=2), encoding="utf-8")
    return output


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--questions", type=Path, default=EVAL_DIR / "gold_answers.json")
    parser.add_argument("--output", type=Path, default=EVAL_DIR / "results.json")
    args = parser.parse_args()
    res = run_evaluation(args.questions, args.output)
    print(json.dumps(res["summary"], indent=2))
