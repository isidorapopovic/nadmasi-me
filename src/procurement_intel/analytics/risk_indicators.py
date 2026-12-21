"""Phase 009a — Explainable, non-accusatory competition & procurement risk indicators.

Hard governance rules:
- NEVER classify a company or contracting authority as corrupt.
- ALWAYS segregate financial metrics by ISO currency.
- ALWAYS suppress indicators when required denominator data is missing
  (e.g., active tenders with `NOT_YET_PUBLIC` bids NEVER trigger `single_bid`).
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from procurement_intel.db.models.core import (
    Contract,
    Tender,
    TenderAward,
    TenderBid,
)
from procurement_intel.db.models.enrichment import ContractAmendment
from procurement_intel.enrichment.validators import classify_bid_visibility


@dataclass(frozen=True)
class RiskIndicator:
    indicator_id: str
    definition: str
    methodology: str
    input_variables: dict[str, Any]
    observation_period: str
    threshold: str
    sample_size: int
    actual_value: float | None
    reference_value: float | None
    severity: str  # "INFO" | "LOW" | "MEDIUM" | "HIGH" | "SUPPRESSED"
    triggered: bool
    suppressed: bool
    suppression_reason: str | None
    data_completeness_score: float  # 0.0 - 1.0
    explanation_sr: str
    source_evidence: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def compute_hhi(shares: list[float]) -> float:
    """Compute Herfindahl-Hirschman Index on 0–10,000 scale from market shares (0–1)."""
    if not shares:
        return 0.0
    return round(sum((s * 100.0) ** 2 for s in shares), 2)


def evaluate_tender_risk_indicators(
    session: Session,
    tender_id: UUID,
    *,
    short_window_days: int = 10,
    amendment_creep_pct: float = 0.20,
    price_deviation_pct: float = 0.30,
) -> list[RiskIndicator]:
    """Compute explainable procurement risk indicators for a single tender."""
    tender = session.get(Tender, tender_id)
    if tender is None:
        return []

    bids = list(session.scalars(select(TenderBid).where(TenderBid.tender_id == tender_id)))
    awards = list(session.scalars(select(TenderAward).where(TenderAward.tender_id == tender_id)))
    contracts = list(session.scalars(select(Contract).where(Contract.tender_id == tender_id)))
    contract_ids = [c.id for c in contracts]
    amendments: list[ContractAmendment] = []
    if contract_ids:
        amendments = list(
            session.scalars(
                select(ContractAmendment).where(ContractAmendment.contract_id.in_(contract_ids))
            )
        )

    period = (
        str(tender.published_date_local.year)
        if tender.published_date_local
        else "Nepoznat period"
    )
    indicators: list[RiskIndicator] = []

    # 1. Single-bid procurement indicator (STRICTLY suppressed if bids NOT_YET_PUBLIC)
    visibility = classify_bid_visibility(tender, len(bids), awards)
    if visibility == "NOT_YET_PUBLIC" or (visibility == "UNKNOWN" and len(bids) == 0):
        indicators.append(
            RiskIndicator(
                indicator_id="single_bid_procurement",
                definition="Postupak sa samo jednom podnetom ponudom",
                methodology="Provera broja objavljenih ponuda za završeni/dodeljeni postupak.",
                input_variables={
                    "tender_status": tender.status_code,
                    "disclosed_bids_count": len(bids),
                    "bid_visibility": visibility,
                },
                observation_period=period,
                threshold="disclosed_bids_count == 1 (samo kada su ponude javno objavljene)",
                sample_size=len(bids),
                actual_value=None,
                reference_value=2.0,
                severity="SUPPRESSED",
                triggered=False,
                suppressed=True,
                suppression_reason="Podaci o ponudama još nisu javno dostupni (NOT_YET_PUBLIC).",
                data_completeness_score=0.0,
                explanation_sr=(
                    "Indikator nije izračunat jer ponude za ovaj postupak još nisu javno objavljene. "
                    "Odsustvo ponuda u aktivnom postupku ne predstavlja jednu ponudu."
                ),
                source_evidence=[f"tender:{tender.id}"],
            )
        )
    else:
        is_single = len(bids) == 1
        indicators.append(
            RiskIndicator(
                indicator_id="single_bid_procurement",
                definition="Postupak sa samo jednom podnetom ponudom",
                methodology="Broj objavljenih ponuda u završenom/ocenjenom postupku == 1.",
                input_variables={
                    "tender_status": tender.status_code,
                    "disclosed_bids_count": len(bids),
                    "bid_visibility": visibility,
                },
                observation_period=period,
                threshold="disclosed_bids_count == 1",
                sample_size=len(bids),
                actual_value=float(len(bids)),
                reference_value=2.0,
                severity="MEDIUM" if is_single else "INFO",
                triggered=is_single,
                suppressed=False,
                suppression_reason=None,
                data_completeness_score=1.0,
                explanation_sr=(
                    "Statistički pokazatelj: evidentirana je samo 1 objavljena ponuda — zahteva dodatni pregled tržišne konkurencije."
                    if is_single
                    else f"Evidentirano je {len(bids)} objavljenih ponuda."
                ),
                source_evidence=[f"tender:{tender.id}"] + [f"bid:{b.id}" for b in bids[:5]],
            )
        )

    # 2. Short submission window indicator
    if tender.published_date_local and tender.submission_deadline_local_date:
        window_days = (tender.submission_deadline_local_date - tender.published_date_local).days
        is_short = window_days < short_window_days
        indicators.append(
            RiskIndicator(
                indicator_id="short_submission_window",
                definition="Kratak rok za podnošenje ponuda",
                methodology="Razlika u kalendarskim danima između datuma objave i roka za podnošenje ponuda.",
                input_variables={
                    "published_date_local": tender.published_date_local.isoformat(),
                    "submission_deadline_local_date": tender.submission_deadline_local_date.isoformat(),
                },
                observation_period=period,
                threshold=f"< {short_window_days} dana",
                sample_size=1,
                actual_value=float(window_days),
                reference_value=float(short_window_days),
                severity="MEDIUM" if is_short else "INFO",
                triggered=is_short,
                suppressed=False,
                suppression_reason=None,
                data_completeness_score=1.0,
                explanation_sr=(
                    f"Neuobičajen obrazac: rok za podnošenje ponuda iznosi {window_days} dana (ispod praga od {short_window_days} dana) — zahteva dodatni pregled."
                    if is_short
                    else f"Rok za podnošenje ponuda iznosi {window_days} dana."
                ),
                source_evidence=[f"tender:{tender.id}"],
            )
        )
    else:
        indicators.append(
            RiskIndicator(
                indicator_id="short_submission_window",
                definition="Kratak rok za podnošenje ponuda",
                methodology="Razlika u kalendarskim danima između datuma objave i roka za podnošenje.",
                input_variables={
                    "published_date_local": str(tender.published_date_local),
                    "submission_deadline_local_date": str(tender.submission_deadline_local_date),
                },
                observation_period=period,
                threshold=f"< {short_window_days} dana",
                sample_size=0,
                actual_value=None,
                reference_value=float(short_window_days),
                severity="SUPPRESSED",
                triggered=False,
                suppressed=True,
                suppression_reason="Nedostaje datum objave ili rok za podnošenje ponuda.",
                data_completeness_score=0.0,
                explanation_sr="Indikator je potisnut zbog nedostajućih datuma.",
                source_evidence=[f"tender:{tender.id}"],
            )
        )

    # 3. Estimated-to-awarded value deviation (strictly same-currency)
    same_curr_awards = [
        a for a in awards if a.awarded_value is not None and a.currency == tender.currency
    ]
    if tender.estimated_value and tender.estimated_value > Decimal("0") and same_curr_awards:
        total_awarded = sum((a.awarded_value for a in same_curr_awards if a.awarded_value), Decimal("0"))
        ratio = float((total_awarded - tender.estimated_value) / tender.estimated_value)
        is_dev = abs(ratio) >= price_deviation_pct
        indicators.append(
            RiskIndicator(
                indicator_id="estimated_to_awarded_deviation",
                definition="Odstupanje dodeljene vrednosti od procenjene vrednosti",
                methodology="(ukupno_dodeljeno - procenjeno) / procenjeno za istu valutu.",
                input_variables={
                    "estimated_value": str(tender.estimated_value),
                    "total_awarded_value": str(total_awarded),
                    "currency": tender.currency,
                },
                observation_period=period,
                threshold=f"|odstupanje| >= {int(price_deviation_pct * 100)}%",
                sample_size=len(same_curr_awards),
                actual_value=round(ratio, 4),
                reference_value=0.0,
                severity="MEDIUM" if is_dev else "INFO",
                triggered=is_dev,
                suppressed=False,
                suppression_reason=None,
                data_completeness_score=1.0,
                explanation_sr=(
                    f"Statistička anomalija: odstupanje dodeljene od procenjene vrednosti iznosi {round(ratio * 100, 1)}% ({tender.currency}) — zahteva dodatni pregled."
                    if is_dev
                    else f"Odstupanje dodeljene od procenjene vrednosti iznosi {round(ratio * 100, 1)}% ({tender.currency})."
                ),
                source_evidence=[f"tender:{tender.id}"] + [f"award:{a.id}" for a in same_curr_awards],
            )
        )
    else:
        indicators.append(
            RiskIndicator(
                indicator_id="estimated_to_awarded_deviation",
                definition="Odstupanje dodeljene vrednosti od procenjene vrednosti",
                methodology="(ukupno_dodeljeno - procenjeno) / procenjeno za istu valutu.",
                input_variables={"currency": tender.currency},
                observation_period=period,
                threshold=f"|odstupanje| >= {int(price_deviation_pct * 100)}%",
                sample_size=0,
                actual_value=None,
                reference_value=0.0,
                severity="SUPPRESSED",
                triggered=False,
                suppressed=True,
                suppression_reason="Nedostaje procenjena ili dodeljena vrednost u istoj valuti.",
                data_completeness_score=0.0,
                explanation_sr="Indikator je potisnut zbog nedostajućih finansijskih podataka u istoj valuti.",
                source_evidence=[f"tender:{tender.id}"],
            )
        )

    # 4. Contract amendment value creep
    if contracts and amendments:
        base_val = sum(
            (c.final_contract_value for c in contracts if c.final_contract_value and c.currency == tender.currency),
            Decimal("0"),
        )
        delta_val = sum(
            (a.value_delta for a in amendments if a.value_delta and a.currency == tender.currency),
            Decimal("0"),
        )
        if base_val > Decimal("0"):
            creep_ratio = float(delta_val / base_val)
            triggered = creep_ratio >= amendment_creep_pct
            indicators.append(
                RiskIndicator(
                    indicator_id="amendment_value_creep",
                    definition="Značajno povećanje vrednosti ugovora putem izmena (aneksa)",
                    methodology="Suma pozitivnih izmena ugovora podeljena sa osnovnom vrednošću ugovora (ista valuta).",
                    input_variables={
                        "base_contract_value": str(base_val),
                        "total_amendment_delta": str(delta_val),
                        "currency": tender.currency,
                    },
                    observation_period=period,
                    threshold=f">= {int(amendment_creep_pct * 100)}%",
                    sample_size=len(amendments),
                    actual_value=round(creep_ratio, 4),
                    reference_value=amendment_creep_pct,
                    severity="HIGH" if triggered else "INFO",
                    triggered=triggered,
                    suppressed=False,
                    suppression_reason=None,
                    data_completeness_score=1.0,
                    explanation_sr=(
                        f"Indikator rizika nabavke: ukupne izmene povećavaju vrednost ugovora za {round(creep_ratio * 100, 1)}% ({tender.currency}) — zahteva dodatni pregled."
                        if triggered
                        else f"Ukupne izmene iznose {round(creep_ratio * 100, 1)}% vrednosti ugovora ({tender.currency})."
                    ),
                    source_evidence=[f"amendment:{a.id}" for a in amendments],
                )
            )

    return indicators


def compute_competition_summary(session: Session) -> dict[str, Any]:
    """Compute currency-segregated competition, cancellation, and HHI concentration indicators."""
    tenders = list(session.scalars(select(Tender)))
    bids = list(session.scalars(select(TenderBid)))
    contracts = list(session.scalars(select(Contract)))

    bids_by_tender: dict[UUID, int] = defaultdict(int)
    for b in bids:
        bids_by_tender[b.tender_id] += 1

    # Group by (cpv_prefix, currency)
    groups: dict[tuple[str, str], list[Tender]] = defaultdict(list)
    for t in tenders:
        cpv = (t.primary_cpv_code or "UNKNOWN")[:8]
        groups[(cpv, t.currency)].append(t)

    # Contracts per (cpv, currency, supplier_id) for HHI
    tender_cpv = {t.id: (t.primary_cpv_code or "UNKNOWN")[:8] for t in tenders}
    supplier_spend: dict[tuple[str, str], dict[UUID, Decimal]] = defaultdict(lambda: defaultdict(Decimal))
    for c in contracts:
        if c.tender_id and c.supplier_company_id and c.final_contract_value:
            cpv = tender_cpv.get(c.tender_id, "UNKNOWN")
            supplier_spend[(cpv, c.currency)][c.supplier_company_id] += c.final_contract_value

    rows = []
    for (cpv, currency), items in sorted(groups.items()):
        total = len(items)
        cancelled = sum(1 for t in items if (t.status_code or "").upper() == "CANCELLED")
        disclosed_tenders = [
            t for t in items
            if classify_bid_visibility(t, bids_by_tender[t.id], []) == "BIDS_DISCLOSED"
        ]
        single_bid_count = sum(1 for t in disclosed_tenders if bids_by_tender[t.id] == 1)
        avg_bids = (
            round(sum(bids_by_tender[t.id] for t in disclosed_tenders) / len(disclosed_tenders), 2)
            if disclosed_tenders
            else None
        )
        single_bid_rate = (
            round(single_bid_count / len(disclosed_tenders), 4)
            if disclosed_tenders
            else None
        )

        spend_map = supplier_spend.get((cpv, currency), {})
        total_spend = sum(spend_map.values(), Decimal("0"))
        shares = [float(v / total_spend) for v in spend_map.values()] if total_spend > 0 else []
        hhi = compute_hhi(shares) if shares else None

        rows.append(
            {
                "cpv_code": cpv,
                "currency": currency,
                "tender_count": total,
                "disclosed_bid_tender_count": len(disclosed_tenders),
                "single_bid_count": single_bid_count,
                "single_bid_rate": single_bid_rate,
                "avg_bidder_count": avg_bids,
                "cancellation_rate": round(cancelled / total, 4) if total else 0.0,
                "hhi_concentration": hhi,
                "data_completeness_score": round(len(disclosed_tenders) / total, 2) if total else 0.0,
            }
        )

    return {
        "generated_at_utc": datetime.now(tz=UTC).isoformat(),
        "methodology": "Currency-segregated competition & HHI indicators; active tenders without disclosed bids are excluded from single-bid denominators.",
        "items": rows,
    }


def refresh_intelligence_marts(session: Session) -> dict[str, Any]:
    """Refresh PostgreSQL `mart.mv_*` materialized views safely using savepoints."""
    bind = session.get_bind()
    refreshed: list[str] = []
    views = [
        "mart.mv_procurement_trends",
        "mart.mv_cpv_competition",
        "mart.mv_buyer_intelligence",
        "mart.mv_supplier_intelligence",
    ]
    if bind.dialect.name == "postgresql":
        try:
            with session.begin_nested():
                session.execute(text("SELECT mart.refresh_all_marts()"))
            refreshed = list(views)
        except Exception:
            for view in views:
                try:
                    with session.begin_nested():
                        session.execute(text(f"REFRESH MATERIALIZED VIEW CONCURRENTLY {view}"))
                    refreshed.append(view)
                except Exception:
                    try:
                        with session.begin_nested():
                            session.execute(text(f"REFRESH MATERIALIZED VIEW {view}"))
                        refreshed.append(view)
                    except Exception:
                        pass
    return {
        "dialect": bind.dialect.name,
        "refreshed_views": refreshed,
        "refreshed_at_utc": datetime.now(tz=UTC).isoformat(),
    }
