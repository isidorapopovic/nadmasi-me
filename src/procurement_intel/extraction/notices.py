"""Notice and amendment metadata extractor."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Any


@dataclass(frozen=True)
class ExtractedNotice:
    source_system: str
    source_natural_id: str
    tender_natural_id: str | None
    notice_type_code: str | None
    notice_number: str | None
    title_raw: str
    published_date_local: date | None
    published_at_utc: datetime | None
    is_amendment: bool
    source_url: str | None


def extract_notices(
    payload: dict[str, Any],
    *,
    source_system: str,
    tender_natural_id: str | None,
) -> list[ExtractedNotice] | None:
    """Extract notices & amendments.

    Returns:
        - `None` when the key is absent (information UNAVAILABLE).
        - `[]` when explicitly present as an empty list (CONFIRMED EMPTY).
        - `list[ExtractedNotice]` when populated.
    """
    if "notices" not in payload or payload["notices"] is None:
        return None
    raw_items = payload["notices"]
    if not isinstance(raw_items, list):
        return None

    results: list[ExtractedNotice] = []
    for item in raw_items:
        notice_type = item.get("notice_type_code")
        is_amend = bool(
            item.get("is_amendment")
            or (
                isinstance(notice_type, str)
                and notice_type.upper() in {"CORRIGENDUM", "AMENDMENT", "IZMENA", "ISPRAVKA"}
            )
        )
        pub_date = item.get("published_date_local")
        pub_ts = item.get("published_at_utc")
        results.append(
            ExtractedNotice(
                source_system=source_system,
                source_natural_id=str(item["source_natural_id"]),
                tender_natural_id=item.get("tender_natural_id") or tender_natural_id,
                notice_type_code=notice_type,
                notice_number=item.get("notice_number"),
                title_raw=str(item["title_raw"]),
                published_date_local=date.fromisoformat(pub_date[:10])
                if isinstance(pub_date, str)
                else pub_date,
                published_at_utc=datetime.fromisoformat(pub_ts.replace("Z", "+00:00"))
                if isinstance(pub_ts, str)
                else pub_ts,
                is_amendment=is_amend,
                source_url=item.get("source_url"),
            )
        )
    return results
