#!/usr/bin/env bash
# Stop: Claude cannot end a turn while `make check` is red.
# Exit 2 blocks the stop and feeds the tail of the log back to Claude.
set -uo pipefail
cd "$CLAUDE_PROJECT_DIR" || exit 0
log="${TMPDIR:-/tmp}/dlite-check.log"
make check >"$log" 2>&1 || { tail -40 "$log" >&2; exit 2; }
