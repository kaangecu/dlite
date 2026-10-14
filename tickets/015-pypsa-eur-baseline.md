---
title: "Slice 5: PyPSA-Eur baseline run on one solver box with HiGHS"
type: feature
labels: [model, slice-5, clean-room, performance]
milestone: "M0-1 Foundations"
depends_on: [4, 14, 23]
---

# 015 Slice 5: PyPSA-Eur baseline run on one solver box with HiGHS

## Why
SPEC.md slice 5; plan evolution M0-1: PyPSA-Eur baseline on one solver box; risk: 15-min solves too slow (check vs 5-15 min estimate).

## Scope
- Terraform: one on-demand Hetzner dedicated or CCX solver box (created and destroyed by make target).
- Pin a PyPSA-Eur release (tag + commit) outside the package code; document the exact config overrides for one anchor year, DE-LU and neighbours, in `docs/method/`.
- Solve through the solver interface with HiGHS; log wall time, peak memory and HiGHS version to a JSON next to the run manifest.
- PR description cites the public source (PyPSA docs, paper, ENTSO-E/TSO guide) for every method and parameter; nothing from Maon.

## Acceptance
- [ ] Test first: a fast unit test that the run wrapper refuses to start without a manifest and writes a timing JSON (with a 2-bus toy network).
- [ ] Manual on the solver box: one anchor year solves `optimal`; timing JSON is attached to the PR and compared with the 5-15 min estimate.
- [ ] Box is destroyed after the run (`terraform plan` shows nothing left).

## Out of scope
- 15-min dispatch model of our own (018).
- Monte Carlo (033).
