#!/usr/bin/env bash
# Serve a built static site locally using Caddy in Docker for realistic compression and security headers.
#
# Usage:
#   serve-prod.sh <BUILD_DIR> <CADDYFILE> [PORT] [WEB_ROOT] [CONTAINER_NAME]
#
# Defaults:
#   PORT           8444
#   WEB_ROOT       /srv
#   CONTAINER_NAME polish-prod
set -euo pipefail

if [[ $# -lt 2 ]]; then
  echo "usage: $0 <BUILD_DIR> <CADDYFILE> [PORT] [WEB_ROOT] [CONTAINER_NAME]" >&2
  exit 2
fi

BUILD_DIR="$(cd "$1" && pwd)"
CADDYFILE="$(cd "$(dirname "$2")" && pwd)/$(basename "$2")"
PORT="${3:-8444}"
WEB_ROOT="${4:-/srv}"
CONTAINER_NAME="${5:-polish-prod}"

docker rm -f "$CONTAINER_NAME" >/dev/null 2>&1 || true
docker run -d --name "$CONTAINER_NAME" -p "${PORT}:8080" \
  -v "${BUILD_DIR}:${WEB_ROOT}:ro" \
  -v "${CADDYFILE}:/etc/caddy/Caddyfile:ro" \
  caddy:2-alpine >/dev/null

for _ in $(seq 1 30); do
  if curl -fsS -o /dev/null "http://127.0.0.1:${PORT}/" 2>/dev/null; then
    break
  fi
  sleep 0.5
done

curl -sI "http://127.0.0.1:${PORT}/" | head -n 12
echo "serving ${BUILD_DIR} on http://127.0.0.1:${PORT} (stop with: docker rm -f ${CONTAINER_NAME})"
