"""Draw 03H's task slip and evidence, in the order the narrator discusses them."""

from functools import lru_cache
import math

from PIL import Image, ImageDraw

from .build_file_tools_lesson import SIZE, stamp_small_pen
from .chat_pilot import BLUE, FPS, INK, LINE, MUTED, ORANGE, WHITE, box, finish, text
from .handdraw_overlay import partial_paths, write_text
from .search_artwork import line_text

PAPER = "#f5ebd7"
LEFTS = (118, 723, 1328)
CARD_WIDTH = 470


def circle(x, y, radius):
    return [(x + radius * math.cos(i * math.tau / 48), y + radius * math.sin(i * math.tau / 48))
            for i in range(49)]


SHEET = [[(25, 12), (125, 10), (151, 35), (150, 120), (23, 123), (25, 12)],
         [(125, 11), (124, 37), (152, 35)]]
LINES = [[(41, 53), (127, 52)], [(42, 75), (112, 74)], [(42, 97), (126, 96)]]
MARK = [[(54, 77), (77, 99), (122, 47)]]
ICONS = {
    "sheet": SHEET + LINES,
    "check": SHEET + MARK,
    "folder": [[(5, 47), (5, 27), (75, 27), (87, 41), (169, 40), (167, 105),
                (157, 118), (8, 117), (5, 47)], [(8, 59), (44, 58), (55, 49), (177, 49), (162, 108)]],
    "bubble": [[(9, 21), (160, 21), (170, 30), (169, 90), (159, 101), (64, 101),
                (34, 123), (37, 101), (13, 100), (7, 89), (9, 21)],
               [(43, 52), (137, 51)], [(43, 73), (110, 72)]],
    "question": [circle(89, 62, 53), [(67, 48), (75, 35), (99, 34), (110, 43),
                 (110, 56), (89, 72), (88, 82)], [(88, 92), (89, 95)]],
    "bag": [[(13, 52), (162, 51), (164, 113), (14, 115), (13, 52)],
            [(59, 50), (61, 31), (71, 23), (111, 23), (120, 32), (120, 51)],
            [(14, 76), (162, 74)], [(78, 70), (97, 70), (97, 83), (78, 83), (78, 70)]],
    "lens": [circle(77, 54, 40), circle(77, 54, 33),
             [(103, 84), (144, 124), (155, 111), (111, 74)], [(53, 55), (96, 54)]],
    "notebook": [[(26, 14), (149, 13), (149, 118), (25, 120), (26, 14)],
                 [(48, 15), (47, 119)], *[[(18, y), (36, y)] for y in (31, 54, 78, 101)],
                 [(64, 48), (128, 47)], [(63, 72), (123, 71)]],
    "clock": [circle(91, 67, 51), [(90, 30), (90, 68), (119, 82)],
              [(47, 29), (57, 18)], [(130, 18), (140, 28)]],
    "stop": [[(55, 17), (120, 17), (149, 47), (149, 91), (121, 118), (55, 118),
              (27, 89), (28, 48), (55, 17)], [(56, 68), (121, 67)]],
    "branch": [[(28, 70), (82, 70), (82, 35), (147, 35)], [(82, 70), (82, 103), (146, 103)],
               [(132, 24), (148, 35), (133, 46)], [(132, 92), (148, 103), (133, 114)]],
}


def steps(evidence):
    work = evidence["walkthrough"]
    a, b, c, d = evidence["cases"]
    path = work["reply"]["path"]
    lines = work["gateway_lines"]
    locator = f"{path}:{work['reply']['line']}"
    return [
        [("folder", "两份配置", "网关 / 上传服务", "都写着重试三次"),
         ("bubble", "帮手的回答", "“三次，查好了。”", "你会用这条回复吗？"),
         ("question", "主对话追问", "你读的是哪份文件？", "请带回出处")],
        [("branch", "主对话的两件事", "查现在的数值", "决定是否要修改"),
         ("sheet", "递出的任务单", "查网关现在写了几次", "只读当前配置"),
         ("lens", "子智能体的工作", "找文件，读设置", "交回可复查的证据")],
        [("question", "刚才那个？", "目标不明", "帮手先停在这里"),
         ("folder", "查找范围", "config/ 里的网关", "先放下归档"),
         ("sheet", "回来交什么", "路径 + 行号 + 原文", "分不清服务就问")],
        [("notebook", "主对话的笔记", "用户在考虑五次", "保留后续决定"),
         ("notebook", "帮手的笔记", "本例只收到任务单", "独立记录查找过程"),
         ("folder", "共用项目", path, "写入可能影响另一边")],
        [("bag", "工具袋", "查找 / 读取", "这次只做检查"),
         ("sheet", "任务与能力", "任务单写明只读", "工具清单单独配置"),
         ("stop", "尝试写入", work["blocked"], "网关文件保持原样")],
        [("folder", "回条里的路径", path, "先核对目录"),
         ("sheet", f"第 {work['reply']['line']} 行", work["reply"]["quote"], "带回原文"),
         ("check", "主对话重读", lines[0], lines[1])],
        [("sheet", "C 的回条", c["reply"]["path"], c["reply"]["quote"]),
         ("stop", "对象不对", c["result"]["after"].split("：")[-1], "退回，指定网关重查"),
         ("clock", "D 的旧回条", d["reply"]["quote"], d["result"]["after"].split("：")[-1])],
        [("notebook", "你当主对话", "A  有出处    B  缺对象", "C  邻居家    D  旧回条"),
         ("question", "暂停，选一张", "接收？追问？重读？", "先说说你的理由"),
         ("lens", "打开练习", "python exercise.py", "--case C  或  --case D")],
        [("sheet", "交出问题", "哪件事，什么范围？", "约好怎么交回证据"),
         ("check", "接回证据", locator, a["reply"]["quote"]),
         ("branch", "03I · 工具调用", "哪些能一起跑？", "哪些得排队？")],
    ]


def draw_paths(im, paths, color, progress=1, width=6):
    visible, tip = partial_paths(paths, progress)
    pen = ImageDraw.Draw(im)
    for stroke in visible:
        pen.line(stroke, fill=color, width=width, joint="curve")
    return tip


def offset_icon(kind, x, y, scale):
    return [[(x + px * scale, y + py * scale) for px, py in line] for line in ICONS[kind]]


@lru_cache(maxsize=18)
def paper(title, returning):
    im = Image.new("RGB", SIZE, PAPER)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 29, 1080), fill="#dfd1b4")
    text(im, (119, 53), "小电讲电路", 38, BLUE, True)
    text(im, (1442, 63), "驭者 · 卷一 03H", 32, MUTED)
    text(im, (116, 136), title, 76, INK, True)
    d.line((120, 267, 1800, 267), fill="#bcb09a", width=3)
    text(im, (122, 290), "工作台  /  " + ("回条送回主对话" if returning else "跟着任务单走"), 33, MUTED)
    for x in LEFTS:
        d.line((x + 14, 716, x + CARD_WIDTH - 15, 716), fill=LINE, width=3)
    return im


class Artwork:
    def __init__(self, scene, evidence):
        self.scene = scene
        self.cards = steps(evidence)[scene["id"] - 1]
        self.returning = scene["id"] in (6, 7)
        positions = LEFTS[::-1] if self.returning else LEFTS
        self.positions = positions
        self.beats = [round(beat["start"] * FPS) for beat in scene["beats"]]
        self.write_at = round(scene["writing_start"] * FPS)
        self.write_frames = min(5 * FPS, scene["frames"] - self.write_at - 10)
        boundaries = self.beats[1:] + [self.write_at]
        self.strokes = []
        for idx, (start, limit) in enumerate(zip(self.beats, boundaries, strict=True)):
            end = min(start + 4 * FPS, limit - 2)
            if end <= start or self.write_frames < FPS:
                raise ValueError(f"Overlapping narration anchors in scene {scene['id']}")
            paths = offset_icon(self.cards[idx][0], positions[idx] + 135, 405, 1.12)
            self.strokes.append((start, end, paths))

    @lru_cache(maxsize=8)
    def board(self, active):
        im = paper(self.scene["title"], self.returning).copy()
        for idx in range(active + 1):
            x = self.positions[idx]
            _, heading, first, second = self.cards[idx]
            color = (BLUE, ORANGE, BLUE)[idx]
            box(im, (x + 6, 391, x + CARD_WIDTH + 6, 738), "#ded0b9", "#ded0b9", radius=12)
            box(im, (x, 383, x + CARD_WIDTH, 730), WHITE, LINE, radius=12)
            d = ImageDraw.Draw(im)
            d.line((x + 16, 386, x + CARD_WIDTH - 16, 386), fill=color, width=5)
            line_text(im, (x + 24, 552), heading, CARD_WIDTH - 45, 42, color, True)
            line_text(im, (x + 24, 611), first, CARD_WIDTH - 44, 36, mono=first.isascii())
            line_text(im, (x + 24, 667), second, CARD_WIDTH - 44, 34, mono=second.isascii())
            if idx < active:
                draw_paths(im, self.strokes[idx][2], INK)
        return im

    def draw(self, frame):
        active = sum(frame >= start for start in self.beats) - 1
        im = self.board(active).copy()
        if active >= 0:
            start, end, paths = self.strokes[active]
            pct = min(1, (frame - start) / (end - start))
            tip = draw_paths(im, paths, INK, pct)
            if tip and 0 < pct < 1:
                stamp_small_pen(im, tip)
            for idx in range(1, active + 1):
                # A folded paper traverses the actual gap in the direction of the handoff.
                left = min(self.positions[idx - 1], self.positions[idx]) + CARD_WIDTH
                direction = -1 if self.returning else 1
                origin = left + (117 if self.returning else 18)
                travel = min(1, (frame - self.beats[idx]) / (FPS * 1.5))
                x = origin + direction * 92 * (travel * travel * (3 - 2 * travel))
                y = 550 - round(20 * math.sin(travel * math.pi))
                d = ImageDraw.Draw(im)
                d.line((left + 12, 552, left + 120, 552), fill="#b9a78a", width=2)
                d.polygon(((x - 16, y - 10), (x + 15, y - 10), (x + 15, y + 10), (x - 16, y + 10)),
                          fill="#ffe0a3", outline=ORANGE, width=2)
                d.line(((x - 16, y - 10), (x, y + 2), (x + 15, y - 10)), fill=ORANGE, width=2)
        if frame >= self.write_at:
            pct = min(1, (frame - self.write_at) / self.write_frames)
            tip = write_text(im, self.scene["story"]["takeaway"], (166, 797), 56, BLUE, pct)
            if tip and pct < 1:
                stamp_small_pen(im, tip)
        return finish(im, self.scene, frame / FPS)

    def frames_with_changes(self):
        last = self.scene["frames"] - 1
        points = {0, last}
        for cue in self.scene["cues"]:
            for t in (cue["start"], cue["end"] + .08):
                frame = math.ceil(t * FPS)
                points.update((frame, frame + 1))
        for first, end, _ in self.strokes:
            points.update(range(first, max(end, first + 2 * FPS) + 2))
        points.update(range(self.write_at, self.write_at + self.write_frames + 2))
        return {p for p in points if 0 <= p <= last}


def cover(target, evidence):
    im = Image.new("RGB", SIZE, PAPER)
    text(im, (120, 75), "小电讲电路   /   驭者 · 卷一 03H", 42, BLUE, True)
    text(im, (113, 224), "一项任务，", 115, INK, True)
    text(im, (113, 382), "怎么交给子智能体？", 103, INK, True)
    text(im, (123, 650), "两份配置都写着“三次”", 57, ORANGE, True)
    text(im, (123, 760), "收到回条，你会信哪一张？", 47, INK)
    box(im, (1210, 242, 1735, 803), WHITE, LINE, radius=16)
    draw_paths(im, offset_icon("sheet", 1314, 291, 1.85), BLUE, width=9)
    line_text(im, (1240, 589), evidence["walkthrough"]["reply"]["path"], 465, 39, INK, mono=True)
    text(im, (1240, 682), "第 2 行   /   回到原文", 38, ORANGE, True)
    stamp_small_pen(im, (1552, 696))
    im.save(target)
