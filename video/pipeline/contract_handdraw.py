"""Narrated body drawings using the existing whiteboard skeleton tracer.

Each semantic change gets persistent ink, one moving pen and a protected caption
area. Raster glyph tracing is an effect, not standard Chinese stroke order.
"""

from collections import OrderedDict
from copy import deepcopy
import math

import cv2
import numpy as np
from PIL import Image, ImageDraw

from .chat_pilot import PAPER, BLUE, GREEN, RED, MUTED, finish, text
from .contract_lesson import background, draw
from .contract_fx import FOCUS, FAULTS, ZOOMS
from .handdraw_overlay import stamp_pen, write_text
from .intro_lesson import moment
from .lively_overlay import bulb
from .whiteboard_strokes import _zhang_suen_skeleton, trace_8connected

AREA = (145, 305, 1810, 805)
_PROGRAMS = OrderedDict()


def body_state(scene, evidence, index):
    """Render a semantic state with transient parcel movement at rest."""
    frozen = deepcopy(scene)
    for i, beat in enumerate(frozen["beats"]):
        beat["start"] = -10 if i <= index else 1e6
    image = Image.new("RGB", (1920, 1080), PAPER)
    draw(image, frozen, 0, evidence)
    return image.crop(AREA)


def trace_change(before, after):
    """Assign each changed ink pixel to its nearest ordered skeleton point."""
    old, new = np.asarray(before), np.asarray(after)
    changed = np.any(old != new, axis=2)
    if not changed.any():
        return None
    y, x = np.nonzero(changed)
    rect = (int(x.min()), int(y.min()), int(x.max()) + 1, int(y.max()) + 1)
    a, b, c, d = rect
    target = new[b:d, a:c].copy()
    delta = changed[b:d, a:c]
    paper = np.all(target == (246, 240, 228), axis=2)
    card = np.all(target == (255, 252, 245), axis=2)
    ink = ~(paper | card)
    new_ink = ink & delta
    if not new_ink.any():
        return None
    # Trace disconnected components separately: outlines first, glyphs in rows.
    count, labels, stats, _ = cv2.connectedComponentsWithStats(new_ink.astype(np.uint8), 8)
    components = sorted(range(1, count), key=lambda i: (stats[i, 1] // 24, stats[i, 0]))
    points = []
    skeleton = np.zeros(new_ink.shape, dtype=np.uint8)
    for component in components:
        xx, yy, width, height, _ = stats[component]
        mask = labels[yy:yy + height, xx:xx + width] == component
        skel = _zhang_suen_skeleton(mask)
        paths = trace_8connected(skel, min_points=2)
        covered = set()
        for path in paths:
            for px, py in path:
                if (px, py) not in covered:
                    points.append((a + xx + px, b + yy + py))
                    covered.add((px, py))
        for py, px in zip(*np.nonzero(skel)):
            if (int(px), int(py)) not in covered:
                points.append((a + xx + int(px), b + yy + int(py)))
        skeleton[yy:yy + height, xx:xx + width] |= skel.astype(np.uint8)
    if not points:
        raise ValueError("Changed ink has no drawing path")
    points = np.asarray(points, dtype=np.int32)
    _, nearest = cv2.distanceTransformWithLabels(1 - skeleton, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    times = np.zeros(int(nearest.max()) + 1, dtype=np.float32)
    for i, (px, py) in enumerate(points):
        times[nearest[py - b, px - a]] = (i + 1) / len(points)
    arrival = times[nearest]
    arrival[~new_ink] = np.inf
    # Clear changed old text to the nearest actual surface color, preserving all
    # unchanged pixels. This is only the blank surface; ink is never a wipe.
    _, nearest_surface = cv2.distanceTransformWithLabels(ink.astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    colors = np.zeros((int(nearest_surface.max()) + 1, 3), dtype=np.uint8)
    colors[nearest_surface[~ink]] = target[~ink]
    under = old[b:d, a:c].copy()
    under[delta] = target[delta]
    under[new_ink] = colors[nearest_surface[new_ink]]
    return {"rect": rect, "under": under, "target": target, "arrival": arrival,
            "points": points, "ink_pixels": int(new_ink.sum())}


def program(scene, evidence):
    key = (id(scene), id(evidence))
    cached = _PROGRAMS.get(key)
    if cached is not None and cached[0] is scene and cached[1] is evidence:
        _PROGRAMS.move_to_end(key)
        return cached[2]
    before = Image.new("RGB", (AREA[2] - AREA[0], AREA[3] - AREA[1]), PAPER)
    jobs = []
    events = [(.2, "opening", -1)] + [(beat["start"], beat["key"], i) for i, beat in enumerate(scene["beats"])]
    # The first spoken beat can precede 0.2 s; never draw an older state later.
    events[0] = (min(.2, max(0, events[1][0] - .1)), "opening", -1)
    for start, name, index in events:
        after = body_state(scene, evidence, index)
        trace = trace_change(before, after)
        if trace is not None:
            jobs.append({"key": name, "start": start, "before": before, "after": after, **trace})
        before = after
    for i, job in enumerate(jobs):
        boundary = jobs[i + 1]["start"] if i + 1 < len(jobs) else scene["writing_start"]
        desired = min(7., max(3.6, len(job["points"]) / 2400 + 1.5))
        job["duration"] = max(.05, min(desired, boundary - job["start"] - .12))
        job["end"] = job["start"] + job["duration"]
    _PROGRAMS[key] = (scene, evidence, jobs)
    while len(_PROGRAMS) > 16:
        _PROGRAMS.popitem(last=False)
    return jobs


def body_frame(scene, t, evidence):
    jobs = program(scene, evidence)
    active = [job for job in jobs if job["start"] <= t]
    if not active:
        return Image.new("RGB", (AREA[2] - AREA[0], AREA[3] - AREA[1]), PAPER), None
    job = active[-1]
    p = min(1., max(0., (t - job["start"]) / job["duration"]))
    if p >= 1:
        return job["after"].copy(), None
    result = job["before"].copy()
    pixels = job["under"].copy()
    visible = job["arrival"] <= p
    pixels[visible] = job["target"][visible]
    result.paste(Image.fromarray(pixels), job["rect"][:2])
    point = job["points"][max(0, min(len(job["points"]) - 1, math.floor(p * len(job["points"])) - 1))]
    tip = (int(point[0]) + AREA[0], int(point[1]) + AREA[1]) if p > 0 else None
    return result, tip


def completed_time(scene, evidence, key):
    return next((job["end"] for job in program(scene, evidence) if job["key"] == key), moment(scene, key))


def effects(image, scene, t, evidence):
    """Emphasis follows completed ink, so a close-up cannot hide the drawing."""
    if t >= scene["writing_start"]:
        return image
    for key, (x, y) in FOCUS.get(scene["id"], []):
        age = t - completed_time(scene, evidence, key)
        if 0 <= age < 1.5:
            color = RED if (scene["id"], key) in FAULTS else GREEN
            radius = 65 + 18 * math.sin(age * math.pi / 1.5)
            ImageDraw.Draw(image).ellipse((x - radius, y - radius * .6, x + radius, y + radius * .6), outline=color, width=4)
    zoom = ZOOMS.get(scene["id"])
    if zoom:
        key, region = zoom
        start = completed_time(scene, evidence, key) + .2
        next_start = min([job["start"] for job in program(scene, evidence) if job["start"] > start] + [scene["writing_start"]])
        length = min(3., next_start - start - .1)
        age = t - start
        if length >= 1 and 0 <= age < length:
            strength = min(1, age / .4, (length - age) / .4)
            enlarged = image.copy()
            enlarged.paste(Image.blend(image.crop(AREA), Image.new("RGB", (AREA[2] - AREA[0], AREA[3] - AREA[1]), PAPER), .55), AREA[:2])
            detail = image.crop(region)
            scale = min(1240 / detail.width, 350 / detail.height)
            detail = detail.resize((round(detail.width * scale), round(detail.height * scale)), Image.Resampling.LANCZOS)
            x, y = (1920 - detail.width) // 2, 390
            ImageDraw.Draw(enlarged).rounded_rectangle((x - 12, y - 12, x + detail.width + 12, y + detail.height + 12), radius=18, fill="white", outline=BLUE, width=4)
            enlarged.paste(detail, (x, y))
            text(enlarged, (x, 335), "画完这一项，再放大核对", 28, BLUE, True)
            image = Image.blend(image, enlarged, strength)
    return image


def writing_duration(scene):
    return min(6.2, max(.5, scene["duration"] - scene["writing_start"] - .3))


def compose(scene, t, evidence):
    image = background(scene["id"], scene["title"]).copy()
    body, tip = body_frame(scene, t, evidence)
    image.paste(body, AREA[:2])
    if tip is None:
        image = effects(image, scene, t, evidence)
    count = len(scene["beats"])
    pen = ImageDraw.Draw(image)
    for i, beat in enumerate(scene["beats"]):
        x = 155 + i * 1610 / count
        pen.rounded_rectangle((x, 286, x + 1610 / count - 9, 293), radius=3,
                              fill=BLUE if beat["start"] <= t else "#e3ded3")
    current = [beat for beat in scene["beats"] if beat["start"] <= t]
    if current:
        pen.rectangle((153, 216, 1250, 262), fill=PAPER)
        text(image, (155, 225), "正在核对：" + current[-1]["label"], 25, BLUE)
    if t >= scene["writing_start"]:
        p = min(1, (t - scene["writing_start"]) / writing_duration(scene))
        point = write_text(image, scene["story"]["takeaway"], (400, 818), 42, BLUE, p)
        if point and 0 < p < 1:
            tip = point
    if tip:
        stamp_pen(image, tip, angle=90)
    bulb(image, scene, t)
    finish(image, scene, t)
    ImageDraw.Draw(image).rectangle((145, 1005, 1800, 1058), fill=PAPER)
    text(image, (155, 1014), f"卷一 · 03A   {scene['id']:02d} / 14   离线教学实现 · 无真实模型调用", 23, MUTED)
    hold = scene["frames"] / 30 - scene["duration"]
    if hold >= 4 and t >= scene["duration"]:
        remaining = max(0, (scene["frames"] / 30 - t) / hold)
        ImageDraw.Draw(image).rounded_rectangle((150, 992, 150 + max(2, 1620 * remaining), 997), radius=2, fill=BLUE)
    return image
