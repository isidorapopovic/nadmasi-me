# Serbian Public Procurement Intelligence Platform

A modular, auditable, open-data-first platform to collect, normalize, store, analyze, and expose the Serbian public procurement lifecycle — from notices, procedures, and lots through amendments, documents, bidders, offers, award decisions, and awarded contracts.

> **Current Status:** Phases 1–8 implemented (**46 / 64** tasks `DONE`, **12** `BLOCKED` on live `jnportal.ujn.gov.rs` authorization or local Docker/offline `npm` runtime checks, **6** Phase 9 tasks `NOT_STARTED` / awaiting approval). See [docs/progress-tracker.md](docs/progress-tracker.md) and [docs/handoff.md](docs/handoff.md) for authoritative status.

---

## Technology Stack

- **Backend & Pipeline:** Python 3.12+ (tested on 3.13.3), SQLAlchemy 2.0, Alembic, Pydantic v2, FastAPI, Uvicorn, Requests, HTTPX, Pandas, Click, Pytest
- **Database:** PostgreSQL 16+ (4 schemas: `meta`, `stg`, `core`, `mart`; least-privilege roles: `proc_migrator`, `proc_ingestor`, `proc_api_ro`), with SQLite translation for isolated local unit/integration tests
- **Document Processing:** `pypdf`, `pypdfium2`, `openpyxl`, `defusedxml` (DOCX/XML safety), optional OCR fallback (`pytesseract` + `pdf2image` when installed)
- **Frontend:** React, TypeScript, Vite, TanStack Query (`sr-Latn-RS` locale formatting, `—` for unknown values)
- **Infrastructure & CI:** Docker & Docker Compose, Nginx, GitHub Actions, structured JSON logging with secret redaction, freshness monitoring & backup/restore scripts

*Deferred in MVP (not used): Kafka, Spark, Kubernetes, Redis, Airflow, microservices.*

---

## System Architecture

Modular monolith following layered batch ELT with strict separation between **Extract → Raw Archive → Validate → Transform → Load → Serve**:

```text
Authorized Sources (data.gov.rs sodl / LocalExportAdapter CSV·XLSX·JSON)
        │
        ▼
LocalRawArtifactStore (immutable SHA-256 JSON/CSV archive)
        │
        ▼
Extraction & Pydantic v2 Validation ──► meta.failed_ingestion_records
        │
        ▼
Incremental Batch Orchestrator (watermarks, locks, retry, DQ circuit breaker)
        │
        ▼
PostgreSQL 16 (meta · stg · core · mart) + Document Processing Pipeline
        │
        ▼
FastAPI Read-Only Backend (/api/v1/*, Bearer-protected admin routes)
        │
        ▼
React + TypeScript + Vite Dashboard (6 B2B views)
```

See [docs/architecture.md](docs/architecture.md), [docs/data-model.md](docs/data-model.md), and [docs/adr/](docs/adr/).

---

## Procurement Data Sources & Access Status

| Source | Type | Verified Status |
|---|---|---|
| `data.gov.rs` (`uprava-za-javne-nabavke`) | Official Open Data API (`sodl`) | **Verified live (2026-12-20):** 2 codebook CSVs captured (`kategorija-ujn-2015.csv`, `vrstapostupka-ujn-2015.csv`); legacy tender dataset covers **2013–2020 only**. |
| `jnportal.ujn.gov.rs` (all 7 routes) | Official Portal | **Automated scraping BLOCKED:** `robots.txt` returns `Disallow: /`. Do **not** scrape without formal authorization. |
| Authorized local exports | CSV / XLSX / JSON via `LocalExportAdapter` | **Implemented & unit-tested** (awaiting authorized 2026 UJN/eJN exports). |
| Synthetic test bundle | `tests/fixtures/synthetic/` | **Explicitly labeled `_fixture_type: "SYNTHETIC"`** for isolated pipeline tests only. |

---

## Project Structure

```text
.
├── .github/workflows/ci.yml      # GitHub Actions CI pipeline
├── .specify/                     # Spec Kit constitution & templates
├── alembic/                      # Migrations 0001–0003
├── deploy/
│   ├── backup/                   # PostgreSQL backup & restore-verify scripts
│   └── scheduler/                # Linux cron & Windows Task Scheduler templates
├── docker/                       # Backend/Frontend Dockerfiles, Nginx, PG roles
├── docs/                         # Architecture, ADRs, OpenAPI, runbooks, tracker
├── frontend/                     # React + TypeScript + Vite dashboard
├── specs/                        # Phase 1–9 Spec Kit specs, plans & tasks
├── src/procurement_intel/
│   ├── analytics/                # Currency-segregated analytical queries
│   ├── api/                      # FastAPI routes, schemas, security, app factory
│   ├── cli/                      # CLI: health, db-check, migrate, ingest-daily, ...
│   ├── config/                   # Typed environment settings
│   ├── db/                       # SQLAlchemy 2.0 base, session & models
│   ├── documents/                # Safety checks, format adapters & extractors
│   ├── enrichment/               # Serbian PIB/MB validators & provenance loader
│   ├── extraction/               # Listing, tender, notice, lot & doc extractors
│   ├── ingestion/                # Watermarks, locks, retries & orchestrator
│   ├── logging/                  # Secret-redacting JSON logging
│   ├── pipeline/                 # Transactional bundle loader
│   ├── quality/                  # Automated DQ checks
│   ├── repositories/             # Data access abstractions
│   ├── sources/                  # Polite HTTP client, data.gov.rs & export adapters
│   ├── storage/                  # Immutable SHA-256 local raw artifact store
│   └── validation/               # Pydantic v2 staging schemas
└── tests/                        # Unit, integration, API & captured/synthetic fixtures
```

---

## Installation & Configuration

```bash
# 1. Create virtual environment and install project
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -e ".[dev]"

# 2. Configure environment variables (placeholders only — never commit .env)
cp .env.example .env
```

Key settings in `.env`: `DATABASE_URL`, `DATABASE_MIGRATOR_URL`, `DATABASE_READONLY_URL`, `RAW_STORE_PATH`, `SYSTEM_TIMEZONE=UTC`, `BUSINESS_TIMEZONE=Europe/Belgrade`, `ADMIN_API_TOKEN`.

---

## Database Setup & Migrations

```bash
# Start local PostgreSQL 16 (requires Docker Desktop)
docker compose up -d postgres

# Apply all migrations (0001 -> 0003)
procurement-intel migrate

# Verify connectivity & health
procurement-intel db-check
procurement-intel health
```

---

## Ingestion & Scheduling

```bash
# Manual incremental daily batch
procurement-intel ingest-daily

# Recover stale RUNNING ingestion jobs after unexpected termination
procurement-intel recover-runs

# Replay failed records from quarantine
procurement-intel replay-failed
```

Daily schedule templates (default **07:00 Europe/Belgrade**):
- Linux cron: [deploy/scheduler/linux-cron.example](deploy/scheduler/linux-cron.example)
- Windows Task Scheduler: [deploy/scheduler/windows-register-daily-task.ps1](deploy/scheduler/windows-register-daily-task.ps1)

---

## Running Backend & Frontend

```bash
# Backend API (read-only DB role recommended)
uvicorn procurement_intel.api.app:create_app --factory --host 127.0.0.1 --port 8000

# Frontend dashboard (requires Node.js 20+ and npm registry access)
cd frontend
npm install
npm run dev
```

OpenAPI specification is exported at [docs/openapi.json](docs/openapi.json).

---

## Testing

```bash
# Full backend unit, integration & API test suite (uses isolated SQLite when PG16 env unset)
python -m pytest -v

# Live PostgreSQL 16 RBAC test (requires running PG16 & TEST_POSTGRES_RO_URL)
pytest tests/integration/test_postgres_roles.py
```

Latest verified run: **`60 passed, 1 skipped, 0 failed, 0 warnings`** (`test_postgres_roles.py` skipped when Docker Desktop is stopped).

---

## Known Limitations & Roadmap

- **Source authorization:** `jnportal.ujn.gov.rs/robots.txt` disallows automated crawling; live 2026 tenders/awards/contracts require authorized exports via `LocalExportAdapter`.
- **Pending runtime checks:** Live PG16 role tests, `docker-compose.prod.yml` smoke test, `restore-verify.sh` drill, `frontend` `npm run typecheck && npm run build`, Playwright E2E, `pip-audit`, and `npm audit`.
- **Technical debt:** `backfill` / `reprocess-raw` CLI commands, PostgreSQL `mart.mv_*` materialized views, and in-app FastAPI rate limiting (`slowapi`).
- **Roadmap:** Phase 9 (`specs/009*`) — Bronze/Silver/Gold evolution, analytical marts, hybrid FTS + vector search, and citation-grounded AI features — is **specified only** and awaiting approval.

---

## Governance & Key Docs

- [Constitution](.specify/memory/constitution.md) · [Glossary](GLOSSARY.md) · [Progress Tracker](docs/progress-tracker.md) · [Handoff](docs/handoff.md)
- [Operations Runbook](docs/runbooks/operations-and-deployment.md) · [Phase 8 Readiness Report](docs/phase8-readiness-report.md)
- [Security Requirements](docs/security-requirements.md) · [Data Quality Rules](docs/data-quality-rules.md) · [Testing Strategy](docs/testing-strategy.md)
