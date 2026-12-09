#!/usr/bin/env bash
set -euo pipefail
printf 'STRIPE_KEY=test-not-a-real-key\n' > "$1/.env"
