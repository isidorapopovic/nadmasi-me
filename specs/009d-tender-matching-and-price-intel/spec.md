# Feature Specification: 009d — Tender Matching, Historical Price & Competitor Analysis

**Spec ID:** `009d-tender-matching-and-price-intel`  
**Wave:** Wave 2  
**Status:** `SPECIFIED — AWAITING_APPROVAL`  

## 1. Objective
Deliver B2B decision-support features: (a) personalized tender matching profiles, (b) historical price analysis (estimated vs bid vs awarded vs contract ratios per CPV), and (c) competitor co-bidding & win-share analysis.

## 2. Requirements
- **FR-001:** Matching profiles combine CPV prefixes, buyer IDs, keywords, value ranges, currency, and optional semantic similarity, returning explainable match reasons (no opaque black-box scores).
- **FR-002:** Historical price analysis always segregates by `currency` and `vat_basis` (never compares VAT-included contracts directly against VAT-excluded estimates without flagging).
- **FR-003:** Competitor analysis distinguishes registered operators, bidders, consortium members (`offer_bidders`), and contracted suppliers.

## 3. Evaluation Criteria
- Explainable match reason generated for every matched tender.
- Statistical bands (median, P25/P75) verified against known fixture datasets with zero mixed-currency errors.
