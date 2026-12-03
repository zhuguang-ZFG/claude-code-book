"""03B emphasis and card movement after the pen has finished each drawing."""

import math
from PIL import ImageDraw
from .chat_pilot import BLUE, GREEN, ORANGE, RED
from .visual_episode import parcel, progress

FOCUS = {5: [("result", (1410, 424))], 6: [("deny", (1510, 425))],
         7: [("result", (1395, 425))], 8: [("result", (960, 750))],
         9: [("failed", (1510, 425))], 11: [("copy", (515, 660))]}
FAULTS = {(5, "result"), (6, "deny"), (9, "failed")}
ZOOMS = {3: ("offered", (1050, 330, 1750, 580)),
         7: ("result", (1030, 340, 1760, 520)),
         11: ("copy", (170, 590, 860, 740))}


def motion_slot(scene, key, completed):
    """Find a visible pause after this drawing, never collide with a later pen."""
    candidates = []
    for i, beat in enumerate(scene["beats"]):
        start = max(completed(key), completed(beat["key"])) + .05
        end = scene["beats"][i + 1]["start"] if i + 1 < len(scene["beats"]) else scene["writing_start"]
        length = min(2.4, end - start - .05)
        if length >= 1.2:
            candidates.append((start, length))
    return next((slot for slot in candidates if slot[1] >= 2.39),
                max(candidates, key=lambda slot: slot[1], default=None))


def motion(image, scene, t, evidence, completed):
    if t >= scene["writing_start"]:
        return
    event = {1: ("offered", (490, 570), (970, 570), "工具定义", BLUE),
             2: ("permission", (980, 570), (1510, 570), "调用单", ORANGE),
             3: ("offered", (480, 570), (1380, 570), "stock", BLUE),
             4: ("call", (940, 535), (1190, 535), "reserve?", ORANGE),
             6: ("deny", (990, 550), (1430, 550), "调用单", RED),
             8: ("move", (700, 590), (1080, 590), "两本书", GREEN),
             11: ("new", (730, 570), (1400, 570), "reserve", GREEN)}.get(scene["id"])
    if event:
        key, start, end, title, color = event
        slot = motion_slot(scene, key, completed)
        if slot is not None:
            beginning, duration = slot
            age = t - beginning
            if 0 <= age < duration:
                parcel(image, start, end, progress(age, 0, duration * .85), title, color)
    if scene["id"] in (5, 6, 7, 9):
        key = {5: "guard", 6: "deny", 7: "scope", 9: "failed"}[scene["id"]]
        age = t - completed(key)
        if 0 <= age < 2.5:
            x, y = 1730, 745
            radius = 15 + 4 * math.sin(age * math.pi * 2)
            color = ORANGE if scene["id"] == 7 else RED
            ImageDraw.Draw(image).ellipse((x-radius, y-radius, x+radius, y+radius), outline=color, width=4)
