"""Scene artwork and timing for the command-execution lesson."""

from functools import lru_cache
import math

from PIL import Image, ImageDraw

from .chat_pilot import BLUE, FPS, GREEN, INK, LINE, MUTED, ORANGE, PAPER, RED, WHITE
from .chat_pilot import arrow, box, finish, text
from .handdraw_overlay import partial_paths, stamp_pen, write_text

SIZE = (1920, 1080)
ACCENT = (BLUE, ORANGE, GREEN, RED, ORANGE, BLUE, GREEN, BLUE)
BOOK_PATHS = tuple(
    ((x, y + 3), (x, 507), (x + 69, 507), (x + 69, y + 3), (x, y + 3))
    for i in range(5) for x, y in [(220 + 105 * i, 327 + i % 2 * 13)]
)
MOTION = {
    "route": ("output", 1.4), "compare": ("cwd", 1.8),
    "streams": ("exit", 1.6), "rules": ("boundary", 1.4),
}
STROKES = {
    "shop": (
        *(("opening", path) for path in BOOK_PATHS),
        ("question", ((1033, 464), (1200, 466), (1285, 460))),
        ("folders", ((226, 702), (354, 706), (427, 702))),
        ("folders", ((1098, 702), (1230, 706), (1295, 702))),
    ),
    "route": (
        ("input", ((201, 389), (377, 389), (458, 386))),
        ("state", ((518, 750), (721, 751), (790, 747))),
    ),
    "compare": (
        ("current", ((202, 536), (302, 538), (337, 534))),
        ("archive", ((1064, 536), (1163, 538), (1198, 534))),
    ),
    "streams": (
        ("note", ((201, 539), (300, 539), (334, 535))),
        ("missing", ((1025, 487), (1124, 488), (1158, 484))),
    ),
    "timeout": (
        ("partial", ((885, 746), (1055, 748), (1120, 744))),
        ("scope", ((217, 794), (530, 796), (735, 791))),
    ),
    "rules": (
        ("gate", ((206, 597), (363, 599), (465, 595))),
        ("ui", ((1285, 597), (1440, 599), (1510, 595))),
    ),
    "exercise": (
        ("place", ((180, 696), (393, 697), (574, 692))),
        ("result", ((1010, 696), (1209, 697), (1355, 692))),
    ),
    "review": (
        ("b", ((304, 451), (413, 452), (449, 448))),
        ("d", ((656, 638), (741, 640), (772, 636))),
    ),
}


def folder(image, x, y, name, note, color):
    d = ImageDraw.Draw(image)
    d.rounded_rectangle((x, y, x + 240, y + 82), 13, fill=WHITE, outline=color, width=4)
    d.rounded_rectangle((x, y + 39, x + 570, y + 218), 13, fill=WHITE, outline=color, width=4)
    text(image, (x + 24, y + 4), name, 28, color, True)
    text(image, (x + 32, y + 74), "ledger.txt", 39, INK, mono=True)
    text(image, (x + 34, y + 140), note, 30, MUTED)


def terminal(image, x, y, width, title, lines, color):
    height = 88 + 52 * len(lines)
    box(image, (x, y, x + width, y + height), INK, INK, radius=15)
    d = ImageDraw.Draw(image)
    for i, dot in enumerate(("#ee8a75", "#f5c76d", "#72c9aa")):
        d.ellipse((x + 26 + 25 * i, y + 26, x + 38 + 25 * i, y + 38), fill=dot)
    text(image, (x + 115, y + 15), title, 27, color, True)
    for i, (name, value) in enumerate(lines):
        text(image, (x + 28, y + 69 + 52 * i), name, 25, "#c1cbd3", mono=True)
        text(image, (x + 252, y + 65 + 52 * i), value, 30, WHITE, mono=value.isascii())


def memo(image, x, y, title, note, color=BLUE, width=440):
    box(image, (x, y, x + width, y + 103), WHITE, color, radius=8, width=2)
    text(image, (x + 20, y + 9), title, 31, color, True)
    text(image, (x + 20, y + 54), note, 26, INK)


class Artwork:
    """Keep static artwork separate from effects and burnt-in captions."""

    def __init__(self, scene, evidence):
        self.scene = scene
        self.layout = scene["story"]["layout"]
        self.records = {row["case"]: row for row in evidence}
        self.beats = {beat["key"]: round(beat["start"] * FPS) for beat in scene["beats"]}
        self.write_at = round(scene["writing_start"] * FPS)
        self.write_frames = min(4 * FPS, scene["frames"] - self.write_at - 5)
        if self.write_frames < FPS:
            raise ValueError(f"Not enough time to write scene {scene['id']}")
        self.color = ACCENT[scene["id"] - 1]
        if self.layout == "timeout":
            end = self.beats["deadline"]
            self.motion_at = max(self.beats["running"], end - 2 * FPS)
            self.motion_end = end
        elif self.layout in MOTION:
            key, seconds = MOTION[self.layout]
            self.motion_at = self.beats[key]
            self.motion_end = self.motion_at + round(seconds * FPS)
        else:
            self.motion_at = self.motion_end = 0
        paths_by_beat = {}
        for key, path in STROKES[self.layout]:
            paths_by_beat.setdefault(key, []).append(path)
        self.strokes = []
        for key, paths in paths_by_beat.items():
            start = round(.2 * FPS) if key == "opening" else self.beats[key]
            next_beat = min([self.write_at] + [value for value in self.beats.values() if value > start])
            end = min(start + round((3.5 if key == "opening" else 2.4) * FPS), next_beat - 2)
            if end <= start:
                raise ValueError(f"No drawing time for {self.layout}: {key}")
            self.strokes.append((start, end, paths))

    def frames_with_changes(self):
        """Encode a new still only when the visible state changes."""
        scene = self.scene
        frames = {0, scene["frames"] - 1, *self.beats.values()}
        for cue in scene["cues"]:
            frames.update(math.ceil(second * FPS) for second in (cue["start"], cue["end"] + .08))
        frames.update(range(self.write_at, self.write_at + self.write_frames + 1))
        frames.update(range(self.motion_at, self.motion_end + 1))
        for start, end, _ in self.strokes:
            frames.update(range(start, end + 1))
        if self.layout == "exercise":
            frames.update(range(math.ceil(scene["duration"] * FPS), scene["frames"], 3))
        return sorted(frame for frame in frames if 0 <= frame < scene["frames"])

    @lru_cache(maxsize=10)
    def base(self, visible):
        image = Image.new("RGB", SIZE, PAPER)
        d = ImageDraw.Draw(image)
        color, layout = self.color, self.layout
        a, b, c, wait = (self.records[key] for key in "ABCD")
        d.rectangle((0, 0, 16, 1080), fill=color)
        text(image, (145, 52), "小电讲电路", 34, BLUE, True)
        text(image, (1290, 62), "驭者 · 卷一 03E  命令执行", 27, MUTED)
        text(image, (145, 120), self.scene["title"], 61, INK, True)
        for i, beat in enumerate(self.scene["beats"]):
            x = 147 + i * 384
            fill = color if beat["key"] in visible else MUTED
            d.line((x, 270, x + 350, 270), fill=fill if beat["key"] in visible else LINE, width=4)
            if beat["key"] in visible:
                text(image, (x, 221), beat["label"], 26, fill, True)

        if layout == "shop":
            count = int(a["stdout"].split("=")[1])
            for i in range(count):
                x = 220 + 105 * i
                y = 327 + (i % 2) * 13
                ink = (BLUE, GREEN, ORANGE)[i % 3]
                box(image, (x, y, x + 69, 508), WHITE, LINE, radius=6, width=2)
                d.line((x + 17, y + 7, x + 17, 499), fill=ink, width=4)
                d.line((x + 28, y + 28, x + 56, y + 28), fill=ink, width=3)
            d.line((200, 508, 782, 508), fill=INK, width=7)
            text(image, (226, 514), f"刚盘完：{count} 本", 38, GREEN, True)
            if "question" in visible:
                reported = b["stdout"].split("=")[1]
                memo(image, 1000, 365, "助手回执", f"显示剩 {reported} 本", ORANGE, 665)
            if "folders" in visible:
                folder(image, 200, 572, "当天 / current", "这次想查的账", BLUE)
                folder(image, 1070, 572, "旧账 / archive", "同名文件，数字不同", ORANGE)
            if "origin" in visible:
                arrow(image, (815, 697), (1025, 697), ORANGE)
        elif layout == "route":
            if "input" in visible:
                terminal(image, 178, 337, 620, "发出的调用单", [
                    ("program", "Python"), ("args", "ledger.py read"), ("cwd", a["cwd"]),
                ], "#8fdce5")
            if "output" in visible:
                terminal(image, 1090, 337, 650, "收到的回执", [
                    ("stdout", a["stdout"]), ("stderr", a["stderr"]), ("exit code", str(a["exit_code"])),
                ], "#8fdce5")
                arrow(image, (828, 457), (1052, 457), BLUE)
            if "state" in visible:
                memo(image, 495, 654, "单独记结束方式", "已退出 / 未启动 / 超时", GREEN, 920)
        elif layout == "compare":
            for x, key, row, hue in ((178, "current", a, BLUE), (1040, "archive", b, ORANGE)):
                if key in visible:
                    lines = [("argv", " ".join(row["argv_display"])), ("cwd", row["cwd"]),
                             ("stdout", row["stdout"])]
                    if "exit" in visible:
                        lines.append(("exit code", str(row["exit_code"])))
                    terminal(image, x, 360, 700, "当天目录" if key == "current" else "归档目录", lines, "#f9cb7c")
                    if "cwd" in visible:
                        memo(image, x, 685, "相对路径的起点", row["cwd"] + "/ledger.txt", hue, 700)
        elif layout == "streams":
            if "normal" in visible:
                lines = [("stdout", a["stdout"])]
                if "note" in visible:
                    lines += [("stderr", a["stderr"]), ("exit code", str(a["exit_code"]))]
                terminal(image, 178, 362, 740, "案例 A · 账本存在", lines, "#a3e0bb")
            if "missing" in visible:
                lines = [("stdout", c["stdout"]), ("stderr", c["stderr"])]
                if "exit" in visible:
                    lines.append(("exit code", str(c["exit_code"])))
                terminal(image, 1002, 362, 740, "案例 C · 缺文件", lines, "#ffae9d")
                memo(image, 1002, 675, "读到数量了吗？", "读到进度文字，还没有数量", RED, 740)
        elif layout == "timeout":
            if "running" in visible:
                text(image, (220, 343), "案例 D · 等待窗口", 37, INK, True)
                d.rounded_rectangle((220, 449, 1660, 492), 16, fill=LINE)
                d.line((1660, 432, 1660, 507), fill=RED, width=5)
                text(image, (221, 506), "启动", 26, MUTED)
                text(image, (1483, 506), "2 秒等待上限", 27, RED, True)
                text(image, (220, 560), "等待示意，不计读取进度", 27, MUTED)
            if "deadline" in visible:
                d.rounded_rectangle((220, 449, 1660, 492), 16, fill=ORANGE)
                memo(image, 220, 616, "超时", "没有正常退出码", RED, 570)
            if "partial" in visible:
                terminal(image, 872, 600, 790, "有局部输出，未返回数量", [("stdout", wait["stdout"])], "#f9cb7c")
            if "scope" in visible:
                text(image, (220, 752), "真实任务还要核对进程树与已发生的动作", 28, MUTED)
        elif layout == "rules":
            for i, (key, label, tip, hue) in enumerate((
                ("gate", "许可", "这一次允许启动吗？", BLUE),
                ("boundary", "运行范围", "启动后能接触哪些文件？", GREEN),
                ("ui", "界面提示", "这条记录怎么展示？", ORANGE),
            )):
                if key in visible:
                    x = 177 + i * 540
                    box(image, (x, 393, x + 475, 636), WHITE, hue, radius=14, width=3)
                    text(image, (x + 30, 435), f"0{i+1}", 52, hue, True, True)
                    text(image, (x + 137, 431), label, 43, hue, True)
                    text(image, (x + 33, 539), tip, 30, INK)
            if "ui" in visible:
                text(image, (205, 708), "本课执行固定程序，未搭实际沙盒", 30, MUTED)
        elif layout == "exercise":
            if "cases" in visible:
                for i, key in enumerate("ABCD"):
                    memo(image, 180 + i % 2 * 825, 339 + i // 2 * 135, f"案例 {key}",
                         f"python exercise.py --case {key}", BLUE, 735)
            if "place" in visible:
                text(image, (185, 647), "① 工作目录  ② 结束方式", 33, GREEN, True)
            if "result" in visible:
                text(image, (1010, 647), "③ 两路输出与退出码", 33, BLUE, True)
        elif layout == "review":
            for i, (row, verdict) in enumerate(zip((a, b, c, wait), (
                "查的是当天账", "先核对工作目录", "盘点没完成：找不到文件", "只得到开头，没有数量",
            ), strict=True)):
                if row["case"].lower() in visible:
                    y = 308 + i * 94
                    hue = GREEN if i == 0 else (ORANGE if i == 1 else RED)
                    d.line((180, y + 73, 1730, y + 73), fill=LINE, width=2)
                    text(image, (195, y + 8), row["case"], 43, hue, True, True)
                    text(image, (306, y + 11), row["cwd"], 34, INK, mono=True)
                    code = "超时" if row["exit_code"] is None else f"退出码 {row['exit_code']}"
                    text(image, (660, y + 10), code, 33, hue, True)
                    text(image, (1045, y + 12), verdict, 34, INK)
            if "d" in visible:
                text(image, (196, 714), "下一集 03F · 读、改、写文件", 30, BLUE, True)
        return image

    def draw(self, frame):
        scene = self.scene
        visible = tuple(key for key, start in self.beats.items() if start <= frame)
        image = self.base(visible).copy()
        d = ImageDraw.Draw(image)
        if self.motion_at <= frame < self.motion_end:
            p = (frame - self.motion_at) / (self.motion_end - self.motion_at)
            if self.layout == "route":
                x = 835 + 212 * p
                d.rounded_rectangle((x - 18, 437, x + 18, 475), 5, fill=WHITE, outline=BLUE, width=3)
                d.line((x - 9, 449, x + 9, 449), fill=BLUE, width=3)
            elif self.layout == "timeout":
                d.rounded_rectangle((220, 449, 220 + max(4, 1440 * p), 492), 16, fill=ORANGE)
            else:
                stroke = 3 + round(4 * math.sin(math.pi * p))
                region = {"compare": (1031, 677, 1747, 794), "streams": (1229, 519, 1288, 576),
                          "rules": (716, 383, 1200, 646)}[self.layout]
                d.rounded_rectangle(region, 8, outline=self.color, width=stroke)
        tip = None
        for start, end, paths in self.strokes:
            if frame < start:
                continue
            progress = min(1, (frame - start) / (end - start))
            strokes, point = partial_paths(paths, progress)
            ink = "#b9eee4" if self.layout in {"route", "compare", "streams"} and start != self.beats.get("state") else self.color
            for stroke in strokes:
                d.line(stroke, fill=ink, width=5)
            if point and progress < 1:
                tip = point
        if frame >= self.write_at:
            p = min(1, (frame - self.write_at) / self.write_frames)
            point = write_text(image, scene["story"]["takeaway"], (215, 817), 42, BLUE, p)
            if point and p < 1:
                tip = point
        if tip:
            stamp_pen(image, tip, angle=90)
        if self.layout == "exercise" and frame >= math.ceil(scene["duration"] * FPS):
            remaining = (scene["frames"] - frame) / (scene["frames"] - math.ceil(scene["duration"] * FPS))
            d.line((186, 990, 186 + 1548 * remaining, 990), fill=GREEN, width=5)
        return finish(image, scene, frame / FPS)
