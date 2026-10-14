---
title: "Job queue and spot workers for solves"
type: dev-chore
labels: [ops, compute]
milestone: "M4-9 Study factory"
depends_on: [4, 23, 27]
---

# 029 Job queue and spot workers for solves

## Why
Plan pattern: job queue + worker pool, from month 4 when Monte Carlo starts; cost estimate 2-4 spot workers during study runs.

## Scope
- Dagster run launcher or a minimal Postgres-backed queue; workers on Hetzner boxes created and destroyed by Terraform/Ansible.
- Workers run a pinned container image built from `uv.lock`; each job writes to the results store.
- Retries for failed solves; boxes shut down when the queue is empty.

## Acceptance
- [ ] Test first: a local test with two in-process workers runs 4 toy jobs, retries one forced failure, and all results land with manifests.
- [ ] Staging run of 10 toy solves on 2 rented boxes; boxes gone afterwards; cost logged in task log.

## Out of scope
- Kubernetes, Ray or serverless.
- Autoscaling beyond a fixed worker count.
