"""Speech-timed reactions and small motion accents for the handdrawn pilot.

Every frame is a pure function of scene time. The original bulb character is
drawn locally; no third-party character art or random particles are used.
"""

from functools import lru_cache
import math

from PIL import ImageDraw, ImageFont

from .handdraw_overlay import glyph, plan

INK, BLUE, ORANGE, RED = "#222b32", "#286c8c", "#b87727", "#b54e43"
PAPER = "#f6f0e4"


def ease_out(value):
    return 1 - (1 - min(1, max(0, value))) ** 3


def settle(value):
    """One small overshoot, settling exactly at one without endless wobbling."""
    p = min(1, max(0, value)) - 1
    return 1 + 2.2 * p ** 3 + 1.2 * p ** 2


@lru_cache(maxsize=4)
def label_font(size):
    return ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", size)


def reaction(scene, t):
    if "reaction_beats" in scene:
        return next(beat for beat in reversed(scene["reaction_beats"]) if t >= beat[0])
    a = scene["anchors"]
    if scene["id"] == 1:
        beats = [(0, "咱们一起看", "smile"),
                 (a["你按了停止"], "这就停了？", "question"),
                 (a["真的停了吗"], "还得确认", "question"),
                 (a["传到工具那里"], "顺着线找找", "look"),
                 (a["我是小电讲电路"], "小电在这儿", "smile")]
    elif scene["id"] == 2:
        beats = [(0, "看看怎么交接", "look"),
                 (a["异步生成器"], "先看它做什么", "look"),
                 (a["它运行到 yield"], "递出一条", "smile"),
                 (a["更新界面"], "接住啦", "smile"),
                 (a["再要下一个"], "再取下一条", "look")]
    else:
        beats = [(0, "咱们分开看", "look"),
                 (a["return 方法"], "先请求关闭", "look"),
                 (a["打断不了"], "还没结束呢", "question"),
                 (a["取消信号还得传下去"], "等它响应", "look"),
                 (a["响应这个信号"], "收到回应了", "smile"),
                 (a["释放资源"], "收好尾了", "smile"),
                 (a["界面处理得慢"], "慢慢来", "look"),
                 (a["自己的缓冲区"], "这边还在写", "question"),
                 (a["容量上限"], "这里也要管", "look")]
    return next(beat for beat in reversed(beats) if t >= beat[0])


def bulb(image, scene, t):
    start, label, mood = reaction(scene, t)
    elapsed = max(0, t - start)
    hop = 10 * math.sin(math.pi * min(1, elapsed / .65))
    x, y = 1705, 184 - hop
    draw = ImageDraw.Draw(image)
    draw.ellipse((x - 29, 265, x + 29, 271), fill="#ddd5c6")
    draw.line([(x - 14, y + 50), (x - 23, y + 71), (x - 34, y + 71)], INK, 3)
    draw.line([(x + 14, y + 50), (x + 23, y + 71), (x + 33, y + 68)], INK, 3)
    draw.ellipse((x - 39, y - 45, x + 39, y + 31), fill="#f4d393", outline=INK, width=3)
    draw.rounded_rectangle((x - 20, y + 24, x + 20, y + 53), 7,
                           fill="#b4c8cc", outline=INK, width=3)
    for row in (33, 41):
        draw.line([(x - 17, y + row), (x + 17, y + row)], BLUE, 2)
    wave = 9 * math.sin(elapsed * 11) * max(0, 1 - elapsed / .9)
    draw.line([(x - 35, y + 19), (x - 52, y + 26), (x - 62, y + 12)], INK, 3)
    draw.line([(x + 35, y + 19), (x + 53, y + 9), (x + 63, y - 6 + wave)], INK, 3)
    blink = (t + scene["id"] * .37) % 4.7 < .12
    for dx in (-14, 14):
        if blink:
            draw.line([(x + dx - 4, y - 8), (x + dx + 4, y - 8)], INK, 3)
        else:
            draw.ellipse((x + dx - 3, y - 13, x + dx + 3, y - 4), fill=INK)
    if mood == "question":
        draw.ellipse((x - 5, y + 3, x + 5, y + 14), outline=INK, width=2)
        draw.line([(x + 8, y - 23), (x + 22, y - 28)], INK, 2)
    else:
        draw.arc((x - 12, y - 3, x + 12, y + 16), 10, 170, fill=INK, width=2)
    for dx in (-26, 26):
        draw.ellipse((x + dx - 5, y + 1, x + dx + 5, y + 6), fill="#d99c7a")
    # Reactions have finite emphasis, with quiet rests between speech beats.
    if elapsed < .8:
        for angle in (-2.7, -1.6, -.5):
            draw.line([(x + 49 * math.cos(angle), y + 49 * math.sin(angle)),
                       (x + 60 * math.cos(angle), y + 60 * math.sin(angle))], ORANGE, 3)
    width = 234
    bx, by = 1380, 179 - 8 * (1 - ease_out(elapsed / .45))
    draw.rounded_rectangle((bx, by, bx + width, by + 57), 17,
                           fill="#fffcf5", outline="#d8d0c3", width=2)
    draw.line([(bx + width, by + 30), (bx + width + 17, by + 40),
               (bx + width - 3, by + 44)], "#d8d0c3", 2)
    font = label_font(26)
    tw = draw.textlength(label, font=font)
    draw.text((bx + (width - tw) / 2, by + 10), label, fill=BLUE, font=font)


def burst(image, point, elapsed, color=ORANGE, duration=.65):
    if not 0 <= elapsed < duration:
        return
    p = elapsed / duration
    draw = ImageDraw.Draw(image)
    for i in range(5):
        angle = i * math.tau / 5 - .3
        r0, r1 = 15 + 35 * p, 15 + 35 * p + 14 * (1 - p)
        x, y = point
        draw.line([(x + r0 * math.cos(angle), y + r0 * math.sin(angle)),
                   (x + r1 * math.cos(angle), y + r1 * math.sin(angle))],
                  color, max(1, round(4 * (1 - p))))


def trail(image, start, end, elapsed, duration=1.3):
    if not 0 <= elapsed < duration + .2:
        return
    draw = ImageDraw.Draw(image)
    for offset, radius, color in ((.16, 4, "#e3c1b6"), (.08, 7, "#d68a78"), (0, 11, RED)):
        progress = min(1, max(0, (elapsed - offset) / duration))
        x = start[0] + (end[0] - start[0]) * progress
        y = start[1] + (end[1] - start[1]) * progress
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=color)


def accent_times(scene):
    points = [value + .25 for value in scene["anchors"].values()]
    points.extend(job["start"] + job["duration"] + .35
                  for job in plan(scene) if job["kind"] == "writing")
    return points


def apply_lively(image, scene, t):
    a = scene["anchors"]
    bulb(image, scene, t)
    draw = ImageDraw.Draw(image)
    if scene["id"] == 1:
        burst(image, (450, 650), t - a["你按了停止"])
        if 5.1 < t < a["我是小电讲电路"]:
            # A waiting clock deliberately never turns into an exit check mark.
            x, y = 1640, 551
            draw.ellipse((x - 26, y - 26, x + 26, y + 26), outline="#e6ac69", width=3)
            angle = t * 2.2
            draw.line([(x, y), (x + 17 * math.sin(angle), y - 17 * math.cos(angle))],
                      "#e6ac69", 3)
            draw.line([(x, y), (x - 12, y - 6)], "#e6ac69", 3)
    elif scene["id"] == 2:
        burst(image, (1710, 490), t - a["更新界面"], BLUE)
        burst(image, (1705, 600), t - a["再要下一个"] - .55)
    elif scene["id"] == 3:
        cancel = a["取消信号还得传下去"]
        trail(image, (560, 465), (745, 465), t - cancel)
        trail(image, (1170, 465), (1355, 465), t - cancel - 1.3)
        burst(image, (1728, 540), t - a["响应这个信号"], BLUE)
        burst(image, (1728, 540), t - a["释放资源"])
        if a["容量上限"] <= t:
            p = ease_out((t - a["容量上限"]) / .5)
            draw.line([(1703, 512), (1703, 512 + 50 * p)], RED, 4)
            draw.line([(1695, 512), (1712, 512)], RED, 3)
    for job in plan(scene):
        if job["kind"] != "writing":
            continue
        elapsed = t - job["start"] - job["duration"]
        if not 0 <= elapsed < 2.2 or t >= job["until"]:
            continue
        x, y = job["xy"]
        width = sum(glyph(char, job["size"])[3] for char in job["value"])
        y = min(job["rect"][3] - 5, y + job["size"] + 6)
        length = width * ease_out(elapsed / .45)
        draw.line([(x, y), (x + length * .6, y + 2), (x + length, y - 1)],
                  job["color"], 3)
    return image
