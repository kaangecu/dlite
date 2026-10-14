---
title: "Regression back-test job in CI (nightly, reduced model)"
type: dev-chore
labels: [ci, backtest]
milestone: "M4-9 Study factory"
depends_on: [1, 19, 26]
---

# 028 Regression back-test job in CI (nightly, reduced model)

## Why
Plan practice: two test speeds, with a nightly regression back-test on a reduced model; system map: fail the build if error worsens.

## Scope
- Scheduled workflow (ask-gated `.github/`) that runs a reduced back-test (fewer months, clustered plants) and compares with golden metrics.
- Uploads the metric report as an artifact; opens or comments on an issue on failure.
- Full back-test stays a manual pre-release step.

## Acceptance
- [ ] Test first: a unit test where a deliberately worsened metric makes the comparison script exit non-zero.
- [ ] One scheduled run passes on main; one run on a branch with a deliberately broken model parameter fails.
- [ ] Run time under the CI time budget (record it).

## Out of scope
- Self-hosted runners unless the reduced model needs them.
- Changing tolerances.
