"""Exercise real subprocess completion, failure, and empty test collection."""
import json
from pathlib import Path
import subprocess
import sys
import unittest


EXAMPLE = Path(__file__).resolve().parents[1] / "omp/examples/execution/run.py"


class ExecutionEvidenceTests(unittest.TestCase):
    def run_scenario(self, scenario):
        result = subprocess.run(
            [sys.executable, str(EXAMPLE), scenario],
            cwd=EXAMPLE.parent.parent,
            capture_output=True, text=True, encoding="utf-8", timeout=20,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        evidence = json.loads(result.stdout)
        self.assertEqual(evidence["initial_output"], "PASS: preliminary check")
        self.assertIsNone(evidence["initial_returncode"])
        return evidence

    def test_success_requires_completed_process_and_expected_tests(self):
        evidence = self.run_scenario("pass")
        self.assertEqual(evidence["returncode"], 0)
        self.assertEqual(evidence["tests_run"], 3)
        self.assertEqual(evidence["failures"], 0)
        self.assertTrue(evidence["accepted"])

    def test_early_pass_message_does_not_hide_later_failure(self):
        evidence = self.run_scenario("fail")
        self.assertEqual(evidence["returncode"], 1)
        self.assertEqual(evidence["tests_run"], 3)
        self.assertEqual(evidence["failures"], 2)
        self.assertFalse(evidence["accepted"])

    def test_zero_exit_with_no_tests_is_not_accepted(self):
        evidence = self.run_scenario("empty")
        self.assertEqual(evidence["returncode"], 0)
        self.assertEqual(evidence["tests_run"], 0)
        self.assertEqual(evidence["failures"], 0)
        self.assertFalse(evidence["accepted"])


if __name__ == "__main__":
    unittest.main()
