"""Separate a tool catalog, request exposure and execution in memory.

An original teaching model, not a Claude SDK implementation. Calls are scripted;
no model, network, files or real stock are involved. The request is host-owned.
"""
from __future__ import annotations

import json
from copy import deepcopy
from typing import Callable

if __package__ in (None, ""):
    from tool_roundtrip import Inventory, check_response, dispatch, reply, tool_call
else:
    from .tool_roundtrip import Inventory, check_response, dispatch, reply, tool_call


CATALOG = {
    "stock": {
        "name": "stock", "description": "Read available stock for a SKU.",
        "input_schema": {"type": "object", "properties": {"sku": {"type": "string"}},
                         "required": ["sku"], "additionalProperties": False},
    },
    "reserve": {
        "name": "reserve", "description": "Reserve a positive quantity of a SKU.",
        "input_schema": {"type": "object",
                         "properties": {"sku": {"type": "string"},
                                        "quantity": {"type": "integer", "minimum": 1}},
                         "required": ["sku", "quantity"], "additionalProperties": False},
    },
}


def make_request(names: tuple[str, ...]) -> dict:
    """Snapshot the selected schemas; authorization is a separate decision."""
    if len(set(names)) != len(names) or any(name not in CATALOG for name in names):
        raise ValueError("select distinct registered tools")
    return {"messages": [{"role": "user", "content": "Reserve two copies of book."}],
            "tools": [deepcopy(CATALOG[name]) for name in names]}


def dispatch_for_request(call: dict, request: dict, inventory: Inventory,
                         policy: Callable[[str, dict], str]) -> dict:
    """Reject even a scripted call if it was not offered in this request.

    This is an explicit host check, not a claim that hiding a schema prevents
    a model from emitting the tool's name. Deferred discovery is not simulated.
    """
    check_response(reply(call), set())
    if call["name"] not in {tool["name"] for tool in request["tools"]}:
        return {"type": "tool_result", "tool_use_id": call["id"], "is_error": True,
                "content": json.dumps({"code": "not_offered"})}
    return dispatch(call, inventory, policy)


def main() -> None:
    scenarios = [
        ("hidden", ("stock",), "allow", 2),
        ("ask", ("reserve",), "ask", 2),
        ("deny", ("reserve",), "deny", 2),
        ("allow", ("reserve",), "allow", 2),
        ("unavailable", ("reserve",), "allow", 6),
    ]
    for label, names, decision, quantity in scenarios:
        inventory = Inventory()
        request = make_request(names)
        call = tool_call("reserve-1", "reserve", sku="book", quantity=quantity)
        result = dispatch_for_request(call, request, inventory, lambda _n, _a: decision)
        code = json.loads(result["content"]).get("code", "ok")
        print(f"{label}: registered={len(CATALOG)} offered={len(request['tools'])} "
              f"executions={len(inventory.executions)} remaining={inventory.available['book']} "
              f"result={code}")


if __name__ == "__main__":
    main()
