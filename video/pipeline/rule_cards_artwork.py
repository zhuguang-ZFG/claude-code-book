"""Draw timed rule cards, run receipts, and handwritten notes on paper."""

from functools import lru_cache
import math

from PIL import Image, ImageDraw

from .build_file_tools_lesson import SIZE, stamp_small_pen
from .chat_pilot import BLUE, FPS, GREEN, INK, MUTED, ORANGE, RED, box, finish, text
from .handoff_artwork import PAPER, draw_paths
from .handdraw_overlay import write_text
from .permission_artwork import arrow, terminal
from .review_artwork import CREAM, EDGE, TINT, rail, ring, ticket
from .search_artwork import line_text


EFFECTS = {"deny": ("拒绝", RED), "ask": ("询问", ORANGE), "allow": ("允许", GREEN)}
MARKS = {
    "opening": ((BLUE, [rail(198, 506, 334)]), (ORANGE, [rail(1067, 590, 569)]),
                (RED, [ring(505, 625, 902, 86)])),
    "matching": ((BLUE, [rail(193, 491, 334)]), (RED, [[(859, 368), (893, 405)], [(893, 368), (859, 405)]]),
                 (GREEN, [ring(914, 492, 818, 116)])),
    "allow": ((GREEN, [rail(200, 576, 278)]), (BLUE, [rail(1127, 459, 254)]),
              (GREEN, arrow(792, 604, 1071))),
    "ask": ((GREEN, [rail(199, 510, 435)]), (ORANGE, arrow(814, 552, 1034)),
            (ORANGE, [ring(1060, 611, 671, 95)])),
    "deny": ((GREEN, [rail(201, 417, 240)]), (RED, arrow(804, 609, 1017)),
             (RED, [rail(1129, 624, 421)])),
    "prediction": ((BLUE, [rail(196, 483, 334)]), (ORANGE, [rail(194, 681, 553)]),
                   (BLUE, [rail(1244, 573, 401), rail(1244, 700, 401)])),
    "answer": ((RED, [[(201, 473), (594, 473)], [(201, 621), (594, 621)]]),
               (ORANGE, [rail(943, 487, 254)]), (BLUE, arrow(781, 642, 902))),
    "recap": ((BLUE, [rail(199, 430, 254)]), (RED, [rail(220, 545, 1068)]),
              (GREEN, [rail(1273, 684, 322)])),
}


@lru_cache(maxsize=8)
def board(title):
    image = Image.new("RGB", SIZE, PAPER)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 30, 1080), fill="#ddcbaa")
    text(image, (109, 53), "小电讲电路", 39, BLUE, True)
    text(image, (1442, 62), "驭者 · 卷一 04B", 34, MUTED)
    line_text(image, (108, 124), title, 1692, 70, INK, True)
    draw.line((108, 230, 1811, 230), fill=EDGE, width=3)
    box(image, (111, 275, 1823, 778), "#dfcfb3", "#dfcfb3", radius=23)
    box(image, (103, 267, 1815, 767), CREAM, EDGE, radius=23)
    for x in range(133, 1810, 36):
        for y in range(295, 753, 36):
            draw.point((x, y), fill=EDGE)
    return image


def rule_card(image, x, y, width, card, *, dim=False):
    label, color = EFFECTS[card["effect"]]
    if dim:
        color = MUTED
    fill = "#ece9de" if dim else TINT[color]
    box(image, (x + 4, y + 6, x + width + 4, y + 105), "#e5d6ba", "#e5d6ba", radius=16)
    box(image, (x, y, x + width, y + 99), fill, color, radius=16)
    text(image, (x + 23, y + 10), label, 33, color, True)
    text(image, (x + 23, y + 52), card["effect"], 28, color, True, True)
    line_text(image, (x + 165, y + 27), card["selector"], width - 190, 43, color, True, True)


def record(image, x, y, width, label, value="", color=BLUE):
    box(image, (x, y, x + width, y + 107), CREAM, EDGE, radius=15)
    text(image, (x + 23, y + 31), label, 37, MUTED, True)
    if value:
        line_text(image, (x + 270, y + 28), value, width - 295, 40, color, True)
    else:
        ImageDraw.Draw(image).line((x + 270, y + 70, x + width - 44, y + 70), fill=EDGE, width=4)


class Artwork:
    def __init__(self, scene, evidence):
        self.scene = scene
        self.layout = scene["story"]["layout"]
        self.walkthrough = evidence["walkthrough"]
        self.cases = {row["case"]: row["result"] for row in evidence["cases"]}
        self.command = self.walkthrough["command"]
        self.beats = [round(beat["start"] * FPS) for beat in scene["beats"]]
        self.write_at = round(scene["writing_start"] * FPS)
        self.write_frames = min(4 * FPS, scene["frames"] - self.write_at - FPS // 2)
        if self.write_frames < FPS:
            raise ValueError(f"Not enough time to handwrite scene {scene['id']}")
        self.pause_at = max(self.write_at + self.write_frames, math.ceil(scene["duration"] * FPS))
        self.motions, self.strokes = [], []
        for beat, limit, (_, paths) in zip(self.beats, self.beats[1:] + [self.write_at],
                                           MARKS[self.layout], strict=True):
            motion = min(round(.8 * FPS), (limit - beat) // 3)
            start = beat + motion
            end = min(start + round(2.6 * FPS), limit - 2)
            if motion <= 0 or end - start < FPS // 3:
                raise ValueError(f"Not enough room for synchronized drawing in scene {scene['id']}")
            self.motions.append(motion)
            self.strokes.append((start, end, paths))

    def progress(self, beat, frame):
        return min(1, max(0, (frame - self.beats[beat]) / self.motions[beat]))

    def slide(self, beat, frame, distance):
        return round(distance * (1 - self.progress(beat, frame)) ** 3)

    def opening(self, image, stage, frame):
        if stage >= 0:
            terminal(image, 173, 328 + self.slide(0, frame, 29), 644, "本次调用", "$ " + self.command)
        if stage >= 1:
            for index, card in enumerate(self.cases["C"]["cards"]):
                rule_card(image, 998 + self.slide(1, frame, 50 * (index + 1)),
                          307 + index * 105, 702, card)
        if stage >= 2:
            box(image, (505, 625 + self.slide(2, frame, 32), 1407, 711), TINT[RED], RED, radius=21)
            text(image, (609, 641 + self.slide(2, frame, 32)), "三张都命中，先听哪张？", 53, RED, True)

    def matching(self, image, stage, frame):
        if stage >= 0:
            terminal(image, 173, 329, 627, "工具 · Bash", "$ " + self.command)
        miss = self.cases["D"]["cards"][0]
        match = self.cases["A"]["cards"][0]
        if stage >= 1:
            rule_card(image, 929 - self.slide(1, frame, -50), 335, 790, miss, dim=True)
            text(image, (1022, 441), "命令不同，先放一边", 34, MUTED)
        if stage >= 2:
            rule_card(image, 929 + self.slide(2, frame, 42), 500, 790, match)
            text(image, (1022, 626), "命令对上，留下这张", 36, GREEN, True)

    def allow(self, image, stage, frame):
        if stage >= 0:
            result = self.cases["A"]
            rule_card(image, 169 + self.slide(0, frame, 46), 331, 622, result["cards"][0])
            ticket(image, (169, 456, 622), "规则结果", result["decision"], GREEN)
        if stage >= 1:
            record(image, 1102, 351, 625, "执行回条")
        if stage >= 2:
            receipt = self.walkthrough["executed"]["receipt"]
            ticket(image, (1102, 534 + self.slide(2, frame, 32), 625), "收到模拟回条", receipt["summary"], GREEN)
            text(image, (1134, 677), f"退出码 {receipt['exit_code']}", 32, MUTED)

    def ask(self, image, stage, frame):
        if stage >= 0:
            result = self.cases["B"]
            for index, card in enumerate(result["cards"]):
                rule_card(image, 168 + self.slide(0, frame, 43 * index), 339 + index * 180, 644, card)
        if stage >= 1:
            ticket(image, (1060, 343 + self.slide(1, frame, 42), 671), "确认单", self.cases["B"]["next_step"], ORANGE)
        if stage >= 2:
            record(image, 1060, 601, 671, "执行回条", "待确认 · 暂空", ORANGE)

    def deny(self, image, stage, frame):
        result = self.cases["C"]
        if stage >= 0:
            for index, card in enumerate(result["cards"]):
                rule_card(image, 169 + self.slide(0, frame, 22 * (index + 1)),
                          310 + index * 120, 622, card, dim=stage >= 1 and card["effect"] != result["verdict"])
        if stage >= 1:
            x = 1075 + self.slide(1, frame, 56)
            text(image, (x, 326), "检查顺序", 38, BLUE, True)
            for index, effect in enumerate(self.walkthrough["priority"], 1):
                label, color = EFFECTS[effect]
                y = 348 + index * 46
                text(image, (x + 5, y), f"{index}. {label}  {effect}", 34, color, True)
        if stage >= 2:
            y = 504 + self.slide(2, frame, 40)
            ticket(image, (1070, y, 660), result["next_step"], result["decision"], RED)
            text(image, (1100, 660), "没有确认单，也没有执行回条", 35, MUTED)

    def prediction(self, image, stage, frame):
        if stage >= 0:
            terminal(image, 168, 321, 651, "本次调用", "$ " + self.command)
        if stage >= 1:
            for index, card in enumerate(self.cases["D"]["cards"]):
                rule_card(image, 168 + self.slide(1, frame, 38), 488 + index * 108, 651, card)
        if stage >= 2:
            text(image, (946, 399), "请填记录", 49, BLUE, True)
            record(image, 943, 473, 789, "规则结果")
            record(image, 943, 600, 789, "执行回条")
        if frame >= self.pause_at:
            time_left = self.scene["frames"] - frame
            ratio = time_left / (self.scene["frames"] - self.pause_at)
            pen = ImageDraw.Draw(image)
            pen.line((178, 735, 1730, 735), fill=EDGE, width=8)
            pen.line((178, 735, 178 + 1552 * ratio, 735), fill=ORANGE, width=8)
            text(image, (1473, 346), f"留 {math.ceil(time_left / FPS)} 秒想想", 35, ORANGE, True)

    def answer(self, image, stage, frame):
        result = self.cases["D"]
        if stage >= 0:
            for index, card in enumerate(result["cards"]):
                rule_card(image, 169, 350 + index * 148, 624, card, dim=True)
                text(image, (195, 455 + index * 148), "未命中", 32, MUTED, True)
        if stage >= 1:
            record(image, 921, 384, 811, "规则结果", result["decision"], ORANGE)
            record(image, 921, 506, 811, "执行回条")
        if stage >= 2:
            y = 628 + self.slide(2, frame, 35)
            line_text(image, (936, y), result["next_step"], 766, 48, BLUE, True)

    def recap(self, image, stage, frame):
        if stage >= 0:
            text(image, (175, 341), "先挑命中的规则", 55, BLUE, True)
        if stage >= 1:
            for index, effect in enumerate(self.walkthrough["priority"]):
                label, color = EFFECTS[effect]
                x = 197 + index * 383
                y = 464 + self.slide(1, frame, 31)
                box(image, (x, y, x + 337, y + 91), TINT[color], color, radius=14)
                text(image, (x + 24, y + 21), label, 42, color, True)
                text(image, (x + 137, y + 28), effect, 35, color, True, True)
        if stage >= 2:
            text(image, (1222 + self.slide(2, frame, 71), 616), "拿回条核对执行", 47, GREEN, True)
        if frame >= self.write_at:
            text(image, (185, 669), "下一集 · 权限模式怎么选", 36, BLUE, True)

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
            points.update(math.ceil(time * FPS) for time in (cue["start"], cue["end"] + .08))
        if self.layout == "prediction":
            points.update(range(self.pause_at, last))
        return {point for point in points if 0 <= point <= last}


def cover(target, evidence):
    image = Image.new("RGB", SIZE, PAPER)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 32, 1080), fill="#ddcbaa")
    text(image, (110, 101), "小电讲电路   /   驭者 · 卷一 04B", 46, BLUE, True)
    text(image, (110, 285), "三张规则卡", 119, INK, True)
    text(image, (110, 446), "先听哪张？", 119, INK, True)
    text(image, (114, 802), "第 4 章精讲  ·  同一条 git status", 48, BLUE, True)
    case = next(row["result"] for row in evidence["cases"] if row["case"] == "C")
    for index, card in enumerate(case["cards"]):
        rule_card(image, 1076, 293 + index * 138, 703, card)
    point = draw_paths(image, arrow(1138, 768, 1519), BLUE, .88, width=10)
    stamp_small_pen(image, point)
    image.save(target)
