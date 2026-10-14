---
title: "Quarto study report skeleton"
type: dev-chore
labels: [reports, studies]
milestone: "M4-9 Study factory"
depends_on: [12, 27]
---

# 030 Quarto study report skeleton

## Why
Plan ADR and evolution M4-9: Quarto + Excel automation; nothing reaches a report without a manifest.

## Scope
- `reports/study/` Quarto template rendering a PDF from one run_id: title page, P10/P50/P90 table, one price-duration chart, manifest appendix, data attribution list from `licence`.
- All data reads through the licence gate.
- `make report RUN_ID=...` (Quarto CLI pinned; ask before installing).

## Acceptance
- [ ] Test first: a Python test that the report data loader refuses a run without a manifest and raises on the canary series.
- [ ] Rendering a toy run produces a PDF whose text contains the git sha and scenario hash.
- [ ] Attribution text for CC BY 4.0 data appears.

## Out of scope
- Final study layout and branding.
- Method chapter (032).
