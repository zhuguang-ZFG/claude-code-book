"""Trace the unchanged book loop; distinguish stopped, lost and unobserved state."""

from copy import deepcopy
import argparse
import importlib.util
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "tool_roundtrip.py"
if not SOURCE.is_file():
    SOURCE = HERE.parents[3] / "examples/harness/tool_roundtrip.py"
SPEC = importlib.util.spec_from_file_location("diagnosis_book_loop", SOURCE)
BOOK = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = BOOK
SPEC.loader.exec_module(BOOK)

CASES = ("normal", "deny", "budget", "drop", "receipt_lost")
CHALLENGES = {"A": "budget", "B": "deny", "C": "drop", "D": "receipt_lost"}
LABELS = {"complete_handoff": "交接完整", "permission_denied": "权限已拒绝",
          "request_budget": "请求预算用完", "result_not_delivered": "发送时漏掉结果",
          "receipt_lost_after_effect": "动作后回执丢失", "insufficient_evidence": "记录不足"}


class ReceiptLost(RuntimeError):
    """Intentional failure after the in-memory reservation, before returning it."""


class Journal:
    def __init__(self, run_id):
        self.run_id = run_id
        self.events = []

    def add(self, kind, **values):
        self.events.append({"run_id": self.run_id, "seq": len(self.events) + 1,
                            "kind": kind, **deepcopy(values)})


class ObservedInventory(BOOK.Inventory):
    def execute(self, name, arguments):
        self.journal.add("tool_enter", tool=name, arguments=arguments,
                         inventory=self.available["book"])
        value = super().execute(name, arguments)
        self.journal.add("tool_committed", tool=name, value=value,
                         inventory=self.available["book"], reservations=self.reservations)
        if self.lose_receipt:
            self.journal.add("receipt_lost", tool=name)
            raise ReceiptLost("teaching fault: reservation done, return value lost")
        self.journal.add("tool_return", tool=name, value=value)
        return value


def results_in(messages):
    return [block for message in messages or [] if isinstance(message["content"], list)
            for block in message["content"] if block.get("type") == "tool_result"]


def diagnose(row):
    """Only classify evidence covered by this teaching experiment; no label oracle."""
    kinds = [event["kind"] for event in row["events"]]
    if row["status"] == "ReceiptLost" and "tool_committed" in kinds and "receipt_lost" in kinds:
        return "receipt_lost_after_effect"
    history = row["history"]
    if history is None:
        return "insufficient_evidence"
    results = results_in(history)
    if any(json.loads(result["content"]).get("code") == "permission_denied" for result in results):
        return "permission_denied"
    if row["status"] == "request_limit" and len(row["requests"]) == row["max_requests"]:
        return "request_budget"
    if results and len(row["requests"]) >= 2:
        received = results_in(row["requests"][1])
        if received != results:
            return "result_not_delivered"
        if row["status"] == "end_turn":
            return "complete_handoff"
    return "insufficient_evidence"


def record(name, *, inventory=None, run_id=None):
    if name not in CASES:
        raise ValueError(f"Unknown scenario: {name}")
    journal = Journal(run_id or name)
    stock = inventory if inventory is not None else ObservedInventory()
    stock.journal = journal
    stock.lose_receipt = name == "receipt_lost"
    before = stock.available["book"]
    prior_executions = len(stock.executions)
    budget = 1 if name == "budget" else 2
    model = BOOK.ScriptedModel([
        BOOK.reply(BOOK.tool_call("call-1", "reserve", sku="book", quantity=2)),
        BOOK.reply({"type": "text", "text": "Script finished; inspect the records."}, stop_reason="end_turn"),
    ])

    def send(messages):
        outgoing = deepcopy(messages)
        if name == "drop":
            outgoing = [message for message in outgoing if not results_in([message])]
        journal.add("model_request", request=len(model.requests) + 1, messages=outgoing)
        response = model(outgoing)
        journal.add("model_response", request=len(model.requests), response=response)
        return response

    def policy(tool, arguments):
        decision = "deny" if name == "deny" else "allow"
        journal.add("policy_decision", tool=tool, arguments=arguments, decision=decision)
        return decision

    journal.add("run_start", inventory=before, max_requests=budget)
    outcome = None
    try:
        outcome = BOOK.run(send, stock, policy, max_requests=budget)
        status = outcome["status"]
        journal.add("loop_return", status=status)
    except ReceiptLost as error:
        status = type(error).__name__
        journal.add("loop_exception", error=status)
    row = {"scenario": name, "run_id": journal.run_id, "status": status,
           "max_requests": budget, "inventory_before": before,
           "inventory": stock.available["book"],
           "executions": len(stock.executions) - prior_executions,
           "reservations": deepcopy(stock.reservations),
           "requests": deepcopy(model.requests),
           "history": deepcopy(outcome["messages"]) if outcome else None,
           "history_scope": "snapshot after normal return; unavailable when the loop raises",
           "events": deepcopy(journal.events)}
    row["result_in_later_request"] = any(results_in(request) for request in row["requests"][1:])
    row["diagnosis"] = diagnose(row)
    return row


def experiment():
    cases = {name: record(name) for name in CASES}
    shared = ObservedInventory()
    retry = [record("receipt_lost", inventory=shared, run_id="task-first"),
             record("normal", inventory=shared, run_id="task-retry")]
    reference = record("normal", run_id="fresh-reference")
    challenges = {key: record(name, run_id=f"case-{key}") for key, name in CHALLENGES.items()}
    answers = [{"case": key, "status": row["status"], "inventory": row["inventory"],
                "requests": len(row["requests"]), "executions": row["executions"],
                "diagnosis": row["diagnosis"], "label": LABELS[row["diagnosis"]]}
               for key, row in challenges.items()]
    return {"scope": "offline scripted model; original book loop; observer and two deliberate adapters",
            "cases": cases, "retry": retry, "reference": reference,
            "challenges": challenges, "answers": answers}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--json", action="store_true")
    group.add_argument("--answers", action="store_true")
    group.add_argument("--case", choices=CHALLENGES)
    group.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        sys.path.insert(0, str(HERE))
        import test_exercise
        result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(test_exercise))
        raise SystemExit(0 if result.wasSuccessful() else 1)
    if args.case:
        row = record(CHALLENGES[args.case], run_id=f"case-{args.case}")
        for key in ("scenario", "diagnosis"):
            row.pop(key)
        print(json.dumps(row, ensure_ascii=False, indent=2))
    elif args.json or args.answers:
        data = experiment()
        print(json.dumps(data["answers"] if args.answers else data, ensure_ascii=False, indent=2))
    else:
        data = experiment()
        for name, row in data["cases"].items():
            print(f"{name}: requests={len(row['requests'])} executions={row['executions']} "
                  f"inventory={row['inventory']} status={row['status']} diagnosis={row['diagnosis']}")
        print("blind retry inventory:", [row["inventory"] for row in data["retry"]])
        print("fresh reference inventory:", data["reference"]["inventory"])


if __name__ == "__main__":
    sys.modules["exercise"] = sys.modules[__name__]
    main()
