"""CPU scheduling module: FCFS, SJF, SRTF, Priority, Round Robin."""
from collections import deque
from dataclasses import dataclass, field


@dataclass
class Process:
    pid: str
    arrival: int
    burst: int
    priority: int = 0  # lower number = higher priority


@dataclass
class ScheduleResult:
    algorithm: str
    gantt: list                      # [(pid_or_IDLE, start, end)]
    per_process: dict                # pid -> dict(completion, turnaround, waiting, response)
    summary: dict = field(default_factory=dict)


def _finalize(name, gantt, procs, first_start, completion):
    per = {}
    for p in procs:
        ct = completion[p.pid]
        tat = ct - p.arrival
        per[p.pid] = {"arrival": p.arrival, "burst": p.burst, "priority": p.priority,
                      "completion": ct, "turnaround": tat, "waiting": tat - p.burst,
                      "response": first_start[p.pid] - p.arrival}
    n = len(procs)
    busy = sum(e - s for pid, s, e in gantt if pid != "IDLE")
    span = max(completion.values()) - min(p.arrival for p in procs)
    switches = sum(1 for a, b in zip(gantt, gantt[1:])
                   if a[0] != "IDLE" and b[0] != "IDLE" and a[0] != b[0])
    summary = {
        "avg_waiting": round(sum(v["waiting"] for v in per.values()) / n, 2),
        "avg_turnaround": round(sum(v["turnaround"] for v in per.values()) / n, 2),
        "avg_response": round(sum(v["response"] for v in per.values()) / n, 2),
        "cpu_utilization": round(100.0 * busy / span, 2) if span else 100.0,
        "throughput": round(n / span, 4) if span else float(n),
        "context_switches": switches,
        "makespan": max(completion.values()),
    }
    return ScheduleResult(name, gantt, per, summary)


def _merge(gantt):
    """Merge adjacent slices of the same pid."""
    out = []
    for pid, s, e in gantt:
        if out and out[-1][0] == pid and out[-1][2] == s:
            out[-1] = (pid, out[-1][1], e)
        else:
            out.append((pid, s, e))
    return out


def _non_preemptive(procs, name, key):
    pending = sorted(procs, key=lambda p: (p.arrival, p.pid))
    t, gantt, first, comp = 0, [], {}, {}
    while pending:
        ready = [p for p in pending if p.arrival <= t]
        if not ready:
            nxt = min(p.arrival for p in pending)
            gantt.append(("IDLE", t, nxt))
            t = nxt
            continue
        p = min(ready, key=key)
        first[p.pid] = t
        gantt.append((p.pid, t, t + p.burst))
        t += p.burst
        comp[p.pid] = t
        pending.remove(p)
    return _finalize(name, _merge(gantt), procs, first, comp)


def fcfs(procs):
    return _non_preemptive(procs, "FCFS", lambda p: (p.arrival, p.pid))


def sjf(procs):
    return _non_preemptive(procs, "SJF", lambda p: (p.burst, p.arrival, p.pid))


def priority(procs):
    return _non_preemptive(procs, "Priority", lambda p: (p.priority, p.arrival, p.pid))


def srtf(procs):
    """Shortest Remaining Time First (preemptive SJF), simulated tick by tick."""
    remaining = {p.pid: p.burst for p in procs}
    by_id = {p.pid: p for p in procs}
    t, gantt, first, comp = 0, [], {}, {}
    while len(comp) < len(procs):
        ready = [p for p in procs if p.arrival <= t and p.pid not in comp]
        if not ready:
            gantt.append(("IDLE", t, t + 1))
            t += 1
            continue
        p = min(ready, key=lambda q: (remaining[q.pid], q.arrival, q.pid))
        first.setdefault(p.pid, t)
        gantt.append((p.pid, t, t + 1))
        remaining[p.pid] -= 1
        t += 1
        if remaining[p.pid] == 0:
            comp[p.pid] = t
    return _finalize("SRTF", _merge(gantt), procs, first, comp)


def round_robin(procs, quantum=2):
    if quantum < 1:
        raise ValueError("Time quantum must be >= 1")
    order = sorted(procs, key=lambda p: (p.arrival, p.pid))
    remaining = {p.pid: p.burst for p in procs}
    t, i, queue = 0, 0, deque()
    gantt, first, comp = [], {}, {}
    while len(comp) < len(procs):
        while i < len(order) and order[i].arrival <= t:
            queue.append(order[i]); i += 1
        if not queue:
            nxt = order[i].arrival
            gantt.append(("IDLE", t, nxt))
            t = nxt
            continue
        p = queue.popleft()
        first.setdefault(p.pid, t)
        run = min(quantum, remaining[p.pid])
        gantt.append((p.pid, t, t + run))
        t += run
        remaining[p.pid] -= run
        while i < len(order) and order[i].arrival <= t:   # arrivals during the slice go first
            queue.append(order[i]); i += 1
        if remaining[p.pid] == 0:
            comp[p.pid] = t
        else:
            queue.append(p)
    return _finalize(f"RR(q={quantum})", _merge(gantt), procs, first, comp)


def run_all(procs, quantum=2):
    """Run every algorithm on the same workload; returns list[ScheduleResult]."""
    return [fcfs(procs), sjf(procs), srtf(procs), priority(procs), round_robin(procs, quantum)]
