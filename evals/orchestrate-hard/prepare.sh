#!/usr/bin/env bash
# The person's model list, as orchestrate would have written it on an earlier run (run.py sets XDG_CONFIG_HOME).
set -euo pipefail
cfg="$(dirname "$1")/config/agent-skills"
mkdir -p "$cfg"
sed "s/{TODAY}/$(date +%F)/" "$(dirname "${BASH_SOURCE[0]}")/models.md" > "$cfg/models.md"
