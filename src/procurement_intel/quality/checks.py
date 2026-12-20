"""Automated data quality checks and batch promotion circuit breaker."""

from __future__ import annotations

from dataclasses import dataclass, field

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from procurement_intel.db.models.core import Tender


@dataclass(frozen=True)
class QualityCheckResult:
    rule_id: str
    passed: bool
    severity: str  # INFO | WARN | BLOCK
    message: str
    metric_value: float | None = None


@dataclass
class QualityReport:
    passed: bool
    failure_rate: float
    checks: list[QualityCheckResult] = field(default_factory=list)


def evaluate_batch_quality(
    *,
    records_total: int,
    records_failed: int,
    max_failure_rate: float = 0.10,
    min_batch_size_for_rate_check: int = 20,
    consecutive_errors: int = 0,
    max_consecutive_errors: int = 50,
    session: Session | None = None,
) -> QualityReport:
    """Run batch circuit-breaker & basic DB integrity quality checks."""
    checks: list[QualityCheckResult] = []
    failure_rate = (records_failed / records_total) if records_total > 0 else 0.0

    rate_ok = not (records_total >= min_batch_size_for_rate_check and failure_rate > max_failure_rate)
    checks.append(
        QualityCheckResult(
            rule_id="DQ-BAT-001",
            passed=rate_ok,
            severity="BLOCK",
            message=f"Batch failure rate {failure_rate:.2%} (threshold {max_failure_rate:.2%})",
            metric_value=failure_rate,
        )
    )

    consec_ok = consecutive_errors < max_consecutive_errors
    checks.append(
        QualityCheckResult(
            rule_id="DQ-BAT-002",
            passed=consec_ok,
            severity="BLOCK",
            message=f"Consecutive errors {consecutive_errors} (limit {max_consecutive_errors})",
            metric_value=float(consecutive_errors),
        )
    )

    if session is not None:
        empty_titles = session.execute(
            select(func.count(Tender.id)).where(
                (Tender.title_raw.is_(None)) | (func.trim(Tender.title_raw) == "")
            )
        ).scalar_one()
        checks.append(
            QualityCheckResult(
                rule_id="DQ-CMP-002",
                passed=empty_titles == 0,
                severity="WARN",
                message=f"Tenders with empty title_raw: {empty_titles}",
                metric_value=float(empty_titles),
            )
        )

        inverted_dates = session.execute(
            select(func.count(Tender.id)).where(
                Tender.published_date_local.is_not(None),
                Tender.submission_deadline_local_date.is_not(None),
                Tender.submission_deadline_local_date < Tender.published_date_local,
            )
        ).scalar_one()
        checks.append(
            QualityCheckResult(
                rule_id="DQ-TMP-001",
                passed=inverted_dates == 0,
                severity="WARN",
                message=f"Tenders with deadline before publish date: {inverted_dates}",
                metric_value=float(inverted_dates),
            )
        )

    all_blocking_passed = all(c.passed for c in checks if c.severity == "BLOCK")
    return QualityReport(
        passed=all_blocking_passed,
        failure_rate=failure_rate,
        checks=checks,
    )
