"""Authorized World Bank Procurement Notices API adapter (`P11-T02`).

License: Creative Commons Attribution 4.0 International (CC-BY 4.0) — commercial
reuse permitted with attribution ("World Bank").
Endpoint: GET https://search.worldbank.org/api/v2/procnotices (no API key required).
Note: Separate `/v2/contractawards` returns HTTP 404; contract award notices are
published inside `/v2/procnotices` (`notice_type == 'Contract Award'`).
"""

from __future__ import annotations

import random
import re
import time
from collections.abc import Iterator
from datetime import UTC, datetime
from html import unescape
from typing import Any

import requests

from procurement_intel.sources.protocol import RawSourceRecord

WB_PROCNOTICES_URL = "https://search.worldbank.org/api/v2/procnotices"
_HTML_TAG_RE = re.compile(r"<[^>]+>")
_WB_WINNER_RE = re.compile(
    r"(?:Awarded\s+Firm(?:/Individual)?|Name\s+of\s+the\s+Winning\s+Bidder|Contractor|Supplier)\s*:?\s*([^\n<]{3,160})",
    re.IGNORECASE,
)
_WB_AGENCY_RE = re.compile(
    r"(?:Implementing\s+Agency|Borrower|Organization/Department)\s*:?\s*([^\n<]{3,160})",
    re.IGNORECASE,
)
_WB_PRICE_RE = re.compile(
    r"(?:Contract\s+(?:Price|Value|Amount)|Awarded\s+Price)\s*:?\s*(EUR|USD|RSD)?\s*([\d,]+(?:\.\d{1,2})?)\s*(EUR|USD|RSD)?",
    re.IGNORECASE,
)


def _strip_html(raw_html: str) -> str:
    return " ".join(unescape(_HTML_TAG_RE.sub("\n", raw_html)).split())


def _parse_wb_date(val: Any) -> str | None:
    if not val:
        return None
    s = str(val).strip()
    for fmt in ("%d-%b-%Y", "%Y-%m-%d", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(s[:19], fmt).date().isoformat()
        except ValueError:
            continue
    return None


class WorldBankProcurementAdapter:
    """Polite, paginated World Bank Procurement Notices API client for Serbia."""

    source_system = "world_bank_procnotices"
    attribution = "World Bank Open Data (CC-BY 4.0)"

    def __init__(
        self,
        *,
        user_agent: str = "nadmasi-me-wb-client/1.0 (+https://nadmasi.me)",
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

    def fetch_page(
        self,
        *,
        qterm: str = "Serbia",
        notice_type: str | None = None,
        rows: int = 25,
        offset: int = 0,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {
            "format": "json",
            "qterm": qterm,
            "rows": max(1, min(rows, 100)),
            "os": max(0, offset),
        }
        if notice_type:
            params["notice_type"] = notice_type
        for attempt in range(self._max_retries + 1):
            try:
                resp = self._session.get(
                    WB_PROCNOTICES_URL,
                    params=params,
                    headers={"User-Agent": self._user_agent, "Accept": "application/json"},
                    timeout=self._timeout,
                )
                if resp.status_code in {429, 500, 502, 503, 504} and attempt < self._max_retries:
                    self.retry_count += 1
                    time.sleep(self._backoff_base * (2**attempt) + random.uniform(0.05, 0.25))
                    continue
                resp.raise_for_status()
                return dict(resp.json())
            except requests.RequestException:
                if attempt < self._max_retries:
                    self.retry_count += 1
                    time.sleep(self._backoff_base * (2**attempt) + random.uniform(0.05, 0.25))
                else:
                    raise
        return {"procnotices": [], "total": 0}

    def parse_notice(
        self, raw_notice: dict[str, Any], *, fetched_at: datetime | None = None
    ) -> RawSourceRecord:
        ts = fetched_at or datetime.now(tz=UTC)
        nat_id = str(raw_notice.get("id") or "").strip()
        if not nat_id:
            raise ValueError("World Bank notice missing id")

        title = (
            str(raw_notice.get("bid_description") or "").strip()
            or str(raw_notice.get("project_name") or "").strip()
            or f"World Bank Notice {nat_id}"
        )[:500]
        notice_type = str(raw_notice.get("notice_type") or "").strip()
        status_raw = str(raw_notice.get("notice_status") or "PUBLISHED").upper()
        if "AWARD" in notice_type.upper():
            status_code = "AWARDED"
        elif status_raw in {"PUBLISHED", "ACTIVE", "OPEN"}:
            status_code = "PUBLISHED"
        else:
            status_code = "COMPLETED"

        source_url = (
            f"https://projects.worldbank.org/en/projects-operations/procurement-detail/{nat_id}"
        )
        notice_html = str(raw_notice.get("notice_text") or "")
        plain_doc = _strip_html(notice_html) if notice_html else ""
        winner_names: list[str] = []
        buyer_names: list[str] = []
        awarded_value: str | None = None
        currency = "USD"
        if plain_doc:
            for m in _WB_WINNER_RE.finditer(plain_doc):
                cand = m.group(1).strip(" :-;.,")
                if cand and len(cand) >= 3 and cand not in winner_names:
                    winner_names.append(cand[:160])
            for m in _WB_AGENCY_RE.finditer(plain_doc):
                cand = m.group(1).strip(" :-;.,")
                if cand and len(cand) >= 3 and cand not in buyer_names:
                    buyer_names.append(cand[:160])
            pm = _WB_PRICE_RE.search(plain_doc)
            if pm:
                curr = (pm.group(1) or pm.group(3) or "USD").upper()
                if len(curr) == 3:
                    currency = curr
                num_str = pm.group(2).replace(",", "")
                try:
                    if float(num_str) > 0:
                        awarded_value = num_str
                except ValueError:
                    pass
        if not buyer_names and raw_notice.get("project_name"):
            buyer_names.append(f"World Bank Project — {str(raw_notice['project_name'])[:140]}")

        payload: dict[str, Any] = {
            "source_natural_id": nat_id,
            "portal_reference_number": raw_notice.get("bid_reference_no") or raw_notice.get("project_id"),
            "title_raw": title,
            "description_raw": raw_notice.get("project_name"),
            "published_date_local": _parse_wb_date(raw_notice.get("noticedate")),
            "status_code": status_code,
            "notice_type_code": "AWARD_NOTICE" if "AWARD" in notice_type.upper() else "CALL_FOR_TENDERS",
            "procedure_type_code": raw_notice.get("procurement_method_code"),
            "object_type_code": raw_notice.get("procurement_group"),
            "buyer_names": buyer_names,
            "winner_names": winner_names,
            "awarded_value": awarded_value,
            "notice_document_html": notice_html or None,
            "notice_document_text": plain_doc or None,
            "currency": currency,
            "vat_basis": "UNKNOWN",
            "source_url": source_url,
            "data_category": "CURRENT_INTERNATIONAL",
            "borrowing_country": raw_notice.get("project_ctry_name"),
            "project_id": raw_notice.get("project_id"),
            "attribution": self.attribution,
            "wb_raw": raw_notice,
        }
        return RawSourceRecord(
            source_system=self.source_system,
            entity_type="tender",
            source_natural_id=nat_id,
            source_url=source_url,
            payload=payload,
            fetched_at_utc=ts,
        )

    def iter_serbia_notices(
        self, *, notice_type: str | None = None, rows: int = 25, max_pages: int = 2
    ) -> Iterator[tuple[int, RawSourceRecord]]:
        for page_idx in range(max_pages):
            data = self.fetch_page(
                qterm="Serbia", notice_type=notice_type, rows=rows, offset=page_idx * rows
            )
            items = data.get("procnotices", [])
            if isinstance(items, dict):
                items = list(items.values())
            if not items:
                break
            fetched_at = datetime.now(tz=UTC)
            for item in items:
                if isinstance(item, dict) and item.get("id"):
                    yield page_idx + 1, self.parse_notice(item, fetched_at=fetched_at)
            if len(items) < rows:
                break
