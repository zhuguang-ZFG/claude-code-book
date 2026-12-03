"""Package lesson 02C with independently runnable code and evidence-derived answers."""

import html
import json
import zipfile

from .limits_lesson import LESSON, ROOT


def package(output, data):
    with zipfile.ZipFile(output / "exercise.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for name in ("exercise.py", "README.md", "answers.md"):
            archive.write(LESSON / name, name)
        archive.write(ROOT / "examples/harness/tool_roundtrip.py", "tool_roundtrip.py")
        archive.writestr("START.txt", "需要 Python 3.10+。在解压目录打开终端，运行：\n"
                         "python exercise.py\npython exercise.py --json\npython exercise.py --answers\n"
                         "只需 Python 标准库，无需第三方依赖、密钥或网络；--json 查看完整轨迹，--answers 核对答案。\n")
    chapters = "".join(f'<button data-time="{s["start_frame"]/data["fps"]}">{s["id"]:02d} · {html.escape(s["title"])}'
                       f' <small>{int(s["start_frame"]/data["fps"])//60:02d}:{int(s["start_frame"]/data["fps"])%60:02d}</small></button>'
                       for s in data["scenes"])
    rows = ""
    labels = {"unchanged": "原样重发", "compact": "整理后重发", "limited": "继续但限两次"}
    for row in data["evidence"]["answers"]:
        values = [labels[row["scenario"]], str(row["requests"]), str(row["accepted"]), row["status"]]
        rows += "<tr>" + "".join(f"<td>{html.escape(value)}</td>" for value in values) + "</tr>"
    page = '''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>小电讲电路 · 卷一 02C</title><style>
body{margin:0;background:#f6f0e4;color:#222b32;font:18px/1.7 system-ui,sans-serif}main{max-width:1200px;margin:auto;padding:30px}
h1{font-size:36px}h2{font-size:25px}video{width:100%;aspect-ratio:16/9;background:#222b32;border-radius:14px}a{color:#286c8c}
.chapters{display:grid;grid-template-columns:1fr 1fr;gap:10px}button{background:#fffcf5;color:#222b32;border:1px solid #cbbfa9;border-radius:8px;padding:12px;text-align:left;font:inherit;cursor:pointer}
button:focus-visible,a:focus-visible{outline:3px solid #286c8c}small{color:#666}details{margin:20px 0;padding:15px;border:1px solid #cbbfa9}
table{border-collapse:collapse;width:100%;font-size:16px}td,th{border:1px solid #cbbfa9;padding:8px}pre{overflow:auto;background:#222b32;color:#fffcf5;padding:15px}
@media(max-width:650px){main{padding:15px}.chapters{grid-template-columns:1fr}h1{font-size:27px}table{font-size:12px}td,th{padding:3px}}
</style><main><p>小电讲电路 · 卷一 · 运行边界 02C</p><h1>材料放不下，回答被截断怎么办</h1>
<p>先分清输入拒绝和输出截断，再检查请求快照、恢复次数与工具副作用。</p>
<video id="lesson" controls playsinline preload="metadata" poster="cover.png" src="xiaodian-vol01-02c.mp4"></video>
<p id="status" aria-live="polite">可用目录跳转；预测和练习处留有停顿，也可以自行暂停。</p>
<p><a href="xiaodian-vol01-02c.mp4">打开视频</a> · <a href="xiaodian-vol01-02c.srt">字幕</a> · <a href="exercise.zip">离线练习</a> · <a href="cover.png">封面</a> · <a href="chapters.txt">章节时间表</a></p>
<h2>本集目录</h2><div class="chapters">''' + chapters + '''</div>
<h2>跟做</h2><p>需要 Python 3.10+。解压练习包，在解压目录运行，不需要模型密钥或第三方依赖。</p>
<pre>python exercise.py
python exercise.py --json</pre>
<p>先填写三组的请求次数、接受次数与最终状态，再读每次请求携带的材料。</p>
<details><summary>我填完了，展开答案与解释</summary><table><tr><th>场景</th><th>请求次数</th><th>接受次数</th><th>最终状态</th></tr>''' + rows + '''</table>
<p>原样再发仍超限；整理后保留约束与事实才可继续；两次都接受也可能只收到四条，任务尚未完成。工具参数不完整时拒绝执行；整项重跑前另查副作用。</p></details>
<h2>接下来学什么</h2><p>02D：不用真实模型，怎样用测试检查该继续还是该停止。</p>
<p>本集是离线预设响应实验。格数不是 token；容量、输出额度和重试次数都是练习配置。摘要为手写，未实现生产恢复器。动画间隔不是实测耗时。<a href="experiment.json">实验记录</a> · <a href="validation.json">技术检查</a>。主观试听待完成。</p>
</main><script>const v=document.querySelector('#lesson'),status=document.querySelector('#status');
const chapters=[...document.querySelectorAll('[data-time]')];
function updateChapter(){const b=chapters.filter(b=>Number(b.dataset.time)<=v.currentTime).at(-1);if(b)status.textContent=b.textContent;}
chapters.forEach(b=>b.addEventListener('click',async()=>{
 if(v.readyState<1){status.textContent='视频尚未加载，请稍后重试。';return;}
 v.currentTime=Number(b.dataset.time);v.scrollIntoView({block:'center'});
 try{await v.play();updateChapter();}catch{status.textContent='请点击播放器继续播放。';}
}));v.addEventListener('timeupdate',updateChapter);
v.addEventListener('error',()=>status.textContent='视频无法加载，请检查文件或单独打开视频。');</script></html>'''
    (output / "index.html").write_text(page, encoding="utf-8")
    lines = []
    for scene in data["scenes"]:
        seconds = int(scene["start_frame"] / data["fps"])
        lines.append(f"{seconds//60:02d}:{seconds%60:02d} {scene['title']}")
    (output / "chapters.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    # Keep a compact text record beside the package for a fresh independent run.
    (output / "answers.json").write_text(json.dumps(data["evidence"]["answers"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
