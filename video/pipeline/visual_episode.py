"""Original, narration-driven demonstrations for the progressive video collection.

All positions derive from scene-local time, so seeking never changes the outcome.
These are explanatory models, not recordings of a real product execution.
"""

from functools import lru_cache
import math

from PIL import Image, ImageDraw

from .chat_pilot import (
    W, H, PAPER, INK, BLUE, ORANGE, RED, GREEN, MUTED, LINE, WHITE,
    anchor, arrow, box, finish, font, text,
)
from .handdraw_overlay import partial_paths, stamp_pen, write_text
from .lively_overlay import bulb

PHRASES = {
    1: ["你按了停止", "真的停了吗", "这有点像", "电脑里也一样", "传到工具那里", "我是小电讲电路"],
    2: ["请求读文件", "模型负责", "异步生成器", "它运行到 yield", "更新界面", "再要下一个"],
    3: ["return 方法", "打断不了", "取消信号还得传下去", "响应这个信号", "释放资源",
        "关掉文件", "finally", "界面处理得慢", "这叫背压", "可后台工具", "自己的缓冲区", "容量上限",
        "截短还是写到磁盘", "所以"],
    13: ["假的模型调用", "轻量压缩", "自动压缩", "生成标识", "正常、截断和恢复", "原设计注释",
         "但测试替身", "工具、日志或文件写入", "真实副作用"],
}
TITLES = {1: "按了停止，工具真的停了吗？", 2: "一条进度，是怎样送到你面前的？",
          3: "屏幕不动了，后台在做什么？", 13: "让测试结果听安排，哪些东西要换？"}
LEVELS = {1: "卷一 · 入门示例", 2: "卷一 · 机制示例", 3: "卷一 · 机制示例", 13: "卷一 · 进阶测试示例"}
TAKEAWAYS = {1: "发出通知，还要确认退出", 2: "交一条，等人取，再往下走",
             3: "链上等一等，缓冲另外管", 13: "换了入口，副作用还要查"}


def progress(t, start, duration=1):
    return min(1.0, max(0.0, (t - start) / duration))


def smooth(value):
    return value * value * (3 - 2 * value)


def prepare(scene):
    """Keep provider timings and captions intact; fail on an absent anchor."""
    result = dict(scene)
    result["visual_anchors"] = {p: anchor(scene, p) for p in PHRASES[scene["id"]]}
    reactions = {
        1: [("你按了停止", "这就停了？", "question"), ("我是小电讲电路", "一起查清楚", "smile")],
        2: [("它运行到 yield", "递出一条", "smile"), ("再要下一个", "现在才继续", "look")],
        3: [("响应这个信号", "收到回应了", "smile"), ("界面处理得慢", "慢慢来", "look"),
            ("自己的缓冲区", "这边还在写", "question")],
        13: [("正常、截断和恢复", "反复试一试", "smile"), ("但测试替身", "还要查外面", "look")],
    }
    result["reaction_beats"] = [(0, "咱们慢慢看", "look")] + [
        (result["visual_anchors"][phrase], label, mood) for phrase, label, mood in reactions[scene["id"]]]
    result["takeaway_start"] = {1: "我是小电讲电路", 2: "再要下一个", 3: "所以",
                                 13: "真实副作用"}[scene["id"]]
    return result


def state(scene, t):
    """Semantic states used by the renderer and timing regression tests."""
    a, number = scene["visual_anchors"], scene["id"]
    if number == 1:
        return {"stopped_display": t >= a["你按了停止"], "exit_confirmed": False,
                "analogy": a["这有点像"] <= t < a["电脑里也一样"]}
    if number == 2:
        request = a["再要下一个"]
        return {"detail": t >= a["异步生成器"], "event_sent": t >= a["它运行到 yield"],
                "display_updated": t >= a["更新界面"], "next_requested": t >= request,
                "next_arrived": t >= request + 1.2, "result_ready": t >= request + 2.8,
                "result_delivered": t >= request + 4.0, "history_saved": False}
    if number == 3:
        return {"pressure": t >= a["界面处理得慢"], "signal_sent": t >= a["取消信号还得传下去"],
                "tool_responded": t >= a["响应这个信号"], "cleanup_started": t >= a["释放资源"],
                "file_closed": t >= a["关掉文件"] + .8,
                "exit_confirmed": t >= a["finally"] + .8,
                "independent_tool": t >= a["可后台工具"], "capacity": t >= a["容量上限"]}
    return {"installed": sum(t >= a[p] + .85 for p in PHRASES[13][:4]),
            "outside_scope": t >= a["但测试替身"], "all_side_effects_isolated": False}


@lru_cache(maxsize=4)
def background(number):
    im = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(im)
    for x in range(64, W, 40):
        for y in range(292, 793, 40):
            d.ellipse((x, y, x + 1, y + 1), fill="#e3dbc9")
    text(im, (140, 60), "小电讲电路", 29, BLUE, True)
    text(im, (1340, 63), LEVELS[number], 25, MUTED)
    text(im, (150, 134), TITLES[number], 54, INK, True)
    text(im, (154, 224), "过程示意 · 非产品实测", 25, MUTED)
    d.line((155, 282, 1765, 282), fill=LINE, width=2)
    return im


def centered(im, x, y, value, size=30, color=INK, bold=False):
    width = ImageDraw.Draw(im).textlength(value, font=font(size, bold))
    text(im, (x - width / 2, y), value, size, color, bold)


def pill(im, xy, value, color=BLUE, size=25):
    x, y = xy
    width = ImageDraw.Draw(im).textlength(value, font=font(size, True)) + 34
    box(im, (x, y, x + width, y + 47), WHITE, color, radius=12)
    text(im, (x + 17, y + 6), value, size, color, True)


def parcel(im, a, b, p, value, color=BLUE):
    p = smooth(min(1, max(0, p)))
    x, y = a[0] + (b[0] - a[0]) * p, a[1] + (b[1] - a[1]) * p
    # A small curved lift separates the travelling object from its guide line.
    y -= 24 * math.sin(math.pi * p)
    width = ImageDraw.Draw(im).textlength(value, font=font(26, True)) + 32
    box(im, (x - width / 2, y - 25, x + width / 2, y + 25), color, color, radius=10)
    centered(im, x, y - 19, value, 26, WHITE, True)


def file_icon(im, x, y, t, *, closed=False, scale=1):
    d = ImageDraw.Draw(im)
    w, h = 158 * scale, 192 * scale
    d.rounded_rectangle((x + 9, y + 12, x + w + 9, y + h + 12), 12, fill="#d8d3c5")
    d.polygon([(x, y), (x + w - 35 * scale, y), (x + w, y + 35 * scale),
               (x + w, y + h), (x, y + h)], fill=WHITE, outline=BLUE, width=3)
    d.line([(x + w - 35 * scale, y), (x + w - 35 * scale, y + 35 * scale),
            (x + w, y + 35 * scale)], BLUE, 3)
    for row in range(4):
        yy = y + (65 + row * 25) * scale
        d.line((x + 20 * scale, yy, x + (125 if row % 2 else 108) * scale, yy), LINE, 5)
    if not closed:
        yy = y + (48 + (t % 2.2) / 2.2 * 115) * scale
        d.line((x - 8, yy, x + w + 8, yy), ORANGE, 4)
    else:
        d.line([(x + 45 * scale, y + 104 * scale), (x + 67 * scale, y + 125 * scale),
                (x + 112 * scale, y + 78 * scale)], GREEN, 8)


def phone(im, x, y, value, active):
    box(im, (x, y, x + 182, y + 230), INK, INK, radius=25)
    box(im, (x + 13, y + 22, x + 169, y + 198), WHITE, WHITE, radius=14)
    centered(im, x + 91, y + 74, "通话中" if active else "待确认", 29, BLUE, True)
    ImageDraw.Draw(im).ellipse((x + 76, y + 208, x + 106, y + 218), fill=LINE)
    centered(im, x + 91, y + 248, value, 28)


def scene_one(im, scene, t):
    a, s = scene["visual_anchors"], state(scene, t)
    if s["analogy"]:
        phone(im, 285, 365, "发出停工请求", True)
        phone(im, 1250, 365, "收到？停下？", False)
        arrow(im, (500, 476), (1200, 476), ORANGE)
        parcel(im, (560, 476), (1120, 476), progress(t, a["这有点像"], 4), "请先停一下", ORANGE)
        centered(im, 960, 650, "拨出电话，还要等对方确认", 39, INK, True)
        return
    # A literal screen and an open file establish the two different places.
    box(im, (180, 332, 850, 681), INK, INK, radius=22)
    box(im, (201, 354, 829, 658), WHITE, WHITE, radius=10)
    text(im, (230, 377), "帮我读一下 notes.md", 32, INK, True)
    shown_time = min(t, a["你按了停止"])
    for row in range(3):
        width = 60 + 380 * progress(shown_time, row * 2, 4)
        box(im, (234, 450 + row * 35, 234 + width, 460 + row * 35), BLUE, BLUE, radius=4)
    box(im, (580, 580, 793, 633), LINE if s["stopped_display"] else RED, radius=12)
    text(im, (600, 589), "停止显示" if s["stopped_display"] else "停止", 28,
         INK if s["stopped_display"] else WHITE, True)
    ImageDraw.Draw(im).polygon([(450, 681), (580, 681), (612, 728), (418, 728)], fill=INK)
    centered(im, 515, 740, "屏幕：停字了" if s["stopped_display"] else "屏幕：正在显示", 29, BLUE, True)
    file_icon(im, 1250, 368, t)
    pill(im, (1470, 390), "后台工具", BLUE)
    text(im, (1468, 460), "读取示意", 30)
    text(im, (1468, 514), "退出待确认", 28, ORANGE, True)
    centered(im, 1355, 653, "屏幕不变，后台可能还在忙", 31, INK, True)
    arrow(im, (895, 503), (1180, 503), ORANGE)
    if t >= a["传到工具那里"]:
        parcel(im, (930, 503), (1140, 503), progress(t, a["传到工具那里"], 1.3), "停止通知", ORANGE)
    elif t >= a["真的停了吗"]:
        centered(im, 1025, 425, "？", 74, ORANGE, True)


def scene_two(im, scene, t):
    a, s = scene["visual_anchors"], state(scene, t)
    if not s["detail"]:
        for x, label, sub in [(345, "模型", "提出请求 · 看内容"), (960, "工具", "打开文件 · 取内容"),
                              (1575, "界面", "把进度展示给你")]:
            box(im, (x - 195, 375, x + 195, 650), WHITE, LINE)
            centered(im, x, 403, label, 43, BLUE, True)
            centered(im, x, 581, sub, 27)
        file_icon(im, 914, 472, t, scale=.43)
        arrow(im, (560, 480), (744, 480))
        arrow(im, (1175, 480), (1355, 480))
        if t >= a["请求读文件"]:
            parcel(im, (570, 480), (730, 480), progress(t, a["请求读文件"], 1.3), "读 notes.md")
        if t >= a["模型负责"]:
            arrow(im, (747, 710), (560, 710), GREEN)
            parcel(im, (740, 710), (570, 710), progress(t, a["模型负责"], 1.4), "文件内容", GREEN)
        centered(im, 960, 318, "先认清三个角色", 32, MUTED)
        return
    box(im, (175, 331, 865, 738), INK, INK)
    text(im, (211, 354), "生成器 · 一次交出一条", 31, "#acd0dd", True)
    lines = ["① 交出：正在读文件", "② 等待下一次来取", "③ 读文件，等待内容", "④ 交出：文件内容"]
    row = 0 if not s["event_sent"] else 1 if not s["next_arrived"] else 2 if not s["result_ready"] else 3
    for i, line in enumerate(lines):
        if i == row:
            box(im, (198, 417 + 68 * i, 840, 477 + 68 * i), "#384b54", ORANGE, radius=10)
        text(im, (225, 428 + 68 * i), line, 31, WHITE if i <= row else "#859398")
    box(im, (1250, 331, 1765, 738), WHITE, LINE)
    text(im, (1281, 354), "界面接收", 32, BLUE, True)
    arrow(im, (890, 470), (1220, 470), BLUE)
    arrow(im, (1220, 618), (890, 618), ORANGE)
    if s["event_sent"]:
        parcel(im, (895, 470), (1195, 470), progress(t, a["它运行到 yield"],
               a["更新界面"] - a["它运行到 yield"]), "进度 01", BLUE)
    if s["display_updated"]:
        pill(im, (1280, 451), "正在读文件")
    if s["next_requested"]:
        parcel(im, (1195, 618), (900, 618), progress(t, a["再要下一个"], 1.2), "再取一条", ORANGE)
    if s["result_ready"]:
        parcel(im, (900, 550), (1195, 550), progress(t, a["再要下一个"] + 2.8, 1.2), "内容 02", GREEN)
    if s["result_delivered"]:
        pill(im, (1280, 538), "文件内容已接住", GREEN)
    centered(im, 975, 758, "事件交付与历史保存，是两个步骤", 29, MUTED)


def scene_three(im, scene, t):
    a, s = scene["visual_anchors"], state(scene, t)
    if not s["pressure"]:
        centered(im, 960, 317, "请求 → 响应 → 收尾", 32, MUTED)
        for x, label in [(330, "接收程序"), (925, "工具"), (1510, "文件资源")]:
            centered(im, x, 388, label, 36, BLUE, True)
        box(im, (155, 460, 515, 580), WHITE, BLUE)
        centered(im, 335, 497, "请求结束" if t >= a["return 方法"] else "接收进度", 34)
        file_icon(im, 1440, 448, t, closed=s["file_closed"], scale=.65)
        arrow(im, (545, 520), (735, 520), RED)
        arrow(im, (1100, 520), (1375, 520), BLUE)
        box(im, (760, 460, 1080, 580), WHITE, GREEN if s["tool_responded"] else ORANGE)
        label = "已确认退出" if s["exit_confirmed"] else "正在收尾" if s["cleanup_started"] else (
            "开始响应" if s["tool_responded"] else "仍需响应取消")
        centered(im, 920, 498, label, 30, GREEN if s["exit_confirmed"] else INK, True)
        if s["signal_sent"]:
            parcel(im, (535, 520), (740, 520), progress(t, a["取消信号还得传下去"],
                   a["响应这个信号"] - a["取消信号还得传下去"]), "取消", RED)
        if s["cleanup_started"]:
            pill(im, (1365, 617), "文件已关闭" if s["file_closed"] else "正在关文件", GREEN)
        centered(im, 960, 717, "return() 发出请求，外部操作还得配合", 33, INK, True)
        return
    centered(im, 960, 315, "同一时刻，两条不同的路径", 32, MUTED)
    # The upper chain remains still while the separate producer keeps working.
    pill(im, (180, 395), "生成器：等下一次")
    pill(im, (1370, 395), "界面：还在处理", ORANGE)
    arrow(im, (565, 420), (1325, 420), BLUE)
    parcel(im, (700, 420), (1150, 420), progress(t, a["界面处理得慢"], 2), "上一条消息")
    centered(im, 940, 488, "没来取下一条 → 这一段等着", 31, BLUE, True)
    if s["independent_tool"]:
        pill(im, (180, 590), "后台工具", GREEN)
        arrow(im, (400, 615), (650, 615), GREEN)
        elapsed = t - a["可后台工具"]
        parcel(im, (425, 615), (620, 615), (elapsed % 2) / 2, "日志", GREEN)
        box(im, (680, 566, 1228, 695), WHITE, ORANGE if s["capacity"] else LINE)
        count = min(4, 1 + int(elapsed / 1.5))
        for i in range(4):
            fill = "#d6e6dc" if i < count else PAPER
            box(im, (703 + 127 * i, 587, 807 + 127 * i, 671), fill, LINE, radius=8)
            if i < count:
                centered(im, 754 + 127 * i, 608, str(i + 1), 33, GREEN, True)
        text(im, (1330, 570), "独立的缓冲区", 31, INK, True)
        text(im, (1330, 627), "容量示意：4 格" if s["capacity"] else "后台还可能在写", 27, ORANGE)
    if t >= a["截短还是写到磁盘"]:
        centered(im, 960, 739, "满了怎么办？ 截短 / 写磁盘，需要另定策略", 29, INK, True)


def scene_thirteen(im, scene, t):
    a, s = scene["visual_anchors"], state(scene, t)
    text(im, (185, 318), "QueryDeps：测试可替换的四个入口", 34, BLUE, True)
    box(im, (795, 383, 1295, 714), "#e6ede9", GREEN, width=3)
    for i, (label, phrase) in enumerate(zip(
            ["模型调用", "轻量压缩", "自动压缩", "生成标识"], PHRASES[13][:4], strict=True)):
        yy = 400 + 76 * i
        box(im, (820, yy, 1270, yy + 58), WHITE, LINE, radius=9)
        p = smooth(progress(t, a[phrase], .85))
        xx = 190 + 650 * p
        box(im, (xx, yy, xx + 405, yy + 58), BLUE if p == 1 else WHITE, BLUE, radius=9)
        text(im, (xx + 22, yy + 9), label + (" · 测试版" if t >= a[phrase] else ""), 28,
             WHITE if p == 1 else INK, True)
    if t >= a["正常、截断和恢复"]:
        for i, label in enumerate(["正常", "截断", "恢复"]):
            color = [GREEN, ORANGE, BLUE][i]
            pill(im, (1400, 389 + 105 * i), label, color)
            elapsed = t - a["正常、截断和恢复"] - i * 1.4
            ImageDraw.Draw(im).line((1400, 457 + 105 * i, 1710, 457 + 105 * i), LINE, 7)
            length = 300 * progress(elapsed, 0, 1.3) * (.55 if i == 1 else 1)
            if length > 0:
                ImageDraw.Draw(im).line((1400, 457 + 105 * i, 1400 + length, 457 + 105 * i), color, 7)
    if s["outside_scope"]:
        file_icon(im, 265, 413, t, scale=.7)
        pill(im, (450, 430), "工具仍可能运行", RED)
        pill(im, (450, 505), "日志仍可能写入", RED)
        text(im, (240, 622), "这一侧，要另作隔离和检查", 29, RED)
        box(im, (175, 724, 1760, 784), "#f0dfd7", RED, radius=12)
        centered(im, 960, 735, "替换范围之外：工具 / 日志 / 文件写入，仍要逐项检查", 30, RED, True)
    elif t >= a["原设计注释"]:
        for row, label in enumerate(["模型调用", "自动压缩"]):
            yy = 421 + row * 140
            for index in range(3):
                xx = 205 + index * 45
                box(im, (xx, yy + index * 5, xx + 130, yy + 85 + index * 5), WHITE, LINE, radius=5)
            text(im, (455, yy + 2), label, 28, BLUE, True)
            text(im, (455, yy + 47), "6–8 个测试文件", 26)
            arrow(im, (700, yy + 48), (778, yy + 48), BLUE)
        text(im, (205, 377), "过去各自重复替换（原设计注释）", 26, MUTED)
        centered(im, 960, 743, "集中从入口传入，减少各测试文件里的重复替换", 29, MUTED)


def writing_start(scene):
    return scene["visual_anchors"][scene["takeaway_start"]] + (5 if scene["id"] == 2 else 0)


def compose(scene, t):
    if "visual_anchors" not in scene:
        scene = prepare(scene)
    im = background(scene["id"]).copy()
    {1: scene_one, 2: scene_two, 3: scene_three, 13: scene_thirteen}[scene["id"]](im, scene, t)
    # Draw a short original ink stroke; the same pen later writes the takeaway.
    if .2 <= t < 2.2:
        paths, tip = partial_paths([[(160, 300), (310, 298), (470, 301), (655, 299)]],
                                  progress(t, .2, 1.8))
        for path in paths:
            ImageDraw.Draw(im).line(path, fill=BLUE, width=4)
        if tip:
            stamp_pen(im, tip, angle=0)
    start = writing_start(scene)
    if t >= start:
        value = TAKEAWAYS[scene["id"]]
        p = progress(t, start, 3.6)
        tip = write_text(im, value, (480, 819), 45, BLUE, p)
        if tip and 0 < p < 1:
            stamp_pen(im, tip, angle=90)
    bulb(im, scene, t)
    finish(im, scene, t)
    # Override the old episode counter: these are collection preparation clips.
    ImageDraw.Draw(im).rectangle((145, 1005, 1770, 1058), fill=PAPER)
    text(im, (155, 1014), f"{LEVELS[scene['id']]}  ·  画面改版样片  ·  原素材第 {scene['id']:02d} 幕", 23, MUTED)
    return im
