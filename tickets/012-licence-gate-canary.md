---
title: "Slice 3: licence gate with a canary series in CI"
type: feature
labels: [data, slice-3, licence, security]
milestone: "M1-4 First study"
depends_on: [9, 10]
---

# 012 Slice 3: licence gate with a canary series in CI

## Why
SPEC.md slice 3; plan risk: licence leakage of exchange prices into customer outputs, mitigated by a gate tested in CI with a canary series.

## Scope
- `dl_data.licence_gate.customer_read(series_id, start, end, as_of)`: joins `licence` and raises `LicenceDenied` unless `show_to_customer` is true; a matching `ml_training_read` checks `ml_training`.
- Canary licence and series (`show_to_customer=false`, `ml_training=false`) created by a test fixture.
- import-linter contract (or a test) that `dl_studies` output code reaches observations only through the gate.

## Acceptance
- [ ] Test first (`@pytest.mark.slow`): reading the canary through `customer_read` raises `LicenceDenied`; reading a CC BY 4.0 series succeeds.
- [ ] `ml_training_read` on the canary also raises.
- [ ] The architecture check fails on a deliberate direct import from a `dl_studies` output module (then reverted).
- [ ] Runs in the CI `check` job.

## Out of scope
- Tenants and entitlements (M9+).
- API-layer enforcement (M9+).
