# Phase 12 — SaaS Readiness Gap Analysis (`P12-T09`)

**Date:** 2026-12-21

| SaaS Capability | Current State | Priority | Incremental Implementation Approach (No Platform Rewrite) |
|-----------------|---------------|----------|-----------------------------------------------------------|
| **Company Accounts & Multi-User Auth** | **MISSING** | **P0** | Add `core.organizations` & `core.users` tables + JWT/OIDC auth middleware (or Supabase/Auth0/Keycloak) without rewriting analytics services. |
| **Organization-Level RBAC** | **MISSING** | **P0** | Roles: `OWNER`, `ADMIN`, `ANALYST`, `VIEWER`; enforce `org_id` dependency on all `/api/v1/commercial/*` & watchlist routes. |
| **Private Tenant Document Storage** | **MISSING** | **P0** | Add `org_id` FK + PostgreSQL Row-Level Security (RLS) on uploaded tender bundles & saved assessments; isolate S3/disk prefixes per `org_id`. |
| **Customer Onboarding & Saved Profiles** | **PARTIAL** | **P1** | Persist `CompanyAssessmentProfile` & `CompanyMatchProfile` per organization instead of per-session form state. |
| **Usage Metering & Quotas** | **MISSING** | **P1** | Add `meta.usage_events` (`org_id`, `action`, `doc_pages`, `created_at_utc`) + monthly quota check middleware. |
| **Subscription & Billing** | **MISSING** | **P1** | Stripe Checkout / Billing Portal webhooks updating `core.organizations.plan_tier`. |
| **Customer Feedback Loop** | **MISSING** | **P2** | Thumbs-up/down + correction modal on extracted requirements feeding `AnnotationStore`. |
| **Data Retention & Account Deletion (ZZPL)** | **MISSING** | **P1** | Scheduled retention purge job + `DELETE /api/v1/org/account` cascading private uploads & PII. |
