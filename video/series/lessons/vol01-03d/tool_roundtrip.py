"""A deterministic, in-memory tool loop for Chapters 2–4.

This is an original teaching model using a small subset of Messages-shaped
blocks. It calls no SDK or model and does not implement streaming or recovery.
"""
from __future__ import annotations

import json
from copy import deepcopy
from dataclasses import dataclass, field
from typing import Callable


class ProtocolError(ValueError):
    """A complete response cannot be safely interpreted by this teaching loop."""


@dataclass
class ScriptedModel:
    replies: list[dict]
    requests: list[list[dict]] = field(default_factory=list)

    def __call__(self, messages: list[dict]) -> dict:
        index = len(self.requests)
        self.requests.append(deepcopy(messages))
        if index >= len(self.replies):
            raise ProtocolError("script has no response for this request")
        return deepcopy(self.replies[index])


@dataclass
class Inventory:
    available: dict[str, int] = field(default_factory=lambda: {"book": 5})
    reservations: list[dict] = field(default_factory=list)
    executions: list[str] = field(default_factory=list)

    def validate(self, name: str, arguments: dict) -> dict:
        expected = {"sku"} if name == "stock" else {"sku", "quantity"}
        if set(arguments) != expected:
            raise ValueError("fields do not match the tool contract")
        sku = arguments["sku"]
        if not isinstance(sku, str) or sku not in self.available:
            raise ValueError("unknown sku")
        if name == "reserve":
            quantity = arguments["quantity"]
            if type(quantity) is not int or quantity <= 0:
                raise ValueError("quantity must be a positive integer")
        return deepcopy(arguments)

    def execute(self, name: str, arguments: dict) -> dict:
        self.executions.append(name)
        sku = arguments["sku"]
        if name == "stock":
            return {"available": self.available[sku]}
        quantity = arguments["quantity"]
        if quantity > self.available[sku]:
            raise ValueError("insufficient stock")
        self.available[sku] -= quantity
        self.reservations.append({"sku": sku, "quantity": quantity})
        return {"reserved": quantity, "remaining": self.available[sku]}


def tool_call(call_id: str, name: str, **arguments) -> dict:
    return {"type": "tool_use", "id": call_id, "name": name, "input": arguments}


def reply(*blocks: dict, stop_reason: str = "tool_use") -> dict:
    return {"role": "assistant", "content": list(blocks), "stop_reason": stop_reason}


def check_response(response: dict, seen: set[str]) -> list[dict]:
    """Preflight the whole response before dispatching any of its calls."""
    if not isinstance(response, dict) or response.get("role") != "assistant":
        raise ProtocolError("expected an assistant response")
    blocks = response.get("content")
    if not isinstance(blocks, list):
        raise ProtocolError("expected a list of complete content blocks")
    calls, ids = [], set()
    for block in blocks:
        if not isinstance(block, dict):
            raise ProtocolError("content block must be an object")
        if block.get("type") == "text" and isinstance(block.get("text"), str):
            continue
        if block.get("type") != "tool_use":
            raise ProtocolError("unsupported block in this teaching protocol")
        call_id, name = block.get("id"), block.get("name")
        if not isinstance(call_id, str) or not call_id.strip():
            raise ProtocolError("tool call needs a nonempty id")
        if call_id in ids or call_id in seen:
            raise ProtocolError("tool call ids must be unique in this run")
        if not isinstance(name, str) or not name or not isinstance(block.get("input"), dict):
            raise ProtocolError("tool call needs a name and complete input object")
        ids.add(call_id)
        calls.append(block)
    reason = response.get("stop_reason")
    if reason not in {"tool_use", "end_turn"}:
        raise ProtocolError("unsupported stop reason; do not execute a partial response")
    if (reason == "tool_use") != bool(calls):
        raise ProtocolError("stop reason and tool blocks disagree")
    return calls


def dispatch(call: dict, inventory: Inventory, policy: Callable[[str, dict], str]) -> dict:
    name = call["name"]
    error = None
    if name not in {"stock", "reserve"}:
        error = {"code": "unknown_tool"}
    else:
        try:
            arguments = inventory.validate(name, call["input"])
        except ValueError as exc:
            error = {"code": "invalid_input", "message": str(exc)}
        else:
            # The policy gets a copy: approval must not silently rewrite input.
            decision = policy(name, deepcopy(arguments))
            if decision == "ask":
                error = {"code": "permission_required"}
            elif decision != "allow":
                error = {"code": "permission_denied"}
            else:
                try:
                    value = inventory.execute(name, arguments)
                except ValueError as exc:
                    error = {"code": "tool_error", "message": str(exc)}
    return {"type": "tool_result", "tool_use_id": call["id"],
            "is_error": error is not None,
            "content": json.dumps(error if error is not None else value, sort_keys=True)}


def run(model: Callable[[list[dict]], dict], inventory: Inventory,
        policy: Callable[[str, dict], str], *, max_requests: int = 3) -> dict:
    if type(max_requests) is not int or max_requests < 1:
        raise ValueError("max_requests must be a positive integer")
    messages = [{"role": "user", "content": "Reserve two copies of book."}]
    seen: set[str] = set()
    results: list[dict] = []
    status = "request_limit"
    for _ in range(max_requests):
        response = model(deepcopy(messages))
        calls = check_response(response, seen)
        messages.append({"role": "assistant", "content": deepcopy(response["content"])})
        if not calls:
            status = "end_turn"
            break
        batch = []
        for call in calls:
            seen.add(call["id"])
            batch.append(dispatch(call, inventory, policy))
        results.extend(batch)
        messages.append({"role": "user", "content": batch})
    return {"status": status, "messages": messages, "results": results}


def main() -> None:
    scenarios = [
        ("allow", 2, "allow", 2),
        ("deny", 2, "deny", 2),
        ("ask", 2, "ask", 2),
        ("invalid", -1, "allow", 2),
        ("limit", 2, "allow", 1),
    ]
    for label, quantity, decision, budget in scenarios:
        inventory = Inventory()
        model = ScriptedModel([
            reply(tool_call("call-1", "reserve", sku="book", quantity=quantity)),
            reply({"type": "text", "text": "Script finished; check the ledger."}, stop_reason="end_turn"),
        ])
        outcome = run(model, inventory, lambda _name, _args: decision, max_requests=budget)
        result = outcome["results"][0]
        code = json.loads(result["content"]).get("code", "ok")
        print(f"{label}: status={outcome['status']} requests={len(model.requests)} "
              f"executions={len(inventory.executions)} reservations={len(inventory.reservations)} "
              f"result={code}")


if __name__ == "__main__":
    main()
