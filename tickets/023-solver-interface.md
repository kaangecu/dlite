---
title: "Solver interface (port) with a HiGHS adapter"
type: dev-chore
labels: [model, architecture]
milestone: "M0-1 Foundations"
depends_on: []
---

# 023 Solver interface (port) with a HiGHS adapter

## Why
Plan ADR 3 and hexagonal pattern: HiGHS behind a solver interface; AGENTS.md: no direct `highspy` calls from model code.

## Scope
- `dl_model.solver`: a small `Solver` protocol (name, version, options, `solve(model)` returning status and objective) and a `HighsSolver` adapter for linopy/PyPSA.
- Options (threads, time limit, tolerances, seed) come from the scenario; version is exposed for the manifest.
- Lower layers (`dl_revenue`) import it from `dl_model` (allowed direction).

## Acceptance
- [ ] Test first: the existing two-generator smoke test, rewritten in a new test file to go through `HighsSolver`, clears at 0 and 80 EUR/MWh.
- [ ] `HighsSolver().version` matches `highspy` package version.
- [ ] A test fails if any module outside `dl_model.solver` imports `highspy` (grep-based or import-linter forbidden contract).

## Out of scope
- Gurobi or other adapters.
- Solver tuning.
