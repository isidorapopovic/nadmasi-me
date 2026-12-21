"""Multi-source configuration, capability, and authorization registry."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

SourceClassification = Literal[
    "VERIFIED_AUTHORIZED",
    "AUTHORIZATION_REQUIRED",
    "HISTORICAL_ONLY",
    "UNVERIFIED",
    "UNAVAILABLE",
    "RESTRICTED",
]


@dataclass(frozen=True)
class SourceDescriptor:
    source_id: str
    name: str
    owner: str
    base_url: str
    classification: SourceClassification
    automated_ingestion_permitted: bool
    license_code: str
    formats: tuple[str, ...]
    entities: tuple[str, ...]
    historical_coverage: str
    notes: str = ""


class SourceRegistry:
    """In-memory registry of known Serbian procurement data sources and policies."""

    def __init__(self, descriptors: list[SourceDescriptor] | None = None) -> None:
        self._sources: dict[str, SourceDescriptor] = {}
        for d in descriptors or _DEFAULT_SOURCES:
            self._sources[d.source_id] = d

    def get(self, source_id: str) -> SourceDescriptor:
        if source_id not in self._sources:
            raise KeyError(f"Unknown source_id: {source_id}")
        return self._sources[source_id]

    def list_all(self) -> list[SourceDescriptor]:
        return list(self._sources.values())

    def list_authorized(self) -> list[SourceDescriptor]:
        return [s for s in self._sources.values() if s.automated_ingestion_permitted]

    def assert_permitted(self, source_id: str) -> SourceDescriptor:
        desc = self.get(source_id)
        if not desc.automated_ingestion_permitted:
            raise PermissionError(
                f"Automated ingestion is not permitted for source '{source_id}' "
                f"(classification={desc.classification}): {desc.notes}"
            )
        return desc


_DEFAULT_SOURCES: list[SourceDescriptor] = [
    SourceDescriptor(
        source_id="data_gov_rs_codebooks",
        name="Nacionalni portal otvorenih podataka — Šifarnici",
        owner="Kancelarija za javne nabavke",
        base_url="https://data.gov.rs/api/1/datasets/58ac43d3cbe3c810aa69cd4c/",
        classification="VERIFIED_AUTHORIZED",
        automated_ingestion_permitted=True,
        license_code="sodl",
        formats=("csv",),
        entities=("codebooks",),
        historical_coverage="2015–present",
        notes="Official Serbian Open Data License (sodl).",
    ),
    SourceDescriptor(
        source_id="data_gov_rs_notices",
        name="Nacionalni portal otvorenih podataka — Podaci iz oglasa JN",
        owner="Kancelarija za javne nabavke",
        base_url="https://data.gov.rs/api/1/datasets/58ac73dbcbe3c810aa69cd4d/",
        classification="HISTORICAL_ONLY",
        automated_ingestion_permitted=True,
        license_code="sodl",
        formats=("csv", "zip", "xlsx"),
        entities=("tenders", "notices", "companies"),
        historical_coverage="2013–2020",
        notes="Authorized under sodl, but legacy portal dataset stops at 2020.",
    ),
    SourceDescriptor(
        source_id="official_export",
        name="Authorized Local Procurement Export (CSV/XLSX/JSON)",
        owner="User / KJN Authorized Export",
        base_url="file://local-export",
        classification="VERIFIED_AUTHORIZED",
        automated_ingestion_permitted=True,
        license_code="authorized_export",
        formats=("csv", "xlsx", "json"),
        entities=(
            "tenders",
            "notices",
            "lots",
            "documents",
            "bids",
            "awards",
            "contracts",
            "amendments",
            "companies",
        ),
        historical_coverage="Export-defined",
        notes="Ingested via LocalExportAdapter with full raw artifact preservation.",
    ),
    SourceDescriptor(
        source_id="ted_europa_v3",
        name="TED Europa Search API v3 (EU/IPA Notices for Serbia)",
        owner="Publications Office of the European Union",
        base_url="https://api.ted.europa.eu/v3/notices/search",
        classification="VERIFIED_AUTHORIZED",
        automated_ingestion_permitted=True,
        license_code="eu_reuse_2011_833",
        formats=("json",),
        entities=("tenders", "notices"),
        historical_coverage="Current 2026 (1,172 SRB notices verified 2026-12-21)",
        notes="Commercial reuse permitted with attribution (European Union / TED). No API key required.",
    ),
    SourceDescriptor(
        source_id="world_bank_procnotices",
        name="World Bank Procurement Notices API (Serbia Projects)",
        owner="World Bank Group",
        base_url="https://search.worldbank.org/api/v2/procnotices",
        classification="VERIFIED_AUTHORIZED",
        automated_ingestion_permitted=True,
        license_code="cc_by_4_0",
        formats=("json",),
        entities=("tenders", "notices", "awards"),
        historical_coverage="Historical–2026 (2,209 Serbia notices verified 2026-12-21)",
        notes="CC-BY 4.0 commercial reuse permitted with attribution (World Bank). No API key required.",
    ),
    SourceDescriptor(
        source_id="jnportal_live",
        name="Portal javnih nabavki (jnportal.ujn.gov.rs)",
        owner="Kancelarija za javne nabavke",
        base_url="https://jnportal.ujn.gov.rs/",
        classification="RESTRICTED",
        automated_ingestion_permitted=False,
        license_code="terms_of_use",
        formats=("html",),
        entities=(
            "tenders",
            "notices",
            "lots",
            "documents",
            "bids",
            "awards",
            "contracts",
            "companies",
        ),
        historical_coverage="2020–2026",
        notes="robots.txt declares Disallow: / (verified 2026-12-21). Requires formal KJN authorization.",
    ),
]
