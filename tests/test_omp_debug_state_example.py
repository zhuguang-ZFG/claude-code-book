"""Run the debugger-state exercise and check what each breakpoint observed."""
import json
from pathlib import Path
import subprocess
import sys
import unittest


EXAMPLE_DIR = Path(__file__).resolve().parents[1] / "omp/examples/debug-state"


class DebugStateExampleTests(unittest.TestCase):
    def trace(self, scenario):
        result = subprocess.run(
            [sys.executable, "-B", str(EXAMPLE_DIR / "trace.py"), scenario],
            capture_output=True, text=True, encoding="utf-8", timeout=20,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        evidence = json.loads(result.stdout)
        self.assertTrue(evidence["source_unchanged"])
        self.assertEqual(evidence["actual"], 800)
        self.assertFalse(evidence["matches_expected"])
        return evidence

    def test_check_fails_before_tracing(self):
        result = subprocess.run(
            [sys.executable, "-B", "-m", "unittest", "check_pricing"],
            cwd=EXAMPLE_DIR, capture_output=True, text=True, encoding="utf-8", timeout=20,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("FAILED (failures=1)", result.stderr)

    def test_hit_records_state_at_marked_line(self):
        evidence = self.trace("hit")
        self.assertEqual(evidence["hits"], 1)
        stop = evidence["stops"][0]
        self.assertEqual(stop["line"], evidence["breakpoint"]["line"])
        self.assertEqual(stop["stack"], ["order_total"])
        self.assertEqual(stop["locals"]["subtotal"], 1800)
        self.assertEqual(stop["locals"]["discount"], 1000)

    def test_unreached_breakpoint_lets_program_finish(self):
        evidence = self.trace("miss")
        self.assertEqual(evidence["hits"], 0)
        self.assertEqual(evidence["stops"], [])
        self.assertTrue(evidence["program_finished"])


if __name__ == "__main__":
    unittest.main()
