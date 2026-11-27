"""Python <-> Bash integration with graceful fallback (works on Windows without bash)."""
import os
import platform
import random
import shutil
import subprocess
from pathlib import Path

from modules.logger import get_logger

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
log = get_logger()


def bash_available():
    return shutil.which("bash") is not None


def _run_script(name, *args, timeout=15):
    """Run a script from /scripts with bash. Returns stdout or None on any failure."""
    if not bash_available():
        log.warning("bash not found - using Python fallback for %s", name)
        return None
    try:
        cp = subprocess.run(["bash", name, *map(str, args)], cwd=str(SCRIPTS),
                            capture_output=True, text=True, timeout=timeout)
        if cp.returncode != 0 or not cp.stdout.strip():
            log.warning("script %s failed rc=%s err=%s", name, cp.returncode, cp.stderr.strip()[:200])
            return None
        log.info("bash script %s executed OK", name)
        return cp.stdout
    except (OSError, subprocess.SubprocessError) as exc:
        log.warning("script %s error: %s", name, exc)
        return None


def system_info():
    """Host info dict; source is 'bash' or 'python-fallback'."""
    out = _run_script("sysinfo.sh")
    if out:
        info = dict(line.split("=", 1) for line in out.splitlines() if "=" in line)
        info["source"] = "bash"
        return info
    du = shutil.disk_usage(".")
    return {"cpu_cores": str(os.cpu_count() or 1),
            "disk_total_mb": str(du.total // 2**20), "disk_used_mb": str(du.used // 2**20),
            "disk_used_pct": f"{100 * du.used // du.total}%",
            "kernel": f"{platform.system()} {platform.release()}",
            "source": "python-fallback"}


def generate_workload(n=6, seed=42):
    """CSV text of a random workload (Bash generator, Python fallback)."""
    out = _run_script("gen_workload.sh", n, seed)
    if out:
        return out
    rnd = random.Random(seed)
    lines = ["pid,arrival,burst,priority"]
    for i in range(1, n + 1):
        lines.append(f"P{i},{rnd.randrange(10)},{rnd.randrange(1, 10)},{rnd.randrange(1, 6)}")
    return "\n".join(lines) + "\n"
