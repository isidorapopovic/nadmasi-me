# Phase 13 — Economic Operator & Contracting Authority Registry Report (`P13-T05`)

**Date:** 2026-12-21

- **Total Unique Real Companies Populated (`core.companies`):** **`166`** (up from `0` in Phase 12!)
  - **Contracting Authorities (`is_contracting_authority = TRUE`):** **`98`**
  - **Economic Operators / Winning Suppliers (`is_economic_operator = TRUE`):** **`68`**
- **Sources:** Real buyers & winners extracted from **TED Europa Search API v3 (2024 Serbia)** and **World Bank Serbia Contract Awards (2026)**.
- **Entity Resolution & Ambiguity Safety:**
  - `run_entity_resolution_scan` scanned all `166` live companies.
  - **`19` ambiguous cross-source name matches** were queued in `core.entity_resolution_candidates` (`status = 'PENDING_REVIEW'`) with explicit token-overlap evidence — **zero ambiguous entities were auto-merged**.
  - Because TED and World Bank feeds omit Serbian domestic PIB/MB tax numbers, `pib` and `mb` remain `NULL` (never fabricated).
