"""Reconstruct the gateway handoff from local files and simulated receipts."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest


GATEWAY, UPLOAD = 17, 42
CONFIG, TEMP = "gateway.yaml", "check.tmp"
CASES = {
    "A": ("收到退出与清理回条", 4, "removed"),
    "B": ("第 2 格暂停，另有 42 号报错", 2, "pending"),
    "C": ("只收到退出回条", 3, "pending"),
    "D": ("清理回条报错", 4, "failed"),
}


def read_retries(config):
    return int(config.read_text(encoding="utf-8").partition(":")[2])


def run(case):
    label, last_tick, cleanup = CASES[case]
    with TemporaryDirectory() as temp:
        config, scratch = Path(temp) / CONFIG, Path(temp) / TEMP
        config.write_text("retry_limit: 3\n", encoding="utf-8")
        old_value = read_retries(config)
        config.write_text("retry_limit: 5\n", encoding="utf-8")
        written_value = read_retries(config)
        scratch.write_text("检查正在收集日志\n", encoding="utf-8")

        events = [
            {"tick": 1, "call": GATEWAY, "event": "readback", "value": written_value},
            {"tick": 1, "call": GATEWAY, "event": "progress", "text": "正在收集日志"},
            {"tick": 1, "call": UPLOAD, "event": "result", "error": "上传配置找不到"},
            {"tick": 2, "call": GATEWAY, "event": "stop_request"},
        ]
        if last_tick >= 3:
            events.append({"tick": 3, "call": GATEWAY, "event": "exit", "process": "检查"})
        if cleanup != "pending":
            if cleanup == "removed":
                scratch.unlink()
            events.append({"tick": 4, "call": GATEWAY, "event": "cleanup", "status": cleanup})

        receipts = [receipt for receipt in events if receipt["call"] == GATEWAY]
        result = next((receipt for receipt in receipts if receipt["event"] == "result"), None)
        exited = any(receipt["event"] == "exit" and receipt["process"] == "检查" for receipt in receipts)
        cleanup_receipt = next((receipt for receipt in receipts if receipt["event"] == "cleanup"), None)
        current_value, temp_exists = read_retries(config), scratch.exists()
        process_note = "检查进程已退出" if exited else "已请求停止，退出待确认"
        if cleanup_receipt is None:
            cleanup_note = "清理待确认"
        else:
            cleanup_note = "清理通过" if cleanup_receipt["status"] == "removed" else "清理失败"
        file_note = f"{TEMP} {'仍在' if temp_exists else '不在'}"
        check_note = "未收到检查结果" if result is None else result["text"]
        return {
            "case": case, "label": label, "events": events, "last_tick": last_tick,
            "old_value": old_value, "written_value": written_value, "current_value": current_value,
            "exited": exited, "cleanup": cleanup, "temp_exists": temp_exists, "check_result": result,
            "result": {"before": f"{GATEWAY} 号 · {CONFIG} 读回 {current_value}",
                       "after": f"{process_note}。{cleanup_note}，{file_note}。\n{check_note}。"},
        }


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
        payload = {"gateway": GATEWAY, "upload": UPLOAD, "config": CONFIG, "temporary": TEMP}
    else:
        payload = run(args.case)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
