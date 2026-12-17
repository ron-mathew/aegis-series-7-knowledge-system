"""Run eight representative Aegis questions against the local API."""
from __future__ import annotations

import json
import urllib.error
import urllib.request

API = "http://127.0.0.1:8000/query"
QUESTIONS = [
    "What pressure setpoint applies to firmware revision 3.2.1?",
    "Which components are connected by the purple control lines in the hydraulic diagram?",
    "Is PS-04A the same physical sensor as PS-40?",
    "What pressure did the field survey observe, and is it verified?",
    "What is the maximum temperature rating of PS-04A?",
    "Is the system compatible with a three-phase 400V supply?",
    "Which document introduced the change from PS-04 to PS-04A?",
    "What does the manual specify for A17 when the alarm persists?",
]


def main() -> None:
    for i, question in enumerate(QUESTIONS, 1):
        payload = json.dumps({"question": question}).encode("utf-8")
        req = urllib.request.Request(API, payload, {"Content-Type": "application/json"})
        print(f"\n[{i}/8] {question}")
        try:
            with urllib.request.urlopen(req, timeout=45) as response:
                data = json.load(response)
        except (urllib.error.URLError, TimeoutError) as exc:
            print(f"API request failed: {exc}")
            continue
        print(f"Status: {data.get('status')} | Confidence: {data.get('confidence')}")
        print(data.get("answer", ""))
        print("Citations:", ", ".join(sorted({e.get("filename", "?") for e in data.get("evidence", [])})) or "none")
        print("Evidence passages:", len(data.get("evidence", [])))
        print("Conflicts:", len(data.get("conflicts", [])))
        if data.get("limitations"):
            print("Search notes:", " | ".join(data["limitations"]))


if __name__ == "__main__":
    main()
