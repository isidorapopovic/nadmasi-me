# Phase 15B (`P15B-T05`) — Chunk Inventory Reconciliation

**Database Audited:** `procurement_intel` (PostgreSQL `16.14`)  
**Raw Evidence:** `docs/evidence/P15B-ml-summary.json`

## Exact Reconciliation of `576` vs `560` Chunks

| Metric | Count | Explanation |
|---|---|---|
| Total stored rows in `core.document_chunks` (Phase 13 fixed-window) | **576** | `fixed_overlap_v1`, avg `549.1` chars/chunk |
| Distinct documents represented in `core.document_chunks` | **135** | `100%` of `core.tender_documents` (`135` total) |
| Distinct `content_sha256` hashes in `core.document_chunks` | **568** | `8` duplicate boilerplate chunk hashes across notices |
| Existing DB chunks with `embedding_vector_json IS NOT NULL` | **576** | `0` missing legacy `hash_trigram_v1` embeddings |
| Active Phase 14/15 structure-aware semantic chunks | **560** | `chunk_layout_elements`, avg `564.4` chars/chunk across the **exact same 135 active documents** |
| Unique SHA-256 hashes in semantic chunks | **552** | `8` duplicate boilerplate chunks deduplicated in `p15b_e5_small_embeddings.json` |
| Superseded / deleted historical chunks | **0** | Zero historical records deleted; zero documents dropped |

**Conclusion:** The `16`-chunk difference (`576` vs `560`) is purely due to structure-aware semantic chunking reducing fragmentation across heading boundaries on the exact same `135` documents.
