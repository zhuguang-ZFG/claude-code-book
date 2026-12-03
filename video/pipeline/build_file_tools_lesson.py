"""Build the illustrated 03F lesson about reading, editing and writing files."""

from __future__ import annotations

import argparse
import bisect
from functools import lru_cache
import html
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import wave
import zipfile

import av
import numpy as np
from PIL import Image, ImageDraw

from .build_filtering_lesson import loudness_report, normalize_audio
from .chat_pilot import BLUE, FPS, GREEN, INK, LINE, MUTED, ORANGE, PAPER, RED, WHITE
from .chat_pilot import arrow, box, finish, text, timestamp
from .handdraw_overlay import FONT, PEN, partial_paths, pen, write_text
from .intro_lesson import attach
from .synthesize_narration import digest
from .visual_showcase import executable

ROOT = Path(__file__).resolve().parents[2]
LESSON = ROOT / "video/series/lessons/vol01-03f"
OUTPUT = ROOT / "video/ch03/out/vol01-03f-v1"
CHAPTER = ROOT / "第一部分-基础篇/03-工具系统-Agent的双手.md"
STEM = "xiaodian-vol01-03f"
SIZE = (1920, 1080)
COURSE_FILES = ("exercise.py", "test_exercise.py", "README.md", "answers.md",
                "script.md", "storyboard.json", "source-notes.md")
ACCENTS = (BLUE, ORANGE, GREEN, RED, ORANGE, BLUE, GREEN, ORANGE, BLUE)


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def collect_evidence(output: Path) -> dict:
    command = [sys.executable, "-X", "utf8", str(LESSON / "exercise.py")]
    tests = subprocess.run([*command, "--test"], cwd=ROOT, capture_output=True,
                           text=True, encoding="utf-8", check=True)
    count = 0
    for line in tests.stderr.splitlines():
        if line.startswith("Ran "):
            count = int(line.split()[1])
    if not count or not tests.stderr.rstrip().endswith("OK"):
        raise ValueError("Exercise tests did not report a successful test run")
    cases = json.loads(subprocess.check_output([*command, "--json"], cwd=ROOT, text=True,
                                               encoding="utf-8"))
    if [row["case"] for row in cases] != list("ABCD"):
        raise ValueError("Exercise must provide the four ordered cases A-D")
    evidence = {"cases": cases, "test_run": {"count": count, "passed": True}}
    write_json(output / "experiment.json", evidence)
    return evidence


def setup(output: Path) -> dict:
    prepared_path = output / "narration/manifest.json"
    prepared, recording = read_json(prepared_path), read_json(output / "voice/recordings.json")
    spec = read_json(LESSON / "storyboard.json")
    if prepared["source_sha256"] != digest(LESSON / "script.md"):
        raise ValueError("Narration draft does not match the lesson script")
    if recording["source_manifest_sha256"] != digest(prepared_path):
        raise ValueError("Narration recordings do not match the prepared draft")
    if len(spec["scenes"]) != len(recording["scenes"]) or len(spec["scenes"]) != 9:
        raise ValueError("Expected nine script, storyboard and recording sections")
    frame, scenes = 0, []
    for story, record, draft in zip(spec["scenes"], recording["scenes"], prepared["scenes"], strict=True):
        if (story["id"] != record["id"] or draft["id"] != record["id"] or
                record["identity"]["voice"] != "zh-CN-YunxiNeural" or
                record["identity"]["rate"] != "-5%" or
                record["identity"]["text_sha256"] != draft["text_sha256"] or
                digest(output / "narration" / draft["text_file"]) != draft["text_sha256"] or
                digest(output / "voice" / record["audio_file"]) != record["audio_sha256"]):
            raise ValueError(f"Narration identity or digest mismatch: scene {story['id']}")
        scene = attach(record, story)
        scene["episode_total"] = len(spec["scenes"])
        scene["start_frame"] = frame
        frame += scene["frames"]
        scenes.append(scene)
    evidence = collect_evidence(output)
    return {"lesson": spec["id"], "title": spec["title"], "next": spec["next"],
            "scenes": scenes, "frames": frame, "fps": FPS, "duration": frame / FPS,
            "evidence": evidence}


def page(im: Image.Image, x: int, y: int, width: int, height: int, title: str,
         rows: list[tuple[str, str]], color=BLUE, font_size=31) -> None:
    box(im, (x, y, x + width, y + height), WHITE, color, width=3, radius=16)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((x + 1, y + 1, x + width - 1, y + 65), 14, fill="#edf2f2")
    text(im, (x + 24, y + 13), title, 28, color, True)
    for i, (label, value) in enumerate(rows):
        yy = y + 90 + i * 63
        text(im, (x + 30, yy), label, font_size, MUTED)
        text(im, (x + min(235, width // 3), yy), value, font_size, INK, mono=value.isascii())
        if i < len(rows) - 1:
            d.line((x + 26, yy + 48, x + width - 25, yy + 48), fill="#eee8dd", width=2)


def code_page(im: Image.Image, x: int, y: int, width: int, height: int, title: str,
              lines: list[str], color=BLUE) -> None:
    box(im, (x, y, x + width, y + height), WHITE, color, width=3, radius=16)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((x + 1, y + 1, x + width - 1, y + 65), 14, fill="#edf2f2")
    text(im, (x + 24, y + 13), title, 28, color, True)
    for index, value in enumerate(lines):
        text(im, (x + 35, y + 91 + index * 77), value, 32, INK, mono=True)


def chip(im: Image.Image, x: int, y: int, label: str, note: str, color: str,
         width=430, height=116) -> None:
    box(im, (x, y, x + width, y + height), WHITE, color, width=3, radius=16)
    text(im, (x + 24, y + 18), label, 33, color, True)
    text(im, (x + 24, y + 66), note, 27, INK)


def stamp_small_pen(im: Image.Image, point: tuple[float, float]) -> None:
    sprite, nib = pen(90)
    scale = .58
    sprite = sprite.resize((round(sprite.width * scale), round(sprite.height * scale)), Image.Resampling.LANCZOS)
    nib = (round(nib[0] * scale), round(nib[1] * scale))
    left, top = round(point[0] - nib[0]), round(point[1] - nib[1])
    crop = sprite.crop((max(0, 40 - left), max(0, 280 - top),
                        min(sprite.width, 1880 - left), min(sprite.height, 885 - top)))
    if crop.width and crop.height:
        im.paste(crop, (max(left, 40), max(top, 280)), crop)


class Artwork:
    """Animated paper illustrations synchronized to narration word boundaries."""

    def __init__(self, scene: dict):
        self.scene = scene
        self.layout = scene["story"]["layout"]
        self.beats = {beat["key"]: round(beat["start"] * FPS) for beat in scene["beats"]}
        self.write_at = round(scene["writing_start"] * FPS)
        self.write_frames = min(4 * FPS, scene["frames"] - self.write_at - 5)
        if self.write_frames < FPS:
            raise ValueError(f"Not enough time for handwritten takeaway in scene {scene['id']}")
        self.accent = ACCENTS[scene["id"] - 1]
        self.strokes = self._strokes()

    def _strokes(self):
        plans = {
            "hook": [("target", ((240, 676), (510, 676), (740, 672))), ("duplicate", ((1077, 676), (1360, 676), (1600, 672)))],
            "read": [("tool", ((283, 438), (563, 439), (699, 434))), ("stale", ((1114, 696), (1444, 696), (1572, 690)))],
            "edit": [("pair", ((273, 635), (454, 636), (593, 631))), ("unique", ((1190, 671), (1440, 671), (1580, 666)))],
            "match": [("unique", ((229, 532), (380, 532), (492, 528))), ("duplicate", ((733, 532), (931, 532), (1054, 528))), ("changed", ((1260, 532), (1422, 532), (1641, 528)))],
            "risk": [("large", ((722, 513), (975, 513), (1095, 508))), ("policy", ((1242, 695), (1452, 695), (1619, 690)))],
            "write": [("replace", ((1010, 643), (1256, 643), (1390, 638))), ("diff", ((1111, 719), (1380, 719), (1562, 714)))],
            "trio": [("read", ((231, 561), (407, 561), (525, 556))), ("write", ((1112, 561), (1298, 561), (1420, 556)))],
            "exercise": [("cases", ((207, 612), (495, 612), (600, 608))), ("decide", ((724, 686), (1045, 686), (1164, 681)))],
            "review": [("edit", ((643, 479), (877, 479), (1038, 474))), ("write", ((644, 600), (916, 600), (1050, 595)))],
        }
        paths = plans[self.layout]
        result = []
        for key, path in paths:
            start = self.beats[key]
            later = [beat for beat in self.beats.values() if beat > start]
            end = min(start + round(1.65 * FPS), min(later, default=self.write_at) - 2)
            if end > start:
                result.append((start, end, (path,)))
        return result

    def frames_with_changes(self):
        scene = self.scene
        frames = {0, scene["frames"] - 1, *self.beats.values(), self.write_at,
                  min(scene["frames"] - 1, self.write_at + self.write_frames)}
        for cue in scene["cues"]:
            frames.update(math.ceil(value * FPS) for value in (cue["start"], cue["end"] + .08))
        for start, end, _ in self.strokes:
            frames.update(range(start, end + 1))
        frames.update(range(self.write_at, self.write_at + self.write_frames + 1))
        for key in ("tool", "pair", "duplicate", "replace", "cases", "next"):
            if key in self.beats:
                frames.update(range(self.beats[key], min(self.beats[key] + 2 * FPS, scene["frames"])))
        if self.layout == "exercise":
            frames.update(range(round(scene["duration"] * FPS), scene["frames"]))
        return sorted(number for number in frames if 0 <= number < scene["frames"])

    @lru_cache(maxsize=16)
    def base(self, visible: tuple[str, ...]) -> Image.Image:
        im = Image.new("RGB", SIZE, PAPER)
        d = ImageDraw.Draw(im)
        for x in range(56, 1860, 48):
            for y in range(298, 786, 48):
                d.point((x, y), fill="#e8e1d5")
        d.rectangle((0, 0, 17, SIZE[1]), fill=self.accent)
        text(im, (145, 52), "小电讲电路", 34, BLUE, True)
        text(im, (1310, 57), "驭者 · 卷一 03F · 文件工具", 27, MUTED)
        text(im, (145, 119), self.scene["title"], 59, INK, True)
        text(im, (148, 213), "跟着配置文件看 · 流程示意，非实际产品界面", 24, MUTED)
        for i, beat in enumerate(self.scene["beats"]):
            x = 150 + i * (1620 // len(self.scene["beats"]))
            active = beat["key"] in visible
            hue = self.accent if active else LINE
            d.line((x, 276, x + 1500 // len(self.scene["beats"]), 276), fill=hue, width=5)
            if active:
                text(im, (x, 237), beat["label"], 23, self.accent, True)
        self.draw_layout(im, set(visible))
        return im

    def draw_layout(self, im: Image.Image, visible: set[str]) -> None:
        d = ImageDraw.Draw(im)
        layout = self.layout
        if layout == "hook":
            box(im, (432, 332, 1485, 418), "#fff5de", ORANGE, width=3, radius=20)
            text(im, (478, 354), "帮我把 API 超时改到 60 秒", 34, INK, True)
            code_page(im, 188, 463, 706, 269, "api.conf · 网关服务",
                      ['service = "api"', "timeout = 30"], BLUE)
            code_page(im, 1025, 463, 706, 269, "upload.conf · 上传服务",
                      ['service = "upload"', "timeout = 30"], ORANGE)
            if "target" in visible:
                d.rounded_rectangle((211, 605, 870, 661), 8, outline=GREEN, width=4)
            if "duplicate" in visible:
                d.rounded_rectangle((1048, 605, 1707, 661), 8, outline=RED, width=4)
                if "writing" not in visible:
                    text(im, (699, 747), "同样的 30；改错一处，另一项也可能受影响", 29, RED, True)
        elif layout == "read":
            page(im, 205, 359, 760, 384, "service.conf · 当前内容", [("# api gateway", ""), ("mode", "safe"), ("timeout", "30"), ("retries", "2")], BLUE, 30)
            if "tool" in visible:
                chip(im, 1133, 374, "FileReadTool", "读取文件内容", BLUE, 550, 122)
                arrow(im, (996, 509), (1115, 509), BLUE, 6)
            if "record" in visible:
                chip(im, 1133, 540, "读取记录", "留下读过哪些内容的状态", GREEN, 550, 122)
            if "stale" in visible:
                chip(im, 1133, 663, "文件仍会变化", "读过一次 ≠ 永远最新", ORANGE, 550, 86)
        elif layout == "edit":
            page(im, 172, 383, 710, 325, "第一次读到 · 旧版本", [("line 1", "# api gateway"), ("line 2", "mode = safe"), ("line 3", "timeout = 30")], BLUE, 27)
            page(im, 1038, 383, 710, 325, "局部修改后 · 新版本", [("line 1", "# comment added"), ("line 2", "mode = safe"), ("line 3", "timeout = 60")], GREEN, 27)
            if "pair" in visible:
                d.rounded_rectangle((1100, 582, 1642, 636), 8, outline=GREEN, width=4)
                arrow(im, (900, 535), (1010, 535), ORANGE, 7)
                if "writing" not in visible:
                    text(im, (246, 746), 'old_string  "timeout = 30"', 27, BLUE, mono=True)
                    text(im, (1054, 746), 'new_string  "timeout = 60"', 27, GREEN, mono=True)
            if "content" in visible:
                text(im, (523, 342), "行号会移动；内容片段仍可定位", 27, MUTED)
        elif layout == "match":
            card_y, card_w = 375, 492
            chip(im, 165, card_y, "A · 唯一", "timeout = 30 × 1", GREEN, card_w, 174)
            chip(im, 714, card_y, "B · 重复", "timeout = 30 × 2", ORANGE, card_w, 174)
            chip(im, 1263, card_y, "C · 已变化", "旧值 30 → 当前 45", RED, card_w, 174)
            if "unique" in visible:
                text(im, (222, 594), "目标清楚，仍需检查改后内容", 28, GREEN, True)
                d.ellipse((625, 580, 685, 640), outline=GREEN, width=6)
            if "duplicate" in visible:
                d.ellipse((1050, 572, 1130, 650), outline=ORANGE, width=7)
                text(im, (771, 592), "工具不能替你猜", 29, ORANGE, True)
            if "changed" in visible:
                box(im, (1320, 583, 1706, 645), "#fff0eb", RED, width=4, radius=8)
                text(im, (1320, 682), "重新读取当前版本", 27, RED, True)
            if "writing" not in visible:
                text(im, (320, 717), "唯一才试改", 27, GREEN, True)
                text(im, (867, 717), "补上下文", 27, ORANGE, True)
                text(im, (1390, 717), "先重读", 27, RED, True)
        elif layout == "risk":
            page(im, 195, 374, 530, 312, "精确编辑的改动", [("timeout", "30 → 60"), ("影响范围", "一个设置")], GREEN, 28)
            page(im, 778, 374, 530, 312, "另一种改动", [("删除代码", "多行"), ("影响范围", "更大")], RED, 28)
            if "large" in visible:
                d.line((871, 595, 1211, 595), fill=RED, width=5)
                d.line((891, 630, 1189, 630), fill=RED, width=5)
                text(im, (876, 651), "内容影响会不同", 27, RED, True)
            if "content" in visible:
                if "writing" not in visible:
                    text(im, (467, 715), "FileEditTool 可按具体改动判断破坏性", 29, BLUE, True)
            if "policy" in visible:
                chip(im, 1374, 391, "权限模式", "这次调用允许吗？", BLUE, 370, 110)
                chip(im, 1374, 529, "路径规则", "目标在允许范围吗？", ORANGE, 370, 110)
                chip(im, 1374, 667, "调用上下文", "这项改动实际影响什么？", GREEN, 370, 110)
        elif layout == "write":
            page(im, 170, 374, 728, 344, "写入前 · agent.conf", [("mode", "safe"), ("timeout", "30"), ("logging", "on"), ("retries", "2")], BLUE, 28)
            page(im, 1022, 374, 728, 344, "整份写入后 · agent.conf", [("mode", "review"), ("timeout", "60"), ("logging", "on"), ("retries", "2")], GREEN, 28)
            if "create" in visible:
                if "writing" not in visible:
                    text(im, (191, 742), "可创建新文件", 27, BLUE, True)
            if "replace" in visible:
                arrow(im, (917, 537), (1003, 537), ORANGE, 7)
                d.rounded_rectangle((1056, 441, 1697, 695), 12, outline=GREEN, width=5)
                if "writing" not in visible:
                    text(im, (533, 744), "FileWriteTool：创建，或整份替换", 30, BLUE, True)
            if "diff" in visible:
                if "writing" not in visible:
                    text(im, (330, 787), "核对目标路径 · 现有版本 · 完整差异", 28, ORANGE, True)
        elif layout == "trio":
            x_values = (194, 738, 1282)
            for x, label, note, hue in zip(x_values, ("Read", "Edit", "Write"),
                                           ("读文件内容", "替换精确片段", "创建 / 整份写入"),
                                           (BLUE, GREEN, ORANGE), strict=True):
                box(im, (x, 386, x + 430, 617), WHITE, hue, width=4, radius=20)
                text(im, (x + 38, 427), label, 47, hue, True, True)
                text(im, (x + 36, 520), note, 29, INK)
            arrow(im, (641, 501), (715, 501), BLUE, 5)
            arrow(im, (1185, 501), (1259, 501), BLUE, 5)
            if "missing" in visible:
                d.line((526, 699, 1397, 699), fill=MUTED, width=4)
                for x in range(526, 1398, 26):
                    d.line((x, 693, x + 12, 705), fill=PAPER, width=5)
                box(im, (672, 663, 1232, 744), "#f1ece2", MUTED, width=3, radius=18)
                text(im, (713, 679), "Delete 不在三件套里", 30, INK, True)
            if "read" in visible or "write" in visible:
                if "writing" not in visible:
                    text(im, (470, 758), "删除通常由 BashTool 的 rm 单独处理；权限与结果另行核对", 26, MUTED)
        elif layout == "exercise":
            labels = (("A", "唯一旧值"), ("B", "两处相同"), ("C", "读取后变化"), ("D", "整份写入"))
            for index, (letter, clue) in enumerate(labels):
                x, y = 190 + index % 2 * 813, 365 + index // 2 * 163
                hue = (GREEN, ORANGE, RED, BLUE)[index]
                box(im, (x, y, x + 728, y + 130), WHITE, hue, width=3, radius=18)
                d.ellipse((x + 22, y + 27, x + 99, y + 104), fill=hue)
                text(im, (x + 44, y + 41), letter, 35, WHITE, True, True)
                text(im, (x + 130, y + 39), f"案例 {letter}", 27, MUTED)
                text(im, (x + 130, y + 76), clue, 33, INK, True)
            if "decide" in visible:
                if "writing" not in visible:
                    chip(im, 379, 692, "你来判断", "读 / Edit / 补上下文 / Write 审全文", ORANGE, 1162, 82)
        elif layout == "review":
            steps = [("01", "读", "确认当前版本", BLUE), ("02", "Edit", "片段唯一再改", GREEN),
                     ("03", "Write", "整份差异审完", ORANGE), ("04", "复读", "确认结果留下", RED)]
            for index, (number, title, note, hue) in enumerate(steps):
                x = 171 + index * 440
                box(im, (x, 396, x + 390, 620), WHITE, hue, width=4, radius=20)
                text(im, (x + 25, 421), number, 28, hue, True, True)
                text(im, (x + 25, 472), title, 44, hue, True)
                text(im, (x + 24, 551), note, 27, INK)
                if index < len(steps) - 1:
                    arrow(im, (x + 396, 502), (x + 432, 502), hue, 4)
            if "next" in visible:
                if "writing" not in visible:
                    box(im, (525, 685, 1402, 774), "#fff5de", ORANGE, width=3, radius=18)
                    text(im, (575, 711), "下一集 03G · 先定位文件，再搜索内容", 31, ORANGE, True)

    def draw(self, frame: int) -> Image.Image:
        visible = tuple(key for key, start in self.beats.items() if start <= frame)
        if frame >= self.write_at:
            visible += ("writing",)
        im = self.base(visible).copy()
        d = ImageDraw.Draw(im)
        for start, end, paths in self.strokes:
            if frame < start:
                continue
            progress = min(1, (frame - start) / (end - start))
            visible_paths, point = partial_paths(paths, progress)
            for path in visible_paths:
                d.line(path, fill=self.accent, width=6, joint="curve")
        if self.layout == "read" and "tool" in self.beats and self.beats["tool"] <= frame < self.beats["tool"] + 72:
            p = (frame - self.beats["tool"]) / 72
            y = round(447 + 205 * p)
            d.rounded_rectangle((229, y, 938, y + 13), 6, fill="#9dc9d5")
        if self.layout == "edit" and "pair" in self.beats and self.beats["pair"] <= frame < self.beats["pair"] + 54:
            p = (frame - self.beats["pair"]) / 54
            arrow(im, (914, 554), (1004, 554), ORANGE, 7)
            d.ellipse((round(903 + 99 * p), 542, round(927 + 99 * p), 566), fill=ORANGE)
        if self.layout == "match" and "duplicate" in self.beats and self.beats["duplicate"] <= frame < self.beats["duplicate"] + 60:
            radius = 30 + round(12 * math.sin((frame - self.beats["duplicate"]) / 60 * math.pi))
            d.ellipse((950 - radius, 616 - radius, 950 + radius, 616 + radius), outline=ORANGE, width=5)
        if self.layout == "write" and "replace" in self.beats and self.beats["replace"] <= frame < self.beats["replace"] + 90:
            p = (frame - self.beats["replace"]) / 90
            x = round(905 + p * 110)
            d.line((x, 445, x, 690), fill=ORANGE, width=5)
        if self.layout == "exercise" and frame >= round(self.scene["duration"] * FPS):
            start = round(self.scene["duration"] * FPS)
            progress = min(1, (frame - start) / max(1, self.scene["frames"] - start))
            d.rounded_rectangle((194, 976, 1724, 988), 6, fill=LINE)
            d.rounded_rectangle((194, 976, round(194 + 1530 * progress), 988), 6, fill=GREEN)
        if frame >= self.write_at:
            progress = min(1, (frame - self.write_at) / self.write_frames)
            point = write_text(im, self.scene["story"]["takeaway"], (215, 817), 43, BLUE, progress)
            if point and progress < 1:
                stamp_small_pen(im, point)
        return finish(im, self.scene, frame / FPS)


def encode(output: Path, data: dict, artwork: list[Artwork]) -> None:
    target = output / "picture.mp4"
    with av.open(str(target), "w") as destination:
        stream = destination.add_stream("libx264", rate=FPS)
        stream.width, stream.height = SIZE
        stream.pix_fmt = "yuv420p"
        stream.codec_context.thread_count = 4
        stream.codec_context.gop_size = 2 * FPS
        stream.options = {"preset": "veryfast", "crf": "17"}
        from fractions import Fraction

        time_base = Fraction(1, FPS)
        for art in artwork:
            scene = art.scene
            changing = set(art.frames_with_changes())
            image = None
            for number in range(scene["frames"]):
                if number in changing or image is None:
                    image = art.draw(number)
                frame = av.VideoFrame.from_image(image).reformat(format="yuv420p")
                frame.pts = scene["start_frame"] + number
                frame.time_base = time_base
                destination.mux(stream.encode(frame))
            print(f"RENDER scene {scene['id']:02d}/{len(data['scenes'])}: {len(changing)} animated states", flush=True)
        destination.mux(stream.encode(None))


def captions(data: dict) -> list[str]:
    rows = []
    for scene in data["scenes"]:
        offset = scene["start_frame"] / FPS
        for cue in scene["cues"]:
            rows.append(f"{len(rows) + 1}\n{timestamp(offset + cue['start'])} --> "
                        f"{timestamp(offset + cue['end'])}\n{cue['text']}\n")
    return rows


def make_cover(output: Path) -> None:
    im = Image.new("RGB", SIZE, PAPER)
    text(im, (146, 76), "小电讲电路  /  驭者 · 卷一 03F", 38, BLUE, True)
    text(im, (145, 206), "只改一行，", 102, INK, True)
    text(im, (145, 348), "为什么整份文件都变了？", 83, INK, True)
    page(im, 175, 565, 710, 258, "api.conf", [("timeout", "30 → 60"), ("retries", "2")], BLUE, 33)
    page(im, 1035, 565, 710, 258, "upload.conf", [("timeout", "30"), ("mode", "safe")], ORANGE, 33)
    text(im, (153, 922), "读当前版本  ·  精确改一处  ·  写后查全文", 43, BLUE, True)
    make_pen = Image.open(PEN).convert("RGBA")
    make_pen.thumbnail((220, 300), Image.Resampling.LANCZOS)
    im.paste(make_pen, (1650, 740), make_pen)
    im.save(output / "cover.png")


def make_player(output: Path, data: dict) -> None:
    chapters, buttons = [], []
    for scene in data["scenes"]:
        seconds = scene["start_frame"] / FPS
        stamp = f"{int(seconds) // 60:02d}:{int(seconds) % 60:02d}"
        chapters.append(f"{stamp} {scene['title']}")
        buttons.append(f'<button type="button" data-time="{seconds:.6f}"><time>{stamp}</time> '
                       f'{html.escape(scene["title"])}</button>')
    rows = []
    for case in data["evidence"]["cases"]:
        result = case["result"]
        before = result.get("before") or "（新文件）"
        after = result["after"]
        rows.append(f'<tr><th>案例 {case["case"]}</th><td>{html.escape(case["label"])}</td>'
                    f'<td><code>{html.escape(str(result["status"]))}</code></td>'
                    f'<td><details><summary>查看前后内容</summary><h4>读取时</h4><pre>{html.escape(before)}</pre>'
                    f'<h4>操作后</h4><pre>{html.escape(after)}</pre></details></td></tr>')
    title = html.escape(data["title"])
    page_text = f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>小电讲电路 · 03F</title>
<style>*{{box-sizing:border-box}}body{{margin:0;background:#f6f0e4;color:#222b32;font:17px/1.65 system-ui,sans-serif}}
main{{max-width:1120px;margin:auto;padding:24px}}h1{{font-size:32px;line-height:1.3}}h2{{margin-top:1.5em}}
video{{width:100%;aspect-ratio:16/9;background:#222b32;border-radius:8px}}a{{color:#286c8c}}
.chapters{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}}button{{text-align:left;padding:8px 12px;
font:inherit;background:#fffcf5;color:#222b32;border:1px solid #aaa;border-radius:6px;cursor:pointer}}
button[aria-current="true"]{{background:#e2eef0;border-color:#286c8c}}time{{color:#286c8c;margin-right:.5em}}
table{{width:100%;border-collapse:collapse}}td,th{{border-bottom:1px solid #d8d0c3;padding:10px;text-align:left;vertical-align:top}}
pre{{white-space:pre-wrap;background:#222b32;color:#fffcf5;padding:12px;border-radius:6px;overflow-wrap:anywhere}}
:focus-visible{{outline:3px solid #286c8c;outline-offset:2px}}@media(max-width:600px){{main{{padding:14px}}h1{{font-size:25px}}.chapters{{grid-template-columns:1fr}}}}</style></head>
<body><main><p><strong>小电讲电路 · 驭者 · 卷一 03F</strong></p><h1>{title}</h1>
<video id="lesson" controls playsinline preload="metadata" poster="cover.png" src="{STEM}.mp4" aria-label="{title}"></video>
<p><a href="{STEM}.mp4">成片</a> · <a href="{STEM}.srt" download>字幕</a> · <a href="exercise.zip" download>离线练习</a> · <a href="chapters.txt">章节时间表</a></p>
<h2>本集目录</h2><nav class="chapters">{''.join(buttons)}</nav><p id="status" role="status" hidden></p>
<h2>本地练习</h2><p>解压后运行 <code>python exercise.py --case A</code> 或 <code>python exercise.py --test</code>。</p>
<p>只在练习目录的临时副本操作，不联网、不执行外部命令。答案默认收起：</p>
<details><summary>展开四份练习结果</summary><div style="overflow:auto"><table><thead><tr><th>案例</th><th>线索</th><th>结果</th><th>记录</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div></details><p>下一集：{html.escape(data['next'])}</p>
<p><a href="experiment.json">练习实跑数据</a> · <a href="validation.json">技术验证</a></p></main>
<script>const v=document.querySelector('#lesson'),bs=[...document.querySelectorAll('[data-time]')],s=document.querySelector('#status');
function mark(){{const a=bs.filter(b=>Number(b.dataset.time)<=v.currentTime+.005).at(-1);for(const b of bs)b.setAttribute('aria-current',String(b===a));}}
for(const b of bs)b.addEventListener('click',()=>{{const seek=()=>{{v.currentTime=Number(b.dataset.time);mark();}};
if(v.readyState)seek();else v.addEventListener('loadedmetadata',seek,{{once:true}});}});v.addEventListener('timeupdate',mark);
v.addEventListener('error',()=>{{s.hidden=false;s.textContent='视频暂时无法播放。';}});mark();</script></body></html>'''
    (output / "index.html").write_text(page_text, encoding="utf-8")
    (output / "chapters.txt").write_text("\n".join(chapters) + "\n", encoding="utf-8")


def package(output: Path, data: dict) -> None:
    with zipfile.ZipFile(output / "exercise.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for name in COURSE_FILES:
            archive.write(LESSON / name, name)
    make_cover(output)
    make_player(output, data)


def contact_sheets(output: Path, artwork: list[Artwork]) -> None:
    entries = []
    for art in artwork:
        scene = art.scene
        duration = scene["frames"] / FPS
        frames = sorted({0, round(min(2, duration * .12) * FPS),
                         *(min(scene["frames"] - 1, beat["start_frame"] if "start_frame" in beat else round(beat["start"] * FPS) + 24)
                           for beat in scene["beats"]),
                         min(scene["frames"] - 1, art.write_at + art.write_frames // 2), scene["frames"] - 1})
        chosen = [frames[round(i * (len(frames) - 1) / 5)] for i in range(6)]
        sheet = Image.new("RGB", (1440, 1300), PAPER)
        for index, frame in enumerate(chosen):
            image = art.draw(frame)
            x, y = index % 2 * 720, index // 2 * 432
            sheet.paste(image.resize((720, 405)), (x, y))
            text(sheet, (x + 12, y + 407), f"scene {scene['id']:02d} / {frame / FPS:.2f}s", 18, BLUE)
        name = f"contact-{scene['id']:02d}.jpg"
        sheet.save(output / name, quality=92)
        entries.append({"scene": scene["id"], "frames": chosen, "file": name})
    write_json(output / "samples.json", {"scenes": entries})


def verify(output: Path) -> dict:
    data = read_json(output / "manifest.json")
    target, scenes = output / f"{STEM}.mp4", data["scenes"]
    artwork = [Artwork(scene) for scene in scenes]
    starts = [scene["start_frame"] for scene in scenes]
    # Include representative motion and pen-writing frames without decoding every frame to RGB.
    points = set()
    for art in artwork:
        local = {0, art.scene["frames"] - 1, art.write_at + art.write_frames // 2}
        local.update(round(beat["start"] * FPS) + min(20, FPS) for beat in art.scene["beats"])
        local.update((first + last) // 2 for first, last, _ in art.strokes)
        points.update(art.scene["start_frame"] + frame for frame in local if frame < art.scene["frames"])
    count, pts_ok, size_ok, errors = 0, True, True, []
    with av.open(str(target)) as source:
        for frame in source.decode(video=0):
            pts_ok &= abs(float(frame.pts * frame.time_base) - count / FPS) < .001
            size_ok &= (frame.width, frame.height) == SIZE
            if count in points:
                index = max(0, bisect.bisect_right(starts, count) - 1)
                scene = scenes[index]
                local = count - scene["start_frame"]
                expected = np.asarray(artwork[index].draw(local), dtype=np.float32)
                actual = np.asarray(frame.to_image(), dtype=np.float32)
                errors.append(float(np.abs(actual - expected).mean()))
            count += 1
    decoded = np.frombuffer(subprocess.check_output([executable("ffmpeg"), "-v", "error", "-i", str(target),
        "-vn", "-ar", "48000", "-ac", "1", "-f", "s16le", "-"]), dtype="<i2")
    with wave.open(str(output / "narration.wav")) as audio:
        reference = np.frombuffer(audio.readframes(audio.getnframes()), dtype="<i2")
    shared = min(len(decoded), len(reference))
    correlation = float(np.corrcoef(decoded[:shared], reference[:shared])[0, 1])
    log = subprocess.run([executable("ffmpeg"), "-hide_banner", "-i", str(target), "-af",
        "loudnorm=I=-16:TP=-1.5:LRA=9:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True, check=True).stderr
    loudness = loudness_report(log)
    exercise_command = [sys.executable, "-X", "utf8", str(LESSON / "exercise.py")]
    tests = subprocess.run([*exercise_command, "--test"], cwd=ROOT, capture_output=True, text=True,
                           encoding="utf-8", check=True)
    with zipfile.ZipFile(output / "exercise.zip") as archive:
        names = set(archive.namelist())
        package_ok = names == set(COURSE_FILES)
        with tempfile.TemporaryDirectory(prefix="xiaodian-03f-package-") as temp:
            archive.extractall(temp)
            packaged_tests = subprocess.run([sys.executable, "-X", "utf8", "test_exercise.py"],
                cwd=temp, capture_output=True, text=True, encoding="utf-8")
            package_ok &= packaged_tests.returncode == 0 and packaged_tests.stderr.rstrip().endswith("OK")
    checks = {
        "video_frames_size_pts": count == data["frames"] and size_ok and pts_ok,
        "sampled_frames_match_artwork": len(errors) == len(points) and max(errors, default=999) < 4,
        "audio_tracks_and_loudness": correlation > .98 and abs(len(decoded) - len(reference)) < 2048 and
                                     abs(float(loudness["input_i"]) + 16) < 1 and float(loudness["input_tp"]) <= -1,
        "subtitles_match_word_boundaries": target.with_suffix(".srt").read_text(encoding="utf-8") == "\n".join(captions(data)),
        "exercise_tests_and_package": tests.stderr.rstrip().endswith("OK") and package_ok,
        "background_music_below_narration": data["audio_design"]["passed"],
        "offline_player_has_video_and_chapters": '<video id="lesson"' in (output / "index.html").read_text(encoding="utf-8") and
                                                 len((output / "chapters.txt").read_text(encoding="utf-8").splitlines()) == len(scenes),
        "source_and_delivery_hashes": all(digest(ROOT / path) == sha for path, sha in data["source_hashes"].items()) and
                                      all(digest(output / path) == sha for path, sha in data["delivery_hashes"].items()),
    }
    result = {"passed": all(checks.values()), "checks": checks, "frames": count, "sampled_frames": len(errors),
              "max_pixel_error": max(errors, default=None), "audio_correlation": correlation,
              "loudness": loudness, "exercise_test_output": tests.stderr,
              "subjective_listening": "pending"}
    write_json(output / "validation.json", result)
    print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)
    if not result["passed"]:
        raise RuntimeError("03F validation failed")
    return result


def build(output: Path) -> None:
    if any((output / name).exists() for name in ("manifest.json", "picture.mp4", f"{STEM}.mp4")):
        raise FileExistsError(f"Refusing to overwrite existing render in {output}")
    output.mkdir(parents=True, exist_ok=True)
    data = setup(output)
    artwork = [Artwork(scene) for scene in data["scenes"]]
    contact_sheets(output, artwork)
    normalize_audio(output, data)
    encode(output, data, artwork)
    subprocess.run([executable("ffmpeg"), "-n", "-v", "error", "-i", str(output / "picture.mp4"),
                    "-i", str(output / "narration.wav"), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", str(output / f"{STEM}.mp4")], check=True)
    (output / f"{STEM}.srt").write_text("\n".join(captions(data)), encoding="utf-8")
    data["captions"] = sum(len(scene["cues"]) for scene in data["scenes"])
    package(output, data)
    sources = [LESSON / name for name in COURSE_FILES]
    sources += [CHAPTER, PEN, FONT, Path(__file__)]
    sources += [Path(__file__).with_name(name + ".py") for name in (
        "build_filtering_lesson", "contract_audio", "lesson_soundtrack", "intro_lesson",
        "chat_pilot", "handdraw_overlay", "synthesize_narration", "prepare_narration",
        "visual_showcase", "command_package")]
    data["source_hashes"] = {str(path): digest(path) for path in sources}
    deliverables = [f"{STEM}.mp4", f"{STEM}.srt", "narration.wav", "cover.png", "exercise.zip",
                    "index.html", "chapters.txt", "experiment.json", "samples.json", "soundtrack-validation.json",
                    "voice/recordings.json", "narration/manifest.json"]
    deliverables += [row["file"] for row in read_json(output / "samples.json")["scenes"]]
    deliverables += ["voice/" + scene["audio_file"] for scene in data["scenes"]]
    data["delivery_hashes"] = {name: digest(output / name) for name in deliverables}
    data["output"] = f"{STEM}.mp4"
    data["video_sha256"] = digest(output / f"{STEM}.mp4")
    write_json(output / "manifest.json", data)
    verify(output)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    if args.verify_only:
        verify(args.output.resolve())
    else:
        build(args.output.resolve())


if __name__ == "__main__":
    main()
