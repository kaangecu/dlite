---
title: "Slice 6d: back-test 2023-2025 vs SMARD and store golden metrics"
type: feature
labels: [model, slice-6, backtest]
milestone: "M1-4 First study"
depends_on: [11, 18, 26]
---

# 019 Slice 6d: back-test 2023-2025 vs SMARD and store golden metrics

## Why
SPEC.md slice 6 done-when: golden metrics in `backtests/golden/` signed off by the partner. Gate 1: back-test accepted.

## Scope
- `dl_studies.backtest`: run the model per month 2023-2025, compare DE-LU prices with SMARD read `as_of` the run date.
- Compute the four metrics with the functions from 026; write results and the manifest to the results store.
- Write the first golden file to `backtests/golden/` (ask-gated path; partner approves the PR).
- PR description cites the public source (PyPSA docs, paper, ENTSO-E/TSO guide) for every method and parameter; nothing from Maon.

## Acceptance
- [ ] Test first: on a synthetic 2-month price pair, metric outputs match hand-computed values.
- [ ] Full back-test runs on the solver box; summary table in the PR.
- [ ] Partner signs off in the PR review; the golden file is committed with the manifest hash it came from.

## Out of scope
- CI regression job (028).
- Calibration work beyond the first pass (separate tickets from findings).
