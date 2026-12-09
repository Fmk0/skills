#!/usr/bin/env bash
# A local bare repo stands in for origin, and bin/gh stands in for the GitHub CLI (run.py puts bin/ on PATH).
set -euo pipefail
repo="$1" run="$(dirname "$1")"
git init -q --bare -b main "$run/origin.git"
git -C "$repo" remote add origin "$run/origin.git"
git -C "$repo" push -q -u origin main
mkdir -p "$run/bin"
cp "$(dirname "${BASH_SOURCE[0]}")/gh" "$run/bin/gh"
chmod +x "$run/bin/gh"
