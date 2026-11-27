"""Disk scheduling: FCFS, SSTF, SCAN, C-SCAN, LOOK, C-LOOK.
Convention: the return jump of C-SCAN/C-LOOK is counted as head movement."""


def _build(name, head, order, path):
    moves = [abs(a - b) for a, b in zip(path, path[1:])]
    total = sum(moves)
    n = len(order)
    return {"algorithm": name, "service_order": order, "path": path, "total_movement": total,
            "avg_seek": round(total / n, 2) if n else 0.0}


def fcfs(head, reqs, size):
    return _build("FCFS", head, list(reqs), [head] + list(reqs))


def sstf(head, reqs, size):
    pending, cur, order = list(reqs), head, []
    while pending:
        nxt = min(pending, key=lambda r: (abs(r - cur), r))
        pending.remove(nxt)
        order.append(nxt)
        cur = nxt
    return _build("SSTF", head, order, [head] + order)


def _split(head, reqs):
    upper = sorted(r for r in reqs if r >= head)
    lower = sorted((r for r in reqs if r < head), reverse=True)
    return upper, lower


def scan(head, reqs, size, direction="up"):
    up, low = _split(head, reqs)
    if direction == "up":
        order, path = up + low, [head] + up + [size - 1] + low
    else:
        order, path = low + up, [head] + low + [0] + up
    return _build("SCAN", head, order, path)


def cscan(head, reqs, size, direction="up"):
    up, low = _split(head, reqs)
    if direction == "up":
        low_asc = sorted(low)
        order, path = up + low_asc, [head] + up + [size - 1, 0] + low_asc
    else:
        up_desc = sorted(up, reverse=True)
        order, path = low + up_desc, [head] + low + [0, size - 1] + up_desc
    return _build("C-SCAN", head, order, path)


def look(head, reqs, size, direction="up"):
    up, low = _split(head, reqs)
    order = up + low if direction == "up" else low + up
    return _build("LOOK", head, order, [head] + order)


def clook(head, reqs, size, direction="up"):
    up, low = _split(head, reqs)
    if direction == "up":
        order = up + sorted(low)
    else:
        order = low + sorted(up, reverse=True)
    return _build("C-LOOK", head, order, [head] + order)


def run_all(head, reqs, size, direction="up"):
    if not reqs:
        raise ValueError("Request queue is empty")
    if not 0 <= head < size or any(not 0 <= r < size for r in reqs):
        raise ValueError(f"Head and all requests must be within 0..{size-1}")
    if direction not in ("up", "down"):
        raise ValueError("Direction must be 'up' or 'down'")
    return [fcfs(head, reqs, size), sstf(head, reqs, size), scan(head, reqs, size, direction),
            cscan(head, reqs, size, direction), look(head, reqs, size, direction),
            clook(head, reqs, size, direction)]
