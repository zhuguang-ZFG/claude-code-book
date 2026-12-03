"""Decode every episode frame; compare timed output and approved narration."""

import hashlib
import json
import subprocess

import av
import numpy as np

import render as pilot
from full_scenes import CAPTIONS, DURATION, FPS, FRAMES, OUT, OUTPUT, SCENES, full_compose
from render_full import digest, timeline


def pcm_digest(path):
    command = ["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:a:0",
               "-f", "s16le", "-acodec", "pcm_s16le", "pipe:1"]
    process = subprocess.Popen(command, stdout=subprocess.PIPE)
    checksum, length = hashlib.sha256(), 0
    try:
        for chunk in iter(lambda: process.stdout.read(1024 * 1024), b""):
            checksum.update(chunk)
            length += len(chunk)
        process.stdout.close()
        if process.wait() != 0:
            raise RuntimeError("Audio decoding failed")
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
    return {"sha256": checksum.hexdigest(), "bytes": length}


def main():
    data = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(OUTPUT)
    ]))
    video = next(s for s in data["streams"] if s["codec_type"] == "video")
    audio = next(s for s in data["streams"] if s["codec_type"] == "audio")
    sample_times = json.loads((OUT / "sample-index.json").read_text(encoding="utf-8"))
    wanted = {round(record["time"] * FPS) for record in sample_times}
    for _, start, end in timeline():
        wanted.update([start + 15, end - 7])
    drawing = pilot.DrawingClip()
    errors, count, timestamp_errors = [], 0, []
    try:
        with av.open(str(OUTPUT)) as container:
            for frame in container.decode(video=0):
                timestamp = float(frame.pts * frame.time_base)
                if abs(timestamp - count / FPS) > .001:
                    timestamp_errors.append({"frame": count, "time": timestamp})
                if count in wanted:
                    decoded = frame.to_image().convert("RGB")
                    expected = full_compose(count / FPS, drawing)
                    # Compare every pixel, including text; allow normal H.264 quantization.
                    difference = np.abs(np.asarray(decoded).astype(np.int16) - np.asarray(expected).astype(np.int16))
                    error = float(difference.mean())
                    errors.append({"frame": count, "seconds": count / FPS, "meanPixelError": round(error, 4)})
                if count % 3000 == 0:
                    print(f"DECODE={count}/{FRAMES}", flush=True)
                count += 1
    finally:
        drawing.cap.release()
    original_audio = pcm_digest(pilot.ASSETS / "ch02-whiteboard-xiaodian-narrated-v1.mp4")
    final_audio = pcm_digest(OUTPUT)
    captions = []
    for start, end, value in CAPTIONS:
        rows = pilot.wrap(value, 1536, 43)
        widths = [pilot.font(43).getlength(row) for row in rows]
        bottom = max(939 + i * 56 + pilot.font(43).getbbox(row, anchor="ma")[3] for i, row in enumerate(rows))
        captions.append({"start": start, "end": end, "width": max(widths), "bottom": bottom})
    storyboard_ok = all(
        scene["beats"][0] == scene["start"]
        and scene["beats"] == sorted(set(scene["beats"]))
        and scene["beats"][-1] < (SCENES[i + 1]["start"] if i + 1 < len(SCENES) else DURATION)
        and (scene["layout"] == "pilot" or len(scene["beats"]) == len(scene["labels"]) == len(scene["notes"]))
        for i, scene in enumerate(SCENES)
    )
    checks = {
        "complete_frame_decode": count == FRAMES,
        "continuous_frame_timestamps": not timestamp_errors,
        "format_1080p30_h264": video["width"] == 1920 and video["height"] == 1080
                               and video["r_frame_rate"] == "30/1" and video["codec_name"] == "h264",
        "audio_aac_48khz": audio["codec_name"] == "aac" and audio["sample_rate"] == "48000",
        "duration": abs(float(video["duration"]) - DURATION) < .02,
        "audio_video_duration": abs(float(audio["duration"]) - DURATION) < .04,
        "full_original_audio_pcm_identical": original_audio == final_audio and final_audio["bytes"] > 0,
        "sampled_frames_match_storyboard": len(errors) == len(wanted) and max(e["meanPixelError"] for e in errors) < 2.0,
        "all_223_captions_fit": len(captions) == 223 and all(c["width"] <= 1536 and c["bottom"] <= 1030 for c in captions),
        "caption_intervals": all(0 <= c["start"] < c["end"] <= DURATION for c in captions),
        "sidecar_subtitles_identical": all(digest(OUTPUT.with_suffix("." + ext)) == digest(
            (pilot.ASSETS / "ch02-whiteboard-xiaodian-narrated-v1.mp4").with_suffix("." + ext)) for ext in ("srt", "vtt")),
        "storyboard_intervals": storyboard_ok,
    }
    report = {"passed": all(checks.values()), "checks": checks, "frames": count,
              "duration": DURATION, "sizeBytes": OUTPUT.stat().st_size, "sha256": digest(OUTPUT),
              "audio": final_audio, "timedFrameComparisons": errors, "timestampErrors": timestamp_errors,
              "captions": captions, "limitations": "字幕沿用原有估算时间轴；自动检查不代替主观试听与成片审阅。"}
    (OUT / "validation.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"passed": report["passed"], "checks": checks, "comparedFrames": len(errors)}, ensure_ascii=False, indent=2), flush=True)
    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
