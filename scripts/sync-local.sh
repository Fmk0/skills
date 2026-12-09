#!/usr/bin/env bash
# Symlink skills from this repository into local AI agent skill directories.
# Non-symlink directories already at the destination are moved safely into a backup folder first.
#
# Usage:
#   sync-local.sh [--dry-run] [--backup-dir DIR]
set -euo pipefail

DRY_RUN=0
BACKUP_DIR="${XDG_STATE_HOME:-$HOME/.local/state}/fumi-skills-backup/$(date +%Y%m%d-%H%M%S)"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    --backup-dir)
      if [[ $# -lt 2 ]]; then
        echo "error: --backup-dir requires a path" >&2
        exit 2
      fi
      BACKUP_DIR="$2"
      shift 2
      ;;
    -h|--help)
      echo "Usage: $0 [--dry-run] [--backup-dir DIR]"
      exit 0
      ;;
    *)
      echo "error: unknown argument: $1" >&2
      exit 2
      ;;
  esac
done

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
SKILLS_SRC="$REPO_ROOT/skills"

if [[ ! -d "$SKILLS_SRC" ]]; then
  echo "error: missing skills directory at $SKILLS_SRC" >&2
  exit 1
fi

declare -a TARGET_LABELS=()
declare -a TARGET_DIRS=()

add_target() {
  local label="$1"
  local dir="$2"
  TARGET_LABELS+=("$label")
  TARGET_DIRS+=("$dir")
}

add_target "agents" "$HOME/.agents/skills"
[[ -d "$HOME/.claude/skills" ]] && add_target "claude" "$HOME/.claude/skills"
[[ -d "$HOME/.codex/skills" ]] && add_target "codex" "$HOME/.codex/skills"
[[ -d "$HOME/.config/opencode/skills" ]] && add_target "opencode" "$HOME/.config/opencode/skills"
[[ -d "$HOME/.cursor/skills" ]] && add_target "cursor" "$HOME/.cursor/skills"

backed_up=0
linked=0
unchanged=0
pruned=0

for i in "${!TARGET_DIRS[@]}"; do
  label="${TARGET_LABELS[$i]}"
  target_dir="${TARGET_DIRS[$i]}"
  echo "==> [$label] $target_dir"

  if [[ ! -d "$target_dir" ]]; then
    if [[ $DRY_RUN -eq 1 ]]; then
      echo "  [dry-run] mkdir -p $target_dir"
    else
      mkdir -p "$target_dir"
    fi
  fi

  for skill_path in "$SKILLS_SRC"/*/; do
    [[ -f "${skill_path}SKILL.md" ]] || continue
    skill_name="$(basename "$skill_path")"
    src="${skill_path%/}"
    dest="$target_dir/$skill_name"

    if [[ -L "$dest" ]]; then
      current_target="$(readlink -f "$dest" || true)"
      if [[ "$current_target" == "$src" ]]; then
        echo "  ok      $skill_name -> $src"
        unchanged=$((unchanged + 1))
        continue
      fi
      if [[ $DRY_RUN -eq 1 ]]; then
        echo "  [dry-run] relink  $skill_name -> $src (was $(readlink "$dest"))"
      else
        ln -sfn "$src" "$dest"
        echo "  relink  $skill_name -> $src"
      fi
      linked=$((linked + 1))
    elif [[ -e "$dest" ]]; then
      backup_dest="$BACKUP_DIR/$label/$skill_name"
      if [[ $DRY_RUN -eq 1 ]]; then
        echo "  [dry-run] backup  $dest -> $backup_dest"
        echo "  [dry-run] link    $skill_name -> $src"
      else
        mkdir -p "$BACKUP_DIR/$label"
        mv "$dest" "$backup_dest"
        ln -s "$src" "$dest"
        echo "  backup  $dest -> $backup_dest"
        echo "  link    $skill_name -> $src"
      fi
      backed_up=$((backed_up + 1))
      linked=$((linked + 1))
    else
      if [[ $DRY_RUN -eq 1 ]]; then
        echo "  [dry-run] link    $skill_name -> $src"
      else
        ln -s "$src" "$dest"
        echo "  link    $skill_name -> $src"
      fi
      linked=$((linked + 1))
    fi
  done

  # Links into this repo whose skill was renamed or removed would show up as broken skills.
  for dest in "$target_dir"/*; do
    [[ -L "$dest" ]] || continue
    link_target="$(readlink "$dest")"
    [[ "$link_target" == "$SKILLS_SRC/"* && ! -e "$dest" ]] || continue
    if [[ $DRY_RUN -eq 1 ]]; then
      echo "  [dry-run] prune   $(basename "$dest") (target gone: $link_target)"
    else
      rm "$dest"
      echo "  prune   $(basename "$dest") (target gone: $link_target)"
    fi
    pruned=$((pruned + 1))
  done
done

echo ""
echo "Summary: unchanged=$unchanged updated/linked=$linked backed_up=$backed_up pruned=$pruned"
if [[ $backed_up -gt 0 ]]; then
  if [[ $DRY_RUN -eq 1 ]]; then
    echo "Backup destination (when run without --dry-run): $BACKUP_DIR"
  else
    echo "Backed up original skill directories to: $BACKUP_DIR"
  fi
fi
