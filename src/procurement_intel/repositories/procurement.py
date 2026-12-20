"""Transactional, idempotent repositories for core procurement entities."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from procurement_intel.db.models.core import (
    Company,
    Contract,
    Tender,
    TenderAward,
    TenderBid,
    TenderDocument,
    TenderLot,
    TenderNotice,
    TenderVersion,
)
from procurement_intel.repositories.base import UpsertResult


def _now() -> datetime:
    return datetime.now(tz=UTC)


class ProcurementRepository:
    """Provides idempotent insert/update operations with SHA-256 change detection."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_company_by_natural_id(self, source_system: str, source_natural_id: str) -> Company | None:
        return self._session.execute(
            select(Company).where(
                Company.source_system == source_system,
                Company.source_natural_id == source_natural_id,
            )
        ).scalar_one_or_none()

    def get_tender_by_natural_id(self, source_system: str, source_natural_id: str) -> Tender | None:
        return self._session.execute(
            select(Tender).where(
                Tender.source_system == source_system,
                Tender.source_natural_id == source_natural_id,
            )
        ).scalar_one_or_none()

    def get_lot_by_natural_id(self, tender_id: UUID, source_natural_id: str) -> TenderLot | None:
        return self._session.execute(
            select(TenderLot).where(
                TenderLot.tender_id == tender_id,
                TenderLot.source_natural_id == source_natural_id,
            )
        ).scalar_one_or_none()

    def get_notice_by_natural_id(
        self, source_system: str, source_natural_id: str
    ) -> TenderNotice | None:
        return self._session.execute(
            select(TenderNotice).where(
                TenderNotice.source_system == source_system,
                TenderNotice.source_natural_id == source_natural_id,
            )
        ).scalar_one_or_none()

    def get_bid_by_natural_id(
        self, source_system: str, source_natural_id: str
    ) -> TenderBid | None:
        return self._session.execute(
            select(TenderBid).where(
                TenderBid.source_system == source_system,
                TenderBid.source_natural_id == source_natural_id,
            )
        ).scalar_one_or_none()

    def get_award_by_natural_id(
        self, source_system: str, source_natural_id: str
    ) -> TenderAward | None:
        return self._session.execute(
            select(TenderAward).where(
                TenderAward.source_system == source_system,
                TenderAward.source_natural_id == source_natural_id,
            )
        ).scalar_one_or_none()

    def get_contract_by_natural_id(
        self, source_system: str, source_natural_id: str
    ) -> Contract | None:
        return self._session.execute(
            select(Contract).where(
                Contract.source_system == source_system,
                Contract.source_natural_id == source_natural_id,
            )
        ).scalar_one_or_none()

    def upsert_company(self, values: dict[str, Any]) -> UpsertResult:
        existing = self.get_company_by_natural_id(
            values["source_system"], values["source_natural_id"]
        )
        now = _now()
        if existing is None:
            record = Company(
                id=uuid4(),
                first_seen_at_utc=now,
                last_seen_at_utc=now,
                **values,
            )
            self._session.add(record)
            self._session.flush()
            return UpsertResult(entity_id=record.id, action="inserted")

        existing.last_seen_at_utc = now
        existing.last_run_id = values["last_run_id"]
        if existing.payload_sha256 == values["payload_sha256"]:
            self._session.flush()
            return UpsertResult(entity_id=existing.id, action="unchanged")

        for key, val in values.items():
            setattr(existing, key, val)
        self._session.flush()
        return UpsertResult(entity_id=existing.id, action="updated")

    def upsert_tender(self, values: dict[str, Any]) -> UpsertResult:
        """Upsert a tender and append an immutable TenderVersion when content changes."""
        existing = self.get_tender_by_natural_id(
            values["source_system"], values["source_natural_id"]
        )
        now = _now()
        if existing is None:
            tender = Tender(
                id=uuid4(),
                first_seen_at_utc=now,
                last_seen_at_utc=now,
                **values,
            )
            self._session.add(tender)
            self._session.flush()
            self._append_tender_version(
                tender=tender,
                version_number=1,
                run_id=values["last_run_id"],
                raw_artifact_id=values.get("raw_artifact_id"),
                change_summary={"event": "initial_insert"},
                observed_at=now,
            )
            return UpsertResult(entity_id=tender.id, action="inserted", version_number=1)

        existing.last_seen_at_utc = now
        existing.last_run_id = values["last_run_id"]
        if existing.payload_sha256 == values["payload_sha256"]:
            self._session.flush()
            return UpsertResult(entity_id=existing.id, action="unchanged")

        changes: dict[str, Any] = {}
        tracked_fields = (
            "title_raw",
            "status_code",
            "estimated_value",
            "currency",
            "submission_deadline_at_utc",
        )
        for field in tracked_fields:
            old_val = getattr(existing, field)
            new_val = values.get(field)
            if old_val != new_val:
                changes[field] = {
                    "old": None if old_val is None else str(old_val),
                    "new": None if new_val is None else str(new_val),
                }

        for key, val in values.items():
            setattr(existing, key, val)
        self._session.flush()

        current_max = self._session.execute(
            select(func.max(TenderVersion.version_number)).where(
                TenderVersion.tender_id == existing.id
            )
        ).scalar_one_or_none()
        next_version = (current_max or 0) + 1
        self._append_tender_version(
            tender=existing,
            version_number=next_version,
            run_id=values["last_run_id"],
            raw_artifact_id=values.get("raw_artifact_id"),
            change_summary=changes or {"event": "payload_hash_changed"},
            observed_at=now,
        )
        return UpsertResult(
            entity_id=existing.id, action="updated", version_number=next_version
        )

    def _append_tender_version(
        self,
        *,
        tender: Tender,
        version_number: int,
        run_id: UUID,
        raw_artifact_id: UUID | None,
        change_summary: dict[str, Any],
        observed_at: datetime,
    ) -> TenderVersion:
        version = TenderVersion(
            id=uuid4(),
            tender_id=tender.id,
            version_number=version_number,
            payload_sha256=tender.payload_sha256,
            title_raw=tender.title_raw,
            status_code=tender.status_code,
            estimated_value=tender.estimated_value,
            currency=tender.currency,
            submission_deadline_at_utc=tender.submission_deadline_at_utc,
            change_summary=change_summary,
            observed_at_utc=observed_at,
            run_id=run_id,
            raw_artifact_id=raw_artifact_id,
        )
        self._session.add(version)
        self._session.flush()
        return version

    def upsert_notice(self, values: dict[str, Any]) -> UpsertResult:
        return self._generic_upsert(
            TenderNotice,
            lambda: self.get_notice_by_natural_id(
                values["source_system"], values["source_natural_id"]
            ),
            values,
        )

    def upsert_lot(self, values: dict[str, Any]) -> UpsertResult:
        return self._generic_upsert(
            TenderLot,
            lambda: self.get_lot_by_natural_id(values["tender_id"], values["source_natural_id"]),
            values,
        )

    def upsert_document(self, values: dict[str, Any]) -> UpsertResult:
        existing = self._session.execute(
            select(TenderDocument).where(
                TenderDocument.source_system == values["source_system"],
                TenderDocument.source_natural_id == values["source_natural_id"],
            )
        ).scalar_one_or_none()
        return self._apply_generic_upsert(TenderDocument, existing, values)

    def upsert_bid(self, values: dict[str, Any]) -> UpsertResult:
        return self._generic_upsert(
            TenderBid,
            lambda: self.get_bid_by_natural_id(
                values["source_system"], values["source_natural_id"]
            ),
            values,
        )

    def upsert_award(self, values: dict[str, Any]) -> UpsertResult:
        return self._generic_upsert(
            TenderAward,
            lambda: self.get_award_by_natural_id(
                values["source_system"], values["source_natural_id"]
            ),
            values,
        )

    def upsert_contract(self, values: dict[str, Any]) -> UpsertResult:
        return self._generic_upsert(
            Contract,
            lambda: self.get_contract_by_natural_id(
                values["source_system"], values["source_natural_id"]
            ),
            values,
        )

    def _generic_upsert(self, model_cls: type[Any], finder: Any, values: dict[str, Any]) -> UpsertResult:
        return self._apply_generic_upsert(model_cls, finder(), values)

    def _apply_generic_upsert(
        self, model_cls: type[Any], existing: Any, values: dict[str, Any]
    ) -> UpsertResult:
        now = _now()
        if existing is None:
            record = model_cls(
                id=uuid4(),
                first_seen_at_utc=now,
                last_seen_at_utc=now,
                **values,
            )
            self._session.add(record)
            self._session.flush()
            return UpsertResult(entity_id=record.id, action="inserted")

        existing.last_seen_at_utc = now
        existing.last_run_id = values["last_run_id"]
        if existing.payload_sha256 == values["payload_sha256"]:
            self._session.flush()
            return UpsertResult(entity_id=existing.id, action="unchanged")

        for key, val in values.items():
            setattr(existing, key, val)
        self._session.flush()
        return UpsertResult(entity_id=existing.id, action="updated")
