# Research Findings & Official Source Investigation Baseline

**Date:** 2026-12-20  
**Phase:** Phase 0 (Pre-Implementation Analysis)  
**Verification Standard:** Strict zero-fabrication. Every unverified endpoint, selector, schema, or access condition is explicitly labeled **`UNVERIFIED — verify in Phase 2`**.

---

## 1. Local Workspace & Environment Findings (Verified)

| Check | Verified Result | Implication |
|-------|----------------|-------------|
| Workspace root | `c:\Users\IsidoraPopovicLUKOWA\Downloads\nadmasi-me` | Clean greenfield repository except skills folder. |
| Existing contents | Only `antigravity-skills/antigravity-skills/` (**129** skill directories + `README.md`) | Leave untouched; do not delete or duplicate skills. |
| Git repository | No `.git` inside `nadmasi-me` (outer repo detected at user home root `C:\Users\IsidoraPopovicLUKOWA`) | Phase 1 Task `P1-T01` should initialize an isolated `.git` repo inside `nadmasi-me` once approved (confirm with user). |
| Spec Kit CLI (`specify` / `specify_cli`) | **Not installed** (`which specify: None`, `find_spec('specify_cli'): None`) | Adopted canonical GitHub Spec Kit layout (`.specify/` + `specs/`) natively — see [ADR-0005](./adr/0005-spec-kit-native-governance-without-cli-dependency.md). |
| Local runtimes/tools | `python.exe` (3.13), `uv.exe` (with Python 3.12 & 3.14), `git.exe`, `docker.exe`, `npm`/`npx` | Ready for Phase 1 `uv` + Docker Compose PostgreSQL 16 setup. |
| Local `psql` client | **Not installed** on host PATH | Run SQL checks inside Docker PostgreSQL container or via Python/SQLAlchemy. |

---

## 2. Official Open Data Portal Findings (Verified via Web Search)

Primary public search confirms Serbia's **National Open Data Portal (`data.gov.rs`)** should be evaluated **first** before automating direct scraping of `jnportal.ujn.gov.rs`:

1. **Platform & API:** `data.gov.rs` runs on the *uData* platform and exposes a documented public REST API (`https://data.gov.rs/api/1/...`, e.g. `/api/1/organizations/` documented at `data.gov.rs/docs/api`).
2. **Official Publisher:** **Kancelarija za javne nabavke** (Public Procurement Office) maintains official datasets on `data.gov.rs`.
3. **Key Identified Datasets:**
   - ***"Podaci iz Oglasa javnih nabavki sa Portala javnih nabavki"*** — notice data split by year: historical archives from 2013 onward in CSV/ZIP format, plus current-year and current-month files reportedly updated daily.
   - **Official Codebooks (*Šifarnici*)** — machine-readable reference tables (procedure types, CPV/activity codes, etc.).
4. **Licensing:** Official government datasets on `data.gov.rs` are generally published under the Serbian Open Data License or Creative Commons frameworks (CC BY style attribution). **Exact license terms per dataset resource must be read and archived in `P2-T01`.**
5. **OCDS Alignment:** Official Serbian public procurement development strategy documents (`ujn.gov.rs`) reference progressive alignment toward the **Open Contracting Data Standard (OCDS)** — justifying our conceptual OCDS alignment in `docs/data-model.md`.

### Still Unverified on `data.gov.rs` (`UNVERIFIED — verify in Phase 2`)
- Exact resource URLs, CSV column names, delimiters, character encodings (UTF-8 vs Windows-1250), and historical schema breaks across years (2013–2026).
- Whether `data.gov.rs` covers **only** notices (*oglasi*), or also procedures, lots, amendments, bids/offers, award decisions, contracts, and economic operator registry fields.
- Exact daily update timestamp/latency relative to live `jnportal.ujn.gov.rs`.

---

## 3. Official Portal Investigation Matrix (Updated 2026-12-20 — Phase 2 Live Check)

Live polite read-only HTTP checks conducted on `2026-12-20`:

| # | Official URL | Verified Status | Compliance / Technical Finding |
|---|--------------|-----------------|--------------------------------|
| 1 | `https://jnportal.ujn.gov.rs/robots.txt` | **HTTP 200** (`text/plain`, 37 B) | **`user-agent: *` / `Allow: /$` / `Disallow: /`** — automated scraping of portal subpaths is **disallowed**. |
| 2 | `https://jnportal.ujn.gov.rs/oglasi-svi` | **HTTP 200** (83,242 B HTML) | Disallowed by `robots.txt`; halted automated inspection. |
| 3 | `https://jnportal.ujn.gov.rs/postupci-svi` | **HTTP 200** (85,381 B HTML) | Disallowed by `robots.txt`; halted automated inspection. |
| 4 | `https://jnportal.ujn.gov.rs/tender-eo/411933` | **HTTP 200** (285,342 B HTML) | Disallowed by `robots.txt`; halted automated inspection. |
| 5 | `https://data.gov.rs/api/1/organizations/uprava-za-javne-nabavke/datasets/` | **HTTP 200** (JSON) | **Authorized (`sodl` license):** 2 datasets (`shifarnitsi` 8 CSVs; `podatsi-iz-oglasa-javnikh-nabavki-sa-portala-javnikh-nabavki` covering legacy 2013–2020 only). |

See full Phase 2 evidence in [specs/002-source-investigation-extraction/research.md](../specs/002-source-investigation-extraction/research.md) and [docs/source-field-mapping.md](./source-field-mapping.md).

---

## 4. Explicit Zero-Fabrication Declaration

- **Zero** `jnportal.ujn.gov.rs` internal API endpoints, XHR URLs, JSON keys, HTML tags, CSS classes, or XPath selectors have been assumed or invented in any Phase 0 document.
- **Zero** synthetic data claims are used as evidence of real portal compatibility.
- Phase 2 Task `P2-T01` (legal/compliance) and `P2-T02` (read-only technical reconnaissance using `browser` subagent and polite single HTTP probes) are **hard prerequisites** before any portal extractor adapter code is written.

---

## 5. Sources Cited

- Serbia National Open Data Portal (`data.gov.rs`): organization & dataset catalog for *Kancelarija za javne nabavke* and uData REST API documentation (`https://data.gov.rs/docs/api`).
- Serbian Public Procurement Office (`ujn.gov.rs`): public procurement development strategy references to OCDS alignment.
