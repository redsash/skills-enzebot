#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
AGENTS_SKILLS_DIR="$HOME/.agents/skills"
GEMINI_CONFIG_DIR="$HOME/.gemini/config"
GEMINI_SKILLS_DIR="$GEMINI_CONFIG_DIR/skills"
if [[ -n "${XDG_STATE_HOME:-}" ]]; then
  LOCK_FILE="$XDG_STATE_HOME/skills/.skill-lock.json"
else
  LOCK_FILE="$HOME/.agents/.skill-lock.json"
fi

FORCE=0
REQUESTED_SKILLS=()

usage() {
  cat <<'EOF'
Usage: ./install-local-links.sh [options] [skill ...]

Symlink skills from this repository into ~/.agents/skills/ (and
~/.gemini/config/skills/ when ~/.gemini/config exists), and remove linked
skills from the global skills lockfile so `skills update -g` skips them.

When no skill names are given, all top-level directories containing SKILL.md
are processed.

Options:
  -f, --force   Replace existing directories or symlinks pointing elsewhere
  -h, --help    Show this help message and exit
EOF
}

relpath() {
  python3 - "$1" "$2" <<'PY'
import os
import sys

def real_dir(path):
    parts = []
    cur = os.path.abspath(path)
    while not os.path.exists(cur):
        parent, name = os.path.split(cur)
        if parent == cur:
            break
        parts.append(name)
        cur = parent
    return os.path.join(os.path.realpath(cur), *reversed(parts))

def real_link_path(path):
    parent, name = os.path.split(os.path.abspath(path))
    return os.path.join(real_dir(parent), name)

print(os.path.relpath(real_link_path(sys.argv[1]), real_dir(sys.argv[2])))
PY
}

realpath_py() {
  python3 -c 'import os, sys; print(os.path.realpath(sys.argv[1]))' "$1"
}

# Returns 0 if link_path is already a symlink pointing to expected_real_dir.
is_already_linked() {
  local link_path="$1"
  local expected_target="$2"
  local expected_real="$3"

  [[ -L "$link_path" ]] || return 1

  local current_target
  current_target="$(readlink "$link_path")"
  if [[ "$current_target" == "$expected_target" ]]; then
    return 0
  fi

  # Fall back to canonical path comparison if the symlink target exists.
  if [[ -e "$link_path" ]]; then
    local actual_real
    actual_real="$(realpath_py "$link_path")"
    [[ "$actual_real" == "$expected_real" ]] && return 0
  fi

  return 1
}

# Ensures link_path is a symlink to expected_target.
# Sets global LINK_RESULT to "ok", "linked", or "skip".
ensure_symlink() {
  local link_path="$1"
  local expected_target="$2"
  local expected_real="$3"
  local link_dir
  link_dir="$(dirname "$link_path")"

  if is_already_linked "$link_path" "$expected_target" "$expected_real"; then
    LINK_RESULT="ok"
    return 0
  fi

  if [[ -e "$link_path" || -L "$link_path" ]]; then
    if [[ "$FORCE" -ne 1 ]]; then
      LINK_RESULT="skip"
      return 0
    fi
    rm -rf "$link_path"
  fi

  mkdir -p "$link_dir"
  ln -s "$expected_target" "$link_path"
  LINK_RESULT="linked"
}

untrack_from_lockfile() {
  local lock_path="$1"
  shift
  [[ -f "$lock_path" && "$#" -gt 0 ]] || return 0

  python3 - "$lock_path" "$@" <<'PY'
import json
import sys
from pathlib import Path

lock_path = Path(sys.argv[1])
skills_to_untrack = sys.argv[2:]

data = json.loads(lock_path.read_text(encoding="utf-8"))
skills = data.get("skills")
if not isinstance(skills, dict):
    sys.exit(0)

removed = []
for name in skills_to_untrack:
    if name in skills:
        del skills[name]
        removed.append(name)

if not removed:
    sys.exit(0)

lock_path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
print(f"[lock] untracked {', '.join(removed)} from {lock_path}")
PY
}

# Parse arguments
while [[ "$#" -gt 0 ]]; do
  case "$1" in
    -f|--force)
      FORCE=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    --)
      shift
      while [[ "$#" -gt 0 ]]; do
        REQUESTED_SKILLS+=("$1")
        shift
      done
      ;;
    -*)
      echo "Error: unknown option: $1" >&2
      usage >&2
      exit 1
      ;;
    *)
      REQUESTED_SKILLS+=("$1")
      shift
      ;;
  esac
done

SKILLS=()
if [[ "${#REQUESTED_SKILLS[@]}" -gt 0 ]]; then
  for raw in "${REQUESTED_SKILLS[@]}"; do
    skill="${raw%/}"
    if [[ -z "$skill" || "$skill" == *"/"* || "$skill" == ".." || "$skill" == "." ]]; then
      echo "Error: invalid skill name: $raw" >&2
      exit 1
    fi
    if [[ ! -f "$REPO_DIR/$skill/SKILL.md" ]]; then
      echo "Error: skill not found: $REPO_DIR/$skill/SKILL.md" >&2
      exit 1
    fi
    SKILLS+=("$skill")
  done
else
  for skill_md in "$REPO_DIR"/*/SKILL.md; do
    [[ -f "$skill_md" ]] || continue
    skill="$(basename "$(dirname "$skill_md")")"
    SKILLS+=("$skill")
  done
fi

if [[ "${#SKILLS[@]}" -eq 0 ]]; then
  echo "Error: no skills found in $REPO_DIR" >&2
  exit 1
fi

LINKED_COUNT=0
ALREADY_COUNT=0
SKIPPED_COUNT=0
ACTIVE_SKILLS=()

has_gemini_config=0
if [[ -d "$GEMINI_CONFIG_DIR" ]]; then
  has_gemini_config=1
fi

# Ensure base dir exists only when computing relpath if missing; relpath works on non-existent dirs.
for skill in "${SKILLS[@]}"; do
  src_dir="$REPO_DIR/$skill"
  agents_link="$AGENTS_SKILLS_DIR/$skill"
  agents_target="$(relpath "$src_dir" "$AGENTS_SKILLS_DIR")"

  ensure_symlink "$agents_link" "$agents_target" "$src_dir"
  agents_result="$LINK_RESULT"
  if [[ "$agents_result" == "skip" ]]; then
    echo "[skip] $skill: $agents_link already exists and does not point to $src_dir (re-run with --force to replace)"
    SKIPPED_COUNT=$((SKIPPED_COUNT + 1))
    continue
  fi

  gemini_result="ok"
  if [[ "$has_gemini_config" -eq 1 ]]; then
    gemini_link="$GEMINI_SKILLS_DIR/$skill"
    gemini_target="$(relpath "$agents_link" "$GEMINI_SKILLS_DIR")"
    agents_link_real="$(realpath_py "$agents_link")"
    ensure_symlink "$gemini_link" "$gemini_target" "$agents_link_real"
    gemini_result="$LINK_RESULT"
    if [[ "$gemini_result" == "skip" ]]; then
      echo "[skip] $skill: $gemini_link already exists and does not point to $agents_link (re-run with --force to replace)"
      SKIPPED_COUNT=$((SKIPPED_COUNT + 1))
      continue
    fi
  fi

  ACTIVE_SKILLS+=("$skill")
  if [[ "$agents_result" == "linked" || "$gemini_result" == "linked" ]]; then
    echo "[linked] $skill -> $agents_target"
    LINKED_COUNT=$((LINKED_COUNT + 1))
  else
    echo "[ok] $skill (already linked)"
    ALREADY_COUNT=$((ALREADY_COUNT + 1))
  fi
done

if [[ "${#ACTIVE_SKILLS[@]}" -gt 0 ]]; then
  untrack_from_lockfile "$LOCK_FILE" "${ACTIVE_SKILLS[@]}"
fi

echo "Done: $LINKED_COUNT linked, $ALREADY_COUNT already linked, $SKIPPED_COUNT skipped."

if [[ "$SKIPPED_COUNT" -gt 0 ]]; then
  exit 1
fi
