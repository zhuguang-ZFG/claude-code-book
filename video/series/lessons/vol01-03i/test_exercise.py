import unittest

from exercise import CHECK, GATE, NORMAL, UPLOAD, WRITE, example, partition, simulate, walkthrough


class BatchTests(unittest.TestCase):
    def test_boundaries_preserve_order(self):
        self.assertEqual(partition(NORMAL), [[GATE, UPLOAD], [WRITE], [CHECK]])
        self.assertEqual(partition((WRITE, WRITE)), [[WRITE], [WRITE]])
        self.assertEqual(partition(()), [])

    def test_overlap_and_barrier(self):
        trace = example("A")["trace"]
        self.assertEqual([(j["start"], j["end"]) for j in trace["spans"]], [(0, 3), (0, 1), (3, 5), (5, 6)])
        self.assertEqual([e["id"] for e in trace["events"] if e["event"] == "finish"], ["U", "G", "W", "V"])
        self.assertEqual(trace["final"], {"gateway": 5, "upload": 3})

    def test_one_slot_changes_timing_only(self):
        a, b = (example(k)["trace"] for k in "AB")
        self.assertEqual(a["batches"], b["batches"])
        self.assertEqual((a["end"], b["end"]), (6, 7))
        self.assertEqual([s["start"] for s in b["spans"]], [0, 3, 4, 6])
        self.assertEqual(a["final"], b["final"])

    def test_a_label_does_not_enforce_a_dependency(self):
        trace = example("C")["trace"]
        self.assertEqual(trace["batches"], [["G", "V"], ["W"]])
        self.assertEqual(trace["spans"][1]["value"], 3)
        self.assertEqual(trace["final"]["gateway"], 5)

    def test_external_editor_between_two_reads(self):
        trace = example("D")["trace"]
        self.assertEqual([job["start"] for job in trace["spans"]], [0, 0])
        transitions = [(e["time"], e["event"], e["value"]) for e in trace["events"] if "value" in e]
        self.assertEqual(transitions, [(1, "finish", 3), (2, "outside_write", 7), (3, "finish", 7)])

    def test_prediction_write_then_read_twice(self):
        jobs = walkthrough()["prediction"]["spans"]
        self.assertEqual([j["value"] for j in jobs], [5, 5, 5])
        self.assertEqual([j["start"] for j in jobs], [0, 2, 2])

    def test_large_capacity_still_honors_solo_jobs(self):
        self.assertEqual(simulate(NORMAL, 12)["spans"], simulate(NORMAL, 2)["spans"])

    def test_zero_slots_rejected(self):
        with self.assertRaises(ValueError):
            simulate(NORMAL, 0)
