---
title: "Epic: Monte Carlo over weather years and outages"
type: epic
labels: [model, epic]
milestone: "M4-9 Study factory"
depends_on: [25, 29]
---

# 033 Epic: Monte Carlo over weather years and outages

## Why
Plan market model lane M4-9: Monte Carlo over weather and outages, serial years, pinned versions; a Standard study needs ~360 solves.

## Scope
- ERA5 weather-years store (zone aggregates), seeded outage draws, anchor-year interpolation, P10/P50/P90 aggregation.
- Break into slices under 300 lines each before starting.
- Each model slice: PR description cites the public source (PyPSA docs, paper, ENTSO-E/TSO guide) for every method and parameter; nothing from Maon.

## Acceptance
- [ ] One scenario with 30 weather years runs on the queue overnight and produces P-bands with manifests.
- [ ] Same seed reproduces identical P-bands.

## Out of scope
- Investment loop, flow-based coupling (M9+).
