#!/usr/bin/env bash
# Install the motionist + motionist-audit skills without the plugin system.
#
#   ./install.sh                         personal install for Claude Code:
#                                        ~/.claude/skills/{motionist,motionist-audit}
#                                        + always-on block in ~/.claude/CLAUDE.md
#   ./install.sh --project DIR           project install (any agent):
#                                        DIR/.claude/skills/... + always-on block in DIR/AGENTS.md
#                                        + "@AGENTS.md" import in DIR/CLAUDE.md (Claude Code)
#        [--cursor] [--copilot] [--gemini] [--windsurf]
#                                        also write the block for those agents in DIR
#   ./install.sh --uninstall [--project DIR] [--cursor ...]
#   ./install.sh --dry-run ...           show what would change
#
# Every edit of an existing file is idempotent (content between
# <!-- motionist:begin --> and <!-- motionist:end --> is replaced) and the
# original file is backed up once as FILE.bak-motionist.
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILLS=(motionist motionist-audit)
OLD_SKILLS=(app-motion-design motion-audit)   # names before the Motionist rename, cleaned up automatically
PROJECT=""
UNINSTALL=0
DRY=0
EXTRA=()

while [[ $# -gt 0 ]]; do
  case "$1" in
    --project) PROJECT="${2:?--project needs a directory}"; shift 2 ;;
    --uninstall) UNINSTALL=1; shift ;;
    --dry-run) DRY=1; shift ;;
    --cursor|--copilot|--gemini|--windsurf) EXTRA+=("${1#--}"); shift ;;
    -h|--help) sed -n '2,20p' "$0"; exit 0 ;;
    *) echo "Unknown option: $1" >&2; exit 2 ;;
  esac
done

run() { if [[ $DRY -eq 1 ]]; then echo "[dry-run] $*"; else "$@"; fi; }

# upsert_block FILE CONTENT_FILE [PREFIX_FILE]
# Replace or append the marked block in FILE with CONTENT_FILE (which already contains markers).
upsert_block() {
  local file="$1" content="$2" prefix="${3:-}"
  if [[ -L "$file" ]]; then
    echo "skip $file (symlink - edit its target instead)"; return
  fi
  if [[ $DRY -eq 1 ]]; then echo "[dry-run] update block in $file"; return; fi
  mkdir -p "$(dirname "$file")"
  if [[ -f "$file" && ! -f "$file.bak-motionist" ]]; then cp "$file" "$file.bak-motionist"; fi
  python3 - "$file" "$content" "$prefix" <<'PY'
import os, re, sys
path, content_path, prefix_path = sys.argv[1], sys.argv[2], sys.argv[3]
block = open(content_path, encoding="utf-8").read().strip() + "\n"
text = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
pat = re.compile(r"<!-- (?:motionist|app-motion-design):begin -->.*?<!-- (?:motionist|app-motion-design):end -->\n?", re.S)
if pat.search(text):
    text = pat.sub(lambda _: block, text)
else:
    if not text and prefix_path:
        text = open(prefix_path, encoding="utf-8").read()
    text = (text.rstrip("\n") + "\n\n" if text.strip() else text) + block
open(path, "w", encoding="utf-8").write(text)
PY
  echo "updated $file"
}

remove_block() {
  local file="$1"
  [[ -f "$file" && ! -L "$file" ]] || return 0
  if [[ $DRY -eq 1 ]]; then echo "[dry-run] remove block from $file"; return; fi
  python3 - "$file" <<'PY'
import re, sys
p = sys.argv[1]
t = open(p, encoding="utf-8").read()
t2 = re.sub(r"\n*<!-- (?:motionist|app-motion-design):begin -->.*?<!-- (?:motionist|app-motion-design):end -->\n?", "\n", t, flags=re.S)
open(p, "w", encoding="utf-8").write(t2.strip("\n") + ("\n" if t2.strip() else ""))
PY
  echo "cleaned $file"
}

remove_old_skills() {   # $1 = skills dir; drops copies installed under the pre-rename names
  for s in "${OLD_SKILLS[@]}"; do
    if [[ -d "$1/$s" ]]; then run rm -rf "$1/$s"; echo "removed old $1/$s"; fi
  done
}

copy_skills() {
  local dest="$1"
  run mkdir -p "$dest"
  remove_old_skills "$dest"
  for s in "${SKILLS[@]}"; do
    run rm -rf "$dest/$s"
    run cp -R "$SRC/skills/$s" "$dest/$s"
    echo "installed $dest/$s"
  done
}

render_agents_block() {   # $1 = skills dir as seen from the project root
  local out; out="$(mktemp)"
  sed "s#{{SKILLS_DIR}}#$1#g" "$SRC/templates/agents-block.md" > "$out"
  echo "$out"
}

TMPFILES=()
cleanup() { for f in "${TMPFILES[@]:-}"; do if [[ -n "$f" ]]; then rm -f "$f"; fi; done; return 0; }
trap cleanup EXIT

if [[ -z "$PROJECT" ]]; then
  # ---------------- personal install (Claude Code) ----------------
  DEST="$HOME/.claude/skills"
  MEMORY="$HOME/.claude/CLAUDE.md"
  if [[ $UNINSTALL -eq 1 ]]; then
    for s in "${SKILLS[@]}"; do run rm -rf "$DEST/$s"; echo "removed $DEST/$s"; done
    remove_old_skills "$DEST"
    remove_block "$MEMORY"
    exit 0
  fi
  copy_skills "$DEST"
  BLOCK="$(mktemp)"; TMPFILES+=("$BLOCK")
  {
    echo "<!-- motionist:begin -->"
    cat "$SRC/hooks/always-on.md"
    echo "Skills: ~/.claude/skills/motionist (doctrine) and ~/.claude/skills/motionist-audit (/motionist-audit)."
    echo "<!-- motionist:end -->"
  } > "$BLOCK"
  upsert_block "$MEMORY" "$BLOCK"
  echo "Done. Start a new Claude Code session; run /motionist-audit to audit a project."
  exit 0
fi

# ---------------- project install (any agent) ----------------
[[ -d "$PROJECT" ]] || { echo "No such directory: $PROJECT" >&2; exit 2; }
PROJECT="$(cd "$PROJECT" && pwd)"

if [[ $UNINSTALL -eq 1 ]]; then
  for s in "${SKILLS[@]}"; do run rm -rf "$PROJECT/.claude/skills/$s"; echo "removed $PROJECT/.claude/skills/$s"; done
  remove_old_skills "$PROJECT/.claude/skills"
  remove_block "$PROJECT/AGENTS.md"
  remove_block "$PROJECT/CLAUDE.md"
  for e in "${EXTRA[@]:-}"; do
    case "$e" in
      cursor) run rm -f "$PROJECT/.cursor/rules/motionist.mdc" "$PROJECT/.cursor/rules/app-motion-design.mdc" ;;
      windsurf) run rm -f "$PROJECT/.windsurf/rules/motionist.md" "$PROJECT/.windsurf/rules/app-motion-design.md" ;;
      copilot) remove_block "$PROJECT/.github/copilot-instructions.md" ;;
      gemini) remove_block "$PROJECT/GEMINI.md" ;;
    esac
  done
  exit 0
fi

copy_skills "$PROJECT/.claude/skills"
AGENTS_BLOCK="$(render_agents_block ".claude/skills")"; TMPFILES+=("$AGENTS_BLOCK")
upsert_block "$PROJECT/AGENTS.md" "$AGENTS_BLOCK"

# Claude Code reads CLAUDE.md: import AGENTS.md unless it already does.
if [[ -L "$PROJECT/CLAUDE.md" ]]; then
  echo "skip CLAUDE.md (symlink, presumably to AGENTS.md)"
elif ! grep -qs '^@AGENTS.md' "$PROJECT/CLAUDE.md"; then
  IMPORT="$(mktemp)"; TMPFILES+=("$IMPORT")
  printf '<!-- motionist:begin -->\n@AGENTS.md\n<!-- motionist:end -->\n' > "$IMPORT"
  upsert_block "$PROJECT/CLAUDE.md" "$IMPORT"
fi

for e in "${EXTRA[@]:-}"; do
  case "$e" in
    cursor)
      F="$PROJECT/.cursor/rules/motionist.mdc"
      if [[ $DRY -eq 1 ]]; then echo "[dry-run] write $F"; else
        mkdir -p "$(dirname "$F")"; rm -f "$PROJECT/.cursor/rules/app-motion-design.mdc"
        { printf -- '---\ndescription: Metrolist-grade motion and UI/UX standard for all user-facing UI work\nalwaysApply: true\n---\n\n'; cat "$AGENTS_BLOCK"; } > "$F"
        echo "wrote $F"
      fi ;;
    windsurf)
      F="$PROJECT/.windsurf/rules/motionist.md"
      if [[ $DRY -eq 1 ]]; then echo "[dry-run] write $F"; else
        mkdir -p "$(dirname "$F")"; rm -f "$PROJECT/.windsurf/rules/app-motion-design.md"
        { printf -- '---\ntrigger: always_on\n---\n\n'; cat "$AGENTS_BLOCK"; } > "$F"
        echo "wrote $F"
      fi ;;
    copilot) upsert_block "$PROJECT/.github/copilot-instructions.md" "$AGENTS_BLOCK" ;;
    gemini) upsert_block "$PROJECT/GEMINI.md" "$AGENTS_BLOCK" ;;
  esac
done

echo "Done. Agents now load the standard from AGENTS.md; Claude Code also gets /motionist-audit."
