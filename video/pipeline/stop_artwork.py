"""Draw the stop timeline, receipt scope, and remaining files for 03M."""

from functools import lru_cache
import math

from PIL import Image, ImageDraw

from .build_file_tools_lesson import SIZE, stamp_small_pen
from .chat_pilot import BLUE, FPS, INK, MUTED, ORANGE, box, finish, text
from .handoff_artwork import PAPER, circle, draw_paths, offset_icon
from .handdraw_overlay import write_text
from .search_artwork import line_text


CREAM = "#fff9ec"
EDGE = "#cdbd9e"
RED = "#a13e36"
TINTS = {BLUE: "#e9f2f1", ORANGE: "#fdefd6", RED: "#f6e0d7"}


def check(x, y):
    return [(x, y), (x + 14, y + 13), (x + 39, y - 17)]


def underline(x, y, width):
    return [(x, y + 3), (x + width * .46, y), (x + width, y + 2)]


def paper_card(im, x, y, width, heading, detail, color):
    box(im, (x + 4, y + 6, x + width + 4, y + 128), "#e5d6bb", "#e5d6bb", radius=14)
    box(im, (x, y, x + width, y + 122), TINTS[color], color, radius=14)
    line_text(im, (x + 21, y + 11), heading, width - 42, 32, color, True)
    line_text(im, (x + 21, y + 59), detail, width - 42, 38, INK, True)


@lru_cache(maxsize=10)
def board(title):
    im = Image.new("RGB", SIZE, PAPER)
    draw = ImageDraw.Draw(im)
    draw.rectangle((0, 0, 24, 1080), fill="#ddcbaa")
    text(im, (109, 51), "小电讲电路", 40, BLUE, True)
    text(im, (1460, 64), "驭者 · 卷一 03M", 33, MUTED)
    line_text(im, (103, 128), title, 1682, 69, INK, True)
    draw.line((105, 245, 1813, 245), fill="#bfb091", width=3)
    box(im, (109, 291, 1822, 766), "#e1d3b8", "#e1d3b8", radius=18)
    box(im, (101, 282, 1814, 757), CREAM, EDGE, radius=18)
    for x in range(132, 1790, 28):
        for y in range(307, 737, 28):
            draw.point((x, y), fill="#dccdab")
    return im


def numbered(im, x, y, number, color):
    text(im, (x - 12, y - 22), str(number), 29, color, True)


class Artwork:
    def __init__(self, scene, evidence):
        self.scene = scene
        self.layout = scene["story"]["layout"]
        self.work = evidence["walkthrough"]
        self.case_c = next(case for case in evidence["cases"] if case["case"] == "C")
        self.case_d = next(case for case in evidence["cases"] if case["case"] == "D")
        self.beats = [round(beat["start"] * FPS) for beat in scene["beats"]]
        self.write_at = round(scene["writing_start"] * FPS)
        self.write_frames = min(5 * FPS, scene["frames"] - self.write_at - 20)
        self.pause_at = max(math.ceil(scene["duration"] * FPS), self.write_at + self.write_frames)
        self.marks = self.illustrations()
        self.strokes = []
        for start, limit, (_, paths) in zip(self.beats, self.beats[1:] + [self.write_at], self.marks, strict=True):
            end = min(start + 4 * FPS, limit - 3)
            if end - start < FPS // 2 or self.write_frames < FPS:
                raise ValueError(f"Insufficient drawing time in scene {scene['id']}")
            self.strokes.append((start, end, paths))

    def illustrations(self):
        layout = self.layout
        if layout in ("hook", "prediction", "answer"):
            a, b, c = (412, 957, 1500)
            last = [circle(c, 464, 29)]
            if layout != "hook":
                last = [circle(c, 464, 29), [(c - 11, 453), (c + 11, 475)], [(c + 11, 453), (c - 11, 475)]]
            return (
                (ORANGE, [[(157, 464), (a - 30, 464)], circle(a, 464, 29)]),
                (BLUE, [[(a + 30, 464), (b - 30, 464)], circle(b, 464, 29)]),
                (BLUE if layout == "hook" else RED, [[(b + 30, 464), (c - 30, 464)], *last]),
            )
        if layout == "branch":
            return (
                (ORANGE, [[(303, 550), (516, 550), (516, 439), (670, 439)],
                          [(516, 550), (516, 644), (670, 644)], circle(275, 550, 26)]),
                (BLUE, [[(1100, 439), (1328, 439)], check(1366, 440)]),
                (BLUE, [[(1100, 644), (1328, 644)], check(1366, 645)]),
            )
        if layout == "request":
            return (
                (ORANGE, [[(163, 532), (442, 532)], circle(473, 532, 30)]),
                (BLUE, [[(x, 532), (x + 17, 532)] for x in range(506, 1138, 33)]),
                (ORANGE, [underline(1190, 690, 360), *offset_icon("clock", 1452, 411, .76)]),
            )
        colors = {
            "exit": (ORANGE, BLUE, BLUE),
            "cleanup": (BLUE, ORANGE, BLUE),
            "files": (BLUE, ORANGE, BLUE),
            "report": (ORANGE, BLUE, BLUE),
        }[layout]
        kinds = {
            "exit": ("sheet", "lens", "check"),
            "cleanup": ("check", "sheet", "folder"),
            "files": ("sheet", "folder", "lens"),
            "report": ("stop", "check", "notebook"),
        }[layout]
        return tuple(
            (color, [*offset_icon(kind, x + 144, 385, 1.36), underline(x + 32, 660, 398)])
            for x, color, kind in zip((175, 724, 1273), colors, kinds, strict=True)
        )

    def timeline(self, im, stage):
        layout = self.layout
        solved = layout == "answer"
        req_at = next(row["tick"] for row in self.case_c["events"] if row["event"] == "request")
        exit_at = self.case_c["events"][2]["tick"]
        cleanup_at = self.case_c["events"][-1]["tick"]
        if layout == "hook":
            headings = (f"第 {req_at} 格", f"第 {exit_at} 格", f"第 {cleanup_at} 格")
            labels = ("停止请求", "进程退出", "清理回条")
            title = f"{self.work['call']} 号 · 网关检查"
        else:
            headings = tuple(f"第 {event['tick']} 格" for event in self.case_d["events"][2:])
            labels = ("外层退出", "检查进程退出", "清理失败")
            title = f"案例 D · 第 {req_at} 格已发停止请求"
        text(im, (154, 317), title, 35, INK, True)
        for index, (x, heading, label) in enumerate(zip((412, 957, 1500), headings, labels, strict=True)):
            visible = stage >= (0 if solved and index == 1 else index)
            color = self.marks[index][0]
            text(im, (x - 68, 393), heading, 34, INK if visible else MUTED, True)
            details = ("已发出", "已确认", "接着查") if layout == "hook" else (
                "外层已退", "范围已核对", "临时文件仍在")
            paper_card(im, x - 214, 528, 428, label if visible else "回条槽位",
                       details[index] if visible else "等待回条", color if visible else BLUE)
        if solved and stage >= 2:
            value = self.case_d["value"]
            text(im, (170, 692), f"{self.work['temporary']} 仍在     {self.work['config']} 读到 {value}", 34, INK, True)

    def branches(self, im, stage):
        text(im, (155, 316), "同一张工单，两条进程记录", 34, INK, True)
        box(im, (169, 476, 389, 519), TINTS[ORANGE], ORANGE, radius=9)
        text(im, (190, 478), "启动检查", 30, ORANGE, True)
        for index, (title, y, tick) in enumerate((("外层启动器", 380, 3), ("检查进程", 585, 4)), 1):
            if stage >= 0:
                paper_card(im, 685, y, 398, title, "独立退出记录", BLUE)
            line_text(im, (1438, y + 66), f"第 {tick} 格已退出" if stage >= index else "待确认",
                      290, 33, BLUE if stage >= index else MUTED, True)

    def request(self, im, stage):
        text(im, (152, 321), f"工单 {self.work['call']} · 只查看第 2 格", 35, INK, True)
        numbered(im, 473, 455, 2, ORANGE)
        numbered(im, 1168, 455, 3, MUTED)
        if stage >= 0:
            text(im, (354, 583), "停止请求已发", 38, ORANGE, True)
        if stage >= 1:
            draw = ImageDraw.Draw(im)
            draw.ellipse((1139, 503, 1197, 561), outline=EDGE, width=4)
            text(im, (1084, 583), "暂无回条", 37, MUTED, True)
        if stage >= 2:
            text(im, (1190, 634), "等待退出确认", 36, INK, True)

    def cards(self, im, stage, writing):
        case = self.case_c
        work = self.work
        value = case["value"]
        labels = {
            "exit": (("退出回条", "第 3 格收到"), ("对上编号", f"{work['call']} 号 · 工具进程"),
                     ("退出范围", "该进程已退出")),
            "cleanup": (("退出回条", "工具已退出"), ("目录复查", f"{work['temporary']} 仍在"),
                        ("清理回条", f"{work['temporary']} 已移除")),
            "files": ((work["config"], f"重试次数 3 → {value}"), (work["temporary"], "只移除临时文件"),
                      ("重新读正式配置", f"重试次数仍是 {value}")),
            "report": (("第 2 格", "已请求停止"), ("第 3 格", "工具进程退出"), ("第 4 格", "已移除临时文件")),
        }[self.layout]
        for index, (heading, detail) in enumerate(labels[:stage + 1]):
            paper_card(im, 175 + index * 549, 523, 459, heading, detail, self.marks[index][0])
        if self.layout == "report" and writing:
            text(im, (173, 695), f"正式配置读到 {value}，检查尚无结果", 35, BLUE, True)

    @lru_cache(maxsize=9)
    def background(self, stage, writing):
        im = board(self.scene["title"]).copy()
        if self.layout in ("hook", "prediction", "answer"):
            self.timeline(im, stage)
        elif self.layout == "branch":
            self.branches(im, stage)
        elif self.layout == "request":
            self.request(im, stage)
        else:
            self.cards(im, stage, writing)
        for color, paths in self.marks[:max(0, stage)]:
            draw_paths(im, paths, color, width=8)
        return im

    def draw(self, frame):
        stage = sum(frame >= start for start in self.beats) - 1
        im = self.background(stage, frame >= self.write_at).copy()
        if stage >= 0:
            start, end, paths = self.strokes[stage]
            progress = min(1, (frame - start) / (end - start))
            tip = draw_paths(im, paths, self.marks[stage][0], progress, 8)
            if tip and progress < 1:
                stamp_small_pen(im, tip)
        if frame >= self.write_at:
            progress = min(1, (frame - self.write_at) / self.write_frames)
            tip = write_text(im, self.scene["story"]["takeaway"], (158, 804), 58, BLUE, progress)
            if tip and progress < 1:
                stamp_small_pen(im, tip)
        if self.layout == "prediction" and frame >= self.pause_at:
            text(im, (1482, 695), "暂停，写下交接单", 32, BLUE, True)
            remaining = 1 - ((frame - self.pause_at) // 3 * 3) / (self.scene["frames"] - self.pause_at)
            ImageDraw.Draw(im).line((1486, 740, 1486 + 266 * remaining, 740), fill=BLUE, width=6)
        return finish(im, self.scene, frame / FPS)

    def frames_with_changes(self):
        last = self.scene["frames"] - 1
        points = {0, last}
        for start, end, _ in self.strokes:
            points.update(range(start, end + 1))
        points.update(range(self.write_at, self.write_at + self.write_frames + 1))
        for cue in self.scene["cues"]:
            points.update(math.ceil(t * FPS) for t in (cue["start"], cue["end"] + .08))
        if self.layout == "prediction":
            points.update(range(self.pause_at, last, 3))
        return {point for point in points if 0 <= point <= last}


def cover(target, evidence):
    im = Image.new("RGB", SIZE, PAPER)
    text(im, (125, 86), "小电讲电路  /  驭者 · 卷一 03M", 43, BLUE, True)
    text(im, (111, 238), "按了停止，", 110, INK, True)
    text(im, (111, 393), "怎么确认已退出？", 99, INK, True)
    text(im, (119, 668), "画一条时间轴，核对三张回条", 48, BLUE, True)
    box(im, (1090, 220, 1780, 827), CREAM, EDGE, radius=26)
    for index, (y, label, color) in enumerate(zip((348, 515, 682),
            ("停止请求", "进程退出", "清理结果"), (ORANGE, BLUE, BLUE), strict=True), 2):
        if index > 2:
            draw_paths(im, [[(1200, y - 127), (1200, y - 40)]], BLUE, width=8)
        draw_paths(im, [circle(1200, y, 38)], color, width=8)
        numbered(im, 1200, y, index, color)
        text(im, (1280, y - 34), label, 52, INK, True)
    tip = draw_paths(im, [underline(1271, 751, 317)], BLUE, .76, 9)
    stamp_small_pen(im, tip)
    im.save(target)
