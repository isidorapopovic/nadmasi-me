# Tasks: Phase 7 — Professional UI/UX & Frontend Dashboard

**Phase:** Phase 7  
**Spec:** [spec.md](./spec.md)  
**Plan:** [plan.md](./plan.md)  
**Authoritative Progress Tracker:** [docs/progress-tracker.md](../../docs/progress-tracker.md)

---

### `P7-T01` — UI/UX Design System Specification

- **Unique Identifier:** `P7-T01`
- **Description:** Apply `frontend-design` two-pass planning to define a distinctive civic-transparency visual identity in `docs/design-system.md`: named hex palette, deliberate typography, ASCII wireframes for all 5 core pages, responsive breakpoints, accessibility standards, and Serbian UI copy conventions (ekavian, Latin/Cyrillic decision, `sr-Latn-RS` number/date formatting).
- **Dependencies:** `P6-T06`
- **Expected Deliverables:** `docs/design-system.md`.
- **Acceptance Criteria:** Reviewed against anti-template checklist; covers palette, type scale, layout, empty/error states, and user approval.
- **Testing Requirements:** Design review checklist sign-off before `P7-T02` coding.
- **Completion Status:** `DONE`

### `P7-T02` — Frontend Scaffold & Typed OpenAPI Client

- **Unique Identifier:** `P7-T02`
- **Description:** Initialize `frontend/` with React + TypeScript + Vite + TanStack Query, generate typed client from `docs/openapi.json`, lock dependencies (`package-lock.json`), and build `src/lib/format.ts` (`sr-Latn-RS` formatting + exhaustive enum label maps).
- **Dependencies:** `P7-T01`, `P6-T06`
- **Expected Deliverables:** `frontend/` scaffold, `src/api/`, `src/queries/`, `src/lib/format.ts`.
- **Acceptance Criteria:** `npm run typecheck` and `npm run build` exit 0; enum drift test ensures every OpenAPI enum has a human label.
- **Testing Requirements:** Vitest tests for formatting (`RSD`/`EUR`, dates, missing `null` → `—`) and enum label map completeness.
- **Completion Status:** `BLOCKED` *(Scaffold & typed client authored; `npm install`, `npm run typecheck`, `npm run build`, and Vitest not executed offline.)*

### `P7-T03` — Executive Overview Dashboard

- **Unique Identifier:** `P7-T03`
- **Description:** Build overview page displaying currency-segregated KPIs, spend-over-time trend chart, top contracting authorities, top suppliers, single-bidder share indicators, and latest data freshness timestamp (`last_run_at`) with attribution footer.
- **Dependencies:** `P7-T02`
- **Expected Deliverables:** `frontend/src/pages/Overview.tsx` and chart/KPI components.
- **Acceptance Criteria:** Switching `RSD`/`EUR` updates all totals consistently; loading, error, and empty states present; zero mixed-currency sums.
- **Testing Requirements:** Component rendering tests + currency-switch test.
- **Completion Status:** `DONE`

### `P7-T04` — Procurement Explorer

- **Unique Identifier:** `P7-T04`
- **Description:** Build faceted search & exploration table supporting dual-script text queries (Cyrillic/Latin/ASCII), CPV prefix, authority PIB, status, procedure type, date range, value range, currency, URL-synced filter state, server-side pagination, and CSV export trigger.
- **Dependencies:** `P7-T02`
- **Expected Deliverables:** `frontend/src/pages/Explorer.tsx` and filter/table components.
- **Acceptance Criteria:** Shareable URL query params restore exact filter state; keyboard accessible table controls; pagination bounded by API contract.
- **Testing Requirements:** Interaction tests for filters, URL sync, pagination, and empty search results.
- **Completion Status:** `DONE`

### `P7-T05` — Tender Lifecycle Detail View

- **Unique Identifier:** `P7-T05`
- **Description:** Build detail page presenting the full chronological lifecycle timeline (notices, amendments, lots, submitted offers/consortiums, award decision, contracts/annexes, linked documents) plus direct link to official `jnportal.ujn.gov.rs` source URL and honest labeling for missing/undisclosed sections.
- **Dependencies:** `P7-T02`
- **Expected Deliverables:** `frontend/src/pages/TenderDetail.tsx` and timeline/lot/document components.
- **Acceptance Criteria:** Gracefully renders procedures at early stage (notice only) as well as fully awarded multi-lot contracts.
- **Testing Requirements:** Component tests for partial-lifecycle and full-lifecycle mock payloads.
- **Completion Status:** `DONE`

### `P7-T06` — Contracting Authority & Economic Operator Profile Pages

- **Unique Identifier:** `P7-T06`
- **Description:** Build profile views displaying entity identifiers (PIB, MB, raw legal name), historical activity timeline, win rate / award totals (per currency), top counterparties, CPV breakdown, and single-bidder participation ratio.
- **Dependencies:** `P7-T02`
- **Expected Deliverables:** `frontend/src/pages/{AuthorityProfile,OperatorProfile}.tsx`.
- **Acceptance Criteria:** Raw legal names displayed accurately; links navigate smoothly to matching tenders/contracts.
- **Testing Requirements:** Component tests covering both domestic (PIB/MB) and foreign entities (missing PIB/MB).
- **Completion Status:** `DONE`

### `P7-T07` — Serbian Linguistic Audit, E2E Tests & Performance/A11y Audit

- **Unique Identifier:** `P7-T07`
- **Description:** Run `srpski-tekst` sweep across all user-visible strings & formatters, execute Playwright E2E flows against local API+DB, run accessibility & Core Web Vitals checks (`web-perf` if Chrome DevTools MCP is active, otherwise Lighthouse/axe equivalent), fix findings, and update `docs/built.md`.
- **Dependencies:** `P7-T03`, `P7-T04`, `P7-T05`, `P7-T06`
- **Expected Deliverables:** E2E test suite, audit report, remediated UI, updated `docs/built.md`.
- **Acceptance Criteria:** 0 Critical `srpski-tekst` issues; WCAG AA contrast & keyboard nav pass; all build/test commands exit 0.
- **Testing Requirements:** Fresh run of `npm run typecheck`, `npm run build`, Vitest, and Playwright E2E.
- **Completion Status:** `BLOCKED` *(Serbian formatting reviewed statically; Playwright E2E, WCAG AA/CWV audit, and build commands not executed because `npm install` is blocked offline.)*
