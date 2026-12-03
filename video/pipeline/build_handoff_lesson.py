"""Build the 03H episode and verify the encoded lesson and its offline exercise."""

import argparse
from bisect import bisect_right
from fractions import Fraction
import html
import json
from pathlib import Path
import subprocess
import tempfile
import wave
import zipfile

import av
import numpy as np

from .build_file_tools_lesson import COURSE_FILES, ROOT, SIZE, captions, contact_sheets, read_json, write_json
from .build_filtering_lesson import loudness_report, normalize_audio
from .build_search_lesson import run_exercise
from .chat_pilot import FPS
from .handoff_artwork import Artwork, cover
from .handdraw_overlay import FONT, PEN
from .intro_lesson import attach
from .synthesize_narration import digest
from .visual_showcase import executable

LESSON = ROOT / "video/series/lessons/vol01-03h"
OUT = ROOT / "video/ch03/out/vol01-03h-v1"
STEM = "xiaodian-vol01-03h"
EXTRAS = ("build_file_tools_lesson.py", "build_filtering_lesson.py", "build_search_lesson.py",
          "handoff_artwork.py", "lesson_player.html", "search_artwork.py", "contract_audio.py",
          "lesson_soundtrack.py", "handdraw_overlay.py", "whiteboard_strokes.py", "intro_lesson.py",
          "chat_pilot.py", "synthesize_narration.py", "prepare_narration.py", "visual_showcase.py")


def timeline(output):
    draft_path = output / "narration/manifest.json"
    draft = read_json(draft_path)
    recordings = read_json(output / "voice/recordings.json")
    spec = read_json(LESSON / "storyboard.json")
    if draft["source_sha256"] != digest(LESSON / "script.md") or recordings["source_manifest_sha256"] != digest(draft_path):
        raise ValueError("Script, draft and recordings do not match")
    frame, scenes = 0, []
    for story, rec, words in zip(spec["scenes"], recordings["scenes"], draft["scenes"], strict=True):
        identity = rec["identity"]
        if not (story["id"] == rec["id"] == words["id"] == len(scenes) + 1
                and rec["title"] == words["title"]
                and identity["voice"] == "zh-CN-YunxiNeural" and identity["rate"] == "-5%"
                and digest(output / "voice" / rec["audio_file"]) == rec["audio_sha256"]
                and digest(output / "narration" / words["text_file"]) == identity["text_sha256"] == words["text_sha256"]):
            raise ValueError(f"Source mismatch in scene {story['id']}")
        section = attach(rec, story)
        section.update(start_frame=frame, episode_total=len(spec["scenes"]))
        scenes.append(section)
        frame += section["frames"]
    return {"lesson": spec["id"], "title": spec["title"], "next": spec["next"], "scenes": scenes,
            "fps": FPS, "frames": frame, "duration": frame / FPS, "evidence": run_exercise(LESSON),
            "captions": sum(len(scene["cues"]) for scene in scenes)}


def player(output, data):
    chapters, buttons, answers = [], [], []
    for scene in data["scenes"]:
        secs = scene["start_frame"] / FPS
        at = f"{int(secs) // 60:02}:{int(secs) % 60:02}"
        chapters.append(f"{at} {scene['title']}")
        buttons.append(f'<button type="button" data-time="{secs:.6f}"><time>{at}</time> {html.escape(scene["title"])}</button>')
    for case in data["evidence"]["cases"]:
        result = case["result"]
        answers.append(f'<tr><th scope="row">{case["case"]}</th><td>{html.escape(case["label"])}'
                       f'<pre>{html.escape(result["before"])}\n{html.escape(result["after"])}</pre></td></tr>')
    page = Path(__file__).with_name("lesson_player.html").read_text(encoding="utf-8")
    values = {"TITLE": html.escape(data["title"]), "EPISODE": "03H", "STEM": STEM, "NEXT": html.escape(data["next"]),
              "BUTTONS": "".join(buttons), "ANSWERS": "".join(answers), "RECORDS": "回条与核对结果",
              "TASK": "第三张和第四张回条都写着三。先猜哪张查错了服务，再解压练习包，分别运行 "
                      "<code>python exercise.py --case C</code> 和 <code>python exercise.py --case D</code>。"}
    for key, value in values.items():
        page = page.replace("{{" + key + "}}", value)
    (output / "index.html").write_text(page, encoding="utf-8")
    (output / "chapters.txt").write_text("\n".join(chapters) + "\n", encoding="utf-8")


def encode(output, artwork):
    with av.open(str(output / "picture.mp4"), "w") as destination:
        stream = destination.add_stream("libx264", rate=FPS)
        stream.width, stream.height = SIZE
        stream.pix_fmt = "yuv420p"
        stream.codec_context.thread_count = 4
        stream.codec_context.gop_size = 2 * FPS
        stream.options = {"preset": "veryfast", "crf": "17"}
        time_base = Fraction(1, FPS)
        for page in artwork:
            changing = page.frames_with_changes()
            for n in range(page.scene["frames"]):
                if n in changing:
                    frame = av.VideoFrame.from_image(page.draw(n)).reformat(format="yuv420p")
                frame.pts = page.scene["start_frame"] + n
                frame.time_base = time_base
                destination.mux(stream.encode(frame))
            print(f"Rendered scene {page.scene['id']:02}", flush=True)
        destination.mux(stream.encode(None))


def build(output):
    movie = output / f"{STEM}.mp4"
    if movie.exists() or (output / "picture.mp4").exists():
        raise FileExistsError("Use a fresh output directory to rebuild")
    data = timeline(output)
    art = [Artwork(scene, data["evidence"]) for scene in data["scenes"]]
    contact_sheets(output, art)
    cover(output / "cover.png", data["evidence"])
    normalize_audio(output, data)
    encode(output, art)
    subprocess.run([executable("ffmpeg"), "-n", "-v", "error", "-i", str(output / "picture.mp4"),
                    "-i", str(output / "narration.wav"), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", str(movie)], check=True)
    movie.with_suffix(".srt").write_text("\n".join(captions(data)), encoding="utf-8")
    with zipfile.ZipFile(output / "exercise.zip", "x", zipfile.ZIP_DEFLATED) as archive:
        for name in COURSE_FILES:
            archive.write(LESSON / name, name)
    player(output, data)
    write_json(output / "experiment.json", data["evidence"])
    sources = [LESSON / name for name in COURSE_FILES] + [PEN, FONT, Path(__file__),
               ROOT / "第一部分-基础篇/03-工具系统-Agent的双手.md", ROOT / "yuyu-book/sources.json"]
    sources.extend(Path(__file__).with_name(f) for f in EXTRAS)
    data["source_hashes"] = {str(p.relative_to(ROOT) if p.is_relative_to(ROOT) else p): digest(p) for p in sources}
    names = [movie.name, movie.with_suffix(".srt").name, "chapters.txt", "cover.png", "index.html", "exercise.zip",
             "experiment.json", "soundtrack-validation.json", "voice/recordings.json", "narration/manifest.json",
             "samples.json", *data["audio_design"]["stems"]]
    names.extend("voice/" + s["audio_file"] for s in data["scenes"])
    names.extend(s["file"] for s in read_json(output / "samples.json")["scenes"])
    data["delivery_hashes"] = {name: digest(output / name) for name in names}
    data["video_sha256"] = data["delivery_hashes"][movie.name]
    write_json(output / "manifest.json", data)
    verify(output)


def verify(output):
    data = read_json(output / "manifest.json")
    movie = output / f"{STEM}.mp4"
    scenes = data["scenes"]
    art = [Artwork(scene, data["evidence"]) for scene in scenes]
    starts = [scene["start_frame"] for scene in scenes]
    points = set()
    for start, page in zip(starts, art, strict=True):
        samples = {0, page.write_at + page.write_frames // 2, page.scene["frames"] - 1}
        for begin, end, _ in page.strokes:
            samples.update((begin, (begin + end) // 2, end, begin + FPS))
        points.update(start + n for n in samples)
    errors, total = [], 0
    with av.open(str(movie)) as source:
        for frame in source.decode(video=0):
            if (frame.width, frame.height) != SIZE or abs(float(frame.pts * frame.time_base) - total / FPS) > .001:
                raise ValueError(f"Video size or timestamp mismatch at {total}")
            if total in points:
                page = bisect_right(starts, total) - 1
                reference = np.asarray(art[page].draw(total - starts[page]), dtype=np.int16)
                error = np.abs(np.asarray(frame.to_image(), dtype=np.int16) - reference)
                errors.append(float(error.mean()))
            total += 1
    ffmpeg = executable("ffmpeg")
    audio = np.frombuffer(subprocess.check_output([ffmpeg, "-v", "error", "-i", str(movie), "-vn",
                          "-ac", "1", "-ar", "48000", "-f", "s16le", "-"]), dtype="<i2")
    with wave.open(str(output / "narration.wav")) as wav:
        ref = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2")
    shared = min(len(audio), len(ref))
    corr = float(np.corrcoef(audio[:shared], ref[:shared])[0, 1])
    levels = loudness_report(subprocess.run([ffmpeg, "-hide_banner", "-i", str(movie), "-af",
        "loudnorm=I=-16:TP=-1.5:LRA=9:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True, check=True).stderr)
    with zipfile.ZipFile(output / "exercise.zip") as archive, tempfile.TemporaryDirectory() as temp:
        if set(archive.namelist()) != set(COURSE_FILES):
            raise ValueError("Unexpected package contents")
        archive.extractall(temp)
        packaged = run_exercise(Path(temp)) == data["evidence"]
    checks = {
        "video_timestamps_and_size": total == data["frames"],
        "encoded_drawings_match": len(errors) == len(points) and max(errors) < 4,
        "audio_matches_mix": corr > .98 and abs(len(audio) - len(ref)) < 2048,
        "speech_and_music_balance": data["audio_design"]["passed"] and abs(float(levels["input_i"]) + 16) < 1
                                    and float(levels["input_tp"]) <= -1,
        "recorded_captions": movie.with_suffix(".srt").read_text(encoding="utf-8") == "\n".join(captions(data)),
        "exercise_after_unpacking": packaged,
        "source_hashes": all(digest(ROOT / p) == h for p, h in data["source_hashes"].items()),
        "deliverable_hashes": all(digest(output / p) == h for p, h in data["delivery_hashes"].items()),
    }
    report = {"passed": all(checks.values()), "checks": checks, "frames": total, "sampled_frames": len(errors),
              "max_pixel_error": max(errors), "audio_correlation": corr, "loudness": levels,
              "pen_seconds": sum(sum(b - a for a, b, _ in p.strokes) + p.write_frames for p in art) / FPS}
    write_json(output / "validation.json", report)
    print(json.dumps(report, ensure_ascii=False), flush=True)
    if not report["passed"]:
        raise ValueError("Delivery verification failed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUT)
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    (verify if args.verify_only else build)(args.output.resolve())
