"""Offline capacity/recovery experiments. Units and responses are fictional.

No tokenizer, model, network, persistence, or production recovery is implemented.
The protocol and inventory experiments execute the unchanged book example.
"""

from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import sys


def book_module():
    here = Path(__file__).resolve()
    path = here.with_name("tool_roundtrip.py")
    if not path.exists():
        path = here.parents[4] / "examples/harness/tool_roundtrip.py"
    spec = importlib.util.spec_from_file_location("lesson_roundtrip", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def budget(value):
    if type(value) is not int or value < 1:
        raise ValueError("request budget must be a positive integer")


def materials(*, large=False):
    return [
        {"kind": "constraint", "units": 12 if large else 2, "text": "先确认数量，未经同意不预留"},
        {"kind": "facts", "units": 4, "text": "库存五本，用户询问两本"},
        {"kind": "log", "units": 8, "text": "重复的读取进度和检查记录"},
    ]


def compact(items):
    """A hand-authored replacement, not automatic or lossless summarization."""
    result = deepcopy(items)
    for item in result:
        if item["kind"] == "log":
            item.update(units=2, text="已读取库存；其他进度细节省略")
    return result


def required_preserved(before, after):
    required = [item for item in before if item["kind"] in {"constraint", "facts"}]
    return all(item in after for item in required)


def input_experiment(*, repair=False, large=False, max_requests=3):
    budget(max_requests)
    initial = materials(large=large)
    current = deepcopy(initial)
    requests = []
    status = "input_limit"
    for attempt in range(max_requests):
        units = sum(item["units"] for item in current)
        accepted = units <= 10
        requests.append({"attempt": attempt + 1, "items": deepcopy(current),
                         "units": units, "capacity": 10, "accepted": accepted,
                         "reason": "end_turn" if accepted else "input_too_long"})
        if accepted:
            status = "end_turn"
            break
        if repair and attempt == 0:
            candidate = compact(current)
            if not required_preserved(initial, candidate):
                status = "constraint_lost"
                break
            current = candidate
    return {"status": status, "requests": requests,
            "accepted": sum(row["accepted"] for row in requests),
            "constraint_preserved": required_preserved(initial, current)}


PLAN = ["一、核对库存", "二、确认数量", "三、记录结果", "四、检查回执", "五、核对库存变化"]


def scripted_text(messages):
    """Return two complete plan lines per call; history controls the cursor."""
    prefix = [line for message in messages if message["role"] == "assistant"
              for line in message["lines"]]
    if prefix != PLAN[:len(prefix)]:
        raise ValueError("script only accepts its own exact prefix")
    end = min(len(prefix) + 2, len(PLAN))
    return {"lines": PLAN[len(prefix):end],
            "stop_reason": "end_turn" if end == len(PLAN) else "max_tokens"}


def output_experiment(*, continue_text=True, max_requests=3):
    budget(max_requests)
    initial = [{"role": "user", "text": "给出五步核对清单"}]
    messages, requests, pieces = deepcopy(initial), [], []
    status = "request_limit"
    for attempt in range(max_requests):
        snapshot = deepcopy(messages if continue_text else initial)
        response = scripted_text(snapshot)
        requests.append({"attempt": attempt + 1, "messages": snapshot,
                         "accepted": True, "response": deepcopy(response)})
        pieces.extend(response["lines"])
        if response["stop_reason"] == "end_turn":
            status = "end_turn"
            break
        if continue_text:
            messages.extend([
                {"role": "assistant", "lines": deepcopy(response["lines"])},
                {"role": "user", "text": "接着已有清单继续，避免重复"},
            ])
    return {"status": status, "requests": requests, "accepted": len(requests),
            "pieces": pieces, "unique_lines": len(set(pieces))}


def protocol_experiments():
    book = book_module()
    cases = []
    for name in ("max_tokens", "incomplete_json"):
        call = book.tool_call("call-1", "reserve", sku="book", quantity=2)
        reason = "max_tokens" if name == "max_tokens" else "tool_use"
        if name == "incomplete_json":
            call["input"] = '{"sku":"book","quantity":'
        model = book.ScriptedModel([book.reply(call, stop_reason=reason)])
        inventory = book.Inventory()
        try:
            book.run(model, inventory, lambda _n, _a: "allow")
        except book.ProtocolError as exc:
            error = str(exc)
        else:
            raise AssertionError("partial response unexpectedly accepted")
        cases.append({"scenario": name, "error": "ProtocolError", "detail": error,
                      "requests": len(model.requests), "executions": len(inventory.executions),
                      "inventory": inventory.available["book"]})
    return cases


def replay_experiment():
    book = book_module()
    inventory = book.Inventory()
    snapshots = []
    for attempt in range(2):
        model = book.ScriptedModel([
            book.reply(book.tool_call("call-1", "reserve", sku="book", quantity=2))])
        result = book.run(model, inventory, lambda _n, _a: "allow", max_requests=1)
        snapshots.append({"run": attempt + 1, "status": result["status"],
                          "executions": len(inventory.executions),
                          "inventory": inventory.available["book"]})
    return snapshots


def experiment():
    inputs = {"unchanged": input_experiment(), "compact": input_experiment(repair=True),
              "still_large": input_experiment(repair=True, large=True, max_requests=2)}
    outputs = {"continue": output_experiment(), "restart": output_experiment(continue_text=False),
               "limited": output_experiment(max_requests=2)}
    before = materials()
    lossy = [item for item in compact(before) if item["kind"] != "constraint"]
    cases = [("unchanged", inputs["unchanged"]), ("compact", inputs["compact"]),
             ("limited", outputs["limited"])]
    return {"scope": "offline scripted teaching; units are NOT tokens; no real model",
            "input": inputs, "output": outputs, "protocol": protocol_experiments(),
            "replay": replay_experiment(),
            "lossy": {"units": sum(item["units"] for item in lossy),
                      "constraint_preserved": required_preserved(before, lossy),
                      "sent": False},
            "answers": [{"scenario": name, "requests": len(row["requests"]),
                         "accepted": row["accepted"], "status": row["status"]}
                        for name, row in cases]}


def main():
    data = experiment()
    if "--json" in sys.argv or "--answers" in sys.argv:
        print(json.dumps(data["answers"] if "--answers" in sys.argv else data,
                         ensure_ascii=False, indent=2))
        return
    for row in data["answers"]:
        print(f"{row['scenario']}: requests={row['requests']} accepted={row['accepted']} status={row['status']}")
    for row in data["protocol"]:
        print(f"{row['scenario']}: {row['error']} executions={row['executions']} inventory={row['inventory']}")
    print("Use --json for request snapshots; --answers after completing the worksheet.")


if __name__ == "__main__":
    main()
