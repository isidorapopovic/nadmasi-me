"""Document metadata extractor (name, type, date, link — no binary download in Phase 2)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ExtractedDocumentMeta:
    source_system: str
    source_natural_id: str
    tender_natural_id: str | None
    notice_natural_id: str | None
    contract_natural_id: str | None
    document_category: str
    original_filename: str
    mime_type: str | None
    published_date_raw: str | None
    source_url: str | None


def extract_document_metadata(
    payload: dict[str, Any],
    *,
    source_system: str,
    tender_natural_id: str | None,
) -> list[ExtractedDocumentMeta] | None:
    """Extract document metadata without downloading binaries.

    Returns `None` if unavailable, `[]` if confirmed empty.
    """
    if "documents" not in payload or payload["documents"] is None:
        return None
    raw_items = payload["documents"]
    if not isinstance(raw_items, list):
        return None

    docs: list[ExtractedDocumentMeta] = []
    for item in raw_items:
        docs.append(
            ExtractedDocumentMeta(
                source_system=source_system,
                source_natural_id=str(item["source_natural_id"]),
                tender_natural_id=item.get("tender_natural_id") or tender_natural_id,
                notice_natural_id=item.get("notice_natural_id"),
                contract_natural_id=item.get("contract_natural_id"),
                document_category=str(item.get("document_category") or "OTHER"),
                original_filename=str(item["original_filename"]),
                mime_type=item.get("mime_type"),
                published_date_raw=item.get("published_date"),
                source_url=item.get("source_url"),
            )
        )
    return docs
