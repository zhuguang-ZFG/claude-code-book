"""Stop at a marked line with bdb and record state without editing the source."""
import argparse
import bdb
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "pricing.py"
CASE = {"prices": [1200, 300], "quantities": [1, 2], "coupon_cents": 500}
EXPECTED = 1300
MARKERS = {"hit": "before-total", "miss": "empty-order"}


def marker_line(marker):
    tag = f"# breakpoint: {marker}"
    for number, text in enumerate(SOURCE.read_text(encoding="utf-8").splitlines(), 1):
        if text.rstrip().endswith(tag):
            return number
    raise ValueError(f"marker not found: {marker}")


class Recorder(bdb.Bdb):
    """Record every stop at one source line, then continue."""

    def __init__(self, line):
        super().__init__()
        self.target = self.canonic(str(SOURCE))
        self.line = line
        self.stops = []

    def user_line(self, frame):
        if self.canonic(frame.f_code.co_filename) == self.target and frame.f_lineno == self.line:
            stack = [
                f.f_code.co_name for f, _ in self.get_stack(frame, None)[0]
                if self.canonic(f.f_code.co_filename) == self.target
            ]
            local_state = {
                name: value for name, value in frame.f_locals.items()
                if isinstance(value, (int, list))
            }
            self.stops.append({"line": frame.f_lineno, "stack": stack, "locals": local_state})
        self.set_continue()


def trace(scenario):
    sys.path.insert(0, str(HERE))
    import pricing  # Imported after sys.path is set; the file is never modified.

    before = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    line = marker_line(MARKERS[scenario])
    recorder = Recorder(line)
    error = recorder.set_break(str(SOURCE), line)
    if error:
        raise RuntimeError(error)
    try:
        actual = recorder.runcall(
            pricing.order_total, CASE["prices"], CASE["quantities"], CASE["coupon_cents"]
        )
    finally:
        recorder.clear_all_breaks()
        sys.settrace(None)
    after = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    return {
        "scenario": scenario,
        "breakpoint": {"marker": MARKERS[scenario], "line": line},
        "hits": len(recorder.stops),
        "stops": recorder.stops,
        "program_finished": True,
        "actual": actual,
        "expected": EXPECTED,
        "matches_expected": actual == EXPECTED,
        "source_unchanged": before == after,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", choices=tuple(MARKERS))
    args = parser.parse_args()
    print(json.dumps(trace(args.scenario), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
