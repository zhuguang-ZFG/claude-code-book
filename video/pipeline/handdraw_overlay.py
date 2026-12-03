"""Continuous diagram strokes and glyph-skeleton writing for the chat pilot.

Glyph tracing is a visual effect, not a claim of standard Chinese stroke order.
The branded pen is reused unchanged; source credits remain beside that asset.
"""

from functools import lru_cache
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .whiteboard_strokes import _zhang_suen_skeleton, trace_8connected

PEN = Path(__file__).resolve().parents[1] / "ch02/assets/whiteboard/drawing-hand-xiaodian.png"
FONT = Path("C:/Windows/Fonts/simkai.ttf")
PAPER, INK, BLUE, RED = "#f6f0e4", "#222b32", "#286c8c", "#b54e43"


def partial_paths(paths, progress):
    """Return distinct ink strokes and their actual final point, without pen-lift lines."""
    lengths = [[math.dist(a, b) for a, b in zip(path, path[1:])] for path in paths]
    remaining = sum(sum(row) for row in lengths) * min(1, max(0, progress))
    visible, tip = [], None
    for path, distances in zip(paths, lengths, strict=True):
        if remaining <= 0:
            break
        segment = [path[0]]
        for a, b, distance in zip(path[:-1], path[1:], distances, strict=True):
            if remaining >= distance:
                segment.append(b)
                remaining -= distance
            else:
                fraction = remaining / max(distance, 1e-9)
                segment.append((a[0] + (b[0] - a[0]) * fraction,
                                a[1] + (b[1] - a[1]) * fraction))
                remaining = 0
                break
        if len(segment) > 1:
            visible.append(segment)
            tip = segment[-1]
    return visible, tip


@lru_cache(maxsize=64)
def glyph(char, size):
    font = ImageFont.truetype(str(FONT), size)
    width = math.ceil(font.getlength(char)) + 16
    mask = Image.new("L", (width, size + 24))
    ImageDraw.Draw(mask).text((8, 8), char, font=font, fill=255, anchor="lt")
    pixels = np.asarray(mask)
    skeleton = _zhang_suen_skeleton(pixels > 32)
    strokes = trace_8connected(skeleton, min_points=2)
    # Isolated dots must also be written, not silently dropped.
    covered = np.zeros(skeleton.shape, dtype=bool)
    for stroke in strokes:
        for x, y in stroke:
            covered[y, x] = True
    for y, x in zip(*np.nonzero(skeleton & ~covered)):
        strokes.append([(float(x), float(y)), (float(x) + .1, float(y))])
    paths = []
    for stroke in strokes:
        reduced = cv2.approxPolyDP(np.asarray(stroke, dtype=np.float32), .45, False)
        points = [tuple(map(float, point)) for point in reduced.reshape(-1, 2)]
        if len(points) == 1:
            points.append((points[0][0] + .1, points[0][1]))
        paths.append(points)
    radius = max(2, math.ceil(float(cv2.distanceTransform(
        (pixels > 0).astype(np.uint8), cv2.DIST_L2, 3).max())) + 1)
    return mask, paths, radius, width - 16


@lru_cache(maxsize=1536)
def glyph_frame(char, size, step):
    mask, paths, radius, _ = glyph(char, size)
    if step >= 40:
        return mask, paths[-1][-1] if paths else None
    reveal = Image.new("L", mask.size)
    strokes, tip = partial_paths(paths, step / 40)
    draw = ImageDraw.Draw(reveal)
    for stroke in strokes:
        draw.line(stroke, fill=255, width=radius * 2 + 1, joint="curve")
        for x, y in (stroke[0], stroke[-1]):
            draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=255)
    pixels = np.minimum(np.asarray(mask), np.asarray(reveal))
    if step > 0:
        # Rasterized line caps shift by a pixel as the tip moves. Keep every
        # earlier ink pixel, including on random-access timeline seeks.
        pixels = np.maximum(pixels, np.asarray(glyph_frame(char, size, step - 1)[0]))
    revealed = Image.fromarray(pixels)
    return revealed, tip


def write_text(image, value, xy, size, color, progress):
    active = min(len(value), max(0, progress) * len(value))
    x, y = xy
    tip = None
    for index, char in enumerate(value):
        _, _, _, advance = glyph(char, size)
        if active > index:
            fraction = min(1, active - index)
            mask, point = glyph_frame(char, size, round(fraction * 40))
            image.paste(color, (round(x - 8), round(y - 8)), mask)
            if point:
                tip = (x - 8 + point[0], y - 8 + point[1])
        x += advance
    return tip


@lru_cache(maxsize=4)
def pen(angle):
    source = Image.open(PEN).convert("RGBA")
    scale = 380 / source.height
    size = (round(source.width * scale), 380)
    sprite = source.resize(size, Image.Resampling.LANCZOS)
    # Observed nib position in the approved 1069x1472 source.
    x, y = round(108 * scale), round(65 * scale)
    if angle == 90:
        return sprite.transpose(Image.Transpose.ROTATE_90), (y, size[0] - 1 - x)
    if angle == -90:
        return sprite.transpose(Image.Transpose.ROTATE_270), (size[1] - 1 - y, x)
    if angle == 180:
        return sprite.transpose(Image.Transpose.ROTATE_180), (size[0] - 1 - x, size[1] - 1 - y)
    return sprite, (x, y)


def stamp_pen(image, point, angle=0):
    # Choose an unmirrored orientation that fits between title and captions.
    # This avoids an upward-pointing wrist covering the headline on top edges.
    options = []
    for candidate in dict.fromkeys((angle, 0, 90, -90, 180)):
        sprite, nib = pen(candidate)
        left, top = round(point[0] - nib[0]), round(point[1] - nib[1])
        inside = max(0, min(left + sprite.width, image.width - 40) - max(left, 40)) * max(
            0, min(top + sprite.height, 885) - max(top, 280))
        options.append((sprite.width * sprite.height - inside, sprite, nib))
    _, sprite, nib = min(options, key=lambda item: item[0])
    left, top = round(point[0] - nib[0]), round(point[1] - nib[1])
    # Hard bounds also protect the text if a future path approaches either edge.
    crop_top = max(0, 280 - top)
    available = min(sprite.height, 885 - top)
    if available > crop_top:
        part = sprite.crop((0, crop_top, sprite.width, available))
        image.paste(part, (left, top + crop_top), part)


@lru_cache(maxsize=16)
def outline(rect):
    x0, y0, x1, y1 = rect
    corners = [(x0 + 20, y0), (x1 - 15, y0 + 2), (x1, y0 + 16),
               (x1 - 2, y1 - 17), (x1 - 20, y1), (x0 + 17, y1 - 2),
               (x0, y1 - 20), (x0 + 2, y0 + 18), (x0 + 20, y0)]
    return [corners]


def plan(scene):
    if "drawing_jobs" in scene:
        return scene["drawing_jobs"]
    a, jobs = scene["anchors"], []

    def region(start, duration, rect, angle=0):
        jobs.append(dict(kind="region", start=start, duration=duration, rect=rect,
                         paths=outline(tuple(rect)), angle=angle, color=INK))

    def writing(start, duration, value, xy, rect, color=BLUE, bg=PAPER, size=43,
                until=1e6, angle=90):
        jobs.append(dict(kind="writing", start=start, duration=duration, value=value,
                         xy=xy, rect=rect, color=color, bg=bg, size=size,
                         until=until, angle=angle))

    def stroke(start, duration, paths, color=BLUE, until=1e6, angle=90):
        jobs.append(dict(kind="stroke", start=start, duration=duration, paths=paths,
                         color=color, until=until, angle=angle))

    if scene["id"] == 1:
        region(.1, 2.2, (155, 300, 905, 795), 90)
        region(2.65, 2.1, (1015, 300, 1765, 795), -90)
        writing(a["真的停了吗"], 3, "停止 ≠ 退出", (225, 730), (195, 720, 870, 790), RED, "#fffcf5")
        stroke(a["传到工具那里"] + .1, .9, [[(917, 553), (995, 552), (980, 540)]], RED)
        writing(a["我是小电讲电路"], 3.2, "小电讲电路", (730, 818), (570, 805, 1450, 880))
    elif scene["id"] == 2:
        region(.1, 2.6, (155, 300, 1020, 795), 90)
        region(3, 2.1, (1135, 300, 1765, 795), -90)
        writing(a["异步生成器"], 3.2, "异步生成器", (195, 325), (180, 310, 1000, 380),
                "#a2c8da", INK, 39, angle=0)
        writing(a["它运行到 yield"], 2.2, "交出事件", (510, 817), (480, 803, 940, 880))
        stroke(a["它运行到 yield"] + 2.35, 1, [[(770, 848), (1020, 848), (1006, 837)]])
        writing(a["再要下一个"], 2.4, "继续执行", (1080, 817), (1040, 803, 1510, 880))
    else:
        pressure = a["界面处理得慢"]
        for start, x, angle in ((.1, 155, 90), (1.8, 765, 90), (3.5, 1375, -90)):
            region(start, 1.35, (x, 330, x + 390, 580), angle)
        writing(a["return 方法"], 1.4, "请求关闭", (220, 650), (180, 640, 1710, 704),
                bg="#ebe5d9", until=a["取消信号还得传下去"])
        ellipse = [(1560 + 175 * math.cos(i * math.tau / 64),
                    535 + 38 * math.sin(i * math.tau / 64)) for i in range(65)]
        stroke(a["打断不了"], 1.4, [ellipse], RED, pressure, -90)
        writing(a["取消信号还得传下去"], 2.3, "取消信号", (220, 650), (180, 640, 1710, 704),
                RED, "#ebe5d9", until=a["释放资源"])
        stroke(a["取消信号还得传下去"] + 2.45, .8,
               [[(560, 468), (745, 467), (728, 455)]], RED, pressure)
        stroke(a["取消信号还得传下去"] + 3.35, .8,
               [[(1170, 468), (1355, 467), (1338, 455)]], RED, pressure, -90)
        writing(a["释放资源"], 2.6, "清理完成", (220, 650), (180, 640, 1710, 704),
                BLUE, "#ebe5d9", until=pressure)
        writing(a["这叫背压"], 2.6, "背压有范围", (220, 650), (180, 640, 1710, 704),
                BLUE, "#ebe5d9")
        writing(a["容量上限"], 2.4, "容量上限", (220, 725), (180, 712, 1700, 790),
                RED, "#ebe5d9", size=39)
    return jobs


def apply_handdraw(image, scene, second):
    active_pen = None
    if scene["id"] == 2:
        ImageDraw.Draw(image).rectangle((480, 803, 1510, 880), fill=PAPER)
    for job in plan(scene):
        start, duration = job["start"], job["duration"]
        progress = (second - start) / duration
        if job["kind"] == "region":
            if progress >= 1.15:
                continue
            rect = job["rect"]
            original = image.crop(rect)
            ImageDraw.Draw(image).rectangle(rect, fill=PAPER)
            if progress > 1:
                image.paste(Image.blend(Image.new("RGB", original.size, PAPER), original,
                                       min(1, (progress - 1) / .15)), rect[:2])
        elif second < start or second >= job.get("until", 1e6):
            continue
        if progress < 0:
            continue
        if job["kind"] == "writing":
            ImageDraw.Draw(image).rectangle(job["rect"], fill=job["bg"])
            tip = write_text(image, job["value"], job["xy"], job["size"],
                             job["color"], min(1, progress))
        else:
            paths, tip = partial_paths(job["paths"], min(1, progress))
            draw = ImageDraw.Draw(image)
            for path in paths:
                draw.line(path, fill=job["color"], width=4, joint="curve")
        if 0 < progress < 1 and tip:
            active_pen = (tip, job["angle"])
    if active_pen:
        stamp_pen(image, *active_pen)
    return image
