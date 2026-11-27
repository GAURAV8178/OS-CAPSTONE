#!/usr/bin/env bash
# Runs the whole unit-test suite.
cd "$(dirname "$0")/.." || exit 1
PY=$(command -v python3 || command -v python)
"$PY" -m unittest discover -s tests -v
