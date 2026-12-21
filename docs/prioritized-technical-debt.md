# Phase 12 — Prioritized Technical Debt Register

**Date:** 2026-12-21

| Priority | Item | Location | Impact |
|----------|------|----------|--------|
| **P0** | Populate human ground-truth answers, quotations & page numbers for ≥50–100 real Serbian tender PDFs (`P9-T05` / `P9C-T03`) | `data/eval/phase11_real_candidate_questions.json` | Required before claiming verified AI accuracy |
| **P0** | Multi-tenant Auth, Org RBAC & Tenant Document Isolation | `src/procurement_intel/api/` | Required before external self-serve SaaS onboarding |
| **P1** | Multi-file tender bundle upload + numeric financial threshold parser + Tesseract OCR (`srp`, `srp-latn`) in Docker image | `src/procurement_intel/commercial/`, `docker/Dockerfile.backend` | High commercial impact for real Serbian tender packets |
| **P1** | Default TED Europa backfill sort/date filter (`date_from=2025-01-01`) + full TED detail/XML enrichment (buyers, awards, values) | `src/procurement_intel/sources/ted_eu.py` | Populates `companies`, `awards`, `contracts`, and 2025–2026 TED notices |
| **P1** | Pin Python lockfile (`uv.lock`) & upgrade Frontend `vite` (resolve dev-only `esbuild` GHSA-67mh-4wv8-2f99) | `pyproject.toml`, `frontend/package.json` | Supply-chain hygiene |
| **P2** | Resolve 228 Ruff lint warnings (`E501`, `B008`, `F401`, `I001`) | `src/`, `tests/` | Clean CI lint gate without `|| true` |
| **P2** | Dedicated internal admin DB role or read-only `mart` operational view for `/api/v1/admin/data-freshness` on `docker-compose.prod.yml` | `docker/postgres/init-roles.sh`, `docker-compose.prod.yml` | Allows admin freshness panel on prod Compose while keeping `proc_api_ro` locked out of `meta.*` |
