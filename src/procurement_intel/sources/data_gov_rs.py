"""Authorized Open Data adapter for Serbia's data.gov.rs (Kancelarija za javne nabavke)."""

from __future__ import annotations

import csv
import io
import json
from dataclasses import dataclass
from typing import Any

from procurement_intel.errors import PermanentParseError
from procurement_intel.sources.http_client import PoliteHttpClient

ORG_SLUG = "uprava-za-javne-nabavke"
ORG_DATASETS_URL = f"https://data.gov.rs/api/1/organizations/{ORG_SLUG}/datasets/"


@dataclass(frozen=True)
class OpenDataResource:
    dataset_slug: str
    dataset_title: str
    license: str | None
    resource_id: str
    title: str
    format: str
    url: str
    filesize: int | None
    last_modified: str | None


def decode_csv_bytes(data: bytes) -> tuple[str, str]:
    """Decode official Serbian CSV bytes explicitly (UTF-8-SIG or Windows-1250)."""
    for enc in ("utf-8-sig", "utf-8", "windows-1250", "cp1251"):
        try:
            text = data.decode(enc)
            if "\ufffd" in text:
                continue
            return text, enc
        except UnicodeDecodeError:
            continue
    raise PermanentParseError("Unable to decode CSV bytes without replacement characters")


def parse_codebook_csv(data: bytes) -> tuple[list[dict[str, str]], str]:
    """Parse an official data.gov.rs codebook CSV returning rows + detected encoding."""
    text, enc = decode_csv_bytes(data)
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise PermanentParseError("CSV missing header row")
    rows = [{k: v for k, v in row.items() if k is not None} for row in reader]
    return rows, enc


class DataGovRsAdapter:
    """Discovers and downloads authorized sodl-licensed datasets from data.gov.rs."""

    source_system = "data_gov_rs"

    def __init__(self, http_client: PoliteHttpClient) -> None:
        self._client = http_client

    def list_resources(self, *, page_size: int = 20) -> list[OpenDataResource]:
        resp = self._client.get(ORG_DATASETS_URL, params={"page_size": page_size}, skip_robots=True)
        if resp.status_code != 200:
            raise PermanentParseError(f"data.gov.rs API returned HTTP {resp.status_code}")
        payload: dict[str, Any] = json.loads(resp.content.decode("utf-8"))
        resources: list[OpenDataResource] = []
        for ds in payload.get("data", []):
            slug = str(ds.get("slug", ""))
            ds_title = str(ds.get("title", ""))
            lic = ds.get("license")
            for res in ds.get("resources", []):
                url = str(res.get("url", ""))
                if not url:
                    continue
                resources.append(
                    OpenDataResource(
                        dataset_slug=slug,
                        dataset_title=ds_title,
                        license=lic,
                        resource_id=str(res.get("id", "")),
                        title=str(res.get("title", "")),
                        format=str(res.get("format", "")).lower(),
                        url=url,
                        filesize=res.get("filesize"),
                        last_modified=res.get("last_modified"),
                    )
                )
        return resources

    def fetch_codebook(self, resource_url: str) -> tuple[list[dict[str, str]], str, bytes]:
        resp = self._client.get(resource_url, skip_robots=True)
        if resp.status_code != 200:
            raise PermanentParseError(f"Failed to download codebook HTTP {resp.status_code}: {resource_url}")
        rows, encoding = parse_codebook_csv(resp.content)
        return rows, encoding, resp.content
