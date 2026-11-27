"""Deadlock handling: Banker's algorithm (avoidance) and detection."""


def _check_matrix(m, rows, cols, name):
    if len(m) != rows or any(len(r) != cols for r in m):
        raise ValueError(f"{name} must be a {rows}x{cols} matrix")
    if any(x < 0 for r in m for x in r):
        raise ValueError(f"{name} must not contain negative numbers")


def need_matrix(alloc, maxm):
    return [[mx - al for mx, al in zip(mr, ar)] for mr, ar in zip(maxm, alloc)]


def validate_state(alloc, maxm, avail):
    n, m = len(alloc), len(avail)
    if n == 0 or m == 0:
        raise ValueError("State needs at least 1 process and 1 resource type")
    if any(a < 0 for a in avail):
        raise ValueError("Available must not contain negative numbers")
    _check_matrix(alloc, n, m, "Allocation")
    _check_matrix(maxm, n, m, "Max")
    for i in range(n):
        for j in range(m):
            if alloc[i][j] > maxm[i][j]:
                raise ValueError(f"Allocation exceeds Max for P{i} resource R{j}")


def safety_check(alloc, maxm, avail):
    """Return (is_safe, safe_sequence, steps)."""
    validate_state(alloc, maxm, avail)
    need = need_matrix(alloc, maxm)
    n, m = len(alloc), len(avail)
    work, finish, seq, steps = list(avail), [False] * n, [], []
    progress = True
    while progress and len(seq) < n:
        progress = False
        for i in range(n):
            if not finish[i] and all(need[i][j] <= work[j] for j in range(m)):
                steps.append({"process": f"P{i}", "work_before": list(work), "need": list(need[i])})
                work = [work[j] + alloc[i][j] for j in range(m)]
                finish[i] = True
                seq.append(f"P{i}")
                progress = True
    return len(seq) == n, seq, steps


def resource_request(alloc, maxm, avail, pid, request):
    """Banker's resource-request algorithm. Returns dict(granted, reason, sequence)."""
    validate_state(alloc, maxm, avail)
    n, m = len(alloc), len(avail)
    if not 0 <= pid < n:
        raise ValueError(f"Process index must be 0..{n-1}")
    if len(request) != m or any(x < 0 for x in request):
        raise ValueError(f"Request must have {m} non-negative values")
    need = need_matrix(alloc, maxm)
    if any(request[j] > need[pid][j] for j in range(m)):
        return {"granted": False, "reason": "Request exceeds the process's declared maximum need", "sequence": []}
    if any(request[j] > avail[j] for j in range(m)):
        return {"granted": False, "reason": "Resources not available - process must wait", "sequence": []}
    new_alloc = [row[:] for row in alloc]
    new_avail = [avail[j] - request[j] for j in range(m)]
    for j in range(m):
        new_alloc[pid][j] += request[j]
    safe, seq, _ = safety_check(new_alloc, maxm, new_avail)
    if safe:
        return {"granted": True, "reason": "State remains safe - request granted", "sequence": seq}
    return {"granted": False, "reason": "Granting would lead to an UNSAFE state - request denied", "sequence": []}


def detect_deadlock(alloc, request, avail):
    """Deadlock detection. Returns (deadlocked_process_list)."""
    n, m = len(alloc), len(avail)
    _check_matrix(alloc, n, m, "Allocation")
    _check_matrix(request, n, m, "Request")
    work = list(avail)
    finish = [all(x == 0 for x in alloc[i]) for i in range(n)]
    changed = True
    while changed:
        changed = False
        for i in range(n):
            if not finish[i] and all(request[i][j] <= work[j] for j in range(m)):
                work = [work[j] + alloc[i][j] for j in range(m)]
                finish[i] = True
                changed = True
    return [f"P{i}" for i in range(n) if not finish[i]]
