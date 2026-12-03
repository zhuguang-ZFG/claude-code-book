"""Time-addressable emphasis and close-ups for tool-contract examples."""

import math

from PIL import Image, ImageDraw, ImageFilter

from .chat_pilot import BLUE, GREEN, RED, PAPER, text
from .contract_lesson import compose as base_compose
from .intro_lesson import moment
from .visual_episode import smooth

FOCUS = {
    1: [("string", (1400, 565))],
    3: [("alias", (1380, 415)), ("unknown", (1380, 615))],
    4: [("range", (1450, 590))],
    6: [("number", (430, 555)), ("rejected", (1000, 555)), ("rejected", (1570, 555))],
    7: [("missing", (430, 450)), ("extra", (1000, 450)), ("bounds", (1570, 450))],
    8: [("schema", (1390, 420)), ("business", (1390, 610))],
    9: [("deny", (550, 470)), ("allow", (1395, 470))],
    10: [("mutated", (1390, 420)), ("executed", (1570, 640))],
    11: [("entered", (1385, 415)), ("failed", (530, 590))],
}
FAULTS = {(3, "unknown"), (6, "rejected"), (7, "missing"), (7, "extra"), (7, "bounds"),
          (8, "business"), (9, "deny"), (11, "failed")}
ZOOMS = {
    3: ("unknown", (1050, 530, 1725, 695)),
    6: ("decimal", (400, 640, 1520, 790)),
    8: ("business", (1050, 530, 1735, 695)),
    11: ("failed", (180, 525, 890, 730)),
}


def focus_events(scene, t):
    return [(key, point, t - moment(scene, key)) for key, point in FOCUS.get(scene["id"], [])
            if 0 <= t - moment(scene, key) < 2.2]


def compose(scene, t, evidence):
    original = base_compose(scene, t, evidence)
    im = original.copy()
    area = (145, 305, 1785, 805)
    if 0 <= t < .65:
        p = smooth(min(1, t / .65))
        body = im.crop(area)
        translated = Image.new("RGB", body.size, PAPER)
        translated.paste(body, (round((1 - p) * 32), 0))
        im.paste(Image.blend(Image.new("RGB", body.size, PAPER), translated, p), area[:2])
    d = ImageDraw.Draw(im)
    count = len(scene["beats"])
    for i, beat in enumerate(scene["beats"]):
        x = 155 + i * 1610 / count
        d.rounded_rectangle((x, 286, x + 1610 / count - 9, 293), radius=3, fill=BLUE if beat["start"] <= t else "#e3ded3")
    current = [beat for beat in scene["beats"] if beat["start"] <= t]
    if current:
        d.rectangle((153, 216, 1250, 262), fill=PAPER)
        text(im, (155, 225), "正在核对：" + current[-1]["label"], 25, BLUE)
    events = focus_events(scene, t) if t < scene["writing_start"] else []
    if events:
        layer = Image.new("RGBA", im.size)
        pen = ImageDraw.Draw(layer)
        for key, (x, y), age in events:
            color = RED if (scene["id"], key) in FAULTS else GREEN
            rgb = tuple(int(color.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
            strength = math.sin(math.pi * age / 2.2)
            radius = 70 + age * 18
            pen.ellipse((x - radius, y - radius * .6, x + radius, y + radius * .6), outline=(*rgb, round(190 * strength)), width=5)
            for i in range(6):
                angle = age * 1.6 + i * .18
                px, py = x + radius * math.cos(angle), y + radius * .6 * math.sin(angle)
                pen.ellipse((px - 4, py - 4, px + 4, py + 4), fill=(*rgb, round((180 - i * 20) * strength)))
        crop = Image.alpha_composite(im.crop(area).convert("RGBA"), layer.filter(ImageFilter.GaussianBlur(.4)).crop(area)).convert("RGB")
        im.paste(crop, area[:2])
    zoom = ZOOMS.get(scene["id"])
    if zoom and t < scene["writing_start"]:
        key, region = zoom
        age = t - moment(scene, key)
        if 0 <= age < 3.7:
            strength = min(smooth(min(1, age / .5)), smooth(min(1, (3.7 - age) / .6)))
            panel = im.copy()
            panel.paste(Image.blend(im.crop(area), Image.new("RGB", (1640, 500), PAPER), .55), area[:2])
            detail = original.crop(region)
            scale = min(1240 / detail.width, 350 / detail.height)
            detail = detail.resize((round(detail.width * scale), round(detail.height * scale)), Image.Resampling.LANCZOS)
            x, y = (1920 - detail.width) // 2, 390
            ImageDraw.Draw(panel).rounded_rectangle((x - 12, y - 12, x + detail.width + 12, y + detail.height + 12), radius=18, fill="white", outline=BLUE, width=4)
            panel.paste(detail, (x, y))
            text(panel, (x, 335), "放大核对这一项", 28, BLUE, True)
            im = Image.blend(im, panel, strength)
    hold = scene["frames"] / 30 - scene["duration"]
    if hold >= 4 and t >= scene["duration"]:
        remaining = max(0, (scene["frames"] / 30 - t) / hold)
        ImageDraw.Draw(im).rounded_rectangle((150, 992, 150 + max(2, 1620 * remaining), 997), radius=2, fill=BLUE)
    im.paste(original.crop((0, 810, 1920, 985)), (0, 810))
    return im
