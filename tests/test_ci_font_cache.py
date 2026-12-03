"""Exercise the font setup shell without installing packages on the host."""
from __future__ import annotations

import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]
GIT_BASH = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Git/bin/bash.exe"
BASH = str(GIT_BASH) if os.name == "nt" and GIT_BASH.is_file() else shutil.which("bash")


@unittest.skipUnless(BASH, "requires Bash to exercise the Linux setup commands")
class FontCacheTests(unittest.TestCase):
    def setUp(self):
        action = yaml.safe_load(
            (ROOT / ".github/actions/book-setup/action.yml").read_text(encoding="utf-8"))
        self.steps = action["runs"]["steps"]
        self.resolve = next((s for s in self.steps if s.get("id") == "font-package"), None)
        self.assertIsNotNone(self.resolve, "resolve the package version before caching it")
        self.cache = next(s for s in self.steps if s.get("id") == "font-cache")

    def run_step(self, step: dict, policy: str = "", update_exit: int = 0,
                 extra_env: dict | None = None):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "output"
            calls = Path(temp) / "calls"
            # Only the external package manager is replaced. Execute the exact
            # workflow shell with Bash's CI error handling and real output file.
            stub = """
sudo() {
    printf '%s\\n' "$*" >> "$CALL_LOG"
    return "$UPDATE_EXIT"
}
apt-cache() {
    printf '%s\\n' "$*" >> "$CALL_LOG"
    printf '%s\\n' "$APT_POLICY"
}
mkdir() { :; }
"""
            result = subprocess.run(
                [BASH, "--noprofile", "--norc", "-e", "-o", "pipefail", "-c",
                 stub + step["run"]],
                env={**os.environ, "GITHUB_OUTPUT": output.as_posix(),
                     "CALL_LOG": calls.as_posix(), "APT_POLICY": policy,
                     "UPDATE_EXIT": str(update_exit), **(extra_env or {})},
                capture_output=True, text=True, timeout=15)
            return (result, output.read_text(encoding="utf-8") if output.exists() else "",
                    calls.read_text(encoding="utf-8") if calls.exists() else "")

    def test_candidate_upgrade_changes_the_cache_key(self):
        keys = []
        for version in ("1:20240730+repack1-1", "1:20240730+repack1-1build1"):
            with self.subTest(version=version):
                result, output, calls = self.run_step(self.resolve,
                    f"fonts-noto-cjk:\n  Installed: (none)\n  Candidate: {version}\n")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(output, f"version={version}\n")
                self.assertEqual(calls.splitlines()[-1], "policy fonts-noto-cjk")
                self.assertIn("update", calls.splitlines()[0])
                keys.append(self.cache["with"]["key"].replace(
                    "${{ steps.font-package.outputs.version }}", version))
        self.assertNotEqual(keys[0], keys[1], "an upgraded package must get a new cache")

    def test_missing_candidate_does_not_publish_a_cache_identity(self):
        for policy in ("", "fonts-noto-cjk:\n  Candidate: (none)\n"):
            with self.subTest(policy=policy):
                result, output, _calls = self.run_step(self.resolve, policy)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(output, "")
                self.assertIn("fonts-noto-cjk", result.stderr)

    def test_failed_update_stops_before_resolving_or_restoring(self):
        result, output, calls = self.run_step(self.resolve, "Candidate: 1.0", update_exit=17)
        self.assertEqual(result.returncode, 17)
        self.assertEqual(output, "")
        self.assertNotIn("policy", calls)

    def test_install_uses_the_version_that_selected_the_cache(self):
        install = next(s for s in self.steps if "install -y" in s.get("run", "")
                       and "fonts-noto-cjk" in s["run"])
        self.assertEqual(install["env"]["CJK_FONT_VERSION"],
                         "${{ steps.font-package.outputs.version }}")
        version = "1:20240730+repack1-1build1"
        result, _output, calls = self.run_step(install, extra_env={"CJK_FONT_VERSION": version})
        self.assertEqual(result.returncode, 0, result.stderr)
        arguments = shlex.split(calls.splitlines()[0])
        self.assertEqual(arguments[0], "apt-get")
        self.assertEqual(arguments[arguments.index("install") + 1:],
                         ["-y", f"fonts-noto-cjk={version}"])
        self.assertLess(self.steps.index(self.resolve), self.steps.index(self.cache))
        self.assertLess(self.steps.index(self.cache), self.steps.index(install))
        for step in (self.resolve, self.cache, install):
            self.assertEqual(step["if"], "inputs.browser == 'true' && runner.os == 'Linux'")


if __name__ == "__main__":
    unittest.main()
