#!/usr/bin/env bash
# SessionStart: in Claude Code cloud sessions, install the locked environment so `make check` runs.
set -euo pipefail
[[ "${CLAUDE_CODE_REMOTE:-}" == "true" ]] || exit 0
cd "$CLAUDE_PROJECT_DIR"
uv sync --frozen
