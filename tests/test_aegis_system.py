"""Unit and integration tests for the Aegis Series-7 Knowledge System."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from api.main import app
from config import DB_PATH
from knowledge.conflict_resolver import matches_revision_scope, resolve_fact_conflicts
from knowledge.entity_resolver import EntityResolver, normalize_identifier
from knowledge.schemas import EntityRecord
from retrieval.answer_engine import AegisQueryEngine
from storage.database import db_session
from storage.repositories import KnowledgeRepository


@pytest.fixture(scope="module")
def engine() -> AegisQueryEngine:
    return AegisQueryEngine()


def test_ps04_ps04a_ps40_never_merged() -> None:
    resolver = EntityResolver()
    for eid, name in [("PS-04", "Pressure Sensor 04"), ("PS-04A", "Pressure Sensor 04A"), ("PS-40", "Pressure Sensor 40")]:
        resolver.register_entity(EntityRecord(entity_id=eid, canonical_name=name, entity_type="sensor"))

    # Attempt to register cross-alias must be blocked by boundary guard
    resolver.register_alias("PS-04", "PS-04A", "test", 1.0, "test")
    resolver.register_alias("PS-04", "PS-40", "test", 1.0, "test")

    e1, _, _ = resolver.resolve("PS-04")
    e2, _, _ = resolver.resolve("PS-04A")
    e3, _, _ = resolver.resolve("PS-40")
    assert e1 == "PS-04"
    assert e2 == "PS-04A"
    assert e3 == "PS-40"
    assert len({e1, e2, e3}) == 3


def test_ocr_identifier_variants() -> None:
    assert normalize_identifier("P.S.04-A") == "PS04A"
    resolver = EntityResolver()
    resolver.register_entity(EntityRecord(entity_id="PS-04A", canonical_name="Pressure Sensor 04A", entity_type="sensor"))
    eid, method, conf = resolver.resolve("P.S.04-A")
    assert eid == "PS-04A"
    assert conf >= 0.9


def test_conflicting_operating_pressures_and_low_trust() -> None:
    with db_session(DB_PATH) as conn:
        facts = KnowledgeRepository(conn).get_facts_for_entity("HPU")
    _, conflicts = resolve_fact_conflicts(facts, target_revision="3.2")
    pressure_conflicts = [c for c in conflicts if c.predicate == "normal_operating_pressure"]
    assert len(pressure_conflicts) == 1
    vals = {v["value"] for v in pressure_conflicts[0].values}
    assert {"200", "180", "175"}.issubset(vals)
    low_trust_entries = [v for v in pressure_conflicts[0].values if v["trust_level"] == "low_trust_observation"]
    assert len(low_trust_entries) == 1
    assert low_trust_entries[0]["verification_status"] == "unverified"


def test_firmware_applicability_filtering() -> None:
    assert matches_revision_scope(">= 3.2", "3.2.1") is True
    assert matches_revision_scope(">= 3.2", "3.1") is False
    assert matches_revision_scope("< 3.2", "3.1") is True
    assert matches_revision_scope("< 3.2", "3.2") is False


def test_historical_vs_current_specifications(engine: AegisQueryEngine) -> None:
    resp_before = engine.answer("What was the operating pressure threshold before software revision 3.2, and what changed it?")
    assert "180 bar" in resp_before.answer
    assert any("ECN-1042.pdf" == ev.filename for ev in resp_before.evidence)

    resp_curr = engine.answer("What is the current normal operating pressure for the HPU, and under what conditions does that apply?")
    assert "200 bar" in resp_curr.answer
    assert "3.2" in resp_curr.answer


def test_diagram_topology_and_wiring(engine: AegisQueryEngine) -> None:
    resp = engine.answer("Which components connect directly to the HCS controller, according to the hydraulic schematic?")
    assert resp.status in {"supported", "conflicting_evidence"}
    assert any(ev.filename == "system_diagram_hydraulic.pdf" for ev in resp.evidence)
    assert "PS-04A" in resp.answer
    assert "IV-21" in resp.answer
    assert "HPU" in resp.answer
    assert len(resp.evidence) > 0


def test_unanswerable_questions_abstain(engine: AegisQueryEngine) -> None:
    unanswerable_qs = [
        "What is the maximum continuous operating temperature of PS-04A?",
        "What is the calibration interval for the electrical system diagram's voltage sensor?",
        "Who approved engineering bulletin ECN-1058?",
        "What is the mean time between failures for the isolation valve IV-21?",
        "Is the Aegis Series-7 HCS compatible with a 3-phase 400V supply?",
    ]
    for q in unanswerable_qs:
        resp = engine.answer(q)
        assert resp.status == "insufficient_evidence", f"Failed to abstain for: {q}"
        assert len(resp.limitations) > 0


def test_supported_answers_have_citations(engine: AegisQueryEngine) -> None:
    resp = engine.answer("What must be true before starting the Hydraulic Power Unit?")
    assert resp.status == "supported"
    assert len(resp.evidence) > 0
    for ev in resp.evidence:
        assert ev.filename
        assert ev.source_location


def test_api_endpoints() -> None:
    client = TestClient(app)
    r_health = client.get("/health")
    assert r_health.status_code == 200
    assert r_health.json()["db_exists"] is True

    r_stats = client.get("/stats")
    assert r_stats.status_code == 200
    assert r_stats.json()["total_documents"] == 20

    r_query = client.post("/query", json={"question": "Is PS-04 the same as PS-40?"})
    assert r_query.status_code == 200
    data = r_query.json()
    assert data["status"] == "supported"
    assert "No" in data["answer"]


def test_query_specific_source_retrieval(engine: AegisQueryEngine) -> None:
    cases = {
        "Does the training slide deck introduce any component or alarm not found in the manuals?": {"training_slide_excerpt.pptx"},
        "What sensor ID appears on the diagnostics screenshot?": {"screen_03_diagnostics.png"},
        "What does sensor_ps04a_threshold_bar correspond to in the operator manual?": {"configuration_export.json", "operator_manual.pdf"},
        "Does the 200 bar threshold apply to all Aegis HCS units, or only some?": {"ECN-1042.pdf", "operator_manual.pdf"},
        "Is the system compatible with a 3-phase 400V supply?": {"system_diagram_electrical.png"},
    }
    for question, expected in cases.items():
        response = engine.answer(question)
        cited = {e.filename for e in response.evidence}
        assert expected <= cited, f"{question}: missing {expected - cited}"


def test_q05_change_notice_has_exact_citation_and_claim_mapping(engine: AegisQueryEngine) -> None:
    response = engine.answer("Which document introduced the change from PS-04 to PS-04A?")
    assert response.status == "supported"
    assert "ECN-1042.pdf" in response.answer
    citation = next((e for e in response.evidence if e.filename == "ECN-1042.pdf"), None)
    assert citation is not None
    assert citation.source_location == "Page 1, Section 1"
    mapping = next((m for m in response.retrieval_trace["claim_evidence"] if "replaces component" in m["claim"]), None)
    assert mapping is not None and mapping["supported"] is True
    assert mapping["evidence_filename"] == "ECN-1042.pdf"
    assert mapping["source_location"] == citation.source_location


def test_diagnostics_tag_and_canonical_id_have_separate_sources(engine: AegisQueryEngine) -> None:
    response = engine.answer("What sensor ID appears on the diagnostics screenshot, and does it match a known component?")
    assert response.status == "supported"
    assert "P.S.04-A" in response.answer and "PS-04A" in response.answer
    evidence = {(e.filename, e.source_location) for e in response.evidence}
    assert ("screen_03_diagnostics.png", "Body") in evidence
    assert ("component_register.xlsx", "Sheet 'Components' Row 5") in evidence
    mappings = response.retrieval_trace["claim_evidence"]
    assert len(mappings) == 2 and all(m["supported"] for m in mappings)
    assert {(m["evidence_filename"], m["source_location"]) for m in mappings} == {
        ("screen_03_diagnostics.png", "Body"),
        ("component_register.xlsx", "Sheet 'Components' Row 5"),
    }


def test_revision_change_document_query_cites_primary_change_notice(engine: AegisQueryEngine) -> None:
    response = engine.answer("Which document states the operating pressure change at revision 3.2?")
    assert response.status in {"supported", "conflicting_evidence"}
    assert "ECN-1042.pdf" in response.answer
    assert any(e.filename == "ECN-1042.pdf" and e.source_location == "Page 1, Section 1" for e in response.evidence)
    assert any(m["supported"] and m["evidence_filename"] == "ECN-1042.pdf" for m in response.retrieval_trace["claim_evidence"])


def test_unverified_field_reading_is_reported_with_calibration_limit(engine: AegisQueryEngine) -> None:
    response = engine.answer("What does the field survey report for pressure and how reliable is it?")
    assert response.status == "unverified"
    assert "175 bar" in response.answer
    assert "about 175 bar" in response.answer
    assert "calibrated reference" in response.answer
    assert any(e.filename == "site_survey_notes.docx" for e in response.evidence)


def test_false_replacement_premise_cites_entity_records(engine: AegisQueryEngine) -> None:
    response = engine.answer("Why does PS-40 replace PS-04A?")
    assert response.status == "insufficient_evidence"
    assert "premise is contradicted" in response.answer
    assert any(e.filename == "component_register.xlsx" for e in response.evidence)


def test_unqualified_sensor_pressure_question_is_flagged_ambiguous(engine: AegisQueryEngine) -> None:
    response = engine.answer("Does the sensor use the 180 bar or 200 bar setpoint?")
    assert response.status == "insufficient_evidence"
    assessments = response.retrieval_trace.get("premise_assessments", [])
    assert any(item["status"] == "ambiguous" for item in assessments)


def test_missing_temperature_abstains_without_template(engine: AegisQueryEngine) -> None:
    response = engine.answer("What maximum operating temperature is documented for PS-04A?")
    assert response.status == "insufficient_evidence"
    assert not any("temperature" in claim.lower() and any(ch.isdigit() for ch in claim) for claim in response.claims)


def test_database_foreign_key_integrity() -> None:
    with db_session(DB_PATH) as conn:
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []



def test_unsupported_premises_are_flagged(engine: AegisQueryEngine) -> None:
    cases = {
        "Since PS-04A supports 400V, what is its maximum current?": "unverified",
        "Why does PS-40 replace PS-04A?": "contradicted",
    }
    for question, expected_assessment in cases.items():
        response = engine.answer(question)
        assert response.status == "insufficient_evidence"
        assessments = response.retrieval_trace.get("premise_assessments", [])
        assert assessments and assessments[0]["status"] == expected_assessment
    direct = engine.answer("Does PS-04A require firmware 3.1?")
    assert direct.status == "supported" and "3.2" in direct.answer


def test_predicate_retrieval_does_not_answer_temperature_with_pressure(engine: AegisQueryEngine) -> None:
    response = engine.answer("What is the maximum operating temperature of PS-04A?")
    assert response.status == "insufficient_evidence"
    assert not any("normal operating pressure" in claim.lower() for claim in response.claims)
    assert response.evidence == []
    assert "not established by the supplied documentation" in response.answer
    assert "maximum_operating_temperature" in response.retrieval_trace["missing_predicates"]


@pytest.mark.parametrize("question", [
    "What is the maximum operating temperature of PS-04A?",
    "What is the maximum operating temperature of PS-04?",
    "What is the maximum operating temperature of an unidentified pressure sensor?",
])
def test_missing_temperature_for_known_or_unknown_sensor_abstains(engine: AegisQueryEngine, question: str) -> None:
    response = engine.answer(question)
    assert response.status == "insufficient_evidence"
    assert "maximum operating temperature" in response.answer.lower()
    assert "not established" in response.answer.lower()
    assert response.retrieval_trace["missing_predicates"] == ["maximum_operating_temperature"]
    assert response.claims == []
    assert response.evidence == []
    assert any("Search candidates examined" in limitation for limitation in response.limitations)


def test_multipart_known_pressure_and_missing_temperature_is_explicit(engine: AegisQueryEngine) -> None:
    response = engine.answer("What are the operating pressure and maximum temperature for PS-04A?")
    assert response.status in {"partially_supported", "conflicting_evidence"}
    assert any("200 bar" in claim for claim in response.claims)
    assert "maximum operating temperature" in response.answer.lower()
    assert "not established" in response.answer.lower()
    assert response.retrieval_trace["missing_predicates"] == ["maximum_operating_temperature"]
    assert not any("temperature" in claim.lower() and any(ch.isdigit() for ch in claim) for claim in response.claims)


def test_claims_have_source_matched_evidence(engine: AegisQueryEngine) -> None:
    response = engine.answer("What is the location of IV-21?")
    mappings = response.retrieval_trace.get("claim_evidence", [])
    assert mappings and all(m["supported"] and m["evidence_filename"] for m in mappings)


def test_revision_requirement_mismatch_is_explained(engine: AegisQueryEngine) -> None:
    response = engine.answer("Does PS-04A require firmware 3.1?")
    assert response.status == "supported"
    assert "3.2" in response.answer
    assert "below that minimum" in response.retrieval_trace["premise_assessments"][0]["explanation"]


def test_form_fit_replacement_claim_uses_ec_notice(engine: AegisQueryEngine) -> None:
    response = engine.answer("Is PS-04A a form-fit-function replacement for PS-04?")
    assert response.status == "supported"
    assert "not a form-fit-function replacement" in response.answer.lower()
    assert any(e.filename == "ECN-1042.pdf" for e in response.evidence)


@pytest.mark.parametrize("question,source,location", [
    ("What changes were introduced by ECN-1042?", "operator_manual.pdf", "Page 1"),
    ("What is the relationship between PS-04 and PS-04A according to ECN-1042?", "ECN-1042.pdf", "Page 1, Section 1"),
    ("Which pressure sensor replaced PS-04?", "ECN-1042.pdf", "Page 1, Section 1"),
])
def test_replacement_relation_wordings_retrieve_source(engine: AegisQueryEngine, question: str, source: str, location: str) -> None:
    response = engine.answer(question)
    assert response.status == "supported"
    assert "PS-04A" in response.answer and "PS-04" in response.answer
    assert "3.2" in response.answer
    citation = next((e for e in response.evidence if e.filename == source), None)
    assert citation is not None
    assert citation.source_location == location
    assert "software revision 3.2" in citation.raw_text.lower()
    assert ("superseded by PS-04A" in citation.raw_text if source == "operator_manual.pdf"
            else "is replaced by pressure sensor PS-04A" in citation.raw_text)
    maps = response.retrieval_trace.get("claim_evidence", [])
    assert any(m["supported"] and m["evidence_filename"] == source
               and m["source_location"] == citation.source_location for m in maps)


def test_unrelated_component_pair_relationship_abstains(engine: AegisQueryEngine) -> None:
    response = engine.answer("What is the relationship between PS-40 and IV-21?")
    assert response.status == "insufficient_evidence"
    assert not response.claims
    assert not response.evidence


def test_supersedes_edge_direction_and_source_provenance() -> None:
    with db_session(DB_PATH) as conn:
        rels = KnowledgeRepository(conn).get_relationships_for_entity("PS-04")
    rel = next(r for r in rels if r["relationship_type"] == "SUPERSEDES")
    assert rel["source_entity_id"] == "PS-04A"
    assert rel["target_entity_id"] == "PS-04"
    assert rel["filename"] == "ECN-1042.pdf"
    assert rel["source_location"] == "ECN-1042 Sec 1"
    assert rel["metadata_json"] == '{"effective_revision": "3.2"}'
    assert "effective software revision 3.2" in rel["evidence_text"].lower()


def test_topology_question_uses_hydraulic_diagram_without_named_entity(engine: AegisQueryEngine) -> None:
    response = engine.answer("Which parts connect by purple control lines in the hydraulic diagram?")
    assert any(e.filename == "system_diagram_hydraulic.pdf" for e in response.evidence)
    assert "PS-04A" in response.answer and "IV-21" in response.answer


def test_unverified_rating_premise_blocks_multi_part_answer(engine: AegisQueryEngine) -> None:
    response = engine.answer("Since PS-04A supports 400V, what is its maximum current?")
    assert response.status == "insufficient_evidence"
    assert response.retrieval_trace["premise_assessments"][0]["status"] == "unverified"
    assert not response.claims
