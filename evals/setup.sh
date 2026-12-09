#!/usr/bin/env bash
# Build one isolated eval run: <rundir>/repo (fixture as a git repo), <rundir>/skill/ (the arm's skill folder), <rundir>/tmp.
#   setup.sh <case> <old|new|none> <rundir>      case is a skill name, optionally with a suffix: commit, commit-hard
set -euo pipefail

case_name="$1" arm="$2" run="$3"
skill="${case_name%-hard}"; skill="${skill%%--*}"  # no-slop--subtle-hard is a second case for no-slop
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo_root="$(cd "$here/.." && pwd)"
case_dir="$here/$case_name"

# The "old" arm is the first committed version of each skill, under its old name.
declare -A OLD=(
  [commit]="28bdff0:skills/commit/SKILL.md"
  [ship]="28bdff0:skills/ship/SKILL.md"
  [premise]="28bdff0:skills/attack-the-premise/SKILL.md"
  [handoff]="28bdff0:skills/session-handoff/SKILL.md"
  [issue]="28bdff0:skills/do-issue/SKILL.md"
  [orchestrate]="28bdff0:skills/orchestrate/SKILL.md"
  [moonshot]="2648942:skills/moonshot/SKILL.md"
  [moonify]="2648942:skills/make-moonshot/SKILL.md"
  [polish]="28bdff0:skills/web-persona-study/SKILL.md"
  [no-slop]="dir:no-slop-hard/old"  # first version: the earlier no-ai-slop skill, kept inside the fixture
)

[[ $arm == old || $arm == new || $arm == none || $arm == var ]] || { echo "arm must be old, new, none or var" >&2; exit 2; }
[[ -n ${OLD[$skill]:-} && -d $case_dir ]] || { echo "unknown case: $case_name" >&2; exit 2; }
case "$(realpath -m "$run")" in /|"$HOME"|"$repo_root"*|"$PWD") echo "refusing rundir $run" >&2; exit 2 ;; esac
# Fixture commits must not depend on the machine's global git config (signing, hooks).
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1

rm -rf "$run"
mkdir -p "$run/skill" "$run/tmp"
# Copy the whole skill folder so references and scripts the skill points to exist. "none" gets no skill.
if [[ $arm == old && ${OLD[$skill]} == dir:* ]]; then
  cp -r "$here/${OLD[$skill]#dir:}/." "$run/skill/"
elif [[ $arm == old ]]; then
  sha="${OLD[$skill]%%:*}"
  dir="$(dirname "${OLD[$skill]#*:}")"
  git -C "$repo_root" archive "$sha" "$dir" | tar -x -C "$run/skill" --strip-components=2
elif [[ $arm == new ]]; then
  cp -r "$repo_root/skills/$skill/." "$run/skill/"
elif [[ $arm == var ]]; then  # a candidate skill folder raced from outside skills/
  [[ -f ${SKILL_DIR:-}/SKILL.md ]] || { echo "var needs SKILL_DIR with a SKILL.md" >&2; exit 2; }
  cp -r "$SKILL_DIR/." "$run/skill/"
fi

if [[ -d $case_dir/base ]]; then
  cp -r "$case_dir/base" "$run/repo"
  git -C "$run/repo" init -q -b main
  git -C "$run/repo" config user.name "Test Owner"
  git -C "$run/repo" config user.email "owner@example.com"
  git -C "$run/repo" add -A
  git -C "$run/repo" commit -qm "Initial version"
  [[ -d $case_dir/work ]] && cp -r "$case_dir/work/." "$run/repo/"
  [[ -x $case_dir/prepare.sh ]] && "$case_dir/prepare.sh" "$run/repo"
fi
echo "ready: $run"
