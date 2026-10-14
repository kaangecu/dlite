---
title: "IaC skeleton on Hetzner: Terraform + Ansible base"
type: setup
labels: [infra, ops]
milestone: "M0-1 Foundations"
depends_on: []
---

# 004 IaC skeleton on Hetzner: Terraform + Ansible base

## Why
D-lite software plan, evolution M0-1: "Monorepo, CI, IaC on an EU provider"; ops lane: EU cloud, IaC, backups, secrets manager.

## Scope
- `infra/terraform/` with the hcloud provider (pinned): one app VM, a private network, firewall (SSH from founder IP only), one S3-compatible object storage bucket for the raw lake.
- Remote state in an EU bucket; no credentials in the repo; tokens come from the secrets manager or local env, names listed in `.env.example` only.
- `infra/ansible/` base role: users, SSH hardening, unattended upgrades, Docker.
- Make targets `infra-plan` and `infra-validate` (`terraform fmt -check`, `validate`, `tflint` if approved). Edits to `infra/` and `Makefile` need approval.

## Acceptance
- [ ] Test first: `make infra-validate` fails on a deliberately malformed `.tf`, then passes.
- [ ] `terraform plan` against a scratch Hetzner project shows only the expected resources.
- [ ] `gitleaks` finds no secrets in `infra/`.
- [ ] README section in `infra/` lists how to apply and destroy in under 10 lines.

## Out of scope
- Solver boxes (ticket 015).
- Managed Postgres (ticket 005).
- Kubernetes or any second region.
