"""Check discovery boundaries and actual inventory effects."""

from copy import deepcopy
import unittest

from exercise import CATALOG, Discovery, byte_size, evidence, scenario


class DiscoveryTests(unittest.TestCase):
    def test_search_returns_summaries_without_loading_or_execution(self):
        d = Discovery()
        found = d.search("预留")
        self.assertEqual([item["name"] for item in found], ["reserve"])
        self.assertNotIn("input_schema", found[0])
        self.assertEqual(d.loaded, {})
        row = scenario("discovered")
        self.assertEqual((row["executions"], row["inventory"], row["policy_calls"]), (0, 5, []))

    def test_loading_does_not_rewrite_old_request(self):
        d = Discovery()
        old = d.request()
        saved = deepcopy(old)
        d.load("reserve")
        self.assertEqual(old, saved)
        self.assertIn("reserve", [t["name"] for t in d.request()["tools"]])
        row = scenario("stale")
        self.assertEqual(row["result"]["code"], "not_offered")
        self.assertEqual(row["policy_calls"], [])

    def test_loaded_and_request_schemas_are_isolated(self):
        d = Discovery()
        schema = d.load("reserve")
        schema["input_schema"]["required"].clear()
        request = d.request()
        request["tools"][-1]["input_schema"]["required"].clear()
        self.assertEqual(d.loaded["reserve"]["input_schema"]["required"], ["sku", "quantity"])
        self.assertEqual(CATALOG["reserve"]["input_schema"]["required"], ["sku", "quantity"])

    def test_deny_still_blocks_after_discovery_and_loading(self):
        row = scenario("denied")
        self.assertEqual(row["result"]["code"], "permission_denied")
        self.assertEqual(len(row["policy_calls"]), 1)
        self.assertEqual((row["executions"], row["inventory"], row["reservations"]), (0, 5, []))

    def test_complete_route_changes_inventory_only_once(self):
        row = scenario("ready")
        self.assertEqual((row["executions"], row["inventory"]), (1, 3))
        self.assertEqual(len(row["reservations"]), 1)
        self.assertEqual(row["reservations"][0]["quantity"], 2)
        self.assertNotIn("reserve", [t["name"] for t in row["initial_request"]["tools"]])

    def test_missing_search_leaves_state_unchanged(self):
        row = scenario("miss")
        self.assertEqual((row["found"], row["loaded"], row["result"]), ([], {}, None))
        self.assertEqual((row["executions"], row["inventory"]), (0, 5))
        d = Discovery()
        self.assertEqual(d.search("配送"), [])
        self.assertEqual(d.search(" RESERVE ")[0]["name"], "reserve")

    def test_bad_queries_and_unknown_names_do_not_add_tools(self):
        d = Discovery()
        for value in ("", "  ", None, 3):
            with self.assertRaises(ValueError):
                d.search(value)
        with self.assertRaises(ValueError):
            d.load("delivery")
        self.assertEqual(d.loaded, {})
        self.assertEqual(d.events[-1]["event"], "load_failed")

    def test_repeated_load_does_not_duplicate_definition(self):
        d = Discovery()
        d.load("reserve")
        d.load("reserve")
        self.assertTrue(d.events[-1]["reused"])
        self.assertEqual([t["name"] for t in d.request()["tools"]].count("reserve"), 1)

    def test_each_case_is_independent_and_repeatable(self):
        first = evidence()
        self.assertEqual(first, evidence())
        self.assertEqual([r["inventory"] for r in first["answers"]], [5, 5, 5, 3])

    def test_sizes_include_discovery_definition_and_are_bytes(self):
        d = Discovery()
        sizes = evidence()["sizes"]
        self.assertEqual(sizes["initial"], byte_size(d.request()["tools"]))
        self.assertEqual(byte_size(["书"]), len('["书"]'.encode("utf-8")))
        self.assertIn("not tokens", sizes["unit"])


if __name__ == "__main__":
    unittest.main()
