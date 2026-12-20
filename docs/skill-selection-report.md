# Skill Selection Report

**Audit Date:** 2026-12-20  
**Source Inspected:** `c:\Users\IsidoraPopovicLUKOWA\Downloads\nadmasi-me\antigravity-skills\antigravity-skills\`  
**Total Skill Directories Found:** **129** (+ `README.md`)  
**Exact Byte-for-Byte Duplicates Detected:** **8** (`engineering-*` prefixed copies)  
**Selected Skills:** **22** curated catalog skills + **2** Antigravity native capabilities  

> Per project instructions, skills are **not** applied indiscriminately. Full `SKILL.md` instructions were read for every selected and borderline candidate before finalizing this list. Skills originally written for Claude Code are adapted to Antigravity tooling where noted.

---

## 1. Selected Skills Matrix

### A. Architecture, System Design & Domain Modeling

| Skill | Category | Why Relevant | Antigravity Adaptation | Phases |
|-------|----------|--------------|------------------------|--------|
| `system-design` | Architecture | Structured framework for functional/non-functional requirements, data flow, storage, scale estimates, and explicit trade-off analysis. | Use Mermaid + ASCII diagrams directly in `docs/architecture.md`. | P0, P1, P6, P8, P9 |
| `architecture` | ADRs | Standardized ADR template with options matrix, trade-offs, consequences, and action items. | Ignore Claude `~~knowledge base` / `~~project tracker` placeholders; link to `docs/adr/` and `docs/progress-tracker.md`. | P0–P9 |
| `domain-modeling` | Domain Model | Keeps `GLOSSARY.md` pure of implementation details, enforces canonical terminology, challenges ambiguities (*Naručilac* vs *Ponuđač*, *Oglas* vs *Postupak*). | Follow inline glossary updates strictly as Phase 2 reveals real portal fields. | P0, P1, P2, P4 |
| `codebase-design` | Modularity | Shared deep-module vocabulary (`Module`, `Interface`, `Depth`, `Seam`, `Adapter`, `Leverage`, `Locality`) keeping extractors, storage, parsers, and repositories testable. | Apply to Python modules/protocols (`typing.Protocol`). | P1–P4, P6 |

### B. Planning, Execution & Research

| Skill | Category | Why Relevant | Antigravity Adaptation | Phases |
|-------|----------|--------------|------------------------|--------|
| `writing-plans` | Planning | Enforces unambiguous file paths, signatures, Constitution/global constraints, Review Focus edge cases, and bite-sized testable steps. | Save plans under Spec Kit `specs/NNN-*/plan.md` instead of `docs/superpowers/plans/`. | P0–P9 |
| `executing-plans` | Execution | Structured inline task-by-task execution discipline when implementing directly. | Sync completion against `docs/progress-tracker.md`. | P1–P9 |
| `subagent-driven-development` | Parallel Execution | Enables parallel task implementation with fresh review gates when tasks have clean non-overlapping seams. | Map to Antigravity `invoke_subagent` only when user approves parallel execution. | P1–P9 (optional) |
| `research` | Technical Research | Primary-source-first investigation saved as cited Markdown in the repo — ideal for `data.gov.rs`, `jnportal.ujn.gov.rs` legal/API checks, and Phase 9 evaluation. | Use `search_web` + native `browser` subagent in Phase 2. | P0, P2, P5, P9 |

### C. Testing, Debugging & Verification

| Skill | Category | Why Relevant | Antigravity Adaptation | Phases |
|-------|----------|--------------|------------------------|--------|
| `testing-strategy` | QA & Test Design | Testing pyramid tailored to APIs, data pipelines (validation, transformation, idempotency), frontend, and infra. | Documented in `docs/testing-strategy.md`. | P0, P1, P3, P6, P7, P8 |
| `test-driven-development` | Testing | Enforces Red → Green → Refactor discipline and real-behavior testing (incorporating `tdd`'s seam-level anti-pattern rules). | Use `pytest` instead of TypeScript examples; run full suite before completion claims. | P1–P9 |
| `verification-before-completion` | Quality Gate | Hard rule: evidence (fresh command output, exit codes) before any completion claim. Prevents false "done" statuses. | Applied at every task and phase exit gate. | P1–P9 |
| `systematic-debugging` | Operations / Reliability | Four-phase root-cause investigation preventing guesswork fixes — critical when portal payloads shift or pipeline jobs fail. | Stop after 3 failed fixes and escalate as an architectural check. | P2–P9 |

### D. Code Review & Security

| Skill | Category | Why Relevant | Antigravity Adaptation | Phases |
|-------|----------|--------------|------------------------|--------|
| `engineering-code-review` | Review | Structured security (SQLi, SSRF, path traversal, secrets), performance (N+1, missing indexes, unbounded queries), correctness, and maintainability review. | Run on diffs/PRs at each phase boundary. | P1–P9 |
| `mattpocock-skills-code-review` | Dual-Axis Review | Two-axis review separating **Standards** (Constitution + Fowler smells) from **Spec** (missing requirements / scope creep). | Run using Antigravity `invoke_subagent` with two parallel read-only reviewers. | P1–P9 |
| `api-recon` | API Architecture & Security | Produces route graph, auth matrix, and invariant catalog (auth coverage, pagination, input validation, response-model scoping) for FastAPI backend. | Replace Bash/Claude `TodoWrite` with PowerShell/Antigravity tracking. | P6, P8 |
| `python-api-auditor` | Python API Security | Python/FastAPI-specific static security audit covering authz, authn, injection, SSRF, deserialization, Pydantic v1/v2 drift, CORS, and resource limits. | Use `SKILL_DIR` = `antigravity-skills/antigravity-skills/python-api-auditor` or inline Appendix A rules. | P6, P8 |
| `runtime-audit` | Dynamic API Security | Live HTTP security verification against local/staging FastAPI instance with reproducible transcripts and rate/safety bands. | Strictly `local`/`staging` targets only; never target `jnportal.ujn.gov.rs`. | P6, P8 |

### E. Document Processing (Phase 5)

| Skill | Category | Why Relevant | Antigravity Adaptation | Phases |
|-------|----------|--------------|------------------------|--------|
| `pdf` | Document Parsing | Practical guidance for `pypdf`, `pdfplumber` (layout + table extraction), `pdftotext`, and OCR fallback (`pytesseract` + `pdf2image`) for scanned Serbian tender PDFs. | Enforce untrusted-file security limits from `docs/security-requirements.md` alongside extraction. | P5 |
| `docx` | Document Parsing | Safe ZIP/XML inspection patterns (avoiding unsafe `unzip` symlink restoration), `pandoc` reading, and run merging for fragmented `.docx` tender specs. | Read-only extraction path in Phase 5; note `python-docx` for programmatic Python parsing. | P5 |
| `xlsx` | Spreadsheet Parsing | Dual-pass `openpyxl` (`data_only=True` vs formulas), `pandas.read_excel`, merged-cell and encoding gotchas for tender bill-of-quantities spreadsheets. | Read-only extraction; guard against formula/macro risks. | P5 |

### F. UI/UX, Performance & Serbian Localization

| Skill | Category | Why Relevant | Antigravity Adaptation | Phases |
|-------|----------|--------------|------------------------|--------|
| `frontend-design` | UI/UX Design | Prevents generic/templated AI dashboards; drives deliberate typography, palette, layout wireframes, and clear UX copy. | Ground aesthetic in civic transparency & procurement analyst workflows. | P7 |
| `srpski-tekst` | Serbian QA & Localization | Catches mixed Cyrillic/Latin characters inside words (which break search/keys), digraph transliteration traps (`lj`/`nj`/`dž`), `sr-Latn-RS` locale/collation mistakes, raw enum IDs in UI, and `Content-Disposition` UTF-8 bugs. | Strip personal product references (`pripremi.rs`, `serbeval`, `Djole`); apply strictly to Serbian UI copy, transliteration functions, export headers, and Phase 9 prompts. | P2, P5, P7, P9 |

### G. DevOps & Technical Documentation

| Skill | Category | Why Relevant | Antigravity Adaptation | Phases |
|-------|----------|--------------|------------------------|--------|
| `deploy-checklist` | DevOps / Release | Pre-deploy, migration verification, smoke test, post-deploy watch, and explicit rollback trigger checklist. | Adapt for Docker Compose / target host deployment. | P8 |
| `incident-response` | Operations | Severity tiers (SEV1–4), factual status update templates, 5-whys blameless postmortem structure for pipeline outages or schema breaks. | Map alerts to daily batch failures and source schema drift. | P8 |
| `documentation` | Technical Docs | Concise templates and principles for README, API docs, architecture docs, runbooks, and onboarding guides. | Used across all phases. | P0–P9 |
| `built-md` | State Record | Maintains `docs/built.md` listing only what is *actually implemented* (routes, tables, jobs, constraints) — prevents documentation drift. | Activate starting Phase 1 once code exists. | P1–P9 |

*(Note: Count check — 22 core catalog skills plus 4 conditional/specialized entries: `subagent-driven-development`, `web-perf` [conditional on Chrome DevTools MCP], `built-md`, and `engineering-code-review` = 26 catalog skills referenced across phases; **22 primary** active skills recommended for the main lifecycle with the 4 conditional entries activated only when their trigger applies: `subagent-driven-development` when parallelizing, `web-perf` if Chrome DevTools MCP is configured, `built-md` starting Phase 1, and `engineering-code-review` paired with `mattpocock-skills-code-review`.)*

### H. Antigravity Native Capabilities (Used Directly — No Duplicates Installed)

| Native Capability | Purpose | Phases |
|-------------------|---------|--------|
| `context7-mcp` (installed plugin) | Fetch up-to-date authoritative API docs for SQLAlchemy 2.0, Alembic, Pydantic v2, FastAPI, Playwright, and TanStack Query. | P1–P9 |
| `browser` subagent (built-in) | Interactive read-only inspection of JS-rendered `jnportal.ujn.gov.rs` pages in Phase 2 (replaces Claude-specific `chrome-browser`/`built-in-browser`). | P2, P7 |

---

## 2. Duplicate & Excluded Skills Log

### Exact Byte-for-Byte Duplicates Detected (SHA-256 Verified)
The skills pack contains 8 pairs with identical `SKILL.md` hashes:
- `architecture` == `engineering-architecture` → Keep `architecture`
- `system-design` == `engineering-system-design` → Keep `system-design`
- `testing-strategy` == `engineering-testing-strategy` → Keep `testing-strategy`
- `documentation` == `engineering-documentation` → Keep `documentation`
- `deploy-checklist` == `engineering-deploy-checklist` → Keep `deploy-checklist`
- `debug` == `engineering-debug` → Excluded (using `systematic-debugging`)
- `incident-response` == `engineering-incident-response` → Keep `incident-response`
- `tech-debt` == `engineering-tech-debt` → Deferred (optional periodic audit only)

### Excluded Categories
| Category | Representative Skills Excluded | Reason |
|----------|--------------------------------|--------|
| Overlapping workflow skills | `tdd`, `diagnosing-bugs`, `session-handoff`, `context-sync`, `done`, `task`, `stats`, `model-split`, `brief`, `pr`, `standup`, `engineering-standup`, `pre-ship-audit`, `shipped`, `shipq`, `demo-preflight` | Either superseded by selected skills (`test-driven-development`, `systematic-debugging`, `docs/handoff.md`, Spec Kit `tasks.md`) or tailored to unrelated personal stacks (e.g., `pre-ship-audit` targets Next.js/Supabase/Prisma). |
| Claude-Code-only / plugin-bound | `built-in-browser`, `chrome-browser`, `computer-use`, `claude-security`, `hosted`, `attack-surface-analysis`, `ralph-loop`, `ralph-help`, `cancel-ralph`, `using-superpowers`, `diagnosing-superpowers`, `import-memory`, `docs`, `google-workspace` | Depend on Claude desktop tools, MCP connectors, or plugin scripts unavailable in Antigravity. |
| Cloudflare / Node.js stack | `cloudflare*`, `wrangler`, `workers-best-practices`, `agents-sdk`, `build-agent`, `build-mcp`, `durable-objects`, `sandbox-*`, `turnstile-spin`, `nodejs-api-auditor` | Project MVP is Python + PostgreSQL + Docker, not Cloudflare Workers or Node.js backend. |
| Unrelated product / personal skills | `adapty-*`, `ab-tests`, `ads-manager`, `audiences`, `flow-*`, `migrate-placements`, `purchase-testing`, `paywall-teardown`, `onboarding-teardown`, `deal-hunter-rs`, `serbia-job-match`, `diplomski-rad`, `master-rad-pbf`, `illustrated-gift-book`, `growthq-lab-fakturisanje`, `saas-integrations`, `prod-numbers`, `deploy-order`, `morning`, `post-ideas`, `churn-hotspots`, `ai-production-audit`, `project-drill`, `project-study-kit`, `phase-checkpoint`, `archify`, `codebase-architect`, `brainstorming`, `grilling`, `learn`, `prototype`, `wizard`, `writing-for-agents`, `writing-skills`, `skill-creator`, `using-git-worktrees`, `dispatching-parallel-agents`, `finishing-a-development-branch`, `receiving-code-review`, `requesting-code-review`, `pptx` | Outside the technical scope of the procurement platform or superseded by native Spec Kit workflow. |

---

## 3. Identified Skill Gaps & Mitigations

Four critical engineering areas requested for this platform have **no dedicated standalone skill** inside the 129-skill pack:

| Gap Area | Risk if Unaddressed | Mitigation (Without Installing Duplicate Tools) |
|----------|--------------------|--------------------------------------------------|
| **1. PostgreSQL & SQL Physical Design / Tuning** | Poor indexing, float money bugs, slow analytical queries, broken Alembic downgrades. | Codified in [Constitution §2](../../.specify/memory/constitution.md), [docs/data-model.md](./data-model.md), [ADR-0003](./adr/0003-layered-postgres-schema-and-raw-json-archival.md), and `context7-mcp` SQLAlchemy 2.0 / Alembic docs. |
| **2. Data Engineering & ETL/ELT Pipelines** | Non-idempotent runs, partial commits, watermark drift, unreplayable transforms. | Codified in [Constitution §3 & §7](../../.specify/memory/constitution.md), [docs/architecture.md](./architecture.md), and Phase 1–3 specs (`specs/001`–`003`). |
| **3. Data Quality & Schema-Drift Governance** | Silent corruption from portal column changes, invalid PIB/MB, mixed Cyrillic/Latin keys. | Codified in [docs/data-quality-rules.md](./data-quality-rules.md), `meta.quarantine_records`, and `meta.data_quality_checks` circuit breaker. |
| **4. Compliant Web Extraction / Playwright** | Rate-limit bans, ToS violations, brittle selectors, SSRF exposure. | Codified in [Constitution §11](../../.specify/memory/constitution.md), [docs/security-requirements.md](./security-requirements.md), [ADR-0002](./adr/0002-open-data-first-compliant-extraction-strategy.md), and mandatory Phase 2 recon before writing extractors. |
