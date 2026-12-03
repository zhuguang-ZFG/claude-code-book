"""Draw each failure's scope with the same pen that writes the lesson notes."""

from functools import lru_cache
import math

from PIL import Image, ImageDraw

from .build_file_tools_lesson import SIZE, stamp_small_pen
from .chat_pilot import BLUE, FPS, GREEN, INK, LINE, MUTED, ORANGE, anchor, box, finish, text
from .handoff_artwork import PAPER, circle, draw_paths, offset_icon
from .handdraw_overlay import write_text
from .search_artwork import line_text


CREAM = "#fff9ec"
BLUE_PAPER = "#e9f2f1"
AMBER_PAPER = "#fcf0d6"
RED_PAPER = "#f6e0d7"
RED = "#a13e36"


def check_mark(x, y, size=1):
    return [[(x, y), (x + 21 * size, y + 20 * size), (x + 58 * size, y - 27 * size)]]


def cross_mark(x, y, radius):
    return [[(x-radius, y-radius), (x+radius, y+radius)],
            [(x+radius, y-radius), (x-radius, y+radius)]]


def oval(x, y, rx, ry):
    return [(x + rx * math.cos(i * math.tau / 48), y + ry * math.sin(i * math.tau / 48))
            for i in range(49)]


def arrow_strokes(points):
    end_x, end_y = points[-1]
    prev_x, prev_y = points[-2]
    angle = math.atan2(end_y - prev_y, end_x - prev_x)
    head = [(end_x - 25 * math.cos(angle + delta),
             end_y - 25 * math.sin(angle + delta)) for delta in (.52, -.52)]
    return [points, [head[0], points[-1], head[1]]]


def mark(color, paths, width=7):
    return color, paths, width


@lru_cache(maxsize=12)
def board(title):
    im = Image.new("RGB", SIZE, PAPER)
    draw = ImageDraw.Draw(im)
    draw.rectangle((0, 0, 24, 1080), fill="#ddcbaa")
    text(im, (109, 51), "小电讲电路", 40, BLUE, True)
    text(im, (1470, 64), "驭者 · 卷一 03L", 33, MUTED)
    line_text(im, (102, 128), title, 1682, 72, INK, True)
    draw.line((105, 245, 1813, 245), fill="#bfb091", width=3)
    box(im, (109, 291, 1233, 766), "#e1d3b8", "#e1d3b8", radius=18)
    box(im, (101, 282, 1225, 757), CREAM, "#cdc0a5", radius=18)
    box(im, (1274, 282, 1814, 757), "#f8efd9", "#cdc0a5", radius=18)
    for x in range(132, 1204, 28):
        for y in range(306, 737, 28):
            draw.point((x, y), fill="#d9caad")
    return im


def ticket(im, rect, heading, detail, color=BLUE, fill=CREAM):
    left, top, right, bottom = rect
    box(im, (left + 4, top + 5, right + 4, bottom + 5), "#e8d9bb", "#e8d9bb", radius=11)
    box(im, rect, fill, color, width=2, radius=11)
    ImageDraw.Draw(im).line((left + 11, top + 3, right - 11, top + 3), fill=color, width=4)
    line_text(im, (left + 18, top + 11), heading, right-left-36, 39, color, True)
    line_text(im, (left + 18, top + 58), detail, right-left-36, 35, INK)


def tag(im, x, y, label, color, fill, width):
    box(im, (x, y, x+width, y+54), fill, color, radius=9)
    line_text(im, (x+14, y+6), label, width-28, 32, color, True)


class Artwork:
    def __init__(self, scene, evidence):
        self.scene = scene
        self.layout = scene["story"]["layout"]
        self.live = {row["case"]: row["trace"] for row in evidence["cases"]}
        self.gateway, self.upload, self.plan = evidence["walkthrough"]["requests"]
        self.gateway_value = self.live["A"]["receipts"][self.gateway]["result"]
        self.puzzle_value = self.live["D"]["receipts"][self.gateway]["result"]
        self.beats = [round(beat["start"] * FPS) for beat in scene["beats"]]
        self.write_at = round(scene["writing_start"] * FPS)
        self.write_frames = min(5 * FPS, scene["frames"] - self.write_at - 18)
        finish_line = {"missing": "到第四格就读出了五", "dependency": "到第四格照样读到五"}
        self.resolved_at = (round(anchor(scene, finish_line[self.layout]) * FPS)
                            if self.layout in finish_line else self.write_at)
        self.pause_at = math.ceil(scene["duration"] * FPS)
        self.marks = self.illustrations()
        self.strokes = []
        for start, limit, (_, paths, _) in zip(self.beats, self.beats[1:] + [self.write_at], self.marks, strict=True):
            end = min(start + 4 * FPS, limit - 3)
            if end - start < FPS // 2 or self.write_frames < FPS:
                raise ValueError(f"Insufficient drawing time in scene {scene['id']}")
            self.strokes.append((start, end, paths))

    def event(self, case, task, state):
        return next(row for row in self.live[case]["events"] if row["id"] == task and row["state"] == state)

    def illustrations(self):
        if self.layout == "hook":
            return (mark(RED, [oval(294, 511, 138, 29)]),
                    mark(BLUE, arrow_strokes([(856, 570), (882, 611), (978, 611)])),
                    mark(ORANGE, offset_icon("question", 588, 620, .86)))
        if self.layout == "independent":
            return (mark(BLUE, arrow_strokes([(457, 450), (580, 449), (697, 451)])),
                    mark(ORANGE, arrow_strokes([(457, 595), (576, 595), (697, 597)])),
                    mark(BLUE, [[(881, 716), (1030, 710), (1170, 716)]]))
        if self.layout == "missing":
            return (mark(ORANGE, offset_icon("folder", 1030, 322, .55)),
                    mark(RED, [circle(680, 581, 43)] + cross_mark(680, 581, 17)),
                    mark(BLUE, arrow_strokes([(678, 468), (799, 467), (990, 468)])))
        if self.layout == "dependency":
            return (mark(BLUE, arrow_strokes([(462, 446), (608, 444), (741, 443)])),
                    mark(ORANGE, arrow_strokes([(462, 615), (580, 614), (741, 615)])),
                    mark(RED, [oval(258, 638, 103, 27), [(585, 590), (585, 642)]]))
        if self.layout == "shared":
            disk = [oval(655, 610, 49, 15), [(606, 610), (606, 647)], [(704, 610), (704, 647)],
                    oval(655, 628, 49, 15)[:25], oval(655, 647, 49, 15)[:25]]
            return (mark(BLUE, disk, 5),
                    mark(BLUE, arrow_strokes([(374, 499), (374, 545), (500, 545), (561, 575)])
                         + arrow_strokes([(955, 499), (954, 545), (826, 545), (767, 575)])),
                    mark(RED, [oval(655, 630, 76, 57)] + cross_mark(655, 630, 24)))
        if self.layout == "cancel":
            return (mark(BLUE, arrow_strokes([(214, 553), (1066, 553)])),
                    mark(ORANGE, [circle(585, 553, 43)]),
                    mark(GREEN, check_mark(923, 553, 1.18)))
        if self.layout == "report":
            return (mark(RED, cross_mark(190, 408, 18)),
                    mark(GREEN, check_mark(166, 516, .83)),
                    mark(ORANGE, [[(168, 638), (211, 638)]]))
        if self.layout == "prediction":
            return (mark(BLUE, arrow_strokes([(230, 471), (1068, 471)])),
                    mark(BLUE, [circle(456, 471, 38)]),
                    mark(RED, [circle(842, 471, 38)]))
        if self.layout == "answer":
            return (mark(BLUE, check_mark(232, 656, .88)),
                    mark(RED, cross_mark(608, 656, 19) + [[(950, 657), (1002, 657)]]),
                    mark(BLUE, [[(166, 742), (430, 743), (695, 740)]]))
        raise ValueError(self.layout)

    def hook(self, im, stage):
        text(im, (149, 329), "看上一轮的两张回条", 43, INK, True)
        if stage >= 0:
            ticket(im, (152, 430, 513, 552), "42 号 · 上传", "配置文件没找到", RED, RED_PAPER)
        if stage >= 1:
            ticket(im, (755, 430, 1149, 552), "17 号 · 网关", "读取中", BLUE, BLUE_PAPER)
        if stage == 2:
            tag(im, 785, 638, "还有一张回条没到", ORANGE, AMBER_PAPER, 350)

    def independent(self, im, stage):
        text(im, (149, 319), "两份配置，各有各的工单", 42, INK, True)
        for index, (key, title, color, fill) in enumerate((
            (self.gateway, "17 号 · 网关", BLUE, BLUE_PAPER),
            (self.upload, "42 号 · 上传", ORANGE, AMBER_PAPER),
        )):
            if stage < index:
                break
            y = 396 + 145 * index
            ticket(im, (150, y, 445, y+109), title, "读重试次数", color, fill)
            ticket(im, (707, y, 1148, y+109), "配置文件", self.live["A"]["tasks"][key]["input"], color)
        if stage == 2:
            text(im, (856, 665), "各读各的文件", 38, BLUE, True)

    def missing(self, im, stage, resolved):
        text(im, (149, 327), "只移走上传配置，跟着时间格看", 41, INK, True)
        draw = ImageDraw.Draw(im)
        for y, label in ((468, "17 号 网关"), (581, "42 号 上传")):
            text(im, (150, y-25), label, 34, INK, True)
            draw.line((391, y, 1160, y), fill=LINE, width=3)
        for x, tick in ((414, 0), (680, self.event("A", self.upload, "failed")["tick"]),
                        (990, self.event("A", self.gateway, "completed")["tick"])):
            text(im, (x-34, 649), f"第 {tick} 格", 31, MUTED)
            draw.line((x, 623, x, 642), fill="#a19780", width=3)
        if stage >= 1:
            tag(im, 752, 553, "文件没找到", RED, RED_PAPER, 244)
        if resolved:
            tag(im, 998, 441, f"读到 {self.gateway_value}", BLUE, BLUE_PAPER, 169)

    def dependency(self, im, stage, resolved):
        text(im, (149, 312), "做计划前，先拿到上传的次数", 42, INK, True)
        ticket(im, (150, 390, 450, 502), "17 号 · 网关", "读自己的配置", BLUE, BLUE_PAPER)
        ticket(im, (755, 390, 1149, 502), "网关回条", f"读到 {self.gateway_value}" if resolved else "等网关读取", BLUE)
        ticket(im, (150, 557, 450, 682), "42 号 · 上传",
               self.live["B"]["receipts"][self.upload]["reason"] if stage == 2 else "读重试次数",
               RED if stage == 2 else ORANGE, RED_PAPER if stage == 2 else AMBER_PAPER)
        if stage >= 0:
            ticket(im, (755, 557, 1149, 682), "58 号 · 计划", "未启动" if stage == 2 else "等上传的重试次数", ORANGE)
        if stage >= 1:
            text(im, (494, 648), "需要上传的结果", 29, ORANGE, True)

    def shared(self, im, stage, resolved):
        text(im, (149, 315), "两个读取都要经过这块盘", 43, INK, True)
        ticket(im, (156, 381, 588, 496), "17 号 · 网关",
               "已请求停止" if resolved else "正在读取", BLUE, BLUE_PAPER)
        ticket(im, (735, 381, 1167, 496), "42 号 · 上传", "读盘失败" if stage == 2 else "正在读取",
               RED if stage == 2 else ORANGE, RED_PAPER if stage == 2 else AMBER_PAPER)
        if stage >= 0:
            box(im, (410, 574, 904, 691), RED_PAPER if stage == 2 else BLUE_PAPER,
                RED if stage == 2 else BLUE, radius=18)
            text(im, (433, 605), "配置盘", 47, RED if stage == 2 else BLUE, True)
            if stage == 2:
                text(im, (760, 610), "不可用", 38, RED, True)

    def cancel(self, im, stage):
        text(im, (149, 320), "17 号网关的停止记录", 44, INK, True)
        events = (self.event("C", self.gateway, "running"),
                  self.event("C", self.gateway, "cancel_requested"),
                  self.event("C", self.gateway, "cancelled"))
        for i, (x, label, color, fill) in enumerate(((216, "开始读取", BLUE, BLUE_PAPER),
            (585, "收到停止请求", ORANGE, AMBER_PAPER), (948, "确认工具停止", GREEN, BLUE_PAPER))):
            text(im, (x-41, 442), f"第 {events[i]['tick']} 格", 35, MUTED)
            if stage >= i:
                tag(im, max(148, x-91), 634, label, color, fill, 246)

    def report(self, im, stage):
        rows = ((self.upload, "42 号 上传", "失败", RED, RED_PAPER),
                (self.gateway, "17 号 网关", "已停止", GREEN, BLUE_PAPER),
                (self.plan, "58 号 计划", "未启动", ORANGE, AMBER_PAPER))
        for index, (key, heading, state, color, fill) in enumerate(rows[:stage+1]):
            y = 360 + 115 * index
            box(im, (147, y, 1175, y+98), fill, color, radius=11)
            text(im, (245, y+24), heading, 38, color, True)
            text(im, (521, y+23), state, 39, color, True)
            line_text(im, (724, y+27), self.live["C"]["receipts"][key]["reason"], 414, 33, INK)

    def puzzle(self, im, stage):
        answer = self.layout == "answer"
        text(im, (149, 319), "网关先读完，随后配置盘才出故障", 41, INK, True)
        early = self.event("D", self.gateway, "completed")
        fault = self.event("D", self.upload, "failed")
        for x, at, label, color, show in (
            (456, early["tick"], f"网关读到 {self.puzzle_value}", BLUE, answer or stage >= 1),
            (842, fault["tick"], "配置盘故障", RED, answer or stage >= 2),
        ):
            text(im, (x-50, 412), f"第 {at} 格", 35, color if show else MUTED, True)
            if show:
                tag(im, x-111, 515, label, color, BLUE_PAPER if color == BLUE else RED_PAPER, 246)
        if not answer:
            states = ("待填写",) * 3
        else:
            states = (f"保留 {self.puzzle_value}" if stage >= 0 else "待填写",
                      "失败" if stage >= 1 else "待填写", "未启动" if stage >= 1 else "待填写")
        for i, (head, state, color) in enumerate(zip(("网关", "上传", "计划"), states, (BLUE, RED, ORANGE), strict=True)):
            x = 147 + i * 345
            box(im, (x, 594, x+315, 692), CREAM, color, radius=12)
            text(im, (x+19, 605), head, 31, color, True)
            text(im, (x+137, 610), state, 38, INK if state != "待填写" else MUTED, True)
        if answer and stage == 2:
            text(im, (166, 696), "需要当前读数时，等盘恢复后再读", 33, BLUE, True)

    @lru_cache(maxsize=12)
    def background(self, stage, resolved):
        im = board(self.scene["title"]).copy()
        layout = self.layout
        if layout in ("prediction", "answer"):
            self.puzzle(im, stage)
        elif layout in ("missing", "dependency", "shared"):
            getattr(self, layout)(im, stage, resolved)
        else:
            getattr(self, layout)(im, stage)
        text(im, (1318, 316), "手边记录", 40, INK, True)
        for i, beat in enumerate(self.scene["beats"][:stage+1]):
            row_y = 408 + 105 * i
            ImageDraw.Draw(im).line((1319, row_y+64, 1773, row_y+64), fill="#d5c6a7", width=2)
            color = self.marks[i][0]
            box(im, (1320, row_y+2, 1362, row_y+44), CREAM, color, radius=8)
            text(im, (1332, row_y+4), str(i+1), 25, color, True)
            line_text(im, (1385, row_y-3), beat["label"], 391, 37, INK if i < stage else color, True)
            if i < stage:
                _, paths, width = self.marks[i]
                draw_paths(im, paths, color, width=width)
        return im

    def draw(self, frame):
        stage = sum(frame >= start for start in self.beats) - 1
        im = self.background(stage, frame >= self.resolved_at).copy()
        if stage >= 0:
            start, end, paths = self.strokes[stage]
            color, _, width = self.marks[stage]
            progress = min(1, (frame - start) / (end - start))
            tip = draw_paths(im, paths, color, progress, width)
            if tip and progress < 1:
                stamp_small_pen(im, tip)
        if frame >= self.write_at:
            progress = min(1, (frame - self.write_at) / self.write_frames)
            tip = write_text(im, self.scene["story"]["takeaway"], (159, 803), 58, BLUE, progress)
            if tip and progress < 1:
                stamp_small_pen(im, tip)
        if self.layout == "prediction" and frame >= self.pause_at:
            text(im, (1320, 680), "暂停，写下三个状态", 33, BLUE, True)
            elapsed = frame - self.pause_at
            remaining = 1 - (elapsed // 3 * 3) / (self.scene["frames"] - self.pause_at)
            draw = ImageDraw.Draw(im)
            draw.line((1321, 738, 1772, 738), fill="#ddceb0", width=6)
            draw.line((1321, 738, 1321 + round(451 * remaining), 738), fill=BLUE, width=6)
        return finish(im, self.scene, frame / FPS)

    def frames_with_changes(self):
        last = self.scene["frames"] - 1
        points = {0, last, self.resolved_at}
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
    text(im, (116, 81), "小电讲电路   /   驭者 · 卷一 03L", 43, BLUE, True)
    text(im, (108, 239), "一个工具报错，", 102, INK, True)
    text(im, (108, 384), "旁边的要停吗？", 102, INK, True)
    text(im, (116, 649), "顺着依赖线和共用配置盘找答案", 52, BLUE, True)
    box(im, (1110, 218, 1793, 839), CREAM, "#cbbc9e", radius=24)
    ticket(im, (1162, 275, 1447, 402), "42 号 · 上传", "文件没找到", RED, RED_PAPER)
    ticket(im, (1477, 275, 1742, 402), "17 号 · 网关", "正在读", BLUE, BLUE_PAPER)
    draw_paths(im, arrow_strokes([(1273, 423), (1273, 537), (1339, 585)]), ORANGE, width=8)
    draw_paths(im, arrow_strokes([(1611, 423), (1611, 537), (1548, 585)]), BLUE, width=8)
    box(im, (1234, 580, 1664, 745), AMBER_PAPER, "#c8a767", radius=14)
    text(im, (1284, 622), "要叫它停吗？", 53, INK, True)
    tip = draw_paths(im, [oval(1449, 658, 182, 62)], RED, .7, 8)
    stamp_small_pen(im, tip)
    im.save(target)
