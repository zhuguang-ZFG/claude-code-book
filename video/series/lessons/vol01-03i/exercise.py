"""卷一 03I 的逻辑时钟与配置文件实验，仅使用 Python 标准库。"""

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import tempfile
import unittest


@dataclass(frozen=True)
class Call:
    name: str
    label: str
    service: str
    ticks: int
    safe: bool
    value: int | None = None


GATE = Call("G", "读网关", "gateway", 3, True)
UPLOAD = Call("U", "读上传", "upload", 1, True)
WRITE = Call("W", "改网关", "gateway", 2, False, 5)
CHECK = Call("V", "复查网关", "gateway", 1, True)
FAST = Call("F", "快读网关", "gateway", 1, True)
NORMAL = (GATE, UPLOAD, WRITE, CHECK)
LABELS = {"A": "两个空位", "B": "一个空位", "C": "复查排在修改前", "D": "中途另有人改文件"}


def partition(calls):
    batches = []
    for call in calls:
        if call.safe and batches and batches[-1][0].safe:
            batches[-1].append(call)
        else:
            batches.append([call])
    return batches


def config_path(root, service):
    return root / "config" / (service + ".yaml")


def write_config(root, service, value):
    config_path(root, service).write_text(f"service: {service}\nretry_limit: {value}\n", encoding="utf-8")


def read_config(root, service):
    lines = config_path(root, service).read_text(encoding="utf-8").splitlines()
    return int(next(line for line in lines if line.startswith("retry_limit:")).split(":")[1])


def simulate(calls, capacity=2, external=None):
    if capacity < 1 or any(call.ticks < 1 for call in calls):
        raise ValueError("空位和每项耗时都要大于零")
    batches = partition(calls)
    spans, events = [], []
    tick = 0
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        (root / "config").mkdir()
        for service in ("gateway", "upload"):
            write_config(root, service, 3)
        for number, batch in enumerate(batches, start=1):
            waiting = iter(batch)
            running = []
            while True:
                while len(running) < capacity:
                    call = next(waiting, None)
                    if call is None:
                        break
                    running.append((call, tick))
                    events.append({"time": tick, "event": "start", "id": call.name})
                if not running:
                    break
                tick += 1
                if external and tick == external[0]:
                    write_config(root, "gateway", external[1])
                    events.append({"time": tick, "event": "outside_write", "value": external[1]})
                for call, start in running.copy():
                    if start + call.ticks != tick:
                        continue
                    if call.value is not None:
                        write_config(root, call.service, call.value)
                    value = read_config(root, call.service)
                    events.append({"time": tick, "event": "finish", "id": call.name, "value": value})
                    spans.append({"id": call.name, "label": call.label, "batch": number, "start": start,
                                  "end": tick, "value": value, "service": call.service})
                    running.remove((call, start))
        by_id = {span["id"]: span for span in spans}
        return {"capacity": capacity, "batches": [[call.name for call in batch] for batch in batches],
                "spans": [by_id[call.name] for call in calls], "events": events, "end": tick,
                "final": {service: read_config(root, service) for service in ("gateway", "upload")}}


def example(case):
    setups = {"A": (NORMAL, 2, None), "B": (NORMAL, 1, None), "C": ((GATE, CHECK, WRITE), 2, None),
              "D": ((FAST, GATE), 2, (2, 7))}
    trace = simulate(*setups[case])
    order = " | ".join(" + ".join(group) for group in trace["batches"])
    values = "，".join(f"{job['label']}得到 {job['value']}" for job in trace["spans"])
    return {"case": case, "label": LABELS[case], "trace": trace,
            "result": {"before": f"分批 {order}。总共 {trace['end']} 格。", "after": values}}


def walkthrough():
    return {"baseline": example("A")["trace"], "prediction": simulate((WRITE, GATE, CHECK))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--case", choices=LABELS)
    options.add_argument("--json", action="store_true")
    options.add_argument("--test", action="store_true")
    options.add_argument("--walkthrough", action="store_true")
    options.add_argument("--predict", action="store_true")
    args = parser.parse_args()
    if args.test:
        suite = unittest.defaultTestLoader.discover(str(Path(__file__).resolve().parent), "test_exercise.py")
        return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1
    if args.json:
        result = [example(case) for case in LABELS]
    elif args.case:
        result = example(args.case)
    elif args.predict:
        result = walkthrough()["prediction"]
    else:
        result = walkthrough()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
