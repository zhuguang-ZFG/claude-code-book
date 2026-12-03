"""Replay stop receipts and inspect the resulting files in a temporary directory."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest


JOB = 17
CONFIG = "gateway.yaml"
TEMP = "check.tmp"
SETTING = "retry_limit"
CASES = {
    "A": ("请求已发", 2, ("工具",)),
    "B": ("等到退出", 3, ("工具",)),
    "C": ("清理通过", 4, ("工具",)),
    "D": ("清理失败", 5, ("外层", "检查")),
}


def replay(directory, case, until=None):
    label, end, processes = CASES[case]
    stop_at = end if until is None else until
    if not 0 <= stop_at <= end:
        raise ValueError("时间格超出案例范围")
    config = directory / CONFIG
    temporary = directory / TEMP
    config.write_text(f"{SETTING}: 3\n", encoding="utf-8")
    before = int(config.read_text(encoding="utf-8").split(":")[1])
    events = []

    def record(tick, event, **evidence):
        events.append({"tick": tick, "call": JOB, "event": event, **evidence})

    if stop_at >= 1:
        config.write_text(f"{SETTING}: 5\n", encoding="utf-8")
        temporary.write_text("检查尚未完成\n", encoding="utf-8")
        record(1, "write", file=CONFIG, before=before, after=5)
    if stop_at >= 2:
        record(2, "request")
    for tick, process in enumerate(processes, start=3):
        if stop_at >= tick:
            record(tick, "exit", process=process)
    cleanup = "pending"
    if case == "C" and stop_at >= 4:
        temporary.unlink()
        cleanup = "removed"
        record(4, "cleanup", file=TEMP, result=cleanup)
    elif case == "D" and stop_at >= 5:
        cleanup = "failed"
        record(5, "cleanup", file=TEMP, result=cleanup, error="模拟：临时文件仍被占用")

    exited = [row["process"] for row in events if row["event"] == "exit"]
    process_status = "、".join(exited) + "已退出" if exited else "等待退出确认" if stop_at >= 2 else "未请求停止"
    if exited and tuple(exited) != processes:
        process_status += "，其余进程待确认"
    value = int(config.read_text(encoding="utf-8").split(":")[1])
    file_note = f"{TEMP} 仍在" if temporary.exists() else f"{TEMP} 不在"
    cleanup_note = {"pending": "清理待确认", "removed": "清理通过", "failed": "清理失败"}[cleanup]
    return {
        "case": case,
        "label": label,
        "events": events,
        "processes": list(processes),
        "exited": exited,
        "cleanup": cleanup,
        "temp_exists": temporary.exists(),
        "value": value,
        "result": {
            "before": f"{JOB} 号 · {process_status}",
            "after": f"{cleanup_note}；{file_note}\n{CONFIG} · 重试次数 {value}",
        },
    }


def run(case, until=None):
    with TemporaryDirectory() as temp:
        return replay(Path(temp), case, until)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--case", choices=CASES)
    mode.add_argument("--json", action="store_true")
    mode.add_argument("--walkthrough", action="store_true")
    mode.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        tests = unittest.defaultTestLoader.loadTestsFromName("test_exercise")
        return 0 if unittest.TextTestRunner(verbosity=2).run(tests).wasSuccessful() else 1
    if args.json:
        payload = [run(key) for key in CASES]
    elif args.walkthrough:
        payload = {"call": JOB, "config": CONFIG, "temporary": TEMP, "reference": run("C")}
    else:
        payload = run(args.case)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
