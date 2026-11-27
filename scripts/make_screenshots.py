"""Render real program output as terminal-style PNG screenshots (outputs/screenshots).
Usage: python scripts/make_screenshots.py   (needs matplotlib)"""
import subprocess
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
SHOTS = ROOT / "outputs" / "screenshots"
SHOTS.mkdir(parents=True, exist_ok=True)


def run(args, stdin=None):
    cp = subprocess.run([sys.executable, str(ROOT / "main.py"), *args], input=stdin,
                        capture_output=True, text=True, cwd=str(ROOT), timeout=120)
    return cp.stdout + cp.stderr


def render(name, title, text, max_lines=48):
    lines = text.replace("\t", "    ").splitlines()
    if len(lines) > max_lines:
        lines = lines[:max_lines] + ["... (output truncated for screenshot)"]
    width = max(len(l) for l in lines) if lines else 40
    fig_w = min(max(8, width * 0.095 + 0.6), 16)
    fig_h = 0.9 + 0.165 * len(lines)
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#1e1e1e")
    fig.text(0.01, 1 - 0.35 / fig_h, f"$ {title}", color="#6A9955", family="monospace", fontsize=9, va="top")
    fig.text(0.01, 1 - 0.75 / fig_h, "\n".join(lines), color="#d4d4d4", family="monospace",
             fontsize=8, va="top", linespacing=1.25)
    fig.savefig(SHOTS / name, dpi=110, facecolor=fig.get_facecolor())
    plt.close(fig)
    print("saved", name)


def part(text, marker):
    """Return text starting at the line that contains marker."""
    i = text.find(marker)
    return text[text.rfind("\n", 0, i) + 1:] if i >= 0 else text


if __name__ == "__main__":
    render("01_menu.png", "python main.py   (interactive menu + invalid input handling)", run([], "9\nabc\n0\n"), 24)
    render("02_scheduler.png", "python main.py scheduler --quantum 3",
           part(run(["--no-charts", "scheduler"]), "COMPARISON SUMMARY"), 40)
    render("03_memory.png", "python main.py memory --file data/belady_refs.json",
           part(run(["--no-charts", "memory", "--file", "data/belady_refs.json"]), "PAGE REPLACEMENT"), 44)
    render("04_deadlock.png", "python main.py deadlock", run(["--no-charts", "deadlock"]), 44)
    render("05_storage.png", "python main.py storage",
           part(run(["--no-charts", "storage"]), "DISK SCHEDULING COMPARISON"), 30)
    render("06_sysinfo_bash.png", "python main.py sysinfo   (Bash integration)", run(["sysinfo"]), 30)
    t = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], capture_output=True,
                       text=True, cwd=str(ROOT)).stderr
    render("07_tests.png", "python -m unittest discover -s tests -v", t, 52)
    err = ROOT / "outputs" / "traces" / "error_handling_demo.txt"
    if err.exists():
        render("08_error_handling.png", "invalid input demo", err.read_text(encoding="utf-8"), 20)
