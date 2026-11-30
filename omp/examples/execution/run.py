"""Observe a fixed child process; the child outcome is recorded in JSON."""
import argparse
import json
from pathlib import Path
import subprocess
import sys


def observe(scenario):
    worker = Path(__file__).with_name("worker.py")
    with subprocess.Popen(
        [sys.executable, "-X", "utf8", "-B", str(worker), scenario],
        cwd=worker.parent,
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, encoding="utf-8",
    ) as process:
        try:
            initial_output = process.stdout.readline().rstrip("\r\n")
            initial_returncode = process.poll()
            stdout, stderr = process.communicate("continue\n", timeout=10)
        except BaseException:
            process.kill()
            process.communicate()
            raise
    result = json.loads(stdout)
    # Fixed exercise contract: three tests, no failures, errors, or skips.
    accepted = (
        process.returncode == 0 and result["tests_run"] == 3
        and result["failures"] == result["errors"] == result["skipped"] == 0
    )
    return {
        "scenario": scenario,
        "initial_output": initial_output,
        "initial_returncode": initial_returncode,
        "returncode": process.returncode,
        **result,
        "accepted": accepted,
        "test_log": stderr,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", choices=("pass", "fail", "empty"))
    args = parser.parse_args()
    print(json.dumps(observe(args.scenario), ensure_ascii=False, indent=2))
    return 0  # Observation completed; inspect the child's returncode/accepted.


if __name__ == "__main__":
    raise SystemExit(main())
