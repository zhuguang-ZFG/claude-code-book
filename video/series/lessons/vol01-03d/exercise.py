"""Local, explicit filtering model; no Claude configuration or model requests."""

import argparse
from copy import deepcopy
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import unittest

from tool_roundtrip import Inventory, tool_call
from tool_visibility import CATALOG, dispatch_for_request


@dataclass(frozen=True)
class Config:
    mode: str = "service"
    reserve_enabled: bool = True
    hidden: tuple[str, ...] = ()
    max_quantity: int = 2

    def __post_init__(self):
        if self.mode not in {"read_only", "service"}:
            raise ValueError("unknown teaching mode")
        if type(self.reserve_enabled) is not bool:
            raise ValueError("reserve_enabled must be a boolean")
        if not isinstance(self.hidden, tuple) or any(n not in CATALOG for n in self.hidden):
            raise ValueError("hidden must be a tuple of registered names")
        if len(set(self.hidden)) != len(self.hidden):
            raise ValueError("duplicate hidden names")
        if type(self.max_quantity) is not int or self.max_quantity < 1:
            raise ValueError("max_quantity must be a positive integer")


def select(config):
    """Collect all applicable reasons, then select in a documented stable order."""
    trace, definitions = [], []
    for name in sorted(CATALOG):
        reasons = []
        if config.mode == "read_only" and name != "stock":
            reasons.append("mode_excluded")
        if name in config.hidden:
            reasons.append("explicitly_hidden")
        if name == "reserve" and not config.reserve_enabled:
            reasons.append("disabled")
        trace.append({"name": name, "selected": not reasons, "reasons": reasons})
        if not reasons:
            definitions.append(deepcopy(CATALOG[name]))
    return {"config": asdict(config), "candidates": sorted(CATALOG), "trace": trace,
            "definitions": definitions}


def request_from(selection):
    return {"messages": [{"role": "user", "content": "Reserve two copies of book."}],
            "tools": deepcopy(selection["definitions"])}


CASES = {"A": "mode", "B": "disabled", "C": "denied", "D": "ready"}
CONFIGS = {
    "mode": Config(mode="read_only"),
    "disabled": Config(reserve_enabled=False),
    "denied": Config(max_quantity=1),
    "ready": Config(),
    "hidden": Config(hidden=("reserve",)),
}
LABELS = {
    "A": ("本轮范围检查", "mode_excluded：只读模式未选入预留"),
    "B": ("本轮范围检查", "disabled：预留开关关闭"),
    "C": ("权限拒绝", "定义已提供；本次要 2 本，限额为 1"),
    "D": ("预留成功", "定义已提供；本次要 2 本，限额为 2"),
}


def scenario(name):
    config = CONFIGS[name]
    selection = select(config)
    request = request_from(selection)
    inventory, policy_calls = Inventory(), []

    def policy(tool, args):
        decision = "deny" if tool == "reserve" and args["quantity"] > config.max_quantity else "allow"
        policy_calls.append({"name": tool, "input": deepcopy(args), "max_quantity": config.max_quantity,
                             "decision": decision})
        return decision

    result = json.loads(dispatch_for_request(tool_call("reserve-1", "reserve", sku="book", quantity=2),
                                            request, inventory, policy)["content"])
    return {"name": name, "selection": selection, "request": request,
            "offered": [t["name"] for t in request["tools"]], "policy_calls": policy_calls,
            "executions": len(inventory.executions), "inventory": inventory.available["book"],
            "reservations": inventory.reservations, "result": result}


def evidence():
    rows = {name: scenario(name) for name in CONFIGS}
    return {"rows": rows,
            "answers": [{"case": case, "stage": LABELS[case][0], "label": LABELS[case][1],
                         "executions": rows[name]["executions"], "inventory": rows[name]["inventory"]}
                        for case, name in CASES.items()],
            "scope": "local teaching rules; scripted calls; in-memory inventory; no model, MCP or cache measurement"}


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
            reserve = next(t for t in row["selection"]["trace"] if t["name"] == "reserve")
            print(f"{name}: offered={','.join(row['offered'])} reasons={','.join(reserve['reasons']) or 'none'} "
                  f"policy_calls={len(row['policy_calls'])} executions={row['executions']} "
                  f"remaining={row['inventory']} result={row['result'].get('code', 'ok')}")
        return
    print(json.dumps(value, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
