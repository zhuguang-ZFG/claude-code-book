"""Observable diagnosis contracts for the unchanged book loop."""

from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exercise as lesson  # noqa: E402


class DiagnosisTests(unittest.TestCase):
    def test_normal_has_correlated_result_and_one_reservation(self):
        row = lesson.record("normal")
        self.assertEqual(row["status"], "end_turn")
        self.assertEqual((row["inventory"], row["executions"]), (3, 1))
        self.assertEqual(row["diagnosis"], "complete_handoff")
        result = row["requests"][1][-1]["content"][0]
        self.assertEqual(result, row["history"][-2]["content"][0])
        self.assertEqual(result["tool_use_id"], row["requests"][1][1]["content"][0]["id"])

    def test_denial_is_returned_not_a_hung_approval(self):
        row = lesson.record("deny")
        self.assertEqual(row["diagnosis"], "permission_denied")
        self.assertEqual(row["status"], "end_turn")
        self.assertEqual((row["inventory"], row["executions"]), (5, 0))
        self.assertTrue(row["result_in_later_request"])
        self.assertNotIn("tool_enter", [event["kind"] for event in row["events"]])

    def test_budget_has_history_but_no_second_request(self):
        row = lesson.record("budget")
        self.assertEqual(row["diagnosis"], "request_budget")
        self.assertEqual(row["status"], "request_limit")
        self.assertEqual((len(row["requests"]), row["inventory"], row["executions"]), (1, 3, 1))
        self.assertTrue(lesson.results_in(row["history"]))
        self.assertFalse(row["result_in_later_request"])

    def test_dropped_result_differs_only_at_send_boundary(self):
        good, bad = lesson.record("normal"), lesson.record("drop")
        self.assertEqual(good["history"], bad["history"])
        self.assertEqual((bad["inventory"], bad["executions"]), (3, 1))
        self.assertEqual(bad["requests"][1], good["requests"][1][:-1])
        self.assertEqual(bad["diagnosis"], "result_not_delivered")

    def test_receipt_loss_is_after_side_effect_without_fabricated_history(self):
        row = lesson.record("receipt_lost")
        self.assertEqual(row["status"], "ReceiptLost")
        self.assertEqual(row["diagnosis"], "receipt_lost_after_effect")
        self.assertEqual((row["inventory"], row["executions"]), (3, 1))
        self.assertEqual(row["reservations"], [{"sku": "book", "quantity": 2}])
        self.assertIsNone(row["history"])
        kinds = [event["kind"] for event in row["events"]]
        self.assertLess(kinds.index("tool_committed"), kinds.index("receipt_lost"))
        self.assertNotIn("tool_return", kinds)
        self.assertNotIn("loop_return", kinds)

    def test_diagnosis_uses_evidence_not_scenario_name(self):
        for name in lesson.CASES:
            row = lesson.record(name)
            expected = row["diagnosis"]
            row["scenario"] = "a label cannot prove the cause"
            self.assertEqual(lesson.diagnose(row), expected)
        row = lesson.record("drop")
        row["history"] = None
        self.assertEqual(lesson.diagnose(row), "insufficient_evidence")

    def test_event_snapshots_are_independent_and_ordered(self):
        row = lesson.record("normal", run_id="task-7")
        events = row["events"]
        self.assertEqual([event["seq"] for event in events], list(range(1, len(events) + 1)))
        self.assertTrue(all(event["run_id"] == "task-7" for event in events))
        old = deepcopy(events)
        row["requests"][0][0]["content"] = "edited later"
        self.assertEqual(events, old)
        self.assertEqual([event["kind"] for event in events], [
            "run_start", "model_request", "model_response", "policy_decision",
            "tool_enter", "tool_committed", "tool_return", "model_request",
            "model_response", "loop_return",
        ])

    def test_blind_retry_repeats_business_effect_across_runs(self):
        rows = lesson.experiment()["retry"]
        self.assertEqual([row["inventory"] for row in rows], [3, 1])
        self.assertEqual([len(row["reservations"]) for row in rows], [1, 2])
        self.assertNotEqual(rows[0]["run_id"], rows[1]["run_id"])
        self.assertEqual(rows[0]["requests"][0], rows[1]["requests"][0])

    def test_fresh_reference_is_not_a_rollback_or_recovery(self):
        data = lesson.experiment()
        self.assertEqual(data["reference"]["inventory_before"], 5)
        self.assertEqual(data["reference"]["inventory"], 3)
        self.assertEqual(data["retry"][-1]["inventory"], 1)
        self.assertEqual(data["reference"]["diagnosis"], "complete_handoff")
        self.assertEqual(data, lesson.experiment())


if __name__ == "__main__":
    unittest.main()
