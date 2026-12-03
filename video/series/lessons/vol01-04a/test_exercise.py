import unittest

from exercise import run_case, simulate


class PermissionExerciseTests(unittest.TestCase):
    def test_allow_produces_one_receipt_without_asking(self):
        result = run_case("A")["result"]
        self.assertEqual(result["status"], "executed")
        self.assertEqual([step["stage"] for step in result["trace"]],
                         ["input", "rules", "recheck", "execute"])
        self.assertEqual(result["receipt"]["stdout"], "nothing to commit, working tree clean")

    def test_incomplete_input_stops_before_policy_even_with_approval(self):
        result = simulate(None, "预览库", ("allow",), answer="yes")
        self.assertEqual(result["status"], "invalid_input")
        self.assertEqual([step["stage"] for step in result["trace"]], ["input"])
        self.assertIsNone(result["receipt"])

    def test_deny_wins_over_ask_and_allow(self):
        result = simulate("git status", "预览库", ("allow", "ask", "deny"), answer="yes")
        self.assertEqual(result["status"], "denied")
        self.assertEqual(result["trace"][-1], {"stage": "rules", "result": "deny"})
        self.assertIsNone(result["receipt"])

    def test_explicit_ask_wins_over_allow(self):
        result = simulate("git status", "网关库", ("allow", "ask"))
        self.assertEqual(result["status"], "waiting")
        self.assertEqual(result["trace"][-2], {"stage": "rules", "result": "ask"})
        self.assertIsNone(result["receipt"])

    def test_preview_request_waits_when_nobody_replies(self):
        result = run_case("D")["result"]
        self.assertEqual(result["status"], "waiting")
        self.assertEqual([step["stage"] for step in result["trace"]],
                         ["input", "rules", "context", "approval"])
        self.assertIsNone(result["receipt"])

    def test_preview_request_can_be_declined_or_allowed_once(self):
        declined = run_case("D", answer="no")["result"]
        approved = run_case("D", answer="yes")["result"]
        self.assertEqual(declined["status"], "declined")
        self.assertIsNone(declined["receipt"])
        self.assertEqual(approved["status"], "executed")
        self.assertEqual(approved["receipt"]["repository"], "预览库")
        self.assertEqual([step["stage"] for step in approved["trace"]][-3:],
                         ["approval", "recheck", "execute"])

    def test_old_approval_cannot_execute_at_a_different_target(self):
        result = run_case("D", answer="yes", execution_repository="归档库")["result"]
        self.assertEqual(result["status"], "needs_new_request")
        self.assertEqual(result["trace"][-1]["stage"], "recheck")
        self.assertIsNone(result["receipt"])


if __name__ == "__main__":
    unittest.main()
