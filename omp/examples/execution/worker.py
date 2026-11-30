"""A fixed teaching fixture: early output, then a real unittest result."""
import argparse
import json
import sys
import unittest


def make_suite(scenario):
    def clamp(value, lower, upper):
        if scenario == "fail":
            return value  # Deliberate bug: ignores the bounds.
        return min(upper, max(lower, value))

    class ClampChecks(unittest.TestCase):
        def test_below(self):
            self.assertEqual(clamp(-2, 0, 10), 0)

        def test_inside(self):
            self.assertEqual(clamp(5, 0, 10), 5)

        def test_above(self):
            self.assertEqual(clamp(12, 0, 10), 10)

    if scenario == "empty":
        return unittest.TestSuite()
    return unittest.defaultTestLoader.loadTestsFromTestCase(ClampChecks)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", choices=("pass", "fail", "empty"))
    args = parser.parse_args()
    print("PASS: preliminary check", flush=True)
    # The parent can observe a live process deterministically, without sleep.
    if sys.stdin.readline().strip() != "continue":
        raise SystemExit("expected the parent to send continue")
    result = unittest.TextTestRunner(stream=sys.stderr, verbosity=2).run(
        make_suite(args.scenario)
    )
    print(json.dumps({
        "tests_run": result.testsRun,
        "failures": len(result.failures),
        "errors": len(result.errors),
        "skipped": len(result.skipped),
    }), flush=True)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
