"""Memory management: page replacement (FIFO, LRU, Optimal, Clock) and
contiguous allocation (First/Best/Worst Fit)."""
from collections import deque


# ---------------------------------------------------------------- paging
def _result(name, frames, refs, steps, faults):
    n = len(refs)
    return {"algorithm": name, "frames": frames, "references": n, "faults": faults,
            "hits": n - faults, "fault_rate": round(100.0 * faults / n, 2),
            "hit_ratio": round(100.0 * (n - faults) / n, 2), "steps": steps}


def fifo(refs, frames):
    mem, q, faults, steps = set(), deque(), 0, []
    for r in refs:
        fault = r not in mem
        if fault:
            faults += 1
            if len(mem) == frames:
                mem.discard(q.popleft())
            mem.add(r); q.append(r)
        steps.append((r, list(q), fault))
    return _result("FIFO", frames, refs, steps, faults)


def lru(refs, frames):
    mem, faults, steps = [], 0, []      # most recently used at the end
    for r in refs:
        fault = r not in mem
        if fault:
            faults += 1
            if len(mem) == frames:
                mem.pop(0)
        else:
            mem.remove(r)
        mem.append(r)
        steps.append((r, list(mem), fault))
    return _result("LRU", frames, refs, steps, faults)


def optimal(refs, frames):
    mem, faults, steps = [], 0, []
    for i, r in enumerate(refs):
        fault = r not in mem
        if fault:
            faults += 1
            if len(mem) == frames:
                def next_use(page):
                    try:
                        return refs.index(page, i + 1)
                    except ValueError:
                        return float("inf")
                victim = max(mem, key=next_use)
                mem[mem.index(victim)] = r
            else:
                mem.append(r)
        steps.append((r, list(mem), fault))
    return _result("Optimal", frames, refs, steps, faults)


def clock(refs, frames):
    """Second-chance (clock) replacement."""
    pages, ref_bit, hand, faults, steps = [None] * frames, [0] * frames, 0, 0, []
    for r in refs:
        fault = r not in pages
        if not fault:
            ref_bit[pages.index(r)] = 1
        else:
            faults += 1
            while True:
                if pages[hand] is None or ref_bit[hand] == 0:
                    pages[hand], ref_bit[hand] = r, 1
                    hand = (hand + 1) % frames
                    break
                ref_bit[hand] = 0
                hand = (hand + 1) % frames
        steps.append((r, [p for p in pages if p is not None], fault))
    return _result("Clock", frames, refs, steps, faults)


PAGE_ALGOS = {"FIFO": fifo, "LRU": lru, "Optimal": optimal, "Clock": clock}


def compare_page_algorithms(refs, frame_counts):
    """Return {algorithm: {frames: result}} for a list of frame sizes."""
    if not refs:
        raise ValueError("Reference string is empty")
    out = {}
    for name, fn in PAGE_ALGOS.items():
        out[name] = {f: fn(refs, f) for f in frame_counts}
    return out


# ------------------------------------------------- contiguous allocation
def allocate(partitions, requests, strategy):
    """Fixed-partition allocation. strategy: first | best | worst.
    Each partition holds at most one process."""
    strategy = strategy.lower()
    if strategy not in ("first", "best", "worst"):
        raise ValueError("strategy must be first, best or worst")
    free = list(partitions)
    used = [False] * len(free)
    placements, internal = [], 0
    for idx, size in enumerate(requests):
        cands = [i for i, s in enumerate(free) if not used[i] and s >= size]
        if not cands:
            placements.append({"process": f"P{idx+1}", "size": size, "partition": None, "waste": 0})
            continue
        if strategy == "first":
            pick = cands[0]
        elif strategy == "best":
            pick = min(cands, key=lambda i: free[i])
        else:
            pick = max(cands, key=lambda i: free[i])
        used[pick] = True
        waste = free[pick] - size
        internal += waste
        placements.append({"process": f"P{idx+1}", "size": size, "partition": pick + 1, "waste": waste})
    unplaced = [p for p in placements if p["partition"] is None]
    free_unused = sum(s for s, u in zip(free, used) if not u)
    total = sum(free)
    allocated = sum(p["size"] for p in placements if p["partition"] is not None)
    return {"strategy": strategy.capitalize() + "-Fit", "placements": placements,
            "internal_fragmentation": internal, "unused_partition_space": free_unused,
            "unallocated_processes": len(unplaced), "utilization": round(100.0 * allocated / total, 2)}


def compare_allocation(partitions, requests):
    return [allocate(partitions, requests, s) for s in ("first", "best", "worst")]
