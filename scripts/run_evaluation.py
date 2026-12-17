"""CLI script to execute the 23-question evaluation harness."""

from __future__ import annotations

import json
import sys
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from evaluation.evaluator import EVAL_DIR, run_evaluation


def main() -> None:
    parser = argparse.ArgumentParser(description="Run an Aegis rubric suite")
    parser.add_argument("--questions", type=Path, default=EVAL_DIR / "gold_answers.json")
    parser.add_argument("--output", type=Path, default=EVAL_DIR / "results.json")
    args = parser.parse_args()
    res = run_evaluation(args.questions, args.output)
    print("=== Evaluation Summary ===")
    print(json.dumps(res["summary"], indent=2))
    print("\n=== Per-Question Outcomes ===")
    for r in res["per_question"]:
        print(f"  {r['question_id']}: {r['outcome']:20s} | fact_recall={r['required_fact_recall']:.2f} | citation_recall={r['citation_recall']:.2f}")


if __name__ == "__main__":
    main()
