---
title: "Slice 4a: scenario YAML validated by pydantic"
type: feature
labels: [studies, slice-4, scenarios]
milestone: "M1-4 First study"
depends_on: []
---

# 013 Slice 4a: scenario YAML validated by pydantic

## Why
SPEC.md slice 4; plan practice: typed config so a typo fails before a 3-hour run (pattern: scenario-as-code).

## Scope
- `dl_studies.scenario`: pydantic models (`extra="forbid"`) for name, zones, anchor years, resolution, weather years, seed, solver options, data snapshot id.
- `load_scenario(path)` parses YAML with `yaml.safe_load`.
- One example `scenarios/example-de-lu.yaml`.

## Acceptance
- [ ] Test first: a YAML with a misspelt key (`anchor_yaers`) raises `ValidationError` naming the key.
- [ ] Wrong types (zone not in the allowed list, negative seed) fail.
- [ ] The example scenario loads.
- [ ] Validation happens with no solver import (assert `highspy` not in `sys.modules`).

## Out of scope
- Run manifest (014).
- Building a network from the scenario (018).
