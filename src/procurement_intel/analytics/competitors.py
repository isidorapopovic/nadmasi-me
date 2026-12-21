"""Phase 009d — Observed historical competitor, co-bidding & win-share analytics."""

from __future__ import annotations

from collections import defaultdict
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from procurement_intel.db.models.core import Company, Contract, TenderAward, TenderBid
from procurement_intel.db.models.enrichment import OfferBidder


def compute_competitor_intelligence(
    session: Session, *, cpv_prefix: str | None = None, limit: int = 25
) -> dict[str, Any]:
    """Summarize strictly observed historical bidder participation, wins, and consortium co-bidding."""
    companies = {c.id: c for c in session.scalars(select(Company))}
    bids = list(session.scalars(select(TenderBid)))
    awards = list(session.scalars(select(TenderAward)))
    contracts = list(session.scalars(select(Contract)))
    offer_bidders = list(session.scalars(select(OfferBidder)))

    bids_by_company: dict[UUID, int] = defaultdict(int)
    for b in bids:
        if b.bidder_company_id:
            bids_by_company[b.bidder_company_id] += 1

    wins_by_company: dict[UUID, int] = defaultdict(int)
    for a in awards:
        if a.winning_company_id:
            wins_by_company[a.winning_company_id] += 1

    contract_val_by_company_curr: dict[UUID, dict[str, Decimal]] = defaultdict(
        lambda: defaultdict(Decimal)
    )
    contract_cnt_by_company: dict[UUID, int] = defaultdict(int)
    for ct in contracts:
        if ct.supplier_company_id:
            contract_cnt_by_company[ct.supplier_company_id] += 1
            if ct.final_contract_value is not None:
                contract_val_by_company_curr[ct.supplier_company_id][ct.currency] += ct.final_contract_value

    # Consortium co-bidding pairs (strictly from observed OfferBidder rows)
    bidders_per_offer: dict[UUID, list[UUID]] = defaultdict(list)
    for ob in offer_bidders:
        bidders_per_offer[ob.bid_id].append(ob.company_id)

    cobid_pairs: dict[tuple[str, str], int] = defaultdict(int)
    for members in bidders_per_offer.values():
        uniq = sorted(set(members), key=str)
        for i in range(len(uniq)):
            for j in range(i + 1, len(uniq)):
                n1 = companies[uniq[i]].legal_name_raw if uniq[i] in companies else str(uniq[i])
                n2 = companies[uniq[j]].legal_name_raw if uniq[j] in companies else str(uniq[j])
                cobid_pairs[(n1, n2)] += 1

    actor_ids = (
        set(bids_by_company.keys())
        | set(wins_by_company.keys())
        | set(contract_cnt_by_company.keys())
    )
    actors = []
    for cid in actor_ids:
        comp = companies.get(cid)
        if comp is None:
            continue
        b_cnt = bids_by_company[cid]
        w_cnt = wins_by_company[cid]
        win_rate = round(w_cnt / b_cnt, 4) if b_cnt > 0 else None
        actors.append(
            {
                "company_id": str(cid),
                "legal_name_raw": comp.legal_name_raw,
                "pib": comp.pib,
                "observed_bids_count": b_cnt,
                "observed_awards_count": w_cnt,
                "observed_contracts_count": contract_cnt_by_company[cid],
                "observed_win_rate": win_rate,
                "contracted_value_by_currency": {
                    curr: str(val) for curr, val in contract_val_by_company_curr[cid].items()
                },
            }
        )

    actors.sort(
        key=lambda x: (x["observed_awards_count"], x["observed_contracts_count"], x["observed_bids_count"]),
        reverse=True,
    )
    return {
        "cpv_filter": cpv_prefix,
        "methodology_note_sr": (
            "Deskriptivna analiza isključivo istorijski evidentiranih podataka. "
            "Ne predstavlja predviđanje budućih ponuda niti podrazumeva neobjavljene neuspešne ponude."
        ),
        "actors": actors[:limit],
        "consortium_cobidding_pairs": [
            {"company_a": k[0], "company_b": k[1], "joint_bids_count": v}
            for k, v in sorted(cobid_pairs.items(), key=lambda kv: kv[1], reverse=True)[:limit]
        ],
    }
