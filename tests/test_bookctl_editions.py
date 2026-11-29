"""Edition selection must stay consistent between HTML/PDF and EPUB passes."""
from __future__ import annotations

import argparse
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import bookctl
import build_reports
sys.path.insert(0, str(bookctl.VENDOR))
from yuyu_book import checkpoint


class EditionBuild(unittest.TestCase):
    def arguments(self, folder, **overrides):
        values = dict(product="pi", lang="both", mermaid="source", pdf=True,
                      epub=True, out_dir=str(folder), check=False,
                      no_plain=False, regen_index=False)
        values.update(overrides)
        return argparse.Namespace(**values)

    def test_epub_only_reuses_receipted_html_without_assembly_or_pdf(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            html = folder / "yuyu-pi-zh.html"
            html.write_text("<html/>")
            with mock.patch.object(checkpoint, "source_snapshot", return_value={"chapter.md": "sha"}):
                checkpoint.write_html_checkpoint(html, {"chapter.md": "sha"})
                with mock.patch.object(bookctl, "run") as run:
                    result = bookctl.build(self.arguments(folder, epub_only=True, pdf=False))
            self.assertEqual(result, 0)
            self.assertEqual(run.call_count, 1)
            self.assertIn("scripts/build_epub.py", run.call_args.args[0])
            self.assertNotIn("yuyu_book", run.call_args.args[0])

    def test_epub_only_without_evidence_never_runs_a_converter(self):
        with tempfile.TemporaryDirectory() as temporary:
            (Path(temporary) / "yuyu-pi-zh.html").write_text("stale")
            with mock.patch.object(bookctl, "run") as run:
                self.assertEqual(bookctl.build(self.arguments(
                    temporary, epub_only=True, pdf=False)), 1)
                run.assert_not_called()

    def test_epub_only_propagates_converter_failure_without_success_report(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            html = folder / "yuyu-pi-zh.html"
            html.write_text("<html/>")
            with mock.patch.object(checkpoint, "source_snapshot", return_value={"chapter.md": "sha"}):
                checkpoint.write_html_checkpoint(html, {"chapter.md": "sha"})
                with mock.patch.object(bookctl, "run", side_effect=subprocess.CalledProcessError(7, "epub")), \
                        mock.patch.object(build_reports, "write_reports") as writer:
                    self.assertEqual(bookctl.build(self.arguments(folder, epub_only=True, pdf=False)), 7)
                    writer.assert_not_called()

    def test_epub_only_rejects_changed_html_before_conversion(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            html = folder / "yuyu-pi-zh.html"
            html.write_text("<html/>")
            with mock.patch.object(checkpoint, "source_snapshot", return_value={"chapter.md": "sha"}):
                checkpoint.write_html_checkpoint(html, {"chapter.md": "sha"})
                html.write_text("modified HTML")
                with mock.patch.object(bookctl, "run") as run:
                    self.assertEqual(bookctl.build(self.arguments(folder, epub_only=True, pdf=False)), 1)
                    run.assert_not_called()

    def test_epub_only_rejects_ambiguous_or_conflicting_options(self):
        for options in ({"out_dir": None}, {"pdf": True}, {"check": True},
                        {"no_plain": True}, {"regen_index": True}, {"product": "site"}):
            values = dict(epub_only=True, pdf=False)
            values.update(options)
            with self.subTest(options=options), mock.patch.object(bookctl, "run") as run, \
                    mock.patch.object(build_reports, "write_reports"):
                self.assertEqual(bookctl.build(self.arguments("unused", **values)), 2)
                run.assert_not_called()

    def test_chinese_only_product_builds_one_epub_and_reports_it(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            commands = []

            def fake_run(command):
                commands.append(command)
                if "scripts/build_epub.py" in command:
                    output = Path(command[command.index("--output") + 1])
                    output.write_bytes(b"PK fixture")
                else:
                    (folder / "yuyu-pi-zh.html").write_text("<html/>")
                    (folder / "yuyu-pi-zh.pdf").write_bytes(b"%PDF fixture")

            with mock.patch.object(bookctl, "run", side_effect=fake_run), \
                    mock.patch.object(build_reports, "write_reports") as writer:
                self.assertEqual(bookctl.build(self.arguments(folder)), 0)
            self.assertEqual(len(commands), 2)
            for command in commands:
                self.assertEqual(command[command.index("--lang") + 1], "zh")
            self.assertEqual({path.suffix for path in writer.call_args.args[2]},
                             {".html", ".pdf", ".epub"})

    def test_epub_failure_cannot_report_a_successful_build(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            (folder / "yuyu-pi-zh.html").write_text("<html/>")

            def fake_run(command):
                if "scripts/build_epub.py" in command:
                    raise subprocess.CalledProcessError(7, command)

            with mock.patch.object(bookctl, "run", side_effect=fake_run), \
                    mock.patch.object(build_reports, "write_reports") as writer:
                self.assertEqual(bookctl.build(self.arguments(folder)), 7)
                writer.assert_not_called()

    def test_build_report_only_claims_the_product_that_was_built(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            for name in ("yuyu-pi-zh.html", "yuyu-codex-zh.epub"):
                (folder / name).write_text("fixture", encoding="utf-8")
            with mock.patch.object(bookctl, "run"), \
                    mock.patch.object(build_reports, "write_reports") as writer:
                self.assertEqual(bookctl.build(self.arguments(folder, epub=False)), 0)
            self.assertEqual([path.name for path in writer.call_args.args[2]],
                             ["yuyu-pi-zh.html"])
            with mock.patch.object(bookctl, "run"), \
                    mock.patch.object(build_reports, "write_reports") as writer:
                self.assertEqual(bookctl.build(self.arguments(folder, check=True)), 0)
            self.assertEqual(writer.call_args.args[2], [])

    def test_check_does_not_convert_a_stale_html_file(self):
        with tempfile.TemporaryDirectory() as temporary:
            with mock.patch.object(bookctl, "run") as run, \
                    mock.patch.object(build_reports, "write_reports"):
                self.assertEqual(bookctl.build(self.arguments(temporary, check=True)), 0)
            self.assertEqual(run.call_count, 1)
            self.assertIn("--check", run.call_args.args[0])

    def test_unavailable_english_pi_edition_fails_before_running(self):
        with mock.patch.object(bookctl, "run") as run:
            self.assertEqual(bookctl.build(self.arguments("unused", lang="en")), 2)
            run.assert_not_called()

    def test_agent_volumes_keep_their_own_manifest_and_epub_prefix(self):
        for product in bookctl.AGENT_PRODUCTS:
            with self.subTest(product=product), tempfile.TemporaryDirectory() as temporary:
                folder = Path(temporary)
                commands = []

                def fake_run(command):
                    commands.append(command)
                    if "scripts/build_epub.py" in command:
                        output = Path(command[command.index("--output") + 1])
                        output.write_bytes(b"PK fixture")
                    else:
                        (folder / f"yuyu-{product}-zh.html").write_text("<html/>")

                with mock.patch.object(bookctl, "run", side_effect=fake_run), \
                        mock.patch.object(build_reports, "write_reports"):
                    self.assertEqual(bookctl.build(self.arguments(folder, product=product)), 0)
                self.assertEqual(len(commands), 2)
                self.assertIn(f"manifest-{product}.json", commands[0])
                self.assertIn(f"sources-{product}.json", commands[0])
                self.assertEqual(commands[0][commands[0].index("--lang") + 1], "zh")
                self.assertIn(str(folder / f"yuyu-{product}-zh.epub"), commands[1])

    def test_agent_volumes_reject_unavailable_english_before_running(self):
        for product in (*bookctl.AGENT_PRODUCTS, *bookctl.COLLECTION_PRODUCTS):
            with self.subTest(product=product), mock.patch.object(bookctl, "run") as run:
                self.assertEqual(bookctl.build(self.arguments("unused", product=product, lang="en")), 2)
                run.assert_not_called()

    def test_collected_edition_passes_its_manifest_without_a_sources_registry(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            commands = []

            def fake_run(command):
                commands.append(command)
                if "scripts/build_epub.py" in command:
                    output = Path(command[command.index("--output") + 1])
                    output.write_bytes(b"PK fixture")
                else:
                    (folder / "yuyu-collected-zh.html").write_text("<html/>")

            with mock.patch.object(bookctl, "run", side_effect=fake_run), \
                    mock.patch.object(build_reports, "write_reports"):
                self.assertEqual(bookctl.build(self.arguments(folder, product="collected")), 0)
            build_command, epub_command = commands
            self.assertEqual(build_command[build_command.index("--manifest") + 1],
                             "manifest-collected.json")
            self.assertNotIn("--sources", build_command)
            self.assertEqual(build_command[build_command.index("--lang") + 1], "zh")
            self.assertIn(str(folder / "yuyu-collected-zh.epub"), epub_command)


if __name__ == "__main__":
    unittest.main()
