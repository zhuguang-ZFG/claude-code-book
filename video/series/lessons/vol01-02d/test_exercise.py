"""Seven observable contracts, reused against the original and faulty runner."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exercise as lesson  # noqa: E402


class LoopTests(unittest.TestCase):
    runner = staticmethod(lesson.BOOK.run)

    def test_allow_changes_inventory(self):
        case = lesson.fixture("allow")
        outcome = lesson.drive(case, self.runner)
        self.assertEqual(outcome["status"], "end_turn")
        self.assertEqual(case["inventory"].available["book"], 3)
        self.assertEqual(len(case["inventory"].executions), 1)

    def test_tool_result_reaches_next_request(self):
        case = lesson.fixture("allow")
        outcome = lesson.drive(case, self.runner)
        requests = case["model"].requests
        self.assertEqual(len(requests), 2)
        result = outcome["results"][0]
        received = [block for message in requests[1] if isinstance(message["content"], list)
                    for block in message["content"] if block.get("type") == "tool_result"]
        self.assertEqual(received, [result], "tool result missing from the actual second request")
        call = requests[1][1]["content"][0]
        self.assertEqual(result["tool_use_id"], call["id"])

    def test_deny_does_not_execute(self):
        case = lesson.fixture("deny")
        outcome = lesson.drive(case, self.runner)
        self.assertEqual(case["inventory"].executions, [])
        self.assertEqual(case["inventory"].available["book"], 5)
        self.assertTrue(outcome["results"][0]["is_error"])

    def test_request_budget_stops_after_side_effect(self):
        case = lesson.fixture("limit")
        outcome = lesson.drive(case, self.runner)
        self.assertEqual(outcome["status"], "request_limit")
        self.assertEqual(len(case["model"].requests), 1)
        self.assertEqual(case["inventory"].available["book"], 3)
        self.assertEqual(len(outcome["results"]), 1)

    def test_direct_end_does_not_reserve(self):
        case = lesson.fixture("direct")
        outcome = lesson.drive(case, self.runner)
        self.assertEqual(outcome["status"], "end_turn")
        self.assertEqual(case["inventory"].available["book"], 5)
        self.assertEqual(case["inventory"].executions, [])

    def test_partial_response_never_executes(self):
        for name in ("max_tokens", "incomplete_json"):
            with self.subTest(scenario=name):
                case = lesson.fixture(name)
                with self.assertRaises(lesson.BOOK.ProtocolError):
                    lesson.drive(case, self.runner)
                self.assertEqual(case["inventory"].executions, [])
                self.assertEqual(case["inventory"].available["book"], 5)

    def test_cases_have_fresh_inventory(self):
        first, second = lesson.fixture("allow"), lesson.fixture("allow")
        self.assertIsNot(first["inventory"], second["inventory"])
        self.assertIsNot(first["model"], second["model"])
        lesson.drive(first, self.runner)
        self.assertEqual(second["inventory"].available["book"], 5)
        self.assertEqual(second["model"].requests, [])
        lesson.drive(second, self.runner)
        self.assertEqual(second["inventory"].available["book"], 3)


if __name__ == "__main__":
    unittest.main()
