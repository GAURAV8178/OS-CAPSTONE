import subprocess, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from modules import bash_bridge


def run(*args):
    return subprocess.run([sys.executable, str(ROOT / "main.py"), *args],
                          capture_output=True, text=True, cwd=str(ROOT), timeout=120)


class TestIntegration(unittest.TestCase):
    def test_each_module_cli(self):
        for cmd in ("scheduler", "memory", "deadlock", "storage"):
            r = run(cmd, "--no-charts")
            self.assertEqual(r.returncode, 0, f"{cmd}: {r.stderr}")

    def test_missing_file_clean_error(self):
        r = run("scheduler", "--file", "missing.csv")
        self.assertEqual(r.returncode, 2)
        self.assertIn("ERROR", r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def test_bad_json_clean_error(self):
        bad = ROOT / "tests" / "_bad.json"
        bad.write_text("{not json", encoding="utf-8")
        try:
            r = run("deadlock", "--file", str(bad))
            self.assertEqual(r.returncode, 2)
            self.assertNotIn("Traceback", r.stderr)
        finally:
            bad.unlink()

    def test_bash_bridge(self):
        info = bash_bridge.system_info()
        self.assertIn("cpu_cores", info)
        rows = bash_bridge.generate_workload(5, 1).strip().splitlines()
        self.assertEqual(len(rows), 6)
        self.assertEqual(bash_bridge.generate_workload(5, 1), bash_bridge.generate_workload(5, 1))

    def test_logging_written(self):
        run("storage", "--no-charts")
        self.assertTrue((ROOT / "logs" / "activity.log").exists())


if __name__ == "__main__":
    unittest.main()
