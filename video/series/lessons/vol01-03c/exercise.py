"""Local discovery teaching model. No model API, remote MCP or installation."""

import argparse
from copy import deepcopy
import json
from pathlib import Path
import unittest

from tool_roundtrip import Inventory, tool_call
from tool_visibility import CATALOG, dispatch_for_request

DISCOVER = {
    "name": "discover", "description": "Find tool summaries by a literal keyword.",
    "input_schema": {"type": "object", "properties": {"query": {"type": "string"}},
                     "required": ["query"], "additionalProperties": False},
}
SUMMARIES = {"stock": "查库存：读取一本书的可用数量", "reserve": "预留：给一本书留出指定数量"}


class Discovery:
    """Separate a summary index, copied schemas and immutable request snapshots."""

    def __init__(self):
        self.loaded = {}
        self.events = []

    def search(self, query):
        if not isinstance(query, str) or not query.strip():
            raise ValueError("a nonempty search term is required")
        term = query.strip().casefold()
        found = [{"name": name, "summary": summary} for name, summary in SUMMARIES.items()
                 if term in (name + " " + summary).casefold()]
        self.events.append({"event": "search", "query": query, "matches": deepcopy(found)})
        return found

    def load(self, name):
        if name not in CATALOG:
            self.events.append({"event": "load_failed", "name": name})
            raise ValueError("unknown catalog name")
        reused = name in self.loaded
        self.loaded.setdefault(name, deepcopy(CATALOG[name]))
        self.events.append({"event": "load", "name": name, "reused": reused})
        return deepcopy(self.loaded[name])

    def request(self):
        definitions = [deepcopy(CATALOG["stock"]), deepcopy(DISCOVER)]
        definitions += [deepcopy(schema) for name, schema in self.loaded.items() if name != "stock"]
        return {"messages": [{"role": "user", "content": "Reserve two copies of book."}],
                "tools": definitions}


CASES = {"A": "discovered", "B": "stale", "C": "denied", "D": "ready"}
LABELS = {
    "A": ("本轮范围检查", "只有搜索摘要；尚未加载定义"),
    "B": ("本轮范围检查", "加载完成；使用的仍是旧请求"),
    "C": ("权限拒绝", "新请求提供了定义；权限为 deny"),
    "D": ("预留成功", "新请求提供定义；获准执行；库存 3"),
}


def byte_size(tools):
    """UTF-8 JSON bytes only, never token count, cost or latency."""
    return len(json.dumps(tools, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))


def scenario(name):
    discovery, inventory, policy_calls = Discovery(), Inventory(), []
    initial = discovery.request()
    query = "配送" if name == "miss" else "预留"
    found = discovery.search(query)
    loaded = name in {"stale", "denied", "ready"}
    if loaded:
        discovery.load("reserve")
    request = discovery.request() if name in {"denied", "ready"} else initial
    decision = "deny" if name == "denied" else "allow"

    def policy(tool, args):
        policy_calls.append({"name": tool, "input": deepcopy(args), "decision": decision})
        return decision

    result = None
    if name != "miss":
        call = tool_call("reserve-1", "reserve", sku="book", quantity=2)
        result = json.loads(dispatch_for_request(call, request, inventory, policy)["content"])
    return {"name": name, "query": query, "found": found, "events": discovery.events,
            "loaded": deepcopy(discovery.loaded), "initial_request": initial,
            "request": request, "offered": [tool["name"] for tool in request["tools"]],
            "policy_calls": policy_calls, "executions": len(inventory.executions),
            "inventory": inventory.available["book"], "reservations": inventory.reservations,
            "result": result}


def evidence():
    rows = {name: scenario(name) for name in [*CASES.values(), "miss"]}
    initial = Discovery().request()
    return {"rows": rows,
            "answers": [{"case": c, "stage": LABELS[c][0], "label": LABELS[c][1],
                         "executions": rows[n]["executions"], "inventory": rows[n]["inventory"]}
                        for c, n in CASES.items()],
            "sizes": {"unit": "UTF-8 JSON bytes; not tokens", "eager": byte_size(list(CATALOG.values())),
                      "initial": byte_size(initial["tools"]),
                      "loaded": byte_size(rows["ready"]["request"]["tools"])},
            "scope": "literal local search; definitions already in memory; scripted calls; no model requests"}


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
            print(f"{name}: found={len(row['found'])} loaded={len(row['loaded'])} "
                  f"offered={','.join(row['offered'])} executions={row['executions']} "
                  f"remaining={row['inventory']} result={(row['result'] or {}).get('code', 'ok' if row['result'] else 'no_call')}")
        return
    print(json.dumps(value, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
