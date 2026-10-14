---
title: "Golden metrics file format and metric functions"
type: dev-chore
labels: [backtest, model]
milestone: "M1-4 First study"
depends_on: []
---

# 026 Golden metrics file format and metric functions

## Why
Plan practice: golden metrics (monthly mean, daily spread, negative-price hours, duration curve error) live in the repo; CI fails if any worsens beyond tolerance.

## Scope
- `dl_studies.metrics`: the four metric functions on two price series.
- Golden file format (YAML in `backtests/golden/`): metric, period, value, tolerance, who set it, manifest hash.
- `compare(current, golden)` returns pass/fail per metric with the delta.
- Tolerances are an open SPEC question: leave placeholders for the partner to set in 019.

## Acceptance
- [ ] Test first: hand-computed values for each metric on a 3-day synthetic series.
- [ ] `compare` fails when a metric is worse than tolerance and passes when it is better.
- [ ] Loading a golden file with an unknown metric name fails validation.

## Out of scope
- Running the back-test (019).
- CI job (028).
