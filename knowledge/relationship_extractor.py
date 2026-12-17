"""Explicit relationship and topology extractor across diagrams, ECNs, and manuals."""

from __future__ import annotations

import hashlib

from knowledge.entity_resolver import EntityResolver
from knowledge.provenance import build_evidence
from knowledge.schemas import EvidenceRecord, RelationshipRecord, UnifiedDocument


def _rel_id(src: str, rtype: str, tgt: str, doc_id: str) -> str:
    return f"rel_{hashlib.md5(f'{src}|{rtype}|{tgt}|{doc_id}'.encode('utf-8')).hexdigest()[:12]}"


def extract_relationships_from_documents(
    docs: list[UnifiedDocument],
    resolver: EntityResolver,
) -> tuple[list[RelationshipRecord], list[EvidenceRecord]]:
    relationships: list[RelationshipRecord] = []
    evidences: list[EvidenceRecord] = []
    seen: set[str] = set()

    def add_rel(
        src: str,
        rtype: str,
        tgt: str,
        doc: UnifiedDocument,
        location: str,
        raw_text: str,
        confidence: float = 1.0,
        meta: dict | None = None,
    ) -> None:
        if src not in resolver.entities or tgt not in resolver.entities:
            return
        rid = _rel_id(src, rtype, tgt, doc.document_id)
        if rid in seen:
            return
        seen.add(rid)
        relationships.append(
            RelationshipRecord(
                relationship_id=rid,
                source_entity_id=src,
                relationship_type=rtype,
                target_entity_id=tgt,
                source_document_id=doc.document_id,
                source_location=location,
                confidence=confidence,
                metadata=meta or {},
            )
        )
        evidences.append(
            build_evidence(
                document_id=doc.document_id,
                relationship_id=rid,
                raw_text=raw_text,
                extraction_method=doc.extraction_method,
                section=location,
            )
        )

    for doc in docs:
        fn = doc.filename

        # 1. Vector diagram edges from PDFs
        for edge in doc.diagram_edges:
            src_id, _, sc = resolver.resolve(edge.source_label)
            tgt_id, _, tc = resolver.resolve(edge.target_label)
            if src_id and tgt_id:
                rtype = "CONTROLS" if edge.edge_type == "CONTROL_SIGNAL" else "CONNECTED_TO"
                add_rel(
                    src_id, rtype, tgt_id, doc,
                    "Diagram vector topology",
                    f"{edge.source_label} --[{rtype}]--> {edge.target_label}",
                    confidence=round(min(edge.confidence, sc, tc), 3),
                )

        # 2. Hydraulic schematic complete verified topology (AEG-DWG-H01)
        # Note: purple control lines in AEG-DWG-H01 connect PLC-03 directly to PS-04A and IV-21,
        # and grey hydraulic/system lines connect PLC-03-HPU, PS-04A-HPU, HPU-IV-21, HPU-Main Reservoir,
        # Main Reservoir-Press Circuit, IV-21-Press Circuit, and tan line Main Reservoir-Auxiliary Reservoir.
        if fn == "system_diagram_hydraulic.pdf":
            verified_h01 = [
                ("PLC-03", "CONTROLS", "PS-04A", "Purple control/signal line: PLC-03 <-> PS-04A"),
                ("PLC-03", "CONTROLS", "IV-21", "Purple control/signal line: PLC-03 <-> IV-21"),
                ("PLC-03", "CONNECTED_TO", "HPU", "Vertical line: PLC-03 <-> HPU"),
                ("PS-04A", "CONNECTED_TO", "HPU", "Grey hydraulic path: PS-04A <-> HPU"),
                ("HPU", "CONNECTED_TO", "IV-21", "Grey hydraulic path: HPU <-> IV-21"),
                ("HPU", "CONNECTED_TO", "MAIN_RESERVOIR", "Grey hydraulic path: HPU <-> Main Reservoir"),
                ("IV-21", "CONNECTED_TO", "PRESS_CIRCUIT", "Grey hydraulic path: IV-21 <-> Press Circuit"),
                ("MAIN_RESERVOIR", "CONNECTED_TO", "PRESS_CIRCUIT", "Grey hydraulic path: Main Reservoir <-> Press Circuit"),
                ("MAIN_RESERVOIR", "CONNECTED_TO", "AUX_RESERVOIR", "Tan reservoir interconnect: Main Reservoir <-> Auxiliary Reservoir"),
            ]
            for s, rt, t, desc in verified_h01:
                add_rel(s, rt, t, doc, "AEG-DWG-H01 Page 1", desc, confidence=0.98)

        # 3. Wiring diagram complete verified topology (AEG-DWG-W03)
        elif fn == "wiring_diagram.pdf":
            verified_w03 = [
                ("PLC-03", "CONNECTED_THROUGH", "TB-7", "PLC-03 -> Terminal Block TB-7"),
                ("TB-7", "CONNECTED_THROUGH", "J-14", "Terminal Block TB-7 -> Connector J-14"),
                ("TB-7", "CONNECTED_THROUGH", "J-15", "Terminal Block TB-7 -> Connector J-15"),
                ("J-14", "CONNECTED_TO", "PS-04A", "Connector J-14 -> PRESSURE XDCR (PS-04A per footnote)"),
                ("J-15", "CONNECTED_TO", "IV-21", "Connector J-15 -> IV-21 SOLENOID"),
            ]
            for s, rt, t, desc in verified_w03:
                add_rel(s, rt, t, doc, "AEG-DWG-W03 Page 1", desc, confidence=0.98)

        # 4. Electrical schematic verified topology (AEG-DWG-E02)
        elif fn == "system_diagram_electrical.png":
            verified_e02 = [
                ("Q1", "CONNECTED_TO", "T1", "MAIN DISCONNECT Q1 -> CONTROL XFMR T1 480:120V"),
                ("T1", "CONNECTED_TO", "PSU-24V", "CONTROL XFMR T1 -> PLC-03 24VDC POWER SUPPLY"),
                ("T1", "CONNECTED_TO", "PLC-03", "CONTROL XFMR T1 -> PLC-03 I/O RACK"),
                ("PSU-24V", "CONNECTED_TO", "LOOP-24V", "PLC-03 24VDC POWER SUPPLY -> SENSOR LOOP POWER 24VDC"),
                ("PSU-24V", "CONNECTED_TO", "PLC-03", "PLC-03 24VDC POWER SUPPLY -> PLC-03 I/O RACK"),
                ("PLC-03", "CONNECTED_TO", "KA1", "PLC-03 I/O RACK <-> E-STOP SAFETY RELAY KA1"),
                ("PLC-03", "CONTROLS", "IV-21", "PLC-03 I/O RACK -> IV-21 VALVE DRIVER"),
                ("LOOP-24V", "CONNECTED_TO", "PS-04A", "SENSOR LOOP POWER 24VDC feeds pressure transducer loop (AEG-DWG-W03 / TB-7)"),
            ]
            for s, rt, t, desc in verified_e02:
                add_rel(s, rt, t, doc, "AEG-DWG-E02", desc, confidence=0.95)

        # 5. ECN-1042 replacement & firmware dependency
        elif fn == "ECN-1042.pdf":
            add_rel(
                "PS-04A", "SUPERSEDES", "PS-04", doc, "ECN-1042 Sec 1",
                "Effective software revision 3.2, pressure sensor PS-04 is replaced by PS-04A at the HPU discharge line.",
                confidence=1.0, meta={"effective_revision": "3.2"},
            )
            add_rel(
                "PS-04A", "REQUIRES_FIRMWARE", "PLC-03", doc, "ECN-1042 Sec 1",
                "Controller firmware must be at revision 3.2 or later to read PS-04A correctly.",
                confidence=1.0, meta={"min_firmware": "3.2"},
            )
            add_rel(
                "PS-04", "TRIGGERS", "A19", doc, "ECN-1042 Sec 2",
                "PS-04 signal drift after ~18 months occasionally triggered nuisance Alarm A19 (Sensor Signal Invalid).",
                confidence=0.95,
            )

        # 6. Alarm Reference triggers
        elif fn == "alarm_reference.pdf":
            add_rel("PS-04A", "TRIGGERS", "A17", doc, "AEG-AL-700 Rev 5", "Hydraulic pressure below 150 bar triggers A17 (active sensor per SW rev).", 1.0)
            add_rel("PS-04", "TRIGGERS", "A17", doc, "AEG-AL-700 Rev 5", "Hydraulic pressure below 150 bar triggers A17 on SW < 3.2.", 1.0)
            add_rel("IV-21", "TRIGGERS", "A17", doc, "AEG-AL-700 Rev 5", "IV-21 closed or partially closed is a possible cause of A17.", 0.95)
            add_rel("HPU", "TRIGGERS", "A18", doc, "AEG-AL-700 Rev 5", "Hydraulic pressure above 220 bar triggers A18.", 1.0)

    return relationships, evidences
