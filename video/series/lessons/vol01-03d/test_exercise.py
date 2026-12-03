"""Behavioral checks for the isolated configuration exercise."""

from copy import deepcopy
import unittest

from exercise import CATALOG, Config, evidence, request_from, scenario, select


class FilteringTests(unittest.TestCase):
    def test_mode_excludes_without_calling_policy(self):
        row = scenario("mode")
        self.assertEqual(row["offered"], ["stock"])
        self.assertEqual(row["selection"]["trace"][0]["reasons"], ["mode_excluded"])
        self.assertEqual((row["result"]["code"], row["policy_calls"], row["executions"]), ("not_offered", [], 0))

    def test_disabled_has_distinct_reason(self):
        row = scenario("disabled")
        self.assertEqual(row["selection"]["trace"][0]["reasons"], ["disabled"])
        self.assertEqual(row["result"], scenario("mode")["result"])

    def test_explicit_hiding_removes_definition(self):
        row = scenario("hidden")
        self.assertEqual(row["selection"]["trace"][0]["reasons"], ["explicitly_hidden"])
        self.assertEqual(row["offered"], ["stock"])

    def test_parameter_deny_keeps_definition_but_not_side_effect(self):
        row = scenario("denied")
        self.assertIn("reserve", row["offered"])
        self.assertEqual(row["policy_calls"][0]["decision"], "deny")
        self.assertEqual((row["result"]["code"], row["executions"], row["inventory"], row["reservations"]),
                         ("permission_denied", 0, 5, []))

    def test_allow_reserves_exactly_two(self):
        row = scenario("ready")
        self.assertEqual((row["executions"], row["inventory"]), (1, 3))
        self.assertEqual(len(row["reservations"]), 1)
        self.assertEqual(row["policy_calls"][0]["input"]["quantity"], 2)

    def test_all_exclusion_reasons_are_preserved(self):
        selected = select(Config(mode="read_only", hidden=("reserve",), reserve_enabled=False))
        self.assertEqual(selected["trace"][0]["reasons"], ["mode_excluded", "explicitly_hidden", "disabled"])

    def test_changed_config_requires_a_new_request(self):
        old = request_from(select(Config(mode="read_only")))
        new = request_from(select(Config()))
        self.assertEqual([t["name"] for t in old["tools"]], ["stock"])
        self.assertEqual([t["name"] for t in new["tools"]], ["reserve", "stock"])

    def test_snapshots_are_independent_of_selection_and_catalog(self):
        original = deepcopy(CATALOG)
        selection = select(Config())
        request = request_from(selection)
        selection["definitions"][0]["input_schema"]["required"].clear()
        self.assertEqual(request["tools"][0]["input_schema"]["required"], ["sku", "quantity"])
        request["tools"][0]["description"] = "changed"
        self.assertEqual(CATALOG, original)

    def test_unknown_modes_names_and_invalid_limits_fail(self):
        for kwargs in ({"mode": "typo"}, {"hidden": ("typo",)}, {"hidden": ("stock", "stock")},
                       {"hidden": ["stock"]}, {"max_quantity": 0}, {"max_quantity": True},
                       {"max_quantity": 1.5}, {"reserve_enabled": "false"}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                Config(**kwargs)

    def test_order_and_repeated_runs_are_deterministic(self):
        self.assertEqual([t["name"] for t in select(Config())["definitions"]], ["reserve", "stock"])
        self.assertEqual(evidence(), evidence())


if __name__ == "__main__":
    unittest.main()
