#!/usr/bin/env bash
# CLV-Tracker cron wrapper.  ARG: open|close
set -euo pipefail
cd "$(dirname "$0")"
exec python3 capture.py "${1:-close}"
