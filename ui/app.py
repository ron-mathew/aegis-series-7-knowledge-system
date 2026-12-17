"""Streamlit UI for the Aegis Series-7 Industrial Knowledge Assistant."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import DB_PATH
from knowledge.conflict_resolver import resolve_fact_conflicts
from retrieval.answer_engine import AegisQueryEngine
from storage.database import db_session
from storage.repositories import KnowledgeRepository

st.set_page_config(
    page_title="Aegis Series-7 Knowledge Assistant",
    page_icon="⚙️",
    layout="wide",
)


@st.cache_resource
def load_engine() -> AegisQueryEngine:
    return AegisQueryEngine()


def load_dashboard_data() -> dict:
    with db_session(DB_PATH) as conn:
        repo = KnowledgeRepository(conn)
        stats = repo.get_stats()
        docs = repo.list_documents()
        entities = repo.list_entities()
        aliases = repo.list_aliases()
        unresolved = repo.list_unresolved_aliases()
        facts = repo.get_all_facts()
        rels = repo.get_all_relationships()
        revs = repo.list_revisions()
        _, conflicts = resolve_fact_conflicts(facts)
    return {
        "stats": stats,
        "docs": docs,
        "entities": entities,
        "aliases": aliases,
        "unresolved": unresolved,
        "facts": facts,
        "rels": rels,
        "revs": revs,
        "conflicts": conflicts,
    }


st.title("Aegis Series-7 HCS — Industrial Knowledge Assistant")
st.caption("Evidence-grounded, revision-aware retrieval across 20 heterogeneous engineering documents")

if not DB_PATH.exists():
    st.error(f"Knowledge database not found at `{DB_PATH}`. Run `python scripts/build_knowledge_base.py` first.")
    st.stop()

engine = load_engine()
data = load_dashboard_data()

with st.sidebar:
    st.header("Query Conditions")
    fw_rev = st.selectbox(
        "Target Software / Firmware Revision",
        options=["Auto-detect from question", "3.0", "3.1", "3.2", "3.2.1"],
        index=0,
    )
    selected_rev = None if fw_rev == "Auto-detect from question" else fw_rev
    include_low_trust = st.checkbox("Include low-trust field notes (flagged)", value=True)
    st.divider()
    st.metric("Documents Ingested", f"{data['stats']['successful_extractions']} / {data['stats']['total_documents']}")
    st.metric("Canonical Entities", data["stats"]["total_entities"])
    st.metric("Provenance-Linked Facts", data["stats"]["total_facts"])
    st.metric("Conflict / Version Groups", len(data["conflicts"]))

tab_chat, tab_explorer, tab_dashboard = st.tabs(["Query & Evidence", "Knowledge Explorer", "Dataset Dashboard"])

with tab_chat:
    if "history" not in st.session_state:
        st.session_state.history = []

    question = st.chat_input("Ask about Aegis Series-7 HCS (e.g., 'What is the current normal operating pressure for the HPU?')")
    if question:
        resp = engine.answer(question, firmware_revision=selected_rev, include_low_trust=include_low_trust)
        st.session_state.history.append((question, resp))

    for idx, (q_text, resp) in enumerate(reversed(st.session_state.history)):
        with st.container(border=True):
            st.markdown(f"**Question:** {q_text}")
            status_color = {
                "supported": "green",
                "partially_supported": "orange",
                "conflicting_evidence": "orange",
                "insufficient_evidence": "red",
                "unverified": "red",
            }.get(resp.status, "blue")
            st.markdown(f"**Status:** :{status_color}[`{resp.status}`] &nbsp;|&nbsp; **Overall Confidence:** `{resp.confidence.overall_confidence:.2f}`")
            st.write(resp.answer)

            c1, c2, c3 = st.columns(3)
            c1.metric("Extraction Conf.", f"{resp.confidence.extraction_confidence:.2f}")
            c2.metric("Entity Res. Conf.", f"{resp.confidence.entity_resolution_confidence:.2f}")
            c3.metric("Evidence Conf.", f"{resp.confidence.evidence_confidence:.2f}")

            if resp.conditions:
                st.info("**Applicable Conditions:** " + " | ".join(resp.conditions))
            if resp.limitations:
                st.warning("**Limitations / Missing Information:**\n" + "\n".join(f"- {l}" for l in resp.limitations))

            col_ev, col_conf = st.columns(2)
            with col_ev:
                with st.expander(f"Evidence Panel ({len(resp.evidence)} sources)", expanded=(idx == 0)):
                    if not resp.evidence:
                        st.write("No supporting evidence found.")
                    for ev in resp.evidence:
                        st.markdown(
                            f"- **{ev.filename}** (`{ev.trust_level}` | rev: `{ev.revision or 'N/A'}` | loc: `{ev.source_location}`)\n"
                            f"  > {ev.raw_text}"
                        )
            with col_conf:
                with st.expander(f"Conflict Panel ({len(resp.conflicts)} conflicts)", expanded=(idx == 0 and bool(resp.conflicts))):
                    if not resp.conflicts:
                        st.write("No conflicting values detected for retrieved facts.")
                    for cf in resp.conflicts:
                        st.markdown(f"**{cf.subject} -> `{cf.predicate}`**")
                        st.write(cf.resolution_explanation)
                        st.dataframe(pd.DataFrame(cf.values), use_container_width=True, hide_index=True)

with tab_explorer:
    sub_e, sub_a, sub_f, sub_r, sub_d, sub_rev = st.tabs(
        ["Components", "Aliases", "Facts", "Relationships", "Documents", "Revision History"]
    )
    with sub_e:
        st.dataframe(pd.DataFrame(data["entities"]), use_container_width=True, hide_index=True)
    with sub_a:
        st.dataframe(pd.DataFrame(data["aliases"]), use_container_width=True, hide_index=True)
    with sub_f:
        df_f = pd.DataFrame(data["facts"])
        cols = [c for c in ["subject_entity_id", "predicate", "object_value", "unit", "applicable_revision", "filename", "source_location", "trust_level", "verification_status"] if c in df_f.columns]
        st.dataframe(df_f[cols], use_container_width=True, hide_index=True)
    with sub_r:
        df_r = pd.DataFrame(data["rels"])
        cols = [c for c in ["source_entity_id", "relationship_type", "target_entity_id", "filename", "source_location", "confidence"] if c in df_r.columns]
        st.dataframe(df_r[cols], use_container_width=True, hide_index=True)
    with sub_d:
        df_d = pd.DataFrame(data["docs"])
        cols = [c for c in ["filename", "document_type", "document_number", "revision", "trust_level", "extraction_method", "extraction_status"] if c in df_d.columns]
        st.dataframe(df_d[cols], use_container_width=True, hide_index=True)
    with sub_rev:
        st.dataframe(pd.DataFrame(data["revs"]), use_container_width=True, hide_index=True)

with tab_dashboard:
    s = data["stats"]
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Documents", s["total_documents"])
    m2.metric("Successful Extractions", s["successful_extractions"])
    m3.metric("Failed Extractions", s["failed_extractions"])
    m4.metric("Unresolved Aliases", s["unresolved_aliases"])

    m5, m6, m7, m8 = st.columns(4)
    m5.metric("Entities", s["total_entities"])
    m6.metric("Aliases", s["total_aliases"])
    m7.metric("Facts", s["total_facts"])
    m8.metric("Relationships", s["total_relationships"])

    st.subheader("Detected Conflicts & Version Transitions")
    for cf in data["conflicts"]:
        with st.expander(f"{cf.subject} — {cf.predicate}"):
            st.write(cf.resolution_explanation)
            st.dataframe(pd.DataFrame(cf.values), use_container_width=True, hide_index=True)
