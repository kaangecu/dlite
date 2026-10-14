---
title: "Weather and forecast archive: daily asset from day one"
type: dev-chore
labels: [data, weather, ml-later]
milestone: "M0-1 Foundations"
depends_on: [6, 24]
---

# 025 Weather and forecast archive: daily asset from day one

## Why
SPEC.md non-goal note: no ML yet, but archive weather and forecasts daily from day one; plan data and ML lanes M0-1.

## Scope
- Decide ECMWF open data vs DWD (SPEC open question) for M0; record the decision in SPEC.md.
- Daily partitioned Dagster asset that stores zone-aggregate forecasts (wind, solar, temperature) for DE-LU and neighbours, plus ENTSO-E day-ahead load/wind/solar forecasts, as immutable Parquet with provenance and licence.
- Retention: keep everything raw; document storage growth estimate.

## Acceptance
- [ ] Test first: fixture forecast file aggregates to the expected zone values and passes the pandera contract.
- [ ] Asset materialises one partition with a fake client; `issued_at` equals the forecast run time, not fetch time.
- [ ] A daily schedule is defined (test asserts cron and partition mapping).

## Out of scope
- Gridded storage (Zarr) and ERA5 history (033).
- Any ML.
