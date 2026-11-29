"""The source-rendered sample stays complete, offline and current.

Freshness is checked on every run; no dist directory or skipped build check
can conceal stale sample prose.
"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "yuyu-book"))
from yuyu_book.labels import esc  # noqa: E402
from yuyu_book.products import sample  # noqa: E402
from yuyu_book.products.chapter_copy import hook, recap  # noqa: E402
from yuyu_book.products.loader import load_repo_model  # noqa: E402

OUT = ROOT / "docs" / sample.OUT
EDITIONS = {"zh": OUT}


class Sampler(unittest.TestCase):
    def test_the_page_holds_one_complete_chapter(self):
        for lang, out in EDITIONS.items():
            page = out.read_text(encoding="utf-8")
            chapters = re.findall(r'<article\b(?=[^>]*\bclass="chapter")[^>]*>', page)
            self.assertEqual(len(chapters), 1, out)
            self.assertRegex(chapters[0], rf'\bid="{re.escape(sample.CHAPTER)}"', out)
            self.assertIn(f'<body class="lang-{lang} sample">', page, out)

    def test_cross_chapter_jumps_point_at_the_full_edition(self):
        for lang, out in EDITIONS.items():
            page = out.read_text(encoding="utf-8")
            self.assertNotIn('href="#source-', page, out)
            self.assertIn(f'href="{sample.BOOK}#{sample.CHAPTER}"', page,
                          out)
            outline = re.search(r'<details class="chapter-outline.*?</details>', page, re.S)
            self.assertIsNotNone(outline)
            jumps = re.findall(r'href="#([^"]+)"', outline.group())
            self.assertGreater(len(jumps), 2, "sample section jumps must stay on this page")
            ids = set(re.findall(r'\bid="([^"]+)"', page))
            self.assertTrue(set(jumps) <= ids)
            self.assertTrue(all(anchor.startswith(sample.CHAPTER + "-") for anchor in jumps))

    def test_omp_cross_reference_keeps_its_own_volume(self):
        page = OUT.read_text(encoding="utf-8")
        self.assertIn(
            'href="https://github.com/zhuguang-ZFG/claude-code-book/blob/main/omp/ch06.md"',
            page,
        )
        self.assertIn('第 6 章《第一次对话》</a>', page)
        self.assertNotIn(
            '参见 omp 分册<a class="xref" '
            'href="yuyu-agent-harness-zh.html#ch06">',
            page,
        )

    def test_the_frame_quotes_the_models_hook_and_recap(self):
        for lang, out in EDITIONS.items():
            model = load_repo_model([lang])
            unit = model.unit(lang, sample.CHAPTER)
            page = out.read_text(encoding="utf-8")
            self.assertIn(esc(hook(unit, lang)), page, out)
            for item in recap(unit, lang):
                self.assertIn(f"<li>{esc(item)}</li>", page, out)

    def test_the_sample_stays_offline_and_scriptless(self):
        for lang, out in EDITIONS.items():
            page = out.read_text(encoding="utf-8")
            self.assertNotIn("<script", page, out)
            self.assertNotIn('src="http', page, out)
            self.assertNotIn("<img", page, out)
            self.assertIn("@media print", page, out)

    def test_the_sample_is_current_without_a_built_edition(self):
        """The shared source pipeline, not dist HTML, supplies the excerpt."""
        for lang, out in EDITIONS.items():
            model = load_repo_model([lang])
            fresh = sample.page_for(model, lang)
            self.assertEqual(fresh, out.read_text(encoding="utf-8"),
                             f"{out}: regenerate the source-rendered sample")


if __name__ == "__main__":
    unittest.main()
