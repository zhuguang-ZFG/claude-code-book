"""Draw 04C's directory comparison, permission trace, and execution receipts."""

from functools import lru_cache
import math

from PIL import Image, ImageDraw

from .build_file_tools_lesson import SIZE, stamp_small_pen
from .chat_pilot import BLUE, FPS, GREEN, INK, MUTED, ORANGE, RED, box, finish, text
from .handdraw_overlay import write_text
from .handoff_artwork import ICONS, PAPER, draw_paths
from .permission_artwork import arrow, terminal
from .review_artwork import CREAM, EDGE, TINT, rail, ring, ticket
from .rule_cards_artwork import rule_card
from .search_artwork import line_text


MARKS = {
    "opening": ((BLUE, [rail(650, 452, 280)]), (BLUE, [rail(310, 626, 218), rail(1190, 626, 241)]),
                (ORANGE, [ring(1041, 653, 700, 74)])),
    "rules": ((BLUE, [rail(207, 428, 459)]), (BLUE, arrow(822, 466, 1006)),
              (ORANGE, [ring(1039, 528, 691, 123)])),
    "preview": ((BLUE, [rail(308, 451, 238)]), (GREEN, [ring(172, 531, 665, 123)]),
                (GREEN, arrow(858, 589, 1026)),),
    "archive": ((BLUE, [rail(308, 451, 245)]), (ORANGE, [rail(493, 635, 252)]),
                (ORANGE, arrow(857, 591, 1026))),
    "modes": ((BLUE, [rail(568, 370, 228)]), (ORANGE, [rail(1254, 508, 223)]),
              (RED, [ring(1025, 544, 706, 123)])),
    "prediction": ((BLUE, [rail(307, 453, 238)]), (GREEN, [rail(211, 641, 295)]),
                   (ORANGE, [ring(1019, 515, 711, 112)])),
    "answer": ((BLUE, [rail(208, 468, 239)]), (RED, [rail(1084, 572, 393)]),
               (RED, arrow(1083, 648, 843, -1))),
    "recap": tuple((color, [rail(x + 34, 599, 310)])
                   for x, color in zip((159, 741, 1323), (BLUE, ORANGE, GREEN), strict=True)),
}


@lru_cache(maxsize=8)
def board(title):
    image = Image.new("RGB", SIZE, PAPER)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 30, 1080), fill="#ddcbaa")
    text(image, (108, 53), "小电讲电路", 39, BLUE, True)
    text(image, (1442, 62), "驭者 · 卷一 04C", 34, MUTED)
    line_text(image, (108, 123), title, 1690, 69, INK, True)
    draw.line((109, 230, 1810, 230), fill=EDGE, width=3)
    box(image, (111, 275, 1823, 778), "#dfcfb3", "#dfcfb3", radius=23)
    box(image, (103, 267, 1815, 767), CREAM, EDGE, radius=23)
    for x in range(133, 1810, 38):
        for y in range(295, 756, 38):
            draw.point((x, y), fill=EDGE)
    return image


def icon(image, name, x, y, scale, color):
    paths = [[(x + px * scale, y + py * scale) for px, py in path] for path in ICONS[name]]
    draw_paths(image, paths, color, 1, width=5)


def folder(image, x, y, title, path, color):
    box(image, (x + 6, y + 7, x + 704, y + 141), "#e5d6ba", "#e5d6ba", radius=17)
    box(image, (x, y, x + 698, y + 134), TINT[color], color, radius=17)
    icon(image, "folder", x + 26, y + 14, .82, color)
    text(image, (x + 201, y + 12), title, 40, color, True)
    text(image, (x + 204, y + 70), path, 41, INK, True, True)


def slot(image, x, y, width, title, note, color):
    box(image, (x, y, x + width, y + 112), CREAM, color, radius=15)
    text(image, (x + 31, y + 18), title, 34, color, True)
    if note:
        line_text(image, (x + 31, y + 61), note, width - 62, 33, INK, True)
    else:
        ImageDraw.Draw(image).line((x + 35, y + 86, x + width - 35, y + 86), fill=EDGE, width=3)


def ribbon(image, x, y, width, label, color):
    box(image, (x, y, x + width, y + 70), TINT[color], color, radius=14)
    line_text(image, (x + 26, y + 12), label, width - 52, 39, color, True)


class Artwork:
    def __init__(self, scene, evidence):
        self.scene = scene
        self.layout = scene["story"]["layout"]
        self.cases = {row["case"]: row["result"] for row in evidence["cases"]}
        self.walkthrough = evidence["walkthrough"]
        self.beats = [round(beat["start"] * FPS) for beat in scene["beats"]]
        self.write_at = round(scene["writing_start"] * FPS)
        self.write_frames = min(4 * FPS, scene["frames"] - self.write_at - FPS // 2)
        if self.write_frames < FPS:
            raise ValueError(f"Not enough time to handwrite scene {scene['id']}")
        self.pause_at = max(self.write_at + self.write_frames, math.ceil(scene["duration"] * FPS))
        self.motions = []
        self.strokes = []
        for beat, limit, (_, paths) in zip(self.beats, self.beats[1:] + [self.write_at],
                                           MARKS[self.layout], strict=True):
            motion = min(round(.72 * FPS), (limit - beat) // 3)
            start = beat + motion
            end = min(start + round(2.7 * FPS), limit - 2)
            if motion <= 0 or end - start < FPS // 3:
                raise ValueError(f"Not enough time to draw in scene {scene['id']}")
            self.motions.append(motion)
            self.strokes.append((start, end, paths))

    def slide(self, beat, frame, distance):
        progress = min(1, max(0, (frame - self.beats[beat]) / self.motions[beat]))
        return round(distance * (1 - progress) ** 3)

    def opening(self, image, stage, frame):
        if stage >= 0:
            terminal(image, 625, 297, 670, "本次调用 · Bash", "$ " + self.walkthrough["command"])
        if stage >= 1:
            dy = self.slide(1, frame, 37)
            folder(image, 173, 485 + dy, "预览目录", self.cases["A"]["directory"], BLUE)
            folder(image, 1042, 485 + dy, "归档目录", self.cases["B"]["directory"], ORANGE)
        if stage >= 2:
            ribbon(image, 173, 655 + self.slide(2, frame, 26), 698, "收到执行回条", GREEN)
            ribbon(image, 1042, 655 + self.slide(2, frame, 26), 698, "等人确认", ORANGE)

    def rules(self, image, stage, frame):
        if stage >= 0:
            for index, card in enumerate(self.walkthrough["cards"]):
                rule_card(image, 173 + self.slide(0, frame, -37), 335 + index * 144, 643,
                          card, dim=stage >= 2)
        if stage >= 1:
            terminal(image, 1038, 329, 691, "本次调用", "$ " + self.walkthrough["command"])
        if stage >= 2:
            ticket(image, (1039, 528 + self.slide(2, frame, 32), 691), "规则结果", "未命中", ORANGE)

    def preview(self, image, stage, frame):
        result = self.cases["A"]
        if stage >= 0:
            folder(image, 173, 328, "预览目录", result["directory"], BLUE)
        if stage >= 1:
            ticket(image, (173, 531, 665), "上下文", "允许", GREEN)
            slot(image, 1058, 531, 671, "执行回条", "回条待收", BLUE)
        if stage >= 2:
            receipt = result["receipt"]
            ticket(image, (1058, 531 - self.slide(2, frame, -42), 671),
                   f"退出码 {receipt['exit_code']}", receipt["summary"], GREEN)

    def archive(self, image, stage, frame):
        if stage >= 0:
            folder(image, 173, 328, "归档目录", self.cases["B"]["directory"], ORANGE)
        if stage >= 1:
            ticket(image, (173, 532, 665), "上下文", "交给下一步", ORANGE)
            text(image, (480, 593), self.cases["B"]["context"], 31, BLUE, True, True)
        if stage >= 2:
            ticket(image, (1058, 495 + self.slide(2, frame, 36), 671), "默认模式 · default", "等待确认", ORANGE)
            text(image, (1092, 648), "执行回条仍空着", 40, MUTED)

    def modes(self, image, stage, frame):
        b, c = self.cases["B"], self.cases["C"]
        if stage >= 0:
            box(image, (173, 305, 1729, 391), "#e9ece3", EDGE, radius=16)
            text(image, (211, 328), "固定：归档目录", 35, BLUE, True)
            text(image, (552, 328), b["directory"], 36, BLUE, True, True)
            text(image, (968, 328), "规则未命中 · 上下文未决", 37, MUTED, True)
            ribbon(image, 174, 446, 708, f"默认模式 · {b['mode']}", ORANGE)
            ticket(image, (174, 544, 708), "处理未决请求", "等待确认", ORANGE)
        if stage >= 1:
            ribbon(image, 1025, 446 + self.slide(1, frame, 33), 706, f"不询问模式 · {c['mode']}", BLUE)
        if stage >= 2:
            ticket(image, (1025, 544 + self.slide(2, frame, 39), 706), "处理未决请求", "直接拒绝", RED)
            text(image, (1061, 701), "确认单未发出", 36, RED, True)

    def prediction(self, image, stage, frame):
        if stage >= 0:
            folder(image, 173, 329, "预览目录", self.cases["D"]["directory"], BLUE)
        if stage >= 1:
            ticket(image, (173, 535, 664), "规则未命中", "上下文 · 允许", GREEN)
        if stage >= 2:
            text(image, (1044, 413), "交接记录", 53, BLUE, True)
            slot(image, 1019, 515, 711, "执行回条", "", ORANGE)
        if frame >= self.pause_at:
            remaining = self.scene["frames"] - frame
            fraction = remaining / (self.scene["frames"] - self.pause_at)
            draw = ImageDraw.Draw(image)
            draw.line((174, 735, 1729, 735), fill=EDGE, width=8)
            draw.line((174, 735, 174 + round(1555 * fraction), 735), fill=ORANGE, width=8)
            text(image, (1442, 421), f"留 {math.ceil(remaining / FPS)} 秒想想", 36, ORANGE, True)

    def answer(self, image, stage, frame):
        if stage >= 0:
            ticket(image, (173, 332, 664), "上下文", "允许", GREEN)
        if stage == 0:
            slot(image, 1047, 360, 683, "执行回条", "回条待收", BLUE)
        if stage >= 1:
            receipt = self.cases["D"]["receipt"]
            text(image, (1053, 374), "已收到执行回条", 43, RED, True)
            ticket(image, (1047, 459 + self.slide(1, frame, 41), 683),
                   f"退出码 {receipt['exit_code']}", receipt["summary"], RED)
        if stage >= 2:
            ticket(image, (173, 581, 645), "回查执行参数", "工作目录指向仓库吗？", BLUE)

    def recap(self, image, stage, frame):
        cards = (("folder", "工作目录", "工具收到的是哪一个？", BLUE),
                 ("branch", "运行模式", "怎么处理未决请求？", ORANGE),
                 ("sheet", "执行回条", "有没有返回？退出码呢？", GREEN))
        for index, (name, title, note, color) in enumerate(cards[:stage + 1]):
            x, y = 159 + index * 582, 326 + self.slide(index, frame, 33)
            box(image, (x, y, x + 440, y + 289), TINT[color], color, radius=20)
            icon(image, name, x + 37, y + 27, .85, color)
            text(image, (x + 32, y + 142), title, 56, color, True)
            line_text(image, (x + 34, y + 220), note, 380, 34, INK, True)
        if frame >= self.write_at:
            text(image, (165, 673), "下一集 · 确认单上该核对什么", 38, BLUE, True)

    def draw(self, frame):
        image = board(self.scene["title"]).copy()
        stage = sum(frame >= beat for beat in self.beats) - 1
        getattr(self, self.layout)(image, stage, frame)
        for (start, end, paths), (color, _) in zip(self.strokes, MARKS[self.layout], strict=True):
            if frame < start:
                break
            progress = min(1, (frame - start) / (end - start))
            point = draw_paths(image, paths, color, progress, width=7)
            if point and progress < 1:
                stamp_small_pen(image, point)
        if frame >= self.write_at:
            progress = min(1, (frame - self.write_at) / self.write_frames)
            point = write_text(image, self.scene["story"]["takeaway"], (158, 798), 61, BLUE, progress)
            if point and progress < 1:
                stamp_small_pen(image, point)
        return finish(image, self.scene, frame / FPS)

    def frames_with_changes(self):
        last = self.scene["frames"] - 1
        points = {0, last}
        for beat, (_, end, _) in zip(self.beats, self.strokes, strict=True):
            points.update(range(beat, end + 1))
        points.update(range(self.write_at, self.write_at + self.write_frames + 1))
        for cue in self.scene["cues"]:
            points.update(math.ceil(at * FPS) for at in (cue["start"], cue["end"] + .08))
        if self.layout == "prediction":
            points.update(range(self.pause_at, last))
        return {point for point in points if 0 <= point <= last}


def cover(target, evidence):
    image = Image.new("RGB", SIZE, PAPER)
    ImageDraw.Draw(image).rectangle((0, 0, 32, 1080), fill="#ddcbaa")
    text(image, (110, 106), "小电讲电路   /   驭者 · 卷一 04C", 46, BLUE, True)
    text(image, (105, 284), "权限规则", 123, INK, True)
    text(image, (105, 449), "没命中怎么办？", 119, INK, True)
    text(image, (116, 802), "第 4 章精讲  ·  同一条 git status", 48, BLUE, True)
    a, b = [row["result"] for row in evidence["cases"][:2]]
    folder(image, 1104, 306, "预览目录", a["directory"], BLUE)
    folder(image, 1104, 506, "归档目录", b["directory"], ORANGE)
    point = draw_paths(image, arrow(1154, 752, 1483), BLUE, .86, width=10)
    stamp_small_pen(image, point)
    image.save(target)
