"""Render, package and verify 03E using the existing narration and audio tools."""

import argparse
from fractions import Fraction
import html
import json
from pathlib import Path
import subprocess
import sys
import wave
import zipfile

import av
import numpy as np
from PIL import Image

from .build_filtering_lesson import loudness_report, normalize_audio
from .chat_pilot import BLUE, FPS, INK, ORANGE, PAPER, text, timestamp
from .command_lesson import Artwork, SIZE, folder
from .handdraw_overlay import FONT, PEN
from .intro_lesson import attach
from .synthesize_narration import digest
from .visual_showcase import executable

ROOT = Path(__file__).resolve().parents[2]
LESSON = ROOT / "video/series/lessons/vol01-03e"
OUTPUT = ROOT / "video/ch03/out/vol01-03e-v1"
STEM = "xiaodian-vol01-03e"
HAND_CREDIT = PEN.with_name("LICENSE-drawing-hand.txt")
CHAPTER = next(ROOT.glob("*/03-工具系统-Agent的双手.md"))
COURSE_FILES = ("exercise.py", "ledger.py", "test_exercise.py", "README.md",
                "script.md", "storyboard.json", "source-notes.md")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def setup(output):
    draft_path = output / "narration/manifest.json"
    draft = read_json(draft_path)
    recordings = read_json(output / "voice/recordings.json")
    spec = read_json(LESSON / "storyboard.json")
    if (draft["source_sha256"] != digest(LESSON / "script.md") or
            recordings["source_manifest_sha256"] != digest(draft_path)):
        raise ValueError("Recorded narration is no longer linked to the script")
    count = len(spec["scenes"])
    total, scenes = 0, []
    for i, (part, record, story) in enumerate(zip(draft["scenes"], recordings["scenes"],
                                                 spec["scenes"], strict=True), 1):
        identity = record["identity"]
        if (part["id"] != i or record["id"] != i or story["id"] != i or
                identity["voice"] != "zh-CN-YunxiNeural" or identity["rate"] != "-5%" or
                identity["text_sha256"] != part["text_sha256"] or
                digest(output / "narration" / part["text_file"]) != part["text_sha256"] or
                (output / "narration" / part["text_file"]).read_text(encoding="utf-8").strip() != record["text"] or
                digest(output / "voice" / record["audio_file"]) != record["audio_sha256"]):
            raise ValueError(f"Recording identity mismatch: scene {i}")
        scene = attach(record, story)
        scene.update(start_frame=total, episode_total=count)
        total += scene["frames"]
        scenes.append(scene)
    command = [sys.executable, "-X", "utf8", str(LESSON / "exercise.py")]
    tests = subprocess.run([*command, "--test"], check=True, capture_output=True, text=True,
                           encoding="utf-8")
    print(tests.stderr, end="", flush=True)
    evidence = json.loads(subprocess.check_output([*command, "--json"]))
    return {"lesson": spec["id"], "title": spec["title"], "next": spec["next"], "scenes": scenes,
            "frames": total, "duration": total / FPS, "fps": FPS, "evidence": evidence}


def encode(output, pictures):
    with av.open(str(output / "picture.mp4"), "w") as destination:
        stream = destination.add_stream("libx264", rate=FPS)
        stream.width, stream.height = SIZE
        stream.pix_fmt = "yuv420p"
        stream.codec_context.thread_count = 4
        stream.codec_context.gop_size = 2 * FPS
        stream.options = {"preset": "veryfast", "crf": "17"}
        clock = Fraction(1, FPS)
        for art in pictures:
            scene = art.scene
            changes = set(art.frames_with_changes())
            for number in range(scene["frames"]):
                if number in changes:
                    frame = av.VideoFrame.from_image(art.draw(number)).reformat(format="yuv420p")
                frame.pts = scene["start_frame"] + number
                frame.time_base = clock
                destination.mux(stream.encode(frame))
            print(f"Scene {scene['id']:02d}: {scene['frames']} frames, {len(changes)} authored states", flush=True)
        destination.mux(stream.encode(None))


def subtitles(data):
    entries = []
    for scene in data["scenes"]:
        offset = scene["start_frame"] / FPS
        for cue in scene["cues"]:
            start = timestamp(offset + cue["start"])
            end = timestamp(offset + cue["end"])
            entries.append(f"{len(entries) + 1}\n{start} --> {end}\n{cue['text']}\n")
    return entries


def cover(output):
    image = Image.new("RGB", SIZE, PAPER)
    text(image, (142, 73), "小电讲电路  /  驭者 · 卷一 03E", 38, BLUE, True)
    text(image, (140, 203), "命令跑完了，", 104, INK, True)
    text(image, (140, 348), "为什么账本查错了？", 104, INK, True)
    folder(image, 175, 570, "今天的账本", "架上剩 5 本", BLUE)
    folder(image, 1130, 570, "归档的账本", "旧账剩 3 本", ORANGE)
    text(image, (145, 912), "工作目录  ·  两路输出  ·  超时", 49, BLUE, True)
    image.save(output / "cover.png")


def package(output, data):
    from .command_package import write_player

    with zipfile.ZipFile(output / "exercise.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for name in COURSE_FILES:
            archive.write(LESSON / name, name)
    buttons, chapters = [], []
    for scene in data["scenes"]:
        seconds = scene["start_frame"] / FPS
        label = f"{int(seconds)//60:02d}:{int(seconds)%60:02d}"
        chapters.append(f"{label} {scene['title']}")
        buttons.append(f'<button type="button" data-time="{seconds:.6f}">'
                       f'<time>{label}</time> {html.escape(scene["title"])}</button>')
    (output / "chapters.txt").write_text("\n".join(chapters) + "\n", encoding="utf-8")
    cover(output)
    write_player(output, data, STEM, "\n".join(buttons))


def verify(output):
    data = read_json(output / "manifest.json")
    target = output / f"{STEM}.mp4"
    pictures = [Artwork(scene, data["evidence"]) for scene in data["scenes"]]
    points = {}
    for art in pictures:
        start = art.scene["start_frame"]
        chosen = [0, art.scene["frames"] - 1, art.write_at + art.write_frames // 2]
        chosen += [(first + last) // 2 for first, last, _ in art.strokes]
        if art.motion_end > art.motion_at:
            chosen.append((art.motion_at + art.motion_end) // 2)
        points.update({start + number: (art, number) for number in chosen})
    frames, exact, errors = 0, True, []
    with av.open(str(target)) as source:
        for frame in source.decode(video=0):
            exact &= (frame.width, frame.height) == SIZE and abs(float(frame.time) - frames / FPS) < .0001
            if frames in points:
                art, number = points[frames]
                difference = np.asarray(frame.to_image(), dtype=np.int16) - np.asarray(art.draw(number))
                errors.append(float(np.abs(difference).mean()))
            frames += 1
    decoded = np.frombuffer(subprocess.check_output([executable("ffmpeg"), "-v", "error", "-i", str(target),
                 "-vn", "-f", "s16le", "-ar", "48000", "-ac", "1", "-"]), dtype="<i2")
    with wave.open(str(output / "narration.wav")) as audio:
        reference = np.frombuffer(audio.readframes(audio.getnframes()), dtype="<i2")
    length = min(len(decoded), len(reference))
    correlation = float(np.corrcoef(decoded[:length], reference[:length])[0, 1])
    log = subprocess.run([executable("ffmpeg"), "-hide_banner", "-i", str(target), "-af",
                          "loudnorm=I=-16:TP=-1.5:LRA=9:print_format=json", "-f", "null", "-"],
                         capture_output=True, text=True, check=True).stderr
    loudness = loudness_report(log)
    checks = {
        "picture": exact and frames == data["frames"] and len(points) == len(errors) and max(errors) < 4,
        "audio": correlation > .98 and abs(len(decoded) - len(reference)) < 2048,
        "loudness": abs(float(loudness["input_i"]) + 16) < 1 and float(loudness["input_tp"]) <= -1,
        "subtitles": target.with_suffix(".srt").read_text(encoding="utf-8") == "\n".join(subtitles(data)),
        "source_and_delivery_hashes": all(digest(ROOT / path) == sha for path, sha in data["source_hashes"].items())
        and all(digest(output / path) == sha for path, sha in data["delivery_hashes"].items()),
        "music_under_speech": data["audio_design"]["passed"],
    }
    result = {"passed": all(checks.values()), "checks": checks, "frames": frames, "sampled_frames": len(errors),
              "max_pixel_error": max(errors), "audio_correlation": correlation, "loudness": loudness,
              "subjective_listening": "pending"}
    write_json(output / "validation.json", result)
    print(json.dumps(result, indent=2), flush=True)
    if not result["passed"]:
        raise RuntimeError("03E verification failed")


def build(output):
    if any((output / name).exists() for name in ("manifest.json", "picture.mp4", f"{STEM}.mp4")):
        raise FileExistsError("Choose a new output directory to preserve existing renders")
    data = setup(output)
    pictures = [Artwork(scene, data["evidence"]) for scene in data["scenes"]]
    normalize_audio(output, data)
    encode(output, pictures)
    subprocess.run([executable("ffmpeg"), "-n", "-v", "error", "-i", str(output / "picture.mp4"),
                    "-i", str(output / "narration.wav"), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", str(output / f"{STEM}.mp4")], check=True)
    entries = subtitles(data)
    (output / f"{STEM}.srt").write_text("\n".join(entries), encoding="utf-8")
    data["captions"] = len(entries)
    data["pen_seconds"] = sum(art.write_frames + sum(end - start for start, end, _ in art.strokes)
                              for art in pictures) / FPS
    data["motion_seconds"] = sum(art.motion_end - art.motion_at for art in pictures) / FPS
    package(output, data)
    write_json(output / "experiment.json", data["evidence"])
    sources = [LESSON / name for name in COURSE_FILES]
    sources += [CHAPTER, PEN, FONT, HAND_CREDIT, Path(__file__)]
    sources += [Path(__file__).with_name(name + ".py") for name in (
        "command_lesson", "command_package", "chat_pilot", "intro_lesson", "handdraw_overlay", "whiteboard_strokes",
        "build_filtering_lesson", "contract_audio", "lesson_soundtrack", "synthesize_narration", "prepare_narration")]
    data["source_hashes"] = {str(path): digest(path) for path in sources}
    artifacts = [f"{STEM}.mp4", f"{STEM}.srt", "narration.wav", "cover.png", "exercise.zip", "index.html",
                 "chapters.txt", "experiment.json", "voice/recordings.json", "narration/manifest.json"]
    artifacts += ["voice/" + scene["audio_file"] for scene in data["scenes"]]
    data["delivery_hashes"] = {name: digest(output / name) for name in artifacts}
    write_json(output / "manifest.json", data)
    verify(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    (verify if args.verify_only else build)(args.output.resolve())


if __name__ == "__main__":
    main()
