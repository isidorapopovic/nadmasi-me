# Phase 14 (`P14-T05`) — Procurement-Aware Semantic Chunking Methodology

**Implementation:** `chunk_layout_elements(...)` in `src/procurement_intel/documents/bundles.py`

## 1. Design Principles

- Splits strictly on `HEADING` boundaries first, and secondarily on configurable `max_chars` (default `750`), preventing requirements and table rows from being severed mid-clause across unrelated headings.
- Every `SemanticChunk` stores: `chunk_id` (deterministic `{document_id}:v{version}:c{idx}:{sha[:8]}`), `document_id`, `document_version`, `procedure_id`, `document_category`, `section_heading`, `structural_locator`, `page_number`, `text_raw`, `text_normalized`, `content_sha256`, and `language_code`.

## 2. Live Corpus Comparison (135 Real Stored Documents)

Measured via `python scripts/benchmark_phase14.py` (`docs/evidence/P14-benchmark-results.json`):

| Strategy | Documents | Total Chunks | Avg Chars / Chunk | Total Runtime |
|---|---|---|---|---|
| Phase 13 Fixed Chunking (`core.document_chunks`) | 135 | **576** | `549.1` | pre-indexed |
| Phase 14 Structure-Aware Semantic Chunking | 135 | **560** | `564.4` | `76.07 ms` |

Structure-aware chunking reduced fragmentation by `16` chunks (`-2.8%`) while keeping average chunk length cohesive (`564.4` chars) and attaching section headings + structural locators to every chunk.
