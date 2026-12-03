"""Build and verify lesson 03D with new narration, teaching effects and music."""

import argparse
import bisect
import json
from pathlib import Path
import re
import subprocess
import sys
import wave

import numpy as np
from PIL import Image

from .chat_pilot import FPS, PAPER, BLUE, INK, ORANGE, text, timestamp
from .handdraw_overlay import PEN, FONT
from .filtering_lesson import ROOT, LESSON, setup, specifications
from .filtering_handdraw import compose, program, writing_duration
from .contract_audio import build_mix
from .intro_lesson import label
from .synthesize_narration import digest
from .visual_showcase import executable

OUTPUT = ROOT / "video/ch03/out/vol01-03d-v1"


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def loudness_report(log):
    """Read FFmpeg's flat loudnorm object without consuming trailing progress."""
    start = log.rfind("{")
    if start < 0:
        raise ValueError("FFmpeg did not produce a loudness report")
    report, _ = json.JSONDecoder().raw_decode(log[start:])
    return report


def collect_evidence(output):
    command = [sys.executable, "-X", "utf8", str(LESSON / "exercise.py")]
    evidence = json.loads(subprocess.check_output([*command, "--json"], cwd=ROOT))
    evidence["stdout"] = subprocess.check_output(command, cwd=ROOT).decode("utf-8")
    evidence["source_sha256"] = digest(LESSON / "exercise.py")
    tests = subprocess.run([*command, "--test"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True)
    count = re.search(r"Ran (\d+) tests", tests.stderr)
    if count is None or not tests.stderr.rstrip().endswith("OK"):
        raise ValueError("Exercise test output did not confirm success")
    evidence["test_run"] = {"count": int(count[1]), "passed": True, "stderr": tests.stderr}
    write_json(output / "experiment.json", evidence)


def sample_frames(scene, evidence):
    values = [1, scene["duration"] - .2, scene["frames"] / FPS - .1,
              scene["writing_start"] + .8, scene["writing_start"] + 2.5]
    for beat in scene["beats"]:
        values.extend([max(0, beat["start"] - .1), beat["start"] + .8])
    for job in program(scene, evidence):
        values.extend([job["start"] + job["duration"] * p for p in (.2, .5, .9)])
    return sorted({round(v * FPS) for v in values if 0 <= v < scene["frames"] / FPS})


def samples(output, data):
    entries = []
    for scene in data["scenes"]:
        frames = sample_frames(scene, data["evidence"])
        chosen = [frames[round(i * (len(frames) - 1) / 5)] for i in range(6)]
        sheet = Image.new("RGB", (1440, 1287), PAPER)
        for i, frame in enumerate(chosen):
            image = compose(scene, frame / FPS, data["evidence"])
            x, y = i % 2 * 720, i // 2 * 429
            sheet.paste(image.resize((720, 405)), (x, y))
            text(sheet, (x + 10, y + 405), f"{scene['id']:02d} / {frame / FPS:.2f}s", 18, BLUE)
        name = f"contact-{scene['id']:02d}.jpg"
        sheet.save(output / name, quality=92)
        entries.append({"scene": scene["id"], "file": name, "frames": chosen})
    write_json(output / "samples.json", entries)
    cover = Image.new("RGB", (1920, 1080), PAPER)
    text(cover, (150, 85), "小电讲电路   /   卷一 · 03D", 37, BLUE, True)
    text(cover, (150, 190), "同一份目录，", 92, INK, True)
    text(cover, (150, 310), "清单为什么不同？", 92, INK, True)
    label(cover, 180, 535, "配置与筛选", "为什么没选进来？", BLUE, 540)
    label(cover, 1200, 535, "请求与执行", "清单相同就能执行吗？", ORANGE, 540)
    label(cover, 590, 725, "沿着这张清单查", "查配置 / 找原因 / 对请求", BLUE, 740)
    text(cover, (160, 920), "配置 / 筛选 / 请求 / 执行，逐步看记录", 42, INK)
    text(cover, (160, 995), "工具筛选入门 / 四道案例 / 十项测试", 31, BLUE)
    cover.save(output / "cover.png")


def normalize_audio(output, data):
    ffmpeg = executable("ffmpeg")
    raw = output / "narration-raw.wav"
    with wave.open(str(raw), "wb") as target:
        target.setparams((1, 2, 48000, 0, "NONE", "not compressed"))
        for scene in data["scenes"]:
            pcm = subprocess.check_output([ffmpeg, "-v", "error", "-i",
                str(output / "voice" / scene["audio_file"]), "-af",
                f"aresample=48000,apad,atrim=end_sample={scene['frames'] * 1600}",
                "-ac", "1", "-f", "s16le", "-"])
            if len(pcm) != scene["frames"] * 3200:
                raise ValueError(f"Audio length mismatch: scene {scene['id']}")
            target.writeframes(pcm)
    measure = subprocess.run([ffmpeg, "-hide_banner", "-i", str(raw), "-af",
        "loudnorm=I=-16:TP=-1.5:LRA=9:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True, check=True).stderr
    values = loudness_report(measure)
    filters = ("loudnorm=I=-16:TP=-1.5:LRA=9:linear=true:" + ":".join(
        f"{key}={values[value]}" for key, value in [("measured_I", "input_i"), ("measured_TP", "input_tp"),
        ("measured_LRA", "input_lra"), ("measured_thresh", "input_thresh"), ("offset", "target_offset")]))
    subprocess.run([ffmpeg, "-n", "-v", "error", "-i", str(raw), "-af", filters,
                    "-ar", "48000", "-c:a", "pcm_s16le", str(output / "narration-voice.wav")], check=True)
    write_json(output / "loudness-first-pass.json", values)
    build_mix(output, data)


def render(output, data):
    ffmpeg = executable("ffmpeg")
    clips = []
    for scene in data["scenes"]:
        target = output / f"scene-{scene['id']:02d}-silent.mp4"
        cmd = [ffmpeg, "-n", "-v", "error", "-f", "rawvideo", "-pixel_format", "rgb24",
               "-video_size", "1920x1080", "-framerate", str(FPS), "-i", "pipe:0", "-an",
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-threads", "4", "-pix_fmt", "yuv420p", str(target)]
        with (output / f"scene-{scene['id']:02d}-render.log").open("w") as log:
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=log)
            try:
                for frame in range(scene["frames"]):
                    proc.stdin.write(compose(scene, frame / FPS, data["evidence"]).tobytes())
                    if frame % 600 == 0:
                        print(f"SCENE {scene['id']:02d} FRAME {frame}/{scene['frames']}", flush=True)
                proc.stdin.close()
                if proc.wait() != 0:
                    raise RuntimeError(f"Scene {scene['id']} render failed")
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait()
        clips.append(target)
    listing = output / "concat.txt"
    listing.write_text("".join(f"file '{p.name}'\n" for p in clips), encoding="utf-8")
    final = output / "xiaodian-vol01-03d.mp4"
    subprocess.run([ffmpeg, "-n", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
                    "-i", str(output / "narration.wav"), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", str(final)], check=True)
    data["output"] = final.name
    data["video_sha256"] = digest(final)
    data["audio_sha256"] = digest(output / "narration.wav")
    cues = [{"start": s["start_frame"] / FPS + c["start"], "end": s["start_frame"] / FPS + c["end"],
             "text": c["text"]} for s in data["scenes"] for c in s["cues"]]
    final.with_suffix(".srt").write_text("\n".join(f"{i+1}\n{timestamp(c['start'])} --> {timestamp(c['end'])}\n{c['text']}\n"
        for i, c in enumerate(cues)), encoding="utf-8")
    data["captions"] = len(cues)
    print(f"RENDERED {final.name}: {data['duration']:.2f}s", flush=True)


def source_hashes():
    paths = [LESSON / name for name in ("script.md", "storyboard.json", "exercise.py", "test_exercise.py", "README.md", "answers.md", "tool_roundtrip.py", "tool_visibility.py", "source-notes.md")]
    paths += [ROOT / p for p in specifications()["sources"]]
    paths += [Path(__file__), PEN, FONT]
    paths += [Path("C:/Windows/Fonts") / name for name in ("msyh.ttc", "msyhbd.ttc", "consola.ttf")]
    paths += [Path(__file__).with_name(name + ".py") for name in (
        "filtering_lesson", "filtering_handdraw", "filtering_fx", "tool_scope_fx", "contract_handdraw", "contract_lesson", "contract_fx", "contract_audio", "filtering_package", "preview_filtering",
        "intro_lesson", "chat_pilot", "visual_episode", "visual_showcase", "handdraw_overlay",
        "whiteboard_strokes", "lively_overlay", "synthesize_narration", "lesson_soundtrack")]
    return {str(p): digest(p) for p in paths}


def package(output, data):
    from .filtering_package import package as make_package
    make_package(output, data)


def verify(output):
    import av

    data = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    target = output / data["output"]
    scenes = data["scenes"]
    starts = [s["start_frame"] for s in scenes]
    wanted = {s["start_frame"] + frame for s in scenes for frame in sample_frames(s, data["evidence"])}
    count, errors, pts_ok, size_ok = 0, [], True, True
    with av.open(str(target)) as container:
        for frame in container.decode(video=0):
            pts_ok &= abs(float(frame.pts * frame.time_base) - count / FPS) < .001
            size_ok &= (frame.width, frame.height) == (1920, 1080)
            if count in wanted:
                scene = scenes[bisect.bisect_right(starts, count) - 1]
                expected = np.asarray(compose(scene, (count - scene["start_frame"]) / FPS, data["evidence"]), dtype=np.float32)
                errors.append(float(np.abs(np.asarray(frame.to_image(), dtype=np.float32) - expected).mean()))
            count += 1
    decoded = np.frombuffer(subprocess.check_output([executable("ffmpeg"), "-v", "error", "-i", str(target),
        "-vn", "-ar", "48000", "-ac", "1", "-f", "f32le", "-"]), dtype="<f4")
    with wave.open(str(output / "narration.wav")) as audio:
        reference = np.frombuffer(audio.readframes(audio.getnframes()), dtype="<i2") / 32768
    shared = min(len(decoded), len(reference))
    correlation = float(np.corrcoef(decoded[:shared], reference[:shared])[0, 1])
    loud = subprocess.run([executable("ffmpeg"), "-hide_banner", "-i", str(target), "-af",
        "loudnorm=I=-16:TP=-1.5:LRA=9:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True, check=True).stderr
    loudness = loudness_report(loud)
    checks = {"all_frames": count == data["frames"], "timestamps": bool(pts_ok), "size": size_ok,
              "samples": len(errors) == len(wanted) and max(errors) < 4,
              "audio_content": correlation > .98 and abs(len(decoded) - len(reference)) < 2048,
              "loudness": abs(float(loudness["input_i"]) + 16) < 1,
              "true_peak": float(loudness["input_tp"]) <= -1.0,
              "video_hash": digest(target) == data["video_sha256"],
              "audio_hash": digest(output / "narration.wav") == data["audio_sha256"],
              "source_hashes": all(digest(Path(p)) == sha for p, sha in data["source_hashes"].items()),
              "voice_hashes": all(digest(output / "voice" / s["audio_file"]) == s["audio_sha256"] for s in scenes)}
    report = {"checks": checks, "frames": count, "sample_count": len(errors), "max_pixel_error": max(errors),
              "audio_correlation": correlation, "loudness": loudness, "passed": all(checks.values()),
              "subjective_listening": "pending", "timing": "provider boundaries; not independent forced alignment"}
    write_json(output / "validation.json", report)
    print(json.dumps(report, indent=2), flush=True)
    if not report["passed"]:
        raise RuntimeError("Lesson verification failed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--samples-only", action="store_true")
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    output = args.output.resolve()
    if args.verify_only:
        verify(output)
        return
    if any(output.glob("scene-*-silent.mp4")) or (output / "manifest.json").exists():
        raise FileExistsError("Choose a new output directory to preserve existing renders")
    output.mkdir(parents=True, exist_ok=True)
    collect_evidence(output)
    data = setup(output)
    samples(output, data)
    if args.samples_only:
        return
    normalize_audio(output, data)
    data["source_hashes"] = source_hashes()
    drawing = [{"scene": s["id"], "jobs": [{"key": j["key"], "start": j["start"], "duration": j["duration"], "ink_pixels": j["ink_pixels"]} for j in program(s, data["evidence"])], "takeaway_seconds": writing_duration(s)} for s in data["scenes"]]
    write_json(output / "drawing-timeline.json", drawing)
    render(output, data)
    write_json(output / "manifest.json", data)
    package(output, data)
    verify(output)


if __name__ == "__main__":
    main()
