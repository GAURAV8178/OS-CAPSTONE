#!/usr/bin/env bash
# Usage: gen_workload.sh [N=6] [SEED=42]  -> prints a random process CSV to stdout.
N=${1:-6}
RANDOM=${2:-42}
echo "pid,arrival,burst,priority"
for ((i=1; i<=N; i++)); do
  echo "P$i,$((RANDOM % 10)),$((RANDOM % 9 + 1)),$((RANDOM % 5 + 1))"
done
