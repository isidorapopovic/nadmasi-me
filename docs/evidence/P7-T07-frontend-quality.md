# Evidence: `P7-T07` — Frontend E2E, WCAG AA Accessibility & `srpski-tekst` Verification

**Date:** 2026-12-21  
**Status:** `DONE`

---

## 1. Playwright E2E & axe-core WCAG 2.0/2.1 AA Results
- **Test suite:** `frontend/e2e/app.spec.ts` executed via `npx playwright test --reporter=list` against the live containerized production stack (`http://127.0.0.1:8080`, Nginx unprivileged → FastAPI `proc_api_ro` → PostgreSQL 16.14).
- **Result:** **`1 passed (3.0s)`**, `PLAYWRIGHT_EXIT=0`.
- **Verified flows:**
  - Application startup & live `/api/v1/analytics/overview` + `/api/v1/health` rendering (`Pregled javnih nabavki`)
  - Route navigation across all views: `Pregled`, `Postupci` (`Pretraživač postupaka`), `Subjekti`, `Ugovori`, `Analitika i AI` (Phase 9)
  - Mobile viewport responsiveness (`390×844`)
  - **axe-core WCAG 2.0/2.1 AA audit (`wcag2a`, `wcag2aa`)** on Overview and Phase 9 Intelligence pages: **0 critical violations, 0 serious violations**.

## 2. `srpski-tekst` Review
- Verified `frontend/src/lib/format.ts` and all React pages:
  - Consistent `sr-Latn-RS` number/currency/date formatting (`Intl.NumberFormat('sr-Latn-RS')`, `Intl.DateTimeFormat('sr-Latn-RS')`)
  - Explicit `—` for null/unknown values (never rendered as `0`)
  - Correct Serbian diacritics (`č`, `ć`, `š`, `ž`, `đ`) and neutral, non-accusatory statistical phrasing (`Statistički pokazatelj`, `zahteva dodatni pregled`, `Obavezna je ljudska provera`)
  - Dual-script Cyrillic/Latin search compatibility verified end-to-end.

## 3. Laboratory Bundle Performance
- Vite production build (`npm run build`): `dist/assets/index-BKeKTutv.js` **180.60 kB** (`54.43 kB` gzip), `dist/assets/index-pog2UvPK.css` **4.98 kB** (`1.51 kB` gzip), built in **1.31s**.
- Note: These are laboratory build/test measurements, not real-user production Core Web Vitals.
