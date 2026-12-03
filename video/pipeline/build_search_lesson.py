"""Render, package and validate the nine scenes of volume one, lesson 03G."""

from __future__ import annotations

import argparse
from bisect import bisect_right
import html
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import wave
import zipfile

import av
import numpy as np

from .build_file_tools_lesson import COURSE_FILES, ROOT, SIZE, captions, contact_sheets, encode
from .build_file_tools_lesson import read_json, write_json
from .build_filtering_lesson import loudness_report, normalize_audio
from .chat_pilot import FPS
from .handdraw_overlay import FONT, PEN
from .intro_lesson import attach
from .search_artwork import Artwork, cover
from .synthesize_narration import digest
from .visual_showcase import executable

LESSON = ROOT / "video/series/lessons/vol01-03g"
OUT = ROOT / "video/ch03/out/vol01-03g-v1"
STEM = "xiaodian-vol01-03g"


def run_exercise(directory):
    command = [sys.executable, "-X", "utf8", str(directory / "exercise.py")]
    def run(option):
        return subprocess.run([*command, option], capture_output=True, text=True,
                              encoding="utf-8", check=True, cwd=directory)
    test_log = run("--test").stderr
    if not test_log.rstrip().endswith("OK"):
        raise ValueError("Exercise tests did not complete")
    count = next(int(line.split()[1]) for line in test_log.splitlines() if line.startswith("Ran "))
    return {"walkthrough": json.loads(run("--walkthrough").stdout), "cases": json.loads(run("--json").stdout),
            "test_run": {"passed": True, "count": count}}


def timeline(output):
    script = LESSON / "script.md"
    draft_path = output / "narration/manifest.json"
    draft = read_json(draft_path)
    voice = read_json(output / "voice/recordings.json")
    story = read_json(LESSON / "storyboard.json")
    if digest(script) != draft["source_sha256"] or digest(draft_path) != voice["source_manifest_sha256"]:
        raise ValueError("Recording does not match the narration draft")
    frames, scenes = 0, []
    for chapter, record, words in zip(story["scenes"], voice["scenes"], draft["scenes"], strict=True):
        identity = record["identity"]
        if not (chapter["id"] == record["id"] == words["id"] == len(scenes) + 1
                and digest(output / "voice" / record["audio_file"]) == record["audio_sha256"]
                and identity["text_sha256"] == digest(output / "narration" / words["text_file"]) == words["text_sha256"]
                and identity["voice"] == "zh-CN-YunxiNeural" and identity["rate"] == "-5%"):
            raise ValueError(f"Recording mismatch in scene {chapter['id']}")
        scene = attach(record, chapter)
        scene.update(start_frame=frames, episode_total=len(story["scenes"]))
        scenes.append(scene)
        frames += scene["frames"]
    return {"lesson": story["id"], "title": story["title"], "next": story["next"],
            "scenes": scenes, "frames": frames, "fps": FPS, "duration": frames / FPS,
            "evidence": run_exercise(LESSON), "captions": sum(len(s["cues"]) for s in scenes)}


def write_player(output, data):
    chapters, buttons, answers = [], [], []
    for scene in data["scenes"]:
        seconds = scene["start_frame"] / FPS
        stamp = f"{int(seconds) // 60:02}:{int(seconds) % 60:02}"
        chapters.append(stamp + " " + scene["title"])
        buttons.append(f'<button data-time="{seconds:.6f}"><time>{stamp}</time> {html.escape(scene["title"])}</button>')
    for case in data["evidence"]["cases"]:
        label = html.escape(case["label"])
        record = html.escape(case["result"]["before"] + "\n\n" + case["result"]["after"])
        answers.append(f'<tr><th scope="row">{case["case"]}</th><td>{label}<pre>{record}</pre></td></tr>')
    template = (Path(__file__).with_name("search_player.html")).read_text(encoding="utf-8")
    page = template.replace("{{TITLE}}", html.escape(data["title"])).replace("{{STEM}}", STEM)
    page = page.replace("{{BUTTONS}}", "".join(buttons)).replace("{{ANSWERS}}", "".join(answers))
    (output / "index.html").write_text(page.replace("{{NEXT}}", html.escape(data["next"])), encoding="utf-8")
    (output / "chapters.txt").write_text("\n".join(chapters) + "\n", encoding="utf-8")


def build(output):
    if (output / f"{STEM}.mp4").exists() or (output / "picture.mp4").exists():
        raise FileExistsError(f"Choose a new output directory to render again: {output}")
    data = timeline(output)
    evidence = data["evidence"]
    write_json(output / "experiment.json", evidence)
    artwork = [Artwork(scene, evidence) for scene in data["scenes"]]
    contact_sheets(output, artwork)
    cover(output / "cover.png", evidence)
    normalize_audio(output, data)
    encode(output, data, artwork)
    target = output / f"{STEM}.mp4"
    subprocess.run([executable("ffmpeg"), "-n", "-v", "error", "-i", str(output / "picture.mp4"),
                    "-i", str(output / "narration.wav"), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", str(target)], check=True)
    target.with_suffix(".srt").write_text("\n".join(captions(data)), encoding="utf-8")
    with zipfile.ZipFile(output / "exercise.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for name in COURSE_FILES:
            archive.write(LESSON / name, name)
    write_player(output, data)
    inputs = [LESSON / name for name in COURSE_FILES]
    inputs += [ROOT / "第一部分-基础篇/03-工具系统-Agent的双手.md", PEN, FONT, Path(__file__)]
    inputs += [Path(__file__).with_name(name) for name in (
        "search_artwork.py", "search_player.html", "build_file_tools_lesson.py", "build_filtering_lesson.py",
        "contract_audio.py", "lesson_soundtrack.py", "handdraw_overlay.py", "whiteboard_strokes.py",
        "intro_lesson.py", "chat_pilot.py", "synthesize_narration.py", "prepare_narration.py", "visual_showcase.py")]
    data["source_hashes"] = {str(p.relative_to(ROOT) if p.is_relative_to(ROOT) else p): digest(p) for p in inputs}
    outputs = [target.name, target.with_suffix(".srt").name, "cover.png", "exercise.zip", "index.html",
               "chapters.txt", "samples.json", "experiment.json", "narration/manifest.json",
               "voice/recordings.json", "soundtrack-validation.json", *data["audio_design"]["stems"]]
    outputs += [row["file"] for row in read_json(output / "samples.json")["scenes"]]
    outputs += ["voice/" + s["audio_file"] for s in data["scenes"]]
    data["delivery_hashes"] = {name: digest(output / name) for name in outputs}
    data["video_sha256"] = data["delivery_hashes"][target.name]
    write_json(output / "manifest.json", data)
    verify(output)


def verify(output):
    data = read_json(output / "manifest.json")
    video = output / f"{STEM}.mp4"
    scenes, evidence = data["scenes"], data["evidence"]
    art = [Artwork(scene, evidence) for scene in scenes]
    starts = [scene["start_frame"] for scene in scenes]
    points = set()
    for start, page in zip(starts, art, strict=True):
        points.add(start + page.write_at + page.write_frames // 2)
        points.add(start + page.scene["frames"] - 1)
        for first, last, _ in page.strokes:
            points.update(start + t for t in (first, (first + last) // 2, last))
    total, errors = 0, []
    with av.open(str(video)) as source:
        for frame in source.decode(video=0):
            if (frame.width, frame.height) != SIZE or abs(float(frame.pts * frame.time_base) - total / FPS) > .001:
                raise ValueError(f"Video timestamp or size mismatch at frame {total}")
            if total in points:
                index = bisect_right(starts, total) - 1
                expected = np.asarray(art[index].draw(total - starts[index]), dtype=np.int16)
                actual = np.asarray(frame.to_image(), dtype=np.int16)
                errors.append(float(np.abs(actual - expected).mean()))
            total += 1
    ffmpeg = executable("ffmpeg")
    audio = np.frombuffer(subprocess.check_output([ffmpeg, "-v", "error", "-i", str(video),
                          "-vn", "-ar", "48000", "-ac", "1", "-f", "s16le", "-"]), dtype="<i2")
    with wave.open(str(output / "narration.wav")) as wav:
        ref = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2")
    shared = min(len(audio), len(ref))
    correlation = float(np.corrcoef(audio[:shared], ref[:shared])[0, 1])
    measured = subprocess.run([ffmpeg, "-hide_banner", "-i", str(video), "-af",
                               "loudnorm=I=-16:TP=-1.5:LRA=9:print_format=json", "-f", "null", "-"],
                              capture_output=True, text=True, check=True)
    levels = loudness_report(measured.stderr)
    with zipfile.ZipFile(output / "exercise.zip") as archive, tempfile.TemporaryDirectory() as temp:
        if set(archive.namelist()) != set(COURSE_FILES):
            raise ValueError("Unexpected exercise package contents")
        archive.extractall(temp)
        package_ok = run_exercise(Path(temp)) == evidence
    checks = {
        "video_timestamps_and_size": total == data["frames"],
        "decoded_samples_match": len(errors) == len(points) and max(errors) < 4,
        "mixed_audio_matches": correlation > .98 and abs(len(audio) - len(ref)) < 2048,
        "speech_and_music_balance": data["audio_design"]["passed"] and abs(float(levels["input_i"]) + 16) < 1
                                    and float(levels["input_tp"]) <= -1,
        "srt_matches_recorded_cues": video.with_suffix(".srt").read_text(encoding="utf-8") == "\n".join(captions(data)),
        "exercise_reproducible_after_unpacking": package_ok,
        "source_hashes": all(digest(ROOT / p) == sha for p, sha in data["source_hashes"].items()),
        "deliverable_hashes": all(digest(output / p) == sha for p, sha in data["delivery_hashes"].items()),
    }
    report = {"passed": all(checks.values()), "checks": checks, "frames": total, "sampled_frames": len(points),
              "max_pixel_error": max(errors), "audio_correlation": correlation, "loudness": levels,
              "pen_seconds": sum(sum(last - first for first, last, _ in a.strokes) + a.write_frames
                                 for a in art) / FPS, "subjective_listening": "pending"}
    write_json(output / "validation.json", report)
    print(json.dumps(report, ensure_ascii=False), flush=True)
    if not report["passed"]:
        raise ValueError("03G validation failed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUT)
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    if args.verify_only:
        verify(args.output.resolve())
    else:
        build(args.output.resolve())


if __name__ == "__main__":
    main()
