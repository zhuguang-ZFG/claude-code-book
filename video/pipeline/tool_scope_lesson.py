"""03B tool-contract lesson with evidence-backed cards and narrated transitions."""

from functools import lru_cache
import json
from pathlib import Path

from PIL import Image, ImageDraw

from .chat_pilot import FPS, PAPER, INK, BLUE, ORANGE, GREEN, RED, MUTED, LINE, WHITE, text, arrow
from .intro_lesson import attach, active, label
from .synthesize_narration import digest
from .visual_episode import centered
from .contract_lesson import panel

ROOT = Path(__file__).resolve().parents[2]
LESSON = ROOT / "video/series/lessons/vol01-03b"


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
    text(im, (1300, 64), "卷一 · 03B · 工具清单", 26, MUTED)
    text(im, (150, 134), title, 54, INK, True)
    text(im, (155, 225), "沿着工具卡片，找到这次调用的停点", 25, MUTED)
    ImageDraw.Draw(im).line((155, 281, 1765, 281), fill=LINE, width=2)
    return im


def draw(im, scene, t, evidence):
    """Render the discrete lesson state; pen tracing reveals each new state."""
    n = scene["id"]
    rows = evidence["rows"]

    def yes(key):
        return active(scene, t, key)

    def card(x, y, title, note, color=BLUE, width=450):
        label(im, x, y, title, note, color, width)

    def note(value, color=BLUE):
        centered(im, 960, 748, value, 32, color, True)

    def lanes(catalog=False, offered=False, permission=False):
        if catalog:
            panel(im, 180, 350, "程序目录", ["stock  查库存", "reserve  做预留"], BLUE, 450)
        if offered:
            card(735, 350, "本轮请求", "提供哪些工具定义", BLUE)
            arrow(im, (650, 425), (705, 425), BLUE)
        if permission:
            card(1290, 350, "执行入口", "参数 → 权限 → 动作", ORANGE)
            arrow(im, (1200, 425), (1260, 425), ORANGE)

    if n in (1, 2, 14):
        if n == 1 and not yes("recap"):
            card(445, 620, "帮我预留两本书", "助手回答：这次不能预留", ORANGE, 1030)
        lanes(yes("catalog"), yes("offered"), yes("permission"))
        last = {1: "recap", 2: "records", 14: "next"}[n]
        if yes(last):
            card(445, 620, "03C · 按需要发现工具" if n == 14 else "同一张卡，查三处记录",
                 "下一单元：找到工具，再看参数说明" if n == 14 else "目录 / 本轮请求 / 调用结果与账本", GREEN, 1030)
    elif n == 3:
        if yes("catalog"):
            panel(im, 190, 350, "目录登记", ["stock  查库存", "reserve  做预留"], BLUE, 650)
        if yes("offered"):
            panel(im, 1080, 350, "这一轮请求", ["tools: [stock]", "reserve 留在目录里"], ORANGE, 650)
            arrow(im, (875, 415), (1040, 415), BLUE)
        if yes("counts"):
            card(190, 610, "目录：2 个", "登记了哪些能力", BLUE, 650)
            card(1080, 610, "本轮：1 个", "本次实际提供的定义", ORANGE, 650)
        if yes("copy"):
            note("请求中的定义是独立副本", GREEN)
    elif n == 4:
        if yes("offered"):
            card(180, 355, "本轮请求", "tools: [stock]", BLUE)
        if yes("call"):
            card(735, 355, "交来一张预留单", "reserve / quantity: 2", ORANGE)
        if yes("policy"):
            card(1290, 355, "权限开关", "allow", GREEN)
        if yes("question"):
            card(400, 600, "库存 5 → ？", "能到权限这一步吗？", ORANGE, 1120)
    elif n == 5:
        if yes("counts"):
            card(190, 350, "执行：0 次", "库存仍为 5 本", GREEN, 650)
        if yes("result"):
            card(1080, 350, "本轮范围检查", rows["hidden"]["result"]["code"], RED, 650)
        if yes("policy"):
            card(190, 555, "权限函数：0 次", "允许开关还没被读取", MUTED, 650)
        if yes("guard"):
            card(1080, 555, "执行入口主动检查", "未提供 reserve → 拦住", RED, 650)
            note("隐藏定义以外，还要有执行检查", RED)
    elif n == 6:
        if yes("offered"):
            card(180, 355, "本轮提供", "reserve", BLUE)
        if yes("valid"):
            card(735, 355, "参数合格", "book / quantity: 2", GREEN)
        if yes("deny"):
            card(1290, 355, "权限拒绝", "permission_denied", RED)
        if yes("counts"):
            card(430, 615, "执行 0 次 / 库存 5 本", "提供了工具，动作仍未获准", RED, 1060)
    elif n == 7:
        if yes("ask"):
            card(180, 355, "权限：ask", "还需要确认", ORANGE, 690)
        if yes("result"):
            card(1050, 355, "返回结果", "permission_required", ORANGE, 690)
        if yes("counts"):
            card(180, 585, "执行 0 次", "库存 5 / 预留记录 0", MUTED, 690)
        if yes("scope"):
            card(1050, 585, "本实验到这里返回", "没有弹窗或审批恢复", MUTED, 690)
    elif n == 8:
        if yes("allow"):
            card(180, 350, "权限允许", "allow / quantity: 2", GREEN)
        if yes("execute"):
            card(735, 350, "进入执行", "执行次数：1", BLUE)
        if yes("move"):
            card(1290, 350, "预留两本", "可用区 → 预留区", GREEN)
            for i in range(5):
                x = 430 + i * 75 if i < 3 else 1235 + (i - 3) * 75
                ImageDraw.Draw(im).rounded_rectangle((x, 580, x + 48, 665), radius=6, fill=WHITE, outline=BLUE, width=3)
                ImageDraw.Draw(im).line((x + 10, 585, x + 10, 658), fill=BLUE, width=2)
            text(im, (385, 690), "可用区：3 本", 31, BLUE)
            text(im, (1175, 690), "预留区：2 本", 31, GREEN)
        if yes("result"):
            note("结果、执行记录和账本相互对应", GREEN)
    elif n == 9:
        if yes("input"):
            card(180, 350, "请求：6 本", "可用库存：5 本", ORANGE)
        if yes("execute"):
            card(735, 350, "进入执行", "权限允许 / 执行 1 次", BLUE)
        if yes("failed"):
            card(1290, 350, "库存不足", "tool_error", RED)
        if yes("ledger"):
            card(430, 610, "库存 5 本 / 预留记录 0 条", "这次进入了执行，但没有预留成功", RED, 1060)
    elif n == 10:
        if yes("counts"):
            text(im, (190, 330), "五组都登记 2 个工具，本轮都只提供 1 个", 34, BLUE, True)
        definitions = [("hidden", "hidden", "未提供", "stock"), ("ask", "denied", "需要确认", "reserve"),
                       ("deny", "denied", "权限拒绝", "reserve"), ("allow", "executed", "成功预留", "reserve"),
                       ("unavailable", "executed", "库存不足", "reserve")]
        for i, (name, key, title, offered) in enumerate(definitions):
            if yes(key):
                row = rows[name]
                y = 405 + 70 * i
                color = GREEN if name == "allow" else ORANGE if name == "ask" else RED
                text(im, (210, y), title, 31, color, True)
                text(im, (550, y), f"提供 {offered}", 30, INK)
                text(im, (1000, y), f"执行 {row['executions']} 次", 30, INK)
                text(im, (1400, y), f"库存 {row['inventory']} 本", 30, INK)
    elif n == 11:
        if yes("old"):
            panel(im, 190, 350, "旧请求", ["tools: [stock]", "没有提供 reserve"], BLUE, 650)
        if yes("new"):
            panel(im, 1080, 350, "新请求", ["tools: [stock, reserve]", "仍然请求预留 2 本"], GREEN, 650)
        if yes("result"):
            card(1080, 605, "执行 1 次 / 库存 3 本", "新请求提供了 reserve", GREEN, 650)
        if yes("copy"):
            card(190, 605, "旧请求保持原样", "两份请求分别留记录", BLUE, 650)
    elif n == 12:
        if yes("cases"):
            for i, name in enumerate("ABCD"):
                card(190 + (i % 2) * 890, 340 + (i // 2) * 190, f"案例 {name}", f"python exercise.py --case {name}", BLUE, 650)
        if yes("reset"):
            text(im, (210, 720), "每次独立从 5 本开始", 30, MUTED)
        if yes("questions"):
            text(im, (850, 720), "提供？停点？执行？库存？", 32, ORANGE, True)
    elif n == 13:
        for i, row in enumerate(evidence["answers"]):
            if yes(row["case"]):
                y = 335 + 108 * i
                text(im, (210, y), f"{row['case']}  {row['stage']}", 35, RED if i != 2 else ORANGE, True)
                text(im, (950, y), f"执行 {row['executions']} 次 / 库存 {row['inventory']} 本", 33, INK)
                text(im, (255, y + 49), row["label"], 26, MUTED)
