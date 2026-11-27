"""Reporting: ASCII tables, Gantt charts, CSV/JSON export and matplotlib charts."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
CHARTS = OUT / "charts"
TRACES = OUT / "traces"

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    HAVE_MPL = True
except Exception:  # matplotlib missing -> text-only mode
    HAVE_MPL = False


def ensure_dirs():
    for d in (OUT, CHARTS, TRACES, OUT / "screenshots"):
        d.mkdir(parents=True, exist_ok=True)


def table(headers, rows, title=None):
    """Plain ASCII table (safe for every console)."""
    rows = [[str(c) for c in r] for r in rows]
    widths = [max(len(str(h)), *(len(r[i]) for r in rows)) if rows else len(str(h))
              for i, h in enumerate(headers)]
    line = "+" + "+".join("-" * (w + 2) for w in widths) + "+"
    fmt = lambda cells: "| " + " | ".join(str(c).ljust(w) for c, w in zip(cells, widths)) + " |"
    out = []
    if title:
        out.append(title)
    out += [line, fmt(headers), line] + [fmt(r) for r in rows] + [line]
    return "\n".join(out)


def ascii_gantt(gantt):
    bars, scale = "", ""
    for pid, s, e in gantt:
        w = max(len(pid) + 2, e - s)
        bars += "|" + pid.center(w)
        scale += str(s).ljust(w + 1)
    return bars + "|\n" + scale + str(gantt[-1][2])


def save_csv(name, headers, rows):
    ensure_dirs()
    path = OUT / name
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(headers); w.writerows(rows)
    return path


def save_json(name, data):
    ensure_dirs()
    path = OUT / name
    path.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")
    return path


def save_text(name, text):
    ensure_dirs()
    path = TRACES / name
    path.write_text(text, encoding="utf-8")
    return path


# ------------------------------------------------------------- charts
def _save(fig, name):
    ensure_dirs()
    path = CHARTS / name
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return path


def chart_scheduler_metrics(results):
    if not HAVE_MPL:
        return None
    names = [r.algorithm for r in results]
    metrics = [("avg_waiting", "Avg Waiting Time"), ("avg_turnaround", "Avg Turnaround Time"),
               ("avg_response", "Avg Response Time")]
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.5))
    colors = ["#4C78A8", "#F58518", "#54A24B", "#E45756", "#72B7B2"]
    for ax, (key, label) in zip(axes, metrics):
        vals = [r.summary[key] for r in results]
        bars = ax.bar(names, vals, color=colors[:len(names)])
        ax.set_title(label); ax.set_ylabel("Time units"); ax.set_xlabel("Algorithm")
        ax.tick_params(axis="x", rotation=30)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v, f"{v}", ha="center", va="bottom", fontsize=8)
    fig.suptitle("CPU Scheduling - Waiting / Turnaround / Response Time Comparison")
    return _save(fig, "scheduler_metrics.png")


def chart_gantt(results):
    if not HAVE_MPL:
        return None
    fig, axes = plt.subplots(len(results), 1, figsize=(11, 1.6 * len(results) + 1), sharex=True)
    if len(results) == 1:
        axes = [axes]
    pids = sorted({p for r in results for p, _, _ in r.gantt if p != "IDLE"})
    cmap = {p: plt.cm.tab20(i % 20) for i, p in enumerate(pids)}
    for ax, r in zip(axes, results):
        for pid, s, e in r.gantt:
            ax.barh(0, e - s, left=s, color="#DDDDDD" if pid == "IDLE" else cmap[pid], edgecolor="black")
            ax.text((s + e) / 2, 0, pid, ha="center", va="center", fontsize=8)
        ax.set_yticks([]); ax.set_ylabel(r.algorithm, rotation=0, ha="right", va="center")
    axes[-1].set_xlabel("Time units")
    fig.suptitle("Gantt Charts - same workload, every algorithm")
    return _save(fig, "scheduler_gantt.png")


def chart_cpu_util(results):
    if not HAVE_MPL:
        return None
    fig, ax = plt.subplots(1, 2, figsize=(10, 4))
    names = [r.algorithm for r in results]
    ax[0].bar(names, [r.summary["context_switches"] for r in results], color="#B279A2")
    ax[0].set_title("Context Switches"); ax[0].set_xlabel("Algorithm"); ax[0].set_ylabel("Count")
    ax[1].bar(names, [r.summary["throughput"] for r in results], color="#9D755D")
    ax[1].set_title("Throughput (processes / time unit)"); ax[1].set_xlabel("Algorithm")
    for a in ax:
        a.tick_params(axis="x", rotation=30)
    return _save(fig, "scheduler_switches_throughput.png")


def chart_page_faults(comparison):
    if not HAVE_MPL:
        return None
    fig, ax = plt.subplots(figsize=(8, 5))
    for name, by_frames in comparison.items():
        xs = sorted(by_frames)
        ax.plot(xs, [by_frames[x]["faults"] for x in xs], marker="o", label=name)
    ax.set_title("Page Faults vs Number of Frames"); ax.set_xlabel("Frames"); ax.set_ylabel("Page faults")
    ax.grid(alpha=0.3); ax.legend()
    return _save(fig, "page_faults.png")


def chart_allocation(results):
    if not HAVE_MPL:
        return None
    fig, ax = plt.subplots(1, 2, figsize=(10, 4))
    names = [r["strategy"] for r in results]
    ax[0].bar(names, [r["internal_fragmentation"] for r in results], color="#E45756")
    ax[0].set_title("Internal Fragmentation (KB)"); ax[0].set_ylabel("KB"); ax[0].set_xlabel("Strategy")
    ax[1].bar(names, [r["utilization"] for r in results], color="#54A24B")
    ax[1].set_title("Memory Utilization (%)"); ax[1].set_ylabel("%"); ax[1].set_xlabel("Strategy")
    ax[1].set_ylim(0, 100)
    return _save(fig, "memory_allocation.png")


def chart_disk(results, head):
    if not HAVE_MPL:
        return None
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.8))
    names = [r["algorithm"] for r in results]
    vals = [r["total_movement"] for r in results]
    bars = ax[0].bar(names, vals, color="#4C78A8")
    ax[0].set_title("Total Head Movement (cylinders)"); ax[0].set_xlabel("Algorithm"); ax[0].set_ylabel("Cylinders")
    for b, v in zip(bars, vals):
        ax[0].text(b.get_x() + b.get_width() / 2, v, str(v), ha="center", va="bottom", fontsize=8)
    best = min(results, key=lambda r: r["total_movement"])
    ax[1].plot(range(len(best["path"])), best["path"], marker="o", color="#F58518")
    ax[1].set_title(f"Head path - {best['algorithm']} (best, start={head})")
    ax[1].set_xlabel("Step"); ax[1].set_ylabel("Cylinder"); ax[1].grid(alpha=0.3)
    return _save(fig, "disk_scheduling.png")


def chart_deadlock(alloc, maxm, avail, need):
    """Stacked allocation / need view per process (resource R0 summed for clarity)."""
    if not HAVE_MPL:
        return None
    n, m = len(alloc), len(avail)
    fig, ax = plt.subplots(figsize=(9, 4.5))
    width = 0.8 / m
    for j in range(m):
        xs = [i + j * width for i in range(n)]
        ax.bar(xs, [alloc[i][j] for i in range(n)], width, label=f"Allocated R{j}")
    ax.set_xticks([i + 0.4 - width / 2 for i in range(n)])
    ax.set_xticklabels([f"P{i}" for i in range(n)])
    ax.set_title("Banker's Algorithm - current allocation per process")
    ax.set_xlabel("Process"); ax.set_ylabel("Instances"); ax.legend()
    return _save(fig, "deadlock_allocation.png")
