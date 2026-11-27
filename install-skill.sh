#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_SRC="$SCRIPT_DIR/skills/scopegate/SKILL.md"

TARGETS=(
  "${HOME}/.agents/skills/scopegate"
  "${HOME}/.gemini/antigravity-cli/skills/scopegate"
  "${HOME}/.claude/skills/scopegate"
)

for dir in "${TARGETS[@]}"; do
  parent="$(dirname "$dir")"
  if [[ -d "$(dirname "$parent")" || "$dir" == "${HOME}/.agents/skills/scopegate" ]]; then
    mkdir -p "$dir"
    cp "$SKILL_SRC" "$dir/SKILL.md"
    echo "Installed scopegate skill -> $dir/SKILL.md"
  fi
done
