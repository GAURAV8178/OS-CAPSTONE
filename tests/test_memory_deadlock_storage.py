import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from modules import memory as m, deadlock as d, storage as st

REFS = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1]
BELADY = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]
ALLOC = [[0, 1, 0], [2, 0, 0], [3, 0, 2], [2, 1, 1], [0, 0, 2]]
MAX = [[7, 5, 3], [3, 2, 2], [9, 0, 2], [2, 2, 2], [4, 3, 3]]


class TestMemory(unittest.TestCase):
    def test_textbook_fault_counts(self):
        self.assertEqual(m.fifo(REFS, 3)["faults"], 15)
        self.assertEqual(m.lru(REFS, 3)["faults"], 12)
        self.assertEqual(m.optimal(REFS, 3)["faults"], 9)

    def test_belady_anomaly(self):
        self.assertEqual(m.fifo(BELADY, 3)["faults"], 9)
        self.assertEqual(m.fifo(BELADY, 4)["faults"], 10)

    def test_optimal_is_lower_bound(self):
        for f in range(1, 7):
            o = m.optimal(REFS, f)["faults"]
            for fn in (m.fifo, m.lru, m.clock):
                self.assertGreaterEqual(fn(REFS, f)["faults"], o)

    def test_one_frame_boundary(self):
        self.assertEqual(m.fifo([1, 1, 2, 2], 1)["faults"], 2)

    def test_frames_exceed_pages(self):
        for fn in m.PAGE_ALGOS.values():
            self.assertEqual(fn(REFS, 50)["faults"], len(set(REFS)))

    def test_empty_refs_invalid(self):
        with self.assertRaises(ValueError):
            m.compare_page_algorithms([], [3])

    def test_allocation_strategies(self):
        parts, reqs = [100, 500, 200, 300, 600], [212, 417, 112, 426]
        self.assertEqual([p["partition"] for p in m.allocate(parts, reqs, "first")["placements"]], [2, 5, 3, None])
        self.assertEqual([p["partition"] for p in m.allocate(parts, reqs, "best")["placements"]], [4, 2, 3, 5])
        self.assertEqual([p["partition"] for p in m.allocate(parts, reqs, "worst")["placements"]], [5, 2, 4, None])

    def test_allocation_bad_strategy(self):
        with self.assertRaises(ValueError):
            m.allocate([10], [5], "random")

    def test_request_too_big(self):
        r = m.allocate([10], [50], "best")
        self.assertEqual(r["unallocated_processes"], 1)


class TestDeadlock(unittest.TestCase):
    def test_safe_sequence(self):
        safe, seq, _ = d.safety_check(ALLOC, MAX, [3, 3, 2])
        self.assertTrue(safe)
        self.assertEqual(seq, ["P1", "P3", "P4", "P0", "P2"])

    def test_request_granted(self):
        self.assertTrue(d.resource_request(ALLOC, MAX, [3, 3, 2], 1, [1, 0, 2])["granted"])

    def test_request_exceeds_available(self):
        self.assertFalse(d.resource_request(ALLOC, MAX, [3, 3, 2], 4, [3, 3, 0])["granted"])

    def test_request_unsafe_denied(self):
        # state AFTER P1's request [1,0,2] was granted (classic textbook follow-up)
        after = [[0, 1, 0], [3, 0, 2], [3, 0, 2], [2, 1, 1], [0, 0, 2]]
        r = d.resource_request(after, MAX, [2, 3, 0], 0, [0, 2, 0])
        self.assertFalse(r["granted"])
        self.assertIn("UNSAFE", r["reason"])

    def test_request_exceeds_need(self):
        self.assertFalse(d.resource_request(ALLOC, MAX, [3, 3, 2], 1, [9, 0, 0])["granted"])

    def test_unsafe_state(self):
        safe, _, _ = d.safety_check([[1, 0], [0, 1]], [[2, 1], [1, 2]], [0, 0])
        self.assertFalse(safe)

    def test_invalid_states(self):
        with self.assertRaises(ValueError):
            d.safety_check([[5]], [[3]], [1])           # alloc > max
        with self.assertRaises(ValueError):
            d.safety_check([[1, 2]], [[3]], [1])        # shape mismatch
        with self.assertRaises(ValueError):
            d.safety_check([], [], [])                  # empty
        with self.assertRaises(ValueError):
            d.resource_request(ALLOC, MAX, [3, 3, 2], 99, [0, 0, 0])

    def test_detection(self):
        da = [[0, 1, 0], [2, 0, 0], [3, 0, 3], [2, 1, 1], [0, 0, 2]]
        self.assertEqual(d.detect_deadlock(da, [[0, 0, 0], [2, 0, 2], [0, 0, 1], [1, 0, 0], [0, 0, 2]], [0, 0, 0]),
                         ["P1", "P2", "P3", "P4"])
        self.assertEqual(d.detect_deadlock(da, [[0, 0, 0], [2, 0, 2], [0, 0, 0], [1, 0, 0], [0, 0, 2]], [0, 0, 0]), [])


class TestStorage(unittest.TestCase):
    Q, H, N = [98, 183, 37, 122, 14, 124, 65, 67], 53, 200

    def test_textbook_totals(self):
        res = {r["algorithm"]: r["total_movement"] for r in st.run_all(self.H, self.Q, self.N)}
        self.assertEqual(res, {"FCFS": 640, "SSTF": 236, "SCAN": 331, "C-SCAN": 382, "LOOK": 299, "C-LOOK": 322})

    def test_direction_down(self):
        r = st.scan(self.H, self.Q, self.N, "down")
        self.assertEqual(r["service_order"][0], 37)

    def test_all_requests_served(self):
        for r in st.run_all(self.H, self.Q, self.N):
            self.assertEqual(sorted(r["service_order"]), sorted(self.Q))

    def test_single_request_boundary(self):
        res = {r["algorithm"]: r["total_movement"] for r in st.run_all(10, [10], 50)}
        self.assertEqual((res["FCFS"], res["SSTF"], res["LOOK"], res["C-LOOK"]), (0, 0, 0, 0))
        self.assertEqual(res["SCAN"], 39)          # head 10 -> serve 10 -> run on to last cylinder 49
        self.assertEqual(res["C-SCAN"], 39 + 49)   # ... then jump back to cylinder 0

    def test_invalid_inputs(self):
        for args in [(500, self.Q, self.N), (self.H, [], self.N), (self.H, [999], self.N), (self.H, self.Q, self.N, "left")]:
            with self.assertRaises(ValueError):
                st.run_all(*args)
