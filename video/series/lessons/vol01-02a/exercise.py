"""Run the book's real offline loop and expose evidence for lesson 02A."""

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from examples.harness.tool_roundtrip import Inventory, ScriptedModel, reply, run, tool_call


def records():
    rows = []
    for name, policy, budget in [("allow", "allow", 2), ("deny", "deny", 2), ("limit", "allow", 1)]:
        inventory = Inventory()
        model = ScriptedModel([
            reply(tool_call("call-1", "reserve", sku="book", quantity=2)),
            reply({"type": "text", "text": "Script finished; check the ledger."}, stop_reason="end_turn"),
        ])
        result = run(model, inventory, lambda _name, _arguments: policy, max_requests=budget)
        rows.append({"scenario": name, "request_budget": budget, "policy": policy,
                     "inventory": inventory.available, "executions": inventory.executions,
                     "reservations": inventory.reservations, "status": result["status"],
                     "results": result["results"], "history": result["messages"], "requests": model.requests})
    return rows


def has_result(messages):
    return any(block.get("type") == "tool_result" and block.get("tool_use_id") == "call-1"
               for message in messages if isinstance(message.get("content"), list)
               for block in message["content"])


def answers(rows):
    return [{"scenario": row["scenario"], "remaining": row["inventory"]["book"],
             "executions": len(row["executions"]), "result_in_history": has_result(row["history"]),
             "result_in_later_request": any(has_result(request) for request in row["requests"][1:])}
            for row in rows]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--answers", action="store_true")
    parser.add_argument("--json", action="store_true", help="Machine-readable execution evidence")
    args = parser.parse_args()
    rows = records()
    if args.json:
        print(json.dumps({"kind": "executed-offline-teaching-model", "records": rows, "answers": answers(rows)},
                         ensure_ascii=False, indent=2))
        return
    print("离线教学实验：预设模型响应；每组库存从 5 开始；不连接真实服务。")
    for row in rows:
        print(json.dumps(row, ensure_ascii=False, indent=2))
    if args.answers:
        print("答案：")
        print(json.dumps(answers(rows), ensure_ascii=False, indent=2))
    else:
        print("请填写：场景 | 剩余库存 | 执行次数 | 结果在历史中？ | 结果在后一次请求中？")
        print("核对时运行同一命令并加上 --answers。")


if __name__ == "__main__":
    main()
