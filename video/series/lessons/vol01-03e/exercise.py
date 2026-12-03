"""Run four fixed, read-only ledger cases in temporary directories."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

CASES = {"A": "current", "B": "archive", "C": "empty", "D": "current"}
CHILD = Path(__file__).with_name("ledger.py").resolve()


def run_case(case):
    directory = CASES[case]
    mode = "slow" if case == "D" else "read"
    argv = ["python", "ledger.py", mode]
    with tempfile.TemporaryDirectory(prefix="lesson-03e-") as temporary:
        root = Path(temporary)
        for name, stock in (("current", 5), ("archive", 3), ("empty", None)):
            folder = root / name
            folder.mkdir()
            if stock is not None:
                (folder / "ledger.txt").write_text(f"{stock}\n", encoding="ascii")
        try:
            result = subprocess.run(
                [sys.executable, "-I", str(CHILD), mode],
                cwd=root / directory, capture_output=True, shell=False,
                timeout=2 if case == "D" else 10,
            )
            status, exit_code = "exited", result.returncode
            stdout, stderr = result.stdout, result.stderr
        except subprocess.TimeoutExpired as exc:
            status, exit_code = "timed_out", None
            stdout, stderr = exc.stdout, exc.stderr
        except OSError as exc:
            status, exit_code = "not_started", None
            stdout, stderr = None, str(exc).encode("utf-8")
    return {
        "case": case, "cwd": directory, "argv_display": argv, "status": status,
        "exit_code": exit_code, "stdout": (stdout or b"").decode("utf-8").strip(),
        "stderr": (stderr or b"").decode("utf-8").strip(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--case", choices=CASES)
    options.add_argument("--json", action="store_true")
    options.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        import unittest
        import test_exercise

        suite = unittest.defaultTestLoader.loadTestsFromModule(test_exercise)
        raise SystemExit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
    records = [run_case(case) for case in ([args.case] if args.case else CASES)]
    if args.json or args.case:
        print(json.dumps(records[0] if args.case else records, indent=2))
    else:
        for row in records:
            print(f"{row['case']}: cwd={row['cwd']}; {row['status']}; exit={row['exit_code']}; "
                  f"stdout={row['stdout']!r}; stderr={row['stderr']!r}")


if __name__ == "__main__":
    main()
