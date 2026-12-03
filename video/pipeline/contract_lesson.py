"""03A tool-contract lesson with evidence-backed cards and narrated transitions."""

from functools import lru_cache
import json
from pathlib import Path

from PIL import Image, ImageDraw

from .chat_pilot import FPS, PAPER, INK, BLUE, ORANGE, GREEN, RED, MUTED, LINE, WHITE, text, finish, box, arrow
from .handdraw_overlay import partial_paths, stamp_pen, write_text
from .intro_lesson import attach, active, moment, label
from .lively_overlay import bulb
from .synthesize_narration import digest
from .visual_episode import centered, progress, parcel

ROOT = Path(__file__).resolve().parents[2]
LESSON = ROOT / "video/series/lessons/vol01-03a"


def specifications():
    return json.loads((LESSON / "storyboard.json").read_text(encoding="utf-8"))


def setup(output):
    voice = json.loads((output / "voice/recordings.json").read_text(encoding="utf-8"))
    prepared = json.loads((output / "narration/manifest.json").read_text(encoding="utf-8"))
    spec = specifications()
    if digest(LESSON / "script.md") != prepared["source_sha256"]:
        raise ValueError("Script changed after preparation")
    if digest(output / "narration/manifest.json") != voice["source_manifest_sha256"]:
        raise ValueError("Narration manifest changed after recording")
    if [s["id"] for s in voice["scenes"]] != list(range(1, 15)):
        raise ValueError("All 14 recorded scenes required")
    frame, scenes = 0, []
    for record, draft, story in zip(voice["scenes"], prepared["scenes"], spec["scenes"], strict=True):
        if digest(output / "voice" / record["audio_file"]) != record["audio_sha256"]:
            raise ValueError("Recording changed")
        if record["identity"]["text_sha256"] != draft["text_sha256"] or digest(output / "narration" / draft["text_file"]) != draft["text_sha256"]:
            raise ValueError("Prepared speech changed")
        scene = attach(record, story)
        scene["title"] = scene["title"].strip()
        scene["start_frame"] = frame
        scene["reaction_beats"] = [(0, "咱们一起看", "look"), (scene["beats"][-1]["start"], "你先试试" if story["layout"] in {"prediction", "exercise"} else "找到依据了", "smile")]
        frame += scene["frames"]
        scenes.append(scene)
    return {"lesson": spec["id"], "title": spec["title"], "scenes": scenes, "frames": frame,
            "fps": FPS, "duration": frame / FPS,
            "evidence": json.loads((output / "experiment.json").read_text(encoding="utf-8"))}


@lru_cache(maxsize=20)
def background(number, title):
    im = Image.new("RGB", (1920, 1080), PAPER)
    text(im, (145, 57), "小电讲电路", 29, BLUE, True)
    text(im, (1300, 64), "卷一 · 03A · 工具契约", 26, MUTED)
    text(im, (150, 134), title, 54, INK, True)
    text(im, (155, 225), "一张调用单，逐步查到执行入口", 25, MUTED)
    ImageDraw.Draw(im).line((155, 281, 1765, 281), fill=LINE, width=2)
    return im


def panel(im, x, y, title, lines, color=BLUE, width=700):
    box(im, (x, y, x + width, y + 74 + len(lines) * 52), WHITE, color, width=3)
    text(im, (x + 25, y + 18), title, 34, color, True)
    for i, line in enumerate(lines):
        text(im, (x + 25, y + 72 + i * 52), line, 31, INK)


def counts(im, row, x=230, y=735):
    text(im, (x, y), f"执行：{row['executions']} 次   /   库存：{row['inventory']} 本", 34, GREEN, True)


def route(im, scene, t, steps):
    for i, (key, title, note) in enumerate(steps):
        x = 180 + i * 325
        enabled = active(scene, t, key)
        label(im, x, 380, title, note if enabled else "待检查", GREEN if enabled else MUTED, 280)
        if i:
            arrow(im, (x - 40, 445), (x - 10, 445), GREEN if enabled else LINE)
            age = t - moment(scene, key)
            if 0 <= age <= 1.5:
                parcel(im, (x - 115, 570), (x + 100, 570), progress(age, 0, 1.5), "调用单", BLUE)


def draw(im, scene, t, e):
    n = scene["id"]
    def yes(key):
        return active(scene, t, key)

    rows = e["examples"]
    if n == 1:
        panel(im, 190, 350, "帮我预留两本电路入门", ["书目：circuits", "数量：2"], width=650)
        if yes("card"):
            panel(im, 1030, 350, "交给程序的调用单", ["name: reserve_books", 'book_id: "circuits"', 'quantity: "2"' if yes("string") else "quantity: 2"], ORANGE, 700)
        if yes("gates"):
            label(im, 550, 650, "先检查，再安排", "名称 → 参数 → 权限 → 执行", BLUE, 820)
    elif n == 2:
        route(im, scene, t, [("name", "名称", "找到入口"), ("schema", "输入", "检查调用单"), ("policy", "权限", "这次允许吗"), ("execute", "执行", "实际动作"), ("display", "展示", "说明结果")])
        if yes("display"):
            centered(im, 960, 680, "本集重点：名称与输入，连到实际结果", 38, BLUE)
    elif n == 3:
        panel(im, 190, 350, "登记表", ["主名称：reserve_books", "旧别名：reserve" if yes("alias") else "旧别名：稍后登记"], width=700)
        if yes("alias"):
            label(im, 1080, 350, "同一个执行入口", e["tool"]["name"], GREEN, 620)
            arrow(im, (910, 450), (1050, 420), GREEN)
        if yes("unknown"):
            label(im, 1080, 545, "reserve_book", "未登记 → 查找失败", RED, 620)
        if yes("collision"):
            centered(im, 960, 745, "重名登记：整次拒绝，原登记保持完整", 35, RED)
    elif n == 4:
        panel(im, 190, 330, "输入模式 · 本课规则", ['book_id: string，非空', "quantity: integer，1..3", "required: 两个字段", "additionalProperties: false"], width=890)
        if yes("required"):
            label(im, 1170, 350, "必填", "book_id + quantity", BLUE, 550)
        if yes("range"):
            label(im, 1170, 520, "本课数量范围", "1 ≤ quantity ≤ 3", GREEN, 550)
        if yes("extra"):
            centered(im, 960, 735, "多余字段会报错；这一行为写在规则里", 34, ORANGE)
    elif n in (5, 6):
        for i, (key, value, sub) in enumerate([("number", "2", "数字"), ("string", '"2"', "文字"), ("boolean", "true", "布尔值")]):
            x = 210 + i * 570
            shown = yes(key) if n == 5 else True
            if shown:
                label(im, x, 370, value, sub, BLUE, 440)
            if n == 6 and (yes("number") if i == 0 else yes("rejected")):
                code = "参数通过" if i == 0 else "参数拒绝"
                centered(im, x + 220, 540, code, 38, GREEN if i == 0 else RED, True)
        if n == 5 and yes("question"):
            centered(im, 960, 700, "哪些通过参数检查？先写下你的选择", 36, ORANGE)
        if n == 6 and yes("decimal"):
            label(im, 410, 650, "整数值规则", "2.0 可通过；2.5 不通过；不自动转换文字", BLUE, 1100)
    elif n == 7:
        for i, (key, title, note) in enumerate([("missing", "漏掉 quantity", "必填项缺失"), ("extra", "多填 urgent", "额外字段"), ("bounds", "quantity: 0 / 4", "超出 1..3")]):
            if yes(key):
                label(im, 210 + 570 * i, 380, title, note, RED, 440)
        if yes("counts"):
            centered(im, 960, 660, "四组：执行 0 次 / 库存 5 本", 42, GREEN, True)
    elif n == 8:
        if yes("input"):
            panel(im, 190, 350, "输入结构没问题", ['book_id: "missing"', "quantity: 2"], width=710)
        if yes("schema"):
            label(im, 1060, 350, "结构检查通过", "文字非空，数量在范围内", GREEN, 650)
        if yes("business"):
            label(im, 1060, 545, "书目检查拒绝", "missing 不在本课书目表", RED, 650)
        if yes("counts"):
            counts(im, rows["unknown_book"])
    elif n == 9:
        if yes("valid"):
            centered(im, 960, 335, "相同输入：circuits / quantity: 2", 38, BLUE, True)
        if yes("deny"):
            panel(im, 190, 430, "权限拒绝", ["已通过参数与书目检查", rows["denied"]["display"]], RED, 710)
        if yes("counts"):
            counts(im, rows["denied"], x=230, y=690)
        if yes("allow"):
            panel(im, 1040, 430, "权限允许的独立对照", ["进入执行函数", rows["normal"]["display"]], GREEN, 710)
            counts(im, rows["normal"], x=1070, y=690)
    elif n == 10:
        if yes("validated"):
            label(im, 190, 350, "校验后的快照", "quantity: 2", BLUE, 680)
        if yes("mutated"):
            label(im, 1050, 350, "原始单据后来被改", "quantity: 3", ORANGE, 680)
        if yes("executed"):
            for i, (title, key) in enumerate([("校验值", "validated_input"), ("权限值", "permission_input"), ("执行值", "executed_input")]):
                label(im, 210 + i * 570, 575, title, f"quantity: {e['snapshot'][key]['quantity']}", GREEN, 440)
        if yes("compare"):
            centered(im, 960, 755, "参数对象不可变；后续不重读原始单据", 33, BLUE)
    elif n == 11:
        if yes("input"):
            label(im, 190, 350, "库存只有 1 本", "请求预留 2 本", ORANGE, 690)
        if yes("entered"):
            label(im, 1040, 350, "执行函数已进入", f"执行：{rows['insufficient']['executions']} 次", BLUE, 690)
        if yes("failed"):
            panel(im, 190, 535, "结构化结果", ["ok: false", "reserved: 0 / remaining: 1"], RED, 690)
        if yes("display"):
            panel(im, 1040, 535, "给人看的说明", [rows["insufficient"]["display"], "正常对照：5 → 3" if yes("normal") else "进入执行 ≠ 业务成功"], RED, 690)
    elif n in (12, 13):
        xs = [180, 350, 810, 1080, 1340, 1760]
        headers = ["案例", "停点", "执行次数", "剩余库存", "判断"]
        box(im, (180, 335, 1760, 710), WHITE, LINE)
        for i, title in enumerate(headers):
            centered(im, (xs[i] + xs[i+1]) / 2, 350, title, 29, BLUE, True)
        for i, row in enumerate(e["answers"]):
            reveal = n == 13 and yes(row["case"])
            y = 430 + i * 67
            ImageDraw.Draw(im).line((180, y - 14, 1760, y - 14), LINE, 2)
            values = [row["case"], row["stage"], str(row["executions"]), str(row["inventory"]), row["label"]]
            for j, value in enumerate(values):
                centered(im, (xs[j] + xs[j+1]) / 2, y, value if reveal or j == 0 else "？", 29, INK, reveal)
        if n == 12:
            text(im, (210, 745), "python exercise.py --case A", 30, BLUE, mono=True)
            text(im, (1110, 745), "依次换成 B / C / D", 30, ORANGE)
        elif yes("test"):
            tested = e["test_run"]
            text(im, (210, 745), "python exercise.py --test", 30, BLUE, mono=True)
            text(im, (1110, 745), f"Ran {tested['count']} tests / OK", 30, GREEN, mono=True)
    elif n == 14:
        for i, (key, title, note) in enumerate([("name", "名称与输入", "找到入口，核对调用单"), ("policy", "授权与执行", "允许不代表一定做成"), ("display", "结果与展示", "把成功与失败说明白")]):
            if yes(key):
                label(im, 210 + i * 570, 380, title, note, BLUE, 440)
        if yes("next"):
            label(im, 450, 635, "下一单元 · 03B", "登记了、提供了、能执行：分别查什么", GREEN, 1020)


def compose(scene, t, evidence):
    im = background(scene["id"], scene["title"]).copy()
    draw(im, scene, t, evidence)
    if .2 <= t < 1.9:
        paths, tip = partial_paths([[(160, 300), (305, 297), (470, 301), (645, 298)]], progress(t, .2, 1.5))
        for path in paths:
            ImageDraw.Draw(im).line(path, fill=BLUE, width=4)
        if tip:
            stamp_pen(im, tip)
    if t >= scene["writing_start"]:
        p = progress(t, scene["writing_start"], 3.2)
        tip = write_text(im, scene["story"]["takeaway"], (400, 818), 42, BLUE, p)
        if tip and 0 < p < 1:
            stamp_pen(im, tip, angle=90)
    bulb(im, scene, t)
    finish(im, scene, t)
    ImageDraw.Draw(im).rectangle((145, 1005, 1800, 1058), fill=PAPER)
    text(im, (155, 1014), f"卷一 · 03A   {scene['id']:02d} / 14   离线教学实现 · 无真实模型调用", 23, MUTED)
    return im
