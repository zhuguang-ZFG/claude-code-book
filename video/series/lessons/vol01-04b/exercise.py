"""Practice offline with four sets of exact Bash rules for git status."""

import argparse
import json
from pathlib import Path
import unittest


COMMAND = "git status"
SELECTOR = f"Bash({COMMAND})"
PRIORITY = ("deny", "ask", "allow")
CASES = {
    "A": ("只有允许命中", (("allow", SELECTOR),)),
    "B": ("允许和询问同时命中", (("allow", SELECTOR), ("ask", SELECTOR))),
    "C": ("三条规则同时命中", (("allow", SELECTOR), ("ask", SELECTOR), ("deny", SELECTOR))),
    "D": ("两条规则都未命中", (("deny", "Bash(git diff)"), ("allow", "Bash(git log)"))),
}
NEXT_STEP = {
    "allow": ("规则允许", "继续调用"),
    "ask": ("规则询问", "等待确认"),
    "deny": ("规则拒绝", "停止调用"),
    "unmatched": ("规则未命中", "继续评估上下文"),
}
SIMULATED_RECEIPT = {"exit_code": 0, "summary": "工作区干净", "simulated": True}


def run_case(case, *, advance=False):
    label, rules = CASES[case]
    cards = [{"effect": effect, "selector": selector, "matches": selector == SELECTOR}
             for effect, selector in rules]
    matched = {card["effect"] for card in cards if card["matches"]}
    verdict = next((effect for effect in PRIORITY if effect in matched), "unmatched")
    decision, next_step = NEXT_STEP[verdict]
    receipt = dict(SIMULATED_RECEIPT) if advance and verdict == "allow" else None
    return {
        "case": case,
        "label": label,
        "result": {
            "cards": cards,
            "verdict": verdict,
            "decision": decision,
            "next_step": next_step,
            "receipt": receipt,
            "before": f"{SELECTOR} · " + " / ".join(f"{e} {s}" for e, s in rules),
            "after": f"{decision} → {next_step} · " + ("模拟回条：工作区干净" if receipt else "无执行回条"),
        },
    }


def walkthrough():
    return {"command": COMMAND, "priority": PRIORITY, "executed": run_case("A", advance=True)["result"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--case", choices=CASES)
    mode.add_argument("--json", action="store_true", help="Show all four cases")
    mode.add_argument("--walkthrough", action="store_true")
    mode.add_argument("--test", action="store_true")
    parser.add_argument("--advance", action="store_true", help="Continue case A through the simulated tool")
    args = parser.parse_args()
    if args.advance and args.case != "A":
        parser.error("--advance requires --case A")
    if args.test:
        tests = unittest.defaultTestLoader.discover(str(Path(__file__).parent), pattern="test_exercise.py")
        return int(not unittest.TextTestRunner(verbosity=2).run(tests).wasSuccessful())
    if args.json:
        data = [run_case(case) for case in CASES]
    elif args.walkthrough:
        data = walkthrough()
    else:
        data = run_case(args.case or "A", advance=args.advance)
    print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
