"""Render and verify a 90-second effects/music sampler from the lesson timeline."""

import json
from pathlib import Path
import subprocess
import wave

import numpy as np

from .build_tool_scope_lesson import OUTPUT
from .tool_scope_lesson import setup
from .tool_scope_handdraw import compose
from .intro_lesson import moment
from .synthesize_narration import digest
from .visual_showcase import executable


def build(output=OUTPUT):
    output = Path(output)
    data = setup(output)
    selections = [(1, "catalog", 5, 26), (5, "result", 3, 25), (8, "allow", 0, 22), (14, None, 0, 17)]
    segments = []
    for number, key, lead, duration in selections:
        scene = data["scenes"][number - 1]
        total = scene["frames"] / data["fps"]
        start = max(0, min(total - duration, moment(scene, key) - lead if key else total - duration))
        segments.append({"scene": number, "start_frame": round(start * data["fps"]), "frames": duration * data["fps"]})
    ffmpeg = executable("ffmpeg")
    clips = []
    for index, item in enumerate(segments):
        target = output / f"fx-preview-{index + 1:02d}.mp4"
        command = [ffmpeg, "-n", "-v", "error", "-f", "rawvideo", "-pixel_format", "rgb24",
                   "-video_size", "1920x1080", "-framerate", "30", "-i", "pipe:0", "-an",
                   "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-threads", "3", "-pix_fmt", "yuv420p", str(target)]
        with (output / f"fx-preview-{index + 1:02d}.log").open("w") as log:
            process = subprocess.Popen(command, stdin=subprocess.PIPE, stderr=log)
            try:
                scene = data["scenes"][item["scene"] - 1]
                for frame in range(item["frames"]):
                    process.stdin.write(compose(scene, (item["start_frame"] + frame) / 30, data["evidence"]).tobytes())
                process.stdin.close()
                if process.wait() != 0:
                    raise RuntimeError("Preview encoding failed")
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait()
        clips.append(target)
        print(f"PREVIEW segment {index + 1}/4", flush=True)
    listing = output / "fx-preview-concat.txt"
    listing.write_text("".join(f"file '{p.name}'\n" for p in clips), encoding="utf-8")
    with wave.open(str(output / "narration.wav")) as source, wave.open(str(output / "fx-preview.wav"), "wb") as target:
        target.setparams(source.getparams())
        for item in segments:
            scene = data["scenes"][item["scene"] - 1]
            source.setpos((scene["start_frame"] + item["start_frame"]) * 1600)
            target.writeframes(source.readframes(item["frames"] * 1600))
    target = output / "fx-preview.mp4"
    subprocess.run([ffmpeg, "-n", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
                    "-i", str(output / "fx-preview.wav"), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", str(target)], check=True)
    import av
    errors, count, pts_ok = [], 0, True
    boundaries = np.cumsum([0] + [s["frames"] for s in segments])
    with av.open(str(target)) as container:
        for frame in container.decode(video=0):
            pts_ok &= abs(float(frame.pts * frame.time_base) - count / 30) < .001
            if count % 120 == 0:
                index = int(np.searchsorted(boundaries[1:], count, side="right"))
                segment = segments[index]
                scene = data["scenes"][segment["scene"] - 1]
                t = (count - int(boundaries[index]) + segment["start_frame"]) / 30
                expected = np.asarray(compose(scene, t, data["evidence"]), dtype=np.float32)
                errors.append(float(np.abs(np.asarray(frame.to_image(), dtype=np.float32) - expected).mean()))
            count += 1
    decoded = np.frombuffer(subprocess.check_output([ffmpeg, "-v", "error", "-i", str(target), "-vn", "-ar", "48000", "-ac", "1", "-f", "f32le", "-"]), dtype="<f4")
    with wave.open(str(output / "fx-preview.wav")) as source:
        reference = np.frombuffer(source.readframes(source.getnframes()), dtype="<i2") / 32768
    correlation = float(np.corrcoef(decoded[:len(reference)], reference)[0, 1])
    report = {"segments": segments, "duration": 90, "frames": count, "samples": len(errors),
              "max_pixel_error": max(errors), "audio_correlation": correlation,
              "passed": count == 2700 and bool(pts_ok) and max(errors) < 4 and correlation > .98,
              "sha256": digest(target), "subjective_listening": "pending"}
    (output / "preview-validation.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2), flush=True)
    if not report["passed"]:
        raise RuntimeError("Preview verification failed")


if __name__ == "__main__":
    build()
