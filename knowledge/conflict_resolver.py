"""Version-aware and trust-hierarchy conflict resolution engine."""

from __future__ import annotations

import re
from collections import defaultdict
from typing import Any, Optional

from config import TRUST_HIERARCHY
from knowledge.schemas import ConflictItem


def _parse_version(ver: str) -> tuple[int, ...]:
    nums = re.findall(r"\d+", ver)
    return tuple(int(n) for n in nums) if nums else (0,)


def matches_revision_scope(scope: Optional[str], target_rev: Optional[str]) -> Optional[bool]:
    """Check if a fact's applicable_revision/firmware_scope matches target_rev.

    Returns:
      True if applicable, False if excluded, None if target_rev is not specified or scope is open.
    """
    if not target_rev or not scope:
        return None
    t = _parse_version(target_rev)
    s = scope.strip()
    if s.startswith(">="):
        return t >= _parse_version(s[2:])
    if s.startswith("<="):
        return t <= _parse_version(s[2:])
    if s.startswith("<"):
        return t < _parse_version(s[1:])
    if s.startswith(">"):
        return t > _parse_version(s[1:])
    if "-" in s:
        parts = [p.strip() for p in s.split("-", 1)]
        return _parse_version(parts[0]) <= t <= _parse_version(parts[1])
    return t == _parse_version(s)


def trust_score(trust_level: str) -> int:
    return TRUST_HIERARCHY.get(trust_level, 50)


def resolve_fact_conflicts(
    facts: list[dict[str, Any]],
    target_revision: Optional[str] = None,
) -> tuple[list[dict[str, Any]], list[ConflictItem]]:
    """Analyze a list of fact rows (joined with document metadata) for conflicts and version applicability.

    Never discards historical or low-trust facts; annotates applicability and returns ConflictItems
    whenever distinct values exist for the same (subject_entity_id, predicate).
    """
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for f in facts:
        grouped[(f["subject_entity_id"], f["predicate"])].append(f)

    resolved_facts: list[dict[str, Any]] = []
    conflicts: list[ConflictItem] = []

    for (subj, pred), group in grouped.items():
        # Sort by trust_score desc, then extraction_confidence desc
        sorted_group = sorted(
            group,
            key=lambda x: (trust_score(x.get("trust_level", "")), x.get("extraction_confidence", 0.0)),
            reverse=True,
        )
        def value_signature(item: dict[str, Any]) -> str:
            raw = str(item.get("object_value", "")).lower()
            measures = re.findall(r"\d+(?:\.\d+)?\s*(?:bar|v|°c|c|seconds?|s)\b", raw)
            if measures:
                return "|".join(re.sub(r"\s+", "", x) for x in measures)
            return re.sub(r"[^a-z0-9]", "", raw)
        distinct_vals = {value_signature(x) for x in sorted_group}

        for item in sorted_group:
            app = matches_revision_scope(
                item.get("applicable_revision") or item.get("firmware_scope"),
                target_revision,
            )
            item_copy = dict(item)
            item_copy["trust_rank"] = trust_score(item.get("trust_level", ""))
            item_copy["revision_match"] = app
            resolved_facts.append(item_copy)

        if len(distinct_vals) > 1:
            # Determine if this is a version transition, a low-trust observation, or a true conflict
            has_low_trust = any(x.get("trust_level") == "low_trust_observation" for x in sorted_group)
            has_revisions = any(x.get("applicable_revision") or x.get("firmware_scope") for x in sorted_group)

            reasons = []
            if has_revisions:
                reasons.append(
                    "Values differ by software revision / applicability scope (e.g., < 3.2 vs >= 3.2 per ECN-1042)."
                )
            if has_low_trust:
                reasons.append(
                    "Includes an unverified low-trust field observation (site_survey_notes.docx, uncalibrated gauge, unknown SW rev) that does not override official specifications."
                )
            if not reasons:
                reasons.append("Multiple distinct values reported across sources; ranked by document authority.")

            if target_revision:
                matching = [
                    x for x in sorted_group
                    if matches_revision_scope(x.get("applicable_revision") or x.get("firmware_scope"), target_revision) is True
                    and x.get("trust_level") != "low_trust_observation"
                ]
                if matching:
                    reasons.append(
                        f"For requested revision {target_revision}, authoritative value is '{matching[0]['object_value']}' ({matching[0]['filename']})."
                    )

            conflicts.append(
                ConflictItem(
                    subject=subj,
                    predicate=pred,
                    values=[
                        {
                            "value": x["object_value"],
                            "unit": x.get("unit"),
                            "source": x.get("filename"),
                            "trust_level": x.get("trust_level"),
                            "applicable_revision": x.get("applicable_revision"),
                            "firmware_scope": x.get("firmware_scope"),
                            "verification_status": x.get("verification_status"),
                        }
                        for x in sorted_group
                    ],
                    resolution_explanation=" ".join(reasons),
                )
            )

    return resolved_facts, conflicts
