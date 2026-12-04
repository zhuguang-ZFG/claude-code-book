"""The printed-sheet audit: which pages count as carrying content, and whether
an index folio measured on one print is still true on the next.

`empty_sheets()` is the gate that keeps the book from shipping a reader-facing
hole — a sheet with nothing on it but the running head and the folio. These
cases build the pages in memory; no browser, no print pass.
"""
import sys
import io
from contextlib import redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Event, Thread, Timer, enumerate as threads
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import fitz

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from yuyu_book.core import BuildError  # noqa: E402
from yuyu_book.pdf import contents_span, empty_sheets, folio_drift  # noqa: E402
from yuyu_book import pdf


class ImageReadiness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from playwright.sync_api import sync_playwright
        cls.playwright = sync_playwright().start()
        try:
            cls.browser = pdf._launch(cls.playwright, None)
        except BuildError as exc:
            cls.playwright.stop()
            raise unittest.SkipTest(str(exc))
        cls.addClassCleanup(cls.playwright.stop)
        cls.addClassCleanup(cls.browser.close)

    def test_delayed_image_finishes_decoding_before_readiness_returns(self):
        requested, release = Event(), Event()
        pixmap = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 2, 2), False)
        pixmap.clear_with(128)
        png = pixmap.tobytes("png")

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                requested.set()
                release.wait(5)
                self.send_response(200)
                self.send_header("Content-Type", "image/png")
                self.end_headers()
                self.wfile.write(png)

            def log_message(self, *_args):
                pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        page = self.browser.new_page()
        try:
            page.set_content(f'<img src="http://127.0.0.1:{server.server_port}/image.png">',
                             wait_until="domcontentloaded")
            self.assertTrue(requested.wait(2))
            self.assertFalse(page.evaluate("document.images[0].complete"))
            timer = Timer(0.1, release.set)
            timer.start()
            try:
                pdf._wait_for_images(page)
            finally:
                timer.join()
            self.assertTrue(page.evaluate("document.images[0].complete"))
            self.assertEqual(page.evaluate("document.images[0].naturalWidth"), 2)
        finally:
            release.set()
            page.close()
            server.shutdown()
            server.server_close()
            worker.join()

    def test_broken_image_is_a_build_failure(self):
        page = self.browser.new_page()
        try:
            page.set_content('<img alt="broken plate" src="data:image/png;base64,AAAA">',
                             wait_until="domcontentloaded")
            with self.assertRaisesRegex(BuildError, "image readiness.*broken plate"):
                pdf._wait_for_images(page)
        finally:
            page.close()


class Progress(unittest.TestCase):
    def test_success_reports_stage_and_elapsed_time(self):
        output = io.StringIO()
        with redirect_stdout(output), pdf.progress("test stage"):
            pass
        self.assertIn("test stage: started", output.getvalue())
        self.assertIn("test stage: done (", output.getvalue())
        self.assertFalse(any(t.name == "pdf-progress" for t in threads()))

    def test_failure_is_not_reported_as_success_and_stops_heartbeat(self):
        output = io.StringIO()
        with redirect_stdout(output), self.assertRaisesRegex(ValueError, "print failed"):
            with pdf.progress("final print"):
                raise ValueError("print failed")
        self.assertIn("final print: failed (", output.getvalue())
        self.assertNotIn("final print: done", output.getvalue())
        self.assertFalse(any(t.name == "pdf-progress" for t in threads()))

    def test_long_stage_emits_heartbeat_while_caller_is_busy(self):
        heartbeat = Event()

        class Capture(io.StringIO):
            def write(self, text):
                if "still running" in text:
                    heartbeat.set()
                return super().write(text)

        with redirect_stdout(Capture()), pdf.progress("saving", interval=0.01):
            self.assertTrue(heartbeat.wait(2), "long stage must remain observable")


def _doc(*pages):
    doc = fitz.open()
    for build in pages:
        page = doc.new_page()
        build(page)
    return doc


def _furniture_only(page):
    page.insert_text((60, 30), "Chapter 9: Sub-Agents", fontsize=8)
    page.insert_text((270, 812), "215 / 488", fontsize=8)


def _with_body(page):
    page.insert_text((60, 30), "Chapter 9", fontsize=8)
    page.insert_text((270, 812), "215 / 488", fontsize=8)
    page.insert_text((60, 200), "the prose a reader came for", fontsize=10)


def _plate_only(page):
    page.insert_text((270, 812), "215 / 488", fontsize=8)
    page.draw_line((60, 300), (530, 640), width=2)


class Sheets(unittest.TestCase):
    def test_a_sheet_with_only_head_and_folio_is_a_hole(self):
        with _doc(_furniture_only) as doc:
            self.assertEqual(empty_sheets(doc), [1])

    def test_a_sheet_with_running_prose_is_not_a_hole(self):
        with _doc(_with_body) as doc:
            self.assertEqual(empty_sheets(doc), [])

    def test_a_drawing_counts_as_content_so_a_plate_is_not_a_hole(self):
        with _doc(_plate_only) as doc:
            self.assertEqual(empty_sheets(doc), [])

    def test_a_landscape_sheet_is_measured_against_its_own_height(self):
        """Fold-out plates are 842x595; a band hard-coded to portrait would
        call the bottom of every landscape sheet furniture."""
        def build(page):
            page.insert_text((60, 300), "a plate that reaches low", fontsize=10)
        with fitz.open() as doc:
            doc.new_page(width=842, height=595)
            build(doc[0])
            self.assertEqual(empty_sheets(doc), [])

    def test_only_the_holes_are_listed_and_page_numbers_are_one_based(self):
        with _doc(_with_body, _furniture_only, _plate_only,
                  _furniture_only) as doc:
            self.assertEqual(empty_sheets(doc), [2, 4])


class Destinations(unittest.TestCase):
    def test_reads_named_targets_even_without_link_annotations(self):
        with fitz.open() as doc:
            doc.new_page()
            doc.new_page()
            first, second = doc.page_xref(0), doc.page_xref(1)
            doc.xref_set_key(doc.pdf_catalog(), "Names",
                             f"<< /Dests << /Names ["
                             f"(chapter) [{second} 0 R /XYZ 0 0 0] "
                             f"(front) [{first} 0 R /XYZ 0 0 0] "
                             f"(invalid) [9 /XYZ 0 0 0] "
                             f"(other) [{second} 0 R /XYZ 0 0 0]"
                             f"] >> >>")
            self.assertEqual(
                pdf._destinations(doc, ["front", "chapter", "missing", "invalid"]),
                {"front": 0, "chapter": 1},
            )


class RunningInk(unittest.TestCase):
    def test_loaded_font_survives_source_removal_across_pages_and_documents(self):
        with TemporaryDirectory() as tmp:
            fontfile = Path(tmp) / "head.ttf"
            fontfile.write_bytes(fitz.Font("cjk").buffer)
            head = pdf._Head(str(fontfile))
            fontfile.unlink()
            for _ in range(2):
                with fitz.open() as doc:
                    for width, height in ((595, 842), (842, 595)):
                        page = doc.new_page(width=width, height=height)
                        pdf._folio(head, page, 1234, 2328)
                        pdf._running_head(head, page, "御舆：Agent Harness", "right")
                    doc.subset_fonts()
                    with fitz.open(stream=doc.tobytes(garbage=4, deflate=True),
                                   filetype="pdf") as saved:
                        for page in saved:
                            text = "".join(page.get_text().split())
                            self.assertIn("1234/2328", text)
                            self.assertIn("御舆：AgentHarness", text)

    def test_reused_font_keeps_ink_identical_to_file_based_output(self):
        with TemporaryDirectory() as tmp:
            fontfile = Path(tmp) / "head.ttf"
            fontfile.write_bytes(fitz.Font("cjk").buffer)
            head = pdf._Head(str(fontfile))
            for width, height in ((595, 842), (842, 595)):
                with self.subTest(width=width, height=height), fitz.open() as doc:
                    for _ in range(2):
                        page = doc.new_page(width=width, height=height)
                        # Chromium can leave a scaled, flipped graphics state
                        # active. Appended ink must use page coordinates.
                        stream = doc.get_new_xref()
                        doc.update_object(stream, "<<>>")
                        doc.update_stream(stream, (
                            f"q\n0.24 0 0 -0.24 0 {height} cm\n"
                            "40 40 100 100 re f\n"
                        ).encode("ascii"))
                        page.set_contents(stream)
                    for x, y, text, size in (
                        (60, 39.5, "御舆：解码 Agent Harness", 8),
                        (240, height - 26, "1234 / 2328", 8.2),
                    ):
                        doc[0].insert_text((x, y), text, fontsize=size,
                                           fontname="reference-head", fontfile=str(fontfile),
                                           color=pdf.INK)
                        head.draw(doc[1], x, y, text, size, pdf.INK)
                    doc.subset_fonts()
                    with fitz.open(stream=doc.tobytes(garbage=4, deflate=True),
                                   filetype="pdf") as saved:
                        self.assertEqual(saved[0].get_text(), saved[1].get_text())
                        self.assertEqual(
                            saved[0].get_pixmap(matrix=fitz.Matrix(2, 2)).samples,
                            saved[1].get_pixmap(matrix=fitz.Matrix(2, 2)).samples,
                        )

    def test_missing_font_keeps_latin_fallback_printable(self):
        with TemporaryDirectory() as tmp, fitz.open() as doc:
            head = pdf._Head(str(Path(tmp) / "missing.ttf"))
            page = doc.new_page()
            pdf._folio(head, page, 2, 12)
            pdf._running_head(head, page, "Chapter 9: Agent Harness", "left")
            self.assertIn("2 / 12", page.get_text())
            self.assertIn("Chapter 9: Agent Harness", page.get_text())


class Folios(unittest.TestCase):
    """The index's second print: numbers measured on one sheet must still be
    right on the sheet the book was actually printed to."""

    def test_a_number_that_stands_where_it_was_measured_is_no_drift(self):
        self.assertEqual(folio_drift({"ch07": 90, "ch08": 120},
                                     {"ch07": 91, "ch08": 121}), {})

    def test_rows_sharing_a_unit_agree_by_construction(self):
        """Two headwords filed under one chapter print two folios, and both are
        that chapter's page: the map is keyed by anchor, so it cannot disagree
        with itself."""
        self.assertEqual(folio_drift({"ch07": 90}, {"ch07": 91}), {})

    def test_a_sheet_that_moved_when_the_numbers_landed_is_named(self):
        """A row whose reserved slot turned out too narrow repages the index —
        and every folio in the book was measured before that happened."""
        self.assertEqual(folio_drift({"ch07": 90, "ch08": 122},
                                     {"ch07": 91, "ch08": 121}),
                         {"ch08": (123, 121)})


class ContentsPages(unittest.TestCase):
    """Which sheets the post-pass may read contents rows from.

    A contents that runs to a second page repeats its title, so the scan has to
    start at the first page that carries it. Starting at the last one silently
    stamps half the rows and leaves the earlier page's numbers blank — the
    regression these cases pin."""

    def test_a_two_page_contents_is_scanned_from_its_first_page(self):
        self.assertEqual(contents_span([4, 5], 6), range(4, 6))

    def test_a_single_page_contents_is_scanned_alone(self):
        self.assertEqual(contents_span([4], 5), range(4, 5))

    def test_a_missing_contents_title_is_refused(self):
        with self.assertRaisesRegex(BuildError, "contents pages not found"):
            contents_span([], 6)


if __name__ == "__main__":
    unittest.main()
