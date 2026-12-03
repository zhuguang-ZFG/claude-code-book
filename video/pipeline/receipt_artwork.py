"""Visualize two concurrent reads as numbered dispatch slips on a sorting desk."""

from functools import lru_cache
import math

from PIL import Image, ImageDraw

from .build_file_tools_lesson import SIZE, stamp_small_pen
from .chat_pilot import BLUE, FPS, INK, LINE, MUTED, ORANGE, WHITE, anchor, box, finish, text
from .handdraw_overlay import write_text
from .handoff_artwork import Artwork as TimedArtwork
from .handoff_artwork import PAPER, draw_paths, offset_icon
from .search_artwork import line_text


RUST = "#974937"
PALE = "#f8f1e0"
ICE = "#e8f0ed"
SERVICES = ("网关", "上传")
COLORS = (BLUE, ORANGE)
PLACES = (487, 624)


def number(identifier):
    return identifier.rsplit("_", 1)[-1]


@lru_cache(maxsize=10)
def desk(title):
    im = Image.new("RGB", SIZE, PAPER)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 23, 1080), fill="#dcceb2")
    text(im, (111, 54), "小电讲电路", 40, BLUE, True)
    text(im, (1460, 63), "驭者 · 卷一 03K", 34, MUTED)
    text(im, (106, 132), title, 72, INK, True)
    d.line((109, 256, 1802, 256), fill="#baad94", width=3)
    box(im, (105, 293, 1240, 757), WHITE, LINE, radius=14)
    box(im, (1277, 301, 1804, 765), "#dfd1b8", "#dfd1b8", radius=12)
    box(im, (1272, 293, 1799, 756), "#fff8e9", LINE, radius=12)
    return im


def clip(im, x, y):
    d = ImageDraw.Draw(im)
    d.line([(x+4,y+4),(x+4,y-8),(x+45,y-8),(x+45,y+15)], fill=MUTED, width=4)
    box(im, (x,y+3,x+48,y+16), "#c8b998", MUTED, radius=3)


def docket(im, rect, label, value, color=BLUE, background=PALE):
    x, y, right, bottom = rect
    box(im, (x+4,y+5,right+4,bottom+5), "#e3d9c6", "#e3d9c6", radius=9)
    box(im, rect, background, color, width=2, radius=9)
    line_text(im, (x+22,y+12), label, right-x-43, 32, color, True)
    line_text(im, (x+22,y+57), value, right-x-43, 44, INK, True)
    clip(im, right-76, y+1)


def bead(im, start, end, progress, color):
    """Trace a slip's path and move a paper envelope at its leading edge."""
    if progress <= 0:
        return
    sx, sy = start
    dx, dy = end
    total = max(1, math.ceil(progress * 32))
    path = []
    for i in range(total + 1):
        t = progress * i / total
        ease = t*t*(3-2*t)
        path.append((sx+(dx-sx)*ease, sy+(dy-sy)*ease-30*math.sin(math.pi*t)))
    d = ImageDraw.Draw(im)
    d.line(path, fill=color, width=5, joint="curve")
    if progress < 1:
        x, y = path[-1]
        d.rounded_rectangle((x-20,y-13,x+20,y+13), radius=3, fill=WHITE, outline=color, width=3)
        d.line([(x-19,y-12),(x,y+2),(x+19,y-12)], fill=color, width=3)
    else:
        d.ellipse((dx-6,dy-6,dx+6,dy+6),fill=color)


class Artwork(TimedArtwork):
    def __init__(self, scene, evidence):
        self.scene = scene
        self.layout = scene["story"]["layout"]
        self.cases = {c["case"]: c["trace"] for c in evidence["cases"]}
        self.ids = [call["id"] for call in evidence["walkthrough"]["requests"]]
        self.numbers = [number(key) for key in self.ids]
        self.paths = [call["input"]["path"] for call in evidence["walkthrough"]["requests"]]
        self.puzzle = evidence["walkthrough"]["prediction"]
        self.beats = [round(b["start"]*FPS) for b in scene["beats"]]
        self.write_at = round(scene["writing_start"]*FPS)
        self.write_frames = min(5*FPS, scene["frames"]-self.write_at-7)
        self.extra = {}
        for key, phrase in {
            "message": [("error", "四十二号带上")],
            "prediction": [("second", "第二张四十二号"), ("third", "第三张又是")],
            "answer": [("repeat", "它又送来一个七")],
        }.get(self.layout, []):
            self.extra[key] = round(anchor(scene, phrase)*FPS)
        self.notes = self.scene_notes()
        self.strokes = []
        for i, (start, limit) in enumerate(zip(self.beats, self.beats[1:]+[self.write_at], strict=True)):
            end = min(start+4*FPS, limit-2)
            if end <= start or self.write_frames < FPS:
                raise ValueError(f"Insufficient drawing time in scene {scene['id']}")
            self.strokes.append((start,end,offset_icon(self.notes[i][0],1298,331+134*i,.72)))

    def scene_notes(self):
        g, u = self.numbers
        data = self.cases
        return {
            "hook": [("folder","两份配置","网关和上传各读一次"),("sheet","收到一张","上面写着三次"),
                     ("question","看纸角","这张该交给谁？")],
            "register": [("folder","看的文件不同","两份当前配置"),("bag","工具都叫 Read","同名也能同时调用"),
                         ("check","看调用编号",f"{g} 归网关，{u} 归上传")],
            "progress": [("bubble",f"{g} 号报进度","网关正在找文件"),("bubble",f"{u} 号报进度","上传也在找文件"),
                         ("clock","结果还空着","两条都是进度消息")],
            "match": [("sheet",f"{u} 号先回","上传的回条"),("check",f"{g} 号随后到","网关的回条"),
                      ("lens","遮号再填一次","同样的值会落进另一格")],
            "order": [("clock","上传先做完",f"第 {data['B']['finished'][0]['tick']} 格收好回条"),
                      ("notebook","约定交付顺序","按网关、上传的顺序交"),("check","两张都交出","每张保留原号")],
            "error": [("folder","拿走上传文件","网关仍可读取"),("stop",f"{u} 号报错","保留失败原因"),
                      ("check",f"{g} 号读成功","这次允许另一单继续")],
            "message": [("sheet","原来的工单","id 区分两次读取"),("check","登记结果","tool_use_id 配回原单"),
                        ("bag","合成一条消息","两张回条都装进去")],
            "prediction": [("notebook","登记的两个号",f"网关 {g}   上传 {u}"),("sheet","三张纸条","先按收到的顺序摆好"),
                           ("question","自己分一分","还有哪份没回来？")],
            "answer": [("question","号码未登记","先放到一旁核查"),("check",f"{u} 号保留首张","重复的另记一笔"),
                       ("clock",f"{g} 号尚未到","这组还差一张")],
        }[self.layout]

    @lru_cache(maxsize=8)
    def background(self, phase):
        im = desk(self.scene["title"]).copy()
        for i in range(phase+1):
            _, heading, note = self.notes[i]
            y = 327 + 134*i
            line_text(im,(1445,y),heading,325,39,BLUE if i == phase else INK,True)
            line_text(im,(1445,y+58),note,325,30,MUTED)
            if i < phase:
                draw_paths(im,self.strokes[i][2],INK,width=5)
        return im

    def frames_with_changes(self):
        points = super().frames_with_changes()
        for start in self.extra.values():
            points.update(range(start, min(start+FPS+1, self.scene["frames"])))
        return points

    def set_up(self, im, phase):
        register = self.layout == "register"
        text(im,(147,326),"两张读取工单" if register else "我想查两份配置",45,INK,True)
        for i, name in enumerate(SERVICES):
            x = 152 + i*531
            label = f"工单  {self.numbers[i]}  号" if register and phase == 2 else "请求 " + str(i+1)
            docket(im,(x,447,x+472,585),label,name+"的配置",COLORS[i])
            if register:
                text(im,(x+13,618),self.paths[i],34,INK,mono=True)
        if register:
            text(im,(157,686),["每张工单只读一份文件","工具名称都是 Read","调用编号随工单一起登记"][phase],32,BLUE,True)
        elif phase >= 1:
            sheet = self.cases["A"]["events"][2]["block"]
            label = f"先到的回条    重试 {sheet['content']} 次"
            text(im,(151,653),label,38,ORANGE,True)
            text(im,(755,660),"纸角有个号 …" if phase == 2 else "网关？   上传？",33,MUTED)

    def bins(self, im, values):
        for i, (name, row, value) in enumerate(zip(SERVICES, PLACES, values, strict=True)):
            box(im,(733,row-38,1190,row+52),ICE if value else WHITE,LINE,radius=9)
            text(im,(748,row-22),f"{self.numbers[i]}  {name}",34,COLORS[i],True)
            line_text(im,(933,row-21),value or "待收",234,36,INK if value else MUTED,True)

    def routing(self, im, phase, p, frame):
        mode = self.layout
        title = {"progress":"谁的进度亮了？","match":"两张回条怎么归位？","error":"只拿走上传那份配置"}[mode]
        text(im,(146,326),title,44,INK,True)
        note = ""
        if mode == "progress":
            events = self.cases["A"]["events"][:2]
            arrivals = [(event["call_id"], event["text"]) for event in events]
            count = min(phase+1,2)
            values = ["正在找文件" if i < count else "" for i in range(2)]
            note = "两栏亮的都是进度，最后结果仍待收"
        else:
            scenario = self.cases["C" if mode == "error" else "A"]
            arrivals = [(row["id"], scenario["slots"][row["id"]]["block"]["content"])
                        for row in scenario["finished"]]
            count = phase if mode == "error" else min(phase+1,2)
            values = ["",""]
            for key, value in arrivals[:count]:
                values[self.ids.index(key)] = value
            note = "本次缺少上传配置" if mode == "error" else "每张回条按自己的号码回去"
        hide = mode == "match" and phase == 2 and frame < self.write_at
        if hide:
            values = [self.cases["A"]["position_only"][k] for k in self.ids]
            note = "按先后误填    ×    两个值都放反了"
        in_transit = count > 0 and not hide and (mode == "error" or phase < 2)
        if in_transit and p < 1:
            destination = self.ids.index(arrivals[count-1][0])
            values[destination] = ""
        self.bins(im, values)
        for i, (key,value) in enumerate(arrivals[:count]):
            y = PLACES[i]
            target = i if hide else self.ids.index(key)
            color = RUST if hide else COLORS[target]
            show_number = "遮住号码" if hide else number(key)+" 号"
            docket(im,(150,y-49,478,y+60),show_number,value,color)
            moving = i == count-1 and in_transit
            bead(im,(484,y+3),(725,PLACES[target]+5),p if moving else 1,color)
        text(im,(151,697),note,33,RUST if hide else BLUE,True)

    def order(self, im, phase, p):
        r = self.cases["B"]
        text(im,(146,326),"纸条先做完，交付可以排在后面",42,INK,True)
        for row, label in zip(PLACES, ("做完", "交付")):
            text(im,(150,row-17),label,39,INK,True)
            ImageDraw.Draw(im).line((305,row+7,1165,row+7),fill=LINE,width=3)
        def tag(x,y,heading,value,color):
            box(im,(x,y-36,x+370,y+52),WHITE,color,radius=9)
            text(im,(x+19,y-25),heading,31,color,True)
            text(im,(x+19,y+13),value,26,MUTED)
        for i, event in enumerate(r["finished"]):
            if i and phase < 2:
                continue
            key = event["id"]
            loc = self.ids.index(key)
            tag(325+410*i,PLACES[0],f"{SERVICES[loc]}  {number(key)} 号",f"第 {event['tick']} 格",COLORS[loc])
        if phase == 1:
            tag(325,PLACES[1],"等十七号先交","四十二号回条暂存",MUTED)
        if phase == 2:
            for i,event in enumerate(r["delivered"]):
                loc = self.ids.index(event["id"])
                x = 325+410*i
                tag(x,PLACES[1],f"{SERVICES[loc]}  {number(event['id'])} 号",f"第 {event['tick']} 格",COLORS[loc])
                bead(im,(325+410*(1-i)+200,PLACES[0]+53),(x+200,PLACES[1]-38),p,COLORS[loc])

    def envelope(self, im, phase, frame):
        r = self.cases["C"]
        title = "准备交回模型的一条用户消息" if phase == 2 else "把原单号抄到回条上"
        text(im,(146,326),title,43,INK,True)
        for i,(call,block) in enumerate(zip(r["requests"],r["message"]["content"],strict=True)):
            y = 433+121*i
            box(im,(151,y,1189,y+99),WHITE,LINE,radius=8)
            text(im,(171,y+12),"id",26,MUTED,True,True)
            text(im,(172,y+45),call["id"],35,COLORS[i],True,True)
            if phase >= 1:
                text(im,(460,y+12),"tool_use_id",27,MUTED,True,True)
                text(im,(460,y+45),block["tool_use_id"],35,COLORS[i],True,True)
                ImageDraw.Draw(im).line((341,y+66,432,y+66),fill=COLORS[i],width=4)
                if i == 0 or frame >= self.extra["error"]:
                    text(im,(811,y+8),"is_error = true" if block.get("is_error") else "content",26,MUTED,True,True)
                    text(im,(811,y+45),block["content"],36,RUST if block.get("is_error") else INK,True)
        if phase == 2:
            text(im,(152,694),"role = user      ·      这条消息内有两个结果块",32,BLUE,True)

    def puzzle_board(self, im, phase, frame):
        answer = self.layout == "answer"
        r = self.cases["D"]
        text(im,(146,326),"桌上登记了 17 号和 42 号",44,INK,True)
        if answer:
            shown = 1 + (phase >= 1) + (frame >= self.extra["repeat"])
        elif phase == 0:
            shown = 0
        else:
            shown = 1 + (frame >= self.extra["second"]) + (frame >= self.extra["third"])
        for i, event in enumerate(self.puzzle[:shown]):
            block = event["block"]
            x = 153 + 348*i
            label = number(block["tool_use_id"])+" 号"
            docket(im,(x,449,x+310,579),label,"值  "+block["content"],BLUE if i==1 else ORANGE)
            if answer:
                outcomes = [r["rejected"][0]["reason"],"夹进上传栏",r["rejected"][1]["reason"]]
                text(im,(x+12,610),outcomes[i],35,BLUE if i==1 else RUST,True)
        if answer and phase == 2:
            text(im,(156,693),number(r["pending"][0])+" 号网关仍空着    ·    等回条",34,BLUE,True)
        elif not answer:
            text(im,(155,690),"把能接收的纸条圈出来，找出还缺哪张",34,BLUE)

    def draw(self, frame):
        phase = sum(frame >= mark for mark in self.beats)-1
        im = self.background(phase).copy()
        if phase >= 0:
            start,end,paths = self.strokes[phase]
            p = min(1,(frame-start)/(end-start))
            if self.layout in ("hook","register"):
                self.set_up(im,phase)
            elif self.layout in ("progress","match","error"):
                self.routing(im,phase,p,frame)
            elif self.layout == "order":
                self.order(im,phase,p)
            elif self.layout == "message":
                self.envelope(im,phase,frame)
            else:
                self.puzzle_board(im,phase,frame)
            tip = draw_paths(im,paths,INK,p,width=5)
            if tip and 0 < p < 1:
                stamp_small_pen(im,tip)
        if frame >= self.write_at:
            done = min(1,(frame-self.write_at)/self.write_frames)
            tip = write_text(im,self.scene["story"]["takeaway"],(151,786),55,BLUE,done)
            if tip and done < 1:
                stamp_small_pen(im,tip)
        return finish(im,self.scene,frame/FPS)


def cover(target, evidence):
    im = Image.new("RGB",SIZE,PAPER)
    text(im,(111,79),"小电讲电路   /   驭者 · 卷一 03K",44,BLUE,True)
    text(im,(107,235),"第一张回条，",110,INK,True)
    text(im,(105,388),"究竟是谁的？",119,INK,True)
    text(im,(114,689),"两次读取，倒着回来了",56,BLUE,True)
    text(im,(118,800),"网关和上传，各该填几？",44,INK)
    box(im,(1043,202,1798,850),WHITE,LINE,radius=18)
    text(im,(1096,252),"两张工单的收件桌",47,INK,True)
    ids = [number(c["id"]) for c in evidence["walkthrough"]["requests"]]
    for i,(no, service) in enumerate(zip(ids,SERVICES)):
        y = 421+167*i
        docket(im,(1080,y,1325,y+113),ids[1-i]+" 号","回条",COLORS[1-i])
        docket(im,(1491,y,1760,y+113),no+" 号",service,COLORS[i],ICE)
        bead(im,(1328,y+55),(1488,421+167*(1-i)+55),1,COLORS[1-i])
    stamp_small_pen(im,(1610,740))
    im.save(target)
