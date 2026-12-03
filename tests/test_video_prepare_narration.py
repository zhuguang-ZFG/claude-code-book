"""A narration revision must not reuse its predecessor's timing or audio."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from video.pipeline.prepare_narration import prepare


class PrepareNarration(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.script = self.root / "script.md"
        self.output = self.root / "bundle"
        self.script.write_text(
            "# 第 2 讲\n\n## 01 停止按钮\n\n"
            "假设你让助手读文件。读到一半，你按了停止。\n\n"
            "界面停下了，工具有没有退出，还需要检查。\n\n"
            "## 02 再看工具\n\n"
            "取消信号需要传到工具那里，并由工具响应。\n",
            encoding="utf-8",
        )

    def test_exports_speech_without_headings_or_guessed_timing(self):
        prepare(self.script, self.output)
        manifest = json.loads((self.output / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(len(manifest["scenes"]), 2)
        self.assertEqual(manifest["status"], "awaiting_recording")
        self.assertIsNone(manifest["timing_method"])
        self.assertEqual(manifest["source_sha256"],
                         hashlib.sha256(self.script.read_bytes()).hexdigest())
        speech = (self.output / "scene-01.txt").read_text(encoding="utf-8")
        self.assertEqual(speech, "假设你让助手读文件。读到一半，你按了停止。"
                                "界面停下了，工具有没有退出，还需要检查。\n")
        for scene in manifest["scenes"]:
            for field in ("audio_file", "start_s", "duration_s"):
                self.assertIsNone(scene[field])

    def test_existing_bundle_is_not_overwritten(self):
        prepare(self.script, self.output)
        original = (self.output / "manifest.json").read_bytes()
        with self.assertRaises(FileExistsError):
            prepare(self.script, self.output)
        self.assertEqual((self.output / "manifest.json").read_bytes(), original)

    def test_missing_section_number_fails_before_writing(self):
        self.script.write_text(self.script.read_text(encoding="utf-8").replace(
            "## 02", "## 03"), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "consecutive"):
            prepare(self.script, self.output)
        self.assertFalse(self.output.exists())

    def test_empty_section_fails_before_writing(self):
        self.script.write_text(self.script.read_text(encoding="utf-8") +
                               "\n## 03 空段落\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "nonempty"):
            prepare(self.script, self.output)
        self.assertFalse(self.output.exists())
