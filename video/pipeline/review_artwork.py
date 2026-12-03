"""Draw the gateway handoff with moving receipts and retained pen strokes."""

from functools import lru_cache
import math

from PIL import Image, ImageDraw

from .build_file_tools_lesson import SIZE, stamp_small_pen
from .chat_pilot import BLUE, FPS, GREEN, INK, MUTED, ORANGE, RED, box, finish, text
from .handoff_artwork import PAPER, circle, draw_paths, offset_icon
from .handdraw_overlay import write_text
from .search_artwork import line_text


CREAM, EDGE = "#fff9ed", "#cdbd9e"
TINT = {BLUE: "#e9f2f3", GREEN: "#e6eee3", ORANGE: "#fcebcf", RED: "#f6e0d7"}
CARD_X = (157, 728, 1299)
MOTION = 21


@lru_cache(maxsize=10)
def desk(title):
    image = Image.new("RGB", SIZE, PAPER)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 30, 1080), fill="#ddcbaa")
    text(image, (109, 51), "小电讲电路", 40, BLUE, True)
    text(image, (1464, 64), "驭者 · 卷一 03N", 33, MUTED)
    line_text(image, (105, 125), title, 1692, 68, INK, True)
    draw.line((108, 241, 1811, 241), fill=EDGE, width=3)
    box(image, (108, 284, 1820, 774), "#e2d2b4", "#e2d2b4", radius=22)
    box(image, (101, 277, 1813, 767), CREAM, EDGE, radius=22)
    for x in range(124, 1810, 30):
        for y in range(298, 765, 30):
            draw.point((x, y), fill=EDGE)
    return image


def ticket(image, rect, title, note, color):
    x, y, width = rect
    box(image, (x + 4, y + 6, x + width + 4, y + 128), "#e5d6ba", "#e5d6ba", radius=14)
    box(image, (x, y, x + width, y + 122), TINT[color], color, radius=14)
    draw = ImageDraw.Draw(image)
    draw.rectangle((x + 12, y + 15, x + 17, y + 105), fill=color)
    line_text(image, (x + 35, y + 10), title, width - 62, 33, color, True)
    line_text(image, (x + 35, y + 56), note, width - 62, 43, INK, True)


def rail(x, y, width):
    return [(x, y + 2), (x + width * .47, y), (x + width, y + 2)]


def tick(x, y):
    return [(x, y), (x + 14, y + 13), (x + 40, y - 15)]


def ring(x, y, width, height):
    return [(x, y + height), (x, y), (x + width, y), (x + width, y + height), (x, y + height)]


class Artwork:
    def __init__(self, scene, evidence):
        self.scene = scene
        self.layout = scene["story"]["layout"]
        self.context = evidence["walkthrough"]
        cases = {case["case"]: case for case in evidence["cases"]}
        self.complete, self.cutoff = cases["A"], cases["B"]
        self.gateway = self.context["gateway"]
        self.upload = self.context["upload"]
        self.marks = self.pen_plan()
        self.beats = [round(beat["start"] * FPS) for beat in scene["beats"]]
        self.write_at = round(scene["writing_start"] * FPS)
        self.write_frames = min(5 * FPS, scene["frames"] - self.write_at - FPS // 2)
        self.pause_at = max(math.ceil(scene["duration"] * FPS), self.write_at + self.write_frames)
        self.strokes = []
        for start, limit, (_, paths) in zip(self.beats, self.beats[1:] + [self.write_at], self.marks, strict=True):
            end = min(start + 3 * FPS, limit - 2)
            if end - start < FPS // 2 or self.write_frames < FPS:
                raise ValueError(f"Not enough room for the pen in scene {scene['id']}")
            self.strokes.append((start, end, paths))

    def pen_plan(self):
        layout = self.layout
        if layout == "gate":
            return tuple((color, [circle(246, y, 23), rail(349, y + 44, 260)])
                         for color, y in zip((BLUE, BLUE, ORANGE), (377, 500, 623), strict=True))
        if layout == "file":
            return ((BLUE, [rail(223, 591, 381)]),
                    (ORANGE, [[(876, 487), (1025, 487)], [(997, 465), (1025, 487), (997, 510)]]),
                    (GREEN, [ring(1070, 494, 590, 96), tick(1664, 633)]))
        if layout == "routing":
            return ((BLUE, [rail(315, 636, 440)]),
                    (RED, [[(967, 512), (1073, 512)], [(1047, 492), (1073, 512), (1047, 532)]]),
                    (ORANGE, [[(958, 389), (958, 454)], [(958, 574), (958, 665)]]))
        if layout == "timeline":
            return ((ORANGE, [[(166, 474), (371, 474)], circle(404, 474, 33)]),
                    (BLUE, [[(438, 474), (923, 474)], circle(956, 474, 33), tick(938, 476)]),
                    (GREEN, [[(990, 474), (1481, 474)], circle(1514, 474, 33), tick(1495, 478)]))
        if layout == "handoff":
            return tuple((color, [rail(1248, y, 317)])
                         for y, color in zip((445, 563, 680), (BLUE, GREEN, ORANGE), strict=True))
        if layout == "answer":
            return ((RED, [rail(1334, 373, 340)]), (ORANGE, [rail(1248, 563, 317)]),
                    (GREEN, [rail(1248, 445, 317)]))
        if layout == "outro":
            return tuple((color, offset_icon(icon, x + 149, 343, 1.25))
                         for x, icon, color in zip(CARD_X, ("sheet", "bubble", "lens"), (BLUE, ORANGE, GREEN), strict=True))
        colors = (GREEN, ORANGE, RED) if layout == "prediction" else (BLUE, GREEN, BLUE)
        return tuple((color, [rail(x + 46, 549, 381)]) for x, color in zip(CARD_X, colors, strict=True))

    def slide(self, index, frame, travel=55):
        elapsed = max(0, frame - self.beats[index])
        remaining = 1 - min(elapsed, MOTION) / MOTION
        return round(travel * remaining ** 3)

    def opening(self, image, stage, frame):
        if self.layout == "prediction":
            labels = (("正式配置", f"读回 {self.cutoff['current_value']}"),
                      (f"{self.gateway} 号", "已请求停止"), (f"{self.upload} 号", "上传配置找不到"))
            heading, y = "暂停题 · 只看到第 2 格", 418
        else:
            labels = ((f"{self.gateway} 号工单", "网关检查"),
                      (self.context["config"], f"重试次数 {self.complete['written_value']}"),
                      ("检查进度", "正在收集日志"))
            heading, y = "交班桌 · 文件和检查分开记", 418
        text(image, (152, 316), heading, 37, INK, True)
        for index, (title, note) in enumerate(labels[:stage + 1]):
            x = CARD_X[index]
            ticket(image, (x, y - self.slide(index, frame), 459), title, note, self.marks[index][0])
        if self.layout == "prediction" and stage >= 2:
            draw = ImageDraw.Draw(image)
            for x, label in zip(CARD_X, ("配置", "退出和清理", "检查结果"), strict=True):
                box(image, (x, 590, x + 459, 682), CREAM, EDGE, radius=11)
                text(image, (x + 23, 616), label, 32, MUTED, True)
                draw.line((x + 223, 651, x + 424, 651), fill=EDGE, width=3)

    def gate(self, image, stage, frame):
        rows = (("工具候选", "读取文件"), ("调用参数", self.context["config"]), ("当轮许可", "读和改分别核对"))
        for index, ((heading, value), y) in enumerate(zip(rows, (331, 454, 577), strict=True)):
            visible = stage >= index
            color = self.marks[index][0] if visible else EDGE
            x = 310 + self.slide(index, frame) if visible else 310
            box(image, (x, y, x + 1280, y + 96), TINT.get(color, CREAM), color, radius=14)
            text(image, (351 + x - 310, y + 14), heading, 37, INK, True)
            if visible:
                text(image, (820 + x - 310, y + 16), value, 41, INK, True)
                text(image, (234, y + 28), str(index + 1), 28, color, True)

    def files(self, image, stage, frame):
        config = self.context["config"]
        for index, (x, title, value) in enumerate((
            (166, "修改前", self.complete["old_value"]), (1041, "写入后", self.complete["written_value"]),
        )):
            if index > stage:
                continue
            y = 375 - self.slide(index, frame, 32)
            box(image, (x, y, x + 702, y + 280), "#fffdf5", EDGE, radius=17)
            box(image, (x + 17, y + 15, x + 685, y + 91), "#ebe1ce", "#ebe1ce", radius=12)
            text(image, (x + 40, y + 29), config, 36, INK, True)
            text(image, (x + 480, y + 31), title, 32, BLUE, True)
            text(image, (x + 58, y + 126), f"retry_limit: {value}", 58, INK, True, True)
        if stage >= 2:
            text(image, (1081, 611), f"重新打开，还是 {self.complete['current_value']}", 40, GREEN, True)

    def route(self, image, stage, frame):
        for x, label, color in ((156, f"{self.gateway} 号 · 网关", BLUE), (1080, f"{self.upload} 号 · 上传", RED)):
            box(image, (x, 362, x + 682, 687), TINT[color], color, radius=19)
            text(image, (x + 24, 383), label, 42, color, True)
        if stage >= 0:
            ticket(image, (208 + self.slide(0, frame, 185), 472, 570), "进度", "正在收集日志", BLUE)
        if stage >= 1:
            ticket(image, (1130 - self.slide(1, frame, 328), 472, 562), "结果回条", "上传配置找不到", RED)
        if stage >= 2:
            text(image, (246, 594), "本轮检查继续", 38, BLUE, True)
            text(image, (1169, 594), "上传单独记失败", 38, RED, True)

    def timeline(self, image, stage, frame):
        events = {event["event"]: event for event in self.complete["events"]}
        draw = ImageDraw.Draw(image)
        draw.line((167, 474, 1720, 474), fill=EDGE, width=3)
        nodes = (("stop_request", "已发出", "停止请求"),
                 ("exit", "检查进程", "退出已确认"),
                 ("cleanup", self.context["temporary"], "临时文件已清"))
        for index, (x, (event, title, note)) in enumerate(zip((404, 956, 1514), nodes, strict=True)):
            color = self.marks[index][0] if stage >= index else MUTED
            text(image, (x - 62, 374), f"第 {events[event]['tick']} 格", 37, color, True)
            if stage >= index:
                ticket(image, (x - 211, 537 - self.slide(index, frame, 30), 422), title, note, color)

    def ledger(self, image, stage, frame):
        answer = self.layout == "answer"
        case = self.cutoff if answer else self.complete
        text(image, (168, 312), f"{self.gateway} 号 · 交接单", 40, INK, True)
        if answer and stage >= 0:
            x = 1294 - self.slide(0, frame, 300)
            box(image, (x, 311, x + 439, 365), TINT[RED], RED, radius=9)
            text(image, (x + 16, 316), f"{self.upload} 号 · 上传配置找不到", 31, RED, True)
        rows = (("正式配置", f"重试次数 {case['current_value']}"),
                ("进程和清理", "退出待确认 · 临时文件仍在" if answer else "检查已退出 · 临时文件已清"),
                ("检查结论", "待验证"))
        reveal = (2, 1, 2) if answer else (0, 1, 2)
        for (label, value), y, beat in zip(rows, (385, 503, 620), reveal, strict=True):
            visible = stage >= beat
            color = BLUE if visible else EDGE
            box(image, (166, y, 1745, y + 99), TINT[BLUE] if visible else CREAM, color, radius=11)
            text(image, (198, y + 19), label, 37, INK, True)
            if visible:
                text(image, (740 + self.slide(beat, frame), y + 18), value, 41, INK, True)
            else:
                ImageDraw.Draw(image).line((744, y + 64, 1130, y + 64), fill=EDGE, width=3)

    def next_chapter(self, image, stage, frame):
        labels = (("找编号", "这一张归谁"), ("看回条", "哪步有记录"), ("查现场", "文件留了什么"))
        for index, (title, note) in enumerate(labels[:stage + 1]):
            ticket(image, (CARD_X[index], 521 - self.slide(index, frame), 459), title, note, self.marks[index][0])
        if frame >= self.write_at:
            text(image, (166, 689), "第 4 章 · 权限管线", 33, ORANGE, True)

    def draw(self, frame):
        image = desk(self.scene["title"]).copy()
        stage = sum(frame >= start for start in self.beats) - 1
        draw_board = {
            "desk": self.opening, "gate": self.gate, "file": self.files, "routing": self.route,
            "timeline": self.timeline, "handoff": self.ledger, "prediction": self.opening,
            "answer": self.ledger, "outro": self.next_chapter,
        }[self.layout]
        draw_board(image, stage, frame)
        for index, (start, end, paths) in enumerate(self.strokes[:stage + 1]):
            progress = min(1, (frame - start) / (end - start))
            point = draw_paths(image, paths, self.marks[index][0], progress, width=7)
            if point and progress < 1:
                stamp_small_pen(image, point)
        if frame >= self.write_at:
            progress = min(1, (frame - self.write_at) / self.write_frames)
            point = write_text(image, self.scene["story"]["takeaway"], (158, 798), 57, BLUE, progress)
            if point and progress < 1:
                stamp_small_pen(image, point)
        if self.layout == "prediction" and frame >= self.pause_at:
            progress = (self.scene["frames"] - frame) / (self.scene["frames"] - self.pause_at)
            draw = ImageDraw.Draw(image)
            draw.line((155, 727, 1758, 727), fill=EDGE, width=7)
            draw.line((155, 727, 155 + 1603 * progress, 727), fill=ORANGE, width=7)
        return finish(image, self.scene, frame / FPS)

    def frames_with_changes(self):
        last = self.scene["frames"] - 1
        points = {0, last}
        for start, end, _ in self.strokes:
            points.update(range(start, max(end, start + MOTION) + 1))
        points.update(range(self.write_at, self.write_at + self.write_frames + 1))
        for cue in self.scene["cues"]:
            points.update(math.ceil(time * FPS) for time in (cue["start"], cue["end"] + .08))
        if self.layout == "prediction":
            points.update(range(self.pause_at, last))
        return {point for point in points if 0 <= point <= last}


def cover(target, evidence):
    image = Image.new("RGB", SIZE, PAPER)
    text(image, (119, 87), "小电讲电路   /   驭者 · 卷一 03N", 45, BLUE, True)
    text(image, (109, 259), "工具跑到一半，", 100, INK, True)
    text(image, (109, 412), "怎么交接？", 114, INK, True)
    text(image, (119, 724), "第 3 章回看   ·   填一张网关交接单", 43, BLUE, True)
    box(image, (1126, 211, 1793, 848), CREAM, EDGE, radius=28)
    case = next(case for case in evidence["cases"] if case["case"] == "A")
    for y, title, note, color in (
        (280, "正式配置", f"读回 {case['current_value']}", BLUE),
        (460, "检查进程", "已退出", GREEN),
        (640, "验收结果", "待验证", ORANGE),
    ):
        ticket(image, (1190, y, 539), title, note, color)
    point = draw_paths(image, [rail(1217, 793, 375)], BLUE, .81, width=9)
    stamp_small_pen(image, point)
    image.save(target)
