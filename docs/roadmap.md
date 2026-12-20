# Project Roadmap — 9-Phase Delivery Plan

**Governance:** Spec Kit (`Specify → Clarify → Plan → Tasks → Implement → Validate`)  
**MVP Boundary:** Phases 1–3 deliver a complete, reliable, daily-incremental Core Data Platform. Phases 4–9 layer enrichment, documents, API, UI, production hardening, and AI analytics incrementally.

---

## 1. Phase Dependency Graph

```mermaid
flowchart TD
    P0["Phase 0: Architecture & Spec Kit Governance\n(CURRENT — Awaiting Approval)"]
    P1["Phase 1: Data Foundation & PostgreSQL Infra\n(8 tasks)"]
    P2["Phase 2: Official Source Investigation & Extraction\n(8 tasks)"]
    P3["Phase 3: Incremental Ingestion, Scheduling & Lifecycle\n(7 tasks) — CORE MVP COMPLETE"]
    P4["Phase 4: Bidder, Offer, Award & Contract Enrichment\n(7 tasks)"]
    P5["Phase 5: Document Collection & Processing\n(7 tasks)"]
    P6["Phase 6: FastAPI Backend & Analytical Queries\n(7 tasks)"]
    P7["Phase 7: Professional UI/UX & Dashboard\n(7 tasks)"]
    P8["Phase 8: Testing, Docker, CI/CD & Monitoring\n(7 tasks)"]
    P9["Phase 9: Advanced Analytics, Semantic Search & AI\n(6 tasks)"]

    P0 --> P1 --> P2 --> P3
    P3 --> P4
    P3 --> P5
    P4 --> P6
    P5 -. optional full-text .-> P6
    P6 --> P7
    P6 --> P8
    P7 --> P8
    P5 --> P9
    P6 --> P9
```

---

## 2. Phase Overview Table

| Phase | Spec Directory | Tasks | Core Outcome | Key Exit Gate |
|-------|----------------|-------|--------------|---------------|
| **P0** | Root / `.specify/` / `docs/` / `specs/` | Governance | Architecture, Skill Selection, Constitution, 9 Phase Specs | Explicit User Approval |
| **P1** | `specs/001-data-foundation/` | `P1-T01`–`P1-T08` (8) | Python project, PostgreSQL 16 Docker, Alembic baseline, `RawArtifactStore`, CLI, Pytest harness | Migrations round-trip; `proc_api_ro` read-only verified; Phase 1 tests green |
| **P2** | `specs/002-source-investigation-extraction/` | `P2-T01`–`P2-T08` (8) | Verified legal/ToS report, real `data.gov.rs` + `jnportal` recon, real schemas frozen, extractors & staging→core loader | Bounded live smoke test succeeds; captured fixtures pass; zero invented selectors |
| **P3** | `specs/003-incremental-ingestion-lifecycle/` | `P3-T01`–`P3-T07` (7) | Watermarks, SHA-256 dedup, lifecycle history, quarantine replay, DQ circuit breaker, OS daily batch scheduler | Double-run idempotency + failure-rollback tests pass (**MVP Milestone**) |
| **P4** | `specs/004-bidder-offer-award-contract-enrichment/` | `P4-T01`–`P4-T07` (7) | Economic operators, offers/consortiums, award decisions, contracts/annexes, PIB/MB reconciliation | Reconciliation & financial DQ checks green on verified samples |
| **P5** | `specs/005-document-collection-processing/` | `P5-T01`–`P5-T07` (7) | Safe document downloader, PDF/DOCX/XLSX parsers, optional OCR, PostgreSQL `tsvector` FTS | Magic-byte/path-traversal tests + Serbian Cyrillic/Latin extraction verified |
| **P6** | `specs/006-fastapi-backend-analytics/` | `P6-T01`–`P6-T07` (7) | `mart` materialized views, read-only FastAPI backend, OpenAPI schema, exports, rate limits | API contract tests + `api-recon` + `python-api-auditor` + `runtime-audit` clean |
| **P7** | `specs/007-frontend-dashboard-ui/` | `P7-T01`–`P7-T07` (7) | Designed React/TS dashboard, explorer, tender timeline, authority/operator profiles | `srpski-tekst` clean + E2E tests + WCAG AA & Core Web Vitals checked |
| **P8** | `specs/008-testing-docker-cicd-monitoring/` | `P8-T01`–`P8-T07` (7) | Multi-stage Docker, GitHub Actions CI, monitoring/alerts, backup/restore, runbooks, deploy checklist | Full CI green + restore drill verified + `docs/built.md` updated |
| **P9** | `specs/009-advanced-analytics-semantic-ai/` | `P9-T01`–`P9-T06` (6) | Explainable integrity indicators, `pgvector` hybrid search, cited AI summaries + PII guard | Evaluation benchmark passed + citation faithfulness & `srpski-tekst` verified |

**Total Tracked Tasks (Phases 1–9):** **64 tasks** (`P1`–`P9`), tracked authoritatively in [docs/progress-tracker.md](./progress-tracker.md).

---

## 3. Recommended Execution Order & Parallelization Opportunities

1. **Strictly Sequential Core (MVP Path):** `P1 → P2 → P3`. Do **not** start Phase 4 or 6 before `P2-T02` confirms real official payload fields.
2. **After P3 (MVP Complete):**
   - `P4` (Awards, Contracts, Bidders) is highest analytical value — prioritize immediately after `P3`.
   - `P5` (Document Collection & OCR) can begin after `P3` once disk quota is confirmed; if resources are constrained, sequence `P4 → P6 → P7` first and run `P5` in parallel or right after `P6`.
3. **Productionizing:** `P8` wraps whichever phases are deployed (can run lightweight CI starting in `P1` if desired, full Docker/CI/CD/Monitoring gate in `P8`).
4. **AI Layer Last:** `P9` depends on high-quality structured data (`P4`, `P6`) and extracted document text (`P5`). Do not build RAG on incomplete or dirty data.
