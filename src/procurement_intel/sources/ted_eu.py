"""Authorized EU TED Search API v3 adapter for Serbia (SRB) notices (`P11-T01`).

License: EU Reuse Policy (Commission Decision 2011/833/EU) — commercial reuse permitted
with attribution ("European Union / TED").
Endpoint: POST https://api.ted.europa.eu/v3/notices/search (no API key required).
Supports: full pagination, date-range backfill, CPV filtering, exponential backoff
with jitter, retry tracking, and resumable page checkpoints.
"""

from __future__ import annotations

import random
import time
from collections.abc import Iterator
from datetime import UTC, date, datetime
from typing import Any

import requests

from procurement_intel.sources.protocol import RawSourceRecord

TED_SEARCH_URL = "https://api.ted.europa.eu/v3/notices/search"
DEFAULT_TED_FIELDS = [
    "ND",
    "PD",
    "TI",
    "CY",
    "PC",
    "TV",
    "DT",
    "buyer-name",
    "winner-name",
    "notice-type",
    "links",
]


def _extract_all_localized_names(val: Any) -> list[str]:
    names: list[str] = []
    if isinstance(val, str) and val.strip():
        names.append(val.strip())
    elif isinstance(val, list):
        for item in val:
            t = _extract_localized_text(item)
            if t and t not in names:
                names.append(t)
    elif isinstance(val, dict):
        for lang in ("srp", "eng", "hrv", "deu", "fra"):
            if lang in val:
                inner = val[lang]
                if isinstance(inner, list):
                    for s in inner:
                        if str(s).strip() and str(s).strip() not in names:
                            names.append(str(s).strip())
                elif isinstance(inner, str) and inner.strip():
                    names.append(inner.strip())
                if names:
                    break
        if not names:
            t = _extract_localized_text(val)
            if t:
                names.append(t)
    return names


def _extract_ted_doc_link(links: Any) -> tuple[str | None, str]:
    if not isinstance(links, dict):
        return None, "text/html"
    for key, mime in (("xml", "application/xml"), ("html", "text/html"), ("pdf", "application/pdf")):
        bucket = links.get(key)
        if isinstance(bucket, dict):
            for lang in ("MUL", "ENG", "SRP", "HRV"):
                if lang in bucket and isinstance(bucket[lang], str):
                    return bucket[lang], mime
            for v in bucket.values():
                if isinstance(v, str):
                    return v, mime
    return None, "text/html"


def _extract_localized_text(val: Any) -> str | None:
    if isinstance(val, str):
        return val.strip() or None
    if isinstance(val, dict):
        for lang in ("srp", "eng", "hrv", "deu", "fra"):
            if lang in val:
                inner = val[lang]
                if isinstance(inner, list) and inner:
                    return str(inner[0]).strip() or None
                if isinstance(inner, str) and inner.strip():
                    return inner.strip()
        for inner in val.values():
            if isinstance(inner, list) and inner:
                return str(inner[0]).strip() or None
            if isinstance(inner, str) and inner.strip():
                return inner.strip()
    if isinstance(val, list) and val:
        return str(val[0]).strip() or None
    return None


def build_ted_query(
    *,
    country_code: str = "SRB",
    date_from: date | None = None,
    date_to: date | None = None,
    cpv_codes: list[str] | None = None,
) -> str:
    """Build a valid TED Search API v3 expert query string."""
    clauses = [f"place-of-performance={country_code}"]
    if date_from:
        clauses.append(f"PD>={date_from.strftime('%Y%m%d')}")
    if date_to:
        clauses.append(f"PD<={date_to.strftime('%Y%m%d')}")
    if cpv_codes:
        cpv_expr = " OR ".join(f"PC={c}" for c in cpv_codes)
        clauses.append(f"({cpv_expr})")
    return " AND ".join(clauses)


class TedEuAdapter:
    """Polite, paginated, retry-resilient client for TED Europa Search API v3."""

    source_system = "ted_europa_v3"
    attribution = "European Union / TED (Commission Decision 2011/833/EU)"

    def __init__(
        self,
        *,
        user_agent: str = "nadmasi-me-ted-client/1.1 (+https://nadmasi.me)",
        timeout_seconds: float = 15.0,
        max_retries: int = 3,
        backoff_base_seconds: float = 0.5,
        session: requests.Session | None = None,
    ) -> None:
        self._user_agent = user_agent
        self._timeout = timeout_seconds
        self._max_retries = max_retries
        self._backoff_base = backoff_base_seconds
        self._session = session or requests.Session()
        self.retry_count = 0

    def search_notices(
        self,
        *,
        query: str = "place-of-performance=SRB",
        limit: int = 25,
        page: int = 1,
    ) -> dict[str, Any]:
        payload = {
            "query": query,
            "fields": DEFAULT_TED_FIELDS,
            "limit": max(1, min(limit, 100)),
            "page": max(1, page),
        }
        last_exc: Exception | None = None
        for attempt in range(self._max_retries + 1):
            try:
                resp = self._session.post(
                    TED_SEARCH_URL,
                    json=payload,
                    headers={"User-Agent": self._user_agent, "Accept": "application/json"},
                    timeout=self._timeout,
                )
                if resp.status_code in {429, 500, 502, 503, 504} and attempt < self._max_retries:
                    self.retry_count += 1
                    sleep_s = self._backoff_base * (2**attempt) + random.uniform(0.05, 0.25)
                    time.sleep(sleep_s)
                    continue
                resp.raise_for_status()
                return dict(resp.json())
            except requests.RequestException as exc:
                last_exc = exc
                if attempt < self._max_retries:
                    self.retry_count += 1
                    sleep_s = self._backoff_base * (2**attempt) + random.uniform(0.05, 0.25)
                    time.sleep(sleep_s)
                else:
                    raise
        if last_exc:  # pragma: no cover
            raise last_exc
        return {"notices": [], "totalNoticeCount": 0}

    def parse_notice(
        self, raw_notice: dict[str, Any], *, fetched_at: datetime | None = None
    ) -> RawSourceRecord:
        ts = fetched_at or datetime.now(tz=UTC)
        nat_id = str(raw_notice.get("ND") or raw_notice.get("publication-number") or "").strip()
        if not nat_id:
            raise ValueError("TED notice missing publication number (ND)")

        title = _extract_localized_text(raw_notice.get("TI")) or f"TED Notice {nat_id}"
        pub_date = raw_notice.get("PD")
        pub_date_str = str(pub_date)[:10] if pub_date else None
        cpv_raw = raw_notice.get("PC")
        cpv = (
            str(cpv_raw[0])[:8]
            if isinstance(cpv_raw, list) and cpv_raw
            else (str(cpv_raw)[:8] if cpv_raw else None)
        )

        source_url = f"https://ted.europa.eu/en/notice/-/detail/{nat_id}"
        buyer_names = _extract_all_localized_names(raw_notice.get("buyer-name"))
        winner_names = _extract_all_localized_names(raw_notice.get("winner-name"))
        notice_type_raw = str(raw_notice.get("notice-type") or "cn-standard")
        doc_url, doc_mime = _extract_ted_doc_link(raw_notice.get("links"))
        is_award = "can" in notice_type_raw.lower() or bool(winner_names)

        normalized_payload: dict[str, Any] = {
            "source_natural_id": nat_id,
            "portal_reference_number": nat_id,
            "title_raw": title,
            "primary_cpv_code": cpv,
            "published_date_local": pub_date_str,
            "status_code": "AWARDED" if is_award else "PUBLISHED",
            "notice_type_code": "AWARD_NOTICE" if is_award else "CALL_FOR_TENDERS",
            "buyer_names": buyer_names,
            "winner_names": winner_names,
            "document_download_url": doc_url,
            "document_mime_type": doc_mime,
            "currency": "EUR",
            "vat_basis": "VAT_EXCLUDED",
            "source_url": source_url,
            "data_category": "CURRENT_INTERNATIONAL",
            "attribution": self.attribution,
            "ted_raw": raw_notice,
        }
        return RawSourceRecord(
            source_system=self.source_system,
            entity_type="tender",
            source_natural_id=nat_id,
            source_url=source_url,
            payload=normalized_payload,
            fetched_at_utc=ts,
        )

    def iter_backfill(
        self,
        *,
        country_code: str = "SRB",
        date_from: date | None = None,
        date_to: date | None = None,
        cpv_codes: list[str] | None = None,
        page_size: int = 25,
        start_page: int = 1,
        max_pages: int = 3,
    ) -> Iterator[tuple[int, RawSourceRecord]]:
        """Paginated historical backfill yielding `(page_number, RawSourceRecord)`."""
        query = build_ted_query(
            country_code=country_code,
            date_from=date_from,
            date_to=date_to,
            cpv_codes=cpv_codes,
        )
        for page in range(start_page, start_page + max_pages):
            data = self.search_notices(query=query, limit=page_size, page=page)
            notices = data.get("notices", [])
            if not notices:
                break
            fetched_at = datetime.now(tz=UTC)
            for notice in notices:
                if isinstance(notice, dict) and (
                    notice.get("ND") or notice.get("publication-number")
                ):
                    yield page, self.parse_notice(notice, fetched_at=fetched_at)
            if len(notices) < page_size:
                break

    def iter_serbia_notices(self, *, limit: int = 20, page: int = 1) -> Iterator[RawSourceRecord]:
        for _pg, rec in self.iter_backfill(page_size=limit, start_page=page, max_pages=1):
            yield rec
