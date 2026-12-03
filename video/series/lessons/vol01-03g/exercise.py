"""Run four isolated Glob/Grep teaching cases over temporary local fixtures."""

from __future__ import annotations

import argparse
import fnmatch
import json
from pathlib import Path
import re
import tempfile


class SearchLab:
    """A small stdlib model, not a reimplementation of product search tools."""

    def __init__(self, root: Path):
        self.root = root.resolve()

    def glob(self, pattern: str, *, ignore: tuple[str, ...] = (), limit: int | None = None) -> list[str]:
        if not pattern or Path(pattern).anchor or ".." in Path(pattern).parts:
            raise ValueError("Use a nonempty pattern inside the exercise tree")
        if limit is not None and limit < 0:
            raise ValueError("limit must be nonnegative")
        candidates = []
        for path in self.root.glob(pattern):
            if not path.is_file() or self.root not in path.resolve().parents:
                continue
            relative = path.relative_to(self.root).as_posix()
            if any(fnmatch.fnmatchcase(relative, rule) for rule in ignore):
                continue
            candidates.append(relative)
        candidates.sort()
        return candidates if limit is None else candidates[:limit]

    def grep(self, pattern: str, paths: list[str], *, include: str = "*.yaml",
             output: str = "content") -> dict[str, object]:
        if output not in {"files", "content", "count"}:
            raise ValueError("output must be files, content, or count")
        expression = re.compile(pattern)
        matches = []
        searched = []
        for relative in paths:
            path = (self.root / relative).resolve()
            if self.root not in path.parents:
                raise ValueError("Search paths must stay inside the exercise tree")
            if not fnmatch.fnmatchcase(Path(relative).name, include):
                continue
            searched.append(relative)
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if expression.search(line):
                    matches.append({"path": relative, "line": number, "text": line})
        if output == "files":
            value: object = sorted({row["path"] for row in matches})
        elif output == "count":
            value = len(matches)
        else:
            value = matches
        return {"searched": searched, "matches": matches, "output_mode": output, "output": value}


def _fixtures(root: Path) -> None:
    files = {
        "config/gateway.yaml": "service: gateway\nretry_limit: 3\ntimeout: 30\n",
        "config/upload.yaml": "service: upload\nretry_limit: 3\ntimeout: 30\n",
        "config/worker.yaml": "service: worker\nretry_limit: 5\ntimeout: 45\n",
        "archive/gateway.yaml": "service: gateway\nretry_limit: 3\ntimeout: 60\n",
        "docs/example.yaml": "# example\nretry_limit: 3\ntimeout: 30\n",
    }
    for name, content in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")


def walkthrough() -> dict[str, object]:
    with tempfile.TemporaryDirectory(prefix="xiaodian-03g-") as temporary:
        root = Path(temporary)
        _fixtures(root)
        lab = SearchLab(root)
        broad_pattern = "**/*.yaml"
        scope_pattern = "config/**/*.yaml"
        query = r"^retry_limit:\s*3$"
        paths = lab.glob(scope_pattern)
        matches = lab.grep(query, paths)["matches"]
        gateway = lab.glob("config/gateway.yaml")[0]
        return {
            "broad_pattern": broad_pattern,
            "broad_paths": lab.glob(broad_pattern),
            "scope_pattern": scope_pattern,
            "query": query,
            "paths": paths,
            "matches": matches,
            "gateway": gateway,
            "gateway_lines": (root / gateway).read_text(encoding="utf-8").splitlines(),
        }


def run_case(case: str) -> dict[str, object]:
    if case not in ("A", "B", "C", "D"):
        raise ValueError(f"Unknown case: {case}")
    with tempfile.TemporaryDirectory(prefix="xiaodian-03g-") as temporary:
        root = Path(temporary)
        _fixtures(root)
        lab = SearchLab(root)
        labels = {
            "A": "同名文件：先看路径",
            "B": "内容多处命中：继续缩小",
            "C": "Glob 无路径匹配",
            "D": "Grep 无内容匹配",
        }
        if case == "A":
            pattern, ignore, query, include = "**/gateway.yaml", (), r"^retry_limit:\s*3$", "*.yaml"
        elif case == "B":
            pattern, ignore, query, include = "config/**/*.yaml", (), r"^timeout:\s*30$", "*.yaml"
        elif case == "C":
            pattern, ignore, query, include = "**/service.yaml", (), r"^retry_limit:\s*3$", "*.yaml"
        else:
            pattern, ignore, query, include = "config/**/*.yaml", (), r"^retry_limit:\s*99$", "*.yaml"

        paths = lab.glob(pattern, ignore=ignore)
        grep = lab.grep(query, paths, include=include)
        if not paths:
            status = "no_files"
        elif not grep["matches"]:
            status = "no_content"
        else:
            status = "ambiguous" if len(grep["matches"]) > 1 else "found"
        before = f"Glob pattern: {pattern}\n路径数：{len(paths)}\n" + "\n".join(paths)
        after = f"Grep pattern: {query}\n搜索文件数：{len(grep['searched'])}\n匹配数：{len(grep['matches'])}\n"
        after += "\n".join(f"{row['path']}:{row['line']}: {row['text']}" for row in grep["matches"])
        return {"case": case, "label": labels[case], "glob": {"pattern": pattern, "ignore": list(ignore),
                "paths": paths}, "grep": {"pattern": query, **grep},
                "result": {"status": status, "matches": len(grep["matches"]),
                           "before": before, "after": after}}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=("A", "B", "C", "D"))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--json", action="store_true", dest="as_json")
    mode.add_argument("--test", action="store_true")
    mode.add_argument("--walkthrough", action="store_true")
    args = parser.parse_args()
    if args.test:
        import unittest

        suite = unittest.defaultTestLoader.discover(str(Path(__file__).parent), pattern="test_exercise.py")
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        raise SystemExit(not result.wasSuccessful())
    if args.walkthrough:
        print(json.dumps(walkthrough(), ensure_ascii=False, indent=2))
        return
    results = [run_case(args.case)] if args.case else [run_case(case) for case in "ABCD"]
    if args.as_json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        for row in results:
            result = row["result"]
            print(f"案例 {row['case']} · {row['label']} · {result['status']}")
            print(result["before"])
            print(result["after"])


if __name__ == "__main__":
    main()
