"""Build, package and verify the complete 02A lesson from new recorded narration."""

import argparse
import bisect
import html
import json
from pathlib import Path
import subprocess
import sys
import wave
import zipfile

import numpy as np
from PIL import Image

from .chat_pilot import FPS, PAPER, BLUE, INK, ORANGE, text, timestamp
from .handdraw_overlay import PEN, FONT
from .intro_lesson import ROOT, LESSON, compose, setup, specifications, bookshelf
from .synthesize_narration import digest
from .visual_episode import centered
from .visual_showcase import executable

OUTPUT = ROOT / "video/ch02/out/vol01-02a-v1"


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
    payload = subprocess.check_output([sys.executable, str(LESSON / "exercise.py"), "--json"], cwd=ROOT)
    evidence = json.loads(payload)
    evidence["stdout"] = subprocess.check_output(
        [sys.executable, str(ROOT / "examples/harness/tool_roundtrip.py")], cwd=ROOT).decode("utf-8")
    evidence["source_sha256"] = digest(ROOT / "examples/harness/tool_roundtrip.py")
    write_json(output / "experiment.json", evidence)


def sample_frames(scene):
    values = [1, scene["duration"] - .2, scene["frames"] / FPS - .1,
              scene["writing_start"] + .8, scene["writing_start"] + 2.5]
    for beat in scene["beats"]:
        values.extend([max(0, beat["start"] - .1), beat["start"] + .8])
    return sorted({round(v * FPS) for v in values if 0 <= v < scene["frames"] / FPS})


def samples(output, data):
    entries = []
    for scene in data["scenes"]:
        frames = sample_frames(scene)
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
    text(cover, (150, 85), "小电讲电路   /   卷一 · 02A", 37, BLUE, True)
    text(cover, (150, 190), "工具做完了，", 92, INK, True)
    text(cover, (150, 310), "模型就知道了吗？", 92, INK, True)
    bookshelf(cover, p=1)
    centered(cover, 1460, 566, "结果存好了", 51, ORANGE, True)
    centered(cover, 1460, 653, "还得发过去", 51, BLUE, True)
    text(cover, (160, 850), "跟做一次工具调用 · 看懂成功、拒绝与次数上限", 42, INK)
    text(cover, (160, 930), "入门精讲 / 离线练习 / 附答案", 31, BLUE)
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
                    "-ar", "48000", "-c:a", "pcm_s16le", str(output / "narration.wav")], check=True)
    write_json(output / "loudness-first-pass.json", values)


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
    final = output / "xiaodian-vol01-02a.mp4"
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
    paths = [LESSON / name for name in ("script.md", "storyboard.json", "exercise.py", "README.md", "answers.md")]
    paths += [ROOT / p for p in specifications()["sources"]]
    paths += [Path(__file__), PEN, FONT]
    paths += [Path(__file__).with_name(name + ".py") for name in (
        "intro_lesson", "chat_pilot", "visual_episode", "handdraw_overlay", "whiteboard_strokes", "lively_overlay", "synthesize_narration")]
    return {str(p): digest(p) for p in paths}


def package(output, data):
    with zipfile.ZipFile(output / "exercise.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for path in [ROOT / "examples/harness/tool_roundtrip.py", ROOT / "examples/harness/tool-roundtrip.md",
                     *[LESSON / name for name in ("exercise.py", "README.md", "answers.md")]]:
            archive.write(path, path.relative_to(ROOT).as_posix())
        archive.writestr("START.txt", "解压后在此目录打开终端，运行：\n"
                         "python video/series/lessons/vol01-02a/exercise.py\n"
                         "加 --answers 核对答案。只需 Python 3.12+，不需要密钥或网络。\n")
    chapters = "".join(f'<button data-time="{s["start_frame"]/FPS}">{s["id"]:02d} · {html.escape(s["title"])}'
                       f' <small>{int(s["start_frame"]/FPS)//60:02d}:{int(s["start_frame"]/FPS)%60:02d}</small></button>'
                       for s in data["scenes"])
    page = '''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>小电讲电路 · 卷一 02A</title><style>
body{margin:0;background:#f6f0e4;color:#222b32;font:18px/1.7 system-ui,sans-serif}main{max-width:1200px;margin:auto;padding:30px}
h1{font-size:36px}h2{font-size:25px}video{width:100%;aspect-ratio:16/9;background:#222b32;border-radius:14px}a{color:#286c8c}
.chapters{display:grid;grid-template-columns:1fr 1fr;gap:10px}button{background:#fffcf5;color:#222b32;border:1px solid #cbbfa9;border-radius:8px;padding:12px;text-align:left;font:inherit;cursor:pointer}
button:focus-visible,a:focus-visible{outline:3px solid #286c8c}small{color:#666}details{margin:20px 0;padding:15px;border:1px solid #cbbfa9}
table{border-collapse:collapse;width:100%;font-size:16px}td,th{border:1px solid #cbbfa9;padding:8px}pre{overflow:auto;background:#222b32;color:#fffcf5;padding:15px}
@media(max-width:650px){main{padding:15px}.chapters{grid-template-columns:1fr}h1{font-size:27px}table{font-size:13px}td,th{padding:4px}}
</style><main><p>小电讲电路 · 卷一 · 入门精讲 02A</p><h1>工具做完了，模型就知道了吗？</h1>
<p>从读文件认识角色，再运行书店库存实验。看懂结果产生、存入历史、进入下一次请求三个时点。</p>
<video id="lesson" controls playsinline preload="metadata" poster="cover.png" src="xiaodian-vol01-02a.mp4"></video>
<p id="status" aria-live="polite">可用目录跳转；预测题与练习处留有停顿，也可以自行暂停。</p>
<p><a href="xiaodian-vol01-02a.mp4">打开视频</a> · <a href="xiaodian-vol01-02a.srt">字幕</a> · <a href="exercise.zip">下载离线练习</a> · <a href="cover.png">封面</a></p>
<h2>本集目录</h2><div class="chapters">''' + chapters + '''</div>
<h2>跟做</h2><p>解压练习包，在解压目录打开终端，运行下面的命令。只用 Python 3.12+ 标准库，不需要模型密钥。</p>
<pre>python video/series/lessons/vol01-02a/exercise.py</pre>
<p>先填写：允许、拒绝、只请求一次时，库存、执行次数、历史中的结果、后续请求中的结果各是什么。</p>
<details><summary>我填完了，展开答案与解释</summary>
<table><tr><th>场景</th><th>库存</th><th>执行</th><th>历史有结果</th><th>后续请求有结果</th></tr>
<tr><td>allow</td><td>3</td><td>1</td><td>是</td><td>是</td></tr>
<tr><td>deny</td><td>5</td><td>0</td><td>是，拒绝</td><td>是，拒绝</td></tr>
<tr><td>limit</td><td>3</td><td>1</td><td>是</td><td>否</td></tr></table>
<p>停止循环没有撤销预留；正常结束不代表业务成功。用库存状态、结果记录和当时发送的请求快照逐项核对。</p></details>
<h2>接下来学什么</h2><p>02B：进度怎样一条条送出来，停止通知怎样传下去。02A 不要求先懂生成器。</p>
<p>本集使用预设模型响应的离线教学实验，动画按执行顺序讲解，不是产品录屏。技术证据：<a href="experiment.json">实验记录</a> · <a href="validation.json">验证报告</a>。主观试听待完成。</p>
</main><script>const v=document.querySelector('#lesson'),status=document.querySelector('#status');
document.querySelectorAll('[data-time]').forEach(b=>b.addEventListener('click',async()=>{
 if(v.readyState<1){status.textContent='视频尚未加载，请稍后重试。';return;}
 v.currentTime=Number(b.dataset.time);v.scrollIntoView({block:'center'});
 try{await v.play();status.textContent=b.textContent;}catch{status.textContent='请点击播放器继续播放。';}
}));v.addEventListener('error',()=>status.textContent='视频无法加载，请检查文件或单独打开视频。');</script></html>'''
    (output / "index.html").write_text(page, encoding="utf-8")


def verify(output):
    import av

    data = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    target = output / data["output"]
    scenes = data["scenes"]
    starts = [s["start_frame"] for s in scenes]
    wanted = {s["start_frame"] + frame for s in scenes for frame in sample_frames(s)}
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
    collect_evidence(output)
    data = setup(output)
    samples(output, data)
    if args.samples_only:
        return
    normalize_audio(output, data)
    data["source_hashes"] = source_hashes()
    render(output, data)
    write_json(output / "manifest.json", data)
    package(output, data)
    verify(output)


if __name__ == "__main__":
    main()
