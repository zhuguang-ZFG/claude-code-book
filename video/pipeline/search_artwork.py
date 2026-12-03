"""The nine scenes of the Glob/Grep lesson, driven by the offline experiment."""

from __future__ import annotations

from bisect import bisect_right
from functools import lru_cache
import math

from PIL import Image, ImageDraw

from .build_file_tools_lesson import SIZE, stamp_small_pen
from .chat_pilot import BLUE, FPS, INK, LINE, MUTED, ORANGE, PAPER, WHITE
from .chat_pilot import box, finish, font, text
from .handdraw_overlay import partial_paths, write_text


def circle(x, y, radius):
    return [(x + radius * math.cos(i * math.tau / 64),
             y + radius * math.sin(i * math.tau / 64)) for i in range(65)]


def drawing(kind):
    # Coordinates are on the left page. Each subpath starts with a real pen lift.
    folder = [(280, 445), (280, 367), (418, 367), (447, 397), (706, 397),
              (706, 562), (690, 580), (295, 581), (280, 564), (280, 445),
              (341, 444), (365, 421), (739, 421), (705, 565)]
    sheet = [(346, 576), (345, 340), (605, 340), (649, 384), (649, 575),
             (346, 576)]
    fold = [(605, 340), (604, 386), (650, 385)]
    lines = [[(384, y), (end, y - 1)] for y, end in ((423, 600), (465, 569), (507, 602))]
    branch = [[(317, 349), (317, 569)], [(317, 386), (411, 386)],
              [(317, 473), (411, 473)], [(317, 564), (410, 564)]]
    tree = branch + [[(422, y), (479, y), (488, y + 8), (632, y + 8),
                      (631, y + 39), (422, y + 39), (422, y)] for y in (361, 449, 539)]
    lens = [circle(526, 437, 85), circle(526, 437, 74),
            [(583, 501), (653, 572), (676, 549), (606, 482)]]
    bulb = [circle(518, 421, 74), [(473, 479), (484, 512), (552, 512), (564, 479)],
            [(484, 525), (549, 525)], [(493, 540), (542, 540)],
            [(502, 555), (535, 555)], [(500, 427), (519, 449), (537, 426)],
            [(519, 449), (519, 493)], [(398, 403), (372, 397)],
            [(637, 400), (668, 391)], [(518, 325), (518, 301)]]
    funnel = [[(303, 350), (727, 350), (578, 472), (578, 550), (480, 581),
               (480, 473), (303, 350)], [(369, 374), (659, 374)],
              [(409, 406), (614, 406)], [(455, 441), (576, 441)]]
    pair = [[(275, 380), (460, 378), (490, 409), (488, 561), (275, 563), (275, 380)],
            [(460, 378), (459, 410), (490, 409)],
            [(531, 359), (720, 359), (750, 390), (751, 542), (531, 543), (531, 359)],
            [(720, 359), (720, 391), (750, 390)],
            [(309, 449), (456, 449)], [(572, 431), (714, 431)]]
    return {"folder": [folder], "tree": tree, "page": [sheet, fold, *lines],
            "lens": [*lines, *lens], "pair": pair, "bulb": bulb, "funnel": funnel}[kind]


def plans(evidence):
    walk = evidence["walkthrough"]
    a, b, c, d = evidence["cases"]
    all_paths, active = walk["broad_paths"], walk["paths"]
    query, gateway = walk["query"], walk["gateway"]
    hits = [f"{hit['path']}:{hit['line']}" for hit in walk["matches"]]
    def step(kind, label, heading, rows, focus=None):
        return (kind, label, heading, tuple(rows), focus)
    return {
        "hook": [
            step("page", "网关工单", "把重试次数从 3 调到 5", ["服务　网关", "现在　重试三次", "目标　重试五次"]),
            step("pair", "不止一份配置", "这几份都写着重试三次", [gateway, "archive/gateway.yaml", "config/upload.yaml"]),
            step("bulb", "你会先翻哪一份？", "先选范围", ["配置目录　config/", "归档目录　archive/", "示例目录　docs/"])],
        "glob": [
            step("folder", "从项目目录开始", "Glob 寻找文件路径", ["目录　项目根目录", "想找　YAML 文件"]),
            step("tree", "也查子目录", walk["broad_pattern"], ["**/     子目录", "*.yaml  文件名后缀"]),
            step("folder", "返回路径清单", f"找到 {len(all_paths)} 份 YAML", all_paths)],
        "refine": [
            step("folder", "按完整文件名筛选", a["glob"]["pattern"], ["文件名　gateway.yaml", "目录　任意深度"]),
            step("pair", "同名文件来自两个目录", "找到两个 gateway.yaml", a["glob"]["paths"]),
            step("funnel", "把起点移到配置目录", "在 config/ 中找 gateway.yaml", [gateway], 0)],
        "grep": [
            step("lens", "看看文件里写了什么", "搜索 3 会命中哪些行？", walk["gateway_lines"]),
            step("page", "只留完整的设置行", query, walk["gateway_lines"], 1),
            step("lens", "同一匹配的三种读法", "选择返回格式", ["文件名　gateway.yaml", "内容行　retry_limit: 3", "计数　　这份文件有 1 行"])],
        "combine": [
            step("tree", "配置目录里的候选", walk["scope_pattern"], active),
            step("lens", "两份配置都是三次", query, hits),
            step("page", "核对服务名称", gateway, walk["gateway_lines"], 0)],
        "filter": [
            step("funnel", "收紧目录", "从项目根目录到 config/", [f"全部 YAML　{len(all_paths)} 份", f"配置目录　{len(active)} 份", walk["scope_pattern"]]),
            step("lens", "收紧正则表达式", "把数字改成完整的设置行", ["3", query, "对照同一份文件的匹配行"], 1),
            step("bulb", "每次只加一个条件", "直接告诉 Grep 在哪里搜", ["path     config/", "glob     *.yaml", query])],
        "empty": [
            step("folder", "先看文件名模式", c["glob"]["pattern"], ["找到的路径　0", "要检查　起点目录和文件名"], 0),
            step("lens", "再看候选里的匹配", d["grep"]["pattern"], [f"搜索的文件　{len(d['grep']['searched'])}", "匹配的行　　0", "要检查　拼写、数值和过滤条件"], 1),
            step("page", "查看搜索记录", "同样是零，检查的地方不同", ["C　路径清单为空", "D　有 3 条路径，内容未命中", "工具报错时先读错误信息"])],
        "exercise": [
            step("pair", "从四个案例中选一个", "写下你会检查什么", [f"{case['case']}　{case['label'].split('：')[0]}" for case in (a, b, c, d)]),
            step("bulb", "先暂停，猜一猜", "C 和 D 都会找到零条匹配", ["先看 Glob 返回几条路径", "再看 Grep 查了几个文件"]),
            step("page", "带着猜测跑练习", "在解压后的目录运行", ["python exercise.py --test", "python exercise.py --case C", "python exercise.py --case D"])],
        "review": [
            step("bulb", "缺哪条线索？", "选出下一步", ["缺路径　按目录和文件名找", "缺原文　搜文件里的匹配行"]),
            step("lens", "回到网关的三次重试", gateway, walk["gateway_lines"], 1),
            step("tree", "下一集 · AgentTool", "怎样把一项任务交出去？", ["分出一项子任务", "子智能体处理", "接回结果"])],
    }


def line_text(im, xy, label, max_width, size, color=INK, bold=False, mono=False):
    while size > 24 and font(size, bold, mono).getlength(label) > max_width:
        size -= 1
    text(im, xy, label, size, color, bold, mono)


@lru_cache(maxsize=12)
def stationery(title):
    im = Image.new("RGB", SIZE, PAPER)
    d = ImageDraw.Draw(im)
    for x in range(60, 1862, 38):
        for y in range(282, 792, 38):
            d.ellipse((x, y, x + 1, y + 1), fill="#ded7c9")
    text(im, (145, 62), "小电讲电路", 36, BLUE, True)
    text(im, (1320, 66), "驭者 · 卷一 03G", 32, MUTED)
    text(im, (145, 129), title, 65, INK, True)
    d.line((147, 247, 1765, 247), fill=LINE, width=3)
    box(im, (873, 328, 1744, 752), "#d9d3c7", "#d9d3c7", radius=15)
    box(im, (860, 318, 1732, 740), WHITE, LINE, width=3, radius=15)
    return im


class Artwork:
    def __init__(self, scene, evidence):
        self.scene = scene
        self.steps = plans(evidence)[scene["story"]["layout"]]
        self.beat_frames = [round(beat["start"] * FPS) for beat in scene["beats"]]
        self.write_at = round(scene["writing_start"] * FPS)
        self.write_frames = min(5 * FPS, scene["frames"] - self.write_at - 8)
        self.strokes = []
        for i, (first, step) in enumerate(zip(self.beat_frames, self.steps, strict=True)):
            boundary = (self.beat_frames + [self.write_at])[i + 1]
            last = min(first + 3 * FPS, boundary - 2)
            self.strokes.append((first, last, drawing(step[0])))
        if self.write_frames < FPS or any(b <= a for a, b, _ in self.strokes):
            raise ValueError(f"Overlapping pen windows in scene {scene['id']}")

    def frames_with_changes(self):
        end = self.scene["frames"]
        changes = {0, end - 1}
        for cue in self.scene["cues"]:
            for t in (cue["start"], cue["end"] + .08):
                changes.update((math.ceil(t * FPS), math.ceil(t * FPS) + 1))
        for first, last, _ in self.strokes:
            changes.update(range(first, min(end, last + 2 * FPS + 2)))
        changes.update(range(self.write_at, self.write_at + self.write_frames + 2))
        return sorted(n for n in changes if 0 <= n < end)

    @lru_cache(maxsize=32)
    def board(self, index):
        im = stationery(self.scene["title"]).copy()
        kind, label, heading, rows, focus = self.steps[index]
        color = (BLUE, ORANGE, BLUE)[index]
        text(im, (167, 663), label, 42, color, True)
        d = ImageDraw.Draw(im)
        for i in range(3):
            d.rounded_rectangle((169 + i * 76, 735, 234 + i * 76, 742), 3,
                                fill=color if i <= index else LINE)
        line_text(im, (902, 353), heading, 783, 44, color, True, heading.isascii())
        d.line((904, 434, 1685, 434), fill=LINE, width=3)
        for i, value in enumerate(rows):
            y = 454 + i * 52
            if i == focus:
                d.rounded_rectangle((901, y - 1, 1687, y + 47), 7, fill="#f6e4bd")
            line_text(im, (923, y + 1), value, 753, 36, INK, mono=value.isascii())
        return im

    def draw(self, frame):
        pos = bisect_right(self.beat_frames, frame) - 1
        im = self.board(max(0, pos)).copy()
        if pos >= 0:
            kind = self.steps[pos][0]
            first, last, paths = self.strokes[pos]
            progress = min(1, (frame - first) / (last - first))
            lines, tip = partial_paths(paths, progress)
            d = ImageDraw.Draw(im)
            for path in lines:
                d.line(path, fill=INK, width=7, joint="curve")
            if tip and 0 < progress < 1:
                stamp_small_pen(im, tip)
            if frame >= last:
                slide = min(1, (frame - last) / (2 * FPS))
                ease = slide * slide * (3 - 2 * slide)
                if kind in ("folder", "pair", "tree"):
                    # The path tag slides into the folder after the pen lifts.
                    x = round(260 + 150 * ease)
                    box(im, (x, 589, x + 155, 636), "#e0edf0", BLUE, width=2, radius=6)
                    text(im, (x + 18, 590), "PATH", 34, BLUE, True, True)
                elif kind in ("page", "lens", "funnel"):
                    y = round(407 + 108 * ease)
                    d.line((389, y, 592, y), fill=ORANGE, width=5)
                    d.ellipse((586, y - 6, 598, y + 6), fill=ORANGE)
                elif slide < 1:
                    radius = round(84 + ease * 22)
                    d.arc((518-radius, 421-radius, 518+radius, 421+radius),
                          195, 336, fill=ORANGE, width=5)
        if frame >= self.write_at:
            progress = min(1, (frame - self.write_at) / self.write_frames)
            tip = write_text(im, self.scene["story"]["takeaway"], (214, 808), 51, BLUE, progress)
            if tip and progress < 1:
                stamp_small_pen(im, tip)
        return finish(im, self.scene, frame / FPS)


def cover(target, evidence):
    walkthrough = evidence["walkthrough"]
    im = Image.new("RGB", SIZE, PAPER)
    text(im, (135, 85), "小电讲电路    /    驭者 · 卷一 03G", 39, BLUE, True)
    text(im, (130, 222), "文件这么多，", 112, INK, True)
    text(im, (130, 368), "先找哪一个？", 112, INK, True)
    d = ImageDraw.Draw(im)
    for path in drawing("folder"):
        d.line([(x + 780, y) for x, y in path], fill=BLUE, width=9, joint="curve")
    for path in drawing("lens")[3:]:
        d.line([(x + 925, y + 148) for x, y in path], fill=ORANGE, width=9, joint="curve")
    text(im, (137, 662), "Glob 找路径   /   Grep 搜内容", 55, BLUE, True)
    text(im, (144, 812), walkthrough["gateway"], 44, INK, mono=True)
    stamp_small_pen(im, (1497, 716))
    im.save(target)
