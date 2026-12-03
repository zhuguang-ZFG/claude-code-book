"""Browser failures must leave a complete, actionable environment report."""
from __future__ import annotations

import contextlib
import io
from pathlib import Path
import sys
import tempfile
from types import ModuleType
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import bookctl


class DoctorTests(unittest.TestCase):
    def setUp(self):
        self.playwright = mock.MagicMock(name="sync_playwright")
        sync_api = ModuleType("playwright.sync_api")
        sync_api.sync_playwright = self.playwright
        self.enterContext(mock.patch.dict(sys.modules, {"playwright.sync_api": sync_api}))

    def test_missing_playwright_reports_install_hint(self):
        with mock.patch.dict(sys.modules, {"playwright.sync_api": None}):
            ok, detail, hint = bookctl.browser_probe()

        self.assertFalse(ok)
        self.assertIn("import failed", detail)
        self.assertIn("pip install", hint)

    def test_driver_failures_return_diagnostics(self):
        manager = self.playwright.return_value
        for stage in (self.playwright, manager.__enter__, manager.__exit__):
            with self.subTest(stage=stage._mock_name):
                stage.side_effect = RuntimeError("driver unavailable")
                try:
                    ok, detail, hint = bookctl.browser_probe()
                finally:
                    stage.side_effect = None

                self.assertFalse(ok)
                self.assertIn("driver unavailable", detail)
                self.assertIn("driver", hint)

    def test_browser_fallback_reports_version_and_closes_browser(self):
        launch = self.playwright.return_value.__enter__.return_value.chromium.launch
        attempts = [mock.call(channel="msedge"), mock.call(channel="chrome"), mock.call()]
        for failed_count, channel in enumerate(("msedge", "chrome", "chromium")):
            with self.subTest(channel=channel):
                browser = mock.Mock(version="123.0")
                launch.reset_mock()
                launch.side_effect = [RuntimeError("not installed")] * failed_count + [browser]

                self.assertEqual(bookctl.browser_probe(), (True, f"{channel} 123.0", None))
                self.assertEqual(launch.call_args_list, attempts[:failed_count + 1])
                browser.close.assert_called_once_with()

    def test_no_launchable_browser_reports_install_hint(self):
        launch = self.playwright.return_value.__enter__.return_value.chromium.launch
        launch.side_effect = RuntimeError("not installed")

        ok, detail, hint = bookctl.browser_probe()

        self.assertFalse(ok)
        self.assertIn("no launchable", detail)
        self.assertIn("playwright install", hint)
        self.assertEqual(launch.call_args_list,
                         [mock.call(channel="msedge"), mock.call(channel="chrome"), mock.call()])

    def test_browser_close_failure_returns_diagnostics(self):
        browser = self.playwright.return_value.__enter__.return_value.chromium.launch.return_value
        browser.close.side_effect = RuntimeError("browser disconnected during close")

        ok, detail, hint = bookctl.browser_probe()

        self.assertFalse(ok)
        self.assertIn("browser disconnected during close", detail)
        self.assertTrue(hint)

    def test_driver_startup_failure_still_reports_font_and_writability(self):
        driver_error = AttributeError("driver closed before initialization")
        output = io.StringIO()
        with tempfile.TemporaryDirectory() as temp, \
                mock.patch.object(bookctl, "DIST", Path(temp) / "dist"), \
                contextlib.redirect_stdout(output):
            self.playwright.return_value.__enter__.side_effect = driver_error
            self.assertEqual(bookctl.doctor(), 1)

        report = output.getvalue()
        self.assertIn("[fail] browser", report)
        self.assertIn(str(driver_error), report)
        self.assertIn("cjk font", report)
        self.assertIn("[ok] writable", report)
        self.assertIn("doctor:", report)


if __name__ == "__main__":
    unittest.main()
