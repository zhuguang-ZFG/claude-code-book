"""Draw the confirmation slips and execution receipts for volume one 04D."""

from functools import lru_cache
import math

from PIL import Image, ImageDraw

from .build_file_tools_lesson import SIZE, stamp_small_pen
from .chat_pilot import BLUE, FPS, GREEN, INK, MUTED, ORANGE, RED, box, finish, text
from .context_artwork import Artwork as TimedArtwork, icon, ribbon, slot
from .handdraw_overlay import write_text
from .handoff_artwork import PAPER, draw_paths
from .permission_artwork import arrow
from .review_artwork import CREAM, EDGE, TINT, rail, ring, ticket
from .search_artwork import line_text


MARKS = {
    "opening": ((BLUE, [rail(207, 399, 210)]), (BLUE, [rail(385, 477, 288)]),
                (ORANGE, [rail(387, 546, 248)])),
    "waiting": ((BLUE, [rail(206, 398, 237)]), (ORANGE, arrow(850, 428, 1017)),
                (BLUE, [ring(1043, 562, 673, 112)])),
    "matching": ((GREEN, [rail(207, 398, 271)]), (BLUE, arrow(860, 467, 1034)),
                 (GREEN, [ring(1051, 609, 681, 121)])),
    "changed": ((BLUE, [rail(386, 534, 238)]), (RED, [rail(1260, 534, 229)]),
                (RED, [ring(479, 601, 953, 111)])),
    "scope": ((GREEN, [ring(730, 320, 461, 91)]), (GREEN, arrow(732, 465, 475, -1)),
              (BLUE, [rail(1092, 655, 470)])),
    "prediction": ((GREEN, [rail(207, 398, 220)]), (BLUE, [rail(1083, 398, 220)]),
                   (ORANGE, [rail(288, 697, 618), rail(1062, 697, 552)])),
    "answer": ((ORANGE, [rail(1083, 398, 228)]), (ORANGE, [rail(1080, 685, 295)]),
               (BLUE, [rail(1093, 735, 519)])),
    "recap": tuple((color, [rail(x + 34, 598, 273)])
                   for x, color in zip((157, 739, 1321), (BLUE, ORANGE, GREEN), strict=True)),
}


@lru_cache(maxsize=8)
def board(title):
    image = Image.new("RGB", SIZE, PAPER)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 30, 1080), fill="#ddcbaa")
    text(image, (108, 54), "小电讲电路", 39, BLUE, True)
    text(image, (1442, 63), "驭者 · 卷一 04D", 34, MUTED)
    line_text(image, (108, 124), title, 1690, 69, INK, True)
    draw.line((110, 230, 1809, 230), fill=EDGE, width=3)
    box(image, (112, 276, 1821, 778), "#dfcfb3", "#dfcfb3", radius=22)
    box(image, (104, 267, 1813, 769), CREAM, EDGE, radius=22)
    for y in range(298, 750, 39):
        draw.line((137, y, 1780, y), fill="#f0e8d8", width=2)
    return image


def slip(image, x, y, width, call, color, *, state="", fields=2):
    box(image, (x + 5, y + 7, x + width + 5, y + 235), "#e4d5b9", "#e4d5b9", radius=17)
    box(image, (x, y, x + width, y + 228), CREAM, color, radius=17)
    box(image, (x + 1, y + 1, x + width - 1, y + 76), TINT[color], TINT[color], radius=16)
    text(image, (x + 31, y + 15), f"{call['request_id']} 号请求", 42, color, True)
    if state:
        text(image, (x + width - 245, y + 22), state, 34, color, True)
    draw = ImageDraw.Draw(image)
    draw.line((x + 30, y + 148, x + width - 30, y + 148), fill=EDGE, width=2)
    if fields >= 1:
        text(image, (x + 32, y + 98), "工具和命令", 31, MUTED, True)
        line_text(image, (x + 213, y + 94), f"{call['tool']} · {call['command']}", width - 246, 34, INK, True, True)
    if fields >= 2:
        text(image, (x + 32, y + 166), "工作目录", 31, MUTED, True)
        text(image, (x + 213, y + 161), call["directory"], 42, color, True, True)


class Artwork(TimedArtwork):
    def __init__(self, scene, evidence):
        self.scene = scene
        self.layout = scene["story"]["layout"]
        self.original = evidence["walkthrough"]["original"]
        self.cases = {entry["case"]: entry["result"] for entry in evidence["cases"]}
        self.beats = [round(beat["start"] * FPS) for beat in scene["beats"]]
        self.write_at = round(scene["writing_start"] * FPS)
        self.write_frames = min(4 * FPS, scene["frames"] - self.write_at - FPS // 2)
        self.pause_at = max(self.write_at + self.write_frames, math.ceil(scene["duration"] * FPS))
        if self.write_frames < FPS:
            raise ValueError(f"Not enough time to handwrite scene {scene['id']}")
        self.motions = []
        self.strokes = []
        for beat, limit, (_, paths) in zip(self.beats, self.beats[1:] + [self.write_at],
                                           MARKS[self.layout], strict=True):
            motion = min(round(.72 * FPS), (limit - beat) // 3)
            start = beat + motion
            end = min(start + round(2.65 * FPS), limit - 2)
            if motion <= 0 or end - start < FPS // 3:
                raise ValueError(f"Not enough time to draw scene {scene['id']}")
            self.motions.append(motion)
            self.strokes.append((start, end, paths))

    def opening(self, image, stage, frame):
        if stage >= 0:
            slip(image, 175, 325 + self.slide(0, frame, 29), 780, self.original,
                 BLUE, state="确认单", fields=stage)
        if stage >= 1:
            icon(image, "lens", 1151, 356, 1.1, BLUE)
            text(image, (1361, 389), "要做什么？", 53, BLUE, True)
        if stage >= 2:
            icon(image, "folder", 1151, 515, 1.1, ORANGE)
            text(image, (1361, 553), "在哪儿做？", 53, ORANGE, True)
            ribbon(image, 175, 628 + self.slide(2, frame, 26), 780, "读完再决定", BLUE)

    def waiting(self, image, stage, frame):
        if stage >= 0:
            slip(image, 175, 325 + self.slide(0, frame, 30), 666, self.original, BLUE, state="已发出")
        if stage >= 1:
            ticket(image, (1043, 367 + self.slide(1, frame, 40), 673), "确认状态", self.cases["A"]["status"], ORANGE)
        if stage >= 2:
            slot(image, 1043, 562, 673, "执行回条", "", BLUE)

    def matching(self, image, stage, frame):
        result = self.cases["B"]
        if stage >= 0:
            slip(image, 175, 325, 665, result["approved"], GREEN, state="本次允许")
        if stage >= 1:
            slip(image, 1051 + self.slide(1, frame, 48), 325, 681,
                 result["candidate"], BLUE, state="复核通过")
            ribbon(image, 175, 627, 665, "编号、命令、目录均一致", GREEN)
        if stage >= 2:
            receipt = result["receipt"]
            ticket(image, (1051, 609 + self.slide(2, frame, 30), 681),
                   f"{receipt['request_id']} 号回条 · 退出码 {receipt['exit_code']}",
                   receipt["summary"], GREEN)

    def changed(self, image, stage, frame):
        result = self.cases["C"]
        if stage >= 0:
            slip(image, 175, 315, 673, result["approved"], BLUE, state="确认目录")
        if stage >= 1:
            slip(image, 1051 + self.slide(1, frame, 45), 315, 681,
                 result["candidate"], RED, state="执行参数")
        if stage >= 2:
            ticket(image, (479, 599 + self.slide(2, frame, 27), 953), "暂停执行", result["status"], RED)

    def scope(self, image, stage, frame):
        if stage >= 0:
            offset = self.slide(0, frame, -31)
            box(image, (737, 327 + offset, 1198, 418 + offset), "#e4d5b9", "#e4d5b9", radius=11)
            box(image, (730, 320 + offset, 1191, 411 + offset), TINT[GREEN], GREEN, radius=11)
            text(image, (812, 333 + offset), "本次允许", 57, GREEN, True)
        if stage >= 1:
            slip(image, 175 + self.slide(1, frame, -40), 466, 661, self.original, GREEN, state="本次允许")
        if stage >= 2:
            candidate = self.cases["D"]["candidate"]
            box(image, (1055, 515 + self.slide(2, frame, 39), 1721, 690), CREAM, BLUE, radius=16)
            text(image, (1091, 534 + self.slide(2, frame, 39)), f"下次 · {candidate['request_id']} 号", 46, BLUE, True)
            text(image, (1091, 607 + self.slide(2, frame, 39)), "按这一次请求检查", 43, INK, True)

    def prediction(self, image, stage, frame):
        result = self.cases["D"]
        if stage >= 0:
            slip(image, 175, 325, 673, result["approved"], GREEN, state="本次允许")
        if stage >= 1:
            slip(image, 1051 + self.slide(1, frame, 43), 325, 681, result["candidate"], BLUE, state="新确认单")
        if stage >= 2:
            slot(image, 174, 586, 742, "18 号确认状态", "", ORANGE)
            slot(image, 1018, 586, 713, "18 号执行回条", "", BLUE)
        if frame >= self.pause_at:
            remaining = self.scene["frames"] - frame
            progress = remaining / (self.scene["frames"] - self.pause_at)
            draw = ImageDraw.Draw(image)
            draw.line((174, 745, 1730, 745), fill=EDGE, width=8)
            draw.line((174, 745, 174 + round(1556 * progress), 745), fill=ORANGE, width=8)
            text(image, (761, 703), f"留 {math.ceil(remaining / FPS)} 秒想想", 34, ORANGE, True)

    def answer(self, image, stage, frame):
        result = self.cases["D"]
        if stage >= 0:
            slip(image, 175, 325, 673, result["approved"], GREEN, state="本次允许")
            slip(image, 1051, 325, 681, result["candidate"], ORANGE, state="新确认单")
        if stage >= 1:
            ticket(image, (1051, 560 + self.slide(1, frame, 23), 681), "18 号确认状态", "待确认", ORANGE)
        if stage >= 2:
            text(image, (1083, 690), "执行回条留空", 38, BLUE, True)

    def recap(self, image, stage, frame):
        steps = (("lens", "读操作", "工具、命令和工作目录", BLUE),
                 ("check", "对批准", "请求编号和允许范围", ORANGE),
                 ("sheet", "填回条", "对应的请求与退出码", GREEN))
        for index, (name, label, note, color) in enumerate(steps[:stage + 1]):
            x = 157 + index * 582
            y = 322 + self.slide(index, frame, 35)
            box(image, (x, y, x + 441, y + 302), TINT[color], color, radius=21)
            icon(image, name, x + 38, y + 20, .9, color)
            text(image, (x + 33, y + 145), label, 57, color, True)
            line_text(image, (x + 35, y + 224), note, 378, 34, INK, True)
        if frame >= self.write_at:
            text(image, (169, 667), "下一集 · 谁作出的权限决定", 37, BLUE, True)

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


def cover(target, evidence):
    image = Image.new("RGB", SIZE, PAPER)
    ImageDraw.Draw(image).rectangle((0, 0, 32, 1080), fill="#ddcbaa")
    text(image, (110, 103), "小电讲电路   /   驭者 · 卷一 04D", 45, BLUE, True)
    text(image, (105, 276), "点允许前", 124, INK, True)
    text(image, (105, 448), "这张单怎么看？", 116, INK, True)
    text(image, (113, 812), "第 4 章精讲  ·  先读命令、目录和编号", 46, BLUE, True)
    slip(image, 1111, 332, 688, evidence["walkthrough"]["original"], BLUE, state="确认单")
    ribbon(image, 1111, 612, 688, "本次允许对应哪一单？", ORANGE)
    point = draw_paths(image, arrow(1154, 767, 1482), BLUE, .88, width=10)
    stamp_small_pen(image, point)
    image.save(target)
