# ADR-0005: Native Spec Kit Governance Without CLI Dependency

**Status:** Proposed  
**Date:** 2026-12-20  
**Deciders:** Project Owner / Technical Lead  

## Context

The project requires following the installed Spec Kit methodology (`Specify → Clarify → Plan → Tasks → Implement → Validate`) without installing duplicate tools or overwriting existing work. Local workspace inspection verified that `specify` / `specify-cli` is **not** installed (`which specify: None`, `importlib.util.find_spec('specify_cli'): None`), and no `.specify/` or `specs/` directories existed.

## Decision

Adopt the **canonical GitHub Spec Kit directory structure and artifact conventions natively** using Markdown files (`.specify/memory/constitution.md`, `.specify/templates/*.md`, `specs/NNN-phase-slug/{spec,plan,tasks}.md`) without installing `specify-cli` during Phase 0.

## Options Considered

### Option A: Install `specify-cli` from PyPI/GitHub Now
- **Pros:** Automated slash-command wrappers and helper scripts.
- **Cons:** Introduces an external CLI dependency and network install before approval; unnecessary duplication when working directly with Markdown specs in Antigravity.

### Option B: Canonical Spec Kit Structure Authored Natively — *Recommended*
- **Pros:** Zero extra dependencies; 100% compatible if the user later installs `specify-cli` (`specify` reads `.specify/` and `specs/` directly); clean version-controlled governance immediately.
- **Cons:** No auto-numbering helper script (handled manually via `001`–`009` phase numbering).

## Consequences

- **Easier:** Immediate Spec Kit compliance; zero tool conflicts; compatible with future `specify-cli` adoption at any time.
- **Harder:** Synchronizing `specs/*/tasks.md` with `docs/progress-tracker.md` relies on disciplined updates (verified by automated check scripts).
- **Revisit When:** User explicitly requests installing `specify-cli` for automated prompt templates.

## Action Items

1. [ ] Maintain `.specify/` and `specs/` structure across all 9 phases.
2. [ ] Keep `docs/progress-tracker.md` strictly synchronized with `specs/*/tasks.md`.
