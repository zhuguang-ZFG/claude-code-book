"""Record the unchanged book tool-visibility experiment for lesson 03B."""

import argparse
from copy import deepcopy
import json
from pathlib import Path
import unittest

from tool_roundtrip import Inventory, tool_call
from tool_visibility import CATALOG, dispatch_for_request, make_request

SCENARIOS = {
    "hidden": (("stock",), "allow", 2),
    "ask": (("reserve",), "ask", 2),
    "deny": (("reserve",), "deny", 2),
    "allow": (("reserve",), "allow", 2),
    "unavailable": (("reserve",), "allow", 6),
    "both": (("stock", "reserve"), "allow", 2),
}
CASES = {"A": "hidden", "B": "deny", "C": "ask", "D": "unavailable"}
LABELS = {"hidden": ("本轮范围检查", "请求只有 stock；权限函数未调用"),
          "deny": ("权限拒绝", "请求提供 reserve；权限返回 deny"),
          "ask": ("需要确认", "权限返回 ask；本例没有交互审批器"),
          "unavailable": ("库存不足", "请求六本；执行一次；可用仅五本")}


def scenario(name):
    names, decision, quantity = SCENARIOS[name]
    inventory = Inventory()
    request = make_request(names)
    call = tool_call("reserve-1", "reserve", sku="book", quantity=quantity)
    policy_calls = []

    def policy(tool, args):
        policy_calls.append({"name": tool, "input": deepcopy(args), "decision": decision})
        return decision

    result = dispatch_for_request(call, request, inventory, policy)
    return {"name": name, "registered": list(CATALOG), "offered": [t["name"] for t in request["tools"]],
            "request": request, "call": call, "policy_calls": policy_calls,
            "executions": len(inventory.executions), "execution_names": inventory.executions,
            "inventory": inventory.available["book"], "reservations": inventory.reservations,
            "result": json.loads(result["content"]), "tool_result": result}


def evidence():
    rows = {name: scenario(name) for name in SCENARIOS}
    answers = [{"case": letter, "stage": LABELS[name][0], "label": LABELS[name][1],
                "executions": rows[name]["executions"], "inventory": rows[name]["inventory"]}
               for letter, name in CASES.items()]
    return {"rows": rows, "answers": answers, "scope": "original book code; scripted calls; in-memory inventory"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=CASES)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--answers", action="store_true")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        suite = unittest.defaultTestLoader.discover(str(Path(__file__).parent), pattern="test_exercise.py")
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        raise SystemExit(0 if result.wasSuccessful() else 1)
    if args.case:
        value = scenario(CASES[args.case])
    elif args.answers:
        value = evidence()["answers"]
    elif args.json:
        value = evidence()
    else:
        for name, row in evidence()["rows"].items():
            print(f"{name}: registered={len(row['registered'])} offered={','.join(row['offered'])} "
                  f"executions={row['executions']} remaining={row['inventory']} "
                  f"result={row['result'].get('code', 'ok')}")
        return
    print(json.dumps(value, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
