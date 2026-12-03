"""Lesson 02B: causal animations backed by executed async-generator experiments."""

from functools import lru_cache
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw

from .chat_pilot import FPS, PAPER, INK, BLUE, ORANGE, GREEN, RED, MUTED, LINE, WHITE, arrow, box, finish, text
from .handdraw_overlay import partial_paths, stamp_pen, write_text
from .intro_lesson import attach, active, moment, label, bookshelf
from .lively_overlay import bulb
from .synthesize_narration import digest
from .visual_episode import centered, parcel, pill, progress

ROOT = Path(__file__).resolve().parents[2]
LESSON = ROOT / "video/series/lessons/vol01-02b"


def specifications():
    return json.loads((LESSON / "storyboard.json").read_text(encoding="utf-8"))


def setup(output):
    voice = json.loads((output / "voice/recordings.json").read_text(encoding="utf-8"))
    prepared = json.loads((output / "narration/manifest.json").read_text(encoding="utf-8"))
    spec = specifications()
    if digest(LESSON / "script.md") != prepared["source_sha256"]:
        raise ValueError("Script changed after narration preparation")
    if digest(output / "narration/manifest.json") != voice["source_manifest_sha256"]:
        raise ValueError("Narration bundle changed after recording")
    if [s["id"] for s in voice["scenes"]] != list(range(1, 15)):
        raise ValueError("Expected all 14 recorded scenes")
    frame, scenes = 0, []
    for record, draft, story in zip(voice["scenes"], prepared["scenes"], spec["scenes"], strict=True):
        if digest(output / "voice" / record["audio_file"]) != record["audio_sha256"]:
            raise ValueError("Recording digest mismatch")
        if record["identity"]["text_sha256"] != draft["text_sha256"]:
            raise ValueError("Recorded text differs from prepared text")
        if digest(output / "narration" / draft["text_file"]) != draft["text_sha256"]:
            raise ValueError("Prepared text changed")
        scene = attach(record, story)
        scene["start_frame"] = frame
        scene["reaction_beats"] = [(0, "咱们一步步看", "look"),
                                   (scene["beats"][-1]["start"], "先找记录", "smile")]
        frame += scene["frames"]
        scenes.append(scene)
    evidence = json.loads((output / "experiment.json").read_text(encoding="utf-8"))
    return {"lesson": spec["id"], "title": spec["title"], "scenes": scenes,
            "frames": frame, "fps": FPS, "duration": frame / FPS, "evidence": evidence}


@lru_cache(maxsize=20)
def background(number, title):
    im = Image.new("RGB", (1920, 1080), PAPER)
    d = ImageDraw.Draw(im)
    for x in range(60, 1850, 45):
        for y in range(300, 790, 45):
            d.point((x, y), fill="#ddd6c8")
    text(im, (145, 57), "小电讲电路", 29, BLUE, True)
    text(im, (1300, 64), "卷一 · 02B · 进度与停止", 26, MUTED)
    text(im, (150, 134), title, 54, INK, True)
    text(im, (155, 225), "看消息怎么走，再看工作怎么停", 25, MUTED)
    d.line((155, 281, 1765, 281), fill=LINE, width=2)
    return im


def spinner(im, x, y, t, color=GREEN):
    d = ImageDraw.Draw(im)
    for i in range(8):
        angle = t * 1.8 + i * math.pi / 4
        radius = 7 if i else 12
        xx, yy = x + 40 * math.cos(angle), y + 40 * math.sin(angle)
        d.ellipse((xx - radius, yy - radius, xx + radius, yy + radius), fill=color if i < 3 else LINE)


def gate(im, opened=False):
    d = ImageDraw.Draw(im)
    d.line((900, 410, 900, 660), LINE, 10)
    d.line((1060, 410, 1060, 660), LINE, 10)
    d.line((900, 410, 1060, 410), LINE, 10)
    box(im, (910, 425, 1050 if not opened else 945, 655), "#e7cda6", ORANGE, radius=4)
    centered(im, 980, 680, "等待已结束" if opened else "等待尚未结束", 27, GREEN if opened else ORANGE, True)


def draw_hook(im, scene, t, evidence):
    label(im, 210, 360, "界面", "只看这里够吗？", BLUE, 460)
    label(im, 1240, 360, "后台工作", "退出状态待检查", GREEN, 460)
    arrow(im, (710, 425), (1190, 425), LINE)
    if active(scene, t, "stop"):
        pill(im, (260, 570), "停止显示新消息", RED)
    spinner(im, 1460, 605, t)
    if active(scene, t, "question"):
        centered(im, 960, 565, "？", 90, ORANGE, True)
    if active(scene, t, "route"):
        centered(im, 960, 744, "进度路线：向外传    /    停止路线：向内查", 32, BLUE, True)


def draw_pull(im, scene, t, evidence):
    label(im, 200, 350, "生成器", "沿着代码工作", GREEN, 400)
    label(im, 1320, 350, "界面接收方", "一条条取值", BLUE, 400)
    arrow(im, (1260, 540), (650, 540), ORANGE)
    arrow(im, (650, 665), (1260, 665), GREEN)
    if active(scene, t, "next"):
        parcel(im, (1220, 540), (700, 540), progress(t, moment(scene, "next"), 1.5), "取下一条", ORANGE)
    if active(scene, t, "yield"):
        parcel(im, (700, 665), (1220, 665), progress(t, moment(scene, "yield"), 1.7), "① 开始读取", GREEN)
        resumed = t >= moment(scene, "again") + 1.6
        delivered = t >= moment(scene, "again") + 3.3
        status = "已交第 2 条，等下次" if delivered else "继续执行" if resumed else "暂停在 yield"
        pill(im, (235, 575), status, ORANGE if delivered or not resumed else GREEN)
    if active(scene, t, "again"):
        parcel(im, (1220, 540), (700, 540), progress(t, moment(scene, "again"), 1.6), "再取下一条", BLUE)
        if t >= moment(scene, "again") + 1.6:
            parcel(im, (700, 665), (1220, 665), progress(t, moment(scene, "again") + 1.6, 1.7), "② 读到内容", GREEN)
    if active(scene, t, "term"):
        centered(im, 960, 754, "异步生成器：逐条交出，也能等待", 33, INK, True)


def draw_prediction(im, scene, t, evidence):
    is_pull = scene["story"]["layout"] == "predict_pull"
    if is_pull:
        label(im, 230, 370, "已取得第 1 条", "暂时不再 next()", BLUE, 480)
        label(im, 1190, 370, "第 2 条", "会自动产生吗？", ORANGE, 480)
        arrow(im, (750, 440), (1140, 440), LINE)
        notes = ["A · 自己继续产生", "B · 等下次来取"]
    else:
        label(im, 200, 350, "库存：5 → 3", "预留发生在等待前", GREEN, 450)
        gate(im)
        label(im, 1240, 350, "请求关闭", "会立刻清理吗？", RED, 450)
        notes = ["A · 关闭能打断等待", "B · 还得处理等待点"]
    for i, note in enumerate(notes):
        pill(im, (310 + i * 850, 720), note, BLUE if i == 0 else ORANGE)
    if t >= scene["duration"]:
        centered(im, 960, 305, "可以暂停，先想想依据", 28, MUTED)


def draw_terminal(im, scene, t, evidence):
    box(im, (170, 325, 1760, 777), INK, INK)
    text(im, (210, 350), "本集离线实验 · 实际执行输出", 30, "#a1c8d8", True)
    if active(scene, t, "command"):
        text(im, (215, 425), "node exercise.mjs", 42, WHITE, mono=True)
    counts = [("zero", "首次取值之前", evidence["pull"]["beforeFirst"]),
              ("one", "不再取下一条", evidence["pull"]["whilePaused"]),
              ("three", "继续取完以后", evidence["pull"]["produced"])]
    for i, (key, title, value) in enumerate(counts):
        if active(scene, t, key):
            text(im, (250 + i * 510, 540), title, 32, "#a1c8d8")
            centered(im, 445 + i * 510, 610, str(value), 75, WHITE, True)


def draw_code(im, scene, t, evidence):
    text(im, (190, 301), "语法示意 · 完整实验见练习包", 23, MUTED)
    box(im, (180, 340, 1050, 760), INK, INK)
    lines = ['async function* events() {', '    yield "reading";', '    yield "content";',
             '    yield "handoff";', '    return {status: "complete"};', '}']
    current = 4 if active(scene, t, "terminal") else 1 if active(scene, t, "yield") else -1
    for i, value in enumerate(lines):
        if i == current:
            box(im, (200, 365 + i * 58, 1028, 415 + i * 58), "#34545f", "#34545f", radius=4)
        text(im, (218, 368 + i * 58), value, 29, WHITE, mono=True)
    label(im, 1190, 350, "next()", "调用方请求下一条", BLUE, 510)
    if active(scene, t, "yield"):
        label(im, 1190, 525, "yield", "交出事件，暂停", GREEN, 510)
    if active(scene, t, "terminal"):
        pill(im, (1180, 705), "第 4 次：done = true", ORANGE)


def draw_buffer(im, scene, t, evidence):
    label(im, 190, 340, "界面停在第 1 条", "没有再次取值", BLUE, 470)
    label(im, 1260, 340, "独立后台工作", "仍能继续产出", GREEN, 470)
    box(im, (640, 530, 1260, 710), WHITE, ORANGE, width=4)
    centered(im, 950, 478, "缓冲区 · 仅 2 个位置", 32, ORANGE, True)
    stage = 0
    if active(scene, t, "fill"):
        stage = 1 if t < moment(scene, "fill") + 1.3 else 2
    if active(scene, t, "drop"):
        stage = 3
    values = [] if stage == 0 else [2] if stage == 1 else [2, 3] if stage == 2 else evidence["buffer"]["whilePaused"]["buffered"]
    for i in range(2):
        box(im, (680 + 280 * i, 560, 920 + 280 * i, 675), "#e6eeeb", GREEN)
        centered(im, 800 + 280 * i, 581, str(values[i]) if i < len(values) else "空", 53, GREEN, True)
    if stage:
        parcel(im, (1490, 508), (1130, 540), progress(t, moment(scene, "fill"), 1.2), "后台消息", GREEN)
    if stage == 3:
        parcel(im, (715, 615), (400, 650), progress(t, moment(scene, "drop"), 1.5), "② 丢弃", RED)
        row = evidence["buffer"]["whilePaused"]
        centered(im, 960, 739, f"产生 {row['produced']} · 显示 {len(row['displayed'])} · 缓冲 {len(row['buffered'])} · 丢弃 {row['dropped']}", 33, INK, True)


def cancellation_state(scene, t):
    mode = scene["story"]["scenario"]
    requested = active(scene, t, "request")
    if mode == "signal_wired":
        return {"requested": requested, "signal": requested, "exited": active(scene, t, "exit"),
                "cleanup": active(scene, t, "cleanup"), "released": False, "inventory": 3}
    released = active(scene, t, "release")
    cleaned = active(scene, t, "cleanup")
    return {"requested": requested, "signal": requested and mode == "signal_ignored",
            "exited": active(scene, t, "exit") if mode == "close_only" else cleaned,
            "cleanup": cleaned, "released": released, "inventory": 3}


def draw_cancel(im, scene, t, evidence):
    mode = scene["story"]["scenario"]
    state = cancellation_state(scene, t)
    label(im, 180, 340, "调用方", "请求关闭" if mode == "close_only" else "发送取消通知", BLUE, 455)
    label(im, 1250, 340, "等待操作", "监听已接入" if mode == "signal_wired" else "没有取消监听", GREEN, 455)
    gate(im, state["exited"])
    if state["requested"]:
        parcel(im, (650, 540), (1260, 540), progress(t, moment(scene, "request"), 1.7),
               ("return：关闭已处理" if state["cleanup"] else "return：请求排队") if mode == "close_only" else "abort：发出通知", ORANGE)
    if mode == "signal_ignored":
        d = ImageDraw.Draw(im)
        d.line((1185, 505, 1220, 575), RED, 7)
        d.line((1220, 505, 1185, 575), RED, 7)
    if state["released"]:
        pill(im, (740, 316), "演示者手动放行", ORANGE)
    elif mode == "signal_wired" and active(scene, t, "respond"):
        pill(im, (738, 316), "等待响应取消", GREEN)
    for i, (title, value) in enumerate([("通知已发", state["signal"]), ("操作退出", state["exited"]), ("清理完成", state["cleanup"])]):
        pill(im, (260 + 550 * i, 738), title + ("：是" if value else "：否"), GREEN if value else MUTED)
    if not state["exited"]:
        spinner(im, 1490, 620, t, ORANGE)
    else:
        centered(im, 1490, 593, "已确认退出", 35, GREEN, True)
    row = next(row for row in evidence["cancellation"] if row["mode"] == mode)
    if mode == "signal_wired" and active(scene, t, "immediate"):
        confirmed = active(scene, t, "confirmed")
        snapshot = row["beforeRelease"] if confirmed else row["immediately"]
        title = "处理通知后" if confirmed else "回看刚发通知时"
        label(im, 180, 576, title, "退出：" + ("是" if snapshot["operationExited"] else "否") +
              " / 清理：" + ("是" if snapshot["cleanup"] else "否"), BLUE, 455)


def draw_ledger(im, scene, t, evidence):
    p = progress(t, moment(scene, "reserve"), 1.8)
    bookshelf(im, p=p)
    remaining = evidence["cancellation"][1]["final"]["inventory"] if p == 1 else 5
    label(im, 1250, 350, f"库存：{remaining} 本", "等待之前已预留", GREEN, 460)
    if active(scene, t, "cleanup"):
        label(im, 1250, 550, "本例清理：完成", "只记状态，没有撤销", ORANGE, 460)
    if active(scene, t, "boundary"):
        centered(im, 960, 744, "真实清理可能失败；业务撤销还需要另行实现", 31, RED, True)


def draw_table(im, scene, t, evidence, reveal=False):
    xs = [170, 600, 885, 1170, 1460, 1770]
    titles = ["场景", "通知已发", "放行前退出", "放行前清理", "最终库存"]
    box(im, (170, 355, 1770, 692), WHITE, LINE)
    for j, title in enumerate(titles):
        centered(im, (xs[j] + xs[j + 1]) / 2, 372, title, 28, BLUE, True)
    names = ["只请求关闭", "信号接上", "信号未接入"]
    for i, row in enumerate(evidence["answers"]):
        visible = reveal and active(scene, t, row["scenario"])
        yy = 442 + i * 80
        ImageDraw.Draw(im).line((170, yy - 14, 1770, yy - 14), LINE, 2)
        values = [names[i], *["是" if row[key] else "否" for key in ("signal", "exitedBeforeRelease", "cleanedBeforeRelease")], str(row["inventory"])]
        for j, value in enumerate(values):
            centered(im, (xs[j] + xs[j + 1]) / 2, yy, value if visible or j == 0 else "？", 31, INK, visible)
    centered(im, 960, 740, "观察点：beforeRelease（手动放行等待之前）", 31, ORANGE, True)
    if not reveal and t >= scene["duration"]:
        pill(im, (725, 295), "暂停，按记录填表", BLUE)


def draw_recap(im, scene, t, evidence):
    for i, title in enumerate(["界面 / 调用方", "传递链", "工具 / 等待点"]):
        label(im, 180 + 600 * i, 340, title, ["取进度，发停止", "交事件，传信号", "执行与清理"][i], BLUE if i == 0 else GREEN, 380)
    if active(scene, t, "progress"):
        arrow(im, (1500, 555), (430, 555), GREEN)
        parcel(im, (1450, 555), (490, 555), progress(t, moment(scene, "progress"), 2), "进度事件", GREEN)
    if active(scene, t, "cancel"):
        arrow(im, (430, 660), (1500, 660), ORANGE)
        parcel(im, (490, 660), (1450, 660), progress(t, moment(scene, "cancel"), 2), "停止通知", ORANGE)
    if active(scene, t, "next"):
        centered(im, 960, 745, "下一集 02C · 材料放不下，回答被截断", 33, BLUE, True)


def compose(scene, t, evidence):
    im = background(scene["id"], scene["title"]).copy()
    layout = scene["story"]["layout"]
    drawers = {"hook": draw_hook, "pull": draw_pull, "predict_pull": draw_prediction,
               "predict_cancel": draw_prediction, "terminal": draw_terminal, "code": draw_code,
               "buffer": draw_buffer, "cancel": draw_cancel, "ledger": draw_ledger, "recap": draw_recap}
    if layout in ("exercise", "answers"):
        draw_table(im, scene, t, evidence, layout == "answers")
    else:
        drawers[layout](im, scene, t, evidence)
    if .2 <= t < 1.9:
        paths, tip = partial_paths([[(160, 300), (305, 297), (470, 301), (645, 298)]], progress(t, .2, 1.5))
        for path in paths:
            ImageDraw.Draw(im).line(path, fill=BLUE, width=4)
        if tip:
            stamp_pen(im, tip)
    if t >= scene["writing_start"]:
        p = progress(t, scene["writing_start"], 3.2)
        tip = write_text(im, scene["story"]["takeaway"], (480, 818), 44, BLUE, p)
        if tip and 0 < p < 1:
            stamp_pen(im, tip, angle=90)
    bulb(im, scene, t)
    finish(im, scene, t)
    ImageDraw.Draw(im).rectangle((145, 1005, 1800, 1058), fill=PAPER)
    text(im, (155, 1014), f"卷一 · 02B   {scene['id']:02d} / 14   离线教学实验 · 动画间隔非实测耗时", 23, MUTED)
    return im
