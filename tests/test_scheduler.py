import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from modules import scheduler as s
from modules import validators as v


def textbook():
    return [s.Process("P1", 0, 24), s.Process("P2", 0, 3), s.Process("P3", 0, 3)]


class TestScheduler(unittest.TestCase):
    def test_fcfs_known_values(self):                      # valid
        self.assertEqual(s.fcfs(textbook()).summary["avg_waiting"], 17.0)

    def test_sjf_known_values(self):
        self.assertEqual(s.sjf(textbook()).summary["avg_waiting"], 3.0)

    def test_srtf_not_worse_than_sjf(self):
        procs = [s.Process("A", 0, 8), s.Process("B", 1, 4), s.Process("C", 2, 9), s.Process("D", 3, 5)]
        self.assertLessEqual(s.srtf(procs).summary["avg_waiting"], s.sjf(procs).summary["avg_waiting"])

    def test_round_robin_known_values(self):
        self.assertAlmostEqual(s.round_robin(textbook(), 4).summary["avg_waiting"], 5.67, places=2)

    def test_priority_order(self):
        procs = [s.Process("A", 0, 5, 3), s.Process("B", 0, 5, 1)]
        self.assertEqual(s.priority(procs).gantt[0][0], "B")

    def test_single_process_boundary(self):                # boundary
        r = s.fcfs([s.Process("X", 0, 1)])
        self.assertEqual(r.summary["avg_waiting"], 0)
        self.assertEqual(r.summary["cpu_utilization"], 100.0)

    def test_idle_gap_handled(self):                       # boundary
        r = s.fcfs([s.Process("A", 0, 2), s.Process("B", 10, 2)])
        self.assertIn("IDLE", [g[0] for g in r.gantt])
        self.assertLess(r.summary["cpu_utilization"], 100)

    def test_quantum_larger_than_burst(self):
        r = s.round_robin(textbook(), 100)
        self.assertEqual(r.summary["avg_waiting"], s.fcfs(textbook()).summary["avg_waiting"])

    def test_invalid_quantum(self):                        # invalid
        with self.assertRaises(ValueError):
            s.round_robin(textbook(), 0)

    def test_all_processes_complete(self):
        for r in s.run_all(textbook(), 2):
            self.assertEqual(len(r.per_process), 3)
            for d in r.per_process.values():
                self.assertGreaterEqual(d["waiting"], 0)

    def test_work_conservation(self):
        for r in s.run_all(textbook(), 2):
            busy = sum(e - st for p, st, e in r.gantt if p != "IDLE")
            self.assertEqual(busy, 30)


class TestValidation(unittest.TestCase):
    def test_duplicate_pid(self):
        with self.assertRaises(v.ValidationError):
            v.validate_processes([s.Process("A", 0, 1), s.Process("A", 1, 1)])

    def test_empty(self):
        with self.assertRaises(v.ValidationError):
            v.validate_processes([])

    def test_to_int_rejects_text_and_negative(self):
        for bad in ("abc", "", "1.5", None, True):
            with self.assertRaises(v.ValidationError):
                v.to_int(bad, "x")
        with self.assertRaises(v.ValidationError):
            v.to_int(-1, "x", 0)

    def test_missing_file(self):
        with self.assertRaises(v.ValidationError):
            v.load_processes_csv("no_such_file.csv")

    def test_bad_csv(self, ):
        import tempfile, os
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "bad.csv")
            Path(p).write_text("pid,arrival,burst\nP1,0,zero\n")
            with self.assertRaises(v.ValidationError):
                v.load_processes_csv(p)
            Path(p).write_text("name,x\nA,1\n")
            with self.assertRaises(v.ValidationError):
                v.load_processes_csv(p)
            Path(p).write_text("pid,arrival,burst\nP1,0,0\n")   # burst 0 invalid
            with self.assertRaises(v.ValidationError):
                v.load_processes_csv(p)


if __name__ == "__main__":
    unittest.main()
