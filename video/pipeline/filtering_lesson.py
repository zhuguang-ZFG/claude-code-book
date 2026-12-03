"""03D tool-contract lesson with evidence-backed cards and narrated transitions."""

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
LESSON = ROOT / "video/series/lessons/vol01-03d"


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
    text(im, (1300, 64), "卷一 · 03D · 筛选与配置", 26, MUTED)
    text(im, (150, 134), title, 54, INK, True)
    text(im, (155, 225), "只改一个条件，对照清单与实际执行", 25, MUTED)
    ImageDraw.Draw(im).line((155, 281, 1765, 281), fill=LINE, width=2)
    return im


def draw(im, scene, t, evidence):
    """Discrete teaching states are traced as persistent pen drawings."""
    n, d = scene["id"], ImageDraw.Draw(im)

    def yes(key):
        return active(scene, t, key)

    def card(x, y, title, note, color=BLUE, width=650):
        label(im, x, y, title, note, color, width)

    def note(value, color=BLUE):
        centered(im, 960, 752, value, 31, color, True)

    def route():
        for i, (key, title, line) in enumerate([
                ("catalog", "候选目录", "店里有哪些业务"),
                ("config", "配置与原因", "为什么选入或排除"),
                ("request", "本次请求", "实际交出哪些定义"),
                ("execute", "权限与执行", "这次让办吗 / 做成吗")]):
            if yes(key):
                x = 180 + 410 * i
                card(x, 400, title, line, BLUE if i < 3 else GREEN, 330)
                if i:
                    arrow(im, (x - 70, 467), (x - 15, 467), BLUE)
                d.ellipse((x + 140, 565, x + 190, 615), fill=WHITE, outline=BLUE, width=3)
                centered(im, x + 165, 567, str(i + 1), 30, BLUE, True)

    def gate(x, y, opened):
        color = GREEN if opened else RED
        d.line((x, y + 60, x, y - 40), fill=MUTED, width=7)
        d.line((x, y - 25, x + (15 if opened else 85), y - (110 if opened else 25)), fill=color, width=9)
        d.ellipse((x - 12, y - 37, x + 12, y - 13), fill=WHITE, outline=color, width=4)

    def toggle(x, y, enabled):
        color = GREEN if enabled else MUTED
        d.rounded_rectangle((x, y, x + 106, y + 46), radius=23, fill=color)
        left = x + (65 if enabled else 5)
        d.ellipse((left, y + 5, left + 36, y + 41), fill=WHITE)
        text(im, (x + 125, y + 5), "ON" if enabled else "OFF", 29, color, True)

    if n in (1, 10, 14):
        if n == 1 and not yes("catalog"):
            panel(im, 215, 360, "昨天的柜台", ["查库存", "预留两本"], BLUE, 600)
            panel(im, 1100, 360, "今天的柜台", ["查库存", "预留去哪儿了？"], ORANGE, 600)
            d.line((795, 640, 1100, 640), fill=LINE, width=4)
            centered(im, 955, 675, "目录没丢，哪里变了？", 35, BLUE, True)
        route()
        if yes("execute"):
            note("本课按职责拆解；实际实现需核对版本" if n == 10 else
                 "下一单元 03E · 命令执行工具" if n == 14 else "先沿同一项工具查一遍", GREEN)
    elif n == 2:
        if yes("catalog"):
            panel(im, 190, 345, "总目录", ["stock    查库存", "reserve  做预留"], BLUE, 650)
        if yes("config"):
            panel(im, 1080, 345, "本课的筛选条件", ["模式 / 隐藏名单", "预留启用开关"], ORANGE, 650)
        if yes("limit"):
            card(430, 610, "调用时再检查", "本次 quantity ≤ max_quantity ？", GREEN, 1060)
        if yes("scope"):
            note("自定教学字段，不能直接用作产品配置", MUTED)
    elif n == 3:
        if yes("mode"):
            card(190, 340, "read_only", "本课规则：只选 stock", BLUE)
        if yes("exclude"):
            card(1080, 340, "reserve 被排除", "mode_excluded", ORANGE)
            gate(940, 565, False)
        if yes("request"):
            card(190, 610, "本次 tools", "stock", BLUE)
        if yes("result"):
            card(1080, 610, "not_offered", "权限 0 / 执行 0 / 库存 5", RED)
    elif n == 4:
        if yes("mode"):
            card(190, 340, "service", "范围允许考虑两项", BLUE)
        if yes("toggle"):
            card(1080, 340, "reserve_enabled", "预留开关", ORANGE)
            toggle(1270, 510, False)
        if yes("request"):
            card(190, 610, "本次 tools: stock", "仍然返回 not_offered", BLUE)
        if yes("reason"):
            card(1080, 610, "原因：disabled", "与 mode_excluded 分开记录", ORANGE)
    elif n == 5:
        if yes("hidden"):
            panel(im, 190, 345, "隐藏整项定义", ["hidden: reserve", "tools: stock"], ORANGE, 650)
        if yes("limit"):
            panel(im, 1080, 345, "限制这一次调用", ["max_quantity: 1", "tools: reserve, stock"], BLUE, 650)
        if yes("deny"):
            card(1080, 620, "这一单要 2 本", "permission_denied", RED)
        if yes("compare"):
            card(190, 620, "根本没提供这份定义", "not_offered", ORANGE)
    elif n == 6:
        if yes("config"):
            text(im, (200, 335), "预留开关", 35, BLUE, True)
            toggle(440, 340, True)
        if yes("new"):
            panel(im, 190, 430, "新请求", ["reserve + stock", "使用新筛选结果"], GREEN, 650)
        if yes("old"):
            panel(im, 1080, 430, "旧请求", ["stock", "保存原来的快照"], ORANGE, 650)
        if yes("copy"):
            note("分别保存；修改中间清单不改写请求")
    elif n == 7:
        if yes("request"):
            card(190, 345, "本轮提供 reserve", "quantity: 2  /  正整数", BLUE)
        if yes("limit"):
            card(1080, 345, "max_quantity: 1", "这一次：2 > 1", ORANGE)
            gate(950, 575, False)
        if yes("deny"):
            card(430, 620, "permission_denied", "权限 1 / 执行 0 / 库存 5", RED, 1060)
        if yes("separate"):
            note("参数合法，仍须检查操作权限", RED)
    elif n == 8:
        if yes("limit"):
            card(190, 340, "工具清单与 C 相同", "限额改为 2；本次要 2 本", BLUE)
        if yes("allow"):
            card(1080, 340, "allow", "权限 1 / 执行 1", GREEN)
            gate(945, 560, True)
        if yes("move"):
            for i in range(5):
                x = 420 + i * 80 if i < 3 else 1190 + (i - 3) * 80
                color = BLUE if i < 3 else GREEN
                d.rounded_rectangle((x, 590, x + 50, 665), radius=5, fill=WHITE, outline=color, width=3)
                d.line((x + 10, 596, x + 10, 658), fill=color, width=2)
            text(im, (350, 690), "可用：3 本", 32, BLUE)
            text(im, (1130, 690), "预留：2 本", 32, GREEN)
        if yes("compare"):
            note("清单相同，权限决定可以不同", GREEN)
    elif n == 9:
        if yes("names"):
            card(190, 345, "先核对唯一名字", "stock / reserve", BLUE)
        if yes("order"):
            card(1080, 345, "本课按名称排序", "reserve → stock", GREEN)
        if yes("cache"):
            card(190, 610, "列表稳定", "方便复现和比较", BLUE)
        if yes("scope"):
            card(1080, 610, "缓存用量：未测量", "需要真实服务记录", MUTED)
    elif n == 11:
        if yes("first"):
            panel(im, 190, 345, "记录一", ["tools 中没有 reserve", "原因：disabled"], ORANGE, 650)
        if yes("second"):
            panel(im, 1080, 345, "记录二", ["tools 中有 reserve", "权限：2 本 > 限额 1"], BLUE, 650)
        if yes("pause"):
            note("先暂停：分别检查什么？", ORANGE)
        if yes("answer"):
            card(190, 620, "启用开关 → 新请求", "对照生效的那一轮", GREEN)
            card(1080, 620, "本次参数 → 权限规则", "按证据定位", GREEN)
    elif n == 12:
        if yes("cases"):
            for i, name in enumerate("ABCD"):
                card(190 + i % 2 * 890, 340 + i // 2 * 180, f"案例 {name}",
                     f"python exercise.py --case {name}", BLUE)
        if yes("selection"):
            text(im, (205, 720), "1  配置与原因", 29, ORANGE)
        if yes("request"):
            text(im, (730, 720), "2  本次 tools", 29, BLUE)
        if yes("result"):
            text(im, (1230, 720), "3  权限与库存", 29, GREEN)
    elif n == 13:
        for i, row in enumerate(evidence["answers"]):
            if yes(row["case"]):
                y = 335 + 108 * i
                color = GREEN if i == 3 else ORANGE
                text(im, (210, y), f"{row['case']}  {row['stage']}", 35, color, True)
                text(im, (1050, y), f"执行 {row['executions']} 次 / 库存 {row['inventory']} 本", 32, INK)
                text(im, (255, y + 49), row["label"], 26, MUTED)
