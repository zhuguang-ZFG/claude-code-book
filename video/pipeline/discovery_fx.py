"""Small teaching movements scheduled only after the visible ink has settled."""

import math
from PIL import ImageDraw

from .chat_pilot import BLUE, GREEN, ORANGE, RED, WHITE, PAPER, text
from .tool_scope_fx import motion_slot
from .visual_episode import parcel, progress

FOCUS = {4: [("found", (1770, 405))], 6: [("blocked", (1530, 660))],
         7: [("old", (870, 773))], 8: [("deny", (1770, 420))],
         9: [("empty", (1770, 405))], 10: [("units", (175, 735))]}
FAULTS = {(6, "blocked"), (8, "deny"), (9, "empty")}
ZOOMS = {2: ("schema", (1060, 330, 1760, 610)),
         5: ("schema", (1060, 315, 1760, 610)),
         6: ("old", (1060, 335, 1760, 575))}

EVENTS = {
    1: ("execute", "parcel", "定义", (470, 675), (1510, 675), BLUE),
    2: ("schema", "page", "参数页", (900, 650), (1020, 650), GREEN),
    3: ("deferred", "parcel", "discover", (500, 575), (1410, 575), BLUE),
    4: ("found", "search", "reserve", (875, 535), (1045, 535), BLUE),
    5: ("schema", "parcel", "完整定义", (460, 545), (1410, 545), GREEN),
    6: ("blocked", "blocked", "reserve", (760, 550), (1100, 550), RED),
    7: ("move", "parcel", "两本书", (730, 590), (1050, 590), GREEN),
    9: ("retry", "search", "预留", (880, 510), (1035, 510), GREEN),
    11: ("execute", "parcel", "核对记录", (400, 680), (1510, 680), ORANGE),
    14: ("execute", "parcel", "这次请求", (470, 675), (1510, 675), BLUE),
}


def motion(image, scene, t, evidence, completed):
    event = EVENTS.get(scene["id"])
    if event is None or t >= scene["writing_start"]:
        return
    key, mode, title, origin, end, color = event
    slot = motion_slot(scene, key, completed)
    if slot is None:
        return
    start, duration = slot
    age = t - start
    if not 0 <= age < duration:
        return
    p = progress(age, 0, duration * .85)
    paint_event(image, mode, title, origin, end, color, p)


def paint_event(image, mode, title, origin, end, color, p):
    """Draw an identifiable movement; no implied action before its recorded beat."""
    d = ImageDraw.Draw(image)
    if mode in {"parcel", "blocked"}:
        amount = p if mode == "parcel" else min(p * 1.7, .70) - .12 * max(0., (p - .65) / .35)
        if mode == "blocked":
            x, y = end
            d.line((x, y - 40, x, y + 45), fill=RED, width=7)
        parcel(image, origin, end, amount, title, color)
    elif mode == "search":
        x = origin[0] + (end[0] - origin[0]) * p
        y = origin[1] - 10 * math.sin(p * math.pi)
        d.ellipse((x - 30, y - 30, x + 30, y + 30), fill=PAPER, outline=color, width=5)
        d.line((x + 22, y + 22, x + 50, y + 50), fill=color, width=7)
        d.line((x - 13, y, x + 13, y), fill=color, width=3)
    elif mode == "page":
        x, y = origin
        width = 60 + 95 * abs(math.cos(p * math.pi))
        d.rectangle((x, y - 20, x + width, y + 75), fill=WHITE, outline=color, width=3)
        for row in range(3):
            d.line((x + 12, y + row * 22, x + width - 12, y + row * 22), fill=color, width=2)
        text(image, (x - 15, y + 80), title, 23, color)
