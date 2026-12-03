"""Run four isolated file-tool teaching cases using only temporary local files."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import tempfile


class FileToolLab:
    """Small teaching model; it does not reproduce a product's permission system."""

    def __init__(self, root: Path):
        self.root = root.resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.read_records: dict[str, str] = {}

    def _target(self, name: str) -> Path:
        candidate = (self.root / name).resolve()
        if candidate.parent != self.root or candidate.name != name or name in {"", ".", ".."}:
            raise ValueError("Only a plain filename inside the exercise folder is allowed")
        return candidate

    def read(self, name: str) -> dict[str, str]:
        path = self._target(name)
        content = path.read_text(encoding="utf-8")
        self.read_records[name] = hashlib.sha256(content.encode("utf-8")).hexdigest()
        return {"name": name, "content": content, "sha256": self.read_records[name]}

    def edit(self, name: str, old_string: str, new_string: str) -> dict[str, object]:
        if not old_string:
            raise ValueError("The old text must not be empty")
        path = self._target(name)
        before = path.read_text(encoding="utf-8")
        count = before.count(old_string)
        if count == 0:
            return {"status": "not_found", "matches": 0, "before": before, "after": before}
        if count > 1:
            return {"status": "ambiguous", "matches": count, "before": before, "after": before}
        after = before.replace(old_string, new_string, 1)
        path.write_text(after, encoding="utf-8", newline="")
        return {"status": "replaced", "matches": 1, "before": before, "after": after}

    def write(self, name: str, content: str) -> dict[str, object]:
        path = self._target(name)
        before = path.read_text(encoding="utf-8") if path.exists() else None
        path.write_text(content, encoding="utf-8", newline="")
        return {"status": "created" if before is None else "whole_file_replaced",
                "before": before, "after": content}


def run_case(case: str) -> dict[str, object]:
    if case not in "ABCD":
        raise ValueError(f"Unknown case: {case}")
    with tempfile.TemporaryDirectory(prefix="xiaodian-03f-") as temporary:
        root = Path(temporary)
        lab = FileToolLab(root)
        name = "service.conf"
        labels = {
            "A": "唯一匹配：精确修改",
            "B": "重复匹配：不要猜",
            "C": "读取后内容变化：重新读取",
            "D": "整份写入：先核对全文",
        }
        if case == "A":
            (root / name).write_text("# API 网关\ntimeout = 30\nretries = 2\n", encoding="utf-8")
            read = lab.read(name)
            attempt = {"old_string": "timeout = 30", "new_string": "timeout = 60"}
            result = lab.edit(name, **attempt)
        elif case == "B":
            (root / name).write_text("api_timeout = 30\nupload_timeout = 30\n", encoding="utf-8")
            read = lab.read(name)
            attempt = {"old_string": "= 30", "new_string": "= 60"}
            result = lab.edit(name, **attempt)
        elif case == "C":
            (root / name).write_text("timeout = 30\n", encoding="utf-8")
            read = lab.read(name)
            (root / name).write_text("timeout = 45\n", encoding="utf-8")
            attempt = {"old_string": "timeout = 30", "new_string": "timeout = 60"}
            result = lab.edit(name, **attempt)
        else:
            name = "agent.conf"
            original = "# 本地助手\nmode = safe\ntimeout = 30\n"
            replacement = "# 本地助手\nmode = review\ntimeout = 60\nretries = 2\n"
            (root / name).write_text(original, encoding="utf-8")
            read = lab.read(name)
            attempt = {"write_full_file": replacement}
            result = lab.write(name, replacement)
        return {"case": case, "label": labels[case], "read": read,
                "attempt": attempt, "result": result}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices="ABCD")
    parser.add_argument("--json", action="store_true", dest="as_json")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        import unittest

        suite = unittest.defaultTestLoader.discover(str(Path(__file__).parent), pattern="test_exercise.py")
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        raise SystemExit(not result.wasSuccessful())
    results = [run_case(args.case)] if args.case else [run_case(case) for case in "ABCD"]
    if args.as_json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        for row in results:
            outcome = row["result"]
            print(f"案例 {row['case']} · {row['label']} · {outcome['status']}")
            if outcome["status"] in {"replaced", "created", "whole_file_replaced"}:
                print(outcome["after"].rstrip())
            else:
                print(f"匹配数：{outcome['matches']}；文件保持不变。")


if __name__ == "__main__":
    main()
