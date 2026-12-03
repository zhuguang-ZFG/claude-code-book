"""Narration-synchronized lesson 02A; examples are backed by executed book code."""

from functools import lru_cache
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw

from .chat_pilot import (
    FPS, PAPER, INK, BLUE, ORANGE, GREEN, RED, MUTED, LINE, WHITE,
    anchor, arrow, box, finish, text,
)
from .handdraw_overlay import partial_paths, stamp_pen, write_text
from .lively_overlay import bulb
from .synthesize_narration import digest
from .visual_episode import centered, file_icon, parcel, pill, progress, smooth

ROOT = Path(__file__).resolve().parents[2]
LESSON = ROOT / "video/series/lessons/vol01-02a"


def specifications():
    return json.loads((LESSON / "storyboard.json").read_text(encoding="utf-8"))


def attach(record, spec):
    result = dict(record)
    result["story"] = spec
    positions = [record["text"].index(beat[0]) for beat in spec["beats"]]
    if positions != sorted(set(positions)):
        raise ValueError(f"Out-of-order storyboard anchors: scene {record['id']}")
    result["beats"] = [{"phrase": phrase, "key": key, "label": label,
                         "start": anchor(record, phrase)} for phrase, key, label in spec["beats"]]
    result["writing_start"] = anchor(record, spec["writing"])
    result["frames"] = math.ceil((record["duration"] + spec["hold_seconds"]) * FPS)
    result["episode_total"] = 14
    result["reaction_beats"] = [(0, "咱们一起看", "look")]
    last = result["beats"][-1]["start"]
    label = "先想一想" if spec["layout"] == "prediction" else "你来试试" if spec["layout"] == "exercise" else "找到依据了"
    result["reaction_beats"].append((last, label, "question" if spec["layout"] == "prediction" else "smile"))
    return result


def setup(output):
    data = json.loads((output / "voice/recordings.json").read_text(encoding="utf-8"))
    spec = specifications()
    prepared = json.loads((output / "narration/manifest.json").read_text(encoding="utf-8"))
    if digest(LESSON / "script.md") != prepared["source_sha256"]:
        raise ValueError("Script changed after narration preparation")
    if digest(output / "narration/manifest.json") != data["source_manifest_sha256"]:
        raise ValueError("Narration bundle changed after synthesis")
    if [s["id"] for s in data["scenes"]] != list(range(1, 15)):
        raise ValueError("Expected all 14 recorded scenes")
    frame, scenes = 0, []
    for record, story, draft in zip(data["scenes"], spec["scenes"], prepared["scenes"], strict=True):
        if digest(output / "voice" / record["audio_file"]) != record["audio_sha256"]:
            raise ValueError("Recording digest mismatch")
        if record["identity"]["text_sha256"] != draft["text_sha256"]:
            raise ValueError("Recorded text differs from the prepared lesson")
        if digest(output / "narration" / draft["text_file"]) != draft["text_sha256"]:
            raise ValueError("Prepared scene text changed")
        scene = attach(record, story)
        scene["start_frame"] = frame
        frame += scene["frames"]
        scenes.append(scene)
    evidence = json.loads((output / "experiment.json").read_text(encoding="utf-8"))
    return {"lesson": spec["id"], "title": spec["title"], "scenes": scenes, "frames": frame,
            "fps": FPS, "evidence": evidence, "duration": frame / FPS}


def active(scene, t, key):
    return t >= next(b["start"] for b in scene["beats"] if b["key"] == key)


def moment(scene, key):
    return next(b["start"] for b in scene["beats"] if b["key"] == key)


def causal_state(scene, t):
    """Separate visible state changes so motion cannot imply a premature result."""
    mode = scene["story"].get("scenario")
    if mode == "allow":
        return {"executed": active(scene, t, "execute"), "result": active(scene, t, "result"), "recorded": active(scene, t, "history"),
                "sent": active(scene, t, "send"), "denied": False}
    if mode == "limit":
        return {"executed": active(scene, t, "execute"), "result": t >= moment(scene, "execute") + 1.6, "recorded": active(scene, t, "history"),
                "sent": False, "denied": False}
    if mode == "deny":
        return {"executed": False, "result": active(scene, t, "deny"), "recorded": active(scene, t, "history"),
                "sent": active(scene, t, "send"), "denied": active(scene, t, "deny")}
    raise ValueError("Not an inventory scene")


@lru_cache(maxsize=20)
def background(number, title):
    im = Image.new("RGB", (1920, 1080), PAPER)
    d = ImageDraw.Draw(im)
    for x in range(60, 1850, 45):
        for y in range(300, 790, 45):
            d.point((x, y), fill="#ddd6c8")
    text(im, (145, 57), "小电讲电路", 29, BLUE, True)
    text(im, (1280, 64), "卷一 · 02A · 工具与模型的接力", 26, MUTED)
    text(im, (150, 134), title, 54, INK, True)
    text(im, (155, 225), "跟着例子理解 · 术语慢慢来", 25, MUTED)
    d.line((155, 281, 1765, 281), fill=LINE, width=2)
    return im


def label(im, x, y, title, note, color=BLUE, width=330):
    box(im, (x, y, x + width, y + 132), WHITE, color, width=3)
    centered(im, x + width / 2, y + 21, title, 35, color, True)
    centered(im, x + width / 2, y + 79, note, 26, INK)


def book(im, x, y, color=BLUE):
    d = ImageDraw.Draw(im)
    box(im, (x, y, x + 61, y + 101), color, color, radius=6)
    d.line((x + 12, y + 9, x + 12, y + 92), WHITE, 2)
    d.line((x + 23, y + 26, x + 49, y + 26), WHITE, 3)
    d.line((x + 23, y + 39, x + 45, y + 39), WHITE, 3)


def bookshelf(im, p=0, initial=5, reserved=2):
    """Five original book shapes; the final two move only after execution."""
    ImageDraw.Draw(im).line((185, 598, 675, 598), LINE, 8)
    ImageDraw.Draw(im).line((835, 598, 1110, 598), LINE, 8)
    for i in range(initial):
        x = 218 + i * 86
        if i >= initial - reserved:
            destination = 868 + (i - (initial - reserved)) * 86
            x += (destination - x) * smooth(p)
        y = 483 - 55 * math.sin(p * math.pi) if i >= initial - reserved else 483
        book(im, x, y, BLUE if i < initial - reserved else GREEN)
    centered(im, 430, 635, "可用库存", 29, BLUE, True)
    centered(im, 972, 635, "已预留", 29, GREEN, True)


def draw_hook(im, scene, t, evidence):
    box(im, (180, 355, 870, 723), INK, INK)
    box(im, (201, 379, 849, 689), WHITE, WHITE)
    text(im, (230, 407), "今晚几点开会？", 41, INK, True)
    text(im, (230, 480), "读取会议记录……", 31, MUTED)
    if active(scene, t, "display"):
        pill(im, (235, 563), "读取完成", GREEN)
    file_icon(im, 1100, 396, t, closed=active(scene, t, "display"))
    label(im, 1370, 430, "模型", "收到内容了吗？", BLUE, 350)
    arrow(im, (1285, 492), (1340, 492))
    if active(scene, t, "gap"):
        centered(im, 1310, 579, "？", 69, ORANGE, True)
    if active(scene, t, "route"):
        centered(im, 960, 756, "认清角色 → 跑一次实验 → 学会检查", 33, BLUE, True)


def draw_roles(im, scene, t, evidence):
    positions = [("model", 210, 340, "模型", "根据收到的材料判断", BLUE),
                 ("tool", 1320, 340, "工具", "执行具体操作", GREEN),
                 ("ui", 1320, 620, "界面", "给人看进度", MUTED),
                 ("runtime", 745, 470, "运行时", "检查、安排、交接", ORANGE)]
    for key, x, y, name, note, color in positions:
        if active(scene, t, key):
            label(im, x, y, name, note, color)
    if active(scene, t, "runtime"):
        arrow(im, (565, 410), (730, 510), BLUE)
        arrow(im, (1090, 510), (1295, 410), GREEN)
        arrow(im, (1090, 564), (1295, 670), MUTED)
        parcel(im, (575, 420), (708, 500), progress(t, moment(scene, "runtime"), 2), "调用请求", BLUE)


def draw_file_route(im, scene, t, evidence):
    for x, title, note, color in [(180, "模型", "提出请求", BLUE), (785, "运行时", "检查与交接", ORANGE),
                                 (1390, "工具", "打开文件", GREEN)]:
        label(im, x, 333, title, note, color)
    arrow(im, (540, 398), (755, 398), BLUE)
    arrow(im, (1140, 398), (1360, 398), GREEN)
    if active(scene, t, "request"):
        parcel(im, (555, 398), (730, 398), progress(t, moment(scene, "request"), 2), "读记录", BLUE)
    if active(scene, t, "check"):
        pill(im, (810, 494), "检查参数、权限", ORANGE)
    if active(scene, t, "read"):
        file_icon(im, 1435, 514, t, closed=True, scale=.6)
        text(im, (1390, 656), "今晚八点开会", 30, GREEN, True)
    if active(scene, t, "history"):
        label(im, 740, 589, "对话历史", "追加：今晚八点开会", ORANGE, 400)
    if active(scene, t, "send"):
        arrow(im, (700, 660), (495, 660), BLUE)
        parcel(im, (683, 660), (510, 660), progress(t, moment(scene, "send"), 1.6), "下一次请求", BLUE)
        label(im, 180, 589, "模型收到", "会议时间：晚上八点", BLUE)


def draw_checkpoints(im, scene, t, evidence):
    for i, (key, title, note, color) in enumerate([
            ("result", "① 产生结果", "工具拿到内容", GREEN), ("history", "② 追加历史", "运行时保存消息", ORANGE),
            ("request", "③ 发出请求", "模型输入带上结果", BLUE)]):
        x = 180 + i * 610
        if active(scene, t, key):
            label(im, x, 403, title, note, color, 330)
            ImageDraw.Draw(im).ellipse((x + 140, 574, x + 190, 624), fill=color)
        if i < 2:
            arrow(im, (x + 370, 470), (x + 560, 470), LINE)
    if active(scene, t, "memory"):
        box(im, (350, 687, 1570, 761), "#efe2ca", ORANGE)
        centered(im, 960, 700, "本实验只有内存历史；未实现断电、重启后的恢复", 30, ORANGE, True)


def draw_prediction(im, scene, t, evidence):
    if active(scene, t, "stock"):
        bookshelf(im)
    if active(scene, t, "budget"):
        pill(im, (1230, 356), "模型请求：最多 1 次", ORANGE)
    if active(scene, t, "question"):
        label(im, 1230, 444, "A · 还剩 5 本", "没再请求，就没执行？", BLUE, 470)
        label(im, 1230, 608, "B · 已剩 3 本", "执行了，但没交回去？", GREEN, 470)
    if t >= scene["duration"]:
        centered(im, 650, 748, "留几秒想一想，也可以暂停", 30, MUTED)


def draw_terminal(im, scene, t, evidence):
    box(im, (170, 324, 1760, 770), INK, INK)
    text(im, (205, 343), "随书程序 · 实际运行输出", 29, "#a1c8d8", True)
    if active(scene, t, "command"):
        text(im, (207, 408), "python examples/harness/tool_roundtrip.py", 35, WHITE, mono=True)
    if active(scene, t, "output"):
        for i, line in enumerate(evidence["stdout"].strip().splitlines()):
            text(im, (207, 478 + i * 49), line, 25, "#b8d7c5" if i == 0 else "#e8e5dc", mono=True)
    elif active(scene, t, "scope"):
        text(im, (210, 535), "预设模型回答；只改内存；不连接真实服务", 34, "#e7b87f")


def evidence_row(evidence, name):
    return next(row for row in evidence["records"] if row["scenario"] == name)


def draw_metrics(im, scene, t, evidence):
    row = evidence_row(evidence, "allow")
    data = [("requests", "模型请求", len(row["requests"]), BLUE),
            ("executions", "工具执行", len(row["executions"]), GREEN),
            ("quantity", "预留记录", len(row["reservations"]), ORANGE)]
    for i, (key, title, count, color) in enumerate(data):
        if active(scene, t, key):
            x = 215 + 565 * i
            label(im, x, 360, title, f"{count} 次" if i != 2 else f"{count} 条", color, 350)
    if active(scene, t, "quantity"):
        pill(im, (1150, 562), f"每条记录中的数量：{row['reservations'][0]['quantity']} 本", ORANGE)
        centered(im, 960, 679, "成功预留一条记录，库存从 5 本减少为 3 本", 33, INK, True)
    if active(scene, t, "inspect"):
        centered(im, 960, 747, "下一步：打开第二次请求，查内容", 31, BLUE, True)


def draw_inventory(im, scene, t, evidence):
    name = scene["story"]["scenario"]
    row, s = evidence_row(evidence, name), causal_state(scene, t)
    if name == "deny":
        p = 0
    else:
        p = progress(t, moment(scene, "execute"), 1.6)
    bookshelf(im, p=p)
    left = row["inventory"]["book"] if p >= 1 else 5
    pill(im, (225, 350), f"可用库存：{left} 本", BLUE)
    request_count = len(row["requests"]) if s["sent"] else 1
    pill(im, (830, 350), f"模型请求：{request_count} / {row['request_budget']}", ORANGE)
    label(im, 1290, 353, "对话历史", "已追加结果" if s["recorded"] else "等待工具结果", ORANGE, 445)
    label(im, 1290, 545, "下一次模型请求", "包含拒绝结果" if s["sent"] and s["denied"] else (
        "包含成功结果" if s["sent"] else "未发送"), BLUE, 445)
    if s["result"]:
        pill(im, (700, 711), "拒绝结果" if s["denied"] else "预留 2，剩余 3", RED if s["denied"] else GREEN)
    if s["recorded"]:
        arrow(im, (1135, 510), (1250, 453), ORANGE)
    if s["sent"]:
        arrow(im, (1513, 500), (1513, 526), BLUE)
    if s["denied"]:
        pill(im, (215, 711), "工具执行：0 次", RED)
    elif name == "limit" and active(scene, t, "blocked"):
        pill(im, (205, 711), "请求次数用完", RED)
    elif s["executed"]:
        pill(im, (215, 711), "工具执行：1 次", GREEN)
    if name == "deny" and active(scene, t, "end"):
        centered(im, 1530, 726, "正常结束 ≠ 预留成功", 29, RED, True)
    elif name == "limit" and active(scene, t, "no_rollback"):
        centered(im, 1505, 726, "没有自动撤销", 29, RED, True)


def draw_messages(im, scene, t, evidence):
    request = evidence_row(evidence, "allow")["requests"][1]
    call, result = request[-2]["content"][0], request[-1]["content"][0]
    box(im, (180, 347, 890, 709), INK, INK)
    box(im, (1030, 347, 1740, 709), WHITE, LINE)
    if active(scene, t, "call"):
        text(im, (215, 373), "助手消息 / assistant", 32, "#9fc7db", True)
        for i, value in enumerate(["type: tool_use", "id: " + call["id"], "name: " + call["name"], "quantity: 2"]):
            text(im, (215, 443 + i * 55), value, 30, WHITE, mono=True)
    if active(scene, t, "result"):
        text(im, (1065, 373), "用户消息 / user", 32, ORANGE, True)
        for i, value in enumerate(["type: tool_result", "tool_use_id: " + result["tool_use_id"],
                                   "is_error: false", "reserved: 2, remaining: 3"]):
            text(im, (1065, 443 + i * 55), value, 29, INK, mono=True)
    if active(scene, t, "match"):
        ImageDraw.Draw(im).rounded_rectangle((200, 493, 850, 544), 9, outline=ORANGE, width=4)
        ImageDraw.Draw(im).rounded_rectangle((1052, 493, 1716, 544), 9, outline=ORANGE, width=4)
        arrow(im, (905, 517), (1010, 517), ORANGE)
    if active(scene, t, "role"):
        centered(im, 960, 752, "这里的 user 是协议角色标签，不表示这段是手工输入", 29, MUTED)


def draw_table(im, scene, t, evidence, reveal=False):
    xs = [180, 510, 770, 1040, 1360, 1760]
    d = ImageDraw.Draw(im)
    headers = ["场景", "库存 / 本", "执行 / 次", "结果在历史", "进入后续请求"]
    box(im, (180, 354, 1760, 688), WHITE, LINE, radius=10)
    for i, title in enumerate(headers):
        centered(im, (xs[i] + xs[i + 1]) / 2, 370, title, 28, BLUE, True)
    for i, row in enumerate(evidence["answers"]):
        yy = 435 + 81 * i
        visible = reveal and active(scene, t, row["scenario"])
        d.line((180, yy - 12, 1760, yy - 12), LINE, 2)
        values = [row["scenario"], str(row["remaining"]), str(row["executions"]),
                  "有" if row["result_in_history"] else "无", "有" if row["result_in_later_request"] else "无"]
        for j, value in enumerate(values):
            centered(im, (xs[j] + xs[j + 1]) / 2, yy, value if j == 0 or visible else "？", 33,
                     RED if visible and j == 4 and value == "无" else INK, visible)
    if not reveal:
        centered(im, 960, 726, "先填表：状态 → 历史 → 当时发送的请求快照", 31, BLUE, True)
        if t >= scene["duration"]:
            pill(im, (730, 294), "可以暂停，慢慢查", ORANGE)


def draw_recap(im, scene, t, evidence):
    for x, title, note, color in [(200, "查动作", "实际改了什么？", GREEN),
                                 (790, "查历史", "结果记下了吗？", ORANGE),
                                 (1380, "查请求", "真的交出去了吗？", BLUE)]:
        label(im, x, 390, title, note, color)
    arrow(im, (563, 457), (754, 457), ORANGE)
    arrow(im, (1153, 457), (1344, 457), BLUE)
    if active(scene, t, "next"):
        box(im, (405, 637, 1515, 758), "#e4ebe8", GREEN)
        centered(im, 960, 653, "下一集 · 02B", 28, GREEN, True)
        centered(im, 960, 699, "进度怎样送出来，停止怎样传下去", 34, INK, True)


def compose(scene, t, evidence):
    im = background(scene["id"], scene["title"]).copy()
    layout = scene["story"]["layout"]
    drawers = {"hook": draw_hook, "roles": draw_roles, "file_route": draw_file_route,
               "checkpoints": draw_checkpoints, "prediction": draw_prediction, "terminal": draw_terminal,
               "metrics": draw_metrics, "inventory_route": draw_inventory, "messages": draw_messages,
               "recap": draw_recap}
    if layout in ("exercise", "answers"):
        draw_table(im, scene, t, evidence, reveal=layout == "answers")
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
    context = "离线教学实验 · 记录来自实际运行" if scene["id"] >= 6 else "流程示意 · 非产品录屏"
    text(im, (155, 1014), f"卷一 · 02A   {scene['id']:02d} / 14   {context}", 23, MUTED)
    return im
