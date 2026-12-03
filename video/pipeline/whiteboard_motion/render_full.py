"""Render the approved motion direction across the entire narrated episode."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess

import cv2
from PIL import Image

import render as pilot
from full_scenes import CAPTIONS, DURATION, FPS, FRAMES, OUT, OUTPUT, PLAN, SCENES, full_compose, text


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


def timeline():
    # ceil assigns the first frame at/after the authored beat to that scene.
    boundaries = [int(math.ceil(s["start"] * FPS - 1e-5)) for s in SCENES] + [FRAMES]
    return [(scene, boundaries[i], boundaries[i + 1]) for i, scene in enumerate(SCENES)]


def samples(drawing):
    records = []
    for scene, start, end in timeline():
        for index, beat in enumerate(scene["beats"]):
            next_beat = scene["beats"][index + 1] if index + 1 < len(scene["beats"]) else end / FPS
            second = min(beat + 1.7, (beat + next_beat) / 2)
            image = full_compose(second, drawing)
            filename = f"scene-{scene['id']:02d}-beat-{index + 1:02d}.jpg"
            image.save(OUT / filename, quality=93)
            records.append({"scene": scene["id"], "beat": index + 1, "time": second, "file": filename})
    for page in range((len(records) + 8) // 9):
        sheet = Image.new("RGB", (1920, 3 * 396), pilot.PAPER)
        for i, record in enumerate(records[page * 9:(page + 1) * 9]):
            image = Image.open(OUT / record["file"]).resize((640, 360), Image.Resampling.LANCZOS)
            x, y = i % 3 * 640, i // 3 * 396
            sheet.paste(image, (x, y))
            text(sheet, (x + 15, y + 365), f"{record['scene']:02d}.{record['beat']:02d} / {record['time']:.2f}s", 23, pilot.MUTED)
        sheet.save(OUT / f"contact-{page + 1:02d}.jpg", quality=95)
    (OUT / "sample-index.json").write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"SAMPLES={len(records)} OUTPUT={OUT}", flush=True)


def run_render(drawing):
    if OUTPUT.exists():
        raise FileExistsError(f"Preserve the previous render: {OUTPUT}")
    sources = [Path(__file__), Path(__file__).with_name("full_scenes.py"), Path(pilot.__file__),
               pilot.ROOT / "motion-pilot/full-storyboard.json",
               pilot.ASSETS / "ch02-whiteboard-xiaodian-narrated-v1.srt",
               pilot.ART / "scene-01-heartbeat-whiteboard.mp4", *sorted(pilot.ART.glob("scene-*.png"))]
    fingerprint = hashlib.sha256("".join(digest(p) for p in sources).encode()).hexdigest()[:16]
    parts = OUT / ("segments-" + fingerprint)
    parts.mkdir(exist_ok=True)
    rendered = []
    for scene, start, end in timeline():
        path = parts / f"scene-{scene['id']:02d}.mp4"
        if path.exists():
            info = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
                "-show_entries", "stream=nb_frames", "-of", "json", str(path)]))
            if int(info["streams"][0]["nb_frames"]) != end - start:
                raise RuntimeError(f"Incomplete cached segment: {path}")
            print(f"REUSE scene={scene['id']:02d}", flush=True)
        else:
            temp = parts / f"scene-{scene['id']:02d}-rendering.mp4"
            command = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "warning", "-f", "rawvideo",
                       "-pixel_format", "rgb24", "-video_size", "1920x1080", "-framerate", str(FPS),
                       "-i", "pipe:0", "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "18",
                       "-threads", "4", "-pix_fmt", "yuv420p", "-r", str(FPS),
                       "-video_track_timescale", "15360", str(temp)]
            with (parts / f"scene-{scene['id']:02d}.log").open("w", encoding="utf-8") as log:
                process = subprocess.Popen(command, stdin=subprocess.PIPE, stderr=log)
                try:
                    for index in range(start, end):
                        process.stdin.write(full_compose(index / FPS, drawing).tobytes())
                        if (index - start) % 300 == 0:
                            print(f"SCENE={scene['id']:02d}/21 FRAME={index}/{FRAMES}", flush=True)
                    process.stdin.close()
                    if process.wait() != 0:
                        raise RuntimeError(f"Scene {scene['id']} encoding failed")
                finally:
                    if process.poll() is None:
                        process.kill()
                        process.wait()
            temp.replace(path)
        rendered.append({"scene": scene["id"], "title": scene["title"], "startFrame": start,
                         "frames": end - start, "start": start / FPS, "file": path.name})
    concat = parts / "concat.txt"
    # MP4 edit-list durations can round to milliseconds. Explicit frame-based
    # durations prevent those small losses accumulating between scene clips.
    concat.write_text("ffconcat version 1.0\n" + "".join(
        f"file '{s['file']}'\nduration {s['frames'] / FPS:.9f}\n" for s in rendered), encoding="utf-8")
    source = pilot.ASSETS / "ch02-whiteboard-xiaodian-narrated-v1.mp4"
    temporary = OUT / "full-rendering.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(concat),
                    "-i", str(source), "-map", "0:v:0", "-map", "1:a:0", "-c", "copy",
                    "-movflags", "+faststart", "-t", str(DURATION), str(temporary)], check=True)
    temporary.replace(OUTPUT)
    for extension in ("srt", "vtt"):
        shutil.copy2(source.with_suffix("." + extension), OUTPUT.with_suffix("." + extension))
    manifest = {"title": "第 02 讲：对话循环 — Agent 的心跳", "brand": "小电讲电路",
                "scope": "完整 21 幕动效版", "approval": PLAN["approval"], "duration": DURATION,
                "fps": FPS, "frames": FRAMES, "width": 1920, "height": 1080,
                "sha256": digest(OUTPUT), "audioSourceSha256": digest(source),
                "audio": "Approved AAC copied; no retiming or gain changes", "captionCount": len(CAPTIONS),
                "sourceFingerprint": fingerprint, "concatTiming": "explicit frame-count durations", "scenes": rendered,
                "beats": [{"start": beat, "scene": s["id"]} for s in SCENES for beat in s["beats"]]}
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"OUTPUT={OUTPUT}", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", action="store_true")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    cv2.setNumThreads(2)
    drawing = pilot.DrawingClip()
    try:
        samples(drawing) if args.samples else run_render(drawing)
    finally:
        drawing.cap.release()


if __name__ == "__main__":
    main()
