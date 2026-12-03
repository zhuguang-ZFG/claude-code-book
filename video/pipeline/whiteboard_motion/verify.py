"""Validate the rendered opening pilot against its approved audio and captions."""

import hashlib
import json
import subprocess

import av
import numpy as np

from render import ASSETS, CAPTIONS, DURATION, FPS, FRAMES, OUT, font, wrap


def probe(path):
    return json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)
    ]))


def audio_pcm(path):
    return subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(path), "-t", str(DURATION),
        "-map", "0:a:0", "-f", "s16le", "-acodec", "pcm_s16le", "pipe:1"
    ])


def main():
    target = OUT / "ch02-motion-pilot-v1.mp4"
    info = probe(target)
    video = next(s for s in info["streams"] if s["codec_type"] == "video")
    audio = next(s for s in info["streams"] if s["codec_type"] == "audio")
    count, last_pts = 0, None
    # Compare nearby rendered frames in each motion passage; fixed title/text
    # alone would not satisfy these change checks.
    pairs = [(3, 3.3), (10, 10.3), (17, 17.3), (42, 42.3), (52, 52.3)]
    wanted = {round(t * FPS) for pair in pairs for t in pair}
    samples = {}
    with av.open(str(target)) as container:
        for frame in container.decode(video=0):
            pts = float(frame.pts * frame.time_base)
            if last_pts is not None and pts <= last_pts:
                raise AssertionError("Video timestamps are not monotonic")
            if count in wanted:
                samples[count] = frame.to_ndarray(format="rgb24")
            last_pts = pts
            count += 1
    original_audio = audio_pcm(ASSETS / "ch02-whiteboard-xiaodian-narrated-v1.mp4")
    rendered_audio = audio_pcm(target)
    caption_layout = []
    for start, end, value in CAPTIONS:
        rows = wrap(value, 1536, 43)
        widths = [font(43).getlength(row) for row in rows]
        bottom = max(939 + index * 56 + font(43).getbbox(row, anchor="ma")[3]
                     for index, row in enumerate(rows))
        caption_layout.append({"start": start, "end": end, "rows": len(rows),
                               "maxWidth": max(widths), "bottom": bottom})
    motion = []
    for a, b in pairs:
        first, second = samples[round(a * FPS)], samples[round(b * FPS)]
        delta = np.abs(first[160:880].astype(float) - second[160:880])
        motion.append({"times": [a, b], "changedPixels": int(np.count_nonzero(delta.max(axis=2) > 12))})
    checks = {
        "full_video_decode": count == FRAMES,
        "video_format": video["width"] == 1920 and video["height"] == 1080
                        and video["codec_name"] == "h264" and video["r_frame_rate"] == "30/1",
        "video_duration": abs(float(video["duration"]) - DURATION) < 1 / FPS,
        "audio_format": audio["codec_name"] == "aac" and audio["sample_rate"] == "48000",
        "audio_video_duration": abs(float(audio["duration"]) - float(video["duration"])) < .06,
        "approved_audio_pcm_identical": original_audio == rendered_audio and len(rendered_audio) > 0,
        "captions_within_safe_area": all(c["maxWidth"] <= 1536 and c["bottom"] <= 1030 for c in caption_layout),
        "captions_valid_intervals": all(0 <= a < b <= DURATION for a, b, _ in CAPTIONS),
        "visible_motion_in_all_sampled_passages": all(item["changedPixels"] > 300 for item in motion),
    }
    report = {"passed": all(checks.values()), "checks": checks, "frames": count,
              "videoDuration": float(video["duration"]), "audioDuration": float(audio["duration"]),
              "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
              "audioPcmSha256": hashlib.sha256(rendered_audio).hexdigest(),
              "captionLayout": caption_layout, "motionSamples": motion,
              "limits": "Motion/art direction and listening quality still require human judgment; not a full-episode approval."}
    (OUT / "validation.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"passed": report["passed"], "checks": checks, "frames": count}, indent=2), flush=True)
    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
