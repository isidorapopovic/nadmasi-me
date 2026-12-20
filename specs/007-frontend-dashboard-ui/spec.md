# Feature Specification: Phase 7 — Professional UI/UX & Frontend Dashboard

**Spec ID:** `007-frontend-dashboard-ui`  
**Phase:** Phase 7  
**Status:** `SPECIFIED — AWAITING_APPROVAL`  
**Last Updated:** 2026-12-20  

---

## 1. Objective

Deliver an intentional, accessible, civic-transparency-grade web dashboard consuming the Phase 6 FastAPI OpenAPI contract — enabling analysts, journalists, businesses, and citizens to explore Serbian public procurements, trace full tender lifecycles, profile authorities and suppliers, and inspect market concentration honestly.

## 2. Scope

### In Scope
- Intentional UI/UX design system spec (palette, typography, wireframes, responsive breakpoints, Serbian Latin ekavian conventions, WCAG AA) (`P7-T01`).
- React + TypeScript + Vite + TanStack Query frontend scaffold with typed OpenAPI client generated from `docs/openapi.json` (`P7-T02`).
- Executive Overview Dashboard (KPIs, spend over time, top authorities/suppliers, single-bid indicators with currency segregation) (`P7-T03`).
- Procurement Explorer (faceted search, CPV/status/date/value filters, Cyrillic/Latin-insensitive query UX, server pagination) (`P7-T04`).
- Tender Lifecycle Detail view (notices, lots, amendments, offers, award decision, contract, annexes, documents, raw provenance link) (`P7-T05`).
- Contracting Authority & Economic Operator profile pages (`P7-T06`).
- Linguistic audit (`srpski-tekst`), component/E2E tests, and Core Web Vitals / WCAG AA audit (`web-perf`) (`P7-T07`).

### Out of Scope (Non-Goals)
- Direct browser-to-PostgreSQL or browser-to-`jnportal` calls.
- User accounts / paid subscriptions / admin mutation console.
- Semantic AI chat/summaries (integrated in Phase 9 `P9-T06`).

## 3. Functional Requirements

| ID | Requirement | Priority | Verification Method |
|----|-------------|----------|---------------------|
| FR-001 | Consume FastAPI solely through typed OpenAPI client + shared TanStack Query cache keys. | Must | Typecheck + network check |
| FR-002 | Never display raw enum IDs, internal UUIDs as primary labels, or mixed-currency sums; always format numbers/dates with `sr-Latn-RS` locale (or approved UI locale). | Must | `srpski-tekst` + UI tests |
| FR-003 | Provide clear empty, loading, and error states on every data-fetching view. | Must | Component tests |
| FR-004 | Surface official source attribution & `last_seen_at_utc` freshness indicator honestly; label missing fields explicitly as undisclosed/missing, never `0`. | Must | Visual + E2E check |
| FR-005 | Responsive layout down to mobile, keyboard navigation, visible focus rings, WCAG AA contrast (`>= 4.5:1`). | Must | A11y audit |

## 4. Open Question

- Confirm default UI language before `P7-T01`: Serbian Latin (ekavian) default vs bilingual Serbian Latin + English toggle.

## 5. Acceptance Criteria

- [ ] `srpski-tekst` audit reports zero Critical findings.
- [ ] Typecheck, production build, component/E2E tests, and accessibility checks pass.
- [ ] All 7 tasks (`P7-T01`–`P7-T07`) marked `DONE`.
