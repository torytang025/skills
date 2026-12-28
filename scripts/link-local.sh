#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TARGET_DIR="${1:-$HOME/.agents/skills}"

mkdir -p "$TARGET_DIR"

count=0
for skill_dir in "$REPO_ROOT"/skills/*/; do
  [ -f "${skill_dir}SKILL.md" ] || continue
  name="$(basename "$skill_dir")"
  dest="$TARGET_DIR/$name"
  if [ -L "$dest" ] || [ -e "$dest" ]; then
    echo "Skipping existing: $dest"
    continue
  fi
  ln -s "${skill_dir%/}" "$dest"
  echo "Linked: $dest -> ${skill_dir%/}"
  count=$((count + 1))
done

echo "Done ($count new link(s) created in $TARGET_DIR)."
