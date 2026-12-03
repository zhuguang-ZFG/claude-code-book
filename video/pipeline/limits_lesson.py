"""Lesson 02C: input/output limits backed by executed offline experiments."""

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
LESSON = ROOT / "video/series/lessons/vol01-02c"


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
        is_question = story["layout"] in {"prediction", "truncated", "exercise"}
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
    for x in range(60, 1850, 45):
        for y in range(300, 790, 45):
            d.point((x, y), fill="#ddd6c8")
    text(im, (145, 57), "小电讲电路", 29, BLUE, True)
    text(im, (1290, 64), "卷一 · 02C · 运行边界", 26, MUTED)
    text(im, (150, 134), title, 54, INK, True)
    text(im, (155, 225), "看清材料、回答和动作，决定下一步", 25, MUTED)
    d.line((155, 281, 1765, 281), fill=LINE, width=2)
    return im


def meter(im, x, y, units, capacity=10, width=650):
    """Show overflow as a separate red extension, never as an accepted input."""
    scale = width / 24
    d = ImageDraw.Draw(im)
    box(im, (x, y, x + width, y + 64), WHITE, LINE)
    if units:
        d.rectangle((x + 4, y + 4, x + max(5, units * scale), y + 60), fill=GREEN if units <= capacity else ORANGE)
    marker = x + capacity * scale
    d.line((marker, y - 16, marker, y + 78), fill=RED, width=4)
    text(im, (x, y + 86), f"材料 {units} 格 / 容量 {capacity} 格", 29, INK, True)
    text(im, (marker - 30, y - 50), "上限", 25, RED)


def draw_hook(im, scene, t, evidence):
    label(im, 180, 350, "入口 · 材料", "是否被接受？", BLUE, 440)
    label(im, 1300, 350, "出口 · 回答", "是否已经写完？", GREEN, 440)
    label(im, 750, 350, "处理请求", "先查记录", ORANGE, 420)
    arrow(im, (630, 415), (730, 415), BLUE)
    arrow(im, (1180, 415), (1280, 415), GREEN)
    if active(scene, t, "input"):
        meter(im, 190, 590, 14, width=480)
        pill(im, (220, 510), "材料超限 · 拒绝", RED)
    if active(scene, t, "output"):
        for i in range(5):
            box(im, (1280, 535 + i * 40, 1720, 563 + i * 40), GREEN if i < 2 else WHITE, LINE)
        text(im, (1285, 749), "已有部分回答", 29, GREEN, True)
    if active(scene, t, "route"):
        parcel(im, (680, 690), (1110, 690), progress(t, moment(scene, "route"), 2), "先定位问题", BLUE)


def draw_limits(im, scene, t, evidence):
    for i, (key, title, notes, color) in enumerate([
        ("input", "输入被拒绝", ["本例：生成之前", "accepted = false"], RED),
        ("output", "输出被截断", ["本例：已有部分内容", "stop_reason = max_tokens"], ORANGE),
    ]):
        x = 200 + 850 * i
        label(im, x, 350, title, notes[0], color, 650)
        if active(scene, t, key):
            text(im, (x + 20, 540), notes[1], 32, color, mono=True)
    if active(scene, t, "units"):
        box(im, (300, 660, 1620, 770), "#e8eee9", GREEN)
        centered(im, 960, 677, "格数是教学权重，不能当作字数或 token", 33, GREEN, True)
        centered(im, 960, 726, "真实服务：上下文与输出预算可能关联", 27, MUTED)


def draw_prediction(im, scene, t, evidence):
    items = evidence["input"]["unchanged"]["requests"][0]["items"]
    keys = ["constraint", "facts", "log"]
    names = ["约束", "事实", "重复日志"]
    for i, item in enumerate(items):
        if active(scene, t, keys[i]):
            label(im, 190 + 560 * i, 345, names[i], f"{item['units']} 格", [BLUE, GREEN, ORANGE][i], 430)
    if active(scene, t, "reject"):
        meter(im, 230, 595, sum(item["units"] for item in items), width=850)
        pill(im, (1270, 550), "第一次：拒绝", RED)
    if active(scene, t, "question"):
        label(im, 1230, 635, "再发同一份", "会通过吗？", BLUE, 470)
    if t >= scene["duration"]:
        centered(im, 960, 305, "暂停一下，先想想材料有没有变", 27, ORANGE, True)


def draw_retry(im, scene, t, evidence):
    if active(scene, t, "command"):
        box(im, (180, 325, 1740, 415), INK, INK)
        text(im, (215, 342), "python exercise.py", 39, WHITE, mono=True)
    rows = evidence["input"]["unchanged"]["requests"]
    for i, (key, row) in enumerate(zip(("first", "second", "third"), rows, strict=True)):
        if active(scene, t, key):
            x = 210 + 555 * i
            label(im, x, 470, f"第 {row['attempt']} 次", f"{row['units']} > {row['capacity']}：拒绝", RED, 420)
            parcel(im, (x + 40, 668), (x + 365, 668), progress(t, moment(scene, key), 1.8), "同一份材料", ORANGE)
    if active(scene, t, "result"):
        centered(im, 960, 752, "请求 3 次 / 接受 0 次 / input_limit", 35, RED, True)


def draw_compact(im, scene, t, evidence):
    label(im, 200, 335, "约束 2 + 事实 4", "完整保留", BLUE, 620)
    rows = evidence["input"]["compact"]["requests"]
    changed = active(scene, t, "summary")
    p = progress(t, moment(scene, "summary"), 1.8) if changed else 0
    amount = rows[0]["units"] + (rows[1]["units"] - rows[0]["units"]) * p
    meter(im, 210, 580, round(amount), width=700)
    label(im, 1070, 335, "日志 8 → 摘要 2" if changed else "重复日志 8", "手写摘要，省略细节", ORANGE, 620)
    if changed:
        parcel(im, (1420, 520), (850, 535), p, "用摘要替换日志", ORANGE)
    if active(scene, t, "accept"):
        pill(im, (260, 490), "第二次请求：接受", GREEN)
    if active(scene, t, "lossy"):
        label(im, 1080, 590, f"另一份：{evidence['lossy']['units']} 格", "缺少约束，仍不合格", RED, 610)
    if active(scene, t, "blocked"):
        text(im, (1110, 740), "校验失败 / 未发送", 31, RED, True)


def draw_still_large(im, scene, t, evidence):
    rows = evidence["input"]["still_large"]["requests"]
    if active(scene, t, "initial"):
        meter(im, 215, 450, rows[0]["units"], width=650)
        text(im, (215, 345), "第一次 · 整理前", 35, ORANGE, True)
    if active(scene, t, "summary"):
        meter(im, 1050, 450, rows[1]["units"], width=650)
        text(im, (1050, 345), "第二次 · 整理后", 35, ORANGE, True)
        arrow(im, (885, 478), (1020, 478), ORANGE)
    if active(scene, t, "stop"):
        pill(im, (680, 650), "2 / 2 次 · 仍然超限，停止", RED)
    if active(scene, t, "scope"):
        centered(im, 960, 755, "删消息 / 改工具结果 / 摘要 / 折叠：触发条件各异", 29, MUTED)


def checklist(im, x, y, count, width=630):
    names = ["核对库存", "确认数量", "记录结果", "检查回执", "核对库存变化"]
    for i, name in enumerate(names):
        box(im, (x, y + i * 72, x + width, y + i * 72 + 58), "#e5ede8" if i < count else WHITE, GREEN if i < count else LINE)
        text(im, (x + 20, y + i * 72 + 8), f"{i+1}. " + (name if i < count else "尚未收到"), 31, GREEN if i < count else MUTED)


def output_count(scene, t):
    """A final state must not appear before the narrated response arrives."""
    layout = scene["story"]["layout"]
    if layout == "truncated":
        return 2 if active(scene, t, "partial") else 0
    if layout == "continue":
        return 5 if active(scene, t, "third") else 4 if active(scene, t, "second") else 2 if active(scene, t, "history") else 0
    return 4 if active(scene, t, "second") else 2 if active(scene, t, "first") else 0


def draw_truncated(im, scene, t, evidence):
    checklist(im, 220, 350, output_count(scene, t), 680)
    label(im, 1100, 350, "目标：5 条", "本次额度：2 条", BLUE, 590)
    if active(scene, t, "reason"):
        label(im, 1100, 535, "max_tokens", "本轮输出额度用完", ORANGE, 590)
    if active(scene, t, "question"):
        centered(im, 960, 755, "原样重发时，下一次输入里有这两条吗？", 32, BLUE, True)


def draw_continue(im, scene, t, evidence):
    label(im, 200, 325, "原样重发", "只有最初的要求", RED, 620)
    label(im, 1080, 325, "带历史继续", "前文 + 继续指令", GREEN, 620)
    if active(scene, t, "restart"):
        for i in range(3 if active(scene, t, "duplicate") else 1):
            text(im, (245, 490 + 75 * i), f"第 {i+1} 次：① ②", 37, RED, True)
    if active(scene, t, "duplicate"):
        text(im, (225, 747), "6 条内容 / 不重复 2 条", 31, RED, True)
    if active(scene, t, "history"):
        count = output_count(scene, t)
        for i in range(count):
            box(im, (1100 + i * 120, 585, 1200 + i * 120, 672), GREEN, GREEN)
            centered(im, 1150 + i * 120, 598, str(i + 1), 42, WHITE, True)
        step = 3 if count == 5 else 2
        text(im, (1110, 490), "第 3 次：前文 1—4 + 继续" if step == 3 else "第 2 次：前文 1—2 + 继续", 31, GREEN, True)
        if count >= 4:
            key = "third" if count == 5 else "second"
            parcel(im, (1150, 715), (1600, 715), progress(t, moment(scene, key), 1.6), "新收到：⑤" if count == 5 else "新收到：③ ④", GREEN)


def draw_output_limit(im, scene, t, evidence):
    checklist(im, 220, 350, output_count(scene, t), 700)
    count = output_count(scene, t) // 2
    label(im, 1120, 350, f"已请求 {count} / 2 次", "本组总次数上限", ORANGE, 570)
    if active(scene, t, "stop"):
        label(im, 1120, 535, "request_limit", "还有第 5 条未收到", RED, 570)
        centered(im, 960, 755, "接受 2 次，仍然没有完成全部清单", 34, RED, True)


def draw_protocol(im, scene, t, evidence):
    box(im, (180, 340, 1040, 725), INK, INK)
    text(im, (220, 375), "工具参数 / input", 33, "#a1c8d8", True)
    complete = active(scene, t, "reason") and not active(scene, t, "json")
    value = '{"sku":"book","quantity":2}' if complete else '{"sku":"book","quantity":'
    text(im, (220, 452), value, 34, WHITE, mono=True)
    if complete:
        text(im, (490, 515), "参数完整，也要查停止原因", 29, ORANGE, True)
    elif active(scene, t, "partial"):
        text(im, (770, 500), "还没写完", 31, ORANGE, True)
    for i, key in enumerate(("reason", "json")):
        if active(scene, t, key):
            row = evidence["protocol"][i]
            label(im, 1150, 340 + i * 185, "max_tokens" if i == 0 else "半截 JSON 字符串", row["error"] + " · 拒绝", RED, 590)
    if active(scene, t, "zero"):
        centered(im, 960, 755, "两组：工具执行 0 次 / 库存 5 本", 35, GREEN, True)
    text(im, (220, 630), "原书最小循环 · 未实现截断恢复", 31, "#a1c8d8")


def draw_replay(im, scene, t, evidence):
    first, second = evidence["replay"]
    count = second["executions"] if active(scene, t, "second") else first["executions"] if active(scene, t, "first") else 0
    remaining = second["inventory"] if count == 2 else first["inventory"] if count == 1 else 5
    for i in range(5):
        x = 215 + 175 * i
        reserved = i >= remaining
        key = "first" if i >= 3 else "second"
        offset = 55 * progress(t, moment(scene, key), 1.4) if reserved else 0
        box(im, (x, 410 + offset, x + 115, 585 + offset), GREEN if reserved else BLUE, GREEN if reserved else BLUE)
        text(im, (x + 18, 445 + offset), "书", 60, WHITE, True)
        if reserved:
            text(im, (x + 8, 650), "已预留", 28, GREEN)
    label(im, 1260, 350, f"库存：{remaining} 本", f"累计执行：{count} 次", ORANGE, 470)
    if active(scene, t, "restart"):
        label(im, 1260, 550, "重跑整个任务", "共用原来的库存", RED, 470)
    if active(scene, t, "scope"):
        centered(im, 960, 755, "原书例子未实现跨任务去重，也未实现回滚", 33, RED, True)


def draw_table(im, scene, t, evidence, reveal=False):
    xs = [180, 700, 1000, 1300, 1760]
    titles = ["场景", "请求次数", "接受次数", "最终状态"]
    names = ["原样重发", "整理后重发", "继续但限两次"]
    box(im, (180, 355, 1760, 692), WHITE, LINE)
    for i, title in enumerate(titles):
        centered(im, (xs[i] + xs[i + 1]) / 2, 375, title, 30, BLUE, True)
    for i, row in enumerate(evidence["answers"]):
        yy = 448 + i * 80
        visible = reveal and active(scene, t, row["scenario"])
        ImageDraw.Draw(im).line((180, yy - 14, 1760, yy - 14), LINE, 2)
        values = [names[i], str(row["requests"]), str(row["accepted"]), row["status"]]
        for j, value in enumerate(values):
            centered(im, (xs[j] + xs[j + 1]) / 2, yy, value if visible or j == 0 else "？", 32, INK, visible)
    centered(im, 960, 740, "读取每次请求快照，再看最终 status", 31, ORANGE, True)
    if not reveal and t >= scene["duration"]:
        pill(im, (760, 296), "可以暂停填表", BLUE)


def draw_recap(im, scene, t, evidence):
    for i, (key, title, note, color) in enumerate([
        ("location", "定位", "入口还是出口", BLUE), ("request", "查材料", "带了哪些内容", GREEN),
        ("execution", "查动作", "有没有做过了", ORANGE), ("budget", "有出口", "还有几次机会", RED),
    ]):
        x = 180 + i * 420
        if active(scene, t, key):
            label(im, x, 395, title, note, color, 330)
        if i < 3:
            arrow(im, (x + 345, 460), (x + 397, 460), LINE)
    if active(scene, t, "next"):
        label(im, 600, 620, "下一集 · 02D", "把继续和停止，变成可检查的测试", BLUE, 740)


def compose(scene, t, evidence):
    im = background(scene["id"], scene["title"]).copy()
    layout = scene["story"]["layout"]
    drawers = {"hook": draw_hook, "limits": draw_limits, "prediction": draw_prediction,
               "input_retry": draw_retry, "compact": draw_compact, "still_large": draw_still_large,
               "truncated": draw_truncated, "continue": draw_continue, "output_limit": draw_output_limit,
               "protocol": draw_protocol, "replay": draw_replay, "recap": draw_recap}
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
    text(im, (155, 1014), f"卷一 · 02C   {scene['id']:02d} / 14   离线教学实验 · 格数与额度为练习配置", 23, MUTED)
    return im
