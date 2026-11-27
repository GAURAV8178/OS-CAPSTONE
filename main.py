#!/usr/bin/env python3
"""OS Resource-Management Simulator - integrated menu + CLI entry point.

Run:  python main.py            (interactive menu)
      python main.py all        (full analysis, charts, traces)
      python main.py -h         (all commands)
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from modules import bash_bridge, deadlock, memory, reporting as rp, scheduler, storage  # noqa: E402
from modules import validators as v  # noqa: E402
from modules.logger import get_logger  # noqa: E402

log = get_logger()
DATA = ROOT / "data"
for _s in (sys.stdout, sys.stderr):          # avoid Windows code-page crashes
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


class Out:
    """Prints and records text so every run can be saved as an output trace."""
    def __init__(self):
        self.buf = []

    def __call__(self, text=""):
        print(text)
        self.buf.append(str(text))

    def text(self):
        return "\n".join(self.buf) + "\n"


def banner(out, title):
    out("\n" + "=" * 72)
    out(f"  {title}")
    out("=" * 72)


# ====================================================== 1. CPU SCHEDULING
def run_scheduler(procs, quantum=2, charts=True, show_gantt=True):
    out = Out()
    v.validate_processes(procs)
    quantum = v.to_int(quantum, "Time quantum", 1, 1000)
    log.info("Scheduler run: %d processes, quantum=%d", len(procs), quantum)
    banner(out, "MODULE 1 - CPU SCHEDULING")
    out(rp.table(["PID", "Arrival", "Burst", "Priority"],
                 [[p.pid, p.arrival, p.burst, p.priority] for p in procs], "Input workload"))
    results = scheduler.run_all(procs, quantum)
    for r in results:
        out(f"\n--- {r.algorithm} ---")
        if show_gantt:
            out(rp.ascii_gantt(r.gantt))
        rows = [[pid, d["completion"], d["turnaround"], d["waiting"], d["response"]]
                for pid, d in sorted(r.per_process.items())]
        out(rp.table(["PID", "Completion", "Turnaround", "Waiting", "Response"], rows))
    keys = ["avg_waiting", "avg_turnaround", "avg_response", "cpu_utilization", "throughput", "context_switches"]
    out("\n" + rp.table(["Algorithm", "Avg WT", "Avg TAT", "Avg RT", "CPU %", "Throughput", "Ctx Sw"],
                        [[r.algorithm] + [r.summary[k] for k in keys] for r in results],
                        "COMPARISON SUMMARY"))
    best_wt = min(results, key=lambda r: r.summary["avg_waiting"])
    best_rt = min(results, key=lambda r: r.summary["avg_response"])
    fewest = min(results, key=lambda r: r.summary["context_switches"])
    obs = (f"Observations: lowest average waiting time -> {best_wt.algorithm} "
           f"({best_wt.summary['avg_waiting']}); best response time -> {best_rt.algorithm} "
           f"({best_rt.summary['avg_response']}); fewest context switches -> {fewest.algorithm} "
           f"({fewest.summary['context_switches']}).")
    out("\n" + obs)
    rp.save_csv("scheduler_summary.csv", ["algorithm"] + keys,
                [[r.algorithm] + [r.summary[k] for k in keys] for r in results])
    rp.save_json("scheduler_results.json", {r.algorithm: {"summary": r.summary, "per_process": r.per_process,
                                                          "gantt": r.gantt} for r in results})
    if charts and rp.HAVE_MPL:
        for p in (rp.chart_scheduler_metrics(results), rp.chart_gantt(results), rp.chart_cpu_util(results)):
            out(f"[chart saved] {p.relative_to(ROOT)}")
    elif charts:
        out("[info] matplotlib not installed - charts skipped (pip install matplotlib)")
    rp.save_text("scheduler_trace.txt", out.text())
    return results, obs


# ============================================================ 2. MEMORY
def run_memory(refs, frame_list, partitions, requests, charts=True, show_steps=True):
    out = Out()
    refs = v.int_list(refs, "Reference string", 0, 10**6)
    frame_list = sorted(set(v.int_list(frame_list, "Frames", 1, 1000)))
    partitions = v.int_list(partitions, "Partitions", 1)
    requests = v.int_list(requests, "Requests", 1)
    log.info("Memory run: %d refs, frames=%s", len(refs), frame_list)
    banner(out, "MODULE 2 - MEMORY MANAGEMENT")
    out(f"Reference string ({len(refs)}): {' '.join(map(str, refs))}")
    comp = memory.compare_page_algorithms(refs, frame_list)
    if show_steps:
        f = frame_list[min(1, len(frame_list) - 1)]
        out(f"\nStep trace with {f} frames (FIFO):")
        out(rp.table(["Ref", "Frames", "Fault?"],
                     [[r, " ".join(map(str, fr)), "FAULT" if flt else "hit"]
                      for r, fr, flt in comp["FIFO"][f]["steps"]]))
    rows = []
    for name, by_f in comp.items():
        for fr in frame_list:
            r = by_f[fr]
            rows.append([name, fr, r["faults"], r["hits"], f"{r['fault_rate']}%", f"{r['hit_ratio']}%"])
    out("\n" + rp.table(["Algorithm", "Frames", "Faults", "Hits", "Fault rate", "Hit ratio"], rows,
                        "PAGE REPLACEMENT COMPARISON"))
    last = frame_list[-1]
    practical = {k: comp[k][last]["faults"] for k in comp if k != "Optimal"}
    low = min(practical.values())
    winners = ", ".join(k for k, f in practical.items() if f == low)
    out(f"\nObservation: with {last} frames the best implementable algorithm(s): {winners} "
        f"({low} faults); Optimal lower bound = {comp['Optimal'][last]['faults']} faults.")
    fifo_f = [comp["FIFO"][f]["faults"] for f in frame_list]
    if any(b > a for a, b in zip(fifo_f, fifo_f[1:])):
        out("Belady's anomaly detected for FIFO: more frames produced MORE faults in this input.")
    alloc = memory.compare_allocation(partitions, requests)
    out(f"\nPartitions (KB): {partitions}   Requests (KB): {requests}")
    for a in alloc:
        out(rp.table(["Process", "Size", "Partition", "Wasted KB"],
                     [[p["process"], p["size"], p["partition"] or "NOT ALLOCATED", p["waste"]]
                      for p in a["placements"]], f"\n{a['strategy']}"))
    out("\n" + rp.table(["Strategy", "Internal frag (KB)", "Unused partitions (KB)", "Unallocated", "Utilization"],
                        [[a["strategy"], a["internal_fragmentation"], a["unused_partition_space"],
                          a["unallocated_processes"], f"{a['utilization']}%"] for a in alloc],
                        "ALLOCATION COMPARISON"))
    rp.save_csv("page_replacement.csv", ["algorithm", "frames", "faults", "hits", "fault_rate", "hit_ratio"],
                [[r[0], r[1], r[2], r[3], r[4], r[5]] for r in rows])
    rp.save_json("memory_allocation.json", alloc)
    if charts and rp.HAVE_MPL:
        for p in (rp.chart_page_faults(comp), rp.chart_allocation(alloc)):
            out(f"[chart saved] {p.relative_to(ROOT)}")
    rp.save_text("memory_trace.txt", out.text())
    return comp, alloc


# =========================================================== 3. DEADLOCK
def run_deadlock(d, charts=True):
    out = Out()
    v.require_keys(d, ["allocation", "max", "available"], "Banker input")
    alloc, maxm, avail = d["allocation"], d["max"], d["available"]
    log.info("Deadlock run: %d processes", len(alloc))
    banner(out, "MODULE 3 - DEADLOCK AVOIDANCE & DETECTION")
    deadlock.validate_state(alloc, maxm, avail)
    need = deadlock.need_matrix(alloc, maxm)
    out(rp.table(["Process"] + [f"Alloc R{j}" for j in range(len(avail))] +
                 [f"Max R{j}" for j in range(len(avail))] + [f"Need R{j}" for j in range(len(avail))],
                 [[f"P{i}"] + alloc[i] + maxm[i] + need[i] for i in range(len(alloc))],
                 f"Banker's state (Available = {avail})"))
    safe, seq, steps = deadlock.safety_check(alloc, maxm, avail)
    out("\nSafety algorithm trace:")
    for s in steps:
        out(f"  {s['process']}: need {s['need']} <= work {s['work_before']}  -> finishes, releases resources")
    out(f"RESULT: system is {'SAFE' if safe else 'UNSAFE'}" + (f"  | safe sequence: {' -> '.join(seq)}" if safe else ""))
    result = {"safe": safe, "sequence": seq}
    if "request" in d:
        req = d["request"]
        v.require_keys(req, ["process", "resources"], "request")
        res = deadlock.resource_request(alloc, maxm, avail, req["process"], req["resources"])
        out(f"\nResource request: P{req['process']} asks {req['resources']}")
        out(f"  -> {'GRANTED' if res['granted'] else 'DENIED'}: {res['reason']}"
            + (f"  (sequence {' -> '.join(res['sequence'])})" if res["granted"] else ""))
        result["request"] = res
    if "detection_request" in d:
        da = d.get("detection_allocation", alloc)
        dv = d.get("detection_available", [0] * len(avail))
        dead = deadlock.detect_deadlock(da, d["detection_request"], dv)
        out("\nDeadlock DETECTION (separate scenario with pending requests):")
        out("  -> " + (f"DEADLOCK among: {', '.join(dead)}" if dead else "no deadlock detected"))
        result["detected"] = dead
    rp.save_json("deadlock_results.json", result)
    if charts and rp.HAVE_MPL:
        out(f"[chart saved] {rp.chart_deadlock(alloc, maxm, avail, need).relative_to(ROOT)}")
    rp.save_text("deadlock_trace.txt", out.text())
    return result


# ============================================================ 4. STORAGE
def run_storage(head, reqs, size, direction="up", charts=True):
    out = Out()
    head = v.to_int(head, "Head position", 0)
    size = v.to_int(size, "Disk size", 2, 10**7)
    reqs = v.int_list(reqs, "Requests", 0)
    log.info("Storage run: head=%s size=%s n=%d dir=%s", head, size, len(reqs), direction)
    results = storage.run_all(head, reqs, size, direction)
    banner(out, "MODULE 4 - DISK (STORAGE) SCHEDULING")
    out(f"Head={head}  Disk cylinders=0..{size-1}  Direction={direction}  Queue={reqs}")
    for r in results:
        out(f"\n{r['algorithm']}: order = {r['service_order']}")
        out(f"   path  = {' -> '.join(map(str, r['path']))}")
        out(f"   total = {r['total_movement']} cylinders (avg seek {r['avg_seek']})")
    out("\n" + rp.table(["Algorithm", "Total movement", "Avg seek"],
                        [[r["algorithm"], r["total_movement"], r["avg_seek"]] for r in results],
                        "DISK SCHEDULING COMPARISON"))
    best = min(results, key=lambda r: r["total_movement"])
    worst = max(results, key=lambda r: r["total_movement"])
    saving = round(100 * (1 - best["total_movement"] / worst["total_movement"]), 1) if worst["total_movement"] else 0
    out(f"\nObservation: {best['algorithm']} is best ({best['total_movement']}); "
        f"{worst['algorithm']} is worst ({worst['total_movement']}) - a {saving}% reduction. "
        "SSTF/LOOK minimise movement; SCAN-family algorithms give fairer (starvation-free) service.")
    rp.save_csv("disk_scheduling.csv", ["algorithm", "total_movement", "avg_seek"],
                [[r["algorithm"], r["total_movement"], r["avg_seek"]] for r in results])
    if charts and rp.HAVE_MPL:
        out(f"[chart saved] {rp.chart_disk(results, head).relative_to(ROOT)}")
    rp.save_text("storage_trace.txt", out.text())
    return results


# ========================================================== 5. SYSTEM INFO
def show_sysinfo():
    info = bash_bridge.system_info()
    out = Out()
    banner(out, "HOST SYSTEM INFORMATION (via Bash integration)")
    out(rp.table(["Property", "Value"], [[k, val] for k, val in info.items()]))
    log.info("System info collected via %s", info.get("source"))
    rp.save_text("sysinfo_trace.txt", out.text())
    return info


# ============================================================ LOADERS
def load_processes(path=None):
    return v.load_processes_csv(path or DATA / "processes.csv")


def load_memory(path=None):
    d = v.load_json(path or DATA / "page_refs.json")
    v.require_keys(d, ["reference_string", "frames"], "page_refs.json")
    m = v.load_json(DATA / "memory.json")
    v.require_keys(m, ["partitions", "requests"], "memory.json")
    return d["reference_string"], d["frames"], m["partitions"], m["requests"]


def load_disk(path=None):
    d = v.load_json(path or DATA / "disk.json")
    v.require_keys(d, ["head", "disk_size", "requests"], "disk.json")
    return d["head"], d["requests"], d["disk_size"], d.get("direction", "up")


# ========================================================= FULL ANALYSIS
def run_everything(charts=True):
    show_sysinfo()
    sched, obs = run_scheduler(load_processes(), 3, charts, show_gantt=True)
    refs, frames, parts, reqs = load_memory()
    run_memory(refs, frames, parts, reqs, charts, show_steps=False)
    run_deadlock(v.load_json(DATA / "banker.json"), charts)
    h, rq, sz, dr = load_disk()
    run_storage(h, rq, sz, dr, charts)
    banner(Out(), "ALL MODULES COMPLETED")
    print("Outputs saved in:", (ROOT / "outputs").relative_to(ROOT), "| log:", "logs/activity.log")
    log.info("Full analysis completed")


# ============================================================== MENU
def ask(prompt, parser, default=None):
    """Prompt until valid input. Empty input uses default when provided."""
    while True:
        raw = input(prompt + (f" [default: {default}]" if default is not None else "") + ": ").strip()
        if raw == "" and default is not None:
            return default
        try:
            return parser(raw)
        except (v.ValidationError, ValueError) as exc:
            print(f"  ! Invalid input: {exc}")
            log.warning("Invalid menu input %r: %s", raw, exc)


def menu_scheduler():
    print("\n 1) Sample workload (data/processes.csv)\n 2) Load my own CSV file\n"
          " 3) Enter processes manually\n 4) Random workload generated by Bash script")
    c = ask("Choose", lambda s: v.to_int(s, "Choice", 1, 4))
    if c == 1:
        procs = load_processes()
    elif c == 2:
        procs = ask("CSV path", load_processes)
    elif c == 3:
        n = ask("Number of processes", lambda s: v.to_int(s, "Count", 1, 50))
        procs = []
        for i in range(n):
            print(f" Process P{i+1}:")
            a = ask("  arrival time", lambda s: v.to_int(s, "Arrival", 0))
            b = ask("  burst time", lambda s: v.to_int(s, "Burst", 1))
            pr = ask("  priority (lower = higher)", lambda s: v.to_int(s, "Priority", 0), 1)
            procs.append(scheduler.Process(f"P{i+1}", a, b, pr))
    else:
        n = ask("How many processes", lambda s: v.to_int(s, "Count", 1, 50), 6)
        seed = ask("Random seed", lambda s: v.to_int(s, "Seed", 0), 42)
        text = bash_bridge.generate_workload(n, seed)
        path = ROOT / "outputs" / "random_workload.csv"
        rp.ensure_dirs(); path.write_text(text, encoding="utf-8")
        print(f" Generated workload saved to {path.relative_to(ROOT)}")
        procs = v.load_processes_csv(path)
    q = ask("Round-Robin time quantum", lambda s: v.to_int(s, "Quantum", 1, 1000), 3)
    run_scheduler(procs, q)


def menu_memory():
    print("\n 1) Sample data\n 2) Enter reference string manually")
    c = ask("Choose", lambda s: v.to_int(s, "Choice", 1, 2))
    refs, frames, parts, reqs = load_memory()
    if c == 2:
        refs = ask("Reference string (e.g. 7 0 1 2 0 3)", lambda s: v.parse_int_list_text(s, "Reference string", 0))
        frames = ask("Frame counts to compare (e.g. 3 4 5)", lambda s: v.parse_int_list_text(s, "Frames", 1, 1000))
        parts = ask("Partition sizes in KB", lambda s: v.parse_int_list_text(s, "Partitions", 1))
        reqs = ask("Process sizes in KB", lambda s: v.parse_int_list_text(s, "Requests", 1))
    run_memory(refs, frames, parts, reqs, show_steps=len(refs) <= 40)


def menu_deadlock():
    print("\n 1) Sample Banker's data (data/banker.json)\n 2) Load my own JSON file")
    c = ask("Choose", lambda s: v.to_int(s, "Choice", 1, 2))
    d = v.load_json(DATA / "banker.json") if c == 1 else ask("JSON path", v.load_json)
    run_deadlock(d)


def menu_storage():
    print("\n 1) Sample disk queue\n 2) Enter queue manually")
    c = ask("Choose", lambda s: v.to_int(s, "Choice", 1, 2))
    h, rq, sz, dr = load_disk()
    if c == 2:
        sz = ask("Disk size (cylinders)", lambda s: v.to_int(s, "Disk size", 2, 10**7), 200)
        h = ask("Initial head position", lambda s: v.to_int(s, "Head", 0, sz - 1))
        rq = ask("Requests (space separated)", lambda s: v.parse_int_list_text(s, "Requests", 0, sz - 1))
        dr = ask("Direction (up/down)", lambda s: s.lower() if s.lower() in ("up", "down")
                 else (_ for _ in ()).throw(ValueError("type up or down")), "up")
    run_storage(h, rq, sz, dr)


def show_log():
    p = ROOT / "logs" / "activity.log"
    if not p.exists():
        print("No log yet."); return
    print("\n--- last 15 log lines ---")
    print("\n".join(p.read_text(encoding="utf-8", errors="replace").splitlines()[-15:]))


def interactive():
    log.info("Application started (interactive)")
    items = [("CPU Scheduling", menu_scheduler), ("Memory Management", menu_memory),
             ("Deadlock Avoidance / Detection", menu_deadlock), ("Disk (Storage) Scheduling", menu_storage),
             ("Host System Info (Bash)", show_sysinfo), ("Run FULL analysis + charts", run_everything),
             ("View activity log", show_log)]
    while True:
        print("\n" + "#" * 56 + "\n#   OS RESOURCE-MANAGEMENT SIMULATOR  v1.0\n" + "#" * 56)
        for i, (name, _) in enumerate(items, 1):
            print(f"  {i}. {name}")
        print("  0. Exit")
        try:
            c = ask("Select option", lambda s: v.to_int(s, "Option", 0, len(items)))
            if c == 0:
                break
            items[c - 1][1]()
            input("\nPress Enter to return to the menu...")
        except (v.ValidationError, ValueError) as exc:
            print(f"ERROR: {exc}"); log.error("Menu action failed: %s", exc)
        except (KeyboardInterrupt, EOFError):
            print("\nInterrupted - leaving program."); break
        except Exception as exc:  # last-resort guard: never show a raw traceback
            print(f"UNEXPECTED ERROR: {exc} (see logs/activity.log)")
            log.exception("Unexpected error")
    log.info("Application exited")
    print("Goodbye!")


# ================================================================= CLI
def build_parser():
    ap = argparse.ArgumentParser(description="OS Resource-Management Simulator")
    sub = ap.add_subparsers(dest="cmd")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--no-charts", dest="sub_no_charts", action="store_true", help="skip chart generation")
    s = sub.add_parser("scheduler", parents=[common], help="CPU scheduling comparison")
    s.add_argument("--file", help="process CSV (default data/processes.csv)")
    s.add_argument("--quantum", type=int, default=3)
    m = sub.add_parser("memory", parents=[common], help="page replacement + allocation")
    m.add_argument("--file", help="page_refs JSON")
    d = sub.add_parser("deadlock", parents=[common], help="Banker's algorithm")
    d.add_argument("--file", help="banker JSON")
    k = sub.add_parser("storage", parents=[common], help="disk scheduling")
    k.add_argument("--file", help="disk JSON")
    sub.add_parser("sysinfo", parents=[common], help="host info via Bash")
    sub.add_parser("all", parents=[common], help="run every module, save charts/traces")
    sub.add_parser("menu", parents=[common], help="interactive menu (default)")
    ap.add_argument("--no-charts", action="store_true", help="skip chart generation")
    return ap


def main(argv=None):
    args = build_parser().parse_args(argv)
    charts = not (args.no_charts or getattr(args, "sub_no_charts", False))
    try:
        if args.cmd in (None, "menu"):
            interactive()
        elif args.cmd == "scheduler":
            run_scheduler(load_processes(args.file), args.quantum, charts)
        elif args.cmd == "memory":
            run_memory(*load_memory(args.file), charts)
        elif args.cmd == "deadlock":
            run_deadlock(v.load_json(args.file or DATA / "banker.json"), charts)
        elif args.cmd == "storage":
            h, rq, sz, dr = load_disk(args.file)
            run_storage(h, rq, sz, dr, charts)
        elif args.cmd == "sysinfo":
            show_sysinfo()
        elif args.cmd == "all":
            run_everything(charts)
        return 0
    except (v.ValidationError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        log.error("%s failed: %s", args.cmd, exc)
        return 2


if __name__ == "__main__":
    sys.exit(main())
