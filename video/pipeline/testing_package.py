"""Package lesson 02D with independently runnable code and evidence-derived answers."""

import html
import json
import zipfile

from .testing_lesson import LESSON, ROOT


def package(output, data):
    with zipfile.ZipFile(output / "exercise.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for name in ("exercise.py", "test_exercise.py", "README.md", "answers.md"):
            archive.write(LESSON / name, name)
        archive.write(ROOT / "examples/harness/tool_roundtrip.py", "tool_roundtrip.py")
        archive.writestr("START.txt", "需要 Python 3.10+。在解压目录打开终端，运行：\n"
                         "python exercise.py --test\npython exercise.py --json\npython exercise.py --answers\npython exercise.py --demo-red\n"
                         "只需 Python 标准库，无需第三方依赖、密钥或网络；--test 应通过；--demo-red 为故意失败演示（退出 1）。--json 查记录；--answers 核对答案。\n")
    chapters = "".join(f'<button data-time="{s["start_frame"]/data["fps"]}">{s["id"]:02d} · {html.escape(s["title"])}'
                       f' <small>{int(s["start_frame"]/data["fps"])//60:02d}:{int(s["start_frame"]/data["fps"])%60:02d}</small></button>'
                       for s in data["scenes"])
    rows = ""
    labels = {"allow": "允许预留", "direct": "直接结束", "limit": "预算一次"}
    for row in data["evidence"]["answers"]:
        values = [labels[row["scenario"]], row["status"], str(row["inventory"]), "有" if row["result_in_later_request"] else "无"]
        rows += "<tr>" + "".join(f"<td>{html.escape(value)}</td>" for value in values) + "</tr>"
    page = '''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>小电讲电路 · 卷一 02D</title><style>
body{margin:0;background:#f6f0e4;color:#222b32;font:18px/1.7 system-ui,sans-serif}main{max-width:1200px;margin:auto;padding:30px}
h1{font-size:36px}h2{font-size:25px}video{width:100%;aspect-ratio:16/9;background:#222b32;border-radius:14px}a{color:#286c8c}
.chapters{display:grid;grid-template-columns:1fr 1fr;gap:10px}button{background:#fffcf5;color:#222b32;border:1px solid #cbbfa9;border-radius:8px;padding:12px;text-align:left;font:inherit;cursor:pointer}
button:focus-visible,a:focus-visible{outline:3px solid #286c8c}small{color:#666}details{margin:20px 0;padding:15px;border:1px solid #cbbfa9}
table{border-collapse:collapse;width:100%;font-size:16px}td,th{border:1px solid #cbbfa9;padding:8px}pre{overflow:auto;background:#222b32;color:#fffcf5;padding:15px}
@media(max-width:650px){main{padding:15px}.chapters{grid-template-columns:1fr}h1{font-size:27px}table{font-size:12px}td,th{padding:3px}}
</style><main><p>小电讲电路 · 卷一 · 工程测试 02D</p><h1>不用真实模型，怎样测出该继续还是该停</h1>
<p>用一个会漏发消息的例子，学习准备条件、运行程序与核对结果；再检查拒绝、次数与状态隔离。</p>
<video id="lesson" controls playsinline preload="metadata" poster="cover.png" src="xiaodian-vol01-02d.mp4"></video>
<p id="status" aria-live="polite">可用目录跳转；预测和练习处留有停顿，也可以自行暂停。</p>
<p><a href="xiaodian-vol01-02d.mp4">打开视频</a> · <a href="xiaodian-vol01-02d.srt">字幕</a> · <a href="exercise.zip">离线练习</a> · <a href="cover.png">封面</a> · <a href="chapters.txt">章节时间表</a></p>
<h2>本集目录</h2><div class="chapters">''' + chapters + '''</div>
<h2>跟做</h2><p>需要 Python 3.10+。解压练习包，在解压目录运行，不需要模型密钥或第三方依赖。</p>
<pre>python exercise.py --test
python exercise.py --json</pre>
<p>先填允许预留、直接结束、预算一次的最终状态、库存和结果送达情况。故障演示用 python exercise.py --demo-red，会故意失败并退出 1；正常 --test 应退出 0。</p>
<details><summary>我填完了，展开答案与解释</summary><table><tr><th>场景</th><th>最终状态</th><th>库存</th><th>结果送达</th></tr>''' + rows + '''</table>
<p>正常结束不替代业务验收。预算耗尽也可能已经产生副作用。故意漏发结果时，弱检查通过；加入实际第二次请求的送达断言后，一项检查失败；原流程七项全部通过。</p></details>
<h2>接下来学什么</h2><p>02E：把记录接起来，定位一次任务卡在哪里。</p>
<p>本集测试真实执行原书循环，模型响应为离线预设；不做真实模型评测。QueryDeps 只解释书稿接口，未在本练习实现。动画间隔用于讲解，不是性能数据。<a href="experiment.json">实验记录</a> · <a href="validation.json">技术检查</a>。主观试听待完成。</p>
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
