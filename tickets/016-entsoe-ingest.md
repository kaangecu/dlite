---
title: "Slice 6a: ENTSO-E prices, load and generation for DE-LU and neighbours"
type: feature
labels: [data, slice-6, clean-room]
milestone: "M1-4 First study"
depends_on: [7, 8]
---

# 016 Slice 6a: ENTSO-E prices, load and generation for DE-LU and neighbours

## Why
Plan data lane M0-1: ingest ENTSO-E, SMARD, regelleistung.net; risk mitigation: a second price source alongside SMARD.

## Scope
- `dl_data.sources.entsoe` using the Transparency Platform REST API (`ENTSOE_API_TOKEN` from env, never logged).
- Day-ahead prices, actual load and generation per type for DE-LU, AT, NL, BE, FR, PL, CZ, DK1/DK2, CH; cross-border physical flows for DE-LU borders.
- Same raw-lake + provenance + pandera pattern; Dagster assets with daily partitions; licence row from ENTSO-E terms of use.

## Acceptance
- [ ] Test first: recorded XML fixtures parse to the pandera schema; a fixture with a missing period fails validation.
- [ ] Asset materialises one partition per zone with a fake client.
- [ ] A test asserts the token never appears in logs or provenance rows.
- [ ] PR lists the API document version used.

## Out of scope
- Curation of every ENTSO-E series (add when the model needs it).
- Backfill automation.
