---
title: "Choose and provision managed EU Postgres with TimescaleDB"
type: setup
labels: [infra, decision, database]
milestone: "M0-1 Foundations"
depends_on: [4]
---

# 005 Choose and provision managed EU Postgres with TimescaleDB

## Why
SPEC.md open question: which managed EU Postgres supports TimescaleDB (Hetzner has none). Plan ADR 8: managed Postgres, EU provider.

## Scope
- Compare Scaleway, Aiven and Timescale Cloud (EU region) on: TimescaleDB support and version, PG 17, backups and PITR, private networking to Hetzner, price at ~50 GB.
- Record the choice as a dated line in SPEC.md Decisions and remove the open question.
- Provision a dev/staging instance through Terraform in `infra/` (provider pinned); credentials only in the secrets manager.
- Nightly backup on; document a restore drill.

## Acceptance
- [ ] Test first: a `@pytest.mark.slow` connectivity test that runs `SELECT extversion FROM pg_extension WHERE extname='timescaledb'` against `DATABASE_URL` fails before provisioning, passes after (run from the app VM, never with production credentials in a session).
- [ ] One restore from backup into a scratch instance succeeds and is logged.
- [ ] SPEC.md has the decision line with date and reason.

## Out of scope
- Production data.
- Schema and migrations (ticket 009).
- Self-hosting Postgres.
