# Database Schema Documentation

The Aegis Knowledge System uses **SQLite** with `PRAGMA foreign_keys = ON` as the authoritative store for structured, provenance-preserving knowledge.

## Entity-Relationship Overview

```
documents (1) ──< (N) facts (1) ──< (N) evidence
documents (1) ──< (N) relationships (1) ──< (N) evidence
documents (1) ──< (N) document_chunks
documents (1) ──< (N) revision_timeline
documents (1) ──< (N) unresolved_aliases
entities  (1) ──< (N) aliases
entities  (1) ──< (N) facts (subject_entity_id)
entities  (1) ──< (N) relationships (source_entity_id / target_entity_id)
```

## Tables

1. **`documents`**: Stores every ingested source file, its document number, revision, publication/effective dates, `trust_level`, SHA-256 `file_hash`, `extraction_method`, and `extraction_status` (`success` | `partial` | `failed`).
2. **`entities`**: Canonical industrial components, alarms, subsystems, and consumables (`entity_id`, `canonical_name`, `entity_type`, `location`, `lifecycle_status`).
3. **`aliases`**: Maps `original_identifier` and `normalized_identifier` to a canonical `entity_id` with `resolution_method`, `resolution_confidence` (0.0–1.0), and `supporting_evidence`. Replacement relationships (`PS-04` -> `PS-04A`) are explicitly excluded from `aliases` and stored in `relationships`.
4. **`unresolved_aliases`**: Tracks ambiguous or unmapped identifiers for manual review.
5. **`facts`**: Version-scoped, provenance-linked assertions (`subject_entity_id`, `predicate`, `object_value`, `unit`, `valid_from`, `valid_to`, `applicable_revision`, `firmware_scope`, `source_document_id`, `source_location`, `extraction_confidence`, `verification_status`). Historical and conflicting values are preserved as distinct rows rather than overwritten.
6. **`relationships`**: Explicit graph edges (`CONNECTED_TO`, `LOCATED_AT`, `SUPERSEDES`, `REQUIRES_FIRMWARE`, `CONTROLS`, `TRIGGERS`, `CONNECTED_THROUGH`, `APPLIES_TO`, `REFERENCES`).
7. **`evidence`**: Granular provenance records linking each fact or relationship to exact page, section, table, row, column, slide, bounding box, and `raw_text`.
8. **`revision_timeline`**: Software revision release history (`3.0` through `3.3`) from `revision_history.xlsx`.
9. **`document_chunks`**: Text chunks indexed by FAISS for complementary semantic retrieval, always linked back to `document_id`, `trust_level`, and `source_location`.
