"""Animate the permission lesson with a command card and a pen that leaves ink."""

from functools import lru_cache
import math

from PIL import Image, ImageDraw

from .build_file_tools_lesson import SIZE, stamp_small_pen
from .chat_pilot import BLUE, FPS, GREEN, INK, MUTED, ORANGE, RED, box, finish, text
from .handoff_artwork import PAPER, circle, draw_paths
from .handdraw_overlay import write_text
from .review_artwork import CREAM, EDGE, TINT, rail, ring, tick, ticket
from .search_artwork import line_text


@lru_cache(maxsize=10)
def board(title):
    image = Image.new("RGB", SIZE, PAPER)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 30, 1080), fill="#ddcbaa")
    text(image, (109, 53), "小电讲电路", 39, BLUE, True)
    text(image, (1442, 62), "驭者 · 卷一 04A", 34, MUTED)
    line_text(image, (108, 124), title, 1692, 67, INK, True)
    draw.line((108, 230, 1811, 230), fill=EDGE, width=3)
    box(image, (109, 275, 1820, 785), "#dfcfb3", "#dfcfb3", radius=23)
    box(image, (103, 267, 1814, 775), CREAM, EDGE, radius=23)
    for x in range(131, 1810, 31):
        for y in range(289, 765, 31):
            draw.point((x, y), fill=EDGE)
    return image


def terminal(image, x, y, width, label, command, color=BLUE):
    box(image, (x + 6, y + 8, x + width + 6, y + 166), "#dfcfb3", "#dfcfb3", radius=19)
    box(image, (x, y, x + width, y + 158), "#253b3f", "#253b3f", radius=19)
    ImageDraw.Draw(image).ellipse((x + 24, y + 26, x + 41, y + 43), fill=TINT[color])
    text(image, (x + 59, y + 16), label, 34, "#e4e8d9", True)
    line_text(image, (x + 34, y + 76), command, width - 62, 49, "#fffaf0", True, True)


def arrow(x, y, tip, direction=1):
    back = tip - direction * 27
    return [[(x, y), (tip, y)], [(back, y - 18), (tip, y), (back, y + 18)]]


MARKS = {
    "opening": ((BLUE, [rail(216, 524, 358)]), (ORANGE, [ring(1047, 370, 665, 154)]),
                (BLUE, arrow(1457, 658, 454, -1))),
    "input": ((RED, [rail(223, 531, 255)]), (RED, [rail(218, 679, 262)]),
              (GREEN, [rail(1087, 533, 350), tick(1611, 640)])),
    "rules": ((GREEN, [rail(204, 650, 202)]), (RED, [rail(204, 405, 202)]),
              (BLUE, arrow(992, 593, 1110))),
    "context": ((BLUE, [rail(1097, 417, 247)]), (ORANGE, [ring(203, 480, 712, 96)]),
                (ORANGE, arrow(930, 530, 1040))),
    "approval": ((ORANGE, [rail(221, 650, 316)]), (RED, [rail(784, 650, 316)]),
                 (BLUE, [rail(1347, 529, 312)]), (GREEN, [rail(1347, 650, 316)])),
    "recheck": ((GREEN, [rail(215, 547, 292)]), (ORANGE, [rail(1098, 547, 292)]),
                (RED, arrow(1457, 672, 454, -1))),
    "prediction": ((BLUE, [rail(234, 511, 258)]), (ORANGE, [ring(196, 550, 693, 110)]),
                   (ORANGE, [circle(832, 605, 24)])),
    "answer": ((ORANGE, [rail(212, 511, 275)]), (BLUE, [rail(212, 666, 341)]),
               (GREEN, [rail(1056, 650, 382), tick(1637, 636)])),
    "recap": tuple((color, [rail(x + 31, 563, 269)])
                 for x, color in zip((160, 570, 980, 1390), (BLUE, RED, ORANGE, GREEN), strict=True)),
}


class Artwork:
    def __init__(self, scene, evidence):
        self.scene = scene
        self.layout = scene["story"]["layout"]
        self.walkthrough = evidence["walkthrough"]
        self.case = {row["case"]: row["result"] for row in evidence["cases"]}
        self.command = self.walkthrough["command"]
        self.beats = [round(beat["start"] * FPS) for beat in scene["beats"]]
        self.write_at = round(scene["writing_start"] * FPS)
        self.write_frames = min(5 * FPS, scene["frames"] - self.write_at - FPS // 2)
        if self.write_frames < FPS:
            raise ValueError(f"Not enough time to handwrite scene {scene['id']}")
        self.pause_at = max(self.write_at + self.write_frames, math.ceil(scene["duration"] * FPS))
        self.motions, self.strokes = [], []
        for beat, limit, (_, paths) in zip(self.beats, self.beats[1:] + [self.write_at],
                                           MARKS[self.layout], strict=True):
            motion = min(round(.8 * FPS), (limit - beat) // 3)
            start, end = beat + motion, min(beat + motion + 3 * FPS, limit - 2)
            if motion <= 0 or end - start < FPS // 3:
                raise ValueError(f"Not enough room for synchronized drawing in scene {scene['id']}")
            self.motions.append(motion)
            self.strokes.append((start, end, paths))

    def slide(self, beat, frame, distance):
        amount = min(1, max(0, frame - self.beats[beat]) / self.motions[beat])
        return round(distance * (1 - amount) ** 3)

    def opening(self, image, stage, frame):
        text(image, (159, 303), "17 号 · 补查网关", 38, BLUE, True)
        text(image, (1061, 303), "刚才发生了什么？", 38, MUTED, True)
        box(image, (176, 368, 870, 537), "#f3ead9", EDGE, radius=17)
        box(image, (1047, 368, 1714, 527), "#f3ead9", EDGE, radius=17)
        if stage >= 0:
            y = 372 + self.slide(0, frame, 39)
            terminal(image, 184, y, 674, "命令单", "$ " + self.command)
        if stage >= 1:
            y = 386 + self.slide(1, frame, 50)
            ticket(image, (1068, y, 623), "权限提示", "请确认这次调用", ORANGE)
        if stage >= 2:
            x = 455 + self.slide(2, frame, 570)
            text(image, (x, 594), "倒回送出命令的那一刻", 43, BLUE, True)

    def input(self, image, stage, frame):
        text(image, (174, 314), "第一次 · 命令空着", 40, RED, True)
        text(image, (1037, 314), "补齐后 · 再交一次", 40, BLUE, True)
        if stage >= 0:
            terminal(image, 183, 382, 707, "Bash", "command: ___", RED)
        if stage >= 1:
            y = 572 + self.slide(1, frame, 27)
            ticket(image, (185, y, 699), "校验退回", self.case["B"]["after"].split(" · ")[0], RED)
        if stage >= 2:
            y = 382 + self.slide(2, frame, 35)
            terminal(image, 1049, y, 693, "Bash", "command: " + self.command, GREEN)
            text(image, (1082, 603), "交给规则检查", 40, GREEN, True)

    def rules(self, image, stage, frame):
        labels = (("deny", "拒绝", RED), ("ask", "询问", ORANGE), ("allow", "允许", GREEN))
        for index, (key, label, color) in enumerate(labels):
            y = 317 + 122 * index
            box(image, (165, y, 991, y + 109), CREAM, EDGE, radius=15)
            text(image, (204, y + 13), key, 41, color, True, True)
            text(image, (208, y + 60), label, 30, MUTED)
            match = (index == 2 and stage >= 0) or (index == 0 and stage == 1)
            if match:
                x = 493 + self.slide(1 if index == 0 else 0, frame, 110)
                box(image, (x, y + 14, x + 403, y + 95), TINT[color], color, radius=12)
                text(image, (x + 25, y + 29), self.command + " · 命中", 34, INK, True)
        if stage >= 0:
            heading, detail, color = (("命中一条", "规则允许", GREEN),
                                      ("两条同时命中", "规则拒绝", RED),
                                      ("只剩允许规则", "交给执行前复核", BLUE))[stage]
            ticket(image, (1129, 468, 610), heading, detail, color)

    def context(self, image, stage, frame):
        terminal(image, 185, 312, 729, "同一条命令", "$ " + self.command)
        if stage >= 0:
            ticket(image, (1064, 308, 659), "规则匹配", "没有规则命中", BLUE)
        if stage >= 1:
            box(image, (196, 476, 925, 580), TINT[ORANGE], ORANGE, radius=14)
            text(image, (231, 499), "工作目录", 39, INK, True)
            text(image, (516, 492), self.walkthrough["preview"], 50, ORANGE, True)
            text(image, (226, 608), "练习设定 · 这个目录要先问人", 37, MUTED)
        if stage >= 2:
            x = 1064 + self.slide(2, frame, 42)
            ticket(image, (x, 466, 659), "根据调用上下文", "送出确认单", ORANGE)

    def approval(self, image, stage, frame):
        rows = (("没有回复", self.case["D"], ORANGE), ("点了拒绝", self.walkthrough["declined"], RED),
                ("本次允许", self.walkthrough["approved"], GREEN))
        for index, (label, result, color) in enumerate(rows):
            x, y = 173 + index * 563, 371
            box(image, (x, y, x + 465, 705), CREAM, EDGE, radius=17)
            text(image, (x + 35, y + 26), label, 42, color, True)
            if stage < index:
                continue
            shift = self.slide(index, frame, 25)
            if index < 2 or stage >= 3:
                status, receipt = result["after"].split(" · ")
            else:
                status, receipt = "先复核", ""
            text(image, (x + 37, y + 99 + shift), status, 43, INK, True)
            if receipt:
                shift = self.slide(3, frame, 22) if index == 2 else shift
                box(image, (x + 32, 586 + shift, x + 430, 677 + shift), TINT[color], color, radius=11)
                text(image, (x + 52, 601 + shift), receipt, 36, color, True)

    def recheck(self, image, stage, frame):
        for index, (label, repo, color) in enumerate((
            ("你批准的那张单", self.walkthrough["preview"], GREEN),
            ("临开工的那张单", self.walkthrough["archive"], ORANGE),
        )):
            x = 176 + index * 885
            box(image, (x, 325, x + 683, 584), CREAM, EDGE, radius=17)
            text(image, (x + 34, 343), label, 39, color, True)
            if stage >= index:
                shift = self.slide(index, frame, 37)
                text(image, (x + 39 + shift, 417), self.command, 46, INK, True, True)
                text(image, (x + 39 + shift, 488), "目录 / " + repo, 40, INK, True)
        if stage >= 2:
            text(image, (533 + self.slide(2, frame, 140), 601),
                 "目录变了，退回去重新检查", 43, RED, True)

    def prediction(self, image, stage, frame):
        if stage >= 0:
            terminal(image, 189, 338, 699, self.walkthrough["preview"], "$ " + self.command)
        if stage >= 1:
            y = 548 + self.slide(1, frame, 22)
            box(image, (196, y, 889, y + 111), TINT[ORANGE], ORANGE, radius=11)
            text(image, (229, y + 31), "已送出确认单", 39, ORANGE, True)
        if stage >= 2:
            text(image, (530, 588), "还没人点", 37, INK, True)
        text(image, (1054, 327), "你来填交接单", 40, BLUE, True)
        for y, label in ((416, "当前状态"), (551, "执行回条")):
            box(image, (1050, y, 1741, y + 108), CREAM, EDGE, radius=12)
            text(image, (1084, y + 26), label, 40, INK, True)
            ImageDraw.Draw(image).line((1322, y + 66, 1671, y + 66), fill=EDGE, width=4)
        if frame >= self.pause_at:
            ratio = (self.scene["frames"] - frame) / (self.scene["frames"] - self.pause_at)
            draw = ImageDraw.Draw(image)
            draw.line((192, 729, 1739, 729), fill=EDGE, width=7)
            draw.line((192, 729, 192 + 1547 * ratio, 729), fill=ORANGE, width=7)

    def answer(self, image, stage, frame):
        if stage >= 0:
            status, receipt = self.case["D"]["after"].split(" · ")
            ticket(image, (174, 376 + self.slide(0, frame, 43), 697), receipt, status, ORANGE)
        if stage >= 1:
            ticket(image, (174, 527 + self.slide(1, frame, 38), 697), "本次允许", "复核通过", BLUE)
        if stage >= 2:
            receipt = self.walkthrough["approved"]["receipt"]
            y = 414 + self.slide(2, frame, 48)
            terminal(image, 1003, y, 735, "模拟执行回条", receipt["stdout"], GREEN)
            text(image, (1045, 596), f"退出码 {receipt['exit_code']}   工作区干净", 43, GREEN, True)

    def recap(self, image, stage, frame):
        labels = (("校验参数", "命令填完整"), ("匹配规则", "看哪条命中"),
                  ("评估上下文", "看工作目录"), ("必要时确认", "记审批结果"))
        for index, (label, hint) in enumerate(labels):
            x, y = 160 + index * 410, 407
            if stage >= index:
                color = MARKS["recap"][index][0]
                ticket(image, (x, y + 31 + self.slide(index, frame, 37), 353), hint, label, color)
                text(image, (x + 26, 355), f"0{index + 1}", 36, color, True, True)
            else:
                box(image, (x, y + 31, x + 353, y + 153), CREAM, EDGE, radius=14)
        if frame >= self.write_at:
            text(image, (182, 665), "下一集 · 权限规则怎么判", 37, BLUE, True)

    def draw(self, frame):
        image = board(self.scene["title"]).copy()
        stage = sum(frame >= beat for beat in self.beats) - 1
        draw_scene = getattr(self, self.layout)
        draw_scene(image, stage, frame)
        for (start, end, paths), (color, _) in zip(self.strokes, MARKS[self.layout], strict=True):
            if frame < start:
                break
            progress = min(1, (frame - start) / (end - start))
            point = draw_paths(image, paths, color, progress, width=7)
            if point and progress < 1:
                stamp_small_pen(image, point)
        if frame >= self.write_at:
            progress = min(1, (frame - self.write_at) / self.write_frames)
            point = write_text(image, self.scene["story"]["takeaway"], (158, 798), 57, BLUE, progress)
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
    text(image, (111, 98), "小电讲电路   /   驭者 · 卷一 04A", 46, BLUE, True)
    text(image, (108, 282), "一条 git status", 111, INK, True)
    text(image, (108, 441), "为什么要问你？", 106, INK, True)
    text(image, (115, 794), "第 4 章入门  ·  4 道权限检查", 46, BLUE, True)
    terminal(image, 1114, 306, 674, "命令单", "$ " + evidence["walkthrough"]["command"])
    ticket(image, (1114, 555, 674), "请确认这次调用", "待确认", ORANGE)
    point = draw_paths(image, arrow(1153, 753, 1544), BLUE, .98, width=11)
    stamp_small_pen(image, point)
    image.save(target)
