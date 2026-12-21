"""Phase 009d — Historical price bands (strictly currency & VAT-basis segregated)."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from statistics import median
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from procurement_intel.db.models.core import Contract, Tender, TenderAward


@dataclass(frozen=True)
class PriceBandResult:
    cpv_prefix: str
    currency: str
    vat_basis: str
    comparable_count: int
    insufficient_data: bool
    min_value: float | None
    p25_value: float | None
    median_value: float | None
    p75_value: float | None
    max_value: float | None
    iqr_value: float | None
    avg_award_to_estimate_ratio: float | None
    methodology_note_sr: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _percentile(sorted_vals: list[float], p: float) -> float:
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    k = (len(sorted_vals) - 1) * p
    lo = int(k)
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = k - lo
    return round(sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac, 2)


def compute_historical_price_bands(
    session: Session,
    *,
    cpv_prefix: str,
    currency: str = "RSD",
    vat_basis: str = "VAT_EXCLUDED",
    min_comparable: int = 3,
) -> PriceBandResult:
    """Compute historical awarded/contracted price bands for comparable procurements."""
    tenders = list(
        session.scalars(
            select(Tender).where(
                Tender.primary_cpv_code.like(f"{cpv_prefix}%"),
                Tender.currency == currency,
            )
        )
    )
    tender_map = {t.id: t for t in tenders}
    if not tender_map:
        return PriceBandResult(
            cpv_prefix=cpv_prefix,
            currency=currency,
            vat_basis=vat_basis,
            comparable_count=0,
            insufficient_data=True,
            min_value=None,
            p25_value=None,
            median_value=None,
            p75_value=None,
            max_value=None,
            iqr_value=None,
            avg_award_to_estimate_ratio=None,
            methodology_note_sr="Nedovoljno uporedivih postupaka za izračunavanje cenovnog opsega.",
        )

    contracts = list(
        session.scalars(
            select(Contract).where(
                Contract.tender_id.in_(list(tender_map.keys())),
                Contract.currency == currency,
                Contract.vat_basis == vat_basis,
                Contract.final_contract_value.is_not(None),
            )
        )
    )
    values = sorted(float(c.final_contract_value) for c in contracts if c.final_contract_value is not None)

    ratios: list[float] = []
    awards = list(
        session.scalars(
            select(TenderAward).where(
                TenderAward.tender_id.in_(list(tender_map.keys())),
                TenderAward.currency == currency,
                TenderAward.vat_basis == vat_basis,
                TenderAward.awarded_value.is_not(None),
            )
        )
    )
    for aw in awards:
        t = tender_map.get(aw.tender_id)
        if t and t.estimated_value and t.estimated_value > 0 and aw.awarded_value is not None:
            ratios.append(float(aw.awarded_value / t.estimated_value))

    if len(values) < min_comparable:
        return PriceBandResult(
            cpv_prefix=cpv_prefix,
            currency=currency,
            vat_basis=vat_basis,
            comparable_count=len(values),
            insufficient_data=True,
            min_value=values[0] if values else None,
            p25_value=None,
            median_value=round(median(values), 2) if values else None,
            p75_value=None,
            max_value=values[-1] if values else None,
            iqr_value=None,
            avg_award_to_estimate_ratio=round(sum(ratios) / len(ratios), 4) if ratios else None,
            methodology_note_sr=(
                f"Pronađeno je samo {len(values)} uporedivih ugovora ({currency}, {vat_basis}); "
                f"potrebno je najmanje {min_comparable} za pouzdane kvartile."
            ),
        )

    p25 = _percentile(values, 0.25)
    med = round(median(values), 2)
    p75 = _percentile(values, 0.75)
    return PriceBandResult(
        cpv_prefix=cpv_prefix,
        currency=currency,
        vat_basis=vat_basis,
        comparable_count=len(values),
        insufficient_data=False,
        min_value=round(values[0], 2),
        p25_value=p25,
        median_value=med,
        p75_value=p75,
        max_value=round(values[-1], 2),
        iqr_value=round(p75 - p25, 2),
        avg_award_to_estimate_ratio=round(sum(ratios) / len(ratios), 4) if ratios else None,
        methodology_note_sr=(
            f"Statistički opseg zasnovan na {len(values)} ugovora u valuti {currency} ({vat_basis}). "
            "Međusobno se porede isključivo ugovori iste valute i PDV osnove."
        ),
    )
