---
title: "Excel annex for study results"
type: dev-chore
labels: [reports, studies]
milestone: "M4-9 Study factory"
depends_on: [12, 27]
---

# 031 Excel annex for study results

## Why
Plan reports layer: banks and technical advisers want the numbers in Excel.

## Scope
- `dl_studies.excel.write_annex(run_id, path)` with openpyxl or xlsxwriter (ask before adding): sheets for annual revenue by band and scenario, monthly prices, assumptions, manifest.
- Reads only through the licence gate.

## Acceptance
- [ ] Test first: annex for a toy run has the expected sheet names and the manifest sheet holds git sha, snapshot, solver version, seed, scenario hash.
- [ ] Canary series cannot appear (raises).
- [ ] Values in the annex equal the results store values for the same run.

## Out of scope
- Charts or heavy formatting in Excel.
- Customer-specific templates.
