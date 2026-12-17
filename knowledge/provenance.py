"""Provenance utilities for linking facts and relationships to exact source evidence."""

from __future__ import annotations

import hashlib
from typing import Optional

from knowledge.schemas import EvidenceRecord


def make_evidence_id(source_key: str, raw_text: str) -> str:
    digest = hashlib.md5(f"{source_key}|{raw_text}".encode("utf-8")).hexdigest()[:12]
    return f"ev_{digest}"


def build_evidence(
    document_id: str,
    raw_text: str,
    extraction_method: str,
    fact_id: Optional[str] = None,
    relationship_id: Optional[str] = None,
    page_number: Optional[int] = None,
    section: Optional[str] = None,
    table_name: Optional[str] = None,
    row_number: Optional[int] = None,
    column_name: Optional[str] = None,
    slide_number: Optional[int] = None,
    bounding_box: Optional[list[float]] = None,
    verification_status: str = "verified",
) -> EvidenceRecord:
    ev_id = make_evidence_id(f"{document_id}:{fact_id or relationship_id}:{section}:{page_number}", raw_text)
    return EvidenceRecord(
        evidence_id=ev_id,
        fact_id=fact_id,
        relationship_id=relationship_id,
        document_id=document_id,
        page_number=page_number,
        section=section,
        table_name=table_name,
        row_number=row_number,
        column_name=column_name,
        slide_number=slide_number,
        bounding_box=bounding_box,
        raw_text=raw_text,
        extraction_method=extraction_method,
        verification_status=verification_status,
    )
