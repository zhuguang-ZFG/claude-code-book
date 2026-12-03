"""Package lesson 02B with independently runnable code and evidence-derived answers."""

import html
import json
import zipfile

from .stream_lesson import LESSON


def package(output, data):
    with zipfile.ZipFile(output / "exercise.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for name in ("exercise.mjs", "README.md", "answers.md"):
            archive.write(LESSON / name, name)
        archive.writestr("START.txt", "需要 Node.js 22+。在解压目录打开终端，运行：\n"
                         "node exercise.mjs\nnode exercise.mjs --json\nnode exercise.mjs --answers\n"
                         "无需安装 npm 依赖、密钥或网络；--json 查看完整轨迹，--answers 核对答案。\n")
    chapters = "".join(f'<button data-time="{s["start_frame"]/data["fps"]}">{s["id"]:02d} · {html.escape(s["title"])}'
                       f' <small>{int(s["start_frame"]/data["fps"])//60:02d}:{int(s["start_frame"]/data["fps"])%60:02d}</small></button>'
                       for s in data["scenes"])
    rows = ""
    labels = {"close_only": "只请求关闭", "signal_wired": "信号接上", "signal_ignored": "信号未接入"}
    for row in data["evidence"]["answers"]:
        values = [labels[row["scenario"]], *["是" if row[key] else "否" for key in (
            "signal", "exitedBeforeRelease", "cleanedBeforeRelease")], str(row["inventory"])]
        rows += "<tr>" + "".join(f"<td>{html.escape(value)}</td>" for value in values) + "</tr>"
    page = '''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>小电讲电路 · 卷一 02B</title><style>
body{margin:0;background:#f6f0e4;color:#222b32;font:18px/1.7 system-ui,sans-serif}main{max-width:1200px;margin:auto;padding:30px}
h1{font-size:36px}h2{font-size:25px}video{width:100%;aspect-ratio:16/9;background:#222b32;border-radius:14px}a{color:#286c8c}
.chapters{display:grid;grid-template-columns:1fr 1fr;gap:10px}button{background:#fffcf5;color:#222b32;border:1px solid #cbbfa9;border-radius:8px;padding:12px;text-align:left;font:inherit;cursor:pointer}
button:focus-visible,a:focus-visible{outline:3px solid #286c8c}small{color:#666}details{margin:20px 0;padding:15px;border:1px solid #cbbfa9}
table{border-collapse:collapse;width:100%;font-size:16px}td,th{border:1px solid #cbbfa9;padding:8px}pre{overflow:auto;background:#222b32;color:#fffcf5;padding:15px}
@media(max-width:650px){main{padding:15px}.chapters{grid-template-columns:1fr}h1{font-size:27px}table{font-size:12px}td,th{padding:3px}}
</style><main><p>小电讲电路 · 卷一 · 机制入门 02B</p><h1>按了停止，后台就停了吗？</h1>
<p>从逐条接收进度，到等待、取消和清理。跟着真实运行的离线实验，把不同状态分开查。</p>
<video id="lesson" controls playsinline preload="metadata" poster="cover.png" src="xiaodian-vol01-02b.mp4"></video>
<p id="status" aria-live="polite">可用目录跳转；预测和练习处留有停顿，也可以自行暂停。</p>
<p><a href="xiaodian-vol01-02b.mp4">打开视频</a> · <a href="xiaodian-vol01-02b.srt">字幕</a> · <a href="exercise.zip">离线练习</a> · <a href="cover.png">封面</a> · <a href="chapters.txt">章节时间表</a></p>
<h2>本集目录</h2><div class="chapters">''' + chapters + '''</div>
<h2>跟做</h2><p>需要 Node.js 22+。解压练习包，在解压目录运行，不需要模型密钥或第三方依赖。</p>
<pre>node exercise.mjs
node exercise.mjs --json</pre>
<p>先填写三组的取消通知、退出、清理和库存。退出与清理取自 beforeRelease：手动放行等待之前的记录。</p>
<details><summary>我填完了，展开答案与解释</summary><table><tr><th>场景</th><th>已发通知</th><th>放行前退出</th><th>放行前清理</th><th>库存</th></tr>''' + rows + '''</table>
<p>只请求关闭没有打断底层等待；发出取消后，还要由等待点响应。三组都没有撤销预留，因此库存仍为 3。本实验清理只是状态记录，不代表关闭了真实外部资源。</p></details>
<h2>接下来学什么</h2><p>02C：材料放不下，或者回答生成到一半被截断时，怎样区分继续、重试与整理材料。</p>
<p>本集没有真实模型、网络或子进程；动画按实验顺序展开，间隔用于讲解，不是速度测试。<a href="experiment.json">实验记录</a> · <a href="validation.json">技术检查</a>。主观试听待完成。</p>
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
