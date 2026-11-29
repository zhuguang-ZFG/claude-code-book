"""Only an audited, unchanged assembly may feed an EPUB-only recovery."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from contextlib import ExitStack
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from yuyu_book import checkpoint
from yuyu_book.core import BuildError


class HtmlCheckpoint(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        book = self.root / "yuyu-book"
        book.mkdir()
        (book / "manifest.json").write_text(json.dumps({"front": {"id": "front", "zh": "chapter.md"}}))
        self.source = self.root / "chapter.md"
        self.source.write_text("# Chapter")
        self.html = self.root / "output" / "yuyu-pi-zh.html"
        self.html.parent.mkdir()
        self.html.write_text("<html>audited assembly</html>")

    def checkpoint(self):
        inputs = checkpoint.source_snapshot(self.root)
        checkpoint.write_html_checkpoint(self.html, inputs, root=self.root)

    def test_unchanged_assembly_is_reusable(self):
        self.checkpoint()
        checkpoint.validate_html_checkpoint(self.html, root=self.root)

    def test_missing_receipt_is_refused(self):
        with self.assertRaisesRegex(BuildError, "checkpoint"):
            checkpoint.validate_html_checkpoint(self.html, root=self.root)

    def test_changed_html_is_refused(self):
        self.checkpoint()
        self.html.write_text("changed")
        with self.assertRaisesRegex(BuildError, "HTML changed"):
            checkpoint.validate_html_checkpoint(self.html, root=self.root)

    def test_changed_or_missing_source_is_refused(self):
        for missing in (False, True):
            with self.subTest(missing=missing):
                self.source.write_text("original")
                self.checkpoint()
                if missing:
                    self.source.unlink()
                else:
                    self.source.write_text("modified")
                with self.assertRaisesRegex(BuildError, "input|source"):
                    checkpoint.validate_html_checkpoint(self.html, root=self.root)

    def test_input_modified_during_assembly_cannot_get_receipt(self):
        inputs = checkpoint.source_snapshot(self.root)
        self.source.write_text("changed during build")
        with self.assertRaisesRegex(BuildError, "input"):
            checkpoint.write_html_checkpoint(self.html, inputs, root=self.root)
        self.assertFalse(checkpoint.checkpoint_path(self.html).exists())

    def test_generated_artifacts_do_not_invalidate_checkpoint(self):
        self.checkpoint()
        generated = self.root / "yuyu-book" / "dist"
        generated.mkdir()
        (generated / "old.html").write_text("not an input")
        checkpoint.validate_html_checkpoint(self.html, root=self.root)

    def test_changed_chapter_relative_image_invalidates_checkpoint(self):
        image = self.root / "images" / "diagram.jpg"
        image.parent.mkdir()
        for markup in ("![Diagram](images/diagram.jpg)",
                       "![Diagram][figure]\n\n[figure]: images/diagram.jpg",
                       '<img src="images/diagram.jpg" alt="Diagram">'):
            with self.subTest(markup=markup):
                image.write_bytes(b"original image")
                self.source.write_text(markup)
                self.checkpoint()
                image.write_bytes(b"updated image")
                with self.assertRaisesRegex(BuildError, "inputs changed"):
                    checkpoint.validate_html_checkpoint(self.html, root=self.root)

    def test_missing_chapter_relative_image_invalidates_checkpoint(self):
        image = self.root / "diagram.png"
        image.write_bytes(b"image")
        self.source.write_text("![Diagram](diagram.png)")
        self.checkpoint()
        image.unlink()
        with self.assertRaisesRegex(BuildError, "input"):
            checkpoint.validate_html_checkpoint(self.html, root=self.root)

    def test_unreadable_receipt_and_missing_html_are_refused(self):
        self.checkpoint()
        checkpoint.checkpoint_path(self.html).write_text("broken JSON")
        with self.assertRaisesRegex(BuildError, "checkpoint"):
            checkpoint.validate_html_checkpoint(self.html, root=self.root)
        self.checkpoint()
        self.html.unlink()
        with self.assertRaisesRegex(BuildError, "checkpoint"):
            checkpoint.validate_html_checkpoint(self.html, root=self.root)

    def edition(self, printer, *, audit_error=None):
        from yuyu_book import app
        assembly = SimpleNamespace(body=[], rail=[], units=[], payloads=[],
                                   n_diagrams=0, outline=[], toc_entries=[],
                                   idx_entries=[], expect_svgs=0)
        counts = dict.fromkeys(("marks", "lead", "chips", "emblems", "heads", "keeper"), 0)
        snapshot = checkpoint.source_snapshot(self.root)

        def receipt(path, inputs):
            checkpoint.write_html_checkpoint(path, inputs, root=self.root)

        with ExitStack() as stack:
            stack.enter_context(mock.patch.object(app, "source_snapshot", return_value=snapshot))
            stack.enter_context(mock.patch.object(app, "write_html_checkpoint", side_effect=receipt))
            stack.enter_context(mock.patch.object(app, "assemble_book", return_value=assembly))
            stack.enter_context(mock.patch.object(app, "_audit", return_value=counts, side_effect=audit_error))
            stack.enter_context(mock.patch.object(app, "page", return_value="audited HTML"))
            stack.enter_context(mock.patch.object(app, "pdf_meta"))
            stack.enter_context(mock.patch.object(app, "print_with_index", side_effect=printer))
            stack.enter_context(mock.patch("yuyu_book.pdf.sheet_count", return_value=1))
            return app.build_edition("zh", {
                "title": {"zh": "Book"}, "author": "Author", "parts": [],
                "output_prefix": "yuyu-pi"}, {}, mode="source", browser=None,
                autolink=False, out_dir=self.html.parent, do_pdf=True, edge=None)

    def test_failed_pdf_restores_audited_html_for_resume(self):
        def interrupted(_pdf, out, *_args):
            checkpoint.validate_html_checkpoint(out, root=self.root)
            out.write_text("partially filled index")
            raise BuildError("PDF failed")

        with self.assertRaisesRegex(BuildError, "PDF failed"):
            self.edition(interrupted)
        self.assertEqual(self.html.read_text(), "audited HTML")
        checkpoint.validate_html_checkpoint(self.html, root=self.root)

    def test_successful_pdf_refreshes_receipt_after_index_folios(self):
        def printed(_pdf, out, *_args):
            out.write_text("audited HTML with final folios")
            result = out.with_suffix(".pdf")
            result.write_bytes(b"PDF fixture")
            return result, {}

        self.edition(printed)
        self.assertEqual(self.html.read_text(), "audited HTML with final folios")
        checkpoint.validate_html_checkpoint(self.html, root=self.root)

    def test_failed_assembly_audit_cannot_create_checkpoint(self):
        with self.assertRaisesRegex(BuildError, "audit failed"):
            self.edition(mock.Mock(), audit_error=BuildError("audit failed"))
        self.assertFalse(checkpoint.checkpoint_path(self.html).exists())


if __name__ == "__main__":
    unittest.main()
