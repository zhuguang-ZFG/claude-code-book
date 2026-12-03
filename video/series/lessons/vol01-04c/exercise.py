"""Inspect a simulated permission trace and a separate execution receipt."""

import argparse
import json
from pathlib import Path
import unittest


COMMAND = "git status"
RULES = (("deny", "git diff"), ("allow", "git log"))
CASES = {
    "A": ("预览目录，收到成功回条", "preview/", "default"),
    "B": ("归档目录，默认模式待确认", "archive/", "default"),
    "C": ("归档目录，不询问模式拒绝", "archive/", "dontAsk"),
    "D": ("预览目录，收到错误回条", "preview/", "default"),
}
CONTEXT = {"preview/": "allow", "archive/": "passthrough"}
AFTER_CONTEXT = {"default": "ask", "dontAsk": "deny"}
RECEIPTS = {"A": (0, "工作区干净"), "D": (128, "当前目录不是 Git 仓库")}
CONTEXT_LABELS = {"allow": "允许", "passthrough": "交给下一步"}
NEXT_LABELS = {"allow": "可以调用", "ask": "等待确认", "deny": "模式拒绝"}


def run_case(case, *, advance=False):
    label, directory, mode = CASES[case]
    cards = [{"effect": effect, "selector": f"Bash({target})", "matches": target == COMMAND}
             for effect, target in RULES]
    context = CONTEXT[directory]
    decision = AFTER_CONTEXT[mode] if context == "passthrough" else context
    receipt = None
    if advance and decision == "allow":
        code, message = RECEIPTS[case]
        receipt = {"exit_code": code, "summary": message, "simulated": True}
    receipt_label = (f"退出码 {receipt['exit_code']} · {receipt['summary']}" if receipt else
                     "回条待收" if decision == "allow" else "回条空着")
    return {"case": case, "label": label, "result": {
        "command": COMMAND, "directory": directory, "mode": mode,
        "cards": cards, "rule": "unmatched", "context": context,
        "decision": decision, "receipt": receipt,
        "before": f"{COMMAND} · {directory} · {mode}",
        "after": f"规则未命中 → {CONTEXT_LABELS[context]} → {NEXT_LABELS[decision]} · {receipt_label}",
    }}


def walkthrough():
    return {"command": COMMAND, "cards": run_case("A")["result"]["cards"],
            "before_error_receipt": run_case("D")["result"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    option = parser.add_mutually_exclusive_group()
    option.add_argument("--case", choices=CASES)
    option.add_argument("--json", action="store_true", help="Show the complete traces")
    option.add_argument("--walkthrough", action="store_true")
    option.add_argument("--test", action="store_true")
    parser.add_argument("--advance", action="store_true", help="Supply the simulated receipt for A or D")
    args = parser.parse_args()
    if args.advance and args.case not in RECEIPTS:
        parser.error("--advance requires --case A or --case D")
    if args.test:
        tests = unittest.defaultTestLoader.discover(str(Path(__file__).parent), pattern="test_exercise.py")
        return int(not unittest.TextTestRunner(verbosity=2).run(tests).wasSuccessful())
    if args.json:
        data = [run_case(case, advance=True) for case in CASES]
    elif args.walkthrough:
        data = walkthrough()
    else:
        data = run_case(args.case or "A", advance=args.advance)
    print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
