# Phase 15B (`P15B-T12`, `P15B-T13`) — Human Review Workqueue (First 30 `dev` Questions) & Coverage Gaps

**Workqueue Artifact:** `data/eval/phase15b_dev30_workqueue.json`  
**Review Interface:** `frontend/src/pages/EvaluationPage.tsx` (`POST /api/v1/eval/annotations/{id}/decision`)

## 1. Reviewer Progress Dashboard

| Metric | Count |
|---|---|
| Total `dev` workqueue items prepared | **30** |
| Items with actual source document, candidate answer, quotation, locator & chunk IDs | **30 / 30** |
| Human-approved (`APPROVED`) | **0** (`0.0%`) |
| Rejected / Unanswerable / Ambiguous / Expert-Escalated | **0** |
| Pending explicit individual human review (`UNVERIFIED`) | **30** (`100.0%`) |

> No reviewer actions have been simulated or auto-approved. Every item remains `annotation_origin: "AUTO_CANDIDATE"` and `human_review_status: "UNVERIFIED"`.

## 2. Missing Evaluation Categories & Required Real Document Types (`P15B-T13`)

The `11` categories currently unsupported by the `135`-document international notice corpus (`TED XML` + `World Bank HTML`) require:
- **Domestic Serbian `Konkursna dokumentacija` (PDF/DOCX):** `legal_eligibility` (Član 111), `financial_requirements` (godišnji prihod / bilans), `certifications` (ISO 9001/14001/27001), `personnel_requirements` (IKS licence), `equipment_requirements`, `contract_guarantees` (bankarska garancija za ozbiljnost i dobro izvršenje), `numerical_thresholds`.
- **Multi-document tender packets & formal amendments:** `contradictory_evidence`, `multi_document_reasoning`, `serbian_script_consistency` (paired Latin/Cyrillic versions).
- **Authorized scanned tender PDFs:** Real OCR CER/WER evaluation (`P15-T15`).
