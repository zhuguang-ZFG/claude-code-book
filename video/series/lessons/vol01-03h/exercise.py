"""卷一 03H。两张工作台、一个临时项目，全部使用 Python 标准库。"""

import argparse
import json
from pathlib import Path
import tempfile
import unittest


GATEWAY = "config/gateway.yaml"
UPLOAD = "config/upload.yaml"
FILES = {GATEWAY: "service: gateway\nretry_limit: 3\ntimeout: 30\n",
         UPLOAD: "service: upload\nretry_limit: 3\ntimeout: 30\n",
         "archive/gateway.yaml": "service: gateway\nretry_limit: 1\n"}
TOOLS = ("find", "read")
LABELS = {"A": "能复查的回条", "B": "任务没写服务名", "C": "查到了上传服务", "D": "文件后来改过"}


def seed(root):
    for name, contents in FILES.items():
        path = root / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(contents, encoding="utf-8")


def ticket(service="gateway"):
    return {"directory": "config", "service": service, "key": "retry_limit",
            "return": ["path", "line", "quote"], "tools": list(TOOLS)}


def use_tool(root, order, tool, argument):
    if tool not in order["tools"]:
        raise PermissionError("本次未提供该工具：" + tool)
    if tool == "find":
        return sorted(p.relative_to(root).as_posix() for p in (root / order["directory"]).glob("*.yaml"))
    if tool == "read":
        if argument not in use_tool(root, order, "find", None):
            raise ValueError("路径不在本次检查目录内")
        return (root / argument).read_text(encoding="utf-8").splitlines()
    raise ValueError("练习没有实现这项工具")


def worker(root, order, wrong_service=False):
    """The only task context received by this function is the ticket."""
    if not order["service"]:
        return {"question": "要查哪个服务？"}
    wanted = "upload" if wrong_service else order["service"]
    for path in use_tool(root, order, "find", None):
        lines = use_tool(root, order, "read", path)
        if "service: " + wanted not in lines:
            continue
        for line, quote in enumerate(lines, start=1):
            if quote.startswith(order["key"] + ":"):
                return {"path": path, "line": line, "quote": quote}
    return {"question": "在给定范围内没找到该设置，能确认目录和服务名吗？"}


def review(root, order, reply):
    if "question" in reply:
        return {"status": "clarify", "before": reply["question"], "after": "先补任务对象，再查文件。"}
    paths = use_tool(root, order, "find", None)
    if reply["path"] not in paths:
        return {"status": "wrong_scope", "before": reply["path"], "after": "路径不在本次检查目录内。"}
    lines = use_tool(root, order, "read", reply["path"])
    n = reply["line"]
    quote = lines[n - 1] if isinstance(n, int) and 1 <= n <= len(lines) else None
    reported = f"{reply['path']}:{n}  {reply['quote']}"
    if "service: " + order["service"] not in lines:
        return {"status": "wrong_service", "before": reported, "after": "原文第 1 行：" + lines[0]}
    if quote != reply["quote"] or not quote or not quote.startswith(order["key"] + ":"):
        return {"status": "reread", "before": reported, "after": "原文当前行：" + (quote or "（不存在）")}
    return {"status": "accepted", "before": reported, "after": "重读已核对：" + lines[0] + " / " + quote}


def simulate(root, case):
    seed(root)
    order = ticket("" if case == "B" else "gateway")
    reply = worker(root, order, wrong_service=(case == "C"))
    if case == "D":
        path = root / GATEWAY
        path.write_text(path.read_text(encoding="utf-8").replace("retry_limit: 3", "retry_limit: 5"), encoding="utf-8")
    return {"case": case, "label": LABELS[case], "ticket": order, "reply": reply,
            "result": review(root, order, reply)}


def record(case):
    with tempfile.TemporaryDirectory() as temp:
        return simulate(Path(temp), case)


def walkthrough():
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        example = simulate(root, "A")
        order = example["ticket"]
        try:
            use_tool(root, order, "write", GATEWAY)
        except PermissionError as error:
            blocked = str(error)
        return {"ticket": order, "candidates": use_tool(root, order, "find", None),
                "gateway_lines": use_tool(root, order, "read", GATEWAY),
                "blocked": blocked, "reply": example["reply"], "result": example["result"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--test", action="store_true")
    group.add_argument("--json", action="store_true")
    group.add_argument("--case", choices=LABELS)
    group.add_argument("--walkthrough", action="store_true")
    args = parser.parse_args()
    if args.test:
        suite = unittest.defaultTestLoader.discover(str(Path(__file__).resolve().parent), "test_exercise.py")
        return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1
    result = [record(key) for key in LABELS] if args.json else record(args.case) if args.case else walkthrough()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
