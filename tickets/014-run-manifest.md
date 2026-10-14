---
title: "Slice 4b: run manifest from a validated scenario"
type: feature
labels: [studies, slice-4, reproducibility]
milestone: "M1-4 First study"
depends_on: [13]
---

# 014 Slice 4b: run manifest from a validated scenario

## Why
SPEC.md slice 4 done-when; plan ADR 5: run manifest required for every result that leaves the system.

## Scope
- `dl_studies.manifest.build_manifest(scenario)` returns a frozen pydantic model: git sha (fails on a dirty tree unless `allow_dirty` for tests), data snapshot id, solver name + version (via the solver interface, 023), PyPSA/linopy versions, seed, scenario hash (sha256 of canonical JSON).
- Serialise to `manifest.json`.

## Acceptance
- [ ] Test first: two scenarios differing only in key order hash the same; changing one value changes the hash.
- [ ] Manifest on a dirty git tree raises unless `allow_dirty=True`.
- [ ] A typo in the scenario fails before any manifest or solve.
- [ ] Manifest JSON round-trips.

## Out of scope
- Results store and enforcement on outputs (027).
- `run` table in Postgres (027).
