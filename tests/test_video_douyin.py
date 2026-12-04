"""The video entry point must preserve official CLI arguments and write outcomes."""
from contextlib import redirect_stderr
from io import StringIO
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from video.pipeline import douyin


class DouyinEntryPointTests(unittest.TestCase):
    def test_explicit_installation_and_unicode_arguments_are_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            executable = Path(directory) / "安装目录" / "douyin-open-cli.exe"
            executable.parent.mkdir()
            executable.touch()
            args = ["video", "publish", "--file", "课程/样片 01.mp4",
                    "--title", '工具为什么会卡住？ #Agent "引用" $HOME', "--dry-run"]
            with patch.dict(os.environ, {"DOUYIN_OPEN_CLI_BIN": str(executable)}), \
                    patch.object(douyin.subprocess, "run") as run:
                run.return_value.returncode = 0
                self.assertEqual(douyin.main(args), 0)
                run.assert_called_once_with([str(executable.resolve()), *args], check=False)

    def test_invalid_explicit_path_does_not_switch_accounts_via_another_cli(self):
        with tempfile.TemporaryDirectory() as directory:
            missing = str(Path(directory) / "missing")
            with patch.dict(os.environ, {"DOUYIN_OPEN_CLI_BIN": missing}), \
                    patch.object(douyin.shutil, "which") as which, \
                    patch.object(douyin.subprocess, "run") as run, \
                    redirect_stderr(StringIO()) as error:
                self.assertEqual(douyin.main(["auth", "status"]), 2)
                self.assertIn("DOUYIN_OPEN_CLI_BIN", error.getvalue())
                which.assert_not_called()
                run.assert_not_called()

    def test_workspace_installation_precedes_path(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            name = "douyin-open-cli.exe" if os.name == "nt" else "douyin-open-cli"
            executable = workspace / "agent-tools" / "douyin-open-cli" / "bin" / name
            executable.parent.mkdir(parents=True)
            executable.touch()
            with patch.dict(os.environ, {"DOUYIN_OPEN_CLI_BIN": ""}), \
                    patch.object(douyin, "WORKSPACE", workspace), \
                    patch.object(douyin.shutil, "which") as which:
                self.assertEqual(douyin.resolve_cli(), executable.resolve())
                which.assert_not_called()

    def test_path_installation_is_supported(self):
        with tempfile.TemporaryDirectory() as directory:
            executable = Path(directory) / "douyin-open-cli"
            executable.touch()
            with patch.dict(os.environ, {"DOUYIN_OPEN_CLI_BIN": ""}), \
                    patch.object(douyin, "WORKSPACE", Path(directory)), \
                    patch.object(douyin.shutil, "which", return_value=str(executable)):
                self.assertEqual(douyin.resolve_cli(), executable.resolve())

    def test_failed_submission_is_not_retried_or_reported_as_success(self):
        with patch.object(douyin, "resolve_cli", return_value=Path("official-cli")), \
                patch.object(douyin.subprocess, "run") as run:
            run.return_value.returncode = 7
            args = ["video", "publish", "--data", "@目录/publish.json", "--yes"]
            self.assertEqual(douyin.main(args), 7)
            run.assert_called_once_with(["official-cli", *args], check=False)

    def test_no_arguments_only_opens_help(self):
        with patch.object(douyin, "resolve_cli", return_value=Path("official-cli")), \
                patch.object(douyin.subprocess, "run") as run:
            run.return_value.returncode = 0
            self.assertEqual(douyin.main([]), 0)
            run.assert_called_once_with(["official-cli", "--help"], check=False)


if __name__ == "__main__":
    unittest.main()
