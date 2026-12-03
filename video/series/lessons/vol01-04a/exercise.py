"""Trace four permission decisions using a fixed offline git status example."""

import argparse
import json
from pathlib import Path
import unittest


COMMAND = "git status"
GATEWAY = "网关库"
PREVIEW = "预览库"
ARCHIVE = "归档库"
CASES = {
    "A": ("有允许规则", COMMAND, GATEWAY, ("allow",)),
    "B": ("命令空着", None, GATEWAY, ()),
    "C": ("允许和拒绝都命中", COMMAND, GATEWAY, ("allow", "deny")),
    "D": ("预览库等确认", COMMAND, PREVIEW, ()),
}


def simulate(command, repository, matching_rules, *, answer=None, execution_repository=None):
    """matching_rules contains the effects of rules matched to this demo request."""
    trace = []

    def record(stage, result):
        trace.append({"stage": stage, "result": result})

    def finish(status, detail, receipt=None):
        return {
            "status": status,
            "trace": trace,
            "receipt": receipt,
            "before": f"{repository} · {command or '缺少 command'}",
            "after": detail,
        }

    if not isinstance(command, str) or not command.strip():
        record("input", "invalid")
        return finish("invalid_input", "参数错误 · 无执行回条")
    record("input", "valid")

    verdict = next((effect for effect in ("deny", "ask", "allow") if effect in matching_rules), None)
    record("rules", verdict or "unmatched")
    if verdict is None:
        verdict = "ask"
        record("context", "preview_requires_approval" if repository == PREVIEW else "undecided")
    if verdict == "deny":
        return finish("denied", "规则拒绝 · 无执行回条")
    if verdict == "ask":
        if answer == "no":
            record("approval", "declined")
            return finish("declined", "用户拒绝 · 无执行回条")
        if answer != "yes":
            record("approval", "waiting")
            return finish("waiting", "待确认 · 无执行回条")
        record("approval", "approved_once")

    if execution_repository is not None and execution_repository != repository:
        record("recheck", "target_changed")
        return finish("needs_new_request", "目录已变化 · 请重新提交 · 无执行回条")
    record("recheck", "matched")
    record("execute", "simulated")
    receipt = {"repository": repository, "exit_code": 0, "stdout": "nothing to commit, working tree clean"}
    return finish("executed", "已执行（模拟） · 工作区干净", receipt)


def run_case(case, *, answer=None, execution_repository=None):
    label, command, repository, matching_rules = CASES[case]
    result = simulate(command, repository, matching_rules, answer=answer,
                      execution_repository=execution_repository)
    return {"case": case, "label": label, "result": result}


def walkthrough():
    return {
        "command": COMMAND,
        "preview": PREVIEW,
        "archive": ARCHIVE,
        "declined": run_case("D", answer="no")["result"],
        "approved": run_case("D", answer="yes")["result"],
        "changed": run_case("D", answer="yes", execution_repository=ARCHIVE)["result"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--case", choices=CASES)
    mode.add_argument("--json", action="store_true", help="Show all four cases")
    mode.add_argument("--walkthrough", action="store_true")
    mode.add_argument("--test", action="store_true")
    parser.add_argument("--answer", choices=("yes", "no"))
    parser.add_argument("--changed-repository", action="store_true")
    args = parser.parse_args()
    if (args.answer or args.changed_repository) and args.case != "D":
        parser.error("--answer and --changed-repository apply to case D")
    if args.test:
        tests = unittest.defaultTestLoader.discover(str(Path(__file__).parent), pattern="test_exercise.py")
        return int(not unittest.TextTestRunner(verbosity=2).run(tests).wasSuccessful())
    if args.walkthrough:
        data = walkthrough()
    elif args.json:
        data = [run_case(case) for case in CASES]
    else:
        data = run_case(args.case or "A", answer=args.answer,
                        execution_repository=ARCHIVE if args.changed_repository else None)
    print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
