"""03C tool-contract lesson with evidence-backed cards and narrated transitions."""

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
LESSON = ROOT / "video/series/lessons/vol01-03c"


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
    text(im, (1300, 64), "卷一 · 03C · 发现与加载", 26, MUTED)
    text(im, (150, 134), title, 54, INK, True)
    text(im, (155, 225), "找摘要，取定义，再核对这一轮请求", 25, MUTED)
    ImageDraw.Draw(im).line((155, 281, 1765, 281), fill=LINE, width=2)
    return im


def draw(im, scene, t, evidence):
    """Discrete teaching states; the whiteboard renderer draws their differences."""
    n = scene["id"]
    d = ImageDraw.Draw(im)

    def yes(key):
        return active(scene, t, key)

    def card(x, y, title, note, color=BLUE, width=650):
        label(im, x, y, title, note, color, width)

    def note(value, color=BLUE):
        centered(im, 960, 750, value, 31, color, True)

    def route():
        for i, (key, title, line) in enumerate([
                ("search", "搜索摘要", "哪项能力能帮忙？"),
                ("load", "加载定义", "参数怎样填写？"),
                ("request", "准备新请求", "这一轮带上了吗？"),
                ("execute", "检查并执行", "获准后做成了吗？")]):
            x = 180 + 410 * i
            if yes(key):
                card(x, 400, title, line, BLUE if i < 3 else GREEN, 330)
                if i:
                    arrow(im, (x - 70, 467), (x - 15, 467), BLUE)
                d.ellipse((x + 140, 565, x + 190, 615), fill=WHITE, outline=BLUE, width=3)
                centered(im, x + 165, 567, str(i + 1), 30, BLUE, True)

    def books(remaining=5):
        for i in range(5):
            x = 420 + i * 80 if i < remaining else 1180 + (i - remaining) * 80
            color = BLUE if i < remaining else GREEN
            d.rounded_rectangle((x, 585, x + 50, 665), radius=5, fill=WHITE, outline=color, width=3)
            d.line((x + 10, 591, x + 10, 658), fill=color, width=2)
        text(im, (350, 690), f"可用：{remaining} 本", 31, BLUE)
        text(im, (1130, 690), f"预留：{5 - remaining} 本", 31, GREEN)

    if n in (1, 11, 14):
        if n == 1 and not yes("search"):
            for i in range(3):
                d.rounded_rectangle((400 + i * 16, 375 - i * 16, 940 + i * 16, 670 - i * 16),
                                    radius=8, fill=WHITE, outline=BLUE, width=3)
            text(im, (500, 430), "业务说明", 48, BLUE, True)
            text(im, (1100, 455), "只想留两本书", 44, ORANGE, True)
            text(im, (1100, 530), "先看哪一页？", 35, INK)
        route()
        if yes("execute"):
            note("按实际记录逐步核对" if n != 14 else "下一单元 03D · 工具筛选与配置", GREEN)
    elif n == 2:
        if yes("summary"):
            card(190, 375, "目录摘要：reserve", "预留：留出指定数量", BLUE)
            text(im, (220, 550), "名称 + 一句用途", 32, BLUE)
        if yes("schema"):
            panel(im, 1080, 345, "完整参数页", ["sku: string", "quantity: integer ≥ 1", "两项必填"], GREEN, 650)
        if yes("index"):
            arrow(im, (880, 455), (1040, 455), BLUE)
        if yes("records"):
            note("搜索返回摘要；加载取得参数定义")
    elif n == 3:
        if yes("initial"):
            panel(im, 190, 355, "第一轮请求", ["stock  查库存", "discover  发现入口"], BLUE, 650)
        if yes("deferred"):
            panel(im, 1080, 355, "仍待加载", ["reserve  预留", "完整定义暂未提供"], ORANGE, 650)
        if yes("coexist"):
            card(190, 620, "同一时刻", "发现入口 / 已提供 / 待加载", GREEN, 1550)
        if yes("scope"):
            text(im, (1050, 307), "本课：离线流程示意", 25, MUTED)
    elif n == 4:
        if yes("search"):
            card(190, 345, "搜索词", "预留", BLUE)
        if yes("found"):
            card(1080, 345, "搜索命中", "reserve / 用途摘要", GREEN)
            arrow(im, (880, 410), (1040, 410), BLUE)
        if yes("inventory"):
            text(im, (230, 550), "库存 5 本 / 执行 0 次", 37, BLUE, True)
        if yes("question"):
            card(430, 625, "直接交预留单？", "allow 已打开；旧请求没有 reserve", ORANGE, 1060)
    elif n == 5:
        if yes("load"):
            card(190, 350, "加载记录", "load: reserve", BLUE)
        if yes("schema"):
            panel(im, 1080, 330, "reserve 参数页", ["sku: book", "quantity: 2", "必填；数量为正整数"], GREEN, 650)
            arrow(im, (880, 415), (1040, 415), BLUE)
        if yes("inventory"):
            card(190, 585, "库存仍为 5", "预留动作：0 次", ORANGE)
        if yes("scope"):
            text(im, (1110, 680), "内存中的定义 → 独立副本", 31, MUTED)
    elif n == 6:
        if yes("loaded"):
            panel(im, 190, 350, "加载记录", ["reserve 已加载", "已有完整参数说明"], GREEN, 650)
        if yes("old"):
            panel(im, 1080, 350, "实际采用的旧请求", ["tools: stock, discover", "不含 reserve"], ORANGE, 650)
        if yes("blocked"):
            card(430, 605, "not_offered", "执行 0 / 权限调用 0 / 库存 5", RED, 1060)
        if yes("compare"):
            note("两份记录接上了，才知道缺在哪一步", RED)
    elif n == 7:
        if yes("request"):
            card(180, 340, "新请求", "stock + discover + reserve", BLUE, 780)
        if yes("allow"):
            card(1110, 340, "参数正确 / 权限 allow", "进入 reserve 执行", GREEN, 630)
            arrow(im, (985, 407), (1080, 407), GREEN)
        if yes("move"):
            books(3)
        if yes("old"):
            text(im, (200, 760), "旧请求仍是 stock + discover", 27, MUTED)
    elif n == 8:
        if yes("request"):
            card(180, 355, "新请求提供 reserve", "搜索与加载都完成", BLUE, 690)
        if yes("deny"):
            card(1050, 355, "权限 deny", "permission_denied", RED, 690)
        if yes("inventory"):
            card(430, 600, "执行 0 次 / 库存 5 本", "没有产生预留记录", RED, 1060)
        if yes("separate"):
            note("发现记录和授权记录分别核对", RED)
    elif n == 9:
        if yes("query"):
            card(190, 340, "搜索：配送", "目录里是否有这项能力？", ORANGE)
        if yes("empty"):
            card(1080, 340, "结果：空列表", "loaded: 0 / 执行: 0", MUTED)
        if yes("catalog"):
            panel(im, 190, 560, "展开实际目录", ["stock：查库存", "reserve：预留"], BLUE, 650)
        if yes("retry"):
            card(1080, 585, "改搜：预留", "命中 reserve；仍须核对用途", GREEN)
    elif n == 10:
        if yes("compare"):
            text(im, (200, 335), "只统计工具列表的 UTF-8 JSON", 34, BLUE, True)
            for i, title in enumerate(["直接带业务定义", "先带发现入口", "加载后准备新请求"]):
                text(im, (200, 420 + 90 * i), title, 30, INK)
        if yes("bytes"):
            sizes = evidence["sizes"]
            values = [sizes["eager"], sizes["initial"], sizes["loaded"]]
            for i, value in enumerate(values):
                y = 420 + 90 * i
                width = round(800 * value / max(values))
                color = (BLUE, ORANGE, GREEN)[i]
                d.rounded_rectangle((650, y, 650 + width, y + 42), radius=8, fill=color)
                text(im, (1480, y), f"{value} 字节", 30, color, True)
        if yes("units"):
            text(im, (215, 720), "字节 ≠ token ≠ 耗时", 33, RED, True)
        if yes("measure"):
            text(im, (950, 720), "比较实际请求与服务用量", 30, BLUE)
    elif n == 12:
        if yes("cases"):
            for i, name in enumerate("ABCD"):
                card(190 + (i % 2) * 890, 340 + (i // 2) * 180,
                     f"案例 {name}", f"python exercise.py --case {name}", BLUE)
        if yes("reset"):
            text(im, (205, 730), "每次从 5 本开始", 30, MUTED)
        if yes("questions"):
            text(im, (800, 730), "搜索 → 加载 → 请求 → 执行", 31, ORANGE, True)
    elif n == 13:
        for i, row in enumerate(evidence["answers"]):
            if yes(row["case"]):
                y = 335 + 108 * i
                color = GREEN if i == 3 else ORANGE
                text(im, (210, y), f"{row['case']}  {row['stage']}", 35, color, True)
                text(im, (1000, y), f"执行 {row['executions']} 次 / 库存 {row['inventory']} 本", 33, INK)
                text(im, (255, y + 49), row["label"], 26, MUTED)
