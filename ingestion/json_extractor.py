"""JSON configuration export extractor."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from knowledge.schemas import ExtractedBlock, UnifiedDocument


def _flatten_json(obj: Any, prefix: str = "") -> list[tuple[str, Any]]:
    items: list[tuple[str, Any]] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            new_key = f"{prefix}.{k}" if prefix else str(k)
            items.extend(_flatten_json(v, new_key))
    elif isinstance(obj, list):
        for idx, v in enumerate(obj):
            items.extend(_flatten_json(v, f"{prefix}[{idx}]"))
    else:
        items.append((prefix, obj))
    return items


def extract_json(file_path: Path, meta: dict[str, Any]) -> UnifiedDocument:
    raw_text = file_path.read_text(encoding="utf-8")
    data = json.loads(raw_text)

    flat = _flatten_json(data)
    blocks: list[ExtractedBlock] = []
    for idx, (k, v) in enumerate(flat):
        blocks.append(
            ExtractedBlock(
                block_id=f"{meta['document_id']}_kv{idx}",
                block_type="json_kv",
                text=f"{k} = {v}",
                section=k.split(".")[0] if "." in k else "root",
                confidence=1.0,
                metadata={"key": k, "value": v},
            )
        )

    export_meta = data.get("export_metadata", {})
    return UnifiedDocument(
        document_id=meta["document_id"],
        filename=file_path.name,
        relative_path=meta["relative_path"],
        file_format="json",
        document_type=meta["document_type"],
        document_number=meta.get("document_number"),
        revision=export_meta.get("firmware_version") or meta.get("revision"),
        publication_date=export_meta.get("export_timestamp") or meta.get("publication_date"),
        effective_date=meta.get("effective_date"),
        trust_level=meta["trust_level"],
        file_hash=meta["file_hash"],
        extraction_method="json_stdlib",
        extraction_status="success",
        blocks=blocks,
        raw_json=data,
        metadata={**meta.get("extra_metadata", {}), **export_meta},
    )
