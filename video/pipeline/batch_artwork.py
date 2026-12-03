"""Draw the request queue, the actual exercise timelines and the narrator's notes."""

from functools import lru_cache

from PIL import Image, ImageDraw

from .build_file_tools_lesson import SIZE, stamp_small_pen
from .chat_pilot import BLUE, FPS, INK, LINE, MUTED, ORANGE, WHITE, box, finish, text
from .handoff_artwork import Artwork as TimedArtwork
from .handoff_artwork import PAPER, draw_paths, offset_icon
from .handdraw_overlay import write_text
from .search_artwork import line_text

GRID_X, GRID_W = 345, 805
COLORS = {"G": BLUE, "U": ORANGE, "W": "#a64e41", "V": "#396d79", "F": ORANGE}


def scene_plan(scene_id, evidence):
    case = {entry["case"]: entry["trace"] for entry in evidence["cases"]}
    a, b, c, d = (case[key] for key in "ABCD")
    q = evidence["walkthrough"]["prediction"]
    def row(trace, name):
        return next(span for span in trace["spans"] if span["id"] == name)

    g, u, w, v = (row(a, name) for name in "GUWV")
    outsider = next(e for e in d["events"] if e["event"] == "outside_write")
    layouts = {
        1: (a, "queue", (0, 0, 0), [
            ("folder", "两份当前配置", "网关最初写着三", "上传服务也写着三"),
            ("notebook", "按原次序入队", "读两份各自的配置", "只改网关，再复查"),
            ("question", "先猜读数", "最后一张回条", "会写三，还是五？")]),
        2: (a, "group", (0, 0, 0), [
            ("folder", "第一批", "相邻的两次读取", "允许并发"),
            ("stop", "第二批", "写入单独运行", "这条分界要保留"),
            ("lens", "第三批", "复查也属于读取", "位置在写入后")]),
        3: (a, "chart", (g["start"], u["end"], g["end"]), [
            ("branch", "两个空位", "同一格开始", "读两份不同配置"),
            ("check", "上传先完成", f"第 {u['end']} 格读到 {u['value']}", "蓝线仍在走"),
            ("clock", "网关随后完成", f"第 {g['end']} 格读到 {g['value']}", "第一批收齐")]),
        4: (a, "chart", (u["end"], w["end"], v["end"]), [
            ("clock", "还差一项读取", "上传已经完成", "等网关读完"),
            ("sheet", "轮到写入", f"第 {w['start']} 格开始改", f"第 {w['end']} 格写成 {w['value']}"),
            ("check", "重新打开网关", f"复查读到 {v['value']}", f"上传仍是 {a['final']['upload']}")]),
        5: (b, "chart", (0, row(b,"U")["end"], b["end"]), [
            ("bag", "只剩一个空位", "分批与案例 A 相同", "同批也得等空位"),
            ("clock", "网关先占空位", f"上传在第 {row(b,'U')['start']} 格开始", "两次读取依次跑"),
            ("check", "走完几格？", f"两个空位   {a['end']} 格", f"一个空位   {b['end']} 格")]),
        6: (c, "chart", (0, row(c,"V")["end"], c["end"]), [
            ("notebook", "换一下队伍", "读、复查、写", "写入排在最后"),
            ("branch", "两次读取同批", "两个空位", "复查已经出发"),
            ("lens", "打开回条", f"复查读到 {row(c,'V')['value']}", f"随后才写成 {c['final']['gateway']}")]),
        7: (d, "chart", (row(d,"F")["end"], outsider["time"], row(d,"G")["end"]), [
            ("folder", "第一遍读取", f"快读看到 {row(d,'F')['value']}", "两个读取同批启动"),
            ("sheet", "外部编辑", f"第 {outsider['time']} 格", f"另一个编辑者写成 {outsider['value']}"),
            ("lens", "另一遍读取", f"晚读看到 {row(d,'G')['value']}", "两个不同的读取时刻")]),
        8: (q, "puzzle", (0, 0, 0), [
            ("sheet", "摆三张纸条", "写网关，再读两次", "有两个空位"),
            ("question", "暂停，画分界", "哪两张同一批？", "各自会读到几？"),
            ("lens", "检查自己的图", "python exercise.py", "--predict")]),
        9: (q, "chart", (row(q,"W")["end"], q["end"], q["end"]), [
            ("stop", "分界在写入后", f"写入在第 {row(q,'W')['end']} 格完成", "后面两项一起启动"),
            ("check", "两张新回条", f"先读到 {row(q,'V')['value']}", f"再读到 {row(q,'G')['value']}"),
            ("clock", "下集 · 03J", "参数还在送来", "工具何时能开工？")]),
    }
    return layouts[scene_id]


@lru_cache(maxsize=12)
def paper(title):
    im = Image.new("RGB", SIZE, PAPER)
    draw = ImageDraw.Draw(im)
    draw.rectangle((0, 0, 25, 1080), fill="#dacdb4")
    text(im, (112, 57), "小电讲电路", 39, BLUE, True)
    text(im, (1450, 64), "驭者 · 卷一 03I", 34, MUTED)
    text(im, (108, 142), title, 72, INK, True)
    draw.line((112, 265, 1799, 265), fill="#c3b49a", width=3)
    box(im, (105, 309, 1200, 757), WHITE, LINE, width=2, radius=14)
    box(im, (1260, 315, 1804, 763), "#dfd0b5", "#dfd0b5", radius=12)
    box(im, (1254, 307, 1798, 754), "#fff8e9", LINE, width=2, radius=12)
    return im


class Artwork(TimedArtwork):
    def __init__(self, scene, evidence):
        self.scene = scene
        self.trace, self.mode, self.ticks, self.notes = scene_plan(scene["id"], evidence)
        self.beats = [round(beat["start"] * FPS) for beat in scene["beats"]]
        self.write_at = round(scene["writing_start"] * FPS)
        self.write_frames = min(5 * FPS, scene["frames"] - self.write_at - 8)
        self.strokes = []
        for idx, (start, limit) in enumerate(zip(self.beats, self.beats[1:] + [self.write_at], strict=True)):
            end = min(start + 4 * FPS, limit - 2)
            if end <= start or self.write_frames < FPS:
                raise ValueError(f"Overlapping storyboard in scene {scene['id']}")
            self.strokes.append((start, end, offset_icon(self.notes[idx][0], 1415, 381, 1.17)))

    def grid(self, tick):
        return GRID_X + tick * GRID_W / max(1, self.trace["end"])

    def row_y(self, idx):
        return 466 + idx * 65

    def queue(self, im, phase):
        text(im, (143, 333), "按请求顺序摆放", 40, INK, True)
        spans = self.trace["spans"]
        if phase < 0:
            return
        n = len(spans)
        step = 1000 / n
        for i, job in enumerate(spans):
            x = round(150 + i * step)
            y = 461 + (i % 2) * 6
            width = round(step - 25)
            color = COLORS[job["id"]]
            box(im, (x+3, y+5, x+width+3, y+140), "#e3d7c4", "#e3d7c4", radius=8)
            box(im, (x, y, x+width, y+134), "#fffaf1", LINE, radius=8)
            text(im, (x+14, y+12), f"{i+1:02d}", 27, color, True, True)
            text(im, (x+14, y+61), job["label"], 38, color, True)
        if self.mode == "group":
            group_start = 0
            for idx, batch in enumerate(self.trace["batches"][:phase+1]):
                x = round(155 + step * group_start)
                group_start += len(batch)
                right = round(150 + step * group_start - 30)
                ImageDraw.Draw(im).line(((x,618),(x,635),(right,635),(right,618)), fill=(BLUE,ORANGE,BLUE)[idx], width=5)
                text(im, (x+4, 650), f"第 {idx+1} 批", 32, INK, True)
        elif self.mode == "puzzle":
            text(im, (150, 646), "先写下读数，再到下一幕对答案", 36, BLUE)
        else:
            text(im, (150, 646), "网关配置     三次重试", 37, BLUE, True)

    @lru_cache(maxsize=6)
    def board(self, phase):
        im = paper(self.scene["title"]).copy()
        d = ImageDraw.Draw(im)
        if self.mode == "chart":
            text(im,(144,333), "执行时间轴", 41, INK, True)
            text(im,(610,349), f"{self.trace['capacity']} 个空位     ·     时间按格计", 31, MUTED)
            for tick in range(self.trace["end"] + 1):
                x = self.grid(tick)
                d.line((x, 439, x, 700), fill=LINE, width=2)
                text(im,(x-10, 394), str(tick), 28, MUTED, mono=True)
            for idx, job in enumerate(self.trace["spans"]):
                y = self.row_y(idx)
                text(im, (143, y-18), job["label"], 32, COLORS[job["id"]], True)
        else:
            self.queue(im, phase)
        if phase >= 0:
            _, title, first, second = self.notes[phase]
            color = (BLUE, ORANGE, BLUE)[phase]
            for i in range(3):
                d.rounded_rectangle((1297+i*45,345,1331+i*45,351),3,fill=color if i <= phase else LINE)
            line_text(im, (1296,556), title, 455, 49, color, True)
            line_text(im, (1297,629), first, 455, 38, INK, mono=first.isascii())
            line_text(im, (1297,687), second, 455, 35, INK, mono=second.isascii())
        return im

    def plot(self, im, tick):
        d = ImageDraw.Draw(im)
        x = self.grid(tick)
        d.line((x,439,x,707), fill="#c2a476", width=3)
        d.polygon(((x-7,438),(x+7,438),(x,449)), fill=ORANGE)
        for idx, job in enumerate(self.trace["spans"]):
            if tick < job["start"]:
                continue
            start = self.grid(job["start"])
            stop = self.grid(min(tick,job["end"]))
            y = self.row_y(idx)
            color = COLORS[job["id"]]
            d.line((start,y,stop,y), fill=color, width=13)
            d.ellipse((start-6,y-6,start+6,y+6), fill=color)
            d.ellipse((stop-8,y-8,stop+8,y+8), fill=color)
            if tick >= job["end"]:
                # Pin the value to the endpoint while keeping it inside the plotting sheet.
                label_x = min(1120, stop+12)
                d.rounded_rectangle((label_x,y-20,label_x+38,y+19),6,fill=WHITE,outline=color,width=2)
                text(im,(label_x+8,y-18),str(job["value"]),27,color,True,True)
        if self.scene["story"]["layout"] == "external":
            event = next(e for e in self.trace["events"] if e["event"] == "outside_write")
            if tick >= event["time"]:
                x = self.grid(event["time"])
                d.line((x,441,x,645), fill="#a64e41", width=4)
                text(im,(x-104,648),f"外部写入 {event['value']}",31,"#a64e41",True)

    def draw(self, frame):
        phase = sum(frame >= t for t in self.beats) - 1
        im = self.board(phase).copy()
        if phase >= 0:
            first, last, paths = self.strokes[phase]
            progress = min(1,(frame-first)/(last-first))
            if self.mode == "chart":
                previous = self.ticks[phase-1] if phase else 0
                ease = progress * progress * (3 - 2 * progress)
                self.plot(im, previous + (self.ticks[phase]-previous) * ease)
            tip = draw_paths(im, paths, INK, progress)
            if tip and 0 < progress < 1:
                stamp_small_pen(im, tip)
        if frame >= self.write_at:
            done = min(1,(frame-self.write_at)/self.write_frames)
            tip = write_text(im, self.scene["story"]["takeaway"], (156,791), 55, BLUE, done)
            if tip and done < 1:
                stamp_small_pen(im, tip)
        return finish(im, self.scene, frame / FPS)


def cover(target, evidence):
    im = Image.new("RGB", SIZE, PAPER)
    text(im,(120,78),"小电讲电路   /   驭者 · 卷一 03I",41,BLUE,True)
    text(im,(115,239),"好几个工具调用，",105,INK,True)
    text(im,(114,392),"哪些能一起跑？",112,INK,True)
    text(im,(120,690),"读网关、改配置、再复查",56,BLUE,True)
    text(im,(120,794),"你会把竖线画在哪里？",44,INK)
    box(im,(1114,205,1810,833),WHITE,LINE,radius=15)
    text(im,(1168,257),"同一条时间轴",47,INK,True)
    trace = evidence["walkthrough"]["baseline"]
    for i, job in enumerate(trace["spans"]):
        y = 401 + i*91
        x = 1392 + job["start"]*53
        end = 1392 + job["end"]*53
        text(im,(1169,y-23),job["label"],38,COLORS[job["id"]],True)
        d = ImageDraw.Draw(im)
        d.line((x,y,end,y),fill=COLORS[job["id"]],width=12)
        d.ellipse((end-8,y-8,end+8,y+8),fill=COLORS[job["id"]])
    stamp_small_pen(im,(1658,704))
    im.save(target)
