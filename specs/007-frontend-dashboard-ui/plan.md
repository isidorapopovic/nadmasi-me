# Implementation Plan: Phase 7 — Professional UI/UX & Frontend Dashboard

**Plan ID:** `007-frontend-dashboard-ui`  
**Spec:** [spec.md](./spec.md)  
**Tasks:** [tasks.md](./tasks.md)  
**Status:** `AWAITING_APPROVAL`  

---

## 1. Goal

Build a distinctive, high-clarity React/TypeScript procurement intelligence web dashboard backed strictly by the Phase 6 OpenAPI contract and verified for Serbian linguistic quality, accessibility, and performance.

## 2. Architecture & Seams

- `frontend/src/api/`: auto-generated TypeScript types/client from `docs/openapi.json` (single source of truth).
- `frontend/src/queries/`: centralized TanStack Query hooks (`useProcurements`, `useProcurementDetail`, `useAnalyticsOverview`, etc.) preventing stale/duplicate fetches.
- `frontend/src/lib/format.ts`: explicit `Intl.NumberFormat('sr-Latn-RS')`, currency formatter, `sr-Latn` collation, and enum label map (with drift test against OpenAPI enums).
- `frontend/src/pages/{Overview,Explorer,TenderDetail,AuthorityProfile,OperatorProfile}.tsx`.

## 3. Tech Stack & Skills Applied

- **Stack:** React, TypeScript, Vite, TanStack Query, accessible charting library (selected in `P7-T01`), Vitest/Playwright E2E.
- **Skills:** `frontend-design`, `srpski-tekst`, `web-perf` (if Chrome DevTools MCP is configured), `testing-strategy`, `verification-before-completion`.

## 4. Constitution Check Gate

All 11 pillars: **PASS**. Preserves source attribution (§11), honest missing values (§2), zero hardcoded secrets (§8), Serbian text standards (§2).

## 5. Target File Structure

```text
docs/design-system.md
frontend/
├── package.json
├── package-lock.json
├── vite.config.ts
├── src/
│   ├── api/           # OpenAPI-generated typed client
│   ├── queries/       # Shared TanStack Query hooks
│   ├── lib/           # sr-Latn-RS formatting, label maps
│   ├── components/    # Accessible tables, filters, charts, timeline, badges
│   ├── pages/         # Overview, Explorer, TenderDetail, Authority, Operator
│   └── styles/        # Design tokens & global styles
└── tests/             # Unit + Playwright E2E
```

## 6. Review Focus (Top 5 Failure Modes)

1. **Raw internal enum codes leaking into UI** (e.g., `VAT_EXCLUDED`, `SINGLE_BID`): Caught by label-map drift test + `srpski-tekst`.
2. **Mixed-script / wrong-locale sorting** (`'sr'` sorts Cyrillic differently from `'sr-Latn'`): Explicit `'sr-Latn'` & `'sr-Latn-RS'` locale everywhere.
3. **Mixing RSD and EUR totals on one chart axis:** Currency switcher / explicit per-currency series enforced.
4. **Slow table rendering on wide procurement descriptions:** Server-side pagination + truncation with accessible full-title tooltips.
5. **Generic SaaS card-kit aesthetic:** Mitigated via mandatory two-pass `frontend-design` token plan reviewed in `P7-T01` before coding.

## 7. Verification Strategy

`npm run typecheck`, `npm run build`, Vitest + Playwright E2E, `srpski-tekst` sweep, and Core Web Vitals / a11y audit.
