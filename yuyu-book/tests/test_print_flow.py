"""Actual PDF fragmentation of commands, callouts and chapter guidance."""
import html
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import fitz
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from yuyu_book import pages, render
from yuyu_book.pdf import _launch
from yuyu_book.style import CSS


class PrintFlow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.playwright = sync_playwright().start()
        cls.browser = _launch(cls.playwright, None)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()

    def pdf_text(self, body, spacer):
        page = self.browser.new_page()
        try:
            page.set_content(
                '<html><head><style>' + CSS + '</style></head>'
                '<body class="lang-zh"><main class="sheet"><article class="chapter">'
                f'<div style="height:{spacer}mm">BODY_MARKER</div>' + body +
                '</article></main></body></html>')
            page.emulate_media(media='print', color_scheme='light')
            page.evaluate('document.fonts.ready')
            data = page.pdf(format='A4', print_background=True, prefer_css_page_size=True)
            with fitz.open(stream=data, filetype='pdf') as document:
                return [p.get_text() for p in document]
        finally:
            page.close()

    def code(self, text):
        # Exercise the production stamp pass; syntax spans must not count as ink.
        highlighted = '<span class="s">' + html.escape(text) + '</span>'
        return render.stamp_code_langs(
            '<div class="codehilite"><pre><code>' + highlighted + '</code></pre></div>',
            ['bash'], 'fixture.md')

    def test_short_command_sequence_moves_together_at_the_page_edge(self):
        text = self.pdf_text(self.code('COPY_MARKER\nCD_MARKER\nTEST_MARKER\n'), 222)
        positions = [next(i for i, p in enumerate(text) if token in p)
                     for token in ('COPY_MARKER', 'CD_MARKER', 'TEST_MARKER')]
        self.assertEqual(len(set(positions)), 1, 'a short setup sequence was split')
        self.assertEqual(sum(p.count('TEST_MARKER') for p in text), 1)

    def test_long_code_flows_and_keeps_every_line(self):
        code = '\n'.join(f'ROW_{i:03d}' for i in range(90))
        text = self.pdf_text(self.code(code), 30)
        self.assertIn('ROW_000', text[0], 'a long block left the preceding page empty')
        self.assertGreater(len(text), 1)
        for i in range(90):
            self.assertEqual(sum(p.count(f'ROW_{i:03d}') for p in text), 1)

    def test_large_text_blocks_are_not_treated_as_short_commands(self):
        cases = ['WRAPPED_START ' + 'word ' * 180 + 'WRAPPED_END',
                 'WRAPPED_START WRAPPED_END' + '\n' * 22]
        for code in cases:
            with self.subTest(trailing_blank_lines=code.endswith('\n')):
                text = self.pdf_text(self.code(code), 180)
                self.assertIn('WRAPPED_START', text[0], 'large code was moved as one card')
                self.assertIn('WRAPPED_END', ''.join(text))

    def test_trailing_guide_fits_remaining_space_without_losing_content(self):
        guide = {
            'plain': {'zh': 'GUIDE_MARKER'},
            'question': {'zh': 'QUESTION_MARKER'},
            'deliverable': {'zh': 'DELIVERABLE_MARKER'},
            'boundary': {'zh': 'BOUNDARY_MARKER'},
            'sources': ['source'],
        }
        body = ('<aside class="chapter-guide">' + pages.lead_band(guide, 'zh') +
                pages.compass(SimpleNamespace(kind='chapter'), guide,
                              {'source': {'title': 'SOURCE_MARKER'}}, 'zh') + '</aside>')
        text = self.pdf_text(body, 200)
        self.assertEqual(len(text), 1, 'chapter guidance stranded a separate page')
        for token in ('GUIDE_MARKER', 'QUESTION_MARKER', 'DELIVERABLE_MARKER',
                      'BOUNDARY_MARKER', 'SOURCE_MARKER'):
            self.assertEqual(text[0].count(token), 1)

    def test_callout_label_stays_with_its_body_at_the_page_edge(self):
        body = render.classify_callouts(
            '<blockquote><p><strong>Cross-reference:</strong> FIRST_MARKER '
            'Read the next chapter before changing permissions. LAST_MARKER'
            '</p></blockquote>', 'en')
        for spacer in (210, 220, 230, 240):
            with self.subTest(spacer=spacer):
                text = self.pdf_text(body, spacer)
                positions = []
                for token in ('Cross-reference', 'FIRST_MARKER', 'LAST_MARKER'):
                    self.assertEqual(sum(p.count(token) for p in text), 1)
                    positions.append(next(i for i, p in enumerate(text) if token in p))
                self.assertEqual(len(set(positions)), 1, 'callout label was orphaned')

    def test_long_callout_flows_without_orphaning_its_label_or_losing_rows(self):
        rows = ''.join(f'<p>NOTE_{i:03d} Read and verify this step.</p>' for i in range(80))
        body = render.classify_callouts(
            '<blockquote><p><strong>Cross-reference:</strong> FIRST_MARKER</p>'
            + rows + '</blockquote>', 'en')
        text = self.pdf_text(body, 150)
        self.assertIn('Cross-reference', text[0], 'a long callout wasted usable space')
        self.assertIn('FIRST_MARKER', text[0])
        self.assertIn('NOTE_000', text[0])
        self.assertGreater(len(text), 1)
        for token in ('Cross-reference', 'FIRST_MARKER', *(f'NOTE_{i:03d}' for i in range(80))):
            self.assertEqual(sum(p.count(token) for p in text), 1)


if __name__ == '__main__':
    unittest.main()
