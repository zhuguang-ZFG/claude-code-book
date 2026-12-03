"""Deterministic focus, trails and transitions, preserving handwriting and captions."""

import math

from PIL import Image, ImageDraw, ImageFilter

from .chat_pilot import BLUE, GREEN, RED, PAPER, text
from .diagnosis_lesson import compose as base_compose, request_panel
from .intro_lesson import moment
from .visual_episode import smooth

FOCUS = {
    3: [("request", (290, 405)), ("policy", (560, 405)), ("execute", (830, 405)),
        ("return", (1100, 405)), ("second", (1370, 405)), ("done", (1640, 405))],
    5: [("returned", (1375, 565))],
    6: [("deny", (510, 415)), ("second", (1360, 490))],
    7: [("history", (530, 490)), ("request", (1390, 490)), ("boundary", (975, 510))],
    8: [("execute", (830, 405)), ("lost", (1100, 405)), ("unknown", (1460, 765))],
    9: [("first", (540, 405)), ("second", (1380, 405)), ("ledger", (980, 570))],
    10: [("unknown", (1485, 525))],
    11: [("fresh", (1380, 415)), ("fixed", (1380, 580))],
}
FAULTS = {(5, "returned"), (6, "deny"), (7, "boundary"), (8, "lost"), (10, "unknown")}
# Enlarge the evidence region briefly; original layout returns before handwriting.
ZOOMS = {7: ("inspect", (1040, 330, 1740, 650)),
         8: ("missing", (870, 520, 1780, 725)),
         10: ("unknown", (1220, 420, 1750, 630))}


def pulse_age(scene, t, key):
    return t - moment(scene, key)


def focus_events(scene, t):
    return [(key, point, pulse_age(scene, t, key)) for key, point in FOCUS.get(scene["id"], [])
            if 0 <= pulse_age(scene, t, key) < 2.4]


def composite_region(im, layer, region=(145, 305, 1785, 805)):
    crop = Image.alpha_composite(im.crop(region).convert("RGBA"), layer.crop(region)).convert("RGB")
    im.paste(crop, region[:2])


def compose(scene, t, evidence):
    original = base_compose(scene, t, evidence)
    im = original.copy()
    # A single entrance sweep and short slide, never a flashing full-frame cut.
    if 0 <= t < .72:
        p = smooth(min(1, t / .72))
        body = im.crop((145, 305, 1785, 805))
        reveal = Image.new("RGB", body.size, PAPER)
        reveal.paste(body, (round((1 - p) * 32), 0))
        reveal = Image.blend(Image.new("RGB", body.size, PAPER), reveal, p)
        im.paste(reveal, (145, 305))
    d = ImageDraw.Draw(im)
    count = len(scene["beats"])
    for i, beat in enumerate(scene["beats"]):
        x = 155 + i * 1610 / count
        end = x + 1610 / count - 9
        d.rounded_rectangle((x, 286, end, 293), radius=3,
                            fill=BLUE if beat["start"] <= t else "#e3ded3")
    current = [beat for beat in scene["beats"] if beat["start"] <= t]
    if current:
        d.rectangle((153, 216, 1250, 262), fill=PAPER)
        text(im, (155, 225), "正在核对：" + current[-1]["label"], 25, BLUE)
    # Transient rings and particle trails draw attention to the narrated boundary.
    events = focus_events(scene, t) if t < scene["writing_start"] else []
    if events:
        layer = Image.new("RGBA", im.size)
        ld = ImageDraw.Draw(layer)
        for key, (x, y), age in events:
            color = RED if (scene["id"], key) in FAULTS else GREEN
            rgb = tuple(int(color.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
            strength = math.sin(math.pi * age / 2.4) ** .8
            radius = 72 + 42 * smooth(age / 2.4)
            ld.ellipse((x - radius, y - radius * .65, x + radius, y + radius * .65),
                       outline=(*rgb, round(190 * strength)), width=5)
            for j in range(7):
                angle = age * 1.5 + j * .17
                px, py = x + radius * math.cos(angle), y + radius * .65 * math.sin(angle)
                size = 4 + (6 - j) * .4
                ld.ellipse((px - size, py - size, px + size, py + size), fill=(*rgb, round((180 - j * 18) * strength)))
            if (scene["id"], key) in FAULTS:
                ld.line((x - 110, y + 77, x + 110, y + 77), fill=(*rgb, round(170 * strength)), width=6)
        composite_region(im, layer.filter(ImageFilter.GaussianBlur(.45)))
    if t < scene["writing_start"]:
        # Follow the normal-route events with a moving signal between adjacent nodes.
        if scene["id"] == 3:
            ordered = FOCUS[3]
            for i in range(1, len(ordered)):
                key, destination = ordered[i]
                age = pulse_age(scene, t, key)
                if 0 <= age < 1.5:
                    source = ordered[i - 1][1]
                    for j in range(9):
                        p = max(0, min(1, age / 1.5 - j * .035))
                        x = source[0] + (destination[0] - source[0]) * p
                        y = 480 + 20 * math.sin(math.pi * p)
                        radius = max(2, 8 - j * .65)
                        ImageDraw.Draw(im).ellipse((x - radius, y - radius, x + radius, y + radius), fill=BLUE)
        zoom = ZOOMS.get(scene["id"])
        if zoom:
            key, area = zoom
            age = pulse_age(scene, t, key)
            if 0 <= age < 3.7:
                strength = min(smooth(min(1, age / .5)), smooth(min(1, (3.7 - age) / .6)))
                panel = im.copy()
                panel.paste(Image.blend(panel.crop((145, 305, 1785, 805)), Image.new("RGB", (1640, 500), PAPER), .55), (145, 305))
                detail_source = original
                if scene["id"] == 7:
                    detail_source = Image.new("RGB", im.size, PAPER)
                    request_panel(detail_source, 1050, 350, "实际第二次请求", evidence["cases"]["drop"]["requests"][1])
                detail = detail_source.crop(area)
                scale = min(1240 / detail.width, 395 / detail.height)
                detail = detail.resize((round(detail.width * scale), round(detail.height * scale)), Image.Resampling.LANCZOS)
                x, y = (1920 - detail.width) // 2, 350
                pd = ImageDraw.Draw(panel)
                pd.rounded_rectangle((x - 12, y - 12, x + detail.width + 12, y + detail.height + 12), radius=18, fill="white", outline=BLUE, width=4)
                panel.paste(detail, (x, y))
                text(panel, (x, 310), "放大看这份记录", 26, BLUE, True)
                im = Image.blend(im, panel, strength)
    # A quiet progress cue during the supplied prediction/exercise hold.
    hold = scene["frames"] / 30 - scene["duration"]
    if hold >= 4 and t >= scene["duration"]:
        remaining = max(0, (scene["frames"] / 30 - t) / hold)
        ImageDraw.Draw(im).rounded_rectangle((150, 992, 150 + max(2, 1620 * remaining), 997), radius=2, fill=BLUE)
    # Fixed subtitle and handwriting regions are copied exactly from the base frame.
    im.paste(original.crop((0, 810, 1920, 985)), (0, 810))
    return im
