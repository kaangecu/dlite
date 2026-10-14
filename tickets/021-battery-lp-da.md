---
title: "Slice 7b: battery LP v1, day-ahead arbitrage with toy hand-check"
type: feature
labels: [revenue, slice-7, clean-room]
milestone: "M1-4 First study"
depends_on: [23]
---

# 021 Slice 7b: battery LP v1, day-ahead arbitrage with toy hand-check

## Why
SPEC.md slice 7; plan: one year at 15 minutes is a ~35,000-step LP that HiGHS solves in seconds.

## Scope
- `dl_revenue.battery`: linopy LP for a battery (power, energy, round-trip efficiency, SoC bounds, start = end SoC) maximising DA revenue on a given price path.
- Solved through the solver interface; returns schedule, SoC and revenue.
- PR description cites the public source (PyPSA docs, paper, ENTSO-E/TSO guide) for every method and parameter; nothing from Maon.

## Acceptance
- [ ] Test first: a 4-step toy (prices 10, 50, 0, 100; 1 MW / 1 MWh; 100% efficiency) gives a hand-computed revenue and schedule.
- [ ] Same toy with 90% round-trip efficiency matches the hand calculation.
- [ ] 1 MW / 2 MWh over a full 35,040-step year solves in under 10 s (`@pytest.mark.slow`, time asserted).

## Out of scope
- ID uplift and reserves (022).
- Degradation and cycle limits (M4-9).
