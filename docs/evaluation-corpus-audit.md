# Phase 15 (`P15-T02`) — Evaluation Corpus Audit

**Audited Source:** `data/eval/phase11_real_candidate_questions.json` (`100` candidates) against live `procurement_intel` (`135` stored real documents)  
**Governed Output:** `data/eval/phase15_dataset_v1.json` (`dataset_version: phase15-v1.0.0`)

## 1. Audit Results

| Metric | Measured Value |
|---|---|
| Raw candidate questions inspected | **100** |
| Retained valid governed records | **100** (`0` duplicates, `0` orphan document references) |
| Human-verified / approved records | **0** (`100%` `UNVERIFIED`, `annotation_origin: AUTO_CANDIDATE`) |
| Language distribution | `sr`: **80**, `en`: **20** |
| Script distribution | `latin`: **70**, `cyrillic`: **30** |
| Difficulty distribution | `easy`: **50**, `medium`: **30**, `hard`: **20** |
| Answerability distribution | `ANSWERABLE`: **90**, `UNANSWERABLE`: **10** |

## 2. Coverage Across 18 Expanded Evaluation Categories (`P15-T06`)

- **Populated (7 categories):** `award_criteria` (41), `required_documentation` (11), `technical_capacity` (10), `submission_deadlines` (10), `amendment_interpretation` (10), `unanswerable_questions` (10), `citation_correctness` (8).
- **Honest Corpus Gaps (11 categories with 0 examples):** `legal_eligibility`, `financial_requirements`, `professional_experience`, `certifications`, `personnel_requirements`, `equipment_requirements`, `contract_guarantees`, `numerical_thresholds`, `serbian_script_consistency`, `contradictory_evidence`, `multi_document_reasoning`.
- **Root Cause:** The live 135-document corpus consists of international TED Europa XML & World Bank HTML notices rather than full Serbian domestic `Konkursna dokumentacija` specification packets (`jnportal.ujn.gov.rs/robots.txt`). Per Phase 15 rules, unsupported synthetic examples were NOT fabricated to fill these gaps.
