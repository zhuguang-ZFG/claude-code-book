import unittest

from exercise import JOB, TEMP, run


class StopReceiptsTest(unittest.TestCase):
    def test_stop_request_does_not_supply_exit_evidence(self):
        result = run("A")
        self.assertEqual([(row["tick"], row["call"], row["event"]) for row in result["events"]],
                         [(1, JOB, "write"), (2, JOB, "request")])
        self.assertEqual(result["exited"], [])

    def test_exit_and_cleanup_have_separate_receipts(self):
        result = run("B")
        self.assertEqual(result["events"][-1]["tick"], 3)
        self.assertEqual(result["exited"], ["工具"])
        self.assertEqual(result["cleanup"], "pending")
        self.assertTrue(result["temp_exists"])

    def test_cleanup_does_not_undo_the_formal_write(self):
        result = run("C")
        self.assertEqual(result["events"][-1]["file"], TEMP)
        self.assertFalse(result["temp_exists"])
        self.assertEqual(result["value"], 5)

    def test_outer_exit_does_not_confirm_the_child(self):
        self.assertEqual(run("D", until=3)["exited"], ["外层"])
        self.assertEqual(run("D", until=4)["exited"], ["外层", "检查"])

    def test_failed_cleanup_preserves_evidence_for_handoff(self):
        result = run("D")
        self.assertEqual(result["events"][-1]["tick"], 5)
        self.assertEqual(result["cleanup"], "failed")
        self.assertTrue(result["temp_exists"])
        self.assertEqual(result["value"], 5)
        self.assertIn(TEMP, result["result"]["after"])


if __name__ == "__main__":
    unittest.main()
