"""Narration-timed visual explanations for the remaining nineteen scenes."""

from functools import lru_cache
import json
import math

import numpy as np
from PIL import Image, ImageDraw

import render as pilot
from render import BLUE, INK, LINE, MUTED, ORANGE, PAPER, RED, ease, font, line, particle_path


PLAN = json.loads((pilot.ROOT / "motion-pilot/full-storyboard.json").read_text(encoding="utf-8"))
DURATION = PLAN["duration"]
SCENES = PLAN["scenes"]
CAPTIONS = pilot.read_captions(DURATION)
FPS = PLAN["fps"]
FRAMES = round(DURATION * FPS)
OUT = pilot.ROOT / "out/motion-full"
OUTPUT = OUT / "ch02-xiaodian-motion-full-v1.mp4"


@lru_cache(maxsize=1200)
def glyph(value, size, color, bold, anchor, mono):
    face = font(size, bold, mono)
    box = face.getbbox(value, anchor=anchor)
    image = Image.new("RGBA", (max(1, box[2] - box[0]), max(1, box[3] - box[1])))
    ImageDraw.Draw(image).text((-box[0], -box[1]), value, font=face, fill=color,
                               anchor=anchor)
    return image, box


def text(image, xy, value, size=40, color=INK, bold=False, anchor=None, mono=False, max_width=None):
    if max_width:
        while font(size, bold, mono).getlength(value) > max_width and size > 26:
            size -= 1
    tile, box = glyph(str(value), size, color, bold, anchor, mono)
    image.paste(tile, (round(xy[0] + box[0]), round(xy[1] + box[1])), tile)


def box(image, rect, fill=(252, 247, 235), outline=LINE, width=2, radius=20):
    ImageDraw.Draw(image).rounded_rectangle(tuple(round(v) for v in rect), radius,
                                           fill=fill, outline=outline, width=width)


def node(image, center, title, active=False, color=BLUE, width=260, subtitle=None, height=108):
    x, y = center
    box(image, (x - width / 2, y - height / 2, x + width / 2, y + height / 2),
        fill=color if active else (252, 247, 235), outline=color if active else LINE)
    text(image, (x, y - 29), title, 40, PAPER if active else INK, True, "ma", max_width=width - 30)
    if subtitle:
        text(image, (x, y + 78), subtitle, 30, MUTED, anchor="ma", max_width=width + 40)


def arrow(image, a, b, color=LINE, width=4):
    line(image, [a, b], color, width)
    angle = math.atan2(b[1] - a[1], b[0] - a[0])
    end = [(b[0] - 14 * math.cos(angle - .5), b[1] - 14 * math.sin(angle - .5)), b,
           (b[0] - 14 * math.cos(angle + .5), b[1] - 14 * math.sin(angle + .5))]
    line(image, end, color, width)


@lru_cache(maxsize=24)
def illustration(number):
    path = next(pilot.ART.glob(f"scene-{number:02d}-*.png"))
    rgb = np.array(Image.open(path).convert("RGB"))
    # Exclude the paper frame, then retain the union of visible line art.
    mask = np.max(rgb, axis=2) < 180
    mask[:90] = False
    mask[820:] = False
    ys, xs = np.nonzero(mask)
    crop = (max(0, int(xs.min()) - 28), max(90, int(ys.min()) - 28),
            min(1600, int(xs.max()) + 29), min(820, int(ys.max()) + 29))
    return pilot.transparent_art(path.name, crop)


@lru_cache(maxsize=160)
def art_scaled(number, width, max_height):
    sprite = illustration(number)
    ratio = min(width / sprite.width, max_height / sprite.height)
    return sprite.resize((round(sprite.width * ratio), round(sprite.height * ratio)),
                         Image.Resampling.LANCZOS)


def art(image, number, center, width=700, max_height=270):
    sprite = art_scaled(number, int(width), int(max_height))
    image.paste(sprite, (round(center[0] - sprite.width / 2),
                        round(center[1] - sprite.height / 2)), sprite)


def phase_at(scene, t):
    return max(index for index, start in enumerate(scene["beats"]) if start <= t + 1e-7)


def rail(image, values, active, y=510, start=330, end=1590, color=BLUE, t=0):
    xs = np.linspace(start, end, len(values))
    for i in range(len(values) - 1):
        particle_path(image, [(xs[i] + 112, y), (xs[i + 1] - 112, y)], t / 2.2, color)
    for i, (x, value) in enumerate(zip(xs, values)):
        node(image, (x, y), value, i == active, color, width=220)
    return xs


def header(image, scene, phase, t):
    text(image, (192, 186), scene["title"], 66, INK, True, max_width=1536)
    label = scene["labels"][phase]
    text(image, (192 + 24 * (1 - ease((t - scene["beats"][phase]) / .35)), 291),
         f"{phase + 1:02d}  {label}", 37, BLUE, True, max_width=1536)
    note = scene["notes"][phase]
    rows = pilot.wrap(note, 1536, 34)
    for i, row in enumerate(rows):
        text(image, (192, 811 + i * 46), row, 34, MUTED)


def flow(image, scene, phase, t):
    local = t - scene["beats"][phase]
    if phase == 0:
        node(image, (390, 520), "生成器", True, width=330, subtitle="逐次 yield")
        particle_path(image, [(580, 520), (1290, 520)], local / 2.3)
        for i in range(4):
            x = 620 + ((local / 2.3 + i / 4) % 1) * 620
            box(image, (x, 500, x + 40, 540), BLUE, BLUE, radius=6)
        node(image, (1510, 520), "UI", True, width=330, subtitle="处理完再 next()")
        arrow(image, (1290, 680), (580, 680), ORANGE)
        text(image, (960, 700), "下一次拉取请求", 34, ORANGE, anchor="ma")
    elif phase == 1:
        rail(image, ["Ctrl+C", "取消信号", "底层操作", "finally"], min(3, int(local / 2.5)), t=local, color=RED)
        text(image, (960, 690), "请求取消 → 操作响应 → 清理资源", 48, RED, True, "ma")
    elif phase == 2:
        node(image, (380, 490), "生成器", True, width=320)
        node(image, (1530, 490), "消费者", True, width=320)
        wait = int(local / 3) % 2 == 1
        for i in range(4):
            x = 700 + i * 125
            box(image, (x, 447, x + 90, 533), BLUE if i == 0 and not wait else PAPER)
        if not wait:
            particle_path(image, [(570, 490), (1300, 490)], (local % 3) / 3)
        text(image, (960, 625), "等待 next()" if wait else "交付一个值", 64, ORANGE if wait else BLUE, True, "ma")
        text(image, (960, 731), "后台日志 / 网络缓冲仍需单独限流", 35, MUTED, anchor="ma")
    else:
        rail(image, ["持续产出", "取消传播", "按需消费"], int(local / 2) % 3, t=local)
        art(image, 3, (960, 705), 1100, 100)


def options(image, scene, phase, t):
    names = ["回调", "Promise", "Observable", "AsyncGenerator"]
    hints = ["注册点与顺序", "一次完成", "订阅式事件流", "逐步拉取事件"]
    for i, name in enumerate(names):
        x = 192 + i * 390
        box(image, (x, 387, x + 366, 722), outline=BLUE if phase == i else LINE, width=4 if phase == i else 2)
        text(image, (x + 25, 415), name, 41, BLUE if phase == i else INK, True, max_width=318)
        for k in range(3 if i != 1 else 1):
            y = 528 + (k - 1) * 39 if i == 0 else 555
            bx = x + 70 + (0 if i == 0 else k * 90)
            ImageDraw.Draw(image).ellipse((bx - 12, y - 12, bx + 12, y + 12), fill=BLUE if i == phase else LINE)
        if i == phase:
            particle_path(image, [(x + 55, 610), (x + 310, 610)], t / 2)
        text(image, (x + 25, 653), hints[i], 31, MUTED)


def signature(image, scene, phase, t):
    node(image, (395, 510), "QueryParams", phase in (0, 3), width=380)
    node(image, (960, 510), "async function*", True, width=410)
    particle_path(image, [(610, 510), (730, 510)], t / 2)
    particle_path(image, [(1190, 510), (1300, 410)], t / 2, BLUE)
    particle_path(image, [(1190, 510), (1300, 650)], t / 3, RED)
    node(image, (1510, 410), "yield Event", phase == 1, width=360)
    node(image, (1510, 650), "return Terminal", phase == 2, RED, width=360)
    text(image, (395, 650), "历史 · 权限 · 工具 · 策略", 32, MUTED, anchor="ma")


def events(image, scene, phase, t):
    for i, name in enumerate(scene["labels"]):
        y = 370 + i * 82
        box(image, (192, y, 1000, y + 69), BLUE if i == phase else PAPER, BLUE if i == phase else LINE, radius=12)
        text(image, (216, y + 12), f"0{i + 1}  {name}", 35, PAPER if i == phase else INK, True)
    box(image, (1110, 372, 1728, 752))
    text(image, (1150, 402), "UI  /  事件视图示意", 33, BLUE, True)
    y = 500
    if phase == 0:
        text(image, (1150, y), "正在思考" + "·" * (int(t * 2) % 4), 54, INK, True)
        particle_path(image, [(1150, 650), (1670, 650)], t / 2)
    elif phase == 1:
        value = "文本与工具请求逐步到达"
        text(image, (1150, y), value[:1 + int(t * 3) % len(value)], 42, INK)
        text(image, (1150, 626), "text  /  thinking  /  tool_use", 28, BLUE)
    elif phase == 2:
        for i, title in enumerate(["角色", "内容", "结构化存档"]):
            text(image, (1150, y + 62 * i), title, 39, BLUE if int(t) % 3 == i else INK)
    elif phase == 3:
        text(image, (1150, 510), "旧的流式片段", 48, MUTED)
        line(image, [(1150, 550), (1150 + 460 * ease(t - scene["beats"][phase]), 550)], RED, 6)
        text(image, (1150, 640), "已失效 · 不再展示", 38, RED)
    else:
        for i in range(3):
            box(image, (1160 + i * 10, 500 + i * 17, 1650 + i * 10, 605 + i * 17), PAPER)
        text(image, (1200, 555), "工具执行摘要", 47, BLUE, True)


def messages(image, scene, phase, t):
    names = ["UserMessage", "AssistantMessage", "SystemMessage", "Attachment / Progress"]
    for i, name in enumerate(names):
        y = 399 + i * 90
        node(image, (505, y), name, i == phase, width=610, height=76)
    target = ["API：user 角色", "API：assistant 角色", "内部界面通知", "附件 / 进度消费者"][min(phase, 3)]
    if phase < 4:
        particle_path(image, [(840, 399 + phase * 90), (1030, 399 + phase * 90), (1120, 535)], t / 2)
        node(image, (1440, 535), target, True, width=545)
    else:
        art(image, 7, (1350, 500), 650, 250)
        text(image, (1350, 700), "过程事件 → 消息归档", 38, BLUE, True, "ma")


def turn(image, scene, phase, t):
    rail(image, ["用户提问", "模型判断", "执行工具", "结果回填"], int((t - scene["start"]) / 2.7) % 4, y=500, t=t)
    particle_path(image, [(1590, 580), (1590, 700), (750, 700), (750, 580)], t / 4, ORANGE)
    text(image, (1150, 722), "拿到结果，再作判断", 40, ORANGE, True, "ma")
    if phase == 1:
        text(image, (325, 655), "问诊 → 检查 → 复诊", 35, MUTED, anchor="ma")


def cycle(image, scene, phase, t):
    positions = [(345, 430), (960, 430), (1575, 430), (1575, 660), (345, 660)]
    labels = ["初始化", "预处理", "请求模型", "执行工具", "结果回填"]
    path = [positions[0], positions[1], positions[2], positions[3], positions[4], positions[0]]
    particle_path(image, path, (t - scene["start"]) / 9)
    for i, (xy, name) in enumerate(zip(positions, labels)):
        node(image, xy, name, phase == i, width=260)
    if phase == 5:
        node(image, (960, 660), "终止判定", True, RED, width=300)
        particle_path(image, [(1575, 480), (1210, 570), (1125, 660)], t / 2, RED)
    else:
        text(image, (960, 600), "while (true)", 50, BLUE, True, "ma", mono=True)
        text(image, (960, 700), "continue → 下一轮", 35, MUTED, anchor="ma")


def stairs(image, scene, phase, t):
    names = ["结果预算", "Snip", "Microcompact", "Collapse"]
    step = max(0, phase - 1)
    pts = [(240, 720)]
    for i in range(4):
        x, y = 290 + i * 390, 680 - i * 75
        pts.extend([(x, y), (x + 280, y)])
    line(image, pts, ORANGE, 5)
    for i, name in enumerate(names):
        x, y = 430 + i * 390, 595 - i * 75
        node(image, (x, y), name, step == i, ORANGE, width=285)
        text(image, (x, y + 80), str(i + 1), 32, MUTED, anchor="ma")
    particle_path(image, pts, (t - scene["beats"][phase]) / 5, ORANGE)
    text(image, (350, 365), "处理代价逐步增加", 36, MUTED)


def meter(image, rect, fraction, color=BLUE):
    x, y, w, h = rect
    box(image, (x, y, x + w, y + h), PAPER, LINE, radius=12)
    if fraction > .01:
        box(image, (x + 5, y + 5, x + max(8, (w - 10) * min(1, fraction)), y + h - 5), color, color, radius=8)


def budget(image, scene, phase, t):
    local = t - scene["beats"][phase]
    art(image, 1, (480, 530), 550, 300)
    text(image, (880, 385), "上下文载重  /  示意", 38, BLUE, True)
    if phase == 1:
        value = .92 - .42 * ease(local / 2)
    elif phase == 2:
        value = .95 + .05 * ease(local / 2)
    else:
        value = .55 + .15 * math.sin(local / 3)
    meter(image, (880, 485, 790, 100), value, RED if phase == 2 else BLUE)
    line(image, [(1628, 460), (1628, 615)], RED, 5)
    text(image, (1628, 640), "硬上限", 33, RED, True, "ma")
    text(image, (880, 695), "停止请求" if phase == 2 else "按条件裁剪 / 压缩", 48, RED if phase == 2 else INK, True)


TERMINALS = ["completed", "aborted_streaming", "aborted_tools", "max_turns", "blocking_limit",
             "prompt_too_long", "model_error", "stop_hook_prevented", "hook_stopped", "image_error"]


def terminal(image, scene, phase, t):
    groups = {0: [], 1: [0], 2: [1, 2], 3: [3, 4, 5], 4: [6, 7, 8], 5: [9], 6: list(range(10))}
    for i, name in enumerate(TERMINALS):
        x, y = 192 + (i // 5) * 795, 366 + (i % 5) * 79
        selected = i in groups[phase]
        color = BLUE if i == 0 else ORANGE if i < 3 else RED
        box(image, (x, y, x + 741, y + 66), color if selected else PAPER,
            color if selected else LINE, radius=12)
        text(image, (x + 20, y + 12), name, 35, PAPER if selected else INK, selected)
        if selected:
            r = 6 + 3 * math.sin(t * 3)
            ImageDraw.Draw(image).ellipse((x + 706 - r, y + 33 - r, x + 706 + r, y + 33 + r), fill=PAPER)


def deps(image, scene, phase, t):
    names = ["callModel", "microcompact", "autocompact", "uuid"]
    for i, name in enumerate(names):
        y = 400 + i * 92
        node(image, (530, y), name, True, BLUE if phase < 2 else ORANGE, width=530, height=76)
        particle_path(image, [(820, y), (1040, y), (1180, 540)], (t / 2 + i / 4), BLUE if phase < 2 else ORANGE)
    node(image, (1465, 540), "queryLoop", True, width=460)
    text(image, (1465, 690), "真实实现" if phase < 2 else "可控假实现", 45, BLUE if phase < 2 else ORANGE, True, "ma")


def sessions(image, scene, phase, t):
    for i, name in enumerate(["会话 A", "会话 B"]):
        x = 192 + i * 810
        box(image, (x, 375, x + 726, 735), outline=BLUE if i == 0 else ORANGE, width=3)
        text(image, (x + 32, 400), name, 43, BLUE if i == 0 else ORANGE, True)
        art(image, 1, (x + 364, 530), 430, 190)
        text(image, (x + 364, 655), "自己的消息 · 计数器 · 状态", 30, MUTED, anchor="ma")
        if not (phase == 3 and i == 0):
            particle_path(image, [(x + 60, 710), (x + 650, 710)], t / (2.2 + i), BLUE if i == 0 else ORANGE)
        else:
            progress = min(2, int((t - scene["beats"][phase]) / .9))
            text(image, (x + 420, 405), ["取消请求", "等待 I/O", "进入清理"][progress], 32, RED, True)
    if phase == 5:
        box(image, (705, 485, 1215, 600), PAPER, RED, width=4)
        text(image, (960, 515), "外部共享引用？", 41, RED, True, "ma")


def state(image, scene, phase, t):
    node(image, (430, 535), "State", phase in (0, 1), width=390, subtitle="本轮数据")
    particle_path(image, [(655, 535), (850, 535), (1150, 420)], t / 2.5)
    particle_path(image, [(655, 535), (850, 535), (1150, 680)], t / 3, RED)
    node(image, (1430, 420), "Continue", phase == 2, width=500, subtitle="原因 + 附加信息")
    node(image, (1430, 680), "Terminal", phase == 3, RED, width=500, subtitle="终止原因")
    if phase in (1, 2, 4):
        particle_path(image, [(1430, 360), (430, 360), (430, 470)], t / 4, ORANGE)
        text(image, (900, 374), "下一轮 State", 30, ORANGE, True, "ma")


def recovery(image, scene, phase, t):
    rail(image, ["工具结果", "next_turn", "下一轮"], 1 if phase <= 1 else -1, y=425, t=t)
    names = ["首次截断", "抬高上限", "仍截断", "注入恢复消息"]
    rail(image, names, min(3, max(0, phase - 1)), y=655, t=t, color=ORANGE)
    if phase == 4:
        text(image, (960, 745), "恢复计数上限：3 次（书稿示例）", 36, RED, True, "ma")


def blackbox(image, scene, phase, t):
    names = scene["labels"][:4]
    for i, name in enumerate(names):
        y = 388 + i * 92
        selected = phase == i
        box(image, (192, y, 1090, y + 75), BLUE if selected else PAPER, BLUE if selected else LINE, radius=12)
        text(image, (216, y + 17), name, 34, PAPER if selected else INK, selected)
    box(image, (1200, 390, 1728, 736), (44, 50, 53), (44, 50, 53))
    text(image, (1235, 420), "transition log", 35, (214, 225, 221), True)
    for i in range(min(phase + 1, 4)):
        text(image, (1235, 500 + i * 49), f"0{i + 1}  reason recorded", 28, (195, 213, 217), mono=True)
    particle_path(image, [(1100, 565), (1180, 565)], t / 1.4, ORANGE)


def trace(image, scene, phase, t):
    if phase < 4:
        names = ["请求开始", "tool_use", "runTools", "continue"]
        rail(image, names, int((t - scene["start"]) / 2) % 4, y=495, t=t)
        for i, x in enumerate(np.linspace(330, 1590, 4)):
            line(image, [(x, 565), (x, 665)], ORANGE, 3)
            text(image, (x, 690), f"探针 0{i + 1}", 34, ORANGE, True, "ma")
    else:
        rail(image, ["假模型", "输出截断", "恢复分支"], 1 + int(t) % 2, y=505, t=t, color=ORANGE)
        text(image, (960, 680), "测试输入可控，分支才可复现", 46, INK, True, "ma")


def lab(image, scene, phase, t):
    if phase == 0:
        for x, count, name in [(530, "7", "Continue 路径"), (1390, "10", "Terminal 原因")]:
            text(image, (x, 380), count, 150, BLUE, True, "ma")
            text(image, (x, 610), name, 43, INK, True, "ma")
        text(image, (960, 490), "+", 80, MUTED, anchor="ma")
        particle_path(image, [(460, 725), (1460, 725)], t / 3)
    else:
        local = t - scene["beats"][phase]
        text(image, (192, 380), "测试输入：逐步增加上下文", 43, INK, True)
        meter(image, (192, 485, 1536, 90), .35 + .5 * ease((local % 7) / 5), ORANGE)
        for x, name, lit in [(540, "Snip", local > 2), (1380, "Autocompact", local > 5)]:
            node(image, (x, 690), name, lit, width=500)


def recap(image, scene, phase, t):
    center = (960, 550)
    positions = [(365, 420), (960, 390), (1555, 420), (1390, 690), (530, 690)]
    for i, xy in enumerate(positions):
        if i == phase:
            particle_path(image, [center, xy], t / 1.8)
        else:
            line(image, [center, xy], LINE, 3)
        node(image, xy, scene["labels"][i], i == phase, width=370)
    pilot.pulse(image, center, t, 155)


def outro(image, scene, phase, t):
    if phase < 3:
        art(image, 21, (960, 490), 1430, 250)
        rail(image, ["工具编排", "并发分区", "渲染与权限"], int(t / 2) % 3, y=720, t=t)
    else:
        text(image, (192, 398), "小电讲电路", 100, INK, True)
        text(image, (192, 550), "驭者 · Agent Harness", 53, BLUE, True)
        text(image, (192, 690), "第 03 讲 · 工具系统", 43, MUTED)
        pilot.pulse(image, (1480, 520), t, 280)


DRAWERS = {function.__name__: function for function in (
    flow, options, signature, events, messages, turn, cycle, stairs, budget,
    terminal, deps, sessions, state, recovery, blackbox, trace, lab, recap, outro
)}


def full_compose(t, drawing):
    if t < 1889 / FPS:
        return pilot.compose(t, drawing, captions=CAPTIONS, duration=DURATION)
    scene = max((item for item in SCENES if item["start"] <= t + 1e-7), key=lambda item: item["start"])
    phase = phase_at(scene, t)
    image = Image.new("RGB", (1920, 1080), PAPER)
    header(image, scene, phase, t)
    DRAWERS[scene["layout"]](image, scene, phase, t)
    entrance = ease((t - scene["start"]) / .32)
    if entrance < 1:
        image.paste(PAPER, (int(1920 * entrance), 150, 1920, 900))
    pilot.chrome(image, t, captions=CAPTIONS, duration=DURATION)
    return image
