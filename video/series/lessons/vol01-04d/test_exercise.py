from dataclasses import replace
import unittest

from exercise import ORIGINAL, inspect_approval, run_case


class ApprovalTests(unittest.TestCase):
    def test_waiting_for_confirmation_does_not_produce_receipt(self):
        case = run_case("A", advance=True)["result"]
        self.assertEqual(case["decision"], "ask")
        self.assertIsNone(case["receipt"])

    def test_copying_approval_to_a_different_request_is_rejected(self):
        case = run_case("D", advance=True)["result"]
        self.assertEqual(case["candidate"]["directory"], case["approved"]["directory"])
        self.assertEqual(case["decision"], "ask")
        self.assertIsNone(case["receipt"])

    def test_pre_execution_check_covers_tool_command_and_directory(self):
        for change in ({"tool": "PowerShell"}, {"command": "git log"}, {"directory": "preview/"}):
            with self.subTest(change=change):
                self.assertEqual(inspect_approval(replace(ORIGINAL, **change), ORIGINAL)[0], "recheck")
        self.assertIsNone(run_case("C", advance=True)["result"]["receipt"])

    def test_execution_receipt_requires_the_matching_call_to_advance(self):
        before = run_case("B")["result"]
        after = run_case("B", advance=True)["result"]
        self.assertEqual(before["decision"], "allow")
        self.assertIsNone(before["receipt"])
        self.assertEqual(after["receipt"]["request_id"], before["candidate"]["request_id"])
        self.assertEqual(after["receipt"]["exit_code"], 0)
