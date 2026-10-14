---
title: "Dagster definitions module and local dev"
type: dev-chore
labels: [dagster, dev-experience]
milestone: "M0-1 Foundations"
depends_on: []
---

# 024 Dagster definitions module and local dev

## Why
Plan ADR 7: Dagster assets for ingestion and study runs; lineage doubles as the provenance view.

## Scope
- `dl_data.definitions` with one `Definitions` object; resources for lake dir and DB URL from env.
- `make dagster-dev` runs `dagster dev` locally against `make db-up` (ask before editing Makefile).
- Failure sensor or hook that logs failed partitions (alerting channel later).
- Note in AGENTS.md only if the agent gets the command wrong twice.

## Acceptance
- [ ] Test first: `test_definitions_load` imports the module and asserts all asset keys resolve with no missing resources.
- [ ] `make dagster-dev` starts and the UI lists the assets (screenshot or output in the PR).

## Out of scope
- Remote run launchers (029).
- Dagster+ cloud.
