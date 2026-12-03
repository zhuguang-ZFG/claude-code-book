import unittest

from exercise import run_case


class RuleExerciseTests(unittest.TestCase):
    def test_receipt_requires_a_separate_execution_step(self):
        before = run_case("A")["result"]
        after = run_case("A", advance=True)["result"]
        self.assertEqual(before["verdict"], "allow")
        self.assertIsNone(before["receipt"])
        self.assertEqual(after["verdict"], before["verdict"])
        self.assertTrue(after["receipt"]["simulated"])

    def test_ask_wins_over_an_earlier_allow_card(self):
        result = run_case("B")["result"]
        self.assertEqual(result["verdict"], "ask")
        self.assertEqual(result["next_step"], "等待确认")
        self.assertIsNone(result["receipt"])

    def test_deny_wins_when_all_three_rules_match(self):
        result = run_case("C")["result"]
        self.assertTrue(all(card["matches"] for card in result["cards"]))
        self.assertEqual(result["verdict"], "deny")
        self.assertEqual(result["next_step"], "停止调用")
        self.assertIsNone(result["receipt"])

    def test_rules_for_other_commands_do_not_decide_this_call(self):
        result = run_case("D")["result"]
        self.assertTrue(result["cards"])
        self.assertFalse(any(card["matches"] for card in result["cards"]))
        self.assertEqual(result["verdict"], "unmatched")
        self.assertEqual(result["next_step"], "继续评估上下文")
        self.assertIsNone(result["receipt"])
