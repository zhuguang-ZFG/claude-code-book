"""Lesson 02D: test contracts backed by real unittest results."""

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
LESSON = ROOT / "video/series/lessons/vol01-02d"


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
    for x in range(60, 1850, 45):
        for y in range(300, 790, 45):
            d.point((x, y), fill="#ddd6c8")
    text(im, (145, 57), "小电讲电路", 29, BLUE, True)
    text(im, (1290, 64), "卷一 · 02D · 工程测试", 26, MUTED)
    text(im, (150, 134), title, 54, INK, True)
    text(im, (155, 225), "跟着真实测试记录，把约定一项项核对", 25, MUTED)
    d.line((155, 281, 1765, 281), fill=LINE, width=2)
    return im


def test_lights(im, x, y, count, failures=0, *, title="实际运行结果"):
    text(im, (x, y), title, 30, INK, True)
    for i in range(count):
        xx = x + i * 92
        color = RED if i >= count - failures else GREEN
        box(im, (xx, y + 65, xx + 70, y + 135), color, color)
        d = ImageDraw.Draw(im)
        if color == RED:
            d.line((xx + 22, y + 87, xx + 48, y + 113), WHITE, 5)
            d.line((xx + 48, y + 87, xx + 22, y + 113), WHITE, 5)
        else:
            d.line([(xx + 18, y + 99), (xx + 30, y + 111), (xx + 51, y + 85)], WHITE, 5)
    text(im, (x, y + 160), f"运行 {count} 项 / 失败 {failures} 项", 31, RED if failures else GREEN, True)


def message_board(im, x, y, title, *, result, width=580):
    box(im, (x, y, x + width, y + 290), WHITE, LINE)
    text(im, (x + 20, y + 15), title, 31, BLUE, True)
    for i, (name, color) in enumerate([("用户要求：预留 2 本", BLUE), ("助手调用：call-1", ORANGE)]):
        box(im, (x + 20, y + 70 + i * 65, x + width - 20, y + 120 + i * 65), PAPER, color)
        text(im, (x + 35, y + 77 + i * 65), name, 27, color)
    box(im, (x + 20, y + 200, x + width - 20, y + 255), PAPER, GREEN if result else RED)
    text(im, (x + 35, y + 207), "工具结果：预留 2，剩余 3" if result else "工具结果：缺失", 27, GREEN if result else RED)


def draw_hook(im, scene, t, evidence):
    if active(scene, t, "green"):
        test_lights(im, 240, 375, evidence["tests"]["weak_faulty"]["run"], title="现有检查：通过")
    label(im, 1200, 350, "一次完整交接", "结果真的交出去了吗？", BLUE, 520)
    if active(scene, t, "missing"):
        pill(im, (1230, 550), "后续请求缺少结果", RED)
        parcel(im, (700, 555), (1050, 555), progress(t, moment(scene, "missing"), 1.6), "结果消息", GREEN)
        ImageDraw.Draw(im).line((1100, 500, 1100, 620), RED, 8)
    if active(scene, t, "fault"):
        centered(im, 960, 750, "故意漏掉消息 → 看检查能否发现", 35, BLUE, True)


def draw_contracts(im, scene, t, evidence):
    rows = [("stock", "业务结果", "库存 5 → 3", GREEN),
            ("handoff", "消息交接", "结果进入下一次请求", BLUE),
            ("limit", "请求预算", "1 次用完就停止", ORANGE)]
    for i, (key, title, note, color) in enumerate(rows):
        if active(scene, t, key):
            label(im, 200 + i * 565, 365, title, note, color, 440)
    if active(scene, t, "snapshot"):
        box(im, (310, 625, 1610, 754), INK, INK)
        text(im, (355, 647), "model.requests[1]", 39, WHITE, mono=True)
        text(im, (1000, 655), "第二次请求的实际副本", 32, "#a1c8d8")


def draw_aaa(im, scene, t, evidence):
    for i, (key, title, note) in enumerate([
        ("arrange", "准备", "新库存、响应、权限"), ("act", "运行", "执行原书循环"),
        ("assert", "核对", "比较实际与期望"),
    ]):
        x = 210 + i * 575
        if active(scene, t, key):
            label(im, x, 345, title, note, [BLUE, ORANGE, GREEN][i], 420)
        if i < 2:
            arrow(im, (x + 440, 411), (x + 545, 411), LINE)
    if active(scene, t, "code"):
        box(im, (230, 535, 1670, 750), INK, INK)
        text(im, (270, 560), 'self.assertEqual(actual_stock, 3)', 45, WHITE, mono=True)
        mismatch = active(scene, t, "mismatch")
        text(im, (310, 650), "反例：实际 1 / 期望 3 / 失败" if mismatch else "实际 3 / 期望 3 / 通过", 40, "#f0a28f" if mismatch else "#9bcab3", True)


def draw_fake(im, scene, t, evidence):
    label(im, 200, 350, "预设模型", "按顺序取卡片", BLUE, 430)
    if active(scene, t, "first"):
        label(im, 800, 350, "第 1 张", "要求预留 2 本", ORANGE, 390)
        parcel(im, (370, 590), (960, 590), progress(t, moment(scene, "first"), 1.8), "工具调用", ORANGE)
    if active(scene, t, "second"):
        label(im, 1320, 350, "第 2 张", "返回结束文本", GREEN, 390)
    if active(scene, t, "save"):
        label(im, 1080, 580, "请求记录", "保存当时收到的内容", BLUE, 630)
    if active(scene, t, "scope"):
        text(im, (210, 735), "没有真实推理；不验证真实服务完整协议", 33, RED, True)


def draw_prediction(im, scene, t, evidence):
    message_board(im, 200, 340, "循环内部历史", result=True)
    message_board(im, 1130, 340, "实际第二次请求", result=False)
    if active(scene, t, "drop"):
        parcel(im, (820, 530), (1050, 530), progress(t, moment(scene, "drop"), 1.5), "漏发结果", RED)
    if active(scene, t, "stock"):
        pill(im, (220, 665), "库存：3 本", GREEN)
    if active(scene, t, "checks"):
        text(im, (750, 680), "只查：结束 / 库存 / 次数", 34, BLUE, True)
    if active(scene, t, "question"):
        centered(im, 960, 750, "这项检查会失败吗？先想想它检查了哪一层", 32, ORANGE, True)


def draw_weak(im, scene, t, evidence):
    if active(scene, t, "command"):
        box(im, (180, 325, 1750, 425), INK, INK)
        text(im, (215, 347), "python exercise.py", 40, WHITE, mono=True)
    if active(scene, t, "green"):
        row = evidence["tests"]["weak_faulty"]
        test_lights(im, 210, 470, row["run"], row["failures"], title="weak_faulty：实际输出")
    if active(scene, t, "missing"):
        label(im, 1110, 475, "实际后续请求", "工具结果缺失", RED, 590)
    if active(scene, t, "history"):
        label(im, 1110, 645, "内部历史", "仍然有工具结果", GREEN, 590)


def test_phase(scene, t):
    if active(scene, t, "green"):
        return "strong_original"
    if active(scene, t, "red"):
        return "strong_faulty"
    return None


def draw_redgreen(im, scene, t, evidence):
    if active(scene, t, "count"):
        text(im, (200, 330), "① 请求数 = 2", 35, BLUE, True)
    if active(scene, t, "inspect"):
        text(im, (700, 330), "② 第二次请求有结果", 35, BLUE, True)
        text(im, (1320, 330), "③ 调用编号相同", 35, BLUE, True)
    phase = test_phase(scene, t)
    if phase:
        row = evidence["tests"]["strong_faulty"]
        test_lights(im, 220, 440, row["run"], row["failures"], title="漏发结果的适配器")
        text(im, (225, 670), "失败项：工具结果未送达", 31, RED, True)
    if phase == "strong_original":
        row = evidence["tests"][phase]
        test_lights(im, 1080, 440, row["run"], row["failures"], title="原书完整发送路径")
        text(im, (1085, 670), "同一组断言，未修改期望", 31, GREEN, True)
        arrow(im, (910, 560), (1030, 560), BLUE)
    if active(scene, t, "scope"):
        centered(im, 960, 755, "这次证据：新增检查能发现这一种漏发故障", 31, MUTED)


def draw_direct(im, scene, t, evidence):
    if active(scene, t, "direct"):
        label(im, 230, 350, "预设响应：直接结束", "end_turn", BLUE, 640)
        label(im, 1060, 350, "工具调用", "没有提出", MUTED, 640)
    if active(scene, t, "stock"):
        row = evidence["records"]["direct"]
        pill(im, (310, 550), f"库存 {row['inventory']} / 执行 {row['executions']}", ORANGE)
    if active(scene, t, "weak"):
        pill(im, (1130, 550), "只查结束状态：通过", GREEN)
    if active(scene, t, "separate"):
        centered(im, 960, 710, "循环怎么结束 / 用户要的动作有没有完成", 36, RED, True)


def draw_reject(im, scene, t, evidence):
    if active(scene, t, "deny"):
        label(im, 210, 345, "权限拒绝", "错误结果 / 无执行", RED, 610)
    if active(scene, t, "partial"):
        label(im, 1090, 345, "响应不完整", "ProtocolError", ORANGE, 610)
    if active(scene, t, "raises"):
        box(im, (230, 535, 1690, 675), INK, INK)
        text(im, (275, 555), "with self.assertRaises(ProtocolError):", 38, WHITE, mono=True)
        text(im, (350, 610), "run(...)  # 语法示意", 33, "#a1c8d8", mono=True)
    if active(scene, t, "effects"):
        centered(im, 960, 735, "异常之外再核对：执行 0 次 / 库存 5 本", 35, GREEN, True)


def budget_state(scene, t):
    return {"executed": active(scene, t, "execute"), "recorded": active(scene, t, "history"),
            "stopped": active(scene, t, "stop"), "sent": False}


def draw_budget(im, scene, t, evidence):
    state = budget_state(scene, t)
    row = evidence["records"]["limit"]
    label(im, 190, 350, "请求预算：1 次", "第一次：工具调用", BLUE, 460)
    label(im, 730, 350, "内存库存", f"剩余 {row['inventory'] if state['executed'] else 5} 本", GREEN, 460)
    label(im, 1270, 350, "对话历史", "已记录工具结果" if state["recorded"] else "等待结果", ORANGE, 460)
    if state["executed"]:
        parcel(im, (700, 560), (1130, 560), progress(t, moment(scene, "execute"), 1.8), "预留 2 本", GREEN)
    if state["recorded"]:
        parcel(im, (1160, 650), (1510, 650), progress(t, moment(scene, "history"), 1.6), "追加结果", ORANGE)
    if state["stopped"]:
        label(im, 200, 610, "request_limit", "没有后续请求", RED, 470)
    if active(scene, t, "contrast"):
        text(im, (790, 750), "另组预算 2：检查实际第二次请求", 31, BLUE, True)


def draw_injection(im, scene, t, evidence):
    query = active(scene, t, "query")
    title = "书稿 QueryDeps · 接口说明" if query else "Python 练习 · 实际传参"
    centered(im, 960, 320, title, 33, BLUE, True)
    if active(scene, t, "parameters"):
        labels = ["模型调用", "轻量压缩", "自动压缩", "编号生成"] if query else ["预设模型", "内存库存", "权限函数"]
        spacing = 410 if query else 560
        width = 340 if query else 440
        for i, name in enumerate(labels):
            x = 200 + i * spacing
            label(im, x, 390, name, "书稿接口依赖" if query else "测试提供", BLUE if i % 2 == 0 else GREEN, width)
            arrow(im, (x + width / 2, 535), (960, 640), LINE)
        label(im, 730, 640, "对话循环", "从外部拿到依赖", ORANGE, 460)
    if active(scene, t, "plug") and not query:
        parcel(im, (420, 550), (760, 600), progress(t, moment(scene, "plug"), 1.5), "传入参数", BLUE)
    if active(scene, t, "boundary"):
        text(im, (200, 747), "模型替身不隔离所有副作用", 29, RED, True)


def draw_table(im, scene, t, evidence, reveal=False):
    xs = [180, 630, 1100, 1320, 1760]
    titles = ["场景", "最终状态", "库存", "结果进入后续请求"]
    names = ["允许预留", "直接结束", "预算一次"]
    box(im, (180, 355, 1760, 692), WHITE, LINE)
    for i, title in enumerate(titles):
        centered(im, (xs[i] + xs[i + 1]) / 2, 375, title, 29, BLUE, True)
    for i, row in enumerate(evidence["answers"]):
        yy = 448 + i * 80
        visible = reveal and active(scene, t, row["scenario"])
        ImageDraw.Draw(im).line((180, yy - 14, 1760, yy - 14), LINE, 2)
        values = [names[i], row["status"], str(row["inventory"]), "有" if row["result_in_later_request"] else "无"]
        for j, value in enumerate(values):
            centered(im, (xs[j] + xs[j + 1]) / 2, yy, value if visible or j == 0 else "？", 32, INK, visible)
    if reveal and active(scene, t, "test"):
        text(im, (200, 710), "python exercise.py --test", 30, GREEN, mono=True)
        text(im, (710, 710), "正常通过：退出 0", 29, GREEN)
        if active(scene, t, "red"):
            text(im, (200, 755), "python exercise.py --demo-red", 30, RED, mono=True)
            text(im, (790, 755), "故障演示：退出 1", 29, RED)
    else:
        centered(im, 960, 740, "可以暂停：先写判断，再查请求快照", 31, ORANGE, True)


def draw_isolation(im, scene, t, evidence):
    if active(scene, t, "blank"):
        draw_table(im, scene, t, evidence)
        return
    shared = evidence["isolation"]["shared"]
    fresh = evidence["isolation"]["fresh"]
    label(im, 220, 350, "两个测试共用库存", "第二次接着第一次的状态", ORANGE, 660)
    label(im, 1050, 350, "每次新建库存", "各自从五本开始", BLUE, 660)
    if active(scene, t, "shared"):
        pill(im, (290, 540), f"第 1 次：剩 {shared[0]}", ORANGE)
    if active(scene, t, "leak"):
        pill(im, (290, 655), f"第 2 次：剩 {shared[1]}", RED)
        arrow(im, (500, 610), (500, 642), RED)
    if active(scene, t, "fresh"):
        pill(im, (1130, 540), f"第 1 次：剩 {fresh[0]}", GREEN)
        pill(im, (1130, 655), f"第 2 次：剩 {fresh[1]}", GREEN)


def draw_recap(im, scene, t, evidence):
    for i, (key, title, note, color) in enumerate([
        ("arrange", "准备", "明确起点", BLUE), ("contracts", "核对", "具体约定", GREEN),
        ("fault", "查错", "故障能被抓住", RED), ("fresh", "隔离", "每次新建状态", ORANGE),
    ]):
        if active(scene, t, key):
            label(im, 180 + i * 420, 390, title, note, color, 340)
    if active(scene, t, "next"):
        label(im, 570, 630, "下一集 · 02E", "跟着记录，定位一次任务卡在哪里", BLUE, 780)


def compose(scene, t, evidence):
    im = background(scene["id"], scene["title"]).copy()
    layout = scene["story"]["layout"]
    drawers = {"hook": draw_hook, "contracts": draw_contracts, "aaa": draw_aaa, "fake": draw_fake,
               "prediction": draw_prediction, "weak": draw_weak, "redgreen": draw_redgreen,
               "direct": draw_direct, "reject": draw_reject, "budget": draw_budget,
               "injection": draw_injection, "exercise": draw_isolation, "recap": draw_recap}
    if layout == "answers":
        draw_table(im, scene, t, evidence, reveal=True)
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
    text(im, (155, 1014), f"卷一 · 02D   {scene['id']:02d} / 14   离线教学实验 · 测试结果来自实际运行", 23, MUTED)
    return im
