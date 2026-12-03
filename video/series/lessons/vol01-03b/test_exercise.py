"""Eight checks runnable from the standalone exercise archive."""

import unittest
from exercise import scenario
from tool_visibility import CATALOG, make_request


class VisibilityChecks(unittest.TestCase):
    def test_hidden_call_does_not_reach_policy(self):
        row = scenario("hidden")
        self.assertEqual(row["policy_calls"], [])
        self.assertEqual(row["result"]["code"], "not_offered")
        self.assertEqual((row["executions"], row["inventory"]), (0, 5))

    def test_waiting_is_not_execution(self):
        row = scenario("ask")
        self.assertEqual(row["result"]["code"], "permission_required")
        self.assertEqual(row["reservations"], [])
        self.assertEqual(row["executions"], 0)

    def test_denied_call_keeps_inventory(self):
        row = scenario("deny")
        self.assertEqual(row["result"]["code"], "permission_denied")
        self.assertEqual((row["executions"], row["inventory"]), (0, 5))

    def test_allowed_call_has_matching_ledger(self):
        row = scenario("allow")
        self.assertEqual(row["result"], {"reserved": 2, "remaining": 3})
        self.assertEqual(row["reservations"], [{"sku": "book", "quantity": 2}])
        self.assertEqual((row["executions"], row["inventory"]), (1, 3))

    def test_entering_executor_can_still_fail(self):
        row = scenario("unavailable")
        self.assertEqual(row["result"]["code"], "tool_error")
        self.assertEqual((row["executions"], row["inventory"]), (1, 5))
        self.assertEqual(row["reservations"], [])

    def test_request_definitions_are_independent_copies(self):
        request = make_request(("stock",))
        request["tools"][0]["input_schema"]["required"].append("unexpected")
        self.assertEqual(CATALOG["stock"]["input_schema"]["required"], ["sku"])
        self.assertEqual(make_request(("stock",))["tools"][0]["input_schema"]["required"], ["sku"])

    def test_rejects_duplicate_and_unregistered_tools(self):
        for names in (("stock", "stock"), ("typo",)):
            with self.subTest(names=names), self.assertRaises(ValueError):
                make_request(names)

    def test_new_request_and_repeat_runs_do_not_mutate_old_request(self):
        old = make_request(("stock",))
        self.assertEqual(scenario("both")["inventory"], 3)
        self.assertEqual([t["name"] for t in old["tools"]], ["stock"])
        self.assertEqual(scenario("allow"), scenario("allow"))


if __name__ == "__main__":
    unittest.main()
