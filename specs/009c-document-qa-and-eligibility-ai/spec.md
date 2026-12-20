# Feature Specification: 009c — Document Q&A (RAG) & Automatic Eligibility Extraction

**Spec ID:** `009c-document-qa-and-eligibility-ai`  
**Wave:** Wave 3 (Requires Live Document Corpus + PII/Grounding Gate)  
**Status:** `SPECIFIED — AWAITING_APPROVAL`  

## 1. Objective
Upgrade Phase 5 deterministic document parsing with citation-grounded question answering and structured eligibility requirement extraction — **strictly refusing** unsupported prices, bidder identities, or eligibility claims.

## 2. Hard Traceability & Safety Requirements
- **FR-001:** Every answer or extracted eligibility clause **must** reference `(document_id, page_number | sheet_name, source_url, quoted_excerpt)`.
- **FR-002:** Mandatory post-generation grounding verifier: drop or flag any sentence/value whose cited chunk ID or numeric value cannot be verified verbatim in retrieved source text.
- **FR-003:** Run Serbian PII redaction (JMBG 13-digit IDs, personal emails, phone numbers) before any external LLM API call.
- **FR-004:** Wrap retrieved document text in explicit untrusted-data delimiters to neutralize prompt injection; zero tool/SQL execution allowed from LLM outputs.

## 3. Evaluation Requirements
- Precision/Recall vs human-labeled Serbian tender PDFs (eligibility, certificates, deadlines, guarantees).
- `100%` valid citation resolution (zero hallucinated chunk/page IDs).
- `srpski-tekst` quality audit on generated Serbian answers.
