"""Visual handoffs and gate movements after the narrated ink has settled."""

import math
from PIL import ImageDraw

from .chat_pilot import BLUE, GREEN, ORANGE, RED, WHITE, PAPER
from .tool_scope_fx import motion_slot
from .visual_episode import parcel, progress

FOCUS = {3: [("exclude", (1770, 405))], 4: [("reason", (1770, 675))],
         5: [("deny", (1770, 685))], 7: [("deny", (1520, 685))],
         8: [("compare", (1700, 770))], 9: [("scope", (1770, 675))]}
FAULTS = {(3, "exclude"), (4, "reason"), (5, "deny"), (7, "deny")}
ZOOMS = {4: ("reason", (1060, 595, 1750, 750)),
         5: ("compare", (175, 330, 1750, 750)),
         6: ("old", (1060, 415, 1750, 675))}
EVENTS = {
    1: ("execute", "parcel", "这次清单", (450, 675), (1490, 675), BLUE),
    2: ("scope", "parcel", "筛选条件", (450, 570), (1460, 570), ORANGE),
    3: ("request", "blocked", "reserve", (720, 535), (950, 535), RED),
    4: ("request", "blocked", "reserve", (700, 550), (970, 550), ORANGE),
    5: ("compare", "parcel", "核对清单", (470, 570), (1460, 570), BLUE),
    6: ("old", "snapshot", "独立快照", (190, 430), (1080, 430), GREEN),
    7: ("deny", "blocked", "要两本", (720, 540), (970, 540), RED),
    8: ("move", "books", "两本书", (660, 590), (1190, 590), GREEN),
    10: ("execute", "parcel", "逐项核对", (450, 675), (1490, 675), ORANGE),
    14: ("execute", "parcel", "实际记录", (450, 675), (1490, 675), BLUE),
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
    if 0 <= age < duration:
        paint_event(image, mode, title, origin, end, color, progress(age, 0, duration * .85))


def paint_event(image, mode, title, origin, end, color, p):
    d = ImageDraw.Draw(image)
    if mode == "books":
        # Move the two reserved books themselves, keeping exactly five visible.
        d.rectangle((1185, 585, 1325, 670), fill=PAPER)
        x = origin[0] + (end[0] - origin[0]) * p
        y = origin[1] - 25 * math.sin(p * math.pi)
        for i in range(2):
            left = x + i * 80
            d.rounded_rectangle((left, y, left + 50, y + 75), radius=5, fill=WHITE, outline=color, width=3)
            d.line((left + 10, y + 6, left + 10, y + 68), fill=color, width=2)
    elif mode == "snapshot":
        # Separate outlines emphasize two preserved snapshots, not a transfer.
        for x, y in (origin, end):
            span = 25 + round(55 * math.sin(p * math.pi))
            for dx, dy, sx, sy in ((-10, -10, 1, 1), (660, -10, -1, 1),
                                   (-10, 190, 1, -1), (660, 190, -1, -1)):
                d.line((x + dx, y + dy + sy * span, x + dx, y + dy,
                        x + dx + sx * span, y + dy), fill=color, width=4)
    else:
        amount = p if mode == "parcel" else min(p * 1.7, .70) - .12 * max(0., (p - .65) / .35)
        if mode == "blocked":
            x, y = end
            d.line((x, y - 40, x, y + 45), fill=RED, width=7)
        parcel(image, origin, end, amount, title, color)
