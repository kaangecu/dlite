---
title: "Slice 7c: battery LP, ID uplift and FCR/aFRR capacity"
type: feature
labels: [revenue, slice-7, clean-room]
milestone: "M1-4 First study"
depends_on: [20, 21]
---

# 022 Slice 7c: battery LP, ID uplift and FCR/aFRR capacity

## Why
SPEC.md slice 7: DA arbitrage, ID uplift, FCR/aFRR on stored price paths.

## Scope
- Add FCR and aFRR capacity products in 4-hour blocks with SoC headroom constraints (cite PQ conditions from regelleistung.net / TSO documents).
- ID uplift as a documented, sourced factor or spread on the DA path (no EPEX data).
- Split into two PRs if needed: reserves first, then ID uplift.
- PR description cites the public source (PyPSA docs, paper, ENTSO-E/TSO guide) for every method and parameter; nothing from Maon.

## Acceptance
- [ ] Test first: toy case where FCR price beats arbitrage reserves the full block and keeps SoC headroom; hand-computed revenue matches.
- [ ] With zero reserve prices the result equals the DA-only LP.
- [ ] 1 MW / 2 MWh year still solves in seconds.

## Out of scope
- Degradation, co-location (M4-9).
- Licensed intraday data.
