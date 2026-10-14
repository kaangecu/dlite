---
title: "Slice 6b: plant and grid DB snapshot from public sources"
type: feature
labels: [grid, slice-6, clean-room]
milestone: "M1-4 First study"
depends_on: [9]
---

# 017 Slice 6b: plant and grid DB snapshot from public sources

## Why
Plan system map: plant and grid DB (units, NTCs, fuels, CO2) as versioned snapshots; owned by the partner.

## Scope
- `dl_grid`: `unit` table (unit_id, zone, tech, p_max, eff, ramp, must_run, source_ref, snapshot_id) built from powerplantmatching and MaStR; NTCs from published ENTSO-E/JAO values; fuel and CO2 prices from public sources.
- Every row has `source_ref`; a snapshot is immutable and identified by a hash.
- Split into two PRs if over 300 lines: units first, then NTCs and fuels.
- PR description cites the public source (PyPSA docs, paper, ENTSO-E/TSO guide) for every method and parameter; nothing from Maon.

## Acceptance
- [ ] Test first: building a snapshot from fixture inputs is deterministic (same hash twice).
- [ ] A unit row without `source_ref` fails the contract.
- [ ] Installed capacity per tech for DE in the snapshot is within a documented tolerance of a published figure (cite it).

## Out of scope
- Unit commitment parameters beyond what the LP needs.
- Zones beyond DE-LU and neighbours.
