"""Deterministic validation of factual assumptions embedded in user questions."""
from __future__ import annotations
from dataclasses import dataclass, asdict
import re
from typing import Any

@dataclass
class PremiseAssessment:
    status: str  # supported | contradicted | unverified | missing_information | ambiguous
    premise: str
    explanation: str
    evidence_filenames: list[str]
    def as_dict(self) -> dict[str, Any]: return asdict(self)

def validate_premises(question: str, entity_ids: list[str], facts: list[dict[str, Any]], relationships: list[dict[str, Any]]) -> list[PremiseAssessment]:
    q = question.lower()
    out: list[PremiseAssessment] = []
    # Embedded factual clauses are checked against typed facts, never assumed true.
    if re.search(r"\b(since|because|given that|assuming that)\b", q):
        clause = re.split(r"\b(?:since|because|given that|assuming that)\b", question, maxsplit=1, flags=re.I)[-1].split(",",1)[0].strip()
        if any(x in clause.lower() for x in ("400v", "480v", "voltage", "temperature", "current")):
            subject = next((e for e in entity_ids if e.lower() in clause.lower()), None)
            has_rating = any(f.get("subject_entity_id") == subject and f.get("predicate") in {"electrical_rating", "maximum_operating_temperature", "rated_current"} for f in facts)
            out.append(PremiseAssessment("supported" if has_rating else "unverified", clause, "A matching typed rating record was found." if has_rating else "The dataset contains no typed fact establishing this rating premise.", [f.get("filename", "") for f in facts if f.get("subject_entity_id") == subject]))
    # A why-question asserting replacement must correspond to an explicit edge or fact.
    if any(w in q for w in ("replace", "replaces", "supersede")) and len(entity_ids) >= 2 and (q.startswith("why") or q.startswith("does") or q.startswith("is")):
        a,b=entity_ids[:2]
        established = any(f.get("subject_entity_id")==a and f.get("predicate")=="replaces_component" and str(f.get("object_value","")).upper()==b.upper() for f in facts) or any(r.get("source_entity_id")==a and r.get("target_entity_id")==b and "SUPERSEDE" in r.get("relationship_type","").upper() for r in relationships)
        if "form-fit-function" in q or "form fit function" in q:
            edge = next((f for f in facts if f.get("subject_entity_id")==a and f.get("predicate")=="replaces_component" and str(f.get("object_value","")).upper()==b.upper()),None)
            edge_text = str(edge.get("evidence_text", "")) if edge else ""
            if edge and "not a form-fit-function replacement" in edge_text.lower():
                out.append(PremiseAssessment("contradicted",f"{a} is a form-fit-function replacement for {b}",edge_text,[edge.get("filename","")]))
                return out
        out.append(PremiseAssessment("supported" if established else "contradicted", f"{a} replaces {b}", "The replacement direction is documented." if established else "No retrieved fact or graph edge establishes this replacement; available records describe a different component relationship.", [f.get("filename","") for f in facts if f.get("subject_entity_id")==a and f.get("predicate")=="replaces_component"]))
    # Numeric firmware premises are compared to the documented minimum revision.
    if "firmware" in q and len(entity_ids)>=1:
        m=re.search(r"firmware\s+(?:revision\s+)?(\d+(?:\.\d+){1,2})",q)
        if m:
            ent=entity_ids[0]; requested=tuple(int(x) for x in m.group(1).split("."))
            req=[f for f in facts if f.get("subject_entity_id")==ent and f.get("predicate")=="minimum_firmware_revision"]
            if req:
                actual=tuple(int(x) for x in str(req[0].get("object_value")).split("."))
                supported_premise = requested>=actual
                out.append(PremiseAssessment("supported",f"{ent} firmware revision {m.group(1)}",f"Documented minimum firmware is {req[0].get('object_value')}; requested revision {'meets' if supported_premise else 'is below'} that minimum.",[req[0].get("filename","")]))
    return out
