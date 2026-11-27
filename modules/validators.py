"""Input validation and file loaders. All problems raise ValidationError
with a human-readable message (never a raw traceback)."""
import csv
import json
from pathlib import Path


class ValidationError(Exception):
    """Raised when user input or an input file is invalid."""


def to_int(value, name, minimum=None, maximum=None):
    """Convert value to int and check bounds."""
    if isinstance(value, bool):
        raise ValidationError(f"{name} must be an integer, got boolean")
    try:
        if isinstance(value, float):
            if not value.is_integer():
                raise ValueError
            value = int(value)
        number = int(str(value).strip())
    except (ValueError, TypeError):
        raise ValidationError(f"{name} must be an integer, got {value!r}")
    if minimum is not None and number < minimum:
        raise ValidationError(f"{name} must be >= {minimum}, got {number}")
    if maximum is not None and number > maximum:
        raise ValidationError(f"{name} must be <= {maximum}, got {number}")
    return number


def int_list(values, name, minimum=None, maximum=None, allow_empty=False):
    if not isinstance(values, (list, tuple)):
        raise ValidationError(f"{name} must be a list")
    if not values and not allow_empty:
        raise ValidationError(f"{name} must not be empty")
    return [to_int(v, f"{name}[{i}]", minimum, maximum) for i, v in enumerate(values)]


def parse_int_list_text(text, name, minimum=None, maximum=None):
    """Parse '1 2 3' or '1,2,3' into [1,2,3]."""
    parts = str(text).replace(",", " ").split()
    return int_list(parts, name, minimum, maximum)


def read_file(path):
    p = Path(path)
    if not p.exists():
        raise ValidationError(f"File not found: {p}")
    if not p.is_file():
        raise ValidationError(f"Not a file: {p}")
    try:
        return p.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        raise ValidationError(f"Cannot read {p}: {exc}")


def load_json(path):
    text = read_file(path)
    if not text.strip():
        raise ValidationError(f"File is empty: {path}")
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValidationError(f"Invalid JSON in {path}: {exc}")
    if not isinstance(data, dict):
        raise ValidationError(f"{path} must contain a JSON object")
    return data


def require_keys(data, keys, source="input"):
    missing = [k for k in keys if k not in data]
    if missing:
        raise ValidationError(f"{source} is missing required key(s): {', '.join(missing)}")


def load_processes_csv(path):
    """Load processes from CSV: pid,arrival,burst[,priority]. Returns list[Process]."""
    from modules.scheduler import Process
    text = read_file(path)
    rows = list(csv.DictReader(text.splitlines()))
    if not rows:
        raise ValidationError(f"No process rows found in {path}")
    needed = {"pid", "arrival", "burst"}
    header = {h.strip().lower() for h in rows[0].keys() if h}
    if not needed.issubset(header):
        raise ValidationError(f"CSV header must contain {sorted(needed)} (priority optional); found {sorted(header)}")
    procs = []
    for line_no, row in enumerate(rows, start=2):
        row = {k.strip().lower(): (v or "").strip() for k, v in row.items() if k}
        pid = row["pid"]
        if not pid:
            raise ValidationError(f"Line {line_no}: pid is empty")
        procs.append(Process(
            pid=pid,
            arrival=to_int(row["arrival"], f"line {line_no} arrival", 0),
            burst=to_int(row["burst"], f"line {line_no} burst", 1),
            priority=to_int(row.get("priority") or 0, f"line {line_no} priority", 0),
        ))
    validate_processes(procs)
    return procs


def validate_processes(procs):
    if not procs:
        raise ValidationError("At least one process is required")
    if len(procs) > 1000:
        raise ValidationError("Too many processes (max 1000)")
    seen = set()
    for p in procs:
        if p.pid in seen:
            raise ValidationError(f"Duplicate process id: {p.pid}")
        seen.add(p.pid)
        if p.arrival < 0 or p.burst < 1 or p.priority < 0:
            raise ValidationError(f"Invalid values for {p.pid}")
