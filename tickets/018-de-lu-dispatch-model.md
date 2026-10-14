---
title: "Slice 6c: DE-LU + neighbours 15-min dispatch model"
type: feature
labels: [model, slice-6, clean-room]
milestone: "M1-4 First study"
depends_on: [15, 16, 17]
---

# 018 Slice 6c: DE-LU + neighbours 15-min dispatch model

## Why
SPEC.md slice 6; plan market model lane M1-4: DE-LU + neighbours, 15-min dispatch, HiGHS.

## Scope
- `dl_model.network.build(scenario, snapshot, inputs)` creates a PyPSA network: one bus per zone, links with NTCs, units from the snapshot, load and renewables profiles read with explicit `as_of`.
- `dl_model.solve` runs through the solver interface and returns zonal prices as a DataFrame plus the manifest.
- Start with one week; full year only behind `@pytest.mark.slow`.
- PR description cites the public source (PyPSA docs, paper, ENTSO-E/TSO guide) for every method and parameter; nothing from Maon.

## Acceptance
- [ ] Test first: a 3-zone toy with hand-computed merit order and one congested link returns the expected prices for 4 quarter-hours.
- [ ] Building the network never calls a read without `as_of` (test with a fake reader that asserts).
- [ ] One historical week solves `optimal` in the slow suite; wall time logged.

## Out of scope
- Back-test metrics (019).
- Reserves, unit commitment mark-ups (later, after back-test results).
