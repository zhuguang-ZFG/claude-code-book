"""The station and plate counts are quoted on the social card, in every station
label, and on the portal; a stale number is exactly what a reader checks."""

from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_beginner_reader as reader  # noqa: E402

# per language: (file, how the count is quoted in og:description, station label)
EDITIONS = {
    "zh": ("docs/beginner-reader.html", r"的 (\d+) 站看图入门", r"第 (\d+) / (\d+) 站"),
}


class StationCounts(unittest.TestCase):
    def test_the_reader_is_a_single_chinese_walk(self):
        self.assertEqual(sorted(reader.LANGS), ["zh"],
                         "the English edition was removed; a second language "
                         "here would rebuild it")

    def test_the_count_is_derived_from_the_station_lists(self):
        for lang, t in reader.LANGS.items():
            want = sum(len(us) for _, _, _, us in t["parts"]) + len(reader.APPENDIX_STATIONS)
            self.assertEqual(t["total"], want, f"{lang}: total is not derived")

    def test_the_quoted_count_matches_the_labels_in_the_page(self):
        for lang, (path, og, label) in EDITIONS.items():
            page = (ROOT / path).read_text(encoding="utf-8")
            nums = [(int(n), int(total)) for n, total in re.findall(label, page)]
            self.assertTrue(nums, f"{path}: no station labels parsed")
            self.assertEqual(max(n for n, _ in nums), reader.LANGS[lang]["total"],
                             f"{path}: the walk stops short of its declared length")
            self.assertEqual({total for _, total in set(nums)},
                             {reader.LANGS[lang]["total"]},
                             f"{path}: the labels disagree about the total")
            m = re.search(og, page)
            self.assertIsNotNone(m, f"{path}: the social card no longer quotes the count")
            self.assertEqual(int(m.group(1)), reader.LANGS[lang]["total"],
                             f"{path}: the card says {m.group(1)}, the walk has "
                             f"{reader.LANGS[lang]['total']} stations")


class StationFurniture(unittest.TestCase):
    def test_no_station_shows_its_internal_id(self):
        for lang, (path, _og, _label) in EDITIONS.items():
            page = (ROOT / path).read_text(encoding="utf-8")
            leaked = re.findall(r"<h2>(ch\d\d|apx[a-d]|front|keeper)</h2>", page)
            self.assertEqual(leaked, [], f"{path}: raw anchor ids as headings: {leaked}")

    def test_every_station_carries_a_drawing(self):
        for lang, (path, _og, _label) in EDITIONS.items():
            page = (ROOT / path).read_text(encoding="utf-8")
            empty = [art for art in re.findall(
                r'<div class="st-art"[^>]*>([\s\S]{0,40})', page)
                if not art.lstrip().startswith("<svg")]
            self.assertEqual(empty, [], f"{path}: {len(empty)} stations have no plate")

    def test_the_plate_count_is_the_illustrations_on_disk(self):
        self.assertEqual(reader.PLATES, len(list(reader.ART.glob("*.svg"))))

    def test_the_shipped_pages_all_quote_that_plate_count(self):
        """The gallery, the portal and the reader advertise the same drawing
        shelf; a page that still says the old number is a page nobody re-ran."""
        quoted = {
            "docs/illustration-gallery.html": f"{reader.PLATES} 幅手绘插图",
            "docs/portal.html": f"{reader.PLATES} 幅手绘插图",
            "docs/beginner-reader.html": f"{reader.PLATES} 幅手绘插图",
        }
        for path, text in quoted.items():
            page = (ROOT / path).read_text(encoding="utf-8")
            self.assertIn(text, page, f"{path}: does not quote {text}")


class EditionBaseline(unittest.TestCase):
    def test_the_reader_names_the_edition_it_was_cut_from(self):
        want = json.loads(
            (ROOT / "yuyu-book" / "manifest.json").read_text(encoding="utf-8")
        )["version"]
        for _lang, (path, _og, _label) in EDITIONS.items():
            page = (ROOT / path).read_text(encoding="utf-8")
            self.assertNotIn("@@", page, f"{path}: an unfilled token shipped")
            m = re.search(r"(?:对应大书|baseline) v(\d+\.\d+\.\d+)", page)
            self.assertIsNotNone(m, f"{path}: no book edition quoted in the footer")
            self.assertEqual(m.group(1), want,
                             f"{path}: says v{m.group(1)}, the book is v{want}")


class ModelOnly(unittest.TestCase):
    def test_the_readers_never_read_the_rendered_book(self):
        """The reader is a product of the BookModel, not of dist HTML. A read
        under yuyu-book/dist means the old reverse extraction crept back."""
        original = Path.read_text
        seen: list[Path] = []

        def audited(path, *args, **kwargs):
            seen.append(path)
            if "dist" in path.parts:
                raise AssertionError(f"reader read rendered book: {path}")
            return original(path, *args, **kwargs)

        with mock.patch.object(Path, "read_text", audited):
            pages = {lang: reader.page_for(lang)[0] for lang in EDITIONS}

        self.assertTrue(seen, "the audit saw no reads at all")
        for lang, (path, _og, _label) in EDITIONS.items():
            committed = (ROOT / path).read_text(encoding="utf-8")
            self.assertEqual(pages[lang], committed,
                             f"{path}: the committed page is not what the "
                             "model generates")


class StationNavigation(unittest.TestCase):
    """The prev/next rows are part of the page, not a script's afterthought.

    They used to be stamped by a script that did not parse, so nobody could
    step between stations — and with scripting off there was no station-to-
    station navigation at all. These tests pin the static links.
    """

    ARTICLES = re.compile(r"<article\b[^>]*>")
    NAVS = re.compile(r'<p class="st-navrow">(.*?)</p>', re.S)
    ID = re.compile(r'\bid="([^"]+)"')
    HREF = re.compile(r'href="#([^"]+)"')

    def test_every_station_carries_prev_and_next_links(self):
        for lang, (path, _og, _label) in EDITIONS.items():
            page = (ROOT / path).read_text(encoding="utf-8")
            ids = []
            for opening in self.ARTICLES.findall(page):
                match = self.ID.search(opening)
                ids.append(match.group(1) if match else None)
            navs = self.NAVS.findall(page)
            self.assertEqual(len(navs), len(ids), path)
            self.assertNotIn(None, ids, f"{path}: a station has no id")
            self.assertEqual(len(ids), len(set(ids)), f"{path}: duplicate ids")
            for index, nav in enumerate(navs):
                want = {ids[other] for other in (index - 1, index + 1)
                        if 0 <= other < len(ids)}
                self.assertEqual(set(self.HREF.findall(nav)), want,
                                 f"{path}: station {index + 1}")

    def test_progress_counts_numbered_stations_not_dividers(self):
        for lang, (path, _og, _label) in EDITIONS.items():
            page = (ROOT / path).read_text(encoding="utf-8")
            total = reader.LANGS[lang]["total"]
            navs = self.NAVS.findall(page)
            marks = [re.search(r'<span class="st-non">(.*?)</span>', nav).group(1)
                     for nav in navs]
            numbered = [mark for mark in marks
                        if re.fullmatch(r"\d+ / \d+", mark)]
            self.assertEqual(numbered,
                             [f"{n} / {total}" for n in range(1, total + 1)],
                             path)
            t = reader.LANGS[lang]
            self.assertEqual(set(marks) - set(numbered),
                             {t["hero_progress"], t["part_progress"],
                              t["keeper_progress"]}, path)

    def test_the_rows_are_not_written_by_a_script(self):
        for lang, (path, _og, _label) in EDITIONS.items():
            page = (ROOT / path).read_text(encoding="utf-8")
            self.assertNotIn("nav.innerHTML", page, path)
            self.assertNotIn('createElement("p")', page, path)
            self.assertIn('class="st-navrow"', page, path)

    def test_the_reader_styles_the_nav_rows_and_progress_bar(self):
        for lang, (path, _og, _label) in EDITIONS.items():
            page = (ROOT / path).read_text(encoding="utf-8")
            self.assertIn(".st-navrow{display:flex;justify-content:space-between",
                          page, path)
            self.assertIn(".prog{position:fixed;top:0;left:0;height:3px",
                          page, path)


if __name__ == "__main__":
    unittest.main()
