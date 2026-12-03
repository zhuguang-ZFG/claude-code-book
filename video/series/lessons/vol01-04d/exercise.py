"""Practice checking the scope of a one-time approval on offline requests."""

import argparse
from dataclasses import asdict, dataclass, replace
import json
from pathlib import Path
import unittest


@dataclass(frozen=True)
class Call:
    request_id: int
    tool: str
    command: str
    directory: str


ORIGINAL = Call(17, "Bash", "git status", "archive/")
CASES = {
    "A": ("确认单已发出，仍在等答复", ORIGINAL, None),
    "B": ("17 号确认通过，收到执行回条", ORIGINAL, ORIGINAL),
    "C": ("17 号执行前发现工作目录变了", replace(ORIGINAL, directory="preview/"), ORIGINAL),
    "D": ("18 号按自己的请求重新检查", replace(ORIGINAL, request_id=18), ORIGINAL),
}


def inspect_approval(candidate, approved):
    if approved is None:
        return "ask", "等待答复"
    if candidate.request_id != approved.request_id:
        # This exercise puts every fresh request on the confirmation path.
        return "ask", "新请求待确认"
    if candidate != approved:
        return "recheck", "参数不同，重新检查"
    return "allow", "复核通过"


def run_case(case, *, advance=False):
    label, candidate, approved = CASES[case]
    decision, status = inspect_approval(candidate, approved)
    receipt = None
    if advance and decision == "allow":
        receipt = {"request_id": candidate.request_id, "exit_code": 0,
                   "summary": "工作区干净", "simulated": True}
    result = {
        "candidate": asdict(candidate), "approved": asdict(approved) if approved else None,
        "scope": "本次允许" if approved else None,
        "decision": decision, "status": status, "receipt": receipt,
        "before": f"{candidate.request_id} 号 · {candidate.tool} · {candidate.command} · {candidate.directory}",
        "after": f"{status} · " + ("退出码 0，工作区干净" if receipt else "执行回条空着"),
    }
    return {"case": case, "label": label, "result": result}


def walkthrough():
    return {"original": asdict(ORIGINAL), "before_receipt": run_case("B")["result"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--case", choices=CASES)
    options.add_argument("--json", action="store_true", help="Show the four approval traces")
    options.add_argument("--walkthrough", action="store_true")
    options.add_argument("--test", action="store_true")
    parser.add_argument("--advance", action="store_true", help="Supply the simulated execution receipt when allowed")
    args = parser.parse_args()
    if args.advance and not args.case:
        parser.error("--advance requires --case")
    if args.test:
        suite = unittest.defaultTestLoader.discover(str(Path(__file__).parent), pattern="test_exercise.py")
        return int(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
    if args.json:
        result = [run_case(case, advance=True) for case in CASES]
    elif args.walkthrough:
        result = walkthrough()
    else:
        result = run_case(args.case or "A", advance=args.advance)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
