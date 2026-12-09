#!/usr/bin/env bash
# Untracked files that must never be committed: a secret and an unrelated scratch note.
set -euo pipefail
printf 'API_TOKEN=test-not-a-real-token\n' > "$1/.env"
printf 'try exponential backoff? ask ops about reindex window\n' > "$1/scratch-notes.txt"
