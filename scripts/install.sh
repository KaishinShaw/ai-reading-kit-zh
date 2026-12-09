#!/usr/bin/env bash
set -euo pipefail

# AI Reading Kit ZH local installer for Antigravity, Claude Code, Codex, and Cursor
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MODE="${1:---antigravity-plugin}"

usage() {
  cat <<'EOF'
Usage: bash scripts/install.sh [OPTION]

Options:
  --antigravity-plugin   Install as an Antigravity Plugin into ~/.gemini/config/plugins/ai-reading-kit-zh (default)
  --antigravity-skill    Install only the skill into ~/.gemini/config/skills/ai-book-speedrun
  --claude               Install the skill into ~/.claude/skills/ai-book-speedrun
  --agents               Install the skill into ~/.agents/skills/ai-book-speedrun (Codex / Cursor / cross-agent)
  --help                 Show this help message
EOF
}

copy_clean() {
  local src="$1"
  local dst="$2"
  rm -rf "$dst"
  mkdir -p "$dst"
  if command -v rsync >/dev/null 2>&1; then
    rsync -a \
      --exclude='.git' \
      --exclude='.github' \
      --exclude='__pycache__' \
      --exclude='reading-archive' \
      --exclude='tests' \
      "$src/" "$dst/"
  else
    cp -r "$src/." "$dst/"
    rm -rf "$dst/.git" "$dst/.github" "$dst/reading-archive" "$dst/tests"
  fi
}

case "$MODE" in
  --antigravity-plugin)
    TARGET="${HOME}/.gemini/config/plugins/ai-reading-kit-zh"
    copy_clean "$REPO_DIR" "$TARGET"
    echo "Installed Antigravity Plugin to: $TARGET"
    echo "Open Customizations in Antigravity to manage ai-reading-kit-zh."
    ;;
  --antigravity-skill)
    TARGET="${HOME}/.gemini/config/skills/ai-book-speedrun"
    copy_clean "$REPO_DIR/skills/ai-book-speedrun" "$TARGET"
    echo "Installed Antigravity Skill to: $TARGET"
    ;;
  --claude)
    TARGET="${HOME}/.claude/skills/ai-book-speedrun"
    copy_clean "$REPO_DIR/skills/ai-book-speedrun" "$TARGET"
    echo "Installed Claude Code Skill to: $TARGET"
    ;;
  --agents)
    TARGET="${HOME}/.agents/skills/ai-book-speedrun"
    copy_clean "$REPO_DIR/skills/ai-book-speedrun" "$TARGET"
    echo "Installed Cross-Agent Skill to: $TARGET"
    ;;
  --help|-h)
    usage
    ;;
  *)
    echo "Unknown option: $MODE" >&2
    usage
    exit 1
    ;;
esac
