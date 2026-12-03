"""Draw 03J's incoming tool block, readiness gates and measured teaching timelines."""

from functools import lru_cache

from PIL import Image, ImageDraw

from .build_file_tools_lesson import SIZE, stamp_small_pen
from .chat_pilot import BLUE, FPS, INK, LINE, MUTED, ORANGE, WHITE, box, finish, text
from .handdraw_overlay import write_text
from .handoff_artwork import Artwork as TimedArtwork
from .handoff_artwork import PAPER, draw_paths, offset_icon
from .search_artwork import line_text


def sec(ticks):
    return f"{ticks / 10:.1f}"


def notes_for(scene, cases):
    slip, base, limited, puzzle = (cases[k] for k in "ABCD")
    times = {e["event"]: e["at"] for e in slip["events"]}
    stream, batch = base["stream"], base["batch"]
    early, late = puzzle["stream"], puzzle["ordered"]
    return {
        1: [("folder", "翻开配置", f"网关重试次数  {slip['value']}"), ("sheet", "收到半张纸条", "只知道文件名的开头"),
            ("question", "文件名拼齐了", "这一刻可以按下去吗？")],
        2: [("sheet", "收到右花括号", "暂存参数碎片"), ("check", "本次调用收全", "解析并校验路径类型"),
            ("bubble", "整段回答", "其他内容还能接着来")],
        3: [("lens", "检查格式", "路径应当是一段文字"), ("check", "许可到手", f"{sec(times['permitted'])} 秒"),
            ("clock", "空位腾出来", f"{sec(slip['start'])} 秒，读取启动")],
        4: [("bag", "五个空位", "五份独立工单"), ("clock", "依次就绪", "每份都做一秒"),
            ("branch", "两种起跑法", "两边都能并发")],
        5: [("branch", "就绪即出发", f"A 从 {sec(stream['spans'][0]['start'])} 秒开始"),
            ("check", "第一张到手", f"{sec(stream['first_result'])} 秒收到 A"),
            ("clock", "等整段回答", f"{sec(batch['first_result'])} 秒才有第一张")],
        6: [("lens", "只留下 E", f"{sec(stream['spans'][-1]['ready'])} 秒就绪"), ("check", "第五张到手", f"两边都是 {sec(stream['all_results'])} 秒"),
            ("notebook", "你的用途", "先看一份，还是等全套？")],
        7: [("bag", "只留一个空位", "五份工作轮流坐"), ("clock", "轮到第二份", f"{sec(limited['stream']['spans'][1]['start'])} 秒开工"),
            ("check", "最后一份收齐", f"{sec(limited['stream']['all_results'])} 秒 / {sec(limited['batch']['all_results'])} 秒")],
        8: [("sheet", "只改 A 的耗时", "五个空位都放回来"), ("question", "先写两个答案", "谁先做完？何时收齐？"),
            ("notebook", "再想一步", "若按原顺序交呢？")],
        9: [("check", f"{early['first_done_id']} 先做完", f"{sec(early['first_done'])} 秒"), ("clock", "A 最后做完", f"{sec(early['all_results'])} 秒"),
            ("sheet", "B 交到手里", f"按原顺序要等到 {sec(late['spans'][1]['delivered'])} 秒")],
    }[scene]


@lru_cache(maxsize=10)
def paper(title):
    im = Image.new("RGB", SIZE, PAPER)
    draw = ImageDraw.Draw(im)
    draw.rectangle((0, 0, 24, 1080), fill="#d9cdb6")
    text(im, (112, 55), "小电讲电路", 39, BLUE, True)
    text(im, (1450, 60), "驭者 · 卷一 03J", 35, MUTED)
    text(im, (109, 135), title, 73, INK, True)
    draw.line((112, 257, 1806, 257), fill="#bcae95", width=3)
    box(im, (105, 296, 1188, 749), WHITE, LINE, radius=14)
    box(im, (1224, 303, 1805, 757), "#dfd1b9", "#dfd1b9", radius=13)
    box(im, (1218, 296, 1799, 749), "#fff8eb", LINE, radius=13)
    return im


def chair(im, x, y, color, scale=1):
    draw = ImageDraw.Draw(im)
    for path in [[(0, 0), (2, 36), (50, 36), (51, 17)], [(3, 37), (0, 61)], [(48, 36), (53, 61)]]:
        draw.line([(x + a * scale, y + b * scale) for a, b in path], fill=color, width=5, joint="curve")


class Artwork(TimedArtwork):
    def __init__(self, scene, evidence):
        self.scene = scene
        self.layout = scene["story"]["layout"]
        self.cases = {c["case"]: c["trace"] for c in evidence["cases"]}
        self.ready = evidence["walkthrough"]["ready"]
        self.notes = notes_for(scene["id"], self.cases)
        self.beats = [round(b["start"] * FPS) for b in scene["beats"]]
        self.write_at = round(scene["writing_start"] * FPS)
        self.write_frames = min(5 * FPS, scene["frames"] - self.write_at - 8)
        self.strokes = []
        for index, (start, stop) in enumerate(zip(self.beats, self.beats[1:] + [self.write_at], strict=True)):
            end = min(start + 4 * FPS, stop - 2)
            if end <= start or self.write_frames < FPS:
                raise ValueError(f"Storyboard overlap in scene {scene['id']}")
            self.strokes.append((start, end, offset_icon(self.notes[index][0], 1241, 328 + 134 * index, .70)))

    @lru_cache(maxsize=8)
    def backdrop(self, phase):
        im = paper(self.scene["title"]).copy()
        for index in range(phase + 1):
            _, title, detail = self.notes[index]
            y = 329 + index * 134
            line_text(im, (1390, y), title, 380, 41, BLUE if index == phase else INK, True)
            line_text(im, (1390, y + 55), detail, 385, 31, MUTED)
            if index < phase:
                draw_paths(im, self.strokes[index][2], INK, 1, width=5)
        return im

    def input_panel(self, im, phase, progress):
        slip = self.cases["A"]
        parts = [e["part"] for e in slip["events"] if e["event"] == "fragment"]
        events = {e["event"]: e["at"] for e in slip["events"]}
        mode = self.layout
        draw = ImageDraw.Draw(im)
        if mode == "fragments":
            text(im, (149, 330), "收到的参数", 44, INK, True)
            box(im, (151, 443, 1140, 567), "#eee5d3", LINE, radius=9)
            fixed = parts[0] if phase == 2 else ""
            part = parts[phase - 1] if phase >= 1 else ""
            typed = fixed + part[:round(len(part) * progress)]
            text(im, (175, 478), typed + ("|" if progress < 1 else ""), 40, INK, mono=True)
            labels = ["网关配置   ·   上次改为五次重试", "已经能猜到，可路径只到这里", "两个片段拼齐，等这次调用收尾"]
            text(im, (150, 631), labels[phase], 37, BLUE, True)
        elif mode == "block":
            text(im, (150, 332), "这次调用和整段回答", 44, INK, True)
            for idx, label in enumerate(["读取调用", "模型回答"]):
                y = 505 + 113 * idx
                text(im, (150, y - 22), label, 36, INK, True)
                draw.line((365, y, 1090, y), fill=LINE, width=3)
                if idx == 0:
                    end = 620 if phase == 0 else 790
                    start = 365 if phase == 0 else 620 if phase == 1 else 790
                else:
                    end = 1090 if phase == 2 else 620 if phase == 0 else 790
                    start = 790 if phase == 2 else 365 if phase == 0 else 620
                x = start + (end - start) * progress
                draw.line((365, y, x, y), fill=(BLUE, ORANGE)[idx], width=10)
                draw.ellipse((x-8, y-8, x+8, y+8), fill=(BLUE, ORANGE)[idx])
            if phase >= 1:
                text(im, (730, 442), "块结束", 32, BLUE, True)
            if phase == 2:
                text(im, (878, 655), "仍在继续", 34, ORANGE, True)
        elif mode == "gate":
            text(im, (150, 333), "这张读取单在等谁？", 44, INK, True)
            steps = [("收全并验过", events["validated"]), ("许可到手", events["permitted"]), ("空位可用", events["started"])]
            for idx, (label, tick) in enumerate(steps):
                x = 150 + idx * 332
                active = idx <= phase
                box(im, (x, 443, x+300, 608), "#ece9da" if active else WHITE, BLUE if active else LINE)
                if active:
                    text(im, (x+25, 462), sec(tick) + " s", 47, BLUE, True, True)
                text(im, (x+25, 539), label, 37, INK if active else MUTED)
                if idx < 2:
                    draw.line((x+300, 527, x+331, 527), fill=LINE, width=4)
            previous = max(0, phase - 1)
            x = 300 + 332 * (previous + (phase - previous) * progress)
            draw.line((300, 658, x, 658), fill=BLUE, width=4)
            draw.ellipse((x-8, 650, x+8, 666), fill=BLUE)

    def slips(self, im, phase, progress):
        puzzle = self.layout == "prediction"
        spans = self.cases["D" if puzzle else "B"]["stream"]["spans"]
        text(im, (147, 329), "五个空位，先在纸上算一算" if puzzle else "每份工单什么时候就绪？", 43, INK, True)
        for idx, span in enumerate(spans):
            x = 152 + idx * 202
            box(im, (x, 426, x+173, 621), "#f8efdb", LINE, radius=8)
            text(im, (x+17, 441), span["id"], 43, BLUE, True, True)
            chair(im, x+100, 449, MUTED, .67)
            text(im, (x+15, 517), f"做 {sec(span['finish']-span['start'])} 秒", 29, INK)
            if puzzle or (phase >= 1 and (phase > 1 or idx / 5 <= progress)):
                text(im, (x+15, 571), sec(span["ready"]) + " s", 32, BLUE, True, True)
        captions = (["五份互不依赖，都有空位", "蓝色数字是各份就绪的秒数", "谁就绪谁先开工   /   等模型说完再开工"],
                    ["卡片下沿标的是就绪时刻", "哪张先做完？整桌几点收齐？", "若按 A、B、C、D、E 的次序交呢？"])
        text(im, (151, 660), captions[int(puzzle)][phase], 34, BLUE, True)

    def chart(self, im, phase, progress):
        kind = self.layout
        case = self.cases[{"first":"B", "last":"B", "capacity":"C", "delivery":"D"}[kind]]
        stream, batch = case["stream"], case["batch"]
        top = {"first":"五份工单的起点与终点", "last":"只看同一张工单 E",
               "capacity":"一个空位，五份工单接力", "delivery":"B 做完后，回条在哪儿？"}[kind]
        text(im, (145, 322), top, 40, INK, True)
        draw = ImageDraw.Draw(im)
        xmax = {"first":30, "last":30, "capacity":70, "delivery":40}[kind]
        left, right = 346, 1103
        def x(tick):
            return left + tick * (right-left) / xmax
        for tick in range(0, xmax + 1, 10):
            xx = x(tick)
            draw.line((xx, 439, xx, 673), fill=LINE, width=2)
            text(im, (xx-10, 397), str(tick//10), 27, MUTED, mono=True)
        text(im, (1130, 396), "秒", 26, MUTED)
        def bar(row, start, end, seen, color, width=10, label=None):
            if seen < start:
                return
            a, b = x(start), x(min(end, seen))
            draw.line((a, row, b, row), fill=color, width=width)
            draw.ellipse((b-6, row-6, b+6, row+6), fill=color)
            if label and seen >= end:
                text(im, ((a+b)/2-10, row-40), label, 27, color, True, True)
        if kind == "first":
            targets = [stream["spans"][0]["start"], stream["all_results"], batch["all_results"]]
            seen = targets[0] if phase == 1 else 0
            seen += (targets[phase]-seen) * progress
            for i, span in enumerate(stream["spans"]):
                row = 466 + 43*i
                text(im, (175, row-17), span["id"], 30, INK, True, True)
                bar(row-5, span["start"], span["finish"], seen if phase < 2 else xmax, BLUE)
                if phase == 2:
                    other = batch["spans"][i]
                    bar(row+9, other["start"], other["finish"], seen, ORANGE, 6)
            first_tick = stream["first_result"]
            if phase == 2 or (phase == 1 and seen >= first_tick):
                label_x = x(first_tick)
                draw.line((label_x, 438, label_x, 461), fill=BLUE, width=3)
                text(im, (label_x-17, 403), sec(first_tick), 26, BLUE, True, True)
            legend = "蓝  就绪开工" if phase < 2 else "蓝  就绪开工       橙  等回答结束"
        elif kind == "last":
            for i, (label, run) in enumerate([("就绪开工",stream), ("等回答结束",batch)]):
                row = 491 + i * 111
                text(im,(150,row-17),label,32,INK,True)
                span = run["spans"][-1]
                seen = [span["start"]*progress, span["start"]+10*progress, xmax][phase]
                bar(row, span["start"], span["finish"], seen, (BLUE,ORANGE)[i])
            legend = "E 的两条线落在同一个终点" if phase >= 1 else "两种规则下，E 都要等到就绪"
        elif kind == "capacity":
            targets = [stream["spans"][0]["start"], stream["spans"][1]["start"], batch["all_results"]]
            previous = targets[phase-1] if phase else 0
            seen = previous + (targets[phase]-previous)*progress
            for i, (label, run) in enumerate([("就绪开工",stream), ("等回答结束",batch)]):
                row = 512+i*112
                text(im,(151,row-18),label,31,INK,True)
                for j, span in enumerate(run["spans"]):
                    bar(row, span["start"], span["finish"], seen, (BLUE, ORANGE)[j%2], label=span["id"])
            legend = "线头接上线尾，同一把椅子一次只坐一份"
        else:
            b, a = stream["spans"][1], stream["spans"][0]
            handed = case["ordered"]["spans"][1]["delivered"]
            for i, (label, start, end, color) in enumerate([
                    ("B 执行", b["start"], b["finish"], BLUE), ("A 执行", a["start"], a["finish"], BLUE),
                    ("B 等交付", b["finish"], handed, ORANGE)]):
                row = 475+84*i
                if phase >= i:
                    text(im, (150,row-18),label,31,INK,True)
                    bar(row, start, end, (start+(end-start)*progress) if phase == i else end, color)
            legend = "蓝  工具执行       橙  结果已完成，等前一张交出"
        text(im, (150, 691), legend, 30, MUTED)

    def draw(self, frame):
        phase = sum(frame >= beat for beat in self.beats) - 1
        im = self.backdrop(phase).copy()
        if phase >= 0:
            start, end, paths = self.strokes[phase]
            fraction = min(1, (frame-start)/(end-start))
            if self.layout in {"fragments","block","gate"}:
                self.input_panel(im, phase, fraction)
            elif self.layout in {"setup","prediction"}:
                self.slips(im, phase, fraction)
            else:
                self.chart(im, phase, fraction)
            tip = draw_paths(im, paths, INK, fraction, width=5)
            if tip and 0 < fraction < 1:
                stamp_small_pen(im, tip)
        if frame >= self.write_at:
            fraction = min(1, (frame-self.write_at)/self.write_frames)
            tip = write_text(im, self.scene["story"]["takeaway"], (153, 786), 55, BLUE, fraction)
            if tip and fraction < 1:
                stamp_small_pen(im, tip)
        return finish(im, self.scene, frame/FPS)


def cover(target, evidence):
    im = Image.new("RGB", SIZE, PAPER)
    text(im, (114, 80), "小电讲电路   /   驭者 · 卷一 03J", 43, BLUE, True)
    text(im, (111, 239), "模型还没说完，", 105, INK, True)
    text(im, (106, 387), "工具何时开工？", 113, INK, True)
    text(im, (115, 697), "五份工单，两种起跑法", 53, BLUE, True)
    text(im, (118, 800), "第一张回条能早到多久？", 43, INK)
    box(im, (1107, 210, 1801, 826), WHITE, LINE, radius=15)
    text(im, (1165, 249), "就绪一份，启动一份", 46, INK, True)
    base = next(c for c in evidence["cases"] if c["case"] == "B")["trace"]["stream"]
    draw = ImageDraw.Draw(im)
    for i, span in enumerate(base["spans"]):
        y = 392 + 73*i
        text(im, (1167,y-20), span["id"], 36, INK, True, True)
        a, b = (1266 + span[k]*15 for k in ("start","finish"))
        draw.line((a,y,b,y),fill=BLUE,width=12)
        draw.ellipse((b-8,y-8,b+8,y+8),fill=ORANGE)
    stamp_small_pen(im,(1716,684))
    im.save(target)
