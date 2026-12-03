"""Render a three-scene conversational pilot against newly synthesized speech."""

from __future__ import annotations

import argparse
from functools import lru_cache
import html
import json
import math
from pathlib import Path
import subprocess
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .synthesize_narration import digest

W, H, FPS = 1920, 1080, 30
PAPER, INK = "#f6f0e4", "#222b32"
BLUE, ORANGE, RED, GREEN = "#286c8c", "#b87727", "#b54e43", "#397460"
MUTED, LINE, WHITE = "#666d70", "#d8d0c3", "#fffcf5"


@lru_cache(maxsize=32)
def font(size, bold=False, mono=False):
    name = "consola.ttf" if mono else "msyhbd.ttc" if bold else "msyh.ttc"
    windows_font = Path("C:/Windows/Fonts") / name
    try:
        return ImageFont.truetype(str(windows_font), size)
    except OSError:
        if mono:
            fallback = Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf")
        else:
            fallback_name = "NotoSansCJK-Bold.ttc" if bold else "NotoSansCJK-Regular.ttc"
            fallback = Path("/usr/share/fonts/opentype/noto") / fallback_name
        return ImageFont.truetype(str(fallback), size)


def text(im, xy, value, size=36, color=INK, bold=False, mono=False):
    ImageDraw.Draw(im).text(xy, value, font=font(size, bold, mono), fill=color)


def box(im, rect, fill=WHITE, outline=LINE, width=2, radius=18):
    ImageDraw.Draw(im).rounded_rectangle(rect, radius, fill=fill, outline=outline, width=width)


def arrow(im, a, b, color=BLUE, width=5):
    draw = ImageDraw.Draw(im)
    draw.line([a, b], fill=color, width=width)
    angle = math.atan2(b[1] - a[1], b[0] - a[0])
    draw.polygon([b, (b[0] - 18 * math.cos(angle - .5), b[1] - 18 * math.sin(angle - .5)),
                  (b[0] - 18 * math.cos(angle + .5), b[1] - 18 * math.sin(angle + .5))],
                 fill=color)


def normalized(value):
    return "".join(c for c in value if c.isalnum())


def anchor(record, phrase):
    target = normalized(record["text"]).index(normalized(phrase))
    cursor = 0
    for event in record["events"]:
        if event["type"] != "WordBoundary":
            continue
        count = len(normalized(html.unescape(event["text"])))
        if cursor <= target < cursor + count:
            return event["offset"] / 1e7
        cursor += count
    raise ValueError(f"Missing speech anchor: {phrase}")


def setup(root, handdrawn=False, lively=False, full=False, plain=False):
    full = full or plain
    recording = json.loads((root / "voice/recordings.json").read_text(encoding="utf-8"))
    count = 21 if full else 3
    if len(recording["scenes"]) != count or [s["id"] for s in recording["scenes"]] != list(range(1, count + 1)):
        raise ValueError(f"Expected {count} consecutive recorded scenes, starting at 1")
    lively = lively or full
    frame = 0
    for scene in recording["scenes"]:
        if plain:
            scene["plain"] = True
        audio = root / "voice" / scene["audio_file"]
        if digest(audio) != scene["audio_sha256"]:
            raise ValueError(f"Recording changed: {audio}")
        scene["start_frame"] = frame
        scene["frames"] = math.ceil((scene["duration"] + .4) * FPS)
        frame += scene["frames"]
    phrases = [
        ["你按了停止", "真的停了吗", "传到工具那里", "我是小电讲电路"],
        ["请求读文件", "异步生成器", "它运行到 yield", "更新界面", "再要下一个"],
        ["return 方法", "打断不了", "取消信号还得传下去", "响应这个信号",
         "释放资源", "界面处理得慢", "这叫背压", "自己的缓冲区", "容量上限"],
    ]
    for scene, anchors in zip(recording["scenes"][:3], phrases, strict=True):
        scene["anchors"] = {phrase: anchor(scene, phrase) for phrase in anchors}
    if full:
        from .warm_episode import attach

        for scene in recording["scenes"][3:]:
            attach(scene, anchor)
    for scene in recording["scenes"]:
        if full:
            scene["episode_total"] = count
        if handdrawn or lively:
            scene["handdrawn"] = True
        if lively:
            scene["lively"] = True
    recording["variant"] = "warm-full" if full else "lively" if lively else "handdrawn" if handdrawn else "pilot"
    if plain:
        recording["edition"] = "plain"
    recording["frames"] = frame
    return recording


@lru_cache(maxsize=6)
def background(scene_id, plain=False):
    im = Image.new("RGB", (W, H), PAPER)
    text(im, (135, 60), "小电讲电路", 29, BLUE, True)
    text(im, (1460, 65), "第 02 讲 · 口语样片", 24, MUTED)
    titles = ["按了停止，工具就停了吗？", "结果怎样一步步交到界面？", "取消和背压，各管哪一段？"]
    if plain:
        titles[2] = "屏幕不动了，工具也停了吗？"
    text(im, (155, 135), titles[scene_id - 1], 58, INK, True)
    text(im, (158, 225), "流程示意 · 非产品录屏", 24, MUTED)
    if scene_id == 1:
        box(im, (155, 300, 905, 795))
        box(im, (1015, 300, 1765, 795), INK, INK)
        text(im, (190, 327), "界面", 28, BLUE, True)
        text(im, (1050, 327), "后台工具", 28, "#a2c8da", True)
        box(im, (190, 390, 865, 477), "#e9eff0", "#e9eff0")
        text(im, (218, 408), "帮我读一下这个文件", 33)
        text(im, (200, 510), "正在读取 notes.md", 31, MUTED)
        text(im, (1055, 405), "$ read_file notes.md", 31, "#e8e5dc", mono=True)
        text(im, (1055, 477), "进程状态", 28, "#a0adb4")
        text(im, (1055, 643), "退出记录", 28, "#a0adb4")
        arrow(im, (920, 550), (994, 550))
    elif scene_id == 2:
        box(im, (155, 300, 1020, 795), INK, INK)
        box(im, (1135, 300, 1765, 795))
        text(im, (190, 325), "逐条报进度 · 动作示意" if plain else "生成器 · 示意代码",
             26, "#a2c8da", True)
        code = ["async function* events() {", '  yield {type: "reading"};',
                "  const result = await read();", '  yield {type: "result", result};', "}"]
        if plain:
            code = ["先交出进度：正在读文件", "yield → 交出一条，等下一次来取",
                    "接着读文件，等待内容回来", "再交出结果：读到了这些内容", "最后结束，说明停止原因"]
        for i, value in enumerate(code):
            text(im, (195, 405 + i * 62), value, 30, "#e8e5dc", mono=not plain)
        text(im, (1170, 325), "界面接收进度", 27, BLUE, True)
        text(im, (1175, 710), "调用方再来取下一个", 27, MUTED)
        arrow(im, (1135, 750), (1025, 750), ORANGE)
    else:
        labels = [(155, "界面", "发出取消请求"), (765, "主循环", "转交信号"),
                  (1375, "工具 / I/O", "响应后再清理")]
        if plain:
            labels = [(155, "界面", "发出停止通知"), (765, "中间程序", "把通知传下去"),
                      (1375, "干活的工具", "收到后停下并收尾")]
        for x, title, sub in labels:
            box(im, (x, 330, x + 390, 580))
            text(im, (x + 30, 358), "干活的工具" if plain and x == 1375 else title, 34, BLUE, True)
            text(im, (x + 30, 430), sub, 29)
        arrow(im, (560, 465), (745, 465))
        arrow(im, (1170, 465), (1355, 465))
        box(im, (155, 625, 1765, 795), "#ebe5d9", "#ebe5d9")
    return im


def moving_dot(im, a, b, fraction, color=BLUE):
    fraction = max(0, min(1, fraction))
    x, y = a[0] + (b[0] - a[0]) * fraction, a[1] + (b[1] - a[1]) * fraction
    ImageDraw.Draw(im).ellipse((x - 12, y - 12, x + 12, y + 12), fill=color)


def compose(scene, t):
    if "story" in scene:
        from .warm_episode import compose as episode_frame

        return finish(episode_frame(scene, t), scene, t)
    im = background(scene["id"], scene.get("plain", False)).copy()
    if scene.get("episode_total", 3) > 3:
        ImageDraw.Draw(im).rectangle((1430, 55, 1800, 107), fill=PAPER)
        text(im, (1460, 65), "第 02 讲 · 整集版", 24, MUTED)
    a = scene["anchors"]
    if scene.get("lively"):
        from .lively_overlay import apply_lively, ease_out, settle
    if scene["id"] == 1:
        stop = a["你按了停止"]
        stopped = t >= stop
        box(im, (200, 617, 440, 695), LINE if stopped else RED,
            LINE if stopped else RED)
        text(im, (235, 633), "已停止显示" if stopped else "停止", 31,
             INK if stopped else WHITE, True)
        length = 440 if stopped else 80 + min(t / max(stop, .1), 1) * 360
        box(im, (200, 566, 200 + length, 574), BLUE, BLUE, radius=4)
        text(im, (1055, 526), "退出待确认" if stopped else "正在运行", 43,
             "#e6ac69" if stopped else "#a6d0b3", True)
        text(im, (1055, 695), "尚未收到退出确认", 29, "#e8e5dc")
        if 0 <= t - stop < 1.1:
            radius = 15 + (t - stop) * 65
            ImageDraw.Draw(im).ellipse((420 - radius, 653 - radius, 420 + radius,
                                       653 + radius), outline=ORANGE, width=4)
        if -1 < t - stop < 1.1:
            x = 460 - min(1, max(0, t - stop + 1)) * 40
            ImageDraw.Draw(im).polygon([(x, 642), (x + 5, 679), (x + 16, 667),
                                        (x + 34, 667)], fill=WHITE, outline=INK, width=2)
        if stopped:
            text(im, (200, 735), "界面停止 ≠ 工具已退出", 29, RED, True)
        if t >= a["传到工具那里"]:
            moving_dot(im, (925, 550), (992, 550), (t - a["传到工具那里"]) / 1.5, ORANGE)
        if t >= a["我是小电讲电路"]:
            text(im, (590, 820), "沿着一次调用，看清继续与停止", 30, BLUE, True)
    elif scene["id"] == 2:
        first = a["它运行到 yield"]
        delivery = a["更新界面"]
        next_value = a["再要下一个"]
        if t < a["异步生成器"]:
            for i, title in enumerate(["模型请求", "读文件", "返回结果"]):
                box(im, (1165, 405 + i * 85, 1730, 474 + i * 85), "#e9eff0", "#e9eff0")
                text(im, (1190, 417 + i * 85), title, 30, BLUE)
        else:
            row = 1 if t < next_value else 3
            ImageDraw.Draw(im).rounded_rectangle((180, 400 + row * 62, 1000, 452 + row * 62),
                                                8, outline="#e6ac69", width=3)
            if t >= first:
                p = min(1, (t - first) / max(delivery - first, .5))
                if scene.get("lively"):
                    p = ease_out(p)
                x = 880 + 300 * p
                box(im, (x, 455, x + 500, 530), "#dce9ec", "#dce9ec")
                text(im, (x + 24, 472), "事件 01：正在读文件", 30, BLUE, True)
            if t >= next_value:
                offset = 42 * (1 - settle((t - next_value) / .65)) if scene.get("lively") else 0
                box(im, (1170, 560 + offset, 1730, 635 + offset), "#e8e0ce", "#e8e0ce")
                text(im, (1194, 577 + offset), "事件 02：文件内容", 30, ORANGE, True)
                moving_dot(im, (1130, 750), (1030, 750), min(1, (t - next_value) / 1.2), ORANGE)
        text(im, (500, 820), "交出事件 → 更新界面 → 请求下一个", 30, BLUE, True)
    else:
        cancel, response, cleanup = (a[key] for key in
                                    ("取消信号还得传下去", "响应这个信号", "释放资源"))
        pressure = a["界面处理得慢"]
        if t < pressure:
            states = ["等待请求", "等待请求", "操作进行中"]
            if t >= cancel:
                states = ["取消已发出", "传递取消", "等待响应"]
                moving_dot(im, (560, 465), (745, 465), (t - cancel) / 1.3, RED)
                moving_dot(im, (1170, 465), (1355, 465), (t - cancel - 1.3) / 1.3, RED)
            if t >= response:
                states[2] = "已响应取消"
            if t >= cleanup:
                states[2] = "清理后退出"
            if scene.get("plain"):
                states = ["屏幕显示已停", "通知正在传递", "工具已收到通知"] if t >= cancel else [
                    "显示读文件进度", "正在传递消息", "工具继续读文件"]
                if t >= response:
                    states[2] = "工具开始停止"
                if t >= cleanup:
                    states[2] = "收好尾，确认退出"
            for x, state in zip((185, 795, 1405), states):
                text(im, (x, 510), state, 28, GREEN if t >= cleanup else RED, True)
            if a["return 方法"] <= t < cancel:
                ImageDraw.Draw(im).rounded_rectangle((765, 330, 1155, 580), 18,
                                                      outline=ORANGE, width=4)
            if a["打断不了"] <= t < cancel:
                ImageDraw.Draw(im).rounded_rectangle((1375, 330, 1765, 580), 18,
                                                      outline=RED, width=4)
            line = ("return()：请求关闭生成器", "等待中的 Promise / 外部 I/O 仍需响应取消")
            if scene.get("plain"):
                line = ("请求结束报进度", "正在等待的网络或工具，还得收到停止通知")
            if t >= cleanup:
                line = ("finally：执行适用的清理代码", "确认操作退出，再检查资源释放")
                if scene.get("plain"):
                    line = ("工具收到通知，还要收尾", "比如关好打开的文件，再核对是否已经退出")
            text(im, (190, 650), line[0], 32, BLUE, True)
            text(im, (190, 715), line[1], 30)
        else:
            # Replace the cancellation lane with the pull chain and an independent queue.
            box(im, (150, 310, 1770, 605), PAPER, PAPER)
            for x, label in ((155, "界面：处理较慢"), (765, "生成器：停在 yield"),
                             (1375, "后台工具")):
                box(im, (x, 330, x + 390, 580))
                if scene.get("plain") and x == 765:
                    label = "等下一次来取"
                text(im, (x + 22, 375), label, 29, BLUE, True)
            text(im, (180, 470), "暂未请求下一个", 27, MUTED)
            text(im, (790, 470), "先停在交出消息这一步" if scene.get("plain") else "当前拉取链暂停", 27, RED)
            arrow(im, (745, 460), (560, 460), LINE)
            text(im, (1400, 470), "独立缓冲区", 27, ORANGE)
            n = min(6, int(max(0, t - a["自己的缓冲区"]) * .8) + 1)
            for i in range(6):
                age = t - a["自己的缓冲区"] - i / .8
                bounce = 13 * math.sin(math.pi * age / .55) if (
                    scene.get("lively") and 0 < age < .55) else 0
                box(im, (1405 + i * 48, 522 - bounce, 1442 + i * 48, 552 - bounce),
                    ORANGE if i < n else LINE, ORANGE if i < n else LINE, radius=4)
            text(im, (190, 650), "背压约束当前拉取链", 32, BLUE, True)
            text(im, (190, 715), "后台缓冲区仍需容量限制、截断或落盘", 30)
            text(im, (1405, 588), "容量仅为示意", 23, MUTED)
    if scene.get("handdrawn"):
        from .handdraw_overlay import apply_handdraw

        apply_handdraw(im, scene, t)
    if scene.get("lively"):
        apply_lively(im, scene, t)
    return finish(im, scene, t)


def finish(im, scene, t):
    cue = next((cue for cue in scene["cues"] if cue["start"] <= t < cue["end"] + .08), None)
    if cue:
        value = cue["text"].strip()
        size = 42
        while ImageDraw.Draw(im).textlength(value, font=font(size, True)) > 1460:
            size -= 1
        box(im, (185, 897, 1735, 978), INK, INK, radius=14)
        width = ImageDraw.Draw(im).textlength(value, font=font(size, True))
        text(im, ((W - width) / 2, 912), value, size, WHITE, True)
    text(im, (155, 1014), f"{scene['id']:02d} / {scene.get('episode_total', 3):02d}   {scene['title']}", 23, MUTED)
    return im


def timestamp(value):
    ms = round(value * 1000)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def mix_effects(root, data):
    with wave.open(str(root / "narration.wav")) as source:
        params = source.getparams()
        if (params.nchannels, params.sampwidth, params.framerate) != (1, 2, 48000):
            raise ValueError("Expected mono 48 kHz 16-bit narration")
        samples = np.frombuffer(source.readframes(params.nframes), dtype="<i2").astype(float) / 32768
    actions = [(1, "你按了停止", 530), (2, "它运行到 yield", 780),
               (2, "再要下一个", 950), (3, "取消信号还得传下去", 530),
               (3, "释放资源", 950)]
    if data.get("variant") == "warm-full":
        actions.extend((scene["id"], list(scene["anchors"])[1], 660)
                       for scene in data["scenes"][3:])
    ledger = []
    for scene_id, phrase, frequency in actions:
        scene = data["scenes"][scene_id - 1]
        second = scene["start_frame"] / FPS + scene["anchors"][phrase]
        offset = round(second * 48000)
        clock = np.arange(4320) / 48000
        tone = .035 * np.sin(2 * np.pi * frequency * clock) * np.exp(-clock * 65)
        samples[offset:offset + len(tone)] += tone[:len(samples) - offset]
        ledger.append({"time": second, "action": phrase, "frequency_hz": frequency})
    # Keep fixed headroom after adding sparse, authored UI ticks.
    peak = float(np.max(np.abs(samples)))
    gain = min(1.0, 10 ** (-1.5 / 20) / max(peak, 1e-9))
    with wave.open(str(root / "mix.wav"), "wb") as target:
        target.setparams(params)
        target.writeframes(np.round(samples * gain * 32767).astype("<i2").tobytes())
    return {"source": "Original procedural decaying sine UI ticks", "events": ledger,
            "mix_gain": gain, "music": "none"}


def samples(root, data):
    records = []
    for scene in data["scenes"]:
        points = [1.0, *[min(v + .7, scene["duration"] - .1) for v in scene["anchors"].values()]]
        if scene.get("lively"):
            from .lively_overlay import accent_times

            points.extend(accent_times(scene))
        if scene.get("handdrawn"):
            from .handdraw_overlay import plan

            points.extend(job["start"] + job["duration"] * fraction
                          for job in plan(scene) for fraction in (.3, .7))
            points = sorted({round(min(t, scene["duration"] - .1) * FPS) / FPS
                             for t in points})
        for i, t in enumerate(points):
            name = f"sample-{scene['id']:02d}-{i:02d}.jpg"
            compose(scene, t).save(root / name, quality=92)
            records.append({"scene": scene["id"], "time": t, "file": name})
    for page in range(math.ceil(len(records) / 6)):
        sheet = Image.new("RGB", (1280, 1122), PAPER)
        for i, item in enumerate(records[page * 6:page * 6 + 6]):
            im = Image.open(root / item["file"]).resize((640, 360))
            x, y = (i % 2) * 640, (i // 2) * 374
            sheet.paste(im, (x, y))
            ImageDraw.Draw(sheet).text((x + 8, y + 345), f"{item['scene']} / {item['time']:.2f}s",
                                       font=font(18), fill=BLUE)
        sheet.save(root / f"contact-{page + 1:02d}.jpg", quality=92)
    (root / "samples.json").write_text(json.dumps(records, indent=2), encoding="utf-8")
    print(f"SAMPLES {len(records)}", flush=True)


def render(root, data):
    target = root / ("ch02-xiaodian-plain-full-v4.mp4" if data.get("edition") == "plain"
                     else "ch02-xiaodian-warm-full-v3.mp4" if data.get("variant") == "warm-full"
                     else f"ch02-chat-v2-{data.get('variant', 'pilot')}.mp4")
    if target.exists():
        raise FileExistsError(target)
    tracks = []
    for scene in data["scenes"]:
        wav = root / f"scene-{scene['id']:02d}.wav"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i",
                        str(root / "voice" / scene["audio_file"]), "-af",
                        f"aresample=48000,apad,atrim=end={scene['frames'] / FPS:.9f}",
                        "-ac", "1", "-c:a", "pcm_s16le", str(wav)], check=True)
        tracks.append(wav)
    concat = root / "audio-concat.txt"
    concat.write_text("".join(f"file '{track.name}'\n" for track in tracks), encoding="utf-8")
    narration = root / "narration.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i",
                    str(concat), "-af", "loudnorm=I=-16:TP=-1.5:LRA=9", "-ar", "48000",
                    "-c:a", "pcm_s16le", str(narration)], check=True)
    effects = mix_effects(root, data)
    temp = root / "rendering.mp4"
    command = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pixel_format", "rgb24",
               "-video_size", "1920x1080", "-framerate", str(FPS), "-i", "pipe:0",
               "-i", str(root / "mix.wav"), "-c:v", "libx264", "-preset", "fast", "-crf", "18",
               "-threads", "4", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
               "-movflags", "+faststart", str(temp)]
    with (root / "render.log").open("w") as log:
        proc = subprocess.Popen(command, stdin=subprocess.PIPE, stderr=log)
        try:
            for scene in data["scenes"]:
                for frame in range(scene["frames"]):
                    proc.stdin.write(compose(scene, frame / FPS).tobytes())
                    if frame % 600 == 0:
                        print(f"SCENE {scene['id']} FRAME {frame}/{scene['frames']}", flush=True)
            proc.stdin.close()
            if proc.wait() != 0:
                raise RuntimeError("Render failed; see render.log")
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
    temp.replace(target)
    cues = []
    for scene in data["scenes"]:
        for cue in scene["cues"]:
            start = scene["start_frame"] / FPS
            cues.append({"start": start + cue["start"], "end": start + cue["end"],
                         "text": cue["text"]})
    target.with_suffix(".srt").write_text("\n".join(
        f"{i + 1}\n{timestamp(c['start'])} --> {timestamp(c['end'])}\n{c['text']}\n"
        for i, c in enumerate(cues)), encoding="utf-8")
    data.update({"video_sha256": digest(target), "narration_sha256": digest(narration),
                 "mix_sha256": digest(root / "mix.wav"), "effects": effects,
                 "renderer_sha256": digest(Path(__file__)), "duration": data["frames"] / FPS,
                 "fps": FPS, "output": target.name, "captions": len(cues),
                 "review_status": "technical-validation-pending; subjective-listening-pending"})
    if data.get("variant") in ("handdrawn", "lively", "warm-full"):
        from .handdraw_overlay import FONT, PEN

        sources = [PEN, FONT, Path(__file__).with_name("handdraw_overlay.py"),
                   Path(__file__).with_name("whiteboard_strokes.py")]
        if data["variant"] in ("lively", "warm-full"):
            sources.append(Path(__file__).with_name("lively_overlay.py"))
        if data["variant"] == "warm-full":
            from .warm_episode import PLAIN_STORY, STORY

            sources.extend([Path(__file__).with_name("warm_episode.py"),
                            PLAIN_STORY if data.get("edition") == "plain" else STORY])
        data["handdraw_sources"] = {str(path): digest(path) for path in sources}
    (root / "manifest.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                                        encoding="utf-8")
    print(f"RENDERED {target} ({data['duration']:.2f}s)", flush=True)


def verify(root):
    import av

    data = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    path = root / data["output"]
    count, errors, sample_errors = 0, [], []
    samples = json.loads((root / "samples.json").read_text(encoding="utf-8"))
    wanted = {}
    for item in samples:
        scene = data["scenes"][item["scene"] - 1]
        frame = round(item["time"] * FPS)
        wanted[scene["start_frame"] + frame] = (scene, frame / FPS)
    with av.open(str(path)) as container:
        for frame in container.decode(video=0):
            if abs(float(frame.pts * frame.time_base) - count / FPS) > .001:
                errors.append(count)
            if count in wanted:
                expected = compose(*wanted[count])
                diff = float(np.abs(np.asarray(frame.to_image()).astype(float) -
                                    np.asarray(expected).astype(float)).mean())
                sample_errors.append(diff)
            count += 1
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "null", "-"], check=True)
    audio = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams",
                                               "-of", "json", str(path)]))
    streams = audio["streams"]
    video, sound = next(s for s in streams if s["codec_type"] == "video"), next(
        s for s in streams if s["codec_type"] == "audio")
    decoded = np.frombuffer(subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ar", "48000", "-ac", "1",
        "-f", "f32le", "-"],), dtype="<f4")
    with wave.open(str(root / "mix.wav")) as source:
        expected_audio = np.frombuffer(source.readframes(source.getnframes()), dtype="<i2") / 32768
    shared = min(len(decoded), len(expected_audio))
    correlation = float(np.corrcoef(decoded[:shared], expected_audio[:shared])[0, 1])
    checks = {"fingerprint": digest(path) == data["video_sha256"],
              "all_frames_decoded": count == data["frames"], "timestamps": not errors,
              "samples": len(sample_errors) == len(wanted) and max(sample_errors) < 4,
              "size": (video["width"], video["height"]) == (W, H),
              "audio_duration": abs(float(sound["duration"]) - data["duration"]) < .1,
              "audio_content": correlation > .98 and abs(len(decoded) - len(expected_audio)) < 2048,
              "mix_fingerprint": digest(root / "mix.wav") == data["mix_sha256"],
              "narration_fingerprint": digest(root / "narration.wav") == data["narration_sha256"]}
    if data.get("variant") in ("handdrawn", "lively", "warm-full"):
        checks["handdraw_sources"] = all(Path(p).is_file() and digest(Path(p)) == sha
                                        for p, sha in data["handdraw_sources"].items())
    report = {"checks": checks, "frames": count, "sample_count": len(sample_errors),
              "audio_correlation": correlation,
              "max_mean_pixel_error": max(sample_errors),
              "limitations": "Provider timing; not forced alignment. Subjective listening pending."}
    (root / "validation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2), flush=True)
    if not all(checks.values()):
        raise RuntimeError("Pilot validation failed")
    data["review_status"] = "technical-validated; subjective-listening-pending"
    (root / "manifest.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                                        encoding="utf-8")


def review(root):
    data = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    navigation = "".join(
        f'<button data-time="{scene["start_frame"] / FPS:.6f}">'
        f'{scene["id"]:02d} · {html.escape(scene["title"])}</button>'
        for scene in data["scenes"])
    template = Path(__file__).resolve().parents[1] / "ch02/motion-pilot/chat-review.template.html"
    page = template.read_text(encoding="utf-8").replace("{{NAV}}", navigation).replace(
        "{{DURATION}}", f"{data['duration']:.2f}").replace("{{CAPTIONS}}", str(data["captions"]))
    page = page.replace("{{VIDEO}}", html.escape(data["output"], quote=True)).replace(
        "{{SRT}}", html.escape(Path(data["output"]).with_suffix(".srt").name, quote=True))
    styles = {"handdrawn": "手绘连线、逐字落笔，配合按钮和事件动画。",
              "lively": "小灯泡陪你看流程，笔尖写重点，事件卡片接力。旁白也换成了更从容的聊天稿。",
              "warm-full": "21 幕整集：跟着读文件，看清事件、历史、工具、恢复与退出。小电陪你慢慢看，重点用笔写出来。"}
    page = page.replace("{{STYLE}}", styles.get(data.get("variant"), "按钮、事件和流程动画。"))
    if data.get("edition") == "plain":
        page = page.replace(styles["warm-full"],
                            "跟着一次读文件，先看程序做了什么，再认识代码里的名字。中文图解配合手写重点。")
    identity = data["scenes"][0]["identity"]
    for key in ("voice", "rate", "pitch"):
        page = page.replace("{{" + key.upper() + "}}", html.escape(identity[key]))
    if data.get("variant") == "warm-full":
        page = page.replace("新版前三幕", "新版整集").replace("新版口语样片", "温暖口播整集")
        page = page.replace("保存样片", "保存整集")
        page = page.replace("本页为前三幕样片，整集 v2 尚未制作。",
                            "本页包含 21 幕整集。自动技术检查通过后仍需主观审片。")
        page = page.replace("</style>", "nav{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr))}</style>")
        chapters = "\n".join(f"{timestamp(scene['start_frame'] / FPS).split(',')[0]} {scene['title']}"
                             for scene in data["scenes"])
        (root / "chapters.txt").write_text(chapters + "\n", encoding="utf-8")
        if data.get("edition") == "plain":
            page = page.replace("温暖口播整集", "通俗讲解整集")
    (root / "index.html").write_text(page, encoding="utf-8")
    print(f"REVIEW {root / 'index.html'}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--samples", action="store_true")
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--review", action="store_true")
    parser.add_argument("--handdrawn", action="store_true",
                        help="Add the branded pen, continuous strokes and handwritten keywords")
    parser.add_argument("--lively", action="store_true",
                        help="Keep handwriting and add speech-timed character and motion accents")
    parser.add_argument("--full", action="store_true", help="Render all 21 warm narrated scenes")
    parser.add_argument("--plain", action="store_true", help="Render the 21-scene plain-language edition")
    args = parser.parse_args()
    if args.review:
        review(args.root)
    elif args.verify:
        verify(args.root)
    else:
        data = setup(args.root, handdrawn=args.handdrawn, lively=args.lively, full=args.full,
                     plain=args.plain)
        samples(args.root, data)
        if not args.samples:
            render(args.root, data)


if __name__ == "__main__":
    main()
