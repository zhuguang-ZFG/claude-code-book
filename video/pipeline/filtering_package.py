"""Package 03D, its local player and the independently runnable exercise."""

import html
import json
import zipfile

from .filtering_lesson import LESSON


def package(output, data):
    with zipfile.ZipFile(output / "exercise.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for name in ("exercise.py", "test_exercise.py", "README.md", "answers.md", "tool_visibility.py", "tool_roundtrip.py", "source-notes.md", "script.md", "storyboard.json"):
            archive.write(LESSON / name, name)
        archive.writestr("START.txt", "需要 Python 3.12+，仅用标准库，无密钥或网络。\n"
                         "python exercise.py --case A（依次替换为 B / C / D）\n"
                         "先写停点、执行次数、库存和下一步，再运行 python exercise.py --answers。\n"
                         "python exercise.py --test 应十项通过、退出 0。\n"
                         "本课是独立教学实现，不是真实模型服务、完整 Schema 库或生产鉴权。\n")
    chapters = "".join(f'<button data-time="{s["start_frame"]/data["fps"]}">{s["id"]:02d} · {html.escape(s["title"])}'
                       f' <small>{int(s["start_frame"]/data["fps"])//60:02d}:{int(s["start_frame"]/data["fps"])%60:02d}</small></button>'
                       for s in data["scenes"])
    rows = ""
    for row in data["evidence"]["answers"]:
        values = [row["case"], row["stage"], str(row["executions"]), str(row["inventory"]), row["label"]]
        rows += "<tr>" + "".join(f"<td>{html.escape(value)}</td>" for value in values) + "</tr>"
    page = '''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>小电讲电路 · 卷一 03D</title><style>
body{margin:0;background:#f6f0e4;color:#222b32;font:18px/1.7 system-ui,sans-serif}main{max-width:1200px;margin:auto;padding:30px}
h1{font-size:36px}h2{font-size:25px}video{width:100%;aspect-ratio:16/9;background:#222b32;border-radius:14px}a{color:#286c8c}
.chapters{display:grid;grid-template-columns:1fr 1fr;gap:10px}button{background:#fffcf5;color:#222b32;border:1px solid #cbbfa9;border-radius:8px;padding:12px;text-align:left;font:inherit;cursor:pointer}
button:focus-visible,a:focus-visible{outline:3px solid #286c8c}small{color:#666}details{margin:20px 0;padding:15px;border:1px solid #cbbfa9}
table{border-collapse:collapse;width:100%;font-size:16px}td,th{border:1px solid #cbbfa9;padding:8px;overflow-wrap:anywhere}pre{overflow:auto;background:#222b32;color:#fffcf5;padding:15px}
@media(max-width:650px){main{padding:15px}.chapters{grid-template-columns:1fr}h1{font-size:27px}table{font-size:12px}td,th{padding:3px}}
</style><main><p>小电讲电路 · 卷一 · 工具筛选与配置 03D</p><h1>同一份目录，为什么清单不一样</h1>
<p>同一份目录，只改一个条件，看清单与执行如何变化。前置：03C 的发现与加载。</p>
<video id="lesson" controls playsinline preload="metadata" poster="cover.png" src="xiaodian-vol01-03d.mp4"></video>
<p id="status" aria-live="polite">可用目录跳转；预测和练习处留有停顿，也可以自行暂停。</p>
<p><a href="xiaodian-vol01-03d.mp4">完整视频</a> · <a href="fx-preview.mp4">90 秒样片</a> · <a href="xiaodian-vol01-03d.srt">字幕</a> · <a href="exercise.zip">离线练习</a> · <a href="cover.png">封面</a> · <a href="chapters.txt">章节时间表</a></p>
<h2>本集目录</h2><div class="chapters">''' + chapters + '''</div>
<h2>四组记录，你来找停点</h2><p>需要 Python 3.12+。解压练习包，在解压目录运行；不需要模型密钥或第三方依赖。</p>
<pre>python exercise.py --case A
python exercise.py --case B
python exercise.py --case C
python exercise.py --case D</pre>
<p>写下停在哪一层、是否进入执行、剩余库存与下一步。每组独立运行，先查记录，再展开答案。</p>
<details><summary>我写完了，展开答案与解释</summary><table><tr><th>案例</th><th>停点</th><th>执行次数</th><th>库存</th><th>判断</th></tr>''' + rows + '''</table>
<p>A 模式未选入；B 开关未启用；C 本轮提供但权限拒绝；D 同样清单、限额允许，预留成功。</p></details>
<p><code>python exercise.py --test</code> 运行十项检查；<code>--answers</code> 核对答案，<code>--json</code> 查看完整对照。</p>
<h2>接下来学什么</h2><p>03E：命令执行工具怎样提交任务、结束执行和核对结果。</p>
<p>本集是本地筛选教学模型：模式、隐藏名单与限额均为自定规则；调用由脚本指定，库存仅在内存里。没有真实模型请求、MCP 合并或缓存测量。<a href="experiment.json">实验记录</a> · <a href="validation.json">技术检查</a> · <a href="soundtrack-validation.json">混音检查</a>。主观试听待完成。</p>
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
    (output / "answers.json").write_text(json.dumps(data["evidence"]["answers"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
