"""Render a deterministic opening motion study from the approved local media.

Requires Pillow, numpy, OpenCV and ffmpeg. Run --samples before a full render.
The original narrated video and illustration annotations are never modified.
"""

import argparse
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[2] / "ch02"
ASSETS = ROOT / "assets/whiteboard"
ART = ASSETS / "agent-harness-ch02"
OUT = ROOT / "out/motion-pilot"
WIDTH, HEIGHT, FPS, FRAMES = 1920, 1080, 30, 1889
DURATION = FRAMES / FPS
PAPER = (246, 238, 221)
INK = (48, 48, 45)
MUTED = (116, 111, 100)
RED = (166, 72, 65)
BLUE = (65, 111, 134)
ORANGE = (183, 120, 58)
LINE = (220, 207, 184)
SHOTS = [
    (0, "片头：标题与心跳"),
    (6.873, "手绘进入：能跑、能停、能诊断"),
    (14.4, "局部推近：对话主循环"),
    (21.802, "提问：三种实现依次出现"),
    (33.5666666667, "揭晓：异步生成器"),
    (39.153, "动态演示：yield → 事件 → UI"),
    (48.299, "代码与事件同步高亮"),
    (56.625, "暂停、恢复与取消请求"),
]


@lru_cache(maxsize=48)
def font(size, bold=False, mono=False):
    name = "consola.ttf" if mono else "msyhbd.ttc" if bold else "msyh.ttc"
    return ImageFont.truetype(str(Path("C:/Windows/Fonts") / name), size)


def ease(value):
    value = max(0.0, min(1.0, value))
    return value * value * (3 - 2 * value)


def text(image, xy, value, size=42, color=INK, bold=False, anchor=None, mono=False):
    ImageDraw.Draw(image).text(xy, value, font=font(size, bold, mono), fill=color,
                               anchor=anchor, stroke_width=0)


def line(image, points, color=LINE, width=3):
    ImageDraw.Draw(image).line(points, fill=color, width=width, joint="curve")


def label(image, xy, value, color=BLUE, size=32):
    x, y = xy
    d = ImageDraw.Draw(image)
    tw = d.textlength(value, font=font(size, True))
    d.rounded_rectangle((x, y, x + tw + 42, y + 56), radius=14,
                        fill=tuple(round(c * .12 + b * .88) for c, b in zip(color, PAPER)))
    text(image, (x + 21, y + 8), value, size, color, True)


def transparent_art(filename, box):
    rgb = np.asarray(Image.open(ART / filename).convert("RGB").crop(box))
    # Keep the original ink and colored fills; remove only the uniform paper.
    bg = np.array((245, 235, 215))
    distance = np.max(np.abs(rgb.astype(float) - bg), axis=2)
    alpha = np.uint8(np.clip((distance - 14) / 35, 0, 1) * 255)
    rgba = np.dstack((rgb, alpha))
    return Image.fromarray(rgba)


HEART = transparent_art("scene-02-async-heart.png", (330, 333, 612, 580))
CHARIOT = transparent_art("scene-01-heartbeat.png", (425, 320, 1165, 680))


def paste_art(image, sprite, center, width):
    sprite = sprite.resize((int(width), int(width * sprite.height / sprite.width)),
                           Image.Resampling.LANCZOS)
    image.paste(sprite, (int(center[0] - sprite.width / 2),
                        int(center[1] - sprite.height / 2)), sprite)


def pulse(image, center, t, width=240):
    phase = t % 1.4 / 1.4
    bump = math.exp(-((phase - .12) / .09) ** 2)
    d = ImageDraw.Draw(image)
    for offset in (0, .5):
        p = (phase + offset) % 1
        r = int(width * (.48 + p * .25))
        color = tuple(int(a * (1 - p) * .28 + b * (1 - (1 - p) * .28))
                      for a, b in zip(RED, PAPER))
        d.ellipse((center[0] - r, center[1] - r,
                   center[0] + r, center[1] + r), outline=color, width=3)
    paste_art(image, HEART, center, width * (1 + .065 * bump))


def particle_path(image, points, phase, color=BLUE):
    line(image, points, LINE, 4)
    lengths = [math.dist(a, b) for a, b in zip(points, points[1:])]
    pos = (phase % 1) * sum(lengths)
    for a, b, length in zip(points, points[1:], lengths):
        if pos <= length:
            ratio = pos / length
            x, y = a[0] + (b[0] - a[0]) * ratio, a[1] + (b[1] - a[1]) * ratio
            d = ImageDraw.Draw(image)
            d.ellipse((x - 17, y - 17, x + 17, y + 17), fill=color)
            d.ellipse((x - 6, y - 6, x + 6, y + 6), fill=PAPER)
            break
        pos -= length


def seconds(value):
    h, m, s = value.replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def read_captions(duration=DURATION):
    cues = []
    source = ASSETS / "ch02-whiteboard-xiaodian-narrated-v1.srt"
    for block in re.split(r"\n\s*\n", source.read_text(encoding="utf-8-sig").strip()):
        rows = block.splitlines()
        start, end = map(seconds, rows[1].split(" --> "))
        if start < duration:
            cues.append((start, min(end, duration), "".join(rows[2:])))
    return cues


CAPTIONS = read_captions()


@lru_cache(maxsize=512)
def wrap(value, max_width, size):
    rows, row = [], ""
    for char in value:
        if font(size).getlength(row + char) > max_width:
            rows.append(row)
            row = ""
        row += char
    return rows + [row]


def chrome(image, t, captions=CAPTIONS, duration=DURATION):
    text(image, (126, 65), "驭者 / AGENT HARNESS", 28, MUTED, True)
    text(image, (1794, 65), "小电讲电路  ·  第 02 讲", 28, INK, anchor="ra")
    line(image, [(126, 122), (1794, 122)], LINE, 2)
    line(image, [(192, 910), (1728, 910)], LINE, 2)
    for start, end, caption in captions:
        if start <= t < end:
            rows = wrap(caption, 1536, 43)
            for index, row in enumerate(rows):
                text(image, (960, 939 + index * 56), row, 43, INK, anchor="ma")
            break
    ImageDraw.Draw(image).rectangle((126, 1044, 126 + 1668 * t / duration, 1048), fill=BLUE)


class DrawingClip:
    def __init__(self):
        self.cap = cv2.VideoCapture(str(ART / "scene-01-heartbeat-whiteboard.mp4"))
        if not self.cap.isOpened():
            raise RuntimeError("Missing original drawing clip")
        self.index, self.last = -1, None

    def at(self, second):
        target = min(1006, round(second * FPS))
        if target < self.index or target - self.index > 20:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, target)
            self.index = target - 1
        while self.index < target:
            ok, frame = self.cap.read()
            if not ok:
                raise RuntimeError(f"Cannot read source frame {target}")
            self.last = frame
            self.index += 1
        return Image.fromarray(cv2.cvtColor(self.last, cv2.COLOR_BGR2RGB))


def ui(image, xy, t, compact=False):
    x, y = xy
    d = ImageDraw.Draw(image)
    w, h = (450, 300) if compact else (480, 350)
    d.rounded_rectangle((x, y, x + w, y + h), radius=25, fill=(253, 249, 239), outline=LINE, width=3)
    text(image, (x + 28, y + 22), "UI  /  正在更新", 30, BLUE, True)
    line(image, [(x + 26, y + 77), (x + w - 26, y + 77)], LINE, 2)
    active = int(t / 1.6) % 3
    for i, name in enumerate(("收到事件", "显示进度", "继续接收")):
        color = BLUE if i == active else MUTED
        d.ellipse((x + 30, y + 105 + i * 58, x + 42, y + 117 + i * 58), fill=color)
        text(image, (x + 62, y + 91 + i * 58), name, 32, color, i == active)
    # A short border pulse marks arrival of the next event, not random motion.
    arrival = (t % 1.6) / 1.6
    if arrival < .18 and t > 1.6:
        strength = 1 - arrival / .18
        color = tuple(round(a * strength + b * (1 - strength)) for a, b in zip(BLUE, LINE))
        d.rounded_rectangle((x, y, x + w, y + h), radius=25, outline=color, width=5)


def compose(t, drawing, *, captions=CAPTIONS, duration=DURATION):
    image = Image.new("RGB", (WIDTH, HEIGHT), PAPER)
    d = ImageDraw.Draw(image)
    if t < 6.873:
        enter = ease(t / .8)
        dx = int((1 - enter) * -70)
        label(image, (192 + dx, 230), "对话循环", BLUE)
        text(image, (192 + dx, 341), "Agent 的心跳", 100, INK, True)
        text(image, (192 + dx, 490), "每一次产出，都让界面向前一步", 39, MUTED)
        line(image, [(192, 600), (192 + 630 * ease((t - .5) / 1.5), 600)], RED, 7)
        text(image, (192, 680), "从主循环，看到 Agent 如何运行", 36, MUTED)
        pulse(image, (1450, 480), t, 330)
        particle_path(image, [(1160, 725), (1280, 725), (1310, 680),
                              (1340, 755), (1380, 725), (1700, 725)], t / 2)
    elif t < 21.802:
        local = t - 6.873
        if t < 14.4:
            text(image, (192, 217), "一套能运行的系统", 59, INK, True)
            for i, (word, when) in enumerate((("能跑", 11.83), ("能停", 12.55), ("能诊断", 13.25))):
                y = 380 + i * 133
                active = t >= when
                text(image, (192, y), f"0{i + 1}", 30, BLUE if active else MUTED)
                text(image, (275, y - 12), word, 64, INK if active else MUTED, active)
                if active:
                    line(image, [(275, y + 78), (275 + 310 * ease((t - when) / .4), y + 78)], BLUE, 4)
            source = drawing.at(min(21.7, local * 3.3))
            crop = source.crop((390, 310, 1690, 1040)).resize((1040, 584), Image.Resampling.LANCZOS)
            # Fade the excerpt's paper into the editorial page at its edges.
            mask = Image.new("L", crop.size, 255)
            border = np.minimum.outer(np.minimum(np.arange(584), np.arange(584)[::-1]),
                                      np.minimum(np.arange(1040), np.arange(1040)[::-1]))
            mask = Image.fromarray(np.uint8(np.clip(border / 28, 0, 1) * 255))
            image.paste(crop, (770, 245), mask)
        else:
            label(image, (192, 225), "把镜头推向发动机", ORANGE)
            text(image, (192, 360), "对话", 100, INK, True)
            text(image, (192, 484), "主循环", 100, RED, True)
            text(image, (192, 660), "持续推进一次对话", 38, MUTED)
            zoom = 1 + .1 * ease((t - 14.4) / 5.7)
            paste_art(image, CHARIOT, (1290, 495), 900 * zoom)
            particle_path(image, [(880, 760), (1080, 760), (1135, 704),
                                  (1175, 800), (1225, 760), (1730, 760)], (t - 14.4) / 2.3, RED)
            if t > 18.416:
                label(image, (1140, 225), "Agent 的心跳", RED, 38)
    elif t < 33.5666666667:
        text(image, (192, 220), "在源码里，它会长什么样？", 71, INK, True)
        text(image, (192, 330), "跟着问题，找出主循环的形态", 35, MUTED)
        options = [("A", "回调地图", "callback", 26.711),
                   ("B", "Promise 链", ".then()", 27.95),
                   ("C", "异步生成器", "async function*", 29.25)]
        for i, (letter, name, code, when) in enumerate(options):
            x = 192 + i * 526
            appear = ease((t - (23.156 + i * .3)) / .55)
            if appear <= 0:
                continue
            y = 465 + int((1 - appear) * 80)
            active = when <= t < (options[i + 1][3] if i < 2 else 33.57)
            d.rounded_rectangle((x, y, x + 482, y + 320), 22,
                                fill=(251, 246, 233), outline=BLUE if active else LINE,
                                width=5 if active else 2)
            text(image, (x + 32, y + 27), letter, 38, BLUE if active else MUTED, True)
            text(image, (x + 32, y + 112), name, 48, INK, True)
            text(image, (x + 32, y + 223), code, 34, BLUE, mono=True)
    elif t < 39.153:
        label(image, (192, 230), "答案揭晓", BLUE)
        text(image, (192, 345), "异步生成器", 102, INK, True)
        text(image, (192, 490), "AsyncGenerator", 66, BLUE, True)
        line(image, [(192, 608), (192 + 770 * ease((t - 33.57) / .7), 608)], BLUE, 7)
        text(image, (192, 680), "把中间事件，一次次交给界面", 39, MUTED)
        pulse(image, (1450, 470), t - 33.57, 330)
    elif t < 48.299:
        text(image, (192, 210), "每一次 yield，界面就收到一次进展", 67, INK, True)
        text(image, (192, 320), "事件沿着主循环，持续流向 UI", 36, MUTED)
        pulse(image, (422, 575), t - 39.153, 270)
        text(image, (422, 785), "AsyncGenerator", 36, RED, True, "ma")
        pts = [(610, 560), (744, 560), (782, 485), (827, 620), (870, 560), (1220, 560)]
        particle_path(image, pts, (t - 39.153) / 1.6)
        label(image, (825, 420), "yield", BLUE, 40)
        text(image, (930, 720), "结构化事件", 38, BLUE, True, "ma")
        ui(image, (1250, 425), t - 39.153)
    elif t < 56.625:
        text(image, (192, 210), "读懂 async function*", 77, INK, True)
        text(image, (192, 317), "示意代码 · 产出事件后，调用方继续消费", 34, MUTED)
        d.rounded_rectangle((192, 420, 1120, 815), 22, fill=(44, 50, 53))
        text(image, (232, 450), "loop.js  /  示意", 28, (169, 182, 185))
        code = ["async function* loop() {", "  // …执行当前一步", "  yield event;", "}"]
        for i, value in enumerate(code):
            y = 520 + 66 * i
            if i == 2:
                active = .5 + .5 * math.sin((t - 48.299) * math.pi * 1.25)
                d.rounded_rectangle((218, y - 3, 1094, y + 58), 8,
                                    fill=(48, int(69 + active * 15), int(77 + active * 18)))
            text(image, (246, y), value, 43, (228, 231, 220), mono=(i != 1))
        particle_path(image, [(1138, 652), (1200, 652), (1200, 600), (1270, 600)],
                      (t - 48.299) / 1.6)
        ui(image, (1290, 465), t - 48.299, compact=True)
    else:
        text(image, (192, 210), "控制节奏，也要处理退出", 73, INK, True)
        pulse(image, (425, 530), min(t - 56.625, 1.6) if t < 59.2 else t, 265)
        states = [("暂停", 56.625), ("恢复", 59.2), ("取消请求", 61.0)]
        for i, (name, start) in enumerate(states):
            x = 780 + i * 334
            active = start <= t < (states[i + 1][1] if i < 2 else DURATION)
            color = RED if i == 2 else BLUE
            d.rounded_rectangle((x, 415, x + 290, 585), 22,
                                fill=color if active else (251, 246, 233), outline=LINE, width=2)
            text(image, (x + 145, 468), name, 49, PAPER if active else INK, True, "ma")
        text(image, (780, 677), "取消需要底层 I/O 响应信号并清理资源", 36, MUTED)
        text(image, (780, 746), "生成器本身不会自动终止所有后台工作", 33, MUTED)
    # Brief paper-colored horizontal reveals introduce new explanation shots.
    # Caption and channel branding are composited afterwards and remain stable.
    start = max(start for start, _ in SHOTS if start <= t)
    entrance = ease((t - start) / .32)
    if start > 0 and entrance < 1:
        image.paste(PAPER, (int(1920 * entrance), 150, 1920, 880))
    chrome(image, t, captions=captions, duration=duration)
    return image


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", action="store_true")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    cv2.setNumThreads(2)
    drawing = DrawingClip()
    samples = [3.5, 12.8, 20.5, 30.6, 36.4, 42.7, 52.0, 61.5]
    try:
        if args.samples:
            sheet = Image.new("RGB", (1280, 4 * 396), PAPER)
            for i, second in enumerate(samples):
                frame = compose(second, drawing)
                frame.save(OUT / f"sample-{i + 1:02d}.jpg", quality=94)
                x, y = i % 2 * 640, i // 2 * 396
                sheet.paste(frame.resize((640, 360), Image.Resampling.LANCZOS), (x, y))
                text(sheet, (x + 18, y + 364), f"{second:.1f} s", 22, MUTED)
            sheet.save(OUT / "contact-sheet.jpg", quality=95)
            print(f"SAMPLES={OUT}", flush=True)
            return
        output = OUT / "ch02-motion-pilot-v1.mp4"
        if output.exists():
            raise FileExistsError(f"Preserve previous review: {output}")
        temporary = OUT / "rendering.mp4"
        source = ASSETS / "ch02-whiteboard-xiaodian-narrated-v1.mp4"
        # Copy the approved AAC track; no additional gain or synthesized sound.
        cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
               "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", "1920x1080",
               "-framerate", str(FPS), "-i", "pipe:0", "-i", str(source),
               "-map", "0:v:0", "-map", "1:a:0", "-c:v", "libx264", "-preset", "fast",
               "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "copy", "-t", str(DURATION),
               "-movflags", "+faststart", str(temporary)]
        with (OUT / "render.log").open("w", encoding="utf-8") as log:
            process = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=log)
            try:
                for index in range(FRAMES):
                    frame = compose(index / FPS, drawing)
                    process.stdin.write(frame.tobytes())
                    if index % 150 == 0:
                        print(f"FRAME={index}/{FRAMES}", flush=True)
                process.stdin.close()
                if process.wait() != 0:
                    raise RuntimeError("ffmpeg failed; inspect render.log")
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait()
        temporary.replace(output)
        manifest = {"scope": "前两幕动效样片；不是全片发布版", "duration": DURATION,
                    "frames": FRAMES, "fps": FPS, "width": WIDTH, "height": HEIGHT,
                    "sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
                    "audio": "Approved v1 AAC copied without gain or time stretching",
                    "captionTiming": "Approved estimated timings; final cue clipped to pilot end",
                    "shots": [{"start": start, "title": title} for start, title in SHOTS]}
        (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"OUTPUT={output}", flush=True)
    finally:
        drawing.cap.release()


if __name__ == "__main__":
    main()
