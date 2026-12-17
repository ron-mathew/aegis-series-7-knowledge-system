"""Pydantic schemas for the Aegis intermediate representation and query responses."""

from __future__ import annotations

from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


TrustLevel = Literal[
    "ecn",
    "official_spec",
    "official_reference",
    "official_diagram",
    "config_export",
    "hmi_observation",
    "field_record",
    "training_material",
    "superseded_spec",
    "low_trust_observation",
    "irrelevant_noise",
]

ResponseStatus = Literal[
    "supported",
    "partially_supported",
    "conflicting_evidence",
    "insufficient_evidence",
    "unverified",
]


class ExtractedBlock(BaseModel):
    """A single extracted text block with exact source provenance."""

    block_id: str
    block_type: str = "paragraph"  # paragraph | heading | warning | note | ocr_line | json_kv | diagram_label
    text: str
    page_number: Optional[int] = None
    section: Optional[str] = None
    slide_number: Optional[int] = None
    bounding_box: Optional[list[float]] = None
    confidence: float = 1.0
    metadata: dict[str, Any] = Field(default_factory=dict)


class ExtractedTable(BaseModel):
    """A structured table extracted from a document."""

    table_id: str
    table_name: Optional[str] = None
    page_number: Optional[int] = None
    sheet_name: Optional[str] = None
    slide_number: Optional[int] = None
    headers: list[str] = Field(default_factory=list)
    rows: list[list[str]] = Field(default_factory=list)
    footnotes: list[str] = Field(default_factory=list)
    confidence: float = 1.0


class DiagramEdge(BaseModel):
    """An edge extracted from a schematic or wiring diagram."""

    source_label: str
    target_label: str
    edge_type: str = "CONNECTED_TO"
    line_style: Optional[str] = None
    color_hex: Optional[str] = None
    confidence: float = 1.0
    needs_manual_verification: bool = False
    notes: Optional[str] = None


class UnifiedDocument(BaseModel):
    """Unified intermediate representation produced by format-specific extractors."""

    document_id: str
    filename: str
    relative_path: str
    file_format: str
    document_type: str
    document_number: Optional[str] = None
    revision: Optional[str] = None
    publication_date: Optional[str] = None
    effective_date: Optional[str] = None
    trust_level: TrustLevel
    file_hash: str
    extraction_method: str
    extraction_status: Literal["success", "partial", "failed"] = "success"
    extraction_warnings: list[str] = Field(default_factory=list)
    blocks: list[ExtractedBlock] = Field(default_factory=list)
    tables: list[ExtractedTable] = Field(default_factory=list)
    diagram_edges: list[DiagramEdge] = Field(default_factory=list)
    raw_json: Optional[dict[str, Any]] = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class DocumentRecord(BaseModel):
    document_id: str
    filename: str
    document_type: str
    document_number: Optional[str] = None
    revision: Optional[str] = None
    publication_date: Optional[str] = None
    effective_date: Optional[str] = None
    trust_level: str
    file_hash: str
    extraction_method: str
    extraction_status: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class EntityRecord(BaseModel):
    entity_id: str
    canonical_name: str
    entity_type: str
    description: Optional[str] = None
    location: Optional[str] = None
    lifecycle_status: str = "Active"
    metadata: dict[str, Any] = Field(default_factory=dict)


class AliasRecord(BaseModel):
    alias_id: str
    entity_id: str
    original_identifier: str
    normalized_identifier: str
    resolution_method: str
    resolution_confidence: float
    supporting_evidence: str


class FactRecord(BaseModel):
    fact_id: str
    subject_entity_id: str
    predicate: str
    object_value: str
    value_type: str = "string"
    unit: Optional[str] = None
    valid_from: Optional[str] = None
    valid_to: Optional[str] = None
    applicable_revision: Optional[str] = None
    firmware_scope: Optional[str] = None
    source_document_id: str
    source_location: str
    extraction_method: str
    extraction_confidence: float = 1.0
    verification_status: str = "verified"


class RelationshipRecord(BaseModel):
    relationship_id: str
    source_entity_id: str
    relationship_type: str
    target_entity_id: str
    source_document_id: str
    source_location: str
    confidence: float = 1.0
    metadata: dict[str, Any] = Field(default_factory=dict)


class EvidenceRecord(BaseModel):
    evidence_id: str
    fact_id: Optional[str] = None
    relationship_id: Optional[str] = None
    document_id: str
    page_number: Optional[int] = None
    section: Optional[str] = None
    table_name: Optional[str] = None
    row_number: Optional[int] = None
    column_name: Optional[str] = None
    slide_number: Optional[int] = None
    bounding_box: Optional[list[float]] = None
    raw_text: str
    extraction_method: str
    verification_status: str = "verified"


class ConfidenceBreakdown(BaseModel):
    extraction_confidence: float = 0.0
    entity_resolution_confidence: float = 0.0
    evidence_confidence: float = 0.0
    overall_confidence: float = 0.0
    notes: list[str] = Field(default_factory=list)


class ConflictItem(BaseModel):
    subject: str
    predicate: str
    values: list[dict[str, Any]]
    resolution_explanation: str


class EvidenceItem(BaseModel):
    document_id: str
    filename: str
    document_number: Optional[str] = None
    revision: Optional[str] = None
    trust_level: str
    source_location: str
    raw_text: str
    applicable_revision: Optional[str] = None
    extraction_method: str


class QueryRequest(BaseModel):
    question: str
    firmware_revision: Optional[str] = None
    include_low_trust: bool = True


class QueryResponse(BaseModel):
    answer: str
    status: ResponseStatus
    claims: list[str] = Field(default_factory=list)
    evidence: list[EvidenceItem] = Field(default_factory=list)
    conditions: list[str] = Field(default_factory=list)
    conflicts: list[ConflictItem] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    confidence: ConfidenceBreakdown = Field(default_factory=ConfidenceBreakdown)
    retrieval_trace: dict[str, Any] = Field(default_factory=dict)
