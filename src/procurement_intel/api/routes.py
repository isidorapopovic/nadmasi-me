"""FastAPI route definitions — thin handlers delegating to analytics.service."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from procurement_intel.analytics import (
    ACTIVE_STATUSES,
    COMPLETED_STATUSES,
    TenderFilters,
    get_basic_analytics,
    get_company,
    get_data_freshness,
    get_ingestion_status,
    get_tender,
    get_tender_amendments,
    get_tender_bids,
    get_tender_documents,
    get_tender_lots,
    get_tender_notices,
    list_companies,
    list_contracts,
    list_tenders,
    list_tenders_by_statuses,
)
from procurement_intel.api.deps import get_db
from procurement_intel.api.schemas import (
    AnalyticsOverviewOut,
    CompanyOut,
    ContractOut,
    DataFreshnessOut,
    HealthOut,
    IngestionStatusOut,
    PaginatedResponse,
    TenderAmendmentsOut,
    TenderBidOut,
    TenderDetailOut,
    TenderDocumentOut,
    TenderLotOut,
    TenderNoticeOut,
    TenderSummaryOut,
    TenderVersionOut,
)
from procurement_intel.api.security import require_admin_token

router = APIRouter(prefix="/api/v1")


@router.get("/health", response_model=HealthOut, tags=["System"])
def health_check(db: Session = Depends(get_db)) -> HealthOut:
    try:
        from sqlalchemy import text

        db.execute(text("SELECT 1"))
        return HealthOut(status="ok", db_connected=True)
    except Exception:
        return HealthOut(status="degraded", db_connected=False)


@router.get("/tenders", response_model=PaginatedResponse[TenderSummaryOut], tags=["Tenders"])
def get_tenders_endpoint(
    search: str | None = Query(default=None, max_length=200),
    cpv: str | None = Query(default=None, max_length=16),
    buyer_id: UUID | None = None,
    supplier_id: UUID | None = None,
    status_filter: str | None = Query(default=None, alias="status", max_length=64),
    currency: str | None = Query(default=None, min_length=3, max_length=3),
    published_from: date | None = None,
    published_to: date | None = None,
    deadline_from: date | None = None,
    deadline_to: date | None = None,
    estimated_min: Decimal | None = Query(default=None, ge=0),
    estimated_max: Decimal | None = Query(default=None, ge=0),
    contract_min: Decimal | None = Query(default=None, ge=0),
    contract_max: Decimal | None = Query(default=None, ge=0),
    sort_by: Literal["published_date", "deadline", "estimated_value", "title", "status"] = "published_date",
    sort_dir: Literal["asc", "desc"] = "desc",
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse[TenderSummaryOut]:
    filters = TenderFilters(
        search=search,
        cpv=cpv,
        buyer_id=buyer_id,
        supplier_id=supplier_id,
        status=status_filter,
        currency=currency,
        published_from=published_from,
        published_to=published_to,
        deadline_from=deadline_from,
        deadline_to=deadline_to,
        estimated_min=estimated_min,
        estimated_max=estimated_max,
        contract_min=contract_min,
        contract_max=contract_max,
        sort_by=sort_by,
        sort_dir=sort_dir,
        page=page,
        page_size=page_size,
    )
    rows, total = list_tenders(db, filters)
    return PaginatedResponse(
        items=[TenderSummaryOut.model_validate(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/tenders/active", response_model=PaginatedResponse[TenderSummaryOut], tags=["Tenders"])
def get_active_tenders_endpoint(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse[TenderSummaryOut]:
    rows, total = list_tenders_by_statuses(db, ACTIVE_STATUSES, page=page, page_size=page_size)
    return PaginatedResponse(
        items=[TenderSummaryOut.model_validate(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/tenders/completed", response_model=PaginatedResponse[TenderSummaryOut], tags=["Tenders"])
def get_completed_tenders_endpoint(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse[TenderSummaryOut]:
    rows, total = list_tenders_by_statuses(db, COMPLETED_STATUSES, page=page, page_size=page_size)
    return PaginatedResponse(
        items=[TenderSummaryOut.model_validate(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/tenders/{tender_id}", response_model=TenderDetailOut, tags=["Tenders"])
def get_tender_detail_endpoint(tender_id: UUID, db: Session = Depends(get_db)) -> TenderDetailOut:
    tender = get_tender(db, tender_id)
    if tender is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tender not found")
    return TenderDetailOut.model_validate(tender)


@router.get("/tenders/{tender_id}/notices", response_model=list[TenderNoticeOut], tags=["Tenders"])
def get_tender_notices_endpoint(tender_id: UUID, db: Session = Depends(get_db)) -> list[TenderNoticeOut]:
    if get_tender(db, tender_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tender not found")
    return [TenderNoticeOut.model_validate(r) for r in get_tender_notices(db, tender_id)]


@router.get("/tenders/{tender_id}/lots", response_model=list[TenderLotOut], tags=["Tenders"])
def get_tender_lots_endpoint(tender_id: UUID, db: Session = Depends(get_db)) -> list[TenderLotOut]:
    if get_tender(db, tender_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tender not found")
    return [TenderLotOut.model_validate(r) for r in get_tender_lots(db, tender_id)]


@router.get("/tenders/{tender_id}/documents", response_model=list[TenderDocumentOut], tags=["Tenders"])
def get_tender_documents_endpoint(
    tender_id: UUID, db: Session = Depends(get_db)
) -> list[TenderDocumentOut]:
    if get_tender(db, tender_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tender not found")
    return [TenderDocumentOut.model_validate(r) for r in get_tender_documents(db, tender_id)]


@router.get("/tenders/{tender_id}/amendments", response_model=TenderAmendmentsOut, tags=["Tenders"])
def get_tender_amendments_endpoint(
    tender_id: UUID, db: Session = Depends(get_db)
) -> TenderAmendmentsOut:
    if get_tender(db, tender_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tender not found")
    versions, corrigenda = get_tender_amendments(db, tender_id)
    return TenderAmendmentsOut(
        versions=[TenderVersionOut.model_validate(v) for v in versions],
        corrigenda=[TenderNoticeOut.model_validate(n) for n in corrigenda],
    )


@router.get("/tenders/{tender_id}/bids", response_model=list[TenderBidOut], tags=["Tenders"])
def get_tender_bids_endpoint(tender_id: UUID, db: Session = Depends(get_db)) -> list[TenderBidOut]:
    if get_tender(db, tender_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tender not found")
    return [TenderBidOut.model_validate(b) for b in get_tender_bids(db, tender_id)]


@router.get("/contracts", response_model=PaginatedResponse[ContractOut], tags=["Contracts"])
def get_contracts_endpoint(
    supplier_id: UUID | None = None,
    buyer_id: UUID | None = None,
    currency: str | None = Query(default=None, min_length=3, max_length=3),
    value_min: Decimal | None = Query(default=None, ge=0),
    value_max: Decimal | None = Query(default=None, ge=0),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse[ContractOut]:
    rows, total = list_contracts(
        db,
        supplier_id=supplier_id,
        buyer_id=buyer_id,
        currency=currency,
        value_min=value_min,
        value_max=value_max,
        page=page,
        page_size=page_size,
    )
    return PaginatedResponse(
        items=[ContractOut.model_validate(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/buyers", response_model=PaginatedResponse[CompanyOut], tags=["Companies"])
def get_buyers_endpoint(
    search: str | None = Query(default=None, max_length=200),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse[CompanyOut]:
    rows, total = list_companies(db, is_buyer=True, search=search, page=page, page_size=page_size)
    return PaginatedResponse(
        items=[CompanyOut.model_validate(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/buyers/{company_id}", response_model=CompanyOut, tags=["Companies"])
def get_buyer_detail_endpoint(company_id: UUID, db: Session = Depends(get_db)) -> CompanyOut:
    company = get_company(db, company_id)
    if company is None or not company.is_contracting_authority:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Buyer not found")
    return CompanyOut.model_validate(company)


@router.get("/suppliers", response_model=PaginatedResponse[CompanyOut], tags=["Companies"])
def get_suppliers_endpoint(
    search: str | None = Query(default=None, max_length=200),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse[CompanyOut]:
    rows, total = list_companies(db, is_supplier=True, search=search, page=page, page_size=page_size)
    return PaginatedResponse(
        items=[CompanyOut.model_validate(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/suppliers/{company_id}", response_model=CompanyOut, tags=["Companies"])
def get_supplier_detail_endpoint(company_id: UUID, db: Session = Depends(get_db)) -> CompanyOut:
    company = get_company(db, company_id)
    if company is None or not company.is_economic_operator:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Supplier not found")
    return CompanyOut.model_validate(company)


@router.get("/analytics/overview", response_model=AnalyticsOverviewOut, tags=["Analytics"])
def get_analytics_overview_endpoint(db: Session = Depends(get_db)) -> AnalyticsOverviewOut:
    return AnalyticsOverviewOut.model_validate(get_basic_analytics(db))


@router.get(
    "/admin/ingestion-status",
    response_model=IngestionStatusOut,
    tags=["Admin (Protected)"],
    dependencies=[Depends(require_admin_token)],
)
def get_ingestion_status_endpoint(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> IngestionStatusOut:
    return IngestionStatusOut.model_validate(get_ingestion_status(db, limit=limit))


@router.get(
    "/admin/data-freshness",
    response_model=DataFreshnessOut,
    tags=["Admin (Protected)"],
    dependencies=[Depends(require_admin_token)],
)
def get_data_freshness_endpoint(db: Session = Depends(get_db)) -> DataFreshnessOut:
    return DataFreshnessOut.model_validate(get_data_freshness(db))
