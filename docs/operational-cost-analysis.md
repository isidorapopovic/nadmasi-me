# Phase 12 — Operational Cost Analysis (`P12-T08`)

**Date:** 2026-12-21  
**Pricing Assumptions:** Standard EU cloud VPS / managed Postgres (Hetzner / DigitalOcean / AWS eu-central-1) + optional external LLM API pricing if generative synthesis is enabled later.

| Cost Component | Current Architecture (Pilot / MVP — Extractive AI) | Scaled SaaS (100 Paying Companies, Optional LLM) |
|----------------|----------------------------------------------------|--------------------------------------------------|
| **Compute (Backend + Nginx Frontend)** | 1× 2 vCPU / 4 GB RAM VPS: **~$12–$20 / mo** | 2× 4 vCPU / 8 GB RAM + LB: **~$80–$120 / mo** |
| **PostgreSQL 16 Storage & Backups** | Included on VPS or Managed PG (20 GB): **~$15–$30 / mo** | Managed PG16 (100 GB + PITR): **~$60–$100 / mo** |
| **Object Storage (Raw Archives & Uploads)** | Local disk / S3-compatible (50 GB): **~$1–$5 / mo** | S3/R2 (500 GB): **~$10 / mo** |
| **AI / LLM Inference Cost** | **$0.00 / document** (CPU-only deterministic extraction & trigram embeddings) | Optional LLM synthesis (~10k input + 1k output tokens @ ~$0.50–$2.00 / 1M tokens): **~$0.006–$0.025 / document** (~$60–$250 / mo for 10,000 docs) |
| **Estimated Monthly Total** | **~$28–$55 / month** | **~$210–$480 / month** |

### Unit Economics Takeaway
Because the current document-based MVP uses deterministic CPU extraction (`43 ms` p50, `$0.00` LLM cost), gross margin per pilot customer is >90% even at entry-level B2B pricing (€29–€99/month).
