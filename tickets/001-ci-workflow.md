---
title: "CI workflow: prove it runs and blocks on GitHub"
type: setup
labels: [harness, ci, security]
milestone: "M0-1 Foundations"
depends_on: []
---

# 001 CI workflow: prove it runs and blocks on GitHub

## Why
Optimal Agentic Setup Guide, step 3: CI must run the same `make check` and block merges. `.github/workflows/ci.yml` is in the scaffold (check, gitleaks, pip-audit + new-package warning, Semgrep, diff size, SHA-pinned actions) but has never run on GitHub; Semgrep could not be run in the setup sandbox.

## Scope
- Push the scaffold and get every job in `ci.yml` green on `main`.
- Fix anything that only fails on GitHub runners (e.g. Semgrep rule download, gitleaks on a personal private repo).
- If Semgrep reports findings, fix or justify them; do not lower the severity gate.

## Acceptance
- [ ] Test first: push a branch with a deliberately failing assertion and see the `check` job go red.
- [ ] A green PR shows all jobs: check, gitleaks, dependency review, SAST, diff size.
- [ ] A commit containing a fake AWS-style key is flagged by gitleaks.
- [ ] `grep -n 'uses:' .github/workflows/ci.yml` shows only SHA-pinned actions.

## Out of scope
- Branch protection (ticket 002).
- Slow/nightly jobs (ticket 028).
