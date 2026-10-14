#!/usr/bin/env bash
# PostToolUse: format and lint the Python file Claude just edited.
# Exit 2 feeds unfixable lint errors back to Claude.
set -uo pipefail
f=$(jq -r '.tool_input.file_path // empty')
[[ "$f" == *.py && -f "$f" ]] || exit 0
cd "$CLAUDE_PROJECT_DIR" || exit 0
uv run --frozen ruff format -q "$f"
if ! out=$(uv run --frozen ruff check --fix -q "$f" 2>&1); then
  echo "$out" >&2
  exit 2
fi
