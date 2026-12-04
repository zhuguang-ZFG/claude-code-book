"""Readable mobile tokens and one copy of a chapter's opening summary."""
import sys
import unittest
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from playwright.sync_api import sync_playwright
from yuyu_book.app import _article
from yuyu_book.core import Unit
from yuyu_book.pdf import _launch
from yuyu_book.render import build_md, wrap_tables
from yuyu_book.style_css import CSS


class OpeningSummary(unittest.TestCase):
    def article(self, quote, plain, *, lang="zh", show_lead=True, placement="start"):
        unit = Unit("ch13", "chapter", lang, "第 13 章" if lang == "zh" else "Chapter 13", "计划", "")
        guide = {"plain": {lang: plain}, "placement": placement,
                 "question": {lang: "Question"}, "deliverable": {lang: "Exercise"},
                 "boundary": {lang: "Scope"}}
        payload = {"unit": unit, "html": '<p>Opening paragraph.</p>' + quote + '<p>Following paragraph.</p>'}
        return _article(payload, {"guides": {unit.id: guide}}, {}, lang, show_lead=show_lead)

    def test_matching_opening_summary_is_present_once_in_both_languages(self):
        for lang, label, text in (("zh", "开门一句话：", "先检查文件，再运行测试。"),
                                  ("en", "In one line:", "Read the files before testing.")):
            with self.subTest(lang=lang):
                quote = build_md().convert(f"> **{label}**{text}")
                result = self.article(quote, text, lang=lang)
                self.assertEqual(result.count(text), 1)
                self.assertIn('class="lead-band"', result)
                self.assertIn("Opening paragraph.", result)

    def test_no_plain_and_trailing_guides_keep_the_manuscript_opening(self):
        quote = '<blockquote><p><strong>开门一句话：</strong>先检查文件。</p></blockquote>'
        for options in ({"show_lead": False}, {"placement": "end"}):
            with self.subTest(options=options):
                self.assertIn(quote, self.article(quote, "先检查文件。", **options))

    def test_distinct_or_richer_quotes_and_later_recap_are_preserved(self):
        summary = "先检查文件。"
        cases = [
            '<blockquote><p><strong>开门一句话：</strong>先运行测试。</p></blockquote>',
            '<blockquote><p><strong>开门一句话：</strong>先检查文件。</p><p>保留额外说明。</p></blockquote>',
            '<blockquote><p><strong>开门一句话：</strong><a href="#files">先检查文件。</a></p></blockquote>',
            '<blockquote id="opening"><p><strong>开门一句话：</strong>先检查文件。</p></blockquote>',
            '<h2 id="recap">回顾</h2><blockquote><p><strong>开门一句话：</strong>先检查文件。</p></blockquote>',
            '<pre><code>&gt; **开门一句话：**先检查文件。</code></pre>',
        ]
        for quote in cases:
            with self.subTest(quote=quote):
                self.assertIn(quote, self.article(quote, summary))

    def test_inline_formatting_and_entities_do_not_duplicate_the_same_sentence(self):
        quote = '<blockquote><p><strong>开门一句话：</strong>先用 <code>read</code> 查看 A &amp; B。</p></blockquote>'
        result = self.article(quote, "先用 read 查看 A & B。")
        self.assertNotIn("开门一句话", result)
        self.assertIn("先用 <code>read</code> 查看 A &amp; B。", result)

    def test_duplicate_summary_keeps_its_gloss_and_definition(self):
        mark = ('<span class="gloss" tabindex="0" data-g="compaction">压缩'
                '<span class="gloss-pop" role="tooltip"><b>压缩</b>'
                '<span class="gp-plain">把旧对话整理成摘要</span>'
                '<span class="gp-why"><i class="gw-t">为什么</i>窗口容量有限</span>'
                '</span></span>')
        quote = '<blockquote><p><strong>开门一句话：</strong>' + mark + '会保留近期上下文。</p></blockquote>'
        result = self.article(quote, "压缩会保留近期上下文。")
        self.assertNotIn("开门一句话", result)
        self.assertEqual(result.count(mark), 1)
        self.assertLess(result.index(mark), result.index('class="chapter-body"'))


class MobileReading(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.playwright = sync_playwright().start()
        cls.browser = _launch(cls.playwright, None)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()

    def page(self, content, width):
        page = self.browser.new_page(viewport={"width": width, "height": 900}, reduced_motion="reduce")
        self.addCleanup(page.close)
        page.set_content('<!doctype html><html><head><style>' + CSS + '</style></head>'
                         '<body class="lang-zh"><main class="sheet"><article class="chapter">'
                         + content + '</article></main></body></html>')
        return page

    def test_short_table_commands_keep_whole_words_and_wide_tables_scroll(self):
        table = build_md().convert(
            "| op | 必须给 | 实际发生了什么 |\n|---|---|---|\n"
            "| `init` | 整张 `list` 或平铺 `items` | 整表替换。新任务都是 pending。 |\n"
            "| `start` | `task` | 标记正在运行的任务，其他条目退回待办。 |\n"
            "| `unblock` | `task` 或 `phase` | 清除阻碍备注，退回待办。 |\n"
            "| `append` | `phase` + `items` | 追加条目。 |\n")
        long_code = "x" * 240
        content = '<div class="chapter-body">' + wrap_tables(table + '<table><tr><th>Command</th>'
                  f'<th>Meaning</th></tr><tr><td><code>{long_code}</code></td>'
                  '<td>Long token</td></tr></table>') + '</div>'
        for width in (320, 390, 1280):
            with self.subTest(width=width):
                page = self.page(content, width)
                sizes = page.evaluate('''() => {
                    const codes = [...document.querySelectorAll('.table-scroll:first-child td:first-child code')];
                    const lines = codes.map(e => {
                        const range = document.createRange(); range.selectNodeContents(e);
                        return new Set([...range.getClientRects()].map(r => Math.round(r.top))).size;
                    });
                    const wrappers = [...document.querySelectorAll('.table-scroll')];
                    const wide = wrappers.at(-1); wide.scrollLeft = 100;
                    return {lines, pageWidth:document.documentElement.scrollWidth,
                            scrollable:wide.scrollWidth > wide.clientWidth, offset:wide.scrollLeft};
                }''')
                self.assertEqual(sizes["pageWidth"], width)
                self.assertTrue(sizes["scrollable"])
                self.assertGreater(sizes["offset"], 0)
                self.assertEqual(sizes["lines"], [1, 1, 1, 1])

    def test_mobile_title_gives_latin_words_the_full_reading_width(self):
        for width in (320, 390):
            for title, word, font in (("压缩（compaction）与长任务", "compaction", None),
                                      ("AbortController 与取消", "AbortController", None),
                                      ("AbortController 与取消", "AbortController", '"Courier New",monospace')):
                with self.subTest(width=width, title=title, font=font):
                    content = ('<header class="chapter-head"><div class="ch-head-row">'
                               '<span class="ch-seal">15</span><h1 class="ch-title">' + title +
                               '</h1><span class="ch-emblem"></span></div></header>')
                    page = self.page(content, width)
                    if font:
                        # Exercise wider fallback metrics on every OS; Linux's
                        # system font is wider than the default Windows face.
                        page.locator('h1').evaluate('(title, font) => title.style.fontFamily = font', font)
                    sizes = page.evaluate('''word => {
                        const title = document.querySelector('h1');
                        const start = title.firstChild.textContent.indexOf(word);
                        const range = document.createRange();
                        range.setStart(title.firstChild, start); range.setEnd(title.firstChild, start + word.length);
                        return {lines: new Set([...range.getClientRects()].map(r => Math.round(r.top))).size,
                                pageWidth:document.documentElement.scrollWidth};
                    }''', word)
                    self.assertEqual(sizes["pageWidth"], width)
                    self.assertEqual(sizes["lines"], 1)

    def test_summary_gloss_is_visible_outside_the_clipped_band_on_focus(self):
        content = ('<div style="height:1500px"></div><div class="lead-band">'
                   '<p class="lb-tag">一句话讲明白</p><p class="lb-plain">'
                   '<span class="gloss" tabindex="0">压缩<span class="gloss-pop" role="tooltip">'
                   '<b>压缩</b><span class="gp-plain">把旧对话整理成摘要，保留近期上下文。</span>'
                   '</span></span>会保留近期上下文。</p></div><div style="height:1500px"></div>')
        for width, motion in ((390, "reduce"), (390, "no-preference"),
                              (1280, "reduce"), (1280, "no-preference")):
            with self.subTest(width=width, motion=motion):
                page = self.page(content, width)
                page.emulate_media(reduced_motion=motion)
                page.locator('.lead-band').scroll_into_view_if_needed()
                page.locator('.gloss').focus()
                page.wait_for_function("getComputedStyle(document.querySelector('.gloss-pop')).opacity === '1'")
                sizes = page.locator('.gloss-pop').evaluate('''pop => {
                    const r = pop.getBoundingClientRect();
                    // Popovers intentionally ignore pointer events; enable hit testing only for this probe.
                    const prior = pop.style.pointerEvents; pop.style.pointerEvents = 'auto';
                    const visible = [r.top+6, r.top+r.height/2, r.bottom-6].every(
                        y => pop.contains(document.elementFromPoint(r.x+r.width/2,y)));
                    pop.style.pointerEvents = prior;
                    return {visible,
                            left:r.left, right:r.right, top:r.top, bottom:r.bottom};
                }''')
                self.assertTrue(sizes['visible'], sizes)
                self.assertGreaterEqual(sizes['left'], 0)
                self.assertLessEqual(sizes['right'], width)
                self.assertGreaterEqual(sizes['top'], 0)
                self.assertGreaterEqual(sizes['bottom'], 870)
                self.assertLessEqual(sizes['bottom'], 900)


if __name__ == "__main__":
    unittest.main()
