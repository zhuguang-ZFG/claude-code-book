"""Build a narrated whiteboard lesson and verify its encoded media and exercise."""

from bisect import bisect_right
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
from .build_handoff_lesson import encode
from .handdraw_overlay import FONT, PEN
from .intro_lesson import attach
from .synthesize_narration import digest
from .visual_showcase import executable

EXTRAS = ("build_file_tools_lesson.py", "build_filtering_lesson.py", "build_search_lesson.py",
          "build_handoff_lesson.py", "handoff_artwork.py", "lesson_player.html", "search_artwork.py", "contract_audio.py",
          "lesson_soundtrack.py", "handdraw_overlay.py", "whiteboard_strokes.py", "intro_lesson.py",
          "chat_pilot.py", "synthesize_narration.py", "prepare_narration.py", "visual_showcase.py")


def timeline(output, lesson):
    draft_path = output / "narration/manifest.json"
    draft = read_json(draft_path)
    recordings = read_json(output / "voice/recordings.json")
    spec = read_json(lesson / "storyboard.json")
    if draft["source_sha256"] != digest(lesson / "script.md") or recordings["source_manifest_sha256"] != digest(draft_path):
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
            "task": spec["task"], "records": spec["records"],
            "fps": FPS, "frames": frame, "duration": frame / FPS, "evidence": run_exercise(lesson),
            "captions": sum(len(scene["cues"]) for scene in scenes)}


def player(output, data, stem):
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
    values = {"TITLE": html.escape(data["title"]), "EPISODE": data["lesson"].rsplit("-", 1)[1].upper(), "STEM": stem, "NEXT": html.escape(data["next"]),
              "BUTTONS": "".join(buttons), "ANSWERS": "".join(answers), "RECORDS": html.escape(data["records"]),
              "TASK": html.escape(data["task"])}
    for key, value in values.items():
        page = page.replace("{{" + key + "}}", value)
    (output / "index.html").write_text(page, encoding="utf-8")
    (output / "chapters.txt").write_text("\n".join(chapters) + "\n", encoding="utf-8")


def build(output, lesson, artwork, builder):
    stem = "xiaodian-" + lesson.name
    movie = output / f"{stem}.mp4"
    if movie.exists() or (output / "picture.mp4").exists():
        raise FileExistsError("Use a fresh output directory to rebuild")
    data = timeline(output, lesson)
    art = [artwork.Artwork(scene, data["evidence"]) for scene in data["scenes"]]
    contact_sheets(output, art)
    artwork.cover(output / "cover.png", data["evidence"])
    normalize_audio(output, data)
    encode(output, art)
    subprocess.run([executable("ffmpeg"), "-n", "-v", "error", "-i", str(output / "picture.mp4"),
                    "-i", str(output / "narration.wav"), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", str(movie)], check=True)
    movie.with_suffix(".srt").write_text("\n".join(captions(data)), encoding="utf-8")
    with zipfile.ZipFile(output / "exercise.zip", "x", zipfile.ZIP_DEFLATED) as archive:
        for name in COURSE_FILES:
            archive.write(lesson / name, name)
    player(output, data, stem)
    write_json(output / "experiment.json", data["evidence"])
    sources = [lesson / name for name in COURSE_FILES] + [PEN, FONT, Path(__file__), Path(artwork.__file__), builder,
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
    verify(output, artwork)


def verify(output, artwork):
    data = read_json(output / "manifest.json")
    movie = output / ("xiaodian-" + data["lesson"] + ".mp4")
    scenes = data["scenes"]
    art = [artwork.Artwork(scene, data["evidence"]) for scene in scenes]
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
