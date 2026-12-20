# Phase 4 Research — Procurement Lifecycle Enrichment Sources

**Date:** 2026-12-21  
**Compliance Basis:** Verified `jnportal.ujn.gov.rs/robots.txt` (`HTTP 200`, `user-agent: * / Allow: /$ / Disallow: /`). No disallowed subpaths were scraped.

---

## 1. Official Public Source Matrix (7 Enrichment Categories)

| Source Category | Expected Official Portal Section | Automated Access Status | Linking Strategy to Tender / Lot |
|-----------------|----------------------------------|-------------------------|----------------------------------|
| **Bid opening minutes** (*Zapisnik o otvaranju ponuda*) | `jnportal.ujn.gov.rs/tender-eo/{id}` | **BLOCKED (`robots.txt Disallow: /`)** — ingest via `LocalExportAdapter` | Link by `(source_system, tender_natural_id)` + optional `lot_number` / `lot_natural_id` |
| **Contract award decisions** (*Odluke o dodeli ugovora*) | `jnportal.ujn.gov.rs/odluke-o-dodeli-ugovora` | **BLOCKED (`robots.txt Disallow: /`)** — ingest via `LocalExportAdapter` | Link by `tender_natural_id` + `lot_natural_id` + `winning_bid_natural_id` |
| **Contract award notices** (*Oglasi o dodeli ugovora*) | `jnportal.ujn.gov.rs/oglasi-svi` / `data.gov.rs` (2013–2020 legacy only) | `data.gov.rs` **`sodl` authorized** (ends at 2020); `jnportal` **BLOCKED** | Link via `tender_notices` (`notice_type_code = 'AWARD_NOTICE'`) |
| **Contract register records** (*Registar ugovora*) | `jnportal.ujn.gov.rs/contracts` | **BLOCKED (`robots.txt Disallow: /`)** — ingest via `LocalExportAdapter` | Link via `award_id` → `tender_id` (+ `lot_id`, `supplier_company_id`) |
| **Framework agreements** (*Okvirni sporazumi*) | `jnportal.ujn.gov.rs/contracts` | **BLOCKED (`robots.txt Disallow: /`)** — ingest via `LocalExportAdapter` | `core.contracts.contract_type = 'FRAMEWORK_AGREEMENT'` + `tender.is_framework_agreement` |
| **Procurement cancellations** (*Odluke o obustavi*) | `jnportal.ujn.gov.rs/odluke-o-dodeli-ugovora` | **BLOCKED (`robots.txt Disallow: /`)** — ingest via `LocalExportAdapter` | `core.tender_awards.decision_type = 'CANCEL'` (preserves `tender_id` & `lot_id`) |
| **Registered economic operators** (*Registar ponuđača*) | `jnportal.ujn.gov.rs/economic-operators-registry` | **BLOCKED (`robots.txt Disallow: /`)** — ingest via `LocalExportAdapter` | Resolved via validated domestic **9-digit PIB** or **8-digit MB** (never name alone) |

---

## 2. Key Modeling Decisions Verified

1. **Company Role Distinction:** One `core.companies` record can be:
   - Registered supplier (`is_economic_operator = True`, `registry_status` set)
   - Actual bidder (referenced by `core.tender_bids.bidder_company_id` or `core.offer_bidders.company_id`)
   - Awarded supplier (referenced by `core.tender_awards.winning_company_id`)
   - Contracted supplier (referenced by `core.contracts.supplier_company_id`)
2. **Never Assume Active Tender = Zero Bids:** `bid_visibility_state()` explicitly returns `'NOT_YET_PUBLIC'` when an active/open tender has no disclosed bids, reserving `'CONFIRMED_ZERO_BIDS'` strictly for finalized/closed tenders where `total_offers_count == 0` is explicitly confirmed by the source.
3. **Never Merge Identical Names Blindly:** Two legal entities sharing the exact same `legal_name_raw` with different validated PIBs/MBs remain **separate** `core.companies` rows.
4. **Field-Level Provenance:** `core.field_provenance` stores source system, source URL, raw artifact ID, extraction method, and UTC capture time for individual prices (`estimated_value`, `bid_value`, `awarded_value`, `final_contract_value`), bidder identity, and award decisions.
