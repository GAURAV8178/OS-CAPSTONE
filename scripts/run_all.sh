#!/usr/bin/env bash
# One-shot demo: tests -> full analysis -> charts & traces.
cd "$(dirname "$0")/.." || exit 1
PY=$(command -v python3 || command -v python)
echo "=== [1/3] Unit tests ===";        "$PY" -m unittest discover -s tests 2>&1 | tail -n 4
echo "=== [2/3] System information ==="; "$PY" main.py sysinfo
echo "=== [3/3] Full analysis ===";      "$PY" main.py all
echo; echo "Done. See outputs/ (charts, traces, CSV/JSON) and logs/activity.log"
