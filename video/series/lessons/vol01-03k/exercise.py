"""Two independent file reads, a local progress log, and one result per tool use."""

import argparse
import json
from pathlib import Path
import sys
import tempfile
import unittest


GATEWAY, UPLOAD = "call_17", "call_42"
FILES = [(GATEWAY, "gateway", 5), (UPLOAD, "upload", 3)]


def requests():
    return [{"type": "tool_use", "name": "Read", "id": call_id,
             "input": {"path": f"config/{service}.yaml"}} for call_id, service, _ in FILES]


def terminal(call_id, content, error=False):
    block = {"type": "tool_result", "tool_use_id": call_id, "content": content}
    if error:
        block["is_error"] = True
    return block


def read_configuration(root, call):
    path = root / call["input"]["path"]
    try:
        fields = dict(line.split(": ", 1) for line in path.read_text(encoding="utf-8").splitlines())
    except FileNotFoundError:
        return terminal(call["id"], "文件没找到", error=True)
    return terminal(call["id"], fields["retry_limit"])


def fixture_events(first="upload", missing=False):
    calls = requests()
    if first not in {"gateway", "upload"}:
        raise ValueError("请选择网关或上传服务")
    events = []
    for tick, call in enumerate(calls, start=1):
        events.append({"tick": tick, "kind": "progress", "call_id": call["id"], "text": "正在找文件"})
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        (root / "config").mkdir()
        for _, service, retries in FILES:
            if missing and service == "upload":
                continue
            (root / "config" / f"{service}.yaml").write_text(f"service: {service}\nretry_limit: {retries}\n",
                                                            encoding="utf-8")
        ordered = calls[::-1] if first == "upload" else calls
        for tick, call in zip((3, 5), ordered):
            events.append({"tick": tick, "kind": "result", "block": read_configuration(root, call)})
    return events


def route(calls, events, order="arrival"):
    ids = [c["id"] for c in calls]
    if len(set(ids)) != len(ids) or order not in {"arrival", "request"}:
        raise ValueError("调用编号必须唯一，交付顺序可选 arrival 或 request")
    slots = {key: {"progress": [], "block": None} for key in ids}
    finished, delivered, rejected = [], [], []
    waiting = list(ids)
    for event in events:
        tick = event["tick"]
        if event["kind"] == "progress":
            key = event["call_id"]
        elif event["kind"] == "result":
            key = event["block"]["tool_use_id"]
        else:
            raise ValueError("未知事件类型")
        if key not in slots:
            rejected.append({"tick": tick, "id": key, "reason": "未登记"})
            continue
        slot = slots[key]
        if slot["block"] is not None:
            reason = "重复结果" if event["kind"] == "result" else "结果已收"
            rejected.append({"tick": tick, "id": key, "reason": reason})
            continue
        if event["kind"] == "progress":
            slot["progress"].append({"tick": tick, "text": event["text"]})
            continue
        slot["block"] = event["block"]
        finished.append({"tick": tick, "id": key})
        if order == "arrival":
            delivered.append({"tick": tick, "id": key})
        else:
            while waiting and slots[waiting[0]]["block"] is not None:
                delivered.append({"tick": tick, "id": waiting.pop(0)})
    pending = [key for key in ids if slots[key]["block"] is None]
    message = None if pending else {"role": "user", "content": [slots[row["id"]]["block"] for row in delivered]}
    return dict(slots=slots, finished=finished, delivered=delivered, rejected=rejected,
                pending=pending, message=message)


def trace(events, order="arrival"):
    calls = requests()
    return {"requests": calls, "events": events, **route(calls, events, order)}


def puzzle_events():
    return [{"tick": i, "kind": "result", "block": terminal(key, value)}
            for i, (key, value) in enumerate([("call_99", "9"), (UPLOAD, "3"), (UPLOAD, "7")], start=1)]


def cases():
    arrivals = fixture_events()
    a = trace(arrivals)
    # Deliberately apply the faulty rule to the same two events for the on-screen comparison.
    a["position_only"] = {call["id"]: a["slots"][entry["id"]]["block"]["content"]
                          for call, entry in zip(a["requests"], a["finished"], strict=True)}
    b = trace(arrivals, "request")
    c = trace(fixture_events(missing=True), "request")
    d = trace(puzzle_events())
    def value(run, key):
        return run["slots"][key]["block"]["content"]
    labels = [
        ("A", "按号码接收", a, f"按位置误填：网关 {a['position_only'][GATEWAY]}，上传 {a['position_only'][UPLOAD]}",
         f"按号核对：网关 {value(a, GATEWAY)}，上传 {value(a, UPLOAD)}"),
        ("B", "改为按发单顺序交付", b, "先做完：" + b["finished"][0]["id"],
         "交付：" + " → ".join(e["id"] for e in b["delivered"])),
        ("C", "上传配置暂缺", c, f"上传：{value(c, UPLOAD)}", f"网关：{value(c, GATEWAY)}；两张均有结果"),
        ("D", "陌生号码和重复回条", d, "待核查：" + "、".join(x["reason"] for x in d["rejected"]),
         f"上传保留 {value(d, UPLOAD)}，仍缺 {d['pending'][0]}"),
    ]
    return [{"case": name, "label": label, "trace": run, "result": {"before": before, "after": after}}
            for name, label, run, before, after in labels]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    opts = parser.add_mutually_exclusive_group()
    opts.add_argument("--case", choices=("A", "B", "C", "D"))
    opts.add_argument("--json", action="store_true")
    opts.add_argument("--walkthrough", action="store_true")
    opts.add_argument("--predict", action="store_true")
    opts.add_argument("--test", action="store_true")
    opts.add_argument("--first", choices=("gateway", "upload"), help="选哪一份先做完")
    parser.add_argument("--order", choices=("arrival", "request"), help="与 --first 合用，选交付策略")
    args = parser.parse_args()
    if args.order and not args.first:
        parser.error("--order 与 --first 合用")
    if args.test:
        suite = unittest.defaultTestLoader.discover(str(Path(__file__).resolve().parent), "test_exercise.py")
        sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
    if args.first:
        result = trace(fixture_events(first=args.first), args.order or "arrival")
    elif args.walkthrough:
        result = {"requests": requests(), "prediction": puzzle_events()}
    elif args.case or args.predict:
        result = next(c for c in cases() if c["case"] == (args.case or "D"))
    else:
        result = cases()
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
