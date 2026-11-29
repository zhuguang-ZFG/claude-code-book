"""Test message correlation and externally visible effects of the teaching loop."""
import importlib.util
import json
import sys
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "examples/harness/tool_roundtrip.py"
SPEC = importlib.util.spec_from_file_location("tool_roundtrip", SCRIPT)
lab = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = lab
SPEC.loader.exec_module(lab)


class ToolRoundtrip(unittest.TestCase):
    def setUp(self):
        self.inventory = lab.Inventory()
        self.call = lab.tool_call("a", "reserve", sku="book", quantity=2)
        self.finish = lab.reply({"type": "text", "text": "finished"}, stop_reason="end_turn")

    def run_script(self, first, decision="allow", budget=2):
        model = lab.ScriptedModel([first, self.finish])
        result = lab.run(model, self.inventory, lambda _n, _a: decision, max_requests=budget)
        return model, result

    def test_second_request_contains_the_assistant_call_and_matching_user_result(self):
        model, result = self.run_script(lab.reply(self.call))
        self.assertEqual([m["role"] for m in model.requests[1]], ["user", "assistant", "user"])
        call = model.requests[1][-2]["content"][0]
        returned = model.requests[1][-1]["content"][0]
        self.assertEqual(call["id"], returned["tool_use_id"])
        self.assertFalse(returned["is_error"])
        self.assertEqual(json.loads(returned["content"]), {"reserved": 2, "remaining": 3})
        self.assertEqual(self.inventory.reservations, [{"sku": "book", "quantity": 2}])
        self.assertEqual(result["status"], "end_turn")

    def test_denied_and_unanswered_requests_never_reach_execution(self):
        for decision, code in [("deny", "permission_denied"), ("ask", "permission_required"),
                               ("typo", "permission_denied")]:
            with self.subTest(decision=decision):
                _, result = self.run_script(lab.reply(self.call), decision)
                returned = result["results"][0]
                self.assertEqual(json.loads(returned["content"])["code"], code)
                self.assertTrue(returned["is_error"])
                self.assertEqual(self.inventory.executions, [])
                self.assertEqual(self.inventory.available["book"], 5)

    def test_invalid_input_never_reaches_policy_or_execution(self):
        for quantity in (0, -1, True, "2"):
            with self.subTest(quantity=quantity):
                def unexpected_policy(_name, _arguments):
                    self.fail("invalid arguments reached policy")
                model = lab.ScriptedModel([lab.reply(lab.tool_call("a", "reserve", sku="book", quantity=quantity))])
                result = lab.run(model, self.inventory, unexpected_policy, max_requests=1)
                self.assertEqual(json.loads(result["results"][0]["content"])["code"], "invalid_input")
                self.assertEqual(self.inventory.executions, [])

    def test_unknown_tool_has_a_correlated_error(self):
        _, result = self.run_script(lab.reply(lab.tool_call("unknown", "remove", sku="book")))
        returned = result["results"][0]
        self.assertEqual(returned["tool_use_id"], "unknown")
        self.assertEqual(json.loads(returned["content"])["code"], "unknown_tool")
        self.assertEqual(self.inventory.executions, [])

    def test_missing_or_extra_fields_are_rejected(self):
        for arguments in ({"sku": "book"}, {"sku": "book", "quantity": 2, "admin": True}):
            with self.subTest(arguments=arguments):
                _, result = self.run_script(lab.reply(lab.tool_call("a", "reserve", **arguments)))
                self.assertTrue(result["results"][0]["is_error"])
                self.assertEqual(self.inventory.executions, [])

    def test_the_request_budget_preserves_effects_and_results_already_produced(self):
        model, result = self.run_script(lab.reply(self.call), budget=1)
        self.assertEqual(len(model.requests), 1)
        self.assertEqual(result["status"], "request_limit")
        self.assertEqual(len(result["results"]), 1)
        self.assertEqual(self.inventory.available["book"], 3)

    def test_malformed_second_block_prevents_even_the_first_call(self):
        bad_blocks = [self.call, {"type": "tool_use", "id": "b", "name": "reserve", "input": '{"sku":'},
                      {"type": "input_json_delta", "partial_json": '{"sku":'}]
        for second in bad_blocks:
            with self.subTest(second=second), self.assertRaises(lab.ProtocolError):
                self.run_script(lab.reply(self.call, second))
        self.assertEqual(self.inventory.executions, [])

    def test_truncated_response_is_not_treated_as_finished_or_executable(self):
        with self.assertRaises(lab.ProtocolError):
            self.run_script(lab.reply(self.call, stop_reason="max_tokens"))
        self.assertEqual(self.inventory.executions, [])

    def test_end_turn_does_not_prove_the_requested_reservation_happened(self):
        model = lab.ScriptedModel([self.finish])
        result = lab.run(model, self.inventory, lambda _n, _a: "allow")
        self.assertEqual(result["status"], "end_turn")
        self.assertEqual(self.inventory.reservations, [])

    def test_two_calls_have_two_results_even_when_one_fails(self):
        model, result = self.run_script(lab.reply(
            self.call, lab.tool_call("b", "reserve", sku="book", quantity=4)))
        self.assertEqual([r["tool_use_id"] for r in result["results"]], ["a", "b"])
        self.assertEqual([r["is_error"] for r in result["results"]], [False, True])
        self.assertEqual(len(model.requests[1][-1]["content"]), 2)
        self.assertEqual(self.inventory.available["book"], 3)

    def test_policy_mutation_cannot_change_approved_arguments(self):
        def policy(_name, arguments):
            arguments["quantity"] = 5
            return "allow"
        model = lab.ScriptedModel([lab.reply(self.call)])
        lab.run(model, self.inventory, policy, max_requests=1)
        self.assertEqual(self.inventory.available["book"], 3)

    def test_repeated_call_id_in_a_later_response_cannot_repeat_execution(self):
        model = lab.ScriptedModel([lab.reply(self.call), lab.reply(self.call)])
        with self.assertRaises(lab.ProtocolError):
            lab.run(model, self.inventory, lambda _n, _a: "allow", max_requests=2)
        self.assertEqual(len(self.inventory.executions), 1)

    def test_request_snapshots_do_not_change_as_the_loop_appends_messages(self):
        model, _ = self.run_script(lab.reply(self.call))
        self.assertEqual(len(model.requests[0]), 1)
        self.assertEqual(len(model.requests[1]), 3)

    def test_invalid_budget_never_calls_the_model(self):
        for budget in (0, -1, True):
            model = lab.ScriptedModel([])
            with self.subTest(budget=budget), self.assertRaises(ValueError):
                lab.run(model, self.inventory, lambda _n, _a: "allow", max_requests=budget)
            self.assertEqual(model.requests, [])


if __name__ == "__main__":
    unittest.main()
