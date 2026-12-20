# Plan: 009b — Hybrid Search & Amendment Notifications

- **Stage 1 (No ML):** Amendment alert diff generator reading `core.tender_versions` + PostgreSQL `TSVECTOR` GIN index migration.
- **Stage 2 (pgvector):** Add `pgvector` extension + `core.document_chunks` inside existing PostgreSQL 16 (no Pinecone/Qdrant).
- **Provider Seam:** `EmbeddingProvider` supporting local multilingual models (e.g. `intfloat/multilingual-e5-base`) for strict ZZPL privacy.
