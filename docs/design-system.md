# UI/UX Design System & Frontend Specification — Phase 7

**Product:** Serbian Public Procurement Intelligence Platform (B2B Analyst Workspace)  
**Stack:** React 18+ · TypeScript · Vite (zero unnecessary CSS frameworks or heavy animation libs)  
**Last Updated:** 2026-12-21  

---

## 1. Aesthetic Direction (Anti-Template Choice)

Designed as a **high-density civic-procurement analytical workbench** for procurement specialists, suppliers, legal advisors, and market analysts — not a consumer SaaS landing page.

- **Palette (named hex tokens):**
  - `--bg-canvas`: `#F6F8FA` (neutral cool-paper background)
  - `--bg-surface`: `#FFFFFF` (table/panel surface, crisp `1px solid #D0D7DE` borders, no drop shadows)
  - `--ink-primary`: `#0F172A` (high-contrast reading ink, WCAG AAA on white)
  - `--ink-secondary`: `#475569` (metadata, column headers, hints)
  - `--accent-primary`: `#1D4ED8` (Adriatic steel blue — active nav, links, focus ring, primary actions)
  - `--status-open`: `#065F46` on `#ECFDF5`
  - `--status-awarded`: `#1E40AF` on `#EFF6FF`
  - `--status-cancelled`: `#991B1B` on `#FEF2F2`
  - `--status-muted`: `#475569` on `#F1F5F9`
- **Typography:** System grotesque stack (`Inter, "Segoe UI", system-ui, -apple-system, sans-serif`) for crisp Serbian Cyrillic + Latin diacritic coverage (`čćđšž`, `љњџ`). All numeric cells (money, dates, PIB, MB, CPV, counts) use `font-variant-numeric: tabular-nums`.
- **Layout:** Fixed compact left navigation sidebar (`220px`, collapses cleanly on mobile `< 768px`) + full-width scrollable workspace header & content region. Left-aligned prose (`max-width: 78ch`), right-aligned numeric table columns.
- **Motion:** Zero decorative entrance animations; instant state updates with subtle focus/hover feedback only.

---

## 2. Navigation Structure

```text
├── Pregled (Overview)          /
├── Postupci (Tender Explorer)  /tenders
│   └── Detalji postupka        /tenders/:id
├── Privredni subjekti          /companies   (Naručioci / Ponuđači tabs)
├── Ugovori (Contracts)         /contracts
└── Administracija (System)     /admin       (Bearer token protected)
```

---

## 3. Page-Level Acceptance Criteria

| Page | Live API Endpoint(s) | Acceptance Criteria |
|------|----------------------|---------------------|
| **Overview** | `/api/v1/analytics/overview`, `/tenders/active`, `/tenders/completed`, `/health` | Displays currency-segregated totals (`RSD`/`EUR` never summed together), active opportunities, upcoming deadlines, completed tenders, API health indicator, and clear empty states. |
| **Tender Explorer** | `/api/v1/tenders` | Full-text dual-script search, CPV prefix, status, currency, pub/deadline date ranges, estimated/contract value ranges, sorting (`published_date`, `deadline`, `estimated_value`, `title`, `status`), server pagination. |
| **Tender Details** | `/api/v1/tenders/{id}` + `/{notices,lots,documents,amendments,bids}` | Displays all sections honestly; distinguishes undisclosed bids (*"Nije još javno objavljeno"*) from confirmed empty arrays; preserves verbatim Serbian Cyrillic/Latin text and official source links. |
| **Companies** | `/api/v1/buyers`, `/api/v1/suppliers` | Switchable Buyer / Supplier tabs, search by name/PIB/MB, displays raw legal name, PIB, MB, city, country, registry status. |
| **Contracts** | `/api/v1/contracts` | Paginated contracts table with currency filter, value range, contract type label (`Ugovor` / `Okvirni sporazum`), signing & validity dates, explicit `—` for null values. |
| **System Administration** | `/api/v1/admin/ingestion-status`, `/api/v1/admin/data-freshness` | Requires Bearer token (held only in memory, never hardcoded/persisted in `localStorage`), shows recent ingestion runs, open failed records count, checkpoints, and last successful execution. |

---

## 4. Serbian Data Formatting Rules

- Explicit locale: **`sr-Latn-RS`** for `Intl.NumberFormat` and `Intl.DateTimeFormat`.
- Unknown (`null` / `undefined`) values **never** render as `0` — always render `—` with accessible title (`Nije objavljeno` / `Nedostupno`).
- All raw enum codes pass through explicit human-readable Serbian Latin label maps (`src/lib/format.ts`).
- Preserve raw Cyrillic/Latin legal entity names and tender titles verbatim.
