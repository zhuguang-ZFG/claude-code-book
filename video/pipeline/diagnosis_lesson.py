"""Lesson 02E: diagnose observable boundaries, preserving unknown state."""

from functools import lru_cache
import json
from pathlib import Path

from PIL import Image, ImageDraw

from .chat_pilot import FPS, PAPER, INK, BLUE, ORANGE, GREEN, RED, MUTED, LINE, WHITE, arrow, box, finish, text
from .handdraw_overlay import partial_paths, stamp_pen, write_text
from .intro_lesson import attach, active, moment, label
from .lively_overlay import bulb
from .synthesize_narration import digest
from .visual_episode import centered, parcel, pill, progress

ROOT = Path(__file__).resolve().parents[2]
LESSON = ROOT / "video/series/lessons/vol01-02e"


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
        # Heading metadata can retain CR from a CRLF draft; speech bytes stay unchanged.
        scene["title"] = scene["title"].strip()
        scene["start_frame"] = frame
        is_question = story["layout"] in {"prediction", "exercise"}
        scene["reaction_beats"] = [(0, "咱们一步步看", "look"),
                                   (scene["beats"][-1]["start"], "你先试一试" if is_question else "先找记录",
                                    "question" if is_question else "smile")]
        frame += scene["frames"]
        scenes.append(scene)
    evidence = json.loads((output / "experiment.json").read_text(encoding="utf-8"))
    return {"lesson": spec["id"], "title": spec["title"], "scenes": scenes,
            "frames": frame, "fps": FPS, "duration": frame / FPS, "evidence": evidence}


@lru_cache(maxsize=20)
def background(number, title):
    im = Image.new("RGB", (1920, 1080), PAPER)
    d = ImageDraw.Draw(im)
    for x in range(160, 1770, 45):
        for y in range(320, 785, 45):
            d.point((x, y), fill="#ddd6c8")
    text(im, (145, 57), "小电讲电路", 29, BLUE, True)
    text(im, (1290, 64), "卷一 · 02E · 跟做复盘", 26, MUTED)
    text(im, (150, 134), title, 54, INK, True)
    text(im, (155, 225), "跟着实际记录，找到这次停下的位置", 25, MUTED)
    d.line((155, 281, 1765, 281), fill=LINE, width=2)
    return im


def terminal(im, lines, y=500, width=1500, x=None):
    x = (1920 - width) // 2 if x is None else x
    box(im, (x, y, x + width, y + 55 + len(lines) * 48), INK, INK)
    for i, line in enumerate(lines):
        text(im, (x + 30, y + 24 + i * 48), line, 30, WHITE, mono=True)


def metrics(im, row, y=695):
    values = [("请求", len(row["requests"])), ("本轮执行", row["executions"]), ("剩余库存", row["inventory"])]
    for i, (name, value) in enumerate(values):
        pill(im, (250 + i * 560, y), f"{name}：{value}", [BLUE, ORANGE, GREEN][i])


def shelf(im, x, y, before, after, p=1):
    d = ImageDraw.Draw(im)
    for i in range(before):
        moved = i >= after
        yy = y - (95 * p if moved else 0)
        xx = x + i * 70 + (100 * p if moved else 0)
        box(im, (xx, yy, xx + 54, yy + 110), ORANGE if moved else BLUE, INK)
        d.line((xx + 12, yy + 12, xx + 12, yy + 96), PAPER, 3)
    d.line((x - 20, y + 120, x + before * 70 + 10, y + 120), INK, 4)
    text(im, (x, y + 140), f"可用：{after if p >= .99 else before} 本", 31, GREEN, True)


def rail(im, states, *, y=350):
    for i, (name, state) in enumerate(states):
        x = 180 + i * 270
        color = GREEN if state == "done" else RED if state in {"fault", "error"} else LINE
        box(im, (x, y, x + 220, y + 110), WHITE, color)
        centered(im, x + 110, y + 19, name, 29, INK, True)
        centered(im, x + 110, y + 64, {"done": "已记录", "fault": "未交回", "error": "异常退出", "wait": "—"}[state], 23, color)
        if i < len(states) - 1:
            arrow(im, (x + 228, y + 54), (x + 260, y + 54), color)


def request_panel(im, x, y, title, messages, width=680):
    box(im, (x, y, x + width, y + 280), WHITE, LINE)
    text(im, (x + 22, y + 18), title, 31, BLUE, True)
    has_call = any(block.get("type") == "tool_use" for message in messages or []
                   if isinstance(message["content"], list) for block in message["content"])
    results = [block for message in messages or [] if isinstance(message["content"], list)
               for block in message["content"] if block.get("type") == "tool_result"]
    text(im, (x + 24, y + 90), "助手调用：call-1" if has_call else "助手调用：未知", 30, INK)
    if results:
        error = results[0]["is_error"]
        text(im, (x + 24, y + 150), "结果：permission_denied" if error else "结果：预留 2，剩余 3", 30, RED if error else GREEN)
        text(im, (x + 24, y + 210), "关联编号：call-1", 28, GREEN)
    else:
        text(im, (x + 24, y + 150), "工具结果：未见", 32, RED, True)


def normal_state(scene, t):
    return {key: active(scene, t, key) for key in ("request", "policy", "execute", "return", "second", "done")}


def receipt_state(scene, t):
    return {"executed": active(scene, t, "execute"), "lost": active(scene, t, "lost"),
            "history_known": False, "second_request": False}


def draw_hook(im, scene, t, evidence):
    label(im, 220, 350, "没有等到答复", "下一步，先查什么？", BLUE, 640)
    if active(scene, t, "rerun"):
        label(im, 1110, 350, "重新运行", "先停一下，看看已有动作", ORANGE, 620)
    if active(scene, t, "stock"):
        shelf(im, 280, 590, 5, 5)
        shelf(im, 1140, 590, 5, evidence["cases"]["receipt_lost"]["inventory"], progress(t, moment(scene, "stock"), 2))
    if active(scene, t, "trace"):
        parcel(im, (700, 550), (1050, 550), progress(t, moment(scene, "trace"), 1.8), "查记录", BLUE)


def draw_records(im, scene, t, evidence):
    rows = [("conditions", "运行条件", "起点 / 请求预算"), ("events", "事件顺序", "编号 / 顺序号"),
            ("requests", "实际请求", "工具结果收到没"), ("ledger", "业务账本", "库存 / 预留记录")]
    for i, (key, name, note) in enumerate(rows):
        if active(scene, t, key):
            label(im, 180 + i * 420, 370, name, note, [BLUE, ORANGE, BLUE, GREEN][i], 350)
    if active(scene, t, "snapshot"):
        label(im, 230, 620, "正常返回", "可取最终历史快照", GREEN, 670)
    if active(scene, t, "unknown"):
        label(im, 1030, 620, "异常退出", "最终历史：未知", RED, 670)


def draw_normal(im, scene, t, evidence):
    state = normal_state(scene, t)
    names = ["请求 1", "权限", "库存动作", "工具返回", "请求 2", "循环退出"]
    rail(im, [(name, "done" if state[key] else "wait") for name, key in zip(names, state)])
    for i, key in enumerate(state):
        if state[key] and t - moment(scene, key) < 2:
            parcel(im, (190 + i * 265, 500), (390 + i * 265, 500), progress(t, moment(scene, key), 1.7), "记录", BLUE)
    if state["execute"]:
        shelf(im, 260, 600, 5, 3, progress(t, moment(scene, "execute"), 1.7))
    if state["second"]:
        label(im, 1000, 560, "实际第二次请求", "调用 + 对应工具结果", GREEN, 700)
    if active(scene, t, "match"):
        text(im, (1030, 735), "call-1  →  tool_use_id: call-1", 29, BLUE, mono=True)


def draw_walkthrough(im, scene, t, evidence):
    row = evidence["cases"]["budget"]
    if active(scene, t, "command"):
        terminal(im, ["python exercise.py --case A"], y=330)
    if active(scene, t, "state"):
        label(im, 210, 500, "最终状态", row["status"], BLUE, 610)
    if active(scene, t, "last"):
        event = row["events"][-1]
        label(im, 1030, 500, f"最后事件 #{event['seq']}", event["kind"], ORANGE, 660)
    if active(scene, t, "counts"):
        metrics(im, row, y=710)


def draw_budget(im, scene, t, evidence):
    row = evidence["cases"]["budget"]
    if active(scene, t, "counts"):
        metrics(im, row, y=365)
    if active(scene, t, "question"):
        label(im, 270, 500, "仍在等模型？", "还是循环已经返回？", BLUE, 650)
    if active(scene, t, "returned"):
        label(im, 1050, 500, row["status"], "最后事件：loop_return", RED, 650)
    if active(scene, t, "history"):
        text(im, (260, 715), "返回的历史有工具结果；没有第二次请求", 37, GREEN, True)
    if active(scene, t, "retry"):
        text(im, (260, 770), "从头重跑 ≠ 从断点继续", 30, RED, True)


def draw_denied(im, scene, t, evidence):
    row = evidence["cases"]["deny"]
    if active(scene, t, "deny"):
        label(im, 210, 350, "权限：deny", "工具没有进入", RED, 600)
    if active(scene, t, "second"):
        request_panel(im, 1000, 350, "实际第二次请求", row["requests"][1], 720)
    if active(scene, t, "counts"):
        metrics(im, row)
    if active(scene, t, "scope"):
        text(im, (230, 780), "本例：已拒绝、已返回；没有审批等待", 29, MUTED)


def draw_drop(im, scene, t, evidence):
    row = evidence["cases"]["drop"]
    if active(scene, t, "history"):
        request_panel(im, 190, 350, "最终历史快照", row["history"])
    if active(scene, t, "request"):
        request_panel(im, 1050, 350, "实际第二次请求", row["requests"][1])
    if active(scene, t, "boundary"):
        parcel(im, (880, 505), (1020, 505), progress(t, moment(scene, "boundary"), 1.6), "漏发", RED)
        ImageDraw.Draw(im).line((975, 440, 975, 580), RED, 7)
    if active(scene, t, "counts"):
        metrics(im, row)
    if active(scene, t, "scope"):
        text(im, (240, 780), "预设模型照常结束；不能证明交接完整", 29, RED)


def draw_receipt(im, scene, t, evidence):
    state = receipt_state(scene, t)
    rail(im, [("请求 1", "done" if active(scene, t, "request") else "wait"),
              ("权限", "done" if state["executed"] else "wait"),
              ("库存动作", "done" if state["executed"] else "wait"),
              ("工具返回", "fault" if state["lost"] else "wait"),
              ("请求 2", "wait"), ("循环退出", "error" if state["lost"] else "wait")])
    if state["executed"]:
        shelf(im, 260, 605, 5, 3, progress(t, moment(scene, "execute"), 1.7))
    if state["lost"]:
        terminal(im, ["tool_committed → receipt_lost", "loop_exception: ReceiptLost"], y=550, width=850, x=900)
    if active(scene, t, "unknown"):
        pill(im, (1300, 740), "历史：未知", RED)


def draw_retry(im, scene, t, evidence):
    rows = evidence["retry"]
    if active(scene, t, "first"):
        label(im, 200, 340, "第一轮：回执丢失", "运行 task-first", ORANGE, 680)
        shelf(im, 270, 605, 5, rows[0]["inventory"])
    if active(scene, t, "second"):
        label(im, 1040, 340, "第二轮：从头重跑", "运行 task-retry", RED, 680)
        shelf(im, 1110, 605, 3, rows[1]["inventory"], progress(t, moment(scene, "second"), 1.7))
    if active(scene, t, "ledger"):
        pill(im, (820, 540), "账本：2 次预留", RED)
    if active(scene, t, "ids"):
        text(im, (250, 775), "两轮各有 call-1；不能据此跨轮防重", 30, BLUE)


def draw_report(im, scene, t, evidence):
    rows = [("effect", "工具执行一次；库存 5 → 3", GREEN),
            ("history", "历史有结果；实际请求缺结果", BLUE)]
    for i, (key, value, color) in enumerate(rows):
        if active(scene, t, key):
            label(im, 240, 350 + i * 180, f"证据 {i + 1}", value, color, 900)
    if active(scene, t, "remove"):
        ImageDraw.Draw(im).rectangle((265, 562, 1110, 660), fill=PAPER)
        text(im, (290, 590), "删去最终历史快照", 36, RED, True)
    if active(scene, t, "unknown"):
        label(im, 1260, 460, "记录不足", "先补证据", RED, 450)
    if active(scene, t, "scope"):
        centered(im, 960, 750, "诊断仅识别本课场景；不知道就明确写出", 31, MUTED)


def draw_reference(im, scene, t, evidence):
    if active(scene, t, "keep"):
        label(im, 190, 350, "原故障记录", "保留，不改写", ORANGE, 610)
    if active(scene, t, "fresh"):
        label(im, 1050, 350, "独立对照", "全新库存：5 本", BLUE, 660)
    if active(scene, t, "fixed"):
        label(im, 1050, 515, "完整交接", "第二次请求收到结果 / 库存 3", GREEN, 660)
    if active(scene, t, "scope"):
        text(im, (215, 570), "不是原账本的回滚", 34, RED, True)
    if active(scene, t, "test"):
        result = evidence["test_run"]
        terminal(im, ["python exercise.py --test", f"Ran {result['count']} tests / {'OK' if result['passed'] else 'FAILED'}"], y=660)


def draw_challenge(im, scene, t, evidence, reveal=False):
    xs = [180, 350, 600, 850, 1100, 1760]
    headers = ["案例", "请求", "本轮执行", "库存", "最有依据的判断"]
    box(im, (180, 335, 1760, 708), WHITE, LINE)
    for i, title in enumerate(headers):
        centered(im, (xs[i] + xs[i + 1]) / 2, 355, title, 28, BLUE, True)
    for i, row in enumerate(evidence["answers"]):
        yy = 430 + i * 67
        visible = reveal and active(scene, t, row["case"])
        ImageDraw.Draw(im).line((180, yy - 13, 1760, yy - 13), LINE, 2)
        values = [row["case"], str(row["requests"]), str(row["executions"]), str(row["inventory"]), row["label"]]
        for j, value in enumerate(values):
            centered(im, (xs[j] + xs[j + 1]) / 2, yy, value if visible or j == 0 else "？", 30, INK, visible)
    if reveal and active(scene, t, "command"):
        text(im, (200, 735), "python exercise.py --answers", 30, BLUE, mono=True)
        text(im, (1050, 735), "python exercise.py --test", 30, GREEN, mono=True)
    elif not reveal:
        text(im, (200, 740), "python exercise.py --case A", 30, BLUE, mono=True)
        text(im, (1050, 740), "依次换成 B / C / D", 30, ORANGE)


def draw_recap(im, scene, t, evidence):
    rows = [("start", "起点", "条件和运行编号"), ("path", "交接", "沿事件与请求查"), ("ledger", "动作", "单独核对业务账本")]
    for i, (key, name, note) in enumerate(rows):
        if active(scene, t, key):
            label(im, 210 + i * 560, 370, name, note, [BLUE, ORANGE, GREEN][i], 440)
    if active(scene, t, "next"):
        label(im, 470, 610, "下一单元 · 03A", "工具怎样声明名称、检查参数", BLUE, 980)
    elif active(scene, t, "scope"):
        centered(im, 960, 685, "真实等待、恢复、并发：还要继续验证", 36, RED, True)


def compose(scene, t, evidence):
    im = background(scene["id"], scene["title"]).copy()
    drawers = {"hook": draw_hook, "records": draw_records, "normal": draw_normal,
               "walkthrough": draw_walkthrough, "budget": draw_budget, "denied": draw_denied,
               "drop": draw_drop, "receipt": draw_receipt, "retry": draw_retry,
               "report": draw_report, "reference": draw_reference, "exercise": draw_challenge,
               "recap": draw_recap}
    if scene["story"]["layout"] == "answers":
        draw_challenge(im, scene, t, evidence, reveal=True)
    else:
        drawers[scene["story"]["layout"]](im, scene, t, evidence)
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
    text(im, (155, 1014), f"卷一 · 02E   {scene['id']:02d} / 14   离线教学实验 · 顺序号不代表耗时", 23, MUTED)
    return im
