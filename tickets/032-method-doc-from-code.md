---
title: "Method document generated from code"
type: dev-chore
labels: [docs, clean-room, studies]
milestone: "M4-9 Study factory"
depends_on: [18, 22]
---

# 032 Method document generated from code

## Why
Plan practice: method document built from code so the bank-facing note never drifts; mitigates key-person risk.

## Scope
- `docs/method/` Quarto document that pulls constraint descriptions, parameter tables and their `source_ref` citations from the model and battery LP code.
- Each parameter row shows its public source.

## Acceptance
- [ ] Test first: a test that every parameter registered in `dl_model`/`dl_revenue` has a non-empty source citation.
- [ ] Rendering produces a document listing the battery constraints and the snapshot's sources.
- [ ] Removing a citation makes the test fail.

## Out of scope
- Hand-written prose chapters.
- Client-specific methods.
