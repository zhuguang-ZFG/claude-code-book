"""Narration-anchored diagrams for scenes 4–21 of the warm full episode."""

from functools import lru_cache
import json
from pathlib import Path

from PIL import Image, ImageDraw

from .chat_pilot import BLUE, INK, LINE, MUTED, ORANGE, PAPER, RED, WHITE, arrow, box, font, text
from .handdraw_overlay import apply_handdraw, outline
from .lively_overlay import apply_lively, ease_out, settle

STORY = Path(__file__).resolve().parents[1] / "chapters/ch02/warm-storyboard.json"
PLAIN_STORY = STORY.with_name("plain-storyboard.json")
REACTIONS = {
    4: ["回调也可以", "一次完成", "还有这个选择", "顺着往下读"],
    5: ["先找入口", "再看交出什么", "最后为何停", "从这里替换"],
    6: ["请求发出了", "一点点收到", "整理好了", "这段要撤回", "收成一份摘要"],
    7: ["谁发的请求", "结果放这儿", "名字别看岔", "各有各的用处"],
    8: ["文件回来了", "还得判断一下", "先放进历史", "再决定下一步"],
    9: ["从状态开始", "整理好再发", "边收边看", "这步不能省", "完整了再动", "还得存下来", "继续还是停"],
    10: ["太长就收一收", "按消息裁剪", "少动一点", "按组来整理", "看条件选路"],
    11: ["提示也要整理", "先试着收短", "不是全都跑", "再看放得下吗", "这次先停下"],
    12: ["正常结束了", "取消分两种", "上限在哪里", "接口出错了", "钩子挡住了", "检查图片", "还要看效果"],
    13: ["指定一个结果", "这里能替换", "这处也可以", "标识也可控", "主动安排测试", "边界外也要查"],
    14: ["让两个一起跑", "对象归谁呢", "这处可能共用", "独占也能隔离", "另一个怎样", "把事件接过来"],
    15: ["留下这些状态", "带着原因继续", "带着原因结束", "里面复制了吗", "文件不会回滚", "用测试确认"],
    16: ["正常走下一轮", "先试着扩容", "再请它接着说", "重试也有个头", "数数有没有错"],
    17: ["先考虑折叠", "再考虑压缩", "把反馈带回去", "留意剩余预算", "下次就有线索"],
    18: ["从这儿记一笔", "块到了吗", "工具启动了吗", "结果带上了吗", "换个条件再试"],
    19: ["直接传进去", "比较准备工作", "慢慢增加内容", "现在试试取消", "真的退出了吗", "尾收好了吗"],
    20: ["界面有了进度", "下一轮能用到", "为什么继续", "为什么结束", "沿着调用链", "这才收好尾"],
    21: ["先看参数", "再看并发", "还有权限", "资料在书稿里", "咱们下集见"],
}


@lru_cache(maxsize=2)
def specifications(plain=False):
    path = PLAIN_STORY if plain else STORY
    return {item["id"]: item for item in json.loads(path.read_text(encoding="utf-8"))["scenes"]}


def attach(scene, anchor):
    spec = specifications(scene.get("plain", False))[scene["id"]]
    beats = [{"start": anchor(scene, phrase), "label": label, "detail": detail}
             for phrase, label, detail in spec["beats"]]
    starts = [beat["start"] for beat in beats]
    if starts != sorted(set(starts)) or starts[-1] >= scene["duration"]:
        raise ValueError(f"Unordered or out-of-range speech beats in scene {scene['id']}")
    scene["story"] = {**spec, "beats": beats}
    scene["anchors"] = {row[0]: beat["start"] for row, beat in zip(spec["beats"], beats, strict=True)}
    # A single pen: the frame is drawn first; the takeaway is written after the
    # final explanation begins, then held for at least 0.5 seconds.
    start = max(3, min(starts[-1], scene["duration"] - 4.2))
    scene["drawing_jobs"] = [
        dict(kind="region", start=.1, duration=1.8, rect=(155, 300, 1765, 790),
             paths=outline((155, 300, 1765, 790)), angle=90, color=INK),
        dict(kind="writing", start=start, duration=3.1, value=spec["writing"],
             xy=(225, 728), rect=(180, 710, 1735, 785), color=BLUE, bg=WHITE,
             size=43, until=scene["duration"] + .5, angle=90),
    ]
    scene["reaction_beats"] = [(0, "咱们接着看", "smile")] + [
        (beat["start"], REACTIONS[scene["id"]][i],
         "look" if i < len(beats) - 1 else "smile") for i, beat in enumerate(beats)]


def phase_at(scene, t):
    return max((i for i, beat in enumerate(scene["story"]["beats"]) if t >= beat["start"]),
               default=-1)


def fitted(im, xy, value, width, size=31, color=INK, bold=False, mono=False):
    while font(size, bold, mono).getlength(value) > width and size > 16:
        size -= 1
    text(im, xy, value, size, color, bold, mono)


def card(im, rect, title, detail="", active=False, color=BLUE):
    x0, y0, x1, y1 = rect
    box(im, rect, "#e7eff0" if active else "#f4f0e7", color if active else LINE,
        width=3 if active else 2, radius=13)
    compact = bool(detail) and y1 - y0 <= 90
    title_width = (x1 - x0) * .43 - 36 if compact else x1 - x0 - 36
    fitted(im, (x0 + 18, y0 + 13), title, title_width, 30,
           color if active else INK, True)
    if detail:
        dx = x0 + (x1 - x0) * .43 if compact else x0 + 18
        dy = y0 + 17 if compact else y1 - 43
        fitted(im, (dx, dy), detail, x1 - dx - 18, 24, MUTED)


def dot(im, a, b, elapsed, duration=1.1, color=ORANGE):
    if not 0 <= elapsed <= duration:
        return
    p = ease_out(elapsed / duration)
    x, y = a[0] + (b[0] - a[0]) * p, a[1] + (b[1] - a[1]) * p
    ImageDraw.Draw(im).ellipse((x - 9, y - 9, x + 9, y + 9), fill=color)


def flow(im, scene, phase, t):
    spec = scene["story"]
    layout, beats = spec["layout"], spec["beats"]
    if layout == "signature":
        nodes = [("输入", "消息 / 提示 / 权限"), ("yield", "过程事件"), ("return", "终局结果")]
    elif layout == "turn":
        nodes = [("工具", "文件内容"), ("消息历史", "加入 tool_result"), ("模型", "回答或继续")]
    elif layout == "recap":
        nodes = [("界面", "显示事件进度"), ("历史", "带入下一次请求"), ("工具", "确认退出与清理")]
    else:
        nodes = [("State", "下一轮拿到的状态"), ("Continue", "带原因继续"), ("Terminal", "带原因结束")]
    if scene.get("plain"):
        if layout == "signature":
            nodes = [("拿到什么", "对话 / 要求 / 许可"), ("途中报进度", "yield：交出消息"), ("为何结束", "return：返回停止原因")]
        elif layout == "turn":
            nodes = [("工具读文件", "拿回文件内容"), ("加入对话记录", "下一次问模型时带上"), ("模型看内容", "回答，或再找资料")]
        elif layout == "state":
            nodes = [("这一轮的记录", "State"), ("继续下一轮", "Continue：带着原因"), ("到这里结束", "Terminal：说明原因")]
    if layout == "turn":
        selected = {0: 0, 1: 2, 2: 1, 3: 2}.get(phase, -1)
    elif layout == "recap":
        selected = {0: 0, 1: 1, 2: 1, 3: 2, 4: 2, 5: 2}.get(phase, -1)
    else:
        selected = min(phase, 2)
    for i, (title, sub) in enumerate(nodes):
        x = 220 + i * 535
        card(im, (x, 355, x + 410, 485), title, sub, i == selected)
        if i < 2 and layout != "state":
            arrow(im, (x + 425, 420), (x + 515, 420), LINE)
            if phase >= 0:
                dot(im, (x + 425, 420), (x + 515, 420), t - beats[phase]["start"])
    if layout == "turn" and phase >= 2:
        ImageDraw.Draw(im).line([(1515, 497), (1515, 550), (420, 550), (420, 498)], BLUE, 4)
        arrow(im, (420, 535), (420, 498), BLUE)
        text(im, (700, 562), "结果进入历史，再决定下一步", 32, BLUE, True)
        text(im, (560, 620), "需要工具才继续；否则检查结束条件", 27, MUTED)
    elif layout == "state" and phase >= 3:
        card(im, (320, 540, 750, 660), "旧对象", "指向消息列表 A" if scene.get("plain") else "数组引用 A")
        card(im, (1080, 540, 1510, 660), "新对象", "也可能指向列表 A" if scene.get("plain") else "也可能引用同一个 A", True, RED)
        arrow(im, (770, 598), (1060, 598), RED)
    elif phase >= 0:
        fitted(im, (240, 565), beats[phase]["detail"], 1390, 38, BLUE, True)
    if layout == "state":
        # Continue and Terminal are alternatives, never consecutive states.
        arrow(im, (645, 405), (735, 405), BLUE)
        ImageDraw.Draw(im).line([(625, 475), (675, 510), (1245, 510), (1270, 470)], RED, 3)
        arrow(im, (1245, 510), (1270, 470), RED, 3)


def comparison(im, scene, phase, t):
    beats = scene["story"]["beats"]
    for i, beat in enumerate(beats):
        x, y = 220 + (i % 2) * 785, 330 + (i // 2) * 168
        offset = 14 * (1 - settle((t - beat["start"]) / .5)) if t >= beat["start"] else 0
        card(im, (x, y + offset, x + 690, y + 138 + offset), beat["label"],
             beat["detail"], i == phase, ORANGE if i == 3 else BLUE)
    if phase == 3:
        text(im, (260, 668), "等待 → 交出事件 → 继续执行", 29, BLUE, True)


def events(im, scene, phase, t):
    beats = scene["story"]["beats"]
    for i, beat in enumerate(beats):
        y = 322 + i * 70
        box(im, (210, y, 850, y + 58), "#e7eff0" if i == phase else "#f4f0e7")
        fitted(im, (230, y + 11), beat["label"], 590, 28, BLUE if i == phase else MUTED, True)
    card(im, (1120, 355, 1695, 660), "界面接收",
         "开始 / 新内容 / 整理 / 撤回 / 摘要" if scene.get("plain") else
         "状态 / 内容 / 撤回 / 摘要", phase >= 0)
    if phase >= 0:
        beat = beats[phase]
        p = ease_out((t - beat["start"]) / .9)
        x = 870 + 265 * p
        box(im, (x, 450, x + 510, 530), "#dce9ec", BLUE)
        event_text = ["请求开始", "收到新片段", "整理成消息", "撤回这段", "收起工具结果"][phase]
        fitted(im, (x + 20, 472), event_text if scene.get("plain") else beat["detail"],
               470, 25, BLUE, True)
        if phase == 3:
            ImageDraw.Draw(im).line([(1160, 571), (1650, 571)], RED, 4)
            text(im, (1170, 592), "已失效：撤回显示", 28, RED)


def messages(im, scene, phase, t):
    for i, beat in enumerate(scene["story"]["beats"]):
        x, y = 220 + i % 2 * 785, 330 + i // 2 * 168
        card(im, (x, y, x + 690, y + 138), beat["label"], beat["detail"], i == phase)
    if phase >= 1:
        elapsed = t - scene["story"]["beats"][1]["start"]
        dot(im, (930, 405), (995, 405), elapsed)
        text(im, (310, 672), "助手消息装请求；用户角色消息也能装工具结果" if scene.get("plain") else
             "tool_use：助手请求     tool_result：用户角色回填", 28, BLUE, True)


def cycle(im, scene, phase, t):
    beats = scene["story"]["beats"]
    positions = [(220, 335), (755, 335), (1290, 335), (1290, 510), (755, 510), (220, 510)]
    labels = [("取出状态", "消息与计数"), ("整理输入", "按条件预处理"), ("请求模型", "收集事件与工具块"),
              ("执行工具", "完整参数 + 校验 + 授权"), ("回填历史", "保存结果与附件"), ("下一轮？", "结束或恢复")]
    if scene.get("plain"):
        labels = [("拿出记录", "之前聊了什么，试了几次"), ("整理材料", "这次发给模型什么"), ("询问模型", "接收回复和工具请求"),
                  ("工具开工", "事情说清楚，也得到允许"), ("记下结果", "下次问模型时带上"), ("还要继续吗", "能结束，还是要再试")]
    selected = [0, 1, 2, 3, 3, 4, 5][phase] if phase >= 0 else -1
    for i, ((x, y), (label, detail)) in enumerate(zip(positions, labels, strict=True)):
        card(im, (x, y, x + 405, y + 125), label, detail, selected == i)
        if i < 5:
            nx, ny = positions[i + 1]
            if y == ny:
                a, b = ((x + 417, y + 62), (nx - 12, ny + 62)) if nx > x else (
                    (x - 12, y + 62), (nx + 417, ny + 62))
            else:
                a, b = (x + 202, y + 138), (nx + 202, ny - 12)
            arrow(im, a, b, LINE)
            if selected == i + 1:
                dot(im, a, b, t - beats[phase]["start"])
    text(im, (260, 667), "参数不完整 → 等待补全；权限未通过 → 不启动", 28, RED)


def branches(im, scene, phase, t):
    beats = scene["story"]["beats"]
    card(im, (220, 420, 600, 560), "选择处理办法" if scene.get("plain") else "选择处理路径",
         "是否启用 / 材料多长" if scene.get("plain") else "开关 / 阈值 / 恢复状态", phase == 4)
    for i, beat in enumerate(beats[:4]):
        y = 320 + i * 91
        arrow(im, (620, 490), (895, y + 40), BLUE if phase == i else LINE, 3)
        card(im, (910, y, 1695, y + 80), beat["label"], beat["detail"], i == phase)
        if i == phase:
            dot(im, (620, 490), (895, y + 40), t - beat["start"])


def budget(im, scene, phase, t):
    beats = scene["story"]["beats"]
    for i, label in enumerate(("系统提示", "条件处理", "预算检查")):
        x = 230 + i * 500
        card(im, (x, 335, x + 380, 435), label, active=i == min(max(phase, 0), 2))
        if i < 2:
            arrow(im, (x + 392, 383), (x + 480, 383), LINE)
    text(im, (250, 470), "示意容量", 27, MUTED)
    amount = 1.07 if phase < 1 else .89
    if phase >= 3:
        amount = .89 + .18 * ease_out((t - beats[3]["start"]) / 1.2)
    box(im, (250, 525, 1590, 574), "#e5ded0", "#e5ded0")
    box(im, (250, 525, 250 + 1200 * amount, 574), RED if phase >= 3 else ORANGE,
        RED if phase >= 3 else ORANGE)
    ImageDraw.Draw(im).line([(1450, 510), (1450, 594)], INK, 4)
    text(im, (1370, 600), "硬性限制", 27, RED)
    text(im, (250, 620), "仍超限 → 停止本次请求" if phase >= 4 else
         "折叠启用时，会抑制普通自动压缩" if phase == 2 else "处理以后，还要检查是否放得下", 31, BLUE)


TERMINALS = [("completed", "循环完成"), ("aborted_streaming", "生成时取消"),
             ("aborted_tools", "工具执行时取消"), ("max_turns", "循环次数上限"),
             ("blocking_limit", "预算阻断"), ("prompt_too_long", "输入太长"),
             ("model_error", "模型错误"), ("stop_hook_prevented", "停止钩子阻止"),
             ("hook_stopped", "钩子终止"), ("image_error", "图片输入错误")]


def terminal(im, scene, phase, t):
    groups = [{0}, {1, 2}, {3, 4, 5}, {6}, {7, 8}, {9}, {0}]
    active = groups[phase] if phase >= 0 else set()
    for i, (key, meaning) in enumerate(TERMINALS):
        x, y = 215 + i % 2 * 790, 320 + i // 2 * 74
        box(im, (x, y, x + 710, y + 63), "#e7eff0" if i in active else "#f4f0e7",
            BLUE if i in active else LINE)
        if scene.get("plain"):
            fitted(im, (x + 15, y + 15), meaning, 265, 27, BLUE if i in active else INK, True)
            fitted(im, (x + 300, y + 17), key, 395, 23, MUTED, mono=True)
        else:
            text(im, (x + 15, y + 17), key, 24, BLUE if i in active else INK, mono=True)
            fitted(im, (x + 425, y + 15), meaning, 270, 23, MUTED)


def deps(im, scene, phase, t):
    names = ["callModel", "microcompact", "autocompact", "uuid"]
    card(im, (235, 400, 660, 580), "主循环",
         "从入口换入测试零件" if scene.get("plain") else "通过 QueryDeps 传入依赖", True)
    for i, name in enumerate(names):
        y = 322 + i * 85
        arrow(im, (680, 490), (1075, y + 35), BLUE if i == phase or phase >= 4 else LINE, 3)
        label = ["模型回答", "部分压缩", "摘要压缩", "记录编号"][i] if scene.get("plain") else name
        detail = name if scene.get("plain") else "可控的测试实现" if phase >= 4 else "可替换入口"
        card(im, (1090, y, 1690, y + 71), label, detail, i == phase or phase == 4)
        if phase >= 4:
            dot(im, (1075, y + 35), (680, 490), (t - scene["story"]["beats"][4]["start"] - i * .15))
    text(im, (250, 660), "还要查：工具或日志会不会真的改动文件" if scene.get("plain") else
         "工具、日志、文件写入：另查真实副作用", 29, RED if phase >= 5 else MUTED)


def sessions(im, scene, phase, t):
    for i, name in enumerate(("会话 A", "会话 B")):
        x = 240 + i * 790
        stopped = i == 0 and phase >= 4
        card(im, (x, 335, x + 640, 510), name,
             "取消已发出，退出待核对" if stopped else "自己的消息 / 计数器 / 权限", True,
             RED if stopped else BLUE)
        span = 60 if stopped else 60 + ((t % 3) / 3) * 470
        bar_y = 527 if scene.get("plain") else 480
        ImageDraw.Draw(im).line([(x + 25, bar_y), (x + 25 + span, bar_y)], RED if stopped else BLUE, 5)
    if 2 <= phase < 4:
        card(im, (720, 558, 1200, 670), "外部共享对象", "两边都可能引用它", True, RED)
        arrow(im, (570, 525), (780, 552), RED)
        arrow(im, (1350, 525), (1140, 552), RED)
    elif phase >= 5:
        text(im, (300, 590), "子生成器 ── yield* ── 主生成器 ── 界面", 36, BLUE, True)
        text(im, (300, 645), "委托事件产出，也能取得子生成器终值", 29, MUTED)
    else:
        text(im, (290, 595), "分别检查对象归属，再并发验证", 36, BLUE, True)


def recovery(im, scene, phase, t):
    reason = ("next_turn" if phase <= 0 else "max_output_tokens_escalate" if phase == 1
              else "max_output_tokens_recovery")
    text(im, (250, 309), reason, 24, BLUE, mono=True)
    labels = [("首次截断", "尝试提高输出上限"), ("再次截断", "补充恢复消息"), ("达到上限", "退出并记录原因")]
    for i, (title, detail) in enumerate(labels):
        x = 225 + i * 530
        card(im, (x, 350, x + 420, 495), title, detail,
             i == max(-1, phase - 1) or (i == 2 and phase >= 3), RED if i == 2 else BLUE)
        if i < 2:
            arrow(im, (x + 432, 425), (x + 510, 425), LINE)
    text(im, (250, 540), "本章路径：最多重试三次", 34, BLUE, True)
    for i in range(3):
        x = 320 + i * 160
        active = phase >= 3 and (t - scene["story"]["beats"][3]["start"]) >= i * .8
        box(im, (x, 605, x + 108, 672), ORANGE if active else "#eee7da")
        text(im, (x + 42, 617), str(i + 1), 29, WHITE if active else MUTED, True)
    text(im, (1000, 615), "检查计数增加与边界退出", 28, MUTED)


def reasons(im, scene, phase, t):
    beats = scene["story"]["beats"]
    for i, beat in enumerate(beats[:4]):
        x, y = 215 + i % 2 * 790, 335 + i // 2 * 155
        card(im, (x, y, x + 710, y + 125), beat["label"], beat["detail"], i == phase)
    text(im, (250, 659), "先考虑按消息组整理，再考虑压缩历史" if scene.get("plain") else
         "恢复优先关系：折叠恢复 → 响应式压缩", 30, BLUE, True)


def logs(im, scene, phase, t):
    beats = scene["story"]["beats"]
    for i, beat in enumerate(beats[:4]):
        y = 330 + i * 83
        color = BLUE if phase >= i else LINE
        ImageDraw.Draw(im).ellipse((240, y + 18, 262, y + 40), fill=color)
        if i < 3:
            ImageDraw.Draw(im).line([(251, y + 42), (251, y + 101)], color, 3)
        card(im, (290, y, 1660, y + 70), beat["label"], active=i == phase)
        fitted(im, (740, y + 19), beat["detail"], 850, 27, MUTED)
    text(im, (300, 678), "观测点示意：实际值由运行日志提供", 25, MUTED)


def lab(im, scene, phase, t):
    if phase < 2:
        card(im, (240, 355, 900, 610), "传入假依赖", "比较准备步骤与分支覆盖", phase == 0)
        card(im, (1020, 355, 1680, 610), "在各模块替换函数", "比较重复代码与维护成本", phase == 1)
    elif phase == 2:
        text(im, (250, 345), "逐步增加历史，记录真实触发条件", 36, BLUE, True)
        for i in range(7):
            x = 260 + i * 195
            age = t - scene["story"]["beats"][2]["start"] - i * .8
            height = 60 + 23 * i
            if age >= 0:
                box(im, (x, 650 - height * ease_out(age / .45), x + 135, 650),
                    "#dce9ec", BLUE)
        text(im, (260, 680), "容量变化仅为示意", 23, MUTED)
    else:
        for i, (label, detail) in enumerate((("取消请求", "记录发出"), ("工具退出", "核对实际状态"),
                                           ("资源清理", "核对释放证据"))):
            x = 225 + i * 530
            card(im, (x, 390, x + 420, 570), label, detail, phase >= 3 + i)
            if i < 2:
                arrow(im, (x + 430, 475), (x + 512, 475), LINE)
        text(im, (260, 640), "检查任务，不预设工具已经成功退出", 31, RED)


def outro(im, scene, phase, t):
    for i, (title, detail) in enumerate((("参数", "检查模型给出的输入"), ("并发", "安排可同时执行的工具"),
                                       ("权限", "确认哪些操作被允许"))):
        x = 225 + i * 530
        card(im, (x, 365, x + 420, 535), title, detail, i == phase)
    text(im, (430, 600), "基于《驭者·Agent Harness》开源书稿", 36, BLUE, True)
    if phase >= 4:
        text(im, (750, 656), "小电讲电路", 31, MUTED)


DRAWERS = {"compare": comparison, "signature": flow, "events": events, "messages": messages,
           "turn": flow, "cycle": cycle, "branches": branches, "budget": budget,
           "terminal": terminal, "deps": deps, "sessions": sessions, "state": flow,
           "recovery": recovery, "reasons": reasons, "logs": logs, "lab": lab,
           "recap": flow, "outro": outro}


def compose(scene, t):
    im = Image.new("RGB", (1920, 1080), PAPER)
    text(im, (135, 60), "小电讲电路", 29, BLUE, True)
    text(im, (1460, 65), "第 02 讲 · 整集版", 24, MUTED)
    fitted(im, (155, 135), scene["story"]["title"], 1170, 54, INK, True)
    text(im, (158, 225), "流程示意 · 非产品录屏", 24, MUTED)
    box(im, (155, 300, 1765, 790))
    phase = phase_at(scene, t)
    DRAWERS[scene["story"]["layout"]](im, scene, phase, t)
    fitted(im, (180, 820), scene["story"]["note"], 1550, 27, MUTED)
    apply_handdraw(im, scene, t)
    apply_lively(im, scene, t)
    return im
