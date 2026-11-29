"""Browser regressions for collected volume doors and the final index sheet."""
import json
from pathlib import Path
import re
import sys
from types import SimpleNamespace
import unittest

import fitz
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from yuyu_book import pages
from yuyu_book.pdf import _launch
from yuyu_book.style import CSS, wheel

ROOT = Path(__file__).resolve().parents[1]


class CollectedPrintLayout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.playwright = sync_playwright().start()
        cls.browser = _launch(cls.playwright, None)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()

    def print_body(self, body):
        page = self.browser.new_page(viewport={"width": 665, "height": 971})
        page.set_content('<html lang="zh"><head><meta charset="utf-8"><style>' + CSS +
                         '</style></head><body class="lang-zh collected">'
                         '<main class="sheet">' + body + '</main></body></html>')
        page.emulate_media(media='print')
        page.evaluate('document.fonts.ready')
        return page

    def test_volume_titles_keep_the_main_title_and_subtitle_on_separate_lines(self):
        volumes = json.loads((ROOT / 'manifest-collected.json').read_text(encoding='utf-8'))['volumes']
        for volume in (v for v in volumes if v['id'] in {'vol3', 'vol8'}):
            with self.subTest(volume=volume['id']):
                page = self.print_body(pages.volume_divider(volume, 'zh', 1, []))
                try:
                    with fitz.open(stream=page.pdf(prefer_css_page_size=True), filetype='pdf') as pdf:
                        lines = [line.strip() for line in pdf[0].get_text().splitlines()]
                    main, _, tail = volume['title']['zh'].partition('：')
                    self.assertIn(main + '：', lines)
                    self.assertIn(tail, lines)
                    self.assertEqual(page.locator('h1').text_content(), volume['title']['zh'])
                finally:
                    page.close()

    def test_final_index_retains_terms_references_and_colophon_on_one_sheet(self):
        entries = json.loads((ROOT / 'subject-index-t3code.json').read_text(encoding='utf-8'))['entries']
        index = pages.subject_index_page(entries, 'zh')
        folios = {entry['zh']['refs'][0]['anchor']: 2256 for entry in entries}
        index = pages.fill_index_folios(index, folios)
        footer = '<footer class="colophon">' + wheel(34) + 'COLOPHON_MARKER</footer>'
        page = self.print_body('<section class="volume">' + index + '</section>' + footer)
        try:
            with fitz.open(stream=page.pdf(prefer_css_page_size=True), filetype='pdf') as pdf:
                self.assertEqual(len(pdf), 1, 'colophon stranded a separate sheet')
                text = pdf[0].get_text()
                lines = text.splitlines()
            compact = re.sub(r'\s', '', text)
            self.assertIn('COLOPHON_MARKER', text)
            for entry in entries:
                self.assertIn(re.sub(r'\s', '', entry['zh']['term']), compact)
            self.assertTrue(any('settlement' in line for line in lines))
            self.assertTrue(any('thread' in line for line in lines))
            self.assertEqual(text.count('2256'), len(entries))
            clipped = page.locator('.idx-row .page-ref').evaluate_all('''els => els.some(e => {
                const range = document.createRange(); range.selectNodeContents(e);
                return range.getBoundingClientRect().width > e.getBoundingClientRect().width + .5;
            })''')
            self.assertFalse(clipped, 'four-digit folios exceed their reserved slot')
        finally:
            page.close()

    def test_glossary_and_trailing_review_fit_with_the_chapter_ending(self):
        guide = {
            'plain': {'zh': 'GUIDE_MARKER 模型只认 token；知道窗口多大，才谈得上省。'},
            'question': {'zh': 'QUESTION_MARKER 同一段文字为什么会有不同 token 数？'},
            'deliverable': {'zh': 'DELIVERABLE_MARKER 量出文件大概多少 token，并说出占满窗口的东西。'},
            'boundary': {'zh': 'BOUNDARY_MARKER 不讲压缩管线怎么实现，也不讲模型怎么接。'},
            'sources': ['source'],
        }
        terms = [{'term': f'TERM_{i}', 'plain': '模型外面那圈程序：递工具、管上下文、跑循环。'}
                 for i in range(8)]
        body = ('<article class="chapter"><div style="height:125mm">BODY_MARKER</div>' +
                pages.new_terms_panel(terms, 'zh') + '<aside class="chapter-guide">' +
                pages.lead_band(guide, 'zh') + pages.compass(
                    SimpleNamespace(kind='chapter'), guide,
                    {'source': {'title': 'SOURCE_MARKER'}}, 'zh') + '</aside></article>')
        page = self.print_body(body)
        try:
            with fitz.open(stream=page.pdf(prefer_css_page_size=True), filetype='pdf') as pdf:
                self.assertEqual(len(pdf), 1, 'review cards stranded a separate sheet')
                text = pdf[0].get_text()
            for token in ['BODY_MARKER', 'GUIDE_MARKER', 'QUESTION_MARKER',
                          'DELIVERABLE_MARKER', 'BOUNDARY_MARKER', 'SOURCE_MARKER']:
                self.assertEqual(text.count(token), 1)
            for i in range(8):
                self.assertEqual(text.count(f'TERM_{i}'), 1)
        finally:
            page.close()

    def test_figure_caption_stays_with_its_plate_at_a_page_boundary(self):
        body = ('<article class="chapter"><div style="height:215mm">BODY_MARKER</div>'
                '<figure><div style="height:45mm">PLATE_MARKER</div>'
                '<figcaption>CAPTION_MARKER</figcaption></figure></article>')
        page = self.print_body(body)
        try:
            with fitz.open(stream=page.pdf(prefer_css_page_size=True), filetype='pdf') as pdf:
                text = [p.get_text() for p in pdf]
            positions = [next(i for i, text in enumerate(text) if token in text)
                         for token in ('PLATE_MARKER', 'CAPTION_MARKER')]
            self.assertEqual(positions[0], positions[1])
        finally:
            page.close()


if __name__ == '__main__':
    unittest.main()
