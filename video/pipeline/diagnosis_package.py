"""Package lesson 02E with four case records, hidden answers and standalone tests."""

import html
import json
import zipfile

from .diagnosis_lesson import LESSON, ROOT


def package(output, data):
    with zipfile.ZipFile(output / "exercise.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for name in ("exercise.py", "test_exercise.py", "README.md", "answers.md"):
            archive.write(LESSON / name, name)
        archive.write(ROOT / "examples/harness/tool_roundtrip.py", "tool_roundtrip.py")
        archive.writestr("START.txt", "需要 Python 3.10+，只用标准库。解压后运行：\n"
                         "python exercise.py --case A\npython exercise.py --case B\n"
                         "python exercise.py --case C\npython exercise.py --case D\n"
                         "先写判断与下一步，再运行 python exercise.py --answers。\n"
                         "python exercise.py --test 应九项通过、退出 0。\n"
                         "无密钥、无网络；两种丢失为故意故障，不是生产恢复验证。\n")
    chapters = "".join(f'<button data-time="{s["start_frame"]/data["fps"]}">{s["id"]:02d} · {html.escape(s["title"])}'
                       f' <small>{int(s["start_frame"]/data["fps"])//60:02d}:{int(s["start_frame"]/data["fps"])%60:02d}</small></button>'
                       for s in data["scenes"])
    rows = ""
    for row in data["evidence"]["answers"]:
        values = [row["case"], str(row["requests"]), str(row["executions"]), str(row["inventory"]), row["label"]]
        rows += "<tr>" + "".join(f"<td>{html.escape(value)}</td>" for value in values) + "</tr>"
    page = '''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>小电讲电路 · 卷一 02E</title><style>
body{margin:0;background:#f6f0e4;color:#222b32;font:18px/1.7 system-ui,sans-serif}main{max-width:1200px;margin:auto;padding:30px}
h1{font-size:36px}h2{font-size:25px}video{width:100%;aspect-ratio:16/9;background:#222b32;border-radius:14px}a{color:#286c8c}
.chapters{display:grid;grid-template-columns:1fr 1fr;gap:10px}button{background:#fffcf5;color:#222b32;border:1px solid #cbbfa9;border-radius:8px;padding:12px;text-align:left;font:inherit;cursor:pointer}
button:focus-visible,a:focus-visible{outline:3px solid #286c8c}small{color:#666}details{margin:20px 0;padding:15px;border:1px solid #cbbfa9}
table{border-collapse:collapse;width:100%;font-size:16px}td,th{border:1px solid #cbbfa9;padding:8px}pre{overflow:auto;background:#222b32;color:#fffcf5;padding:15px}
@media(max-width:650px){main{padding:15px}.chapters{grid-template-columns:1fr}h1{font-size:27px}table{font-size:12px}td,th{padding:3px}}
</style><main><p>小电讲电路 · 卷一 · 跟做复盘 02E</p><h1>跟着记录，定位一次任务停在哪里</h1>
<p>把请求、事件和库存放在一起，判断预算退出、权限拒绝、发送漏结果与动作后回执丢失。</p>
<video id="lesson" controls playsinline preload="metadata" poster="cover.png" src="xiaodian-vol01-02e.mp4"></video>
<p id="status" aria-live="polite">可用目录跳转；预测和练习处留有停顿，也可以自行暂停。</p>
<p><a href="xiaodian-vol01-02e.mp4">打开视频</a> · <a href="xiaodian-vol01-02e.srt">字幕</a> · <a href="exercise.zip">离线练习</a> · <a href="cover.png">封面</a> · <a href="chapters.txt">章节时间表</a></p>
<h2>本集目录</h2><div class="chapters">''' + chapters + '''</div>
<h2>你来排错</h2><p>需要 Python 3.10+。解压练习包，在解压目录运行；不需要模型密钥或第三方依赖。</p>
<pre>python exercise.py --case A
python exercise.py --case B
python exercise.py --case C
python exercise.py --case D</pre>
<p>分别写下：动作是否发生、结果是否进入后续请求、判断依据和下一步检查。先看记录，再展开答案。</p>
<details><summary>我写完了，展开答案与解释</summary><table><tr><th>案例</th><th>请求</th><th>本轮执行</th><th>库存</th><th>判断</th></tr>''' + rows + '''</table>
<p>A 已因预算用完返回，先保存结果并检查恢复设计；B 的拒绝结果已送达，核对权限条件；C 对照历史和实际发送内容；D 先核对已有业务动作，再决定恢复办法。从头重跑可能再次预留。</p></details>
<p>运行 <code>python exercise.py --test</code>，九项检查应通过；<code>--answers</code> 核对答案，<code>--json</code> 查看完整对照。</p>
<h2>接下来学什么</h2><p>03A：工具怎样声明名称、检查参数，再逐步进入权限、执行和展示。</p>
<p>本集实际运行原书离线循环，模型为预设响应；不验证真实网络等待或生产恢复。异常退出拿不到最终历史时明确记为未知，新库存对照不代表回滚。<a href="experiment.json">实验记录</a> · <a href="validation.json">技术检查</a>。主观试听待完成。</p>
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
