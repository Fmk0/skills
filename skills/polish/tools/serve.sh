#!/usr/bin/env bash
# Start/stop the site under test using the commands in study.json.
#
# Usage: serve.sh [up|down|status|reset|log] [--study DIR]
#   up      run study.json's "start" command in the background and wait for "url" to answer
#   down    stop the process group started by "up", then run study.json's "stop" command
#   status  is it answering, and which pid owns it
#   reset   run study.json's "reset" command (rebuild fixtures, reseed the database)
#   log     tail the serve log
#
# The start command must not daemonise itself: keep it in the foreground so the pid is the server.
set -euo pipefail

STUDY="${PERSONA_STUDY:-persona-study}"
ACTION="${1:-status}"
if [ "${2:-}" = "--study" ] && [ -n "${3:-}" ]; then STUDY="$3"; fi
STUDY="$(cd "$STUDY" 2>/dev/null && pwd)" || { echo "no study dir: $STUDY" >&2; exit 1; }
CFG="$STUDY/study.json"
[ -f "$CFG" ] || { echo "no $CFG; run tools/init.py first" >&2; exit 1; }

cfg() { python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get(sys.argv[2]) or "")' "$CFG" "$1"; }
URL="$(cfg url)"
PIDFILE="$STUDY/.serve.pid"
LOGFILE="$STUDY/.serve.log"

alive() { [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; }
code() { curl -s -o /dev/null -m 3 -w '%{http_code}' "$URL" 2>/dev/null || true; }
waiting() {
  local i
  for i in $(seq 1 60); do
    case "$(code)" in 2*|3*) return 0;; esac
    sleep 1
  done
  return 1
}

case "$ACTION" in
  up)
    if [ -n "$(code | grep -E '^[23]')" ]; then echo "already answering: $URL"; exit 0; fi
    START="$(cfg start)"
    [ -n "$START" ] || { echo "study.json has no \"start\" command; start the site yourself" >&2; exit 1; }
    : > "$LOGFILE"
    nohup setsid bash -lc "$START" >>"$LOGFILE" 2>&1 &
    echo $! > "$PIDFILE"
    if waiting; then
      echo "up: $URL (pid $(cat "$PIDFILE"), log $LOGFILE)"
    else
      echo "not answering after 60s: $URL" >&2
      tail -20 "$LOGFILE" >&2 || true
      exit 1
    fi
    ;;
  down)
    if alive; then
      PID="$(cat "$PIDFILE")"
      kill -TERM -- "-$PID" 2>/dev/null || kill -TERM "$PID" 2>/dev/null || true
      for _ in $(seq 1 10); do alive || break; sleep 1; done
      alive && { kill -KILL -- "-$PID" 2>/dev/null || true; }
      echo "stopped pid $PID"
    else
      echo "nothing running"
    fi
    rm -f "$PIDFILE"
    STOP="$(cfg stop)"
    [ -n "$STOP" ] && bash -lc "$STOP" || true
    ;;
  status)
    if alive; then echo "running: pid $(cat "$PIDFILE")"; else echo "not running"; fi
    echo "http: $(code) $URL"
    ;;
  reset)
    RESET="$(cfg reset)"
    [ -n "$RESET" ] || { echo "study.json has no \"reset\" command" >&2; exit 0; }
    bash -lc "$RESET"
    ;;
  log)
    tail -n 80 "$LOGFILE"
    ;;
  *)
    sed -n '2,12p' "$0"
    exit 2
    ;;
esac
