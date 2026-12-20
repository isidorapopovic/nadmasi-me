# Implementation Plan: [Phase N — Title]

**Plan ID:** `NNN-short-slug`  
**Spec:** [spec.md](./spec.md)  
**Tasks:** [tasks.md](./tasks.md)  
**Constitution:** [.specify/memory/constitution.md](../../.specify/memory/constitution.md)  
**Status:** `DRAFT | AWAITING_APPROVAL | APPROVED`  
**Last Updated:** YYYY-MM-DD  

---

## 1. Goal

[One sentence describing the exact outcome produced when all tasks in this plan pass.]

## 2. Architecture & Seams

[2–4 sentences describing how this phase fits into the Modular Monolith + Layered Batch ELT architecture.]

### Modules & Seams Touched
| Module / Seam | Role | Interface Summary | Adapters (MVP / Future) |
|---------------|------|-------------------|-------------------------|
| [Module name] | [Responsibility] | [Inputs → Outputs, error modes] | [MVP adapter / Future replacement] |

## 3. Tech Stack & Skills Applied

- **Libraries:** [Approved stack items only]
- **Applicable Skills:** [Exact skill names from docs/skill-selection-report.md]

## 4. Constitution Check Gate

| Constitutional Pillar | Status | How This Plan Complies |
|-----------------------|--------|------------------------|
| 1. MVP Simplicity | PASS / FLAG | [Note] |
| 2. Data Integrity | PASS / FLAG | [Note] |
| 3. Idempotency | PASS / FLAG | [Note] |
| 4. Modularity & Seams | PASS / FLAG | [Note] |
| 5. Error Handling | PASS / FLAG | [Note] |
| 6. Testing Standards | PASS / FLAG | [Note] |
| 7. Data Lineage | PASS / FLAG | [Note] |
| 8. Security | PASS / FLAG | [Note] |
| 9. Documentation | PASS / FLAG | [Note] |
| 10. Incremental Dev | PASS / FLAG | [Note] |
| 11. Authorized Access | PASS / FLAG | [Note] |

## 5. Target File Structure

```text
[Exact files/directories to create or modify during implementation]
```

## 6. Key Interfaces & Contracts

[Signatures, data structures, CLI subcommands, SQL schemas, or API contracts required across tasks.]

## 7. Review Focus (Top 5 Edge Cases / Failure Modes)

1. [Input/condition → expected safe behavior]
2. [Input/condition → expected safe behavior]
3. [Input/condition → expected safe behavior]
4. [Input/condition → expected safe behavior]
5. [Input/condition → expected safe behavior]

## 8. Verification Strategy

- Commands and test suites proving phase completion.
- Fixture policy (`tests/fixtures/synthetic/` vs `tests/fixtures/captured/`).
- Exit gate before requesting approval for the next phase.
