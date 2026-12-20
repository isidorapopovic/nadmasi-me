# Plan: 009c — Document Q&A (RAG) & Automatic Eligibility Extraction

- **Architecture:** Reuses `009b` `pgvector` chunk index + `ai.pii_redactor` + `ai.citation_verifier` + pluggable `LLMProvider` seam (local/self-hosted model strongly preferred for ZZPL compliance; external API allowed only after redaction).
- **Zero hallucinations:** Strict Pydantic structured output + deterministic excerpt/number verifier failing closed to `"Nema dovoljno dokaza u dokumentaciji"` when unsupported.
