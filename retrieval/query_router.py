"""Query intent classifier, entity identifier, and retrieval planner."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

from knowledge.entity_resolver import EntityResolver


@dataclass
class QueryPlan:
    question: str
    intents: list[str] = field(default_factory=list)  # structured | graph | semantic | revision | comparison
    entity_ids: list[str] = field(default_factory=list)
    requested_revision: Optional[str] = None
    use_structured: bool = True
    use_graph: bool = False
    use_semantic: bool = True
    requested_predicates: list[str] = field(default_factory=list)
    constraints: list[str] = field(default_factory=list)
    temporal_scope: Optional[str] = None
    question_type: Optional[str] = None
    premises: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {"entities": self.entity_ids, "requested_predicates": self.requested_predicates,
                "constraints": self.constraints, "temporal_scope": self.temporal_scope,
                "revision_scope": self.requested_revision, "question_type": self.question_type,
                "premises": self.premises}


def plan_query(
    question: str,
    resolver: EntityResolver,
    explicit_revision: Optional[str] = None,
) -> QueryPlan:
    q_lower = question.lower()
    entities = [eid for eid, _, _ in resolver.extract_entities_from_text(question)]
    mentions = {}
    for m in re.finditer(r"(?<![A-Z0-9])(?:PS|IV|PLC)-?\d+[A-Z]?(?![A-Z0-9])", question, re.I):
        mentions[m.group(0).upper().replace("-", "")] = m.start()
    entities.sort(key=lambda eid: mentions.get(eid.upper().replace("-", ""), 10**6))

    # Detect revision mentions in question
    req_rev = explicit_revision
    if not req_rev:
        before = re.search(r"\b(?:before|prior to)\s+(?:software\s+)?revision\s+(\d+)\.(\d+)\b", q_lower)
        if before:
            major, minor = (int(x) for x in before.groups())
            req_rev = f"{major}.{max(0, minor - 1)}"
        else:
            m = re.search(r"(?:revision|firmware(?:\s+revision)?|version)\s+(\d+\.\d+(?:\.\d+)?)", q_lower)
            if m:
                req_rev = m.group(1)

    # Predicate identification maps user language to the controlled fact vocabulary.
    predicate_rules = [
        ("maximum_operating_temperature", ("temperature", "thermal rating")),
        ("calibration_interval", ("calibration interval", "recalibration frequency", "how often calibrated")),
        ("electrical_rating", ("400v", "480v", "voltage rating", "electrical rating", "phase supply", "voltage sensor")),
        ("normal_operating_pressure", ("operating pressure", "pressure threshold", "pressure limit", "bar threshold", "setpoint", "pressure reading")),
        ("minimum_firmware_revision", ("firmware", "minimum revision", "minimum version")),
        ("location", ("location", "where is", "located")),
        ("connections", ("connect", "connection", "topology", "wiring", "schematic", "diagram")),
        ("replaces_component", ("replace", "replacement", "supersede", "same component", "same as")),
        ("startup_prerequisites", ("before starting", "startup", "start the", "start-up")),
        ("controller_reset_prohibition", ("reset", "restart controller")),
        ("persistence_action", ("persists", "persistent", "more than", "shutdown procedure")),
        ("alarm_condition", ("alarm", "indicate")),
        ("possible_causes", ("cause", "causes", "why")),
        ("last_calibration_date", ("calibration date", "last calibrated")),
        ("configuration_detail", ("configuration export", "configuration key", "correspond to", "sensor_ps04a_threshold_bar")),
    ]
    requested_predicates = [name for name, phrases in predicate_rules if any(p in q_lower for p in phrases)]
    asks_pair_relationship = bool(re.search(r"\b(?:relationship|relation)\b.{0,40}\bbetween\b", q_lower))
    if asks_pair_relationship:
        requested_predicates.append("entity_relationship")
    # Treat document-introduction questions as a request for the source of a
    # typed change. Resolve the named before/after components through the
    # documented replacement relation instead of relying on semantic snippets.
    if len(entities) >= 2 and re.search(r"\b(?:change|replacement)\b", q_lower) and re.search(r"\b(?:which|what)\s+document\b", q_lower):
        requested_predicates.append("replaces_component")
    if (re.search(r"\b(?:which|what)\s+(?:document|source)\b", q_lower)
            and re.search(r"\b(?:change|changed|introduced|revised)\b", q_lower)
            and any(term in q_lower for term in ("pressure", "setpoint", "sensor"))):
        requested_predicates.extend(["normal_operating_pressure", "replaces_component"])
    if "normal_operating_pressure" in requested_predicates and any(x in q_lower for x in ("all units", "all aegis", "only some", "apply to all")):
        requested_predicates.append("pressure_applicability_scope")
    if any(x in q_lower for x in ("revision history", "release date", "take effect", "revision 3.")) or ("revision" in q_lower and any(x in q_lower for x in ("current", "active", "changed", "change"))):
        requested_predicates.append("software_revision_summary")
    if any(x in q_lower for x in ("same component", "same as", "same physical")):
        requested_predicates.extend(["lifecycle_status", "location", "replaces_component"])
    if "reports" in q_lower or "reported" in q_lower or "reporting" in q_lower:
        requested_predicates.append("connections")
    if any(x in q_lower for x in ("identifier", "sensor id", "tag", "printed on", "displayed on", "appears on")) and any(x in q_lower for x in ("screen", "screenshot", "diagnostic", "display")):
        requested_predicates.append("hmi_displayed_tag")
    if "training" in q_lower and "slide" in q_lower:
        requested_predicates.append("configuration_detail")
    if any(x in q_lower for x in ("what does", "function", "purpose", "what is used for")):
        requested_predicates.append("configuration_detail")
    if "sensor_ps04a_threshold_bar" in q_lower:
        requested_predicates.append("normal_operating_pressure")
    constraints = re.findall(r"(?:above|below|at least|at most|greater than|less than)\s+[\w.-]+(?:\s*bar|\s*V)?", q_lower)
    mtime = re.search(r"\b(before|after|prior to|since)\b[^?]*", q_lower)
    temporal_scope = mtime.group(0) if mtime else None
    premises = re.findall(r"(?:since|because|given that|assuming that)\s+([^,?.]+)", q_lower)
    if any(x in q_lower for x in ("training slide", "training deck")):
        constraints.append("source:training")
    if any(x in q_lower for x in ("field survey", "site survey", "field observation")):
        constraints.append("source:field")
    if not requested_predicates:
        requested_predicates = ["general_relevant_fact"]

    intents: list[str] = []
    use_graph = False
    use_structured = True
    use_semantic = True

    if asks_pair_relationship or any(k in q_lower for k in ("connect", "connection", "wiring", "topology", "terminal", "supercede", "supersede", "replace", "same component", "same as")):
        intents.append("graph")
        use_graph = True

    if any(k in q_lower for k in ("revision history", "take effect", "when did", "timeline", "before", "threshold", "pressure", "location", "calibration", "mtbf", "temperature", "400v", "approved")):
        intents.append("structured")
        use_structured = True

    if any(k in q_lower for k in ("what must be true", "procedure", "circumstances", "action", "indicate", "causes", "training", "manual", "correspond", "screenshot", "diagnostics")):
        intents.append("semantic")
        use_semantic = True

    if "same component" in q_lower or "same as" in q_lower:
        intents.append("comparison")
        use_graph = True
        use_structured = True

    if not intents:
        intents = ["structured", "semantic"]

    return QueryPlan(
        question=question,
        intents=intents,
        entity_ids=entities,
        requested_revision=req_rev,
        use_structured=use_structured,
        use_graph=use_graph,
        use_semantic=use_semantic,
        requested_predicates=requested_predicates,
        constraints=constraints,
        temporal_scope=temporal_scope,
        question_type=("why" if q_lower.startswith("why") else "comparison" if asks_pair_relationship or any(x in q_lower for x in ("same as", "same component", "different")) else "document_comparison" if any(x in q_lower for x in ("not found in", "not covered in", "compared with the manual")) else "lookup"),
        premises=premises,
    )
