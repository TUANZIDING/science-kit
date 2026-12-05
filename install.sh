#!/usr/bin/env bash
# Fallback installer: copies the plugin to ~/.science-kit and links each skill
# into the skill folders that Claude Code, Codex and other agents scan.
# Prefer the marketplace install (see README) when your agent supports plugins.
set -euo pipefail

SRC="$(cd "$(dirname "$0")" && pwd)/plugins/science-kit"
DEST="${SCIENCE_KIT_HOME:-$HOME/.science-kit}"

rm -rf "$DEST"
mkdir -p "$DEST"
cp -R "$SRC/." "$DEST/"
chmod +x "$DEST/scripts/scitools.py"

for target in "$HOME/.claude/skills" "$HOME/.codex/skills" "$HOME/.agents/skills"; do
  mkdir -p "$target"
  for skill in "$DEST"/skills/*/; do
    name="$(basename "$skill")"
    ln -sfn "${skill%/}" "$target/$name"
  done
  echo "linked skills -> $target"
done

echo "Installed to $DEST"
echo "Try: python3 $DEST/scripts/scitools.py paper 10.1038/nature12373"
