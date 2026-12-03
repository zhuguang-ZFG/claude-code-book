"""Compare input, dependency and resource failures on a local teaching clock."""

import argparse
import json
from pathlib import Path
import tempfile
import unittest


GATEWAY, UPLOAD, PLAN = "call_17", "call_42", "call_58"
LABELS = {GATEWAY: "网关", UPLOAD: "上传", PLAN: "计划"}
PHASES = {"waiting": "待启动", "running": "读取中", "cancel_requested": "已请求停止",
          "cancelled": "已停止", "completed": "成功", "failed": "失败", "skipped": "未启动"}


def simulate(fault, *, include_plan=True, gateway_first=False):
    if fault not in {"none", "file", "disk"}:
        raise ValueError(fault)
    tasks = {
        GATEWAY: {"resource": "配置盘", "input": "gateway.yaml", "requires": [],
                  "read_tick": 1 if gateway_first else 4},
        UPLOAD: {"resource": "配置盘", "input": "upload.yaml", "requires": [], "read_tick": 2},
    }
    if include_plan:
        tasks[PLAN] = {"resource": None, "input": "上传的重试次数", "requires": [UPLOAD], "read_tick": None}
    receipts = {key: {"state": "waiting", "result": None, "reason": ""} for key in tasks}
    events = []

    def record(key, state, tick, result=None, reason=""):
        change = {"state": state, "result": result, "reason": reason}
        receipts[key].update(change)
        events.append({"id": key, "tick": tick, **change})

    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        for name, value in (("gateway.yaml", 5), ("upload.yaml", 3)):
            if name != "upload.yaml" or fault != "file":
                (root / name).write_text(f"retry_limit: {value}\n", encoding="utf-8")
        for key in (GATEWAY, UPLOAD):
            record(key, "running", 0)

        disk_available = True
        for tick in range(1, 5):
            if fault == "disk" and tick == 2:
                disk_available = False
            for key, task in tasks.items():
                state = receipts[key]["state"]
                if state == "cancel_requested":
                    record(key, "cancelled", tick, reason="配置盘故障，已确认停止")
                if state != "running" or task["read_tick"] != tick:
                    continue
                if not disk_available:
                    record(key, "failed", tick, reason="配置盘不可用")
                    for other, item in tasks.items():
                        if item["resource"] == task["resource"] and receipts[other]["state"] == "running":
                            record(other, "cancel_requested", tick, reason="仍在读取同一配置盘")
                    continue
                try:
                    raw = (root / task["input"]).read_text(encoding="utf-8")
                except FileNotFoundError:
                    record(key, "failed", tick, reason="文件没找到")
                else:
                    record(key, "completed", tick, int(raw.split(":", 1)[1]))
            if include_plan and receipts[PLAN]["state"] == "waiting":
                prerequisite = receipts[tasks[PLAN]["requires"][0]]
                if prerequisite["state"] == "completed":
                    record(PLAN, "running", tick)
                    record(PLAN, "completed", tick, f"最多重试 {prerequisite['result']} 次")
                elif prerequisite["state"] in {"failed", "cancelled"}:
                    record(PLAN, "skipped", tick, reason="缺少上传的重试次数")
    return {"tasks": tasks, "events": events, "receipts": receipts}


def case_report(case, label, before, **options):
    trace = simulate(**options)
    lines = []
    for key, receipt in trace["receipts"].items():
        detail = receipt["result"] if receipt["result"] is not None else receipt["reason"]
        lines.append(f"{key} {LABELS[key]}  {PHASES[receipt['state']]}  {detail}")
    return {"case": case, "label": label, "trace": trace,
            "result": {"before": before, "after": "\n".join(lines)}}


def cases():
    return [
        case_report("A", "两次读取各自独立", "上传少一份文件，网关仍有自己的配置。",
                    fault="file", include_plan=False),
        case_report("B", "计划需要上传的结果", "上传少一份文件，计划在等重试次数。", fault="file"),
        case_report("C", "两次读取共用配置盘", "第二格配置盘故障，网关还在读。", fault="disk"),
        case_report("D", "网关先交差", "第一格收到网关结果，第二格配置盘故障。",
                    fault="disk", gateway_first=True),
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--case", choices="ABCD")
    options.add_argument("--json", action="store_true")
    options.add_argument("--walkthrough", action="store_true")
    options.add_argument("--test", action="store_true")
    opts = parser.parse_args()
    if opts.test:
        suite = unittest.defaultTestLoader.loadTestsFromName("test_exercise")
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        return 0 if result.wasSuccessful() else 1
    rows = cases()
    if opts.json:
        print(json.dumps(rows, ensure_ascii=False))
    elif opts.walkthrough:
        print(json.dumps({"requests": rows[-1]["trace"]["tasks"], "prediction": rows[-1]["result"]["before"]},
                         ensure_ascii=False))
    else:
        row = rows["ABCD".index(opts.case or "A")]
        print(f"{row['case']}  {row['label']}")
        print(row["result"]["before"])
        for change in row["trace"]["events"]:
            detail = change["result"] if change["result"] is not None else change["reason"]
            print(f"第 {change['tick']} 格  {change['id']}  {PHASES[change['state']]}  {detail}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
