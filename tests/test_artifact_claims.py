"""The READMEs quote the built book; only the sizes are checkable off CI.

Page counts follow the installed CJK face — a Windows runner with Microsoft
YaHei prints longer than CI's Noto CJK — so `--sizes-only` drops them and holds
the one claim that is identical everywhere: the reader's own HTML size. These
tests pin both halves of that bargain against a made-up `dist`.
"""
from __future__ import annotations

import contextlib
import io
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import fitz

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import check_artifact_claims as claims  # noqa: E402


def claimed_size() -> str:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    match = claims.CLAIMS[0][2].search(readme)
    assert match, "README no longer states the reader's HTML size"
    return match.group(1)


class SizesOnly(unittest.TestCase):
    def setUp(self):
        self._dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self._dir, True)

    def dist(self, *, zh: str) -> Path:
        (self._dir / "yuyu-agent-harness-zh.html").write_bytes(
            b"x" * round(float(zh) * 1e6))
        return self._dir

    def run_main(self, dist: Path, *, sizes_only: bool) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = claims.main(dist, sizes_only=sizes_only)
        return code, out.getvalue()

    def test_a_windows_runner_can_check_the_sizes_without_the_pdfs(self):
        zh = claimed_size()
        code, out = self.run_main(self.dist(zh=zh), sizes_only=True)
        self.assertEqual(code, 0, out)
        self.assertIn("page counts not measured", out)
        self.assertNotIn("no PDF here", out)

    def test_a_wrong_size_still_fails_even_without_the_pdfs(self):
        zh = claimed_size()
        code, out = self.run_main(self.dist(zh=f"{float(zh) - 0.1:.1f}"),
                                  sizes_only=True)
        self.assertEqual(code, 1, out)
        self.assertIn("the reader HTML is", out)

    def test_the_full_pass_still_demands_the_pdfs(self):
        # the regression guard: sizes-only must not become the only mode, or
        # the page-count claim would stop being checked anywhere but CI
        zh = claimed_size()
        code, out = self.run_main(self.dist(zh=zh), sizes_only=False)
        self.assertEqual(code, 1, out)
        self.assertIn("no PDF here", out)

    def test_the_size_claim_is_read_as_a_rounding_of_megabytes(self):
        # 6.345 MB prints as 6.3, not 6.4: the claim is `size / 1e6`, one place
        zh = claimed_size()
        self.assertEqual(f"{float(zh):.1f}", zh)
        self.assertTrue(re.fullmatch(r"\d+\.\d", zh), zh)


class ReportsAndUpdates(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.readme = self.root / "README.md"
        self.readme.write_bytes("Before\r\n单文件 HTML（9.9 MB）与 PDF（99 页 / 9.9 MB）\r\nAfter\r\n".encode())
        patch = mock.patch.object(claims, "ROOT", self.root)
        patch.start()
        self.addCleanup(patch.stop)
        self.dist = self.root / "dist"
        self.dist.mkdir()
        self.html = self.dist / "yuyu-agent-harness-zh.html"
        self.html.write_bytes(b"x" * 123456)
        self.pdf = self.dist / "yuyu-agent-harness-zh.pdf"
        with fitz.open() as pdf:
            pdf.new_page().insert_text((72, 72), "A real one-page fixture")
            pdf.save(self.pdf)
        self.reports = self.root / "reports"

    def run_check(self, **kwargs):
        with contextlib.redirect_stdout(io.StringIO()):
            code = claims.main(self.dist, report_dir=self.reports, **kwargs)
        report = json.loads((self.reports / "artifact-claims.json").read_text(encoding="utf-8"))
        return code, report

    def test_failed_check_keeps_actual_measurements_and_does_not_edit_readme(self):
        original = self.readme.read_bytes()
        code, report = self.run_check()
        self.assertEqual(code, 1)
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["artifacts"][self.pdf.name]["pages"], 1)
        self.assertEqual(report["artifacts"][self.html.name]["bytes"], 123456)
        self.assertEqual(report["artifacts"][self.pdf.name]["sha256"], claims.file_measurement(self.pdf)["sha256"])
        self.assertEqual(report["suggested_claims"][0]["pdf"], "PDF（1 页 / 0.0 MB）")
        self.assertEqual(self.readme.read_bytes(), original)

    def test_explicit_update_preserves_prose_newlines_and_artifacts(self):
        before = {p: p.read_bytes() for p in (self.html, self.pdf)}
        code, report = self.run_check(update_readme=True)
        self.assertEqual(code, 0)
        self.assertEqual(report["updated"], ["README.md"])
        self.assertEqual(self.readme.read_bytes(),
                         "Before\r\n单文件 HTML（0.1 MB）与 PDF（1 页 / 0.0 MB）\r\nAfter\r\n".encode())
        self.assertEqual(before, {p: p.read_bytes() for p in before})
        self.assertEqual(self.run_check()[0], 0)
        self.assertEqual(self.run_check(update_readme=True)[1]["updated"], [])

    def test_pdf_size_mismatch_is_checked_even_when_page_count_matches(self):
        self.run_check(update_readme=True)
        self.readme.write_text(self.readme.read_text(encoding="utf-8").replace(
            "PDF（1 页 / 0.0 MB）", "PDF（1 页 / 7.0 MB）"), encoding="utf-8")
        code, report = self.run_check()
        self.assertEqual(code, 1)
        self.assertTrue(any("PDF size differs" in e for e in report["errors"]))

    def test_missing_pdf_never_partially_updates_readme(self):
        self.pdf.unlink()
        original = self.readme.read_bytes()
        code, report = self.run_check(update_readme=True)
        self.assertEqual(code, 1)
        self.assertEqual(report["suggested_claims"], [])
        self.assertEqual(self.readme.read_bytes(), original)
        self.assertIn(self.html.name, report["artifacts"])

    def test_corrupt_pdf_is_reported_without_aborting_other_measurements(self):
        self.pdf.write_bytes(b"not a PDF")
        original = self.readme.read_bytes()
        code, report = self.run_check(update_readme=True)
        self.assertEqual(code, 1)
        self.assertTrue(any("cannot measure PDF" in e for e in report["errors"]))
        self.assertIn(self.html.name, report["artifacts"])
        self.assertEqual(self.readme.read_bytes(), original)

    def test_empty_html_or_ambiguous_claims_refuse_updates(self):
        for variant in ("empty", "duplicate", "missing"):
            with self.subTest(variant=variant):
                self.html.write_bytes(b"" if variant == "empty" else b"content")
                self.readme.write_text("单文件 HTML（9.9 MB）与 PDF（99 页 / 9.9 MB）", encoding="utf-8")
                if variant == "duplicate":
                    self.readme.write_text(self.readme.read_text(encoding="utf-8") * 2, encoding="utf-8")
                elif variant == "missing":
                    self.readme.write_text("No claims", encoding="utf-8")
                original = self.readme.read_bytes()
                code, report = self.run_check(update_readme=True)
                self.assertEqual(code, 1)
                self.assertTrue(report["errors"])
                self.assertEqual(self.readme.read_bytes(), original)

    def test_sizes_only_report_does_not_claim_pdf_was_measured(self):
        self.pdf.write_bytes(b"invalid PDF should not be read")
        code, report = self.run_check(sizes_only=True)
        self.assertEqual(code, 1)  # HTML still mismatches.
        self.assertEqual(report["mode"], "sizes-only")
        self.assertNotIn(self.pdf.name, report["artifacts"])
        self.assertEqual(report["suggested_claims"], [])
        with self.assertRaises(ValueError):
            self.run_check(sizes_only=True, update_readme=True)

    def test_summary_appends_failure_details_without_overwriting_other_steps(self):
        summary = self.root / "summary.md"
        summary.write_text("Previous step\n", encoding="utf-8")
        self.run_check(summary=summary)
        text = summary.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("Previous step\n"))
        self.assertIn("**failed**", text)
        self.assertIn("123456", text)
        self.assertIn("--update-readme", text)
        self.assertIn("README.md", text)


if __name__ == "__main__":
    unittest.main()
