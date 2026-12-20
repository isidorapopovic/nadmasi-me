"""Validation rules for procurement lifecycle enrichment integrity."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from procurement_intel.db.models.core import Company, Contract, Tender, TenderAward, TenderBid
from procurement_intel.enrichment.serbian_ids import validate_pib

BidVisibilityState = Literal["NOT_YET_PUBLIC", "CONFIRMED_ZERO_BIDS", "BIDS_DISCLOSED"]


def classify_bid_visibility(
    tender: Tender,
    disclosed_bid_count: int,
    awards: list[TenderAward],
) -> BidVisibilityState:
    """Never assume an active tender has zero bids when none are disclosed yet."""
    if disclosed_bid_count > 0:
        return "BIDS_DISCLOSED"
    status = (tender.status_code or "").upper()
    if status in {"ACTIVE", "OPEN", "PUBLISHED", "PENDING", "EVALUATION"}:
        return "NOT_YET_PUBLIC"
    if any(a.total_offers_count == 0 for a in awards if a.total_offers_count is not None):
        return "CONFIRMED_ZERO_BIDS"
    return "NOT_YET_PUBLIC"


@dataclass(frozen=True)
class EnrichmentFinding:
    code: str
    severity: Literal["INFO", "WARN", "ERROR"]
    message: str
    entity_ref: str


@dataclass
class EnrichmentValidationReport:
    findings: list[EnrichmentFinding] = field(default_factory=list)

    @property
    def has_errors(self) -> bool:
        return any(f.severity == "ERROR" for f in self.findings)


def validate_enrichment_integrity(session: Session) -> EnrichmentValidationReport:
    """Validate 1:N relationships, currencies, missing prices, and duplicate company candidates."""
    report = EnrichmentValidationReport()

    # 1. Duplicate domestic PIB candidates & identical names with different PIBs
    companies = list(session.execute(select(Company)).scalars().all())
    by_pib: dict[str, list[Company]] = defaultdict(list)
    by_name: dict[str, list[Company]] = defaultdict(list)
    for c in companies:
        if c.country_code == "RS" and c.pib:
            if not validate_pib(c.pib):
                report.findings.append(
                    EnrichmentFinding(
                        code="DQ-VAL-001",
                        severity="WARN",
                        message=f"Invalid Serbian PIB check digit: {c.pib}",
                        entity_ref=c.source_natural_id,
                    )
                )
            else:
                by_pib[c.pib].append(c)
        if c.legal_name_normalized:
            by_name[c.legal_name_normalized].append(c)

    for pib, grp in by_pib.items():
        if len(grp) > 1:
            report.findings.append(
                EnrichmentFinding(
                    code="DQ-UNQ-003",
                    severity="WARN",
                    message=f"{len(grp)} company records share validated PIB {pib}",
                    entity_ref=pib,
                )
            )
    for name, grp in by_name.items():
        distinct_pibs = {c.pib for c in grp if c.pib}
        if len(distinct_pibs) > 1:
            report.findings.append(
                EnrichmentFinding(
                    code="DQ-ID-002",
                    severity="INFO",
                    message=f"Identical legal name '{name}' maps to {len(distinct_pibs)} distinct PIBs (kept separate)",
                    entity_ref=name,
                )
            )

    # 2. Missing bid prices flagged honestly as INFO (never coerced to 0)
    bids = list(session.execute(select(TenderBid)).scalars().all())
    for bid in bids:
        if bid.bid_value is None:
            report.findings.append(
                EnrichmentFinding(
                    code="DQ-CMP-BID-PRICE",
                    severity="INFO",
                    message="Submitted bid has NULL bid_value (undisclosed or missing)",
                    entity_ref=bid.source_natural_id,
                )
            )

    # 3. Currency mismatches between Tender estimate, Award value, and Contract value
    tenders_by_id = {t.id: t for t in session.execute(select(Tender)).scalars().all()}
    awards_by_id = {a.id: a for a in session.execute(select(TenderAward)).scalars().all()}

    for award in awards_by_id.values():
        if award.tender_id and award.tender_id in tenders_by_id:
            tender = tenders_by_id[award.tender_id]
            if tender.currency != award.currency:
                report.findings.append(
                    EnrichmentFinding(
                        code="DQ-FIN-003",
                        severity="WARN",
                        message=f"Currency mismatch: tender={tender.currency} vs award={award.currency}",
                        entity_ref=award.source_natural_id,
                    )
                )

    for contract in session.execute(select(Contract)).scalars().all():
        if contract.award_id and contract.award_id in awards_by_id:
            award = awards_by_id[contract.award_id]
            if award.currency != contract.currency:
                report.findings.append(
                    EnrichmentFinding(
                        code="DQ-FIN-003",
                        severity="WARN",
                        message=f"Currency mismatch: award={award.currency} vs contract={contract.currency}",
                        entity_ref=contract.source_natural_id,
                    )
                )

    return report
