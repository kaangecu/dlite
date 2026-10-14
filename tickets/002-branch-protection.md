---
title: "Branch protection on main and a deliberately broken PR"
type: setup
labels: [harness, ci]
milestone: "M0-1 Foundations"
depends_on: [1]
---

# 002 Branch protection on main and a deliberately broken PR

## Why
Optimal Agentic Setup Guide, step 3 done-when: "A deliberately broken PR is blocked." CI only enforces anything once main is protected.

## Scope
- Protect `main` with `gh api` (or repo settings): require PR, require the CI jobs from 001 to pass, require branch up to date, no force pushes, no deletions.
- Solo phase: required review count 0 until the partner has an account; then 1 (trunk-based, every merge reviewed by the other founder).
- Record the exact settings in `notes/task-log.md` notes column.

## Acceptance
- [ ] Test first: open a PR that breaks `ruff format --check` and one that fails a test; both show "Merging is blocked".
- [ ] `gh api repos/:owner/:repo/branches/main/protection` lists the required checks.
- [ ] A direct `git push origin main` is rejected.
- [ ] Close the broken PRs without merging.

## Out of scope
- Changes to CI jobs themselves.
- CODEOWNERS.
