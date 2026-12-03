import unittest

from exercise import GATEWAY, UPLOAD, run


class HandoffTest(unittest.TestCase):
    def test_other_orders_final_receipt_does_not_close_the_check(self):
        case = run("B")
        self.assertEqual([(row["call"], row["event"]) for row in case["events"] if row["event"] == "result"],
                         [(UPLOAD, "result")])
        self.assertIsNone(case["check_result"])

    def test_request_cutoff_keeps_exit_and_cleanup_pending(self):
        case = run("B")
        self.assertEqual(case["events"][-1], {"tick": 2, "call": GATEWAY, "event": "stop_request"})
        self.assertFalse(case["exited"])
        self.assertIn("退出待确认。清理待确认", case["result"]["after"])
        self.assertTrue(case["temp_exists"])

    def test_exit_without_cleanup_keeps_the_temporary_file(self):
        case = run("C")
        self.assertTrue(case["exited"])
        self.assertEqual(case["cleanup"], "pending")
        self.assertTrue(case["temp_exists"])

    def test_cleanup_leaves_the_formal_write_in_place(self):
        case = run("A")
        self.assertEqual((case["old_value"], case["written_value"], case["current_value"]), (3, 5, 5))
        self.assertFalse(case["temp_exists"])
        self.assertIsNone(case["check_result"])

    def test_failed_cleanup_keeps_name_and_state_for_handoff(self):
        case = run("D")
        self.assertTrue(case["exited"])
        self.assertTrue(case["temp_exists"])
        self.assertIn("清理失败，check.tmp 仍在", case["result"]["after"])
