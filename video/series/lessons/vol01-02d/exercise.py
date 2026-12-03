"""Executed test-design experiment; no model, network, or persisted inventory.

The faulty adapter is deliberate and only filters requests to ScriptedModel.
It never modifies the book loop, production files, or external services.
"""

from copy import deepcopy
import importlib.util
import io
import json
from pathlib import Path
import sys
import unittest


def load_book():
    name = "lesson_02d_book"
    if name in sys.modules:
        return sys.modules[name]
    here = Path(__file__).resolve()
    source = here.with_name("tool_roundtrip.py")
    if not source.exists():
        source = here.parents[4] / "examples/harness/tool_roundtrip.py"
    spec = importlib.util.spec_from_file_location(name, source)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


BOOK = load_book()


def fixture(name, *, inventory=None):
    if name not in {"allow", "deny", "limit", "direct", "max_tokens", "incomplete_json"}:
        raise ValueError(f"Unknown scenario: {name}")
    call = BOOK.tool_call("call-1", "reserve", sku="book", quantity=2)
    reason = "max_tokens" if name == "max_tokens" else "tool_use"
    if name == "incomplete_json":
        call["input"] = '{"sku":"book","quantity":'
    done = BOOK.reply({"type": "text", "text": "Script ended; inspect actual records."}, stop_reason="end_turn")
    replies = [done] if name == "direct" else [BOOK.reply(call, stop_reason=reason), done]
    return {"name": name, "model": BOOK.ScriptedModel(replies),
            "inventory": BOOK.Inventory() if inventory is None else inventory,
            "policy": lambda _name, _arguments: "deny" if name == "deny" else "allow",
            "max_requests": 1 if name == "limit" else 2}


def drive(case, runner=BOOK.run):
    return runner(case["model"], case["inventory"], case["policy"], max_requests=case["max_requests"])


def drop_result_runner(model, inventory, policy, *, max_requests):
    """Deliberate fault: leave the loop's history intact but omit result messages on send."""
    def filtered(messages):
        outgoing = [message for message in messages
                    if not (message["role"] == "user" and isinstance(message["content"], list)
                            and any(block.get("type") == "tool_result" for block in message["content"]))]
        return model(deepcopy(outgoing))
    return BOOK.run(filtered, inventory, policy, max_requests=max_requests)


def result_in_requests(requests):
    return any(block.get("type") == "tool_result"
               for request in requests[1:] for message in request
               if isinstance(message["content"], list) for block in message["content"])


def record(name, runner=BOOK.run):
    case = fixture(name)
    outcome, error = None, None
    try:
        outcome = drive(case, runner)
    except BOOK.ProtocolError:
        error = "ProtocolError"
    requests = deepcopy(case["model"].requests)
    return {"scenario": name, "status": outcome["status"] if outcome else error,
            "inventory": case["inventory"].available["book"],
            "executions": len(case["inventory"].executions), "requests": requests,
            "history": outcome["messages"] if outcome else None,
            "result_in_later_request": result_in_requests(requests)}


def load_tests():
    # Include packaged sibling files even when invoked with Python -I -S.
    directory = str(Path(__file__).resolve().parent)
    if directory not in sys.path:
        sys.path.insert(0, directory)
    import test_exercise
    return test_exercise.LoopTests


def run_tests(runner=BOOK.run, *, weak=False, stream=None):
    case_type = load_tests()
    names = ["test_allow_changes_inventory"] if weak else unittest.defaultTestLoader.getTestCaseNames(case_type)
    cases = [case_type(name) for name in names]
    for case in cases:
        case.runner = runner
    result = unittest.TextTestRunner(stream=stream or io.StringIO(), verbosity=2).run(unittest.TestSuite(cases))
    return {"run": result.testsRun, "failures": len(result.failures), "errors": len(result.errors),
            "passed": result.wasSuccessful(), "failed_tests": [case._testMethodName for case, _ in result.failures],
            "error_tests": [case._testMethodName for case, _ in result.errors]}


def experiment():
    records = {name: record(name) for name in ("allow", "deny", "limit", "direct", "max_tokens", "incomplete_json")}
    bad = record("allow", drop_result_runner)
    weak = run_tests(drop_result_runner, weak=True)
    red = run_tests(drop_result_runner)
    green = run_tests()
    shared = BOOK.Inventory()
    shared_values = []
    for _ in range(2):
        case = fixture("allow", inventory=shared)
        drive(case)
        shared_values.append(shared.available["book"])
    fresh_values = [record("allow")["inventory"] for _ in range(2)]
    return {"scope": "offline scripted model; unchanged book loop; deliberate faulty adapter",
            "records": records, "faulty": bad,
            "tests": {"weak_faulty": weak, "strong_faulty": red, "strong_original": green},
            "isolation": {"shared": shared_values, "fresh": fresh_values},
            "answers": [{"scenario": name, "status": records[name]["status"],
                         "inventory": records[name]["inventory"],
                         "result_in_later_request": records[name]["result_in_later_request"]}
                        for name in ("allow", "direct", "limit")]}


def main():
    if "--test" in sys.argv or "--demo-red" in sys.argv:
        outcome = run_tests(drop_result_runner if "--demo-red" in sys.argv else BOOK.run, stream=sys.stderr)
        raise SystemExit(0 if outcome["passed"] else 1)
    data = experiment()
    if "--json" in sys.argv or "--answers" in sys.argv:
        print(json.dumps(data["answers"] if "--answers" in sys.argv else data, ensure_ascii=False, indent=2))
    else:
        for name, row in data["tests"].items():
            print(f"{name}: run={row['run']} failures={row['failures']} errors={row['errors']} passed={row['passed']}")
        for row in data["answers"]:
            print(f"{row['scenario']}: status={row['status']} inventory={row['inventory']} sent={row['result_in_later_request']}")
    tests = data["tests"]
    expected = (tests["weak_faulty"]["passed"] and tests["strong_original"]["passed"]
                and tests["strong_faulty"]["failures"] == 1 and tests["strong_faulty"]["errors"] == 0
                and tests["strong_faulty"]["failed_tests"] == ["test_tool_result_reaches_next_request"])
    if not expected:
        raise SystemExit("Unexpected test-comparison result")


if __name__ == "__main__":
    sys.modules["exercise"] = sys.modules[__name__]
    main()
