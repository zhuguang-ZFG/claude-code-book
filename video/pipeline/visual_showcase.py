"""Render and verify four curriculum examples, preserving the approved v5 master."""

import argparse
import html
import json
from pathlib import Path
import shutil
import subprocess
import wave

import numpy as np
from PIL import Image, ImageDraw

from .chat_pilot import FPS, PAPER, BLUE, font, timestamp
from .handdraw_overlay import PEN, FONT
from .synthesize_narration import digest
from .visual_episode import LEVELS, TITLES, compose, prepare, writing_start

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SOURCE = ROOT / "video/ch02/out/chat-v5-plain-paced-final"
DEFAULT_OUTPUT = ROOT / "video/ch02/out/collection-visual-v6"


def executable(name):
    result = shutil.which(name)
    fallback = Path(f"C:/Users/zhugu/scoop/apps/ffmpeg/current/bin/{name}.exe")
    if result:
        return result
    if fallback.is_file():
        return str(fallback)
    raise FileNotFoundError(f"{name} is required")


def load_source(source):
    data = json.loads((source / "manifest.json").read_text(encoding="utf-8"))
    for filename, expected in [(data["output"], data["video_sha256"]), ("mix.wav", data["mix_sha256"])]:
        if digest(source / filename) != expected:
            raise ValueError(f"Source changed: {filename}")
    scenes = [prepare(s) for s in data["scenes"] if s["id"] in (1, 2, 3, 13)]
    if [s["id"] for s in scenes] != [1, 2, 3, 13]:
        raise ValueError("Expected source scenes 1, 2, 3, 13")
    return data, scenes


def sample_times(scene):
    values = [1, scene["duration"] - .2]
    for t in scene["visual_anchors"].values():
        values.extend([max(0, t - .1), min(t + .6, scene["duration"] - .1)])
    start = writing_start(scene)
    values.extend([start + .9, start + 2.5])
    return sorted({round(t * FPS) for t in values if 0 <= t < scene["frames"] / FPS})


def samples(output, scenes):
    rows = []
    for scene in scenes:
        points = sample_times(scene)
        chosen = [points[round(i * (len(points) - 1) / 5)] for i in range(6)]
        sheet = Image.new("RGB", (1440, 1287), PAPER)
        for i, frame in enumerate(chosen):
            im = compose(scene, frame / FPS)
            name = f"scene-{scene['id']:02d}-frame-{frame:04d}.jpg"
            im.save(output / name, quality=93)
            x, y = (i % 2) * 720, (i // 2) * 429
            sheet.paste(im.resize((720, 405)), (x, y))
            ImageDraw.Draw(sheet).text((x + 12, y + 405), f"scene {scene['id']} / {frame / FPS:.2f}s",
                                       font=font(18), fill=BLUE)
            rows.append({"scene": scene["id"], "frame": frame, "file": name})
        sheet.save(output / f"contact-{scene['id']:02d}.jpg", quality=92)
    (output / "samples.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")


def slice_audio(source, output, scene):
    target = output / f"scene-{scene['id']:02d}.wav"
    with wave.open(str(source / "mix.wav")) as stream:
        if (stream.getframerate(), stream.getnchannels(), stream.getsampwidth()) != (48000, 1, 2):
            raise ValueError("Expected 48 kHz mono PCM source")
        stream.setpos(scene["start_frame"] * 1600)
        pcm = stream.readframes(scene["frames"] * 1600)
    if len(pcm) != scene["frames"] * 3200:
        raise ValueError("Source audio is shorter than the requested scene")
    with wave.open(str(target), "wb") as out:
        out.setparams((1, 2, 48000, 0, "NONE", "not compressed"))
        out.writeframes(pcm)
    return target


def render_scene(source, output, data, scene):
    ffmpeg = executable("ffmpeg")
    stem = f"scene-{scene['id']:02d}"
    target = output / f"{stem}-new.mp4"
    if target.exists():
        raise FileExistsError(f"Choose a new output directory; refusing to overwrite {target}")
    audio = slice_audio(source, output, scene)
    temporary = output / f"{stem}-rendering.mp4"
    command = [ffmpeg, "-y", "-v", "error", "-f", "rawvideo", "-pixel_format", "rgb24",
               "-video_size", "1920x1080", "-framerate", str(FPS), "-i", "pipe:0", "-i", str(audio),
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-threads", "4", "-pix_fmt", "yuv420p",
               "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(temporary)]
    with (output / f"{stem}-render.log").open("w") as log:
        proc = subprocess.Popen(command, stdin=subprocess.PIPE, stderr=log)
        try:
            for frame in range(scene["frames"]):
                proc.stdin.write(compose(scene, frame / FPS).tobytes())
                if frame % 300 == 0:
                    print(f"SCENE {scene['id']} FRAME {frame}/{scene['frames']}", flush=True)
            proc.stdin.close()
            if proc.wait() != 0:
                raise RuntimeError(f"Render failed: {stem}-render.log")
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
    temporary.replace(target)
    # Same scene from the original master; audio is supplied by the new clip only in the viewer.
    old = output / f"{stem}-old.mp4"
    subprocess.run([ffmpeg, "-n", "-v", "error", "-ss", str(scene["start_frame"] / FPS),
                    "-i", str(source / data["output"]), "-t", str(scene["frames"] / FPS),
                    "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-threads", "4",
                    "-movflags", "+faststart", str(old)], check=True)
    target.with_suffix(".srt").write_text("\n".join(
        f"{i + 1}\n{timestamp(c['start'])} --> {timestamp(c['end'])}\n{c['text']}\n"
        for i, c in enumerate(scene["cues"])), encoding="utf-8")
    print(f"RENDERED {target.name}", flush=True)
    return {"scene": scene["id"], "output": target.name, "sha256": digest(target),
            "old": old.name, "old_sha256": digest(old), "audio": audio.name, "audio_sha256": digest(audio)}


def verify(output):
    import av

    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    source = Path(manifest["source"])
    load_source(source)
    checks = []
    for item, scene in zip(manifest["clips"], manifest["scenes"], strict=True):
        path = output / item["output"]
        wanted = set(sample_times(scene))
        errors, timestamps, count, size_ok = [], True, 0, True
        with av.open(str(path)) as container:
            for frame in container.decode(video=0):
                timestamps &= abs(float(frame.pts * frame.time_base) - count / FPS) < .001
                size_ok &= (frame.width, frame.height) == (1920, 1080)
                if count in wanted:
                    expected = np.asarray(compose(scene, count / FPS), dtype=np.float32)
                    errors.append(float(np.abs(np.asarray(frame.to_image(), dtype=np.float32) - expected).mean()))
                count += 1
        decoded = np.frombuffer(subprocess.check_output([
            executable("ffmpeg"), "-v", "error", "-i", str(path), "-vn", "-ar", "48000", "-ac", "1",
            "-f", "f32le", "-"],), dtype="<f4")
        with wave.open(str(output / item["audio"])) as sound:
            pcm = sound.readframes(sound.getnframes())
            expected_sound = np.frombuffer(pcm, dtype="<i2") / 32768
        with wave.open(str(source / "mix.wav")) as original:
            original.setpos(scene["start_frame"] * 1600)
            unchanged = pcm == original.readframes(scene["frames"] * 1600)
        length = min(len(decoded), len(expected_sound))
        correlation = float(np.corrcoef(decoded[:length], expected_sound[:length])[0, 1])
        probe = json.loads(subprocess.check_output([executable("ffprobe"), "-v", "error", "-show_streams",
                                                   "-of", "json", str(path)]))
        audio_stream = next(s for s in probe["streams"] if s["codec_type"] == "audio")
        result = {"scene": scene["id"], "frames": count, "samples": len(errors), "max_pixel_error": max(errors),
                  "audio_correlation": correlation, "checks": {
                      "source_pcm_exact": unchanged, "size": size_ok, "frames": count == scene["frames"],
                      "timestamps": bool(timestamps), "samples": len(errors) == len(wanted) and max(errors) < 4,
                      "audio": correlation > .98 and abs(len(decoded) - len(expected_sound)) < 2048,
                      "duration": abs(float(audio_stream["duration"]) - scene["frames"] / FPS) < .1,
                      "video_hash": digest(path) == item["sha256"],
                      "audio_hash": digest(output / item["audio"]) == item["audio_sha256"],
                      "old_hash": digest(output / item["old"]) == item["old_sha256"]}}
        checks.append(result)
        print(json.dumps(result), flush=True)
    sources_ok = all(digest(Path(path)) == sha for path, sha in manifest["renderer_sources"].items())
    report = {"clips": checks, "source_master_unchanged": True, "renderer_sources_unchanged": sources_ok,
              "passed": sources_ok and all(all(c["checks"].values()) for c in checks),
              "subjective_listening": "pending", "timing": "provider word boundaries; not independent forced alignment"}
    (output / "validation.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if not report["passed"]:
        raise RuntimeError("Visual showcase validation failed")
    return report


def review(output, scenes):
    sections = []
    for scene in scenes:
        number = scene["id"]
        sections.append(f'''<section><h2>{html.escape(LEVELS[number])} · {html.escape(TITLES[number])}</h2>
<p>原素材第 {number} 幕 · {scene['frames'] / FPS:.1f} 秒 · 新版保留原旁白；只播放右侧声音。</p>
<div class="pair"><figure><figcaption>原画面</figcaption><video class="old" muted playsinline preload="metadata"
src="scene-{number:02d}-old.mp4"></video></figure><figure><figcaption>增强画面</figcaption>
<video class="new" controls playsinline preload="metadata" poster="contact-{number:02d}.jpg"
src="scene-{number:02d}-new.mp4"></video></figure></div>
<p class="status" aria-live="polite">使用增强画面的播放与进度条，两边同步。</p>
<p><a href="scene-{number:02d}-new.mp4">单独打开增强视频</a> · <a href="scene-{number:02d}-new.srt">字幕</a>
 · <a href="contact-{number:02d}.jpg">关键帧</a></p></section>''')
    page = '''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>小电讲电路 · 过程动画对照</title><style>
body{margin:0;background:#f6f0e4;color:#222b32;font:17px/1.7 system-ui,sans-serif}main{max-width:1750px;margin:auto;padding:32px}
h1{font-size:34px}h2{font-size:25px}section{border-top:1px solid #cbbfa9;margin-top:40px;padding-top:18px}.pair{display:grid;grid-template-columns:1fr 1fr;gap:20px}
figure{margin:0;min-width:0}figcaption{font-weight:bold;margin-bottom:8px}video{width:100%;background:#222b32;border-radius:12px;aspect-ratio:16/9}
a{color:#246782}.status{color:#596468}@media(max-width:850px){main{padding:18px}.pair{grid-template-columns:1fr}h1{font-size:28px}}
</style><main><h1>小电讲电路 · 过程动画对照</h1>
<p>十二卷精讲大合集的画面制作样片。先看入门，再看机制；工程测试单独列为进阶。
这些片段保留第 2 章原旁白，正式课程还要补齐前置介绍、跟做、练习与新配音。</p>
<p>保留署名笔、手写重点与小灯泡；增加停止通知、文件读取、消息传递和测试入口替换。
技术检查见 <a href="validation.json">验证报告</a>；主观试听仍待完成。</p>''' + "\n".join(sections) + '''</main><script>
document.querySelectorAll('section').forEach(section=>{
 const old=section.querySelector('.old'), next=section.querySelector('.new'), status=section.querySelector('.status');
 const sync=()=>{if(Number.isFinite(old.duration)&&Math.abs(old.currentTime-next.currentTime)>.12)old.currentTime=next.currentTime;};
 next.addEventListener('play',async()=>{
   document.querySelectorAll('.new').forEach(v=>{if(v!==next)v.pause();});
   sync();old.playbackRate=next.playbackRate;
   try{await old.play();if(next.paused)old.pause();status.textContent='同声对照中；旧版静音。';}
   catch{next.pause();status.textContent='旧版未能播放，请重试或单独打开增强视频。';}
 });
 next.addEventListener('pause',()=>old.pause());next.addEventListener('ended',()=>old.pause());
 next.addEventListener('seeking',sync);next.addEventListener('timeupdate',sync);
 next.addEventListener('ratechange',()=>{old.playbackRate=next.playbackRate;});
 [old,next].forEach(v=>v.addEventListener('error',()=>{old.pause();next.pause();status.textContent='视频加载失败，请检查本地文件。';}));
});</script></html>'''
    (output / "index.html").write_text(page, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--samples-only", action="store_true")
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    source, output = args.source.resolve(), args.output.resolve()
    if output == source or source in output.parents or output in source.parents:
        raise ValueError("Source and output must be separate sibling directories")
    if args.verify_only:
        verify(output)
        return
    data, scenes = load_source(source)
    if any(output.glob("scene-*-new.mp4")) or (output / "manifest.json").exists():
        raise FileExistsError("Existing rendered output: choose a new directory")
    output.mkdir(parents=True, exist_ok=True)
    samples(output, scenes)
    if args.samples_only:
        return
    clips = [render_scene(source, output, data, scene) for scene in scenes]
    files = [Path(__file__), Path(__file__).with_name("visual_episode.py"), PEN, FONT,
             Path(__file__).with_name("chat_pilot.py"), Path(__file__).with_name("lively_overlay.py"),
             Path(__file__).with_name("handdraw_overlay.py"), Path(__file__).with_name("whiteboard_strokes.py")]
    manifest = {"source": str(source), "source_manifest_sha256": digest(source / "manifest.json"),
                "source_video_sha256": data["video_sha256"], "scenes": scenes, "clips": clips,
                "renderer_sources": {str(p): digest(p) for p in files},
                "purpose": "collection-preparation-clips-not-finished-lessons", "fps": FPS}
    (output / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    review(output, scenes)
    verify(output)


if __name__ == "__main__":
    main()
