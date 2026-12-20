"""API query & analytics service layer — strictly separated from FastAPI routes.

Uses parameterized SQLAlchemy 2.0 queries exclusively (zero f-string SQL)
and segregates all monetary aggregations by ISO 4217 currency.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.orm import Session

from procurement_intel.db.models import (
    Company,
    Contract,
    ContractAmendment,
    FailedIngestionRecord,
    IngestionCheckpoint,
    IngestionRun,
    Tender,
    TenderAward,
    TenderBid,
    TenderDocument,
    TenderLot,
    TenderNotice,
    TenderVersion,
)
from procurement_intel.pipeline.loader import normalize_text

ACTIVE_STATUSES = ("ACTIVE", "OPEN", "PUBLISHED", "PENDING", "EVALUATION")
COMPLETED_STATUSES = ("AWARDED", "COMPLETED", "CANCELLED", "CLOSED")

_TENDER_SORT_COLUMNS: dict[str, Any] = {
    "published_date": Tender.published_date_local,
    "deadline": Tender.submission_deadline_local_date,
    "estimated_value": Tender.estimated_value,
    "title": Tender.title_normalized,
    "status": Tender.status_code,
}


@dataclass(frozen=True)
class TenderFilters:
    search: str | None = None
    cpv: str | None = None
    buyer_id: UUID | None = None
    supplier_id: UUID | None = None
    status: str | None = None
    currency: str | None = None
    published_from: date | None = None
    published_to: date | None = None
    deadline_from: date | None = None
    deadline_to: date | None = None
    estimated_min: Decimal | None = None
    estimated_max: Decimal | None = None
    contract_min: Decimal | None = None
    contract_max: Decimal | None = None
    sort_by: str = "published_date"
    sort_dir: str = "desc"
    page: int = 1
    page_size: int = 25


def list_tenders(session: Session, filters: TenderFilters) -> tuple[list[Tender], int]:
    """Query paginated tenders with explicit sort allowlist and bound parameters."""
    stmt = select(Tender)

    if filters.search:
        norm = normalize_text(filters.search) or ""
        pattern = f"%{norm}%"
        raw_pattern = f"%{filters.search.strip()}%"
        stmt = stmt.where(
            or_(
                Tender.title_normalized.ilike(pattern),
                Tender.title_raw.ilike(raw_pattern),
                Tender.portal_reference_number.ilike(raw_pattern),
            )
        )

    if filters.cpv:
        stmt = stmt.where(Tender.primary_cpv_code.like(f"{filters.cpv.strip()}%"))
    if filters.buyer_id is not None:
        stmt = stmt.where(Tender.contracting_authority_id == filters.buyer_id)
    if filters.status:
        stmt = stmt.where(Tender.status_code == filters.status.strip().upper())
    if filters.currency:
        stmt = stmt.where(Tender.currency == filters.currency.strip().upper())
    if filters.published_from is not None:
        stmt = stmt.where(Tender.published_date_local >= filters.published_from)
    if filters.published_to is not None:
        stmt = stmt.where(Tender.published_date_local <= filters.published_to)
    if filters.deadline_from is not None:
        stmt = stmt.where(Tender.submission_deadline_local_date >= filters.deadline_from)
    if filters.deadline_to is not None:
        stmt = stmt.where(Tender.submission_deadline_local_date <= filters.deadline_to)
    if filters.estimated_min is not None:
        stmt = stmt.where(Tender.estimated_value >= filters.estimated_min)
    if filters.estimated_max is not None:
        stmt = stmt.where(Tender.estimated_value <= filters.estimated_max)

    if (
        filters.supplier_id is not None
        or filters.contract_min is not None
        or filters.contract_max is not None
    ):
        contract_sub = select(Contract.tender_id).where(Contract.tender_id.is_not(None))
        if filters.supplier_id is not None:
            contract_sub = contract_sub.where(Contract.supplier_company_id == filters.supplier_id)
        if filters.contract_min is not None:
            contract_sub = contract_sub.where(
                Contract.final_contract_value >= filters.contract_min
            )
        if filters.contract_max is not None:
            contract_sub = contract_sub.where(
                Contract.final_contract_value <= filters.contract_max
            )
        stmt = stmt.where(Tender.id.in_(contract_sub))

    total = session.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()

    sort_col = _TENDER_SORT_COLUMNS.get(filters.sort_by, Tender.published_date_local)
    order_expr = asc(sort_col) if filters.sort_dir == "asc" else desc(sort_col)
    offset = (filters.page - 1) * filters.page_size
    rows = list(
        session.execute(
            stmt.order_by(order_expr, asc(Tender.id)).offset(offset).limit(filters.page_size)
        )
        .scalars()
        .all()
    )
    return rows, int(total)


def list_tenders_by_statuses(
    session: Session,
    statuses: tuple[str, ...],
    *,
    page: int = 1,
    page_size: int = 25,
) -> tuple[list[Tender], int]:
    stmt = select(Tender).where(Tender.status_code.in_(statuses))
    total = session.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
    offset = (page - 1) * page_size
    rows = list(
        session.execute(
            stmt.order_by(desc(Tender.published_date_local), asc(Tender.id))
            .offset(offset)
            .limit(page_size)
        )
        .scalars()
        .all()
    )
    return rows, int(total)


def get_tender(session: Session, tender_id: UUID) -> Tender | None:
    return session.get(Tender, tender_id)


def get_tender_notices(session: Session, tender_id: UUID) -> list[TenderNotice]:
    return list(
        session.execute(
            select(TenderNotice)
            .where(TenderNotice.tender_id == tender_id)
            .order_by(asc(TenderNotice.published_date_local), asc(TenderNotice.id))
        )
        .scalars()
        .all()
    )


def get_tender_lots(session: Session, tender_id: UUID) -> list[TenderLot]:
    return list(
        session.execute(
            select(TenderLot)
            .where(TenderLot.tender_id == tender_id)
            .order_by(asc(TenderLot.lot_number), asc(TenderLot.id))
        )
        .scalars()
        .all()
    )


def get_tender_documents(session: Session, tender_id: UUID) -> list[TenderDocument]:
    return list(
        session.execute(
            select(TenderDocument)
            .where(TenderDocument.tender_id == tender_id)
            .order_by(asc(TenderDocument.original_filename), asc(TenderDocument.id))
        )
        .scalars()
        .all()
    )


def get_tender_amendments(
    session: Session, tender_id: UUID
) -> tuple[list[TenderVersion], list[TenderNotice]]:
    versions = list(
        session.execute(
            select(TenderVersion)
            .where(TenderVersion.tender_id == tender_id)
            .order_by(desc(TenderVersion.version_number))
        )
        .scalars()
        .all()
    )
    corrigenda = list(
        session.execute(
            select(TenderNotice)
            .where(
                TenderNotice.tender_id == tender_id,
                TenderNotice.notice_type_code.in_(
                    ("CORRIGENDUM", "AMENDMENT", "IZMENA", "ISPRAVKA")
                ),
            )
            .order_by(desc(TenderNotice.published_date_local))
        )
        .scalars()
        .all()
    )
    return versions, corrigenda


def get_tender_bids(session: Session, tender_id: UUID) -> list[TenderBid]:
    return list(
        session.execute(
            select(TenderBid)
            .where(TenderBid.tender_id == tender_id)
            .order_by(asc(TenderBid.rank), asc(TenderBid.id))
        )
        .scalars()
        .all()
    )


def list_contracts(
    session: Session,
    *,
    supplier_id: UUID | None = None,
    buyer_id: UUID | None = None,
    currency: str | None = None,
    value_min: Decimal | None = None,
    value_max: Decimal | None = None,
    page: int = 1,
    page_size: int = 25,
) -> tuple[list[Contract], int]:
    stmt = select(Contract)
    if supplier_id is not None:
        stmt = stmt.where(Contract.supplier_company_id == supplier_id)
    if buyer_id is not None:
        stmt = stmt.where(Contract.contracting_authority_id == buyer_id)
    if currency:
        stmt = stmt.where(Contract.currency == currency.strip().upper())
    if value_min is not None:
        stmt = stmt.where(Contract.final_contract_value >= value_min)
    if value_max is not None:
        stmt = stmt.where(Contract.final_contract_value <= value_max)

    total = session.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
    offset = (page - 1) * page_size
    rows = list(
        session.execute(
            stmt.order_by(desc(Contract.signed_date_local), asc(Contract.id))
            .offset(offset)
            .limit(page_size)
        )
        .scalars()
        .all()
    )
    return rows, int(total)


def list_companies(
    session: Session,
    *,
    is_buyer: bool = False,
    is_supplier: bool = False,
    search: str | None = None,
    page: int = 1,
    page_size: int = 25,
) -> tuple[list[Company], int]:
    stmt = select(Company)
    if is_buyer:
        stmt = stmt.where(Company.is_contracting_authority.is_(True))
    if is_supplier:
        stmt = stmt.where(Company.is_economic_operator.is_(True))
    if search:
        norm = normalize_text(search) or ""
        stmt = stmt.where(
            or_(
                Company.legal_name_normalized.ilike(f"%{norm}%"),
                Company.legal_name_raw.ilike(f"%{search.strip()}%"),
                Company.pib == search.strip(),
                Company.mb == search.strip(),
            )
        )
    total = session.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
    offset = (page - 1) * page_size
    rows = list(
        session.execute(
            stmt.order_by(asc(Company.legal_name_raw), asc(Company.id))
            .offset(offset)
            .limit(page_size)
        )
        .scalars()
        .all()
    )
    return rows, int(total)


def get_company(session: Session, company_id: UUID) -> Company | None:
    return session.get(Company, company_id)


def get_basic_analytics(session: Session) -> dict[str, Any]:
    """Return currency-segregated procurement counts and value sums."""
    total_tenders = int(session.execute(select(func.count(Tender.id))).scalar_one())
    active_tenders = int(
        session.execute(
            select(func.count(Tender.id)).where(Tender.status_code.in_(ACTIVE_STATUSES))
        ).scalar_one()
    )
    completed_tenders = int(
        session.execute(
            select(func.count(Tender.id)).where(Tender.status_code.in_(COMPLETED_STATUSES))
        ).scalar_one()
    )
    total_contracts = int(session.execute(select(func.count(Contract.id))).scalar_one())
    total_companies = int(session.execute(select(func.count(Company.id))).scalar_one())
    total_awards = int(session.execute(select(func.count(TenderAward.id))).scalar_one())

    est_rows = session.execute(
        select(
            Tender.currency,
            func.count(Tender.id),
            func.coalesce(func.sum(Tender.estimated_value), 0),
        ).group_by(Tender.currency)
    ).all()
    ctr_rows = session.execute(
        select(
            Contract.currency,
            func.count(Contract.id),
            func.coalesce(func.sum(Contract.final_contract_value), 0),
        ).group_by(Contract.currency)
    ).all()

    return {
        "total_tenders": total_tenders,
        "active_tenders": active_tenders,
        "completed_tenders": completed_tenders,
        "total_awards": total_awards,
        "total_contracts": total_contracts,
        "total_companies": total_companies,
        "estimated_by_currency": [
            {"currency": cur, "count": int(cnt), "total_value": Decimal(str(val)).quantize(Decimal("0.01"))}
            for cur, cnt, val in est_rows
        ],
        "contracted_by_currency": [
            {"currency": cur, "count": int(cnt), "total_value": Decimal(str(val)).quantize(Decimal("0.01"))}
            for cur, cnt, val in ctr_rows
        ],
    }


def get_ingestion_status(session: Session, *, limit: int = 20) -> dict[str, Any]:
    runs = list(
        session.execute(
            select(IngestionRun).order_by(desc(IngestionRun.started_at_utc)).limit(limit)
        )
        .scalars()
        .all()
    )
    open_failures = int(
        session.execute(
            select(func.count(FailedIngestionRecord.id)).where(
                FailedIngestionRecord.status == "OPEN"
            )
        ).scalar_one()
    )
    return {
        "recent_runs": [
            {
                "id": str(r.id),
                "run_type": r.run_type,
                "source_system": r.source_system,
                "entity_type": r.entity_type,
                "status": r.status,
                "started_at_utc": r.started_at_utc,
                "finished_at_utc": r.finished_at_utc,
                "records_fetched": r.records_fetched,
                "records_inserted": r.records_inserted,
                "records_updated": r.records_updated,
                "records_failed": r.records_failed,
            }
            for r in runs
        ],
        "open_failed_records": open_failures,
    }


def get_data_freshness(session: Session) -> dict[str, Any]:
    checkpoints = list(session.execute(select(IngestionCheckpoint)).scalars().all())
    latest_ok: datetime | None = session.execute(
        select(func.max(IngestionRun.finished_at_utc)).where(IngestionRun.status == "SUCCEEDED")
    ).scalar_one_or_none()
    return {
        "last_successful_run_utc": latest_ok,
        "checkpoints": [
            {
                "source_system": cp.source_system,
                "entity_type": cp.entity_type,
                "last_successful_published_at_utc": cp.last_successful_published_at_utc,
                "last_successful_source_id": cp.last_successful_source_id,
                "updated_at_utc": cp.updated_at_utc,
            }
            for cp in checkpoints
        ],
    }
