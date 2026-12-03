"""Register every collected volume's real chapter headings for video preparation."""

import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SERIES = ROOT / "video/series"


def stable_sha256(content):
    canonical = content.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    return hashlib.sha256(canonical).hexdigest()


def source_record(path):
    source = ROOT / path
    raw = source.read_bytes()
    content = raw.decode("utf-8")
    headings, fence = [], None
    for number, line in enumerate(content.splitlines(), 1):
        marker = re.match(r"^\s{0,3}(`{3,}|~{3,})", line)
        if marker:
            token = marker.group(1)
            if fence is None:
                fence = token
            elif token[0] == fence[0] and len(token) >= len(fence) and not line[marker.end():].strip():
                fence = None
            continue
        if fence:
            continue
        match = re.match(r"^(#{1,3})\s+(.+?)\s*#*\s*$", line)
        if match:
            headings.append({"level": len(match.group(1)), "title": match.group(2), "line": number})
    title = next((h["title"] for h in headings if h["level"] == 1), None)
    if not title:
        raise ValueError(f"Missing source title: {path}")
    return {"path": path, "title": title, "sha256": stable_sha256(raw),
            "headings": [h for h in headings if h["level"] > 1], "production_status": "planned"}


def generate():
    collected = json.loads((ROOT / "yuyu-book/manifest-collected.json").read_text(encoding="utf-8"))
    volumes, documents = [], {}
    volume_ids = set()
    for order, volume in enumerate(collected["volumes"], 1):
        if volume["id"] in volume_ids:
            raise ValueError(f"Duplicate volume id: {volume['id']}")
        volume_ids.add(volume["id"])
        manifest_path = ROOT / "yuyu-book" / volume["manifest"]
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        chapters, supplements = [], []
        chapter_ids, chapter_paths = set(), set()
        for part in manifest["parts"]:
            for unit in part["units"]:
                if unit["id"] in chapter_ids or unit["zh"] in chapter_paths:
                    raise ValueError(f"Duplicate chapter in {volume['id']}: {unit['id']}")
                chapter_ids.add(unit["id"])
                chapter_paths.add(unit["zh"])
                chapters.append({"id": unit["id"], "part": part["title"]["zh"],
                                 "part_goal": part.get("goal", {}).get("zh", ""),
                                 "source_learning_guide": manifest.get("guides", {}).get(unit["id"], {}),
                                 **source_record(unit["zh"])})
        for kind in ("front", "appendices"):
            units = manifest.get(kind, [])
            if isinstance(units, dict):
                units = [units]
            for unit in units:
                if "zh" in unit:
                    supplements.append({"id": unit["id"], "kind": kind, **source_record(unit["zh"])})
        entry = {"id": volume["id"], "order": order, "title": volume["title"]["zh"],
                 "manifest": volume["manifest"], "manifest_sha256": stable_sha256(manifest_path.read_bytes()),
                 "reading": volume["reading"]["zh"], "chapters": chapters, "supplements": supplements}
        volumes.append(entry)
        lines = [f"# 卷 {order:02d} · {entry['title']}", "", entry["reading"], "",
                 "此文件由实际书稿目录生成，是精讲备课覆盖登记。正文小节均待映射到正式分集稿；不是已完成的视频目录。", "",
                 "每章按实际难度安排认识、机制、跟做与排错，不强制一章一集。编写分集稿时逐项填写学习目标、前置单元、演示、练习和答案。", ""]
        for chapter in chapters:
            lines.extend([f"## {chapter['title']}", "", f"来源：`{chapter['path']}`。所属篇：{chapter['part']}。状态：待备课。", ""])
            for h in chapter["headings"]:
                lines.append(f"- [ ] {h['title']}（源文件第 {h['line']} 行）")
            lines.append("")
        lines.extend(["## 前言、附录与随课查阅", ""])
        lines.extend(f"- {s['title']}：`{s['path']}`（{s['kind']}，待编入对应课件）" for s in supplements)
        documents[f"volumes/vol{order:02d}.md"] = "\n".join(lines) + "\n"
    result = {"schema_version": 1, "brand": "小电讲电路", "scope": "all-collected-volumes-in-depth",
              "source": "yuyu-book/manifest-collected.json", "status": "planning-register-not-rendered-lessons",
              "volumes": volumes,
              "totals": {"volumes": len(volumes), "chapters": sum(len(v["chapters"]) for v in volumes),
                         "chapter_headings": sum(len(c["headings"]) for v in volumes for c in v["chapters"]),
                         "supplements": sum(len(v["supplements"]) for v in volumes)}}
    documents["coverage.json"] = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    return result, documents


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result, documents = generate()
    for name, text in documents.items():
        path = SERIES / name
        if args.check:
            if not path.is_file() or path.read_text(encoding="utf-8") != text:
                raise SystemExit(f"Curriculum register is stale: {path}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
    print(json.dumps(result["totals"], ensure_ascii=False))


if __name__ == "__main__":
    main()
