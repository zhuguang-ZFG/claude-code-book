"""Exercise request exposure and authorization against the stock ledger."""
import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from examples.harness import tool_visibility as lab


class ToolVisibility(unittest.TestCase):
    def setUp(self):
        self.inventory = lab.Inventory()
        self.call = lab.tool_call("reserve-1", "reserve", sku="book", quantity=2)

    def dispatch(self, names, decision="allow"):
        policy = Mock(return_value=decision)
        result = lab.dispatch_for_request(
            self.call, lab.make_request(names), self.inventory, policy)
        self.assertEqual(result["tool_use_id"], self.call["id"])
        return result, policy

    def test_hidden_call_is_rejected_before_even_a_permissive_policy(self):
        for names in ((), ("stock",)):
            with self.subTest(names=names):
                result, policy = self.dispatch(names)
                self.assertTrue(result["is_error"])
                self.assertEqual(json.loads(result["content"])["code"], "not_offered")
                policy.assert_not_called()
                self.assertEqual(self.inventory.executions, [])
                self.assertEqual(self.inventory.available, {"book": 5})
                self.assertEqual(self.inventory.reservations, [])

    def test_visible_call_waits_or_is_denied_without_side_effects(self):
        for decision, code in (("ask", "permission_required"), ("deny", "permission_denied")):
            with self.subTest(decision=decision):
                result, policy = self.dispatch(("reserve",), decision)
                self.assertTrue(result["is_error"])
                self.assertEqual(json.loads(result["content"])["code"], code)
                policy.assert_called_once_with("reserve", {"sku": "book", "quantity": 2})
                self.assertEqual(self.inventory.executions, [])
                self.assertEqual(self.inventory.available, {"book": 5})
                self.assertEqual(self.inventory.reservations, [])

    def test_visible_allowed_call_commits_the_reservation(self):
        result, _ = self.dispatch(("reserve",))
        self.assertFalse(result["is_error"])
        self.assertEqual(json.loads(result["content"]), {"reserved": 2, "remaining": 3})
        self.assertEqual(self.inventory.executions, ["reserve"])
        self.assertEqual(self.inventory.available, {"book": 3})
        self.assertEqual(self.inventory.reservations, [{"sku": "book", "quantity": 2}])

    def test_authorized_business_failure_is_not_a_permission_denial(self):
        self.call["input"]["quantity"] = 6
        result, policy = self.dispatch(("reserve",))
        self.assertTrue(result["is_error"])
        self.assertEqual(json.loads(result["content"])["code"], "tool_error")
        policy.assert_called_once()
        self.assertEqual(self.inventory.executions, ["reserve"])
        self.assertEqual(self.inventory.available, {"book": 5})
        self.assertEqual(self.inventory.reservations, [])

    def test_invalid_input_never_reaches_authorization_or_execution(self):
        self.call["input"]["quantity"] = 0
        result, policy = self.dispatch(("reserve",))
        self.assertEqual(json.loads(result["content"])["code"], "invalid_input")
        policy.assert_not_called()
        self.assertEqual(self.inventory.executions, [])

    def test_schemas_are_snapshots_not_shared_catalog_objects(self):
        request = lab.make_request(("reserve",))
        request["tools"][0]["input_schema"]["required"].clear()
        self.assertEqual(lab.make_request(("reserve",))["tools"][0]["input_schema"]["required"],
                         ["sku", "quantity"])
        self.assertEqual(set(lab.CATALOG), {"stock", "reserve"})

    def test_request_rejects_unknown_or_duplicate_tool_names(self):
        for names in (("missing",), ("stock", "stock")):
            with self.subTest(names=names), self.assertRaises(ValueError):
                lab.make_request(names)

    def test_documented_command_runs_as_a_standalone_script(self):
        result = subprocess.run([sys.executable, str(ROOT / "examples/harness/tool_visibility.py")],
                                cwd=ROOT, capture_output=True, text=True, check=True)
        lines = result.stdout.splitlines()
        self.assertEqual(len(lines), 5)
        self.assertEqual(lines[2], "deny: registered=2 offered=1 executions=0 remaining=5 "
                         "result=permission_denied")
        self.assertEqual(lines[3], "allow: registered=2 offered=1 executions=1 remaining=3 result=ok")


if __name__ == "__main__":
    unittest.main()
