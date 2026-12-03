"""Offline tool-contract lesson. This is not a production SDK or a full validator."""

import argparse
from copy import deepcopy
from dataclasses import asdict, dataclass, field
import json
import math
from pathlib import Path
import sys
import unittest


INPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "book_id": {"type": "string", "minLength": 1, "description": "书目编号"},
        "quantity": {"type": "integer", "minimum": 1, "maximum": 3, "description": "本次预留本数"},
    },
    "required": ["book_id", "quantity"],
    "additionalProperties": False,
}
CATALOG = {"circuits": "电路入门"}


@dataclass(frozen=True)
class Arguments:
    book_id: str
    quantity: int


@dataclass(frozen=True)
class Tool:
    name: str = "reserve_books"
    aliases: tuple = ("reserve",)
    description: str = "为指定书目预留 1 至 3 本；仍需权限和库存检查。"


class Registry:
    def __init__(self):
        self._names = {}

    def add(self, tool):
        names = (tool.name, *tool.aliases)
        if any(not isinstance(name, str) or not name for name in names):
            raise ValueError("Tool names must be nonempty strings")
        if len(set(names)) != len(names) or any(name in self._names for name in names):
            raise ValueError("Tool name or alias collision")
        self._names.update({name: tool for name in names})

    def resolve(self, name):
        return self._names.get(name) if isinstance(name, str) else None


def tool_card():
    tool = Tool()
    return {"name": tool.name, "aliases": list(tool.aliases), "description": tool.description,
            "input_schema": deepcopy(INPUT_SCHEMA)}


def schema_errors(value, schema, path="input"):
    """Only the object/string/integer subset declared above; no schema coercion."""
    kind = schema["type"]
    if kind == "object":
        if not isinstance(value, dict) or any(not isinstance(key, str) for key in value):
            return [f"{path}: expected object with string keys"]
        errors = [f"{path}.{key}: required" for key in schema["required"] if key not in value]
        if schema["additionalProperties"] is False:
            errors += [f"{path}.{key}: unexpected field" for key in sorted(value) if key not in schema["properties"]]
        for key, child in schema["properties"].items():
            if key in value:
                errors += schema_errors(value[key], child, f"{path}.{key}")
        return errors
    if kind == "string":
        return [] if isinstance(value, str) and len(value) >= schema["minLength"] else [f"{path}: expected nonempty string"]
    if kind == "integer":
        # JSON Schema treats 2 and 2.0 alike; Python bool must not pass as an int.
        integral = type(value) is int or (type(value) is float and math.isfinite(value) and value.is_integer())
        if not integral:
            return [f"{path}: expected integer value; strings and booleans are rejected"]
        return [] if schema["minimum"] <= value <= schema["maximum"] else [f"{path}: expected 1..3"]
    raise ValueError(f"Unsupported lesson schema type: {kind}")


def validate_arguments(raw):
    errors = schema_errors(raw, INPUT_SCHEMA)
    if errors:
        return None, errors
    return Arguments(raw["book_id"], int(raw["quantity"])), []


@dataclass
class Inventory:
    remaining: int = 5
    executions: int = 0
    reservations: list = field(default_factory=list)

    def reserve(self, args):
        self.executions += 1
        if args.quantity > self.remaining:
            return {"ok": False, "code": "insufficient_stock", "reserved": 0, "remaining": self.remaining}
        self.remaining -= args.quantity
        self.reservations.append(asdict(args))
        return {"ok": True, "code": "ok", "reserved": args.quantity, "remaining": self.remaining}


def present(result):
    if result["ok"]:
        return f"已预留 {result['reserved']} 本，剩余 {result['remaining']} 本"
    return {"insufficient_stock": "库存不足，未预留", "permission_denied": "权限拒绝，未执行",
            "schema_error": "参数不符合本课规则", "unknown_tool": "找不到这个工具名称",
            "unknown_book": "书目不存在，未执行"}[result["code"]]


def invoke(name, raw, *, allowed=True, remaining=5, policy=None):
    registry = Registry()
    registry.add(Tool())
    inventory = Inventory(remaining)
    events = []
    record = {"requested_name": deepcopy(name), "raw_input": deepcopy(raw), "inventory_before": remaining,
              "canonical_name": None, "validated_input": None, "permission_input": None,
              "executed_input": None, "permission_checks": 0}

    def event(kind, **details):
        events.append({"seq": len(events) + 1, "kind": kind, **deepcopy(details)})

    def finish(code, *, stage, result=None):
        result = result or {"ok": False, "code": code, "reserved": 0, "remaining": inventory.remaining}
        event("result", code=code, stage=stage)
        return {**record, "stage": stage, "result": result, "display": present(result),
                "events": events, "executions": inventory.executions, "inventory": inventory.remaining,
                "reservations": deepcopy(inventory.reservations)}

    event("received", name=name)
    tool = registry.resolve(name)
    if tool is None:
        event("lookup_rejected")
        return finish("unknown_tool", stage="lookup")
    record["canonical_name"] = tool.name
    event("resolved", canonical_name=tool.name)
    args, errors = validate_arguments(deepcopy(raw))
    if errors:
        event("schema_rejected", errors=errors)
        return finish("schema_error", stage="schema")
    record["validated_input"] = asdict(args)
    event("validated", arguments=asdict(args))
    if args.book_id not in CATALOG:
        event("business_rejected", book_id=args.book_id)
        return finish("unknown_book", stage="business")
    event("business_validated")
    record["permission_checks"] += 1
    record["permission_input"] = asdict(args)
    authorized = policy(tool.name, args) if policy is not None else allowed
    event("permission", allowed=authorized is True, canonical_name=tool.name, arguments=asdict(args))
    if authorized is not True:
        return finish("permission_denied", stage="permission")
    record["executed_input"] = asdict(args)
    event("tool_enter", arguments=asdict(args))
    result = inventory.reserve(args)
    event("tool_return", output=result)
    return finish(result["code"], stage="execution", result=result)


def run_case(key):
    cases = {
        "A": ("reserve", {"book_id": "circuits", "quantity": 2}, {"allowed": False}),
        "B": ("reserve_book", {"book_id": "circuits", "quantity": 2}, {}),
        "C": ("reserve_books", {"book_id": "circuits", "quantity": "2"}, {}),
        "D": ("reserve_books", {"book_id": "circuits", "quantity": 2}, {"remaining": 1}),
    }
    name, raw, options = cases[key]
    return invoke(name, raw, **options)


def experiment():
    normal = {"book_id": "circuits", "quantity": 2}
    examples = {"normal": invoke("reserve_books", normal), "alias": invoke("reserve", normal),
                "unknown": invoke("reserve_book", normal),
                "string": invoke("reserve_books", {**normal, "quantity": "2"}),
                "boolean": invoke("reserve_books", {**normal, "quantity": True}),
                "integral_float": invoke("reserve_books", {**normal, "quantity": 2.0}),
                "missing": invoke("reserve_books", {"book_id": "circuits"}),
                "extra": invoke("reserve_books", {**normal, "urgent": True}),
                "zero": invoke("reserve_books", {**normal, "quantity": 0}),
                "over_limit": invoke("reserve_books", {**normal, "quantity": 4}),
                "unknown_book": invoke("reserve_books", {**normal, "book_id": "missing"}),
                "denied": invoke("reserve_books", normal, allowed=False),
                "insufficient": invoke("reserve_books", normal, remaining=1)}
    mutable = deepcopy(normal)

    def alter_raw(_name, _args):
        mutable["quantity"] = 3
        return True

    snapshot = invoke("reserve_books", mutable, policy=alter_raw)
    snapshot["raw_after_policy"] = mutable
    cases = {key: run_case(key) for key in "ABCD"}
    labels = {"A": "权限拒绝", "B": "名称未找到", "C": "参数类型不符", "D": "库存不足"}
    answers = [{"case": key, "stage": row["stage"], "executions": row["executions"],
                "inventory": row["inventory"], "label": labels[key]} for key, row in cases.items()]
    return {"scope": "Offline teaching implementation; no model, service, persistence or full JSON Schema engine",
            "tool": tool_card(), "examples": examples, "snapshot": snapshot, "cases": cases, "answers": answers}


def run_tests():
    # Supports the delivered archive when Python isolated mode removes cwd from sys.path.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    suite = unittest.defaultTestLoader.discover(str(Path(__file__).resolve().parent), pattern="test_exercise.py")
    return unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=list("ABCD"))
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--answers", action="store_true")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        return 0 if run_tests() else 1
    if args.case:
        value = run_case(args.case)
    else:
        data = experiment()
        value = data["answers"] if args.answers else data if args.json else {
            name: {"result": row["result"]["code"], "stage": row["stage"], "executions": row["executions"], "inventory": row["inventory"]}
            for name, row in data["examples"].items()}
    print(json.dumps(value, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
