"""Layered Entity Resolution Engine for Aegis Series-7 HCS.

Strictly distinguishes PS-04, PS-04A, and PS-40, and never models
replacement relationships (PS-04 -> PS-04A) as aliases.
"""

from __future__ import annotations

import hashlib
import re
from typing import Optional

from knowledge.schemas import AliasRecord, EntityRecord, UnifiedDocument


def normalize_identifier(raw: str) -> str:
    """Conservative identifier normalization: uppercase, strip spaces/dots/hyphens/underscores."""
    cleaned = raw.strip().upper()
    cleaned = re.sub(r"[\s.\-_]+", "", cleaned)
    return cleaned


def _make_id(prefix: str, *parts: str) -> str:
    raw = "|".join(parts)
    return f"{prefix}_{hashlib.md5(raw.encode('utf-8')).hexdigest()[:12]}"


# Explicit domain-grounded boundary guards: these normalized forms must NEVER cross-resolve
PROTECTED_DISTINCT_GROUPS: list[set[str]] = [
    {"PS04", "PS04A", "PS40"},
]

# Contextual/footnote/config mappings grounded in dataset documents
EXPLICIT_DOCUMENT_ALIASES: list[tuple[str, str, str, str, float]] = [
    # (original_identifier, canonical_entity_id, resolution_method, supporting_evidence, confidence)
    ("HP unit", "HPU", "explicit_manual_synonym", "AEG-OM-700 Rev 4 Sec 1 & screen_01_home.png", 0.99),
    ("Hydraulic Unit", "HPU", "explicit_glossary_synonym", "AEG-OM-700 Rev 4 Sec 1 & AEG-GL-700 Rev 2", 0.99),
    ("Hydraulic Power Pack", "HPU", "explicit_register_alias", "AEG-CR-700 & legacy_manual_v1.html", 0.99),
    ("hydraulic pack", "HPU", "explicit_training_alias", "training_slide_excerpt.pptx Slide 2", 0.95),
    ("the unit", "HPU", "contextual_training_alias", "training_slide_excerpt.pptx Slide 2", 0.85),
    ("P.S.04-A", "PS-04A", "conservative_normalization", "screen_03_diagnostics.png (physical unit label variant)", 0.98),
    ("PRESSURE XDCR", "PS-04A", "wiring_footnote_mapping", "AEG-DWG-W03 footnote & AEG-CR-700 TB-7 note", 0.98),
    ("PRESSURE XDCR (field device)", "PS-04A", "wiring_footnote_mapping", "AEG-DWG-W03 footnote", 0.98),
    ("sensor_ps04a", "PS-04A", "config_key_mapping", "configuration_export.json sensors.sensor_ps04a_*", 0.97),
    ("sensor_ps04", "PS-04", "config_key_mapping", "configuration_export.json revision_applicability.sensor_ps04_legacy_threshold_bar", 0.97),
    ("sensor_ps40", "PS-40", "config_key_mapping", "configuration_export.json sensors.sensor_ps40_zone", 0.97),
    ("IV-21 SOLENOID", "IV-21", "wiring_actuator_mapping", "AEG-DWG-W03 Connector J-15", 0.95),
    ("IV-21 VALVE DRIVER", "IV-21", "electrical_driver_mapping", "AEG-DWG-E02", 0.93),
    ("Controller", "PLC-03", "explicit_register_alias", "AEG-CR-700", 0.98),
    ("Aegis Controller", "PLC-03", "explicit_register_alias", "AEG-CR-700 & legacy_manual_v1.html", 0.98),
    ("HCS Controller", "PLC-03", "explicit_register_alias", "AEG-OM-700 & AEG-DWG-H01", 0.99),
    ("PLC-03 I/O RACK", "PLC-03", "subassembly_mapping", "AEG-DWG-E02", 0.92),
    ("Terminal Block TB-7", "TB-7", "conservative_normalization", "AEG-DWG-W03", 0.99),
    ("MAIN DISCONNECT Q1", "Q1", "conservative_normalization", "AEG-DWG-E02", 0.99),
    ("CONTROL XFMR T1 480:120V", "T1", "conservative_normalization", "AEG-DWG-E02", 0.99),
    ("E-STOP SAFETY RELAY KA1", "KA1", "conservative_normalization", "AEG-DWG-E02", 0.98),
]


class EntityResolver:
    """Builds canonical entities and resolves identifiers with full provenance."""

    def __init__(self) -> None:
        self.entities: dict[str, EntityRecord] = {}
        self.aliases: dict[str, AliasRecord] = {}
        self.norm_to_entity: dict[str, str] = {}
        self.exact_to_entity: dict[str, str] = {}
        self.unresolved: list[dict] = []

    def register_entity(self, entity: EntityRecord) -> None:
        self.entities[entity.entity_id] = entity
        self.exact_to_entity[entity.entity_id.upper()] = entity.entity_id
        self.exact_to_entity[entity.canonical_name.upper()] = entity.entity_id
        self.norm_to_entity[normalize_identifier(entity.entity_id)] = entity.entity_id
        self.norm_to_entity[normalize_identifier(entity.canonical_name)] = entity.entity_id

    def register_alias(
        self,
        entity_id: str,
        original_identifier: str,
        resolution_method: str,
        confidence: float,
        supporting_evidence: str,
    ) -> None:
        norm = normalize_identifier(original_identifier)
        if not norm:
            return
        # Boundary guard: never alias PS-04 to PS-04A or PS-40
        target_norm = normalize_identifier(entity_id)
        for group in PROTECTED_DISTINCT_GROUPS:
            if norm in group and target_norm in group and norm != target_norm:
                return

        alias_id = _make_id("alias", entity_id, original_identifier)
        self.aliases[alias_id] = AliasRecord(
            alias_id=alias_id,
            entity_id=entity_id,
            original_identifier=original_identifier,
            normalized_identifier=norm,
            resolution_method=resolution_method,
            resolution_confidence=confidence,
            supporting_evidence=supporting_evidence,
        )
        self.exact_to_entity[original_identifier.strip().upper()] = entity_id
        if norm not in self.norm_to_entity:
            self.norm_to_entity[norm] = entity_id

    def build_from_documents(self, docs: list[UnifiedDocument]) -> None:
        """Populate canonical entities and aliases from Component Register + known system entities."""
        # 1. Seed from component_register.xlsx
        for doc in docs:
            if doc.filename == "component_register.xlsx":
                for tbl in doc.tables:
                    for row in tbl.rows:
                        if len(row) < 6:
                            continue
                        comp_id, common_name, known_aliases, location, status, notes = row[:6]
                        comp_id = comp_id.strip()
                        if not comp_id:
                            continue
                        etype = "alarm" if comp_id.startswith("A") and comp_id[1:].isdigit() else "component"
                        self.register_entity(
                            EntityRecord(
                                entity_id=comp_id,
                                canonical_name=common_name,
                                entity_type=etype,
                                description=notes,
                                location=location,
                                lifecycle_status=status,
                                metadata={"source": doc.filename},
                            )
                        )
                        self.register_alias(
                            comp_id, comp_id, "exact_canonical", 1.0, f"{doc.filename} ({tbl.sheet_name})"
                        )
                        self.register_alias(
                            comp_id, common_name, "exact_common_name", 1.0, f"{doc.filename} ({tbl.sheet_name})"
                        )
                        if known_aliases and known_aliases not in ("—", "-", "N/A"):
                            for raw_alias in re.split(r"[;,]", known_aliases):
                                a = raw_alias.strip()
                                if a:
                                    self.register_alias(
                                        comp_id, a, "explicit_register_alias", 0.99, f"{doc.filename} ({tbl.sheet_name})"
                                    )

        # 2. Add diagram/system entities not in component_register.xlsx
        extra_entities = [
            EntityRecord(
                entity_id="MAIN_RESERVOIR",
                canonical_name="Main Reservoir",
                entity_type="reservoir",
                description="Primary hydraulic fluid reservoir connected to HPU and Press Circuit.",
                location="HPU Skid",
                lifecycle_status="Active",
            ),
            EntityRecord(
                entity_id="AUX_RESERVOIR",
                canonical_name="Auxiliary Reservoir",
                entity_type="reservoir",
                description="Secondary reservoir for peak demand on Line 4/5 configurations.",
                location="Line 4/5 Configuration",
                lifecycle_status="Active",
            ),
            EntityRecord(
                entity_id="PRESS_CIRCUIT",
                canonical_name="Press Circuit",
                entity_type="subsystem",
                description="Downstream hydraulic press circuit supplied by HPU through IV-21.",
                location="Press Line",
                lifecycle_status="Active",
            ),
            EntityRecord(
                entity_id="J-14",
                canonical_name="Connector J-14",
                entity_type="connector",
                description="Wiring connector between TB-7 and PRESSURE XDCR (PS-04A).",
                location="Field / Control Cabinet 1",
                lifecycle_status="Active",
            ),
            EntityRecord(
                entity_id="J-15",
                canonical_name="Connector J-15",
                entity_type="connector",
                description="Wiring connector between TB-7 and IV-21 Solenoid.",
                location="Field / Control Cabinet 1",
                lifecycle_status="Active",
            ),
            EntityRecord(
                entity_id="KA1",
                canonical_name="E-Stop Safety Relay KA1",
                entity_type="safety_relay",
                description="Emergency stop safety relay connected to PLC-03 I/O Rack.",
                location="Control Cabinet 1",
                lifecycle_status="Active",
            ),
            EntityRecord(
                entity_id="PSU-24V",
                canonical_name="PLC-03 24VDC Power Supply",
                entity_type="power_supply",
                description="24VDC power supply fed by Control Transformer T1 480:120V.",
                location="Control Cabinet 1",
                lifecycle_status="Active",
            ),
            EntityRecord(
                entity_id="LOOP-24V",
                canonical_name="Sensor Loop Power 24VDC",
                entity_type="power_supply",
                description="24VDC loop power feeding the pressure transducer loop (AEG-DWG-W03).",
                location="Control Cabinet 1",
                lifecycle_status="Active",
            ),
            EntityRecord(
                entity_id="HYDROFLUID-32",
                canonical_name="Aegis HydroFluid-32",
                entity_type="consumable",
                description="ISO VG 32 hydraulic fluid for Aegis Series-7 HPU (SDS HF32-SDS-06).",
                location="Hydraulic Reservoir",
                lifecycle_status="Active",
            ),
        ]
        for ent in extra_entities:
            if ent.entity_id not in self.entities:
                self.register_entity(ent)

        # 3. Register explicit document-grounded aliases
        for orig, cid, method, ev, conf in EXPLICIT_DOCUMENT_ALIASES:
            if cid in self.entities:
                self.register_alias(cid, orig, method, conf, ev)

    def resolve(self, identifier: str) -> tuple[Optional[str], str, float]:
        """Resolve an identifier string to (entity_id, method, confidence)."""
        if not identifier:
            return None, "empty", 0.0
        upper = identifier.strip().upper()
        if upper in self.exact_to_entity:
            return self.exact_to_entity[upper], "exact_or_explicit", 1.0

        norm = normalize_identifier(identifier)
        if norm in self.norm_to_entity:
            return self.norm_to_entity[norm], "conservative_normalization", 0.96

        # Rule-based OCR confusion recovery (e.g. O vs 0, I vs 1) ONLY if not in protected group ambiguity
        ocr_norm = norm.replace("O", "0")
        if ocr_norm in self.norm_to_entity and ocr_norm not in {"PS04", "PS04A", "PS40"}:
            return self.norm_to_entity[ocr_norm], "ocr_char_normalization", 0.85

        return None, "unresolved", 0.0

    def extract_entities_from_text(self, text: str) -> list[tuple[str, str, float]]:
        """Find all canonical entity IDs mentioned in a text string."""
        found: dict[str, tuple[str, float]] = {}
        # Check longest aliases first to prevent PS-04 matching inside PS-04A
        sorted_aliases = sorted(self.exact_to_entity.items(), key=lambda x: len(x[0]), reverse=True)
        upper_text = text.upper()

        # First handle PS-04A, PS-04, PS-40 with strict token boundaries
        for pat, cid in [
            (r"\bP\.?S\.?04[\-\s]?A\b|\bP04A\b", "PS-04A"),
            (r"\bPS[\-\s]?40\b|\bP40\b", "PS-40"),
            (r"\bPS[\-\s]?04\b(?!A)|\bP04\b(?!A)", "PS-04"),
        ]:
            if re.search(pat, upper_text):
                found[cid] = ("regex_boundary", 0.98)

        for alias_upper, cid in sorted_aliases:
            if cid in found:
                continue
            if len(alias_upper) < 2:
                continue
            # Use word-boundary match
            escaped = re.escape(alias_upper)
            if re.search(rf"(?<![A-Z0-9]){escaped}(?![A-Z0-9])", upper_text):
                found[cid] = ("exact_or_alias_match", 0.95)

        return [(cid, method, conf) for cid, (method, conf) in found.items()]
