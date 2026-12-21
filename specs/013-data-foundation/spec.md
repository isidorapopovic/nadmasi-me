# Feature Specification: Phase 13 — Data Foundation, Database Safety & Real Procurement Corpus

**Spec ID:** `013-data-foundation`  
**Phase:** Phase 13  
**Status:** `IN_PROGRESS`  
**Last Updated:** 2026-12-21  

## 1. Objective
Resolve every real data, database-isolation, document-corpus, search-index, and technical-debt deficiency identified in the Phase 12 independent audit:
- Structural test DB isolation (`docker-compose.test.yml` on port `5439`, ephemeral tmpfs, dedicated test credentials that cannot connect to `procurement_intel` on `5432`).
- Recent-first 2024–2026 TED Europa Serbia backfill + World Bank Serbia enrichment populating real `tenders`, `tender_notices`, `companies` (buyers & suppliers), `tender_awards`, `tender_documents`, and `document_chunks`.
- Real legally accessible procurement document corpus (target ≥100 real official TED XML/PDF/HTML documents), OCR confidence/review-queue architecture, populated hybrid search index, and complete ground-truth evaluation readiness (keeping `P9-T05`/`P9C-T03` blocked until human experts verify answers/citations).
- Functional Ruff technical debt remediation and full isolated PostgreSQL 16 verification.
