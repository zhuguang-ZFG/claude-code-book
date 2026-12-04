"""Inventory local lesson deliveries for selection, without contacting Douyin."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path, PureWindowsPath
import re
import stat
import subprocess

from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
HASH = re.compile(r"[0-9a-fA-F]{64}")


def read_object(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError(f"Expected a JSON object: {path.name}")
    return data


def local_file(directory: Path, name: str) -> Path:
    """Delivery paths must stay inside the directory that owns the manifest."""
    if not isinstance(name, str) or not name or PureWindowsPath(name).drive:
        raise ValueError("Invalid delivery path")
    path = (directory / name.replace("\\", "/")).resolve()
    if not path.is_relative_to(directory.resolve()):
        raise ValueError(f"Delivery path escapes its directory: {name}")
    return path


def file_record(path: Path, expected: str | None = None) -> dict:
    result = {"path": str(path), "status": "missing", "expected_sha256": expected}
    try:
        info = path.stat()
    except FileNotFoundError:
        return result
    except OSError as exc:
        result.update(status="unreadable", error=str(exc))
        return result
    result["size_bytes"] = info.st_size
    try:
        if not stat.S_ISREG(info.st_mode):
            raise OSError("Not a regular media file")
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
    except OSError as exc:
        result.update(status="unreadable", error=str(exc))
        return result
    result["sha256"] = digest
    result["status"] = ("matches_record" if digest == expected.lower() else "hash_mismatch") \
        if expected else "present_without_recorded_hash"
    if result["size_bytes"] == 0:
        result["status"] = "empty"
    return result


def probe_cover(path: Path) -> dict:
    with Image.open(path) as picture:
        picture.verify()
    # Header verification alone does not prove the pixel data can be decoded.
    with Image.open(path) as picture:
        picture.load()
        return {"width": picture.width, "height": picture.height, "format": picture.format}


def probe_video(path: Path) -> dict:
    process = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration:stream=codec_type,codec_name,width,height:stream_disposition=attached_pic",
         "-of", "json", str(path)], capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=30, check=False)
    if process.returncode:
        raise ValueError(f"ffprobe failed: {process.stderr.strip()}")
    data = json.loads(process.stdout)
    duration = float(data.get("format", {}).get("duration", 0))
    streams = data.get("streams", [])
    video = next((stream for stream in streams if stream.get("codec_type") == "video"
                  and not stream.get("disposition", {}).get("attached_pic")), None)
    if not video or not math.isfinite(duration) or duration <= 0:
        raise ValueError("No video stream or positive finite duration")
    if any(type(video.get(key)) is not int or video[key] <= 0 for key in ("width", "height")):
        raise ValueError("Video dimensions must be positive integers")
    return {"duration_seconds": duration, "width": video.get("width"), "height": video.get("height"),
            "video_codec": video.get("codec_name"),
            "audio_present": any(stream.get("codec_type") == "audio" for stream in streams)}


def inspect_delivery(manifest: Path) -> dict:
    data = read_object(manifest)
    directory = manifest.parent.resolve()
    hashes = data.get("delivery_hashes", {})
    if not isinstance(hashes, dict):
        raise ValueError("delivery_hashes must be an object")
    output = data.get("output")
    if not output:
        candidates = [name for name in hashes if name.startswith("xiaodian-") and name.endswith(".mp4")]
        if len(candidates) != 1:
            raise ValueError("Cannot identify exactly one main video in delivery_hashes")
        output = candidates[0]
    movie = local_file(directory, output)
    expected = data.get("video_sha256") or hashes.get(output)
    if expected is not None and (not isinstance(expected, str) or not HASH.fullmatch(expected)):
        raise ValueError("Invalid recorded video SHA-256")
    if data.get("video_sha256") and hashes.get(output) and data["video_sha256"].lower() != hashes[output].lower():
        raise ValueError("Conflicting recorded video SHA-256 values")
    result = {"manifest": str(manifest.resolve()), "lesson": data.get("lesson"),
              "title": data.get("title"), "version_directory": directory.name,
              "recorded_duration_seconds": data.get("duration"),
              "video": file_record(movie, expected),
              "cover": file_record(local_file(directory, "cover.png"), hashes.get("cover.png")),
              "historical_validation": "not_recorded", "listening": "not_recorded",
              "douyin_status": "not_queried", "issues": []}
    for name, probe in (("video", probe_video), ("cover", probe_cover)):
        asset = result[name]
        if asset["status"] == "missing":
            continue
        if asset["status"] in {"empty", "unreadable"}:
            result["issues"].append(f"{name}_{asset['status']}")
            continue
        if asset["status"] == "hash_mismatch":
            result["issues"].append(f"{name}_hash_mismatch")
        try:
            asset["probe"] = probe(Path(asset["path"]))
        except (OSError, ValueError, SyntaxError, Image.DecompressionBombError, subprocess.TimeoutExpired) as exc:
            asset["probe_error"] = str(exc)
            result["issues"].append(f"{name}_probe_failed")
    if result["video"].get("probe", {}).get("audio_present") is False:
        result["issues"].append("video_audio_missing")
    validation = directory / "validation.json"
    if validation.exists():
        try:
            record = read_object(validation)
            result["historical_validation"] = "passed" if record.get("passed") is True else "not_passed"
        except (OSError, ValueError) as exc:
            result["issues"].append(f"Invalid historical validation: {exc}")
    listening = directory / "listening-review.json"
    if listening.exists():
        try:
            review = read_object(listening)
            result["listening"] = "unmatched_record"
            if (review.get("lesson") == data.get("lesson")
                    and review.get("status") == "user_reported_listened"
                    and expected and review.get("video_sha256", "").lower() == expected.lower()):
                result["listening"] = "recorded_for_expected_video"
                result["listening_date"] = review.get("date")
        except (OSError, ValueError, AttributeError) as exc:
            result["issues"].append(f"Invalid listening record: {exc}")
    return result


def inventory(video_root: Path) -> dict:
    entries = []
    for manifest in sorted(video_root.glob("ch*/out/vol*/manifest.json")):
        try:
            entries.append(inspect_delivery(manifest))
        except (OSError, ValueError, TypeError, AttributeError) as exc:
            entries.append({"manifest": str(manifest.resolve()), "error": str(exc)})
    valid = [entry for entry in entries if "error" not in entry]
    return {"schema_version": 1, "scope": "local_inventory_only_not_publish_approval",
            "video_root": str(video_root.resolve()), "entries": entries,
            "totals": {"deliveries": len(entries), "invalid_records": len(entries) - len(valid),
                       "missing_videos": sum(entry["video"]["status"] == "missing" for entry in valid),
                       "matching_videos": sum(entry["video"]["status"] == "matches_record" for entry in valid),
                       "readable_videos": sum("probe" in entry["video"] for entry in valid),
                       "available_covers": sum("probe" in entry["cover"] and entry["cover"]["status"] in
                                               {"matches_record", "present_without_recorded_hash"}
                                               for entry in valid)}}


def markdown(report: dict) -> str:
    labels = {"missing": "缺失", "empty": "空文件", "matches_record": "摘要匹配",
              "hash_mismatch": "摘要不符", "present_without_recorded_hash": "存在，无记录摘要",
              "unreadable": "无法读取"}

    def cell(value) -> str:
        return str(value if value is not None else "未记录").replace("|", "\\|").replace("\n", " ")

    def media_details(asset: dict) -> str:
        if "probe_error" in asset:
            return "检测失败"
        probe = asset.get("probe")
        if not probe:
            return "未读取"
        dimensions = f"{probe['width']} × {probe['height']}"
        if "duration_seconds" not in probe:
            return f"{dimensions} {probe['format']}"
        audio = "有音轨" if probe["audio_present"] else "无音轨"
        return f"{probe['duration_seconds']:.2f} 秒；{dimensions}；{audio}"

    totals = report["totals"]
    lines = ["# 抖音投稿本地待选清单", "",
             f"共 {totals['deliveries']} 份交付记录；缺失成片 {totals['missing_videos']} 份，"
             f"成片摘要匹配 {totals['matching_videos']} 份，无效记录 {totals['invalid_records']} 份。"
             f"读到视频流 {totals['readable_videos']} 份，封面可解码且无摘要冲突 {totals['available_covers']} 份。", "",
             "这是当前文件盘点。历史检查和试听记录不代表当前文件存在，也不代表已授权投稿或已在抖音发布。"
             "记录时长来自原 manifest；实测媒体信息来自当前文件。摘要匹配与媒体可读分别检查，未重新验证全帧和声音。", "",
             "| 版本目录 | 标题 | 记录时长（秒） | 当前 MP4 | 实测媒体信息 | 封面 | 历史技术检查 | 试听记录 |",
             "| --- | --- | ---: | --- | --- | --- | --- | --- |"]
    issues = []
    for entry in report["entries"]:
        if "error" in entry:
            lines.append(f"| {cell(entry['manifest'])} | 记录无法读取 | — | — | — | — | — | {cell(entry['error'])} |")
            continue
        review = "对应记录摘要；仍需核对当前文件" if entry["listening"] == "recorded_for_expected_video" else \
            "记录与本版不匹配" if entry["listening"] == "unmatched_record" else "未记录"
        historical = {"passed": "记录通过", "not_passed": "未通过", "not_recorded": "未记录"}
        duration = entry["recorded_duration_seconds"]
        duration_text = f"{duration:.1f}" if isinstance(duration, (float, int)) else duration
        cover_text = labels[entry["cover"]["status"]]
        if "probe" in entry["cover"] or "probe_error" in entry["cover"]:
            cover_text += f"；{media_details(entry['cover'])}"
        values = [entry["version_directory"], entry["title"], duration_text,
                  labels[entry["video"]["status"]], media_details(entry["video"]), cover_text,
                  historical[entry["historical_validation"]], review]
        lines.append("| " + " | ".join(cell(value) for value in values) + " |")
        if entry["issues"]:
            issues.append(f"- {cell(entry['version_directory'])}：" + "; ".join(cell(issue) for issue in entry["issues"]))
        for name in ("video", "cover"):
            asset = entry[name]
            error = asset.get("error") or asset.get("probe_error")
            if error:
                issues.append(f"- {cell(entry['version_directory'])} {name}：{cell(error)}")
    if issues:
        lines.extend(["", "需要核对：", "", *issues])
    lines.extend(["", "完整路径、记录摘要、当前文件摘要和检测错误见同目录 inventory.json。",
                  "恢复原文件后可重跑盘点；摘要不符的新文件需要重新验证。选片后再核对账号、文案、封面和可见范围。", ""])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video-root", type=Path, default=ROOT / "video")
    parser.add_argument("--out-dir", type=Path, default=ROOT / "video/.build/douyin-candidates")
    args = parser.parse_args(argv)
    if not args.video_root.is_dir():
        parser.error("--video-root must be an existing directory")
    report = inventory(args.video_root)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / "inventory.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (args.out_dir / "inventory.md").write_text(markdown(report), encoding="utf-8")
    print(json.dumps(report["totals"], ensure_ascii=False))
    print(f"Inventory: {(args.out_dir / 'inventory.md').resolve()}")
    # A completed inventory is not a readiness gate; missing media is in the report.
    return 1 if report["totals"]["invalid_records"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
