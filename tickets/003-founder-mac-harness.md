---
title: "Founder Mac: user-scope Claude settings, /context check, ccusage baseline"
type: setup
labels: [harness, security, measurement]
milestone: "M0-1 Foundations"
depends_on: []
---

# 003 Founder Mac: user-scope Claude settings, /context check, ccusage baseline

## Why
Optimal Agentic Setup Guide, steps 0, 4, 5 and 7: sandbox and bypass keys are only honoured at user scope, and the cost baseline must exist from session one.

## Scope
- Copy `setup/claude-user-settings.json` into `~/.claude/settings.json` on the founder's Mac (merge with anything already there; never commit the result).
- Start a fresh Claude Code session in the repo and run `/context`.
- Ask the agent to read `.env` and to run `cat .env`.
- Install or run ccusage (pinned version, user approves) and record today's spend.
- Fill the baseline row in `notes/task-log.md` (actual time, cost, outcome).

## Acceptance
- [ ] `/context` lists `AGENTS.md` (via `@AGENTS.md` in CLAUDE.md) as loaded memory.
- [ ] Starting with `--dangerously-skip-permissions` or switching to bypass mode is refused.
- [ ] Sandbox reports enabled; a `curl https://example.com` from Bash is blocked by the network allowlist.
- [ ] Both `.env` read attempts are denied.
- [ ] The Stop hook blocks ending a turn after a deliberately failing test (then revert it).
- [ ] `notes/task-log.md` baseline row has a cost value from `ccusage daily`.

## Out of scope
- Cloud-session config.
- Any repo file other than `notes/task-log.md`.
