"""Build the offline player for the 03E episode."""

import html


def write_player(output, data, stem, buttons):
    answers = ""
    notes = ("属于当天", "属于归档，核对目录", "找不到账本", "只有局部输出")
    for row, note in zip(data["evidence"], notes, strict=True):
        state = "超时" if row["exit_code"] is None else f"退出码 {row['exit_code']}"
        columns = (row["case"], row["cwd"], state, row["stdout"], row["stderr"] or "—", note)
        answers += "<tr>" + "".join(f"<td>{html.escape(value)}</td>" for value in columns) + "</tr>"
    title = html.escape(data["title"])
    page = f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>小电讲电路 · 卷一 03E</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#f6f0e4;color:#222b32;font:17px/1.65 system-ui,sans-serif}}
main{{max-width:1150px;margin:auto;padding:24px}}h1{{font-size:32px;line-height:1.3;margin:.3em 0 .6em}}
h2{{font-size:22px;margin:1.4em 0 .45em}}p{{margin:.65em 0}}a{{color:#245e7b}}
video{{width:100%;aspect-ratio:16/9;background:#222b32;border-radius:8px;display:block}}
.brand{{color:#245e7b;font-weight:650}}.links{{display:flex;flex-wrap:wrap;gap:8px 20px}}
.chapters{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}}
button{{text-align:left;padding:7px 14px;font:inherit;line-height:1.5;background:#fffcf5;color:#222b32;border:1px solid #aaaca1;border-radius:6px;cursor:pointer}}
button[aria-current="true"]{{background:#e0eef1;border-color:#245e7b}}time{{font-variant-numeric:tabular-nums;margin-right:.55em;color:#245e7b}}
:focus-visible{{outline:3px solid #286c8c;outline-offset:2px}}
details{{border-block:1px solid #aaaca1;padding:10px 0}}summary{{cursor:pointer}}
.table-scroll{{overflow-x:auto;margin-top:.7em}}table{{width:100%;border-collapse:collapse;font-size:15px}}
th,td{{border-bottom:1px solid #aaaca1;padding:7px 8px;text-align:left;min-width:5em;overflow-wrap:anywhere}}
pre{{background:#222b32;color:#fffcf5;padding:12px;overflow:auto;border-radius:6px}}
@media(max-width:520px){{main{{padding:14px}}h1{{font-size:24px}}.chapters{{grid-template-columns:1fr}}}}
</style></head><body><main>
<div class="brand">小电讲电路 · 驭者 · 卷一 03E</div><h1>{title}</h1>
<video id="lesson" controls playsinline preload="metadata" poster="cover.png" src="{stem}.mp4" aria-label="{title}"></video>
<p class="links"><a href="{stem}.mp4">成片</a><a href="{stem}.srt" download>字幕</a>
<a href="exercise.zip" download>离线练习</a><a href="chapters.txt">章节时间表</a><a href="cover.png">封面</a></p>
<h2>本集目录</h2><div class="chapters">{buttons}</div>
<p id="status" role="status" hidden></p>
<h2>自己查四份回执</h2><p>解压练习包，在练习目录运行。需要 Python 3.12+，可离线执行。</p>
<pre>python exercise.py --case A
python exercise.py --test</pre>
<p>把 A 换成 B、C、D。每次找出工作目录、结束方式和两路输出，判断是否读到了当天的账本。</p>
<details><summary>对照答案</summary><div class="table-scroll" tabindex="0" role="region" aria-label="四份回执">
<table><thead><tr><th>案例</th><th>目录</th><th>状态</th><th>普通输出</th><th>诊断输出</th><th>判断</th></tr></thead>
<tbody>{answers}</tbody></table></div></details>
<p>下一集：{html.escape(data["next"])}</p>
<p><a href="experiment.json">实跑数据</a> · <a href="validation.json">技术检查</a></p>
</main><script>
const video = document.querySelector('#lesson');
const buttons = [...document.querySelectorAll('[data-time]')];
const status = document.querySelector('#status');
function highlight() {{
 const active = buttons.filter(button => Number(button.dataset.time) <= video.currentTime + .005).at(-1);
 for (const button of buttons) button.setAttribute('aria-current', String(button === active));
}}
for (const button of buttons) button.addEventListener('click', () => {{
 const seek = () => {{ video.currentTime = Number(button.dataset.time); highlight(); }};
 if (video.readyState > 0) seek(); else video.addEventListener('loadedmetadata', seek, {{once:true}});
}});
video.addEventListener('timeupdate', highlight);
video.addEventListener('error', () => {{ status.hidden = false; status.textContent = '视频暂时无法播放。'; }});
highlight();
</script></body></html>'''
    (output / "index.html").write_text(page, encoding="utf-8")
