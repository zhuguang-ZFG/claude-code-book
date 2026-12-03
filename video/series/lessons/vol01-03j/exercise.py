"""03J 的桌面练习。逻辑时钟每格 0.1 秒，按整数计算。"""

import argparse
import heapq
import json
from pathlib import Path
import sys
import unittest


FRAGMENTS = ('{"path":"config/gate', 'way.yaml"}')
PATH = "config/gateway.yaml"
READY = (4, 8, 12, 16, 20)
IDS = "ABCDE"


def seconds(tick):
    return f"{tick // 10}.{tick % 10}"


def read_slip(parts=FRAGMENTS, stopped=True, allowed=True, permit_at=6, seat_at=8):
    """Collect one indexed tool block and run a read against an in-memory fixture."""
    events = []
    buffer = ""
    for at, part in enumerate(parts, start=1):
        buffer += part
        events.append({"at": at, "event": "fragment", "part": part, "buffer": buffer})
    trace = {"events": events, "path": None, "start": None, "value": None}
    if not stopped:
        return trace
    stop_at = len(parts) + 1
    events.append({"at": stop_at, "event": "block_stop"})
    try:
        args = json.loads(buffer)
    except ValueError:
        args = None
    if not isinstance(args, dict) or not isinstance(args.get("path"), str) or not args["path"]:
        events.append({"at": stop_at, "event": "invalid"})
        return trace
    trace["path"] = args["path"]
    events.append({"at": stop_at, "event": "validated"})
    permit_at = max(stop_at, permit_at)
    if not allowed or args["path"] != PATH:
        events.append({"at": permit_at, "event": "denied"})
        return trace
    events.append({"at": permit_at, "event": "permitted"})
    start = max(permit_at, seat_at)
    events.append({"at": start, "event": "started"})
    fixture = {PATH: {"service": "gateway", "retry_limit": 5}}
    trace.update(start=start, value=fixture[args["path"]]["retry_limit"])
    return trace


def schedule(capacity=5, first_ticks=10, wait_for_response=False, ordered=False):
    """All five calls are independent and admitted in readiness order."""
    if capacity < 1 or first_ticks < 1:
        raise ValueError("空位和耗时必须为正整数")
    free = [0] * min(capacity, len(READY))
    spans = []
    last_delivery = 0
    for name, ready in zip(IDS, READY):
        earliest = READY[-1] if wait_for_response else ready
        start = max(earliest, heapq.heappop(free))
        finish = start + (first_ticks if name == "A" else 10)
        heapq.heappush(free, finish)
        delivered = max(last_delivery, finish) if ordered else finish
        spans.append(dict(id=name, ready=ready, start=start, finish=finish, delivered=delivered))
        last_delivery = delivered
    first = min(spans, key=lambda entry: entry["finish"])
    return {"spans": spans, "first_done_id": first["id"], "first_done": first["finish"],
            "first_result": min(s["delivered"] for s in spans), "all_results": max(s["delivered"] for s in spans)}


def compare(capacity=5, first_ticks=10):
    return {"stream": schedule(capacity, first_ticks),
            "batch": schedule(capacity, first_ticks, wait_for_response=True)}


def description(trace):
    return f"首张 {seconds(trace['first_result'])} 秒，收齐 {seconds(trace['all_results'])} 秒"


def cases():
    slip = read_slip()
    last = slip["events"][-1]["at"]
    baseline, limited = compare(), compare(capacity=1)
    puzzle = compare(first_ticks=30)
    puzzle["ordered"] = schedule(first_ticks=30, ordered=True)
    quick = puzzle["stream"]
    second = puzzle["ordered"]["spans"][1]
    return [
        {"case": "A", "label": "网关文件名分两次到达", "trace": slip,
         "result": {"before": f"收到两段，再等调用块结束，检查路径 {slip['path']}",
                    "after": f"许可和空位都到了，{seconds(last)} 秒开工，重试次数为 {slip['value']}"}},
        *[{"case": name, "label": label, "trace": run,
           "result": {"before": "就绪开工：" + description(run["stream"]),
                      "after": "等整段回答：" + description(run["batch"])}}
          for name, label, run in (("B", "五把椅子，各忙一秒", baseline), ("C", "只留一把椅子", limited))],
        {"case": "D", "label": "第一份要做三秒，再按原顺序交", "trace": puzzle,
         "result": {"before": f"{quick['first_done_id']} 在 {seconds(quick['first_done'])} 秒先做完，{description(quick)}",
                    "after": f"按请求顺序交时，B 在 {seconds(second['delivered'])} 秒交到手里"}},
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--case", choices="ABCD")
    group.add_argument("--json", action="store_true")
    group.add_argument("--walkthrough", action="store_true")
    group.add_argument("--predict", action="store_true")
    group.add_argument("--test", action="store_true")
    group.add_argument("--seats", type=int, help="修改空位数，比较两套起跑规则")
    parser.add_argument("--first-ticks", type=int, default=10, help="与 --seats 合用，第一份耗时多少格")
    args = parser.parse_args()
    if args.test:
        suite = unittest.defaultTestLoader.discover(str(Path(__file__).resolve().parent), "test_exercise.py")
        sys.exit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
    if args.seats is not None:
        if args.seats < 1 or args.first_ticks < 1:
            parser.error("空位和耗时均须大于零")
        result = compare(args.seats, args.first_ticks)
    elif args.first_ticks != 10:
        parser.error("--first-ticks 与 --seats 合用")
    else:
        all_cases = cases()
        if args.walkthrough:
            result = {"tick_seconds": 0.1, "ready": READY, "response_end": READY[-1]}
        elif args.predict:
            result = all_cases[-1]
        elif args.case:
            result = next(case for case in all_cases if case["case"] == args.case)
        else:
            result = all_cases
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
