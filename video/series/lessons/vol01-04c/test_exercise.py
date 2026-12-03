import unittest

from exercise import run_case


class TraceTests(unittest.TestCase):
    def test_directory_comparison_changes_only_context_input(self):
        a, b = (run_case(case)["result"] for case in ("A", "B"))
        for field in ("command", "mode", "cards", "rule"):
            self.assertEqual(a[field], b[field])
        self.assertNotEqual(a["directory"], b["directory"])
        self.assertEqual((a["context"], a["decision"]), ("allow", "allow"))
        self.assertEqual((b["context"], b["decision"]), ("passthrough", "ask"))
        self.assertFalse(any(rule["matches"] for rule in a["cards"]))

    def test_mode_comparison_preserves_rule_and_context_results(self):
        b, c = (run_case(case, advance=True)["result"] for case in ("B", "C"))
        for field in ("command", "directory", "cards", "rule", "context"):
            self.assertEqual(b[field], c[field])
        self.assertEqual((b["mode"], b["decision"]), ("default", "ask"))
        self.assertEqual((c["mode"], c["decision"]), ("dontAsk", "deny"))
        self.assertIsNone(b["receipt"])
        self.assertIsNone(c["receipt"])

    def test_permission_does_not_complete_execution(self):
        for case, code in (("A", 0), ("D", 128)):
            with self.subTest(case=case):
                before = run_case(case)["result"]
                after = run_case(case, advance=True)["result"]
                self.assertIsNone(before["receipt"])
                self.assertEqual(before["decision"], "allow")
                self.assertEqual(after["decision"], "allow")
                self.assertEqual(after["receipt"]["exit_code"], code)
