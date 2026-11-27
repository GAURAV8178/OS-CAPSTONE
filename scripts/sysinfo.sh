#!/usr/bin/env bash
# Prints live host resource information as key=value lines (used by Python bridge).
cpu=$(nproc 2>/dev/null || getconf _NPROCESSORS_ONLN 2>/dev/null || echo 1)
echo "cpu_cores=${cpu}"
if command -v free >/dev/null 2>&1; then
  free -m | awk '/^Mem:/ {print "mem_total_mb="$2; print "mem_used_mb="$3; print "mem_free_mb="$4}'
fi
df -Pk . 2>/dev/null | awk 'NR==2 {print "disk_total_mb="int($2/1024); print "disk_used_mb="int($3/1024); print "disk_used_pct="$5}'
echo "process_count=$(ps -e 2>/dev/null | wc -l | tr -d ' ')"
[ -r /proc/loadavg ] && echo "load_avg=$(cut -d' ' -f1-3 /proc/loadavg)"
echo "kernel=$(uname -sr 2>/dev/null)"
echo "bash_version=${BASH_VERSION}"
