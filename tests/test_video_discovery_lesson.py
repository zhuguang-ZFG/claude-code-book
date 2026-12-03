"""Regression checks for a runnable, ordered 03C discovery lesson."""

import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
LESSON = ROOT / "video/series/lessons/vol01-03c"


class DiscoveryLessonTests(unittest.TestCase):
    def test_original_book_experiments_are_unchanged(self):
        for name in ("tool_visibility.py", "tool_roundtrip.py"):
            self.assertEqual((LESSON / name).read_bytes(), (ROOT / "examples/harness" / name).read_bytes())

    def test_narration_anchors_are_unique_and_in_teaching_order(self):
        spec = json.loads((LESSON / "storyboard.json").read_text(encoding="utf-8"))
        sections = re.split(r"^## \d{2} .+$", (LESSON / "script.md").read_text(encoding="utf-8"), flags=re.MULTILINE)[1:]
        self.assertEqual(len(sections), 14)
        for section, scene in zip(sections, spec["scenes"], strict=True):
            positions = [section.index(beat[0]) for beat in scene["beats"]]
            self.assertEqual(positions, sorted(set(positions)))
            self.assertGreater(section.index(scene["writing"]), positions[-1])

    def test_same_error_can_have_different_loading_evidence(self):
        data = json.loads(subprocess.check_output([sys.executable, "-X", "utf8", str(LESSON / "exercise.py"), "--json"]))
        a, b, c, d = [data["rows"][name] for name in ("discovered", "stale", "denied", "ready")]
        self.assertEqual(a["result"], b["result"])
        self.assertEqual(a["loaded"], {})
        self.assertIn("reserve", b["loaded"])
        self.assertEqual((c["executions"], d["executions"], d["inventory"]), (0, 1, 3))

    def test_package_runs_in_isolation_and_bundles_document_links(self):
        from video.pipeline.discovery_package import package
        data = json.loads(subprocess.check_output([sys.executable, "-X", "utf8", str(LESSON / "exercise.py"), "--json"]))
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            package(out, {"scenes": [], "fps": 30, "evidence": data})
            unpacked = out / "exercise"
            with zipfile.ZipFile(out / "exercise.zip") as archive:
                archive.extractall(unpacked)
            result = subprocess.run([sys.executable, "-I", "-X", "utf8", "-c",
                "import sys,runpy; sys.path.insert(0,'.'); sys.argv=['exercise.py','--test']; runpy.run_path('exercise.py',run_name='__main__')"],
                cwd=unpacked, capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Ran 10 tests", result.stderr)
            for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", (unpacked / "README.md").read_text(encoding="utf-8")):
                self.assertTrue((unpacked / target).is_file(), target)

    def test_opening_has_drawn_content_before_first_speech_anchor(self):
        from video.pipeline.discovery_handdraw import program
        scene = {"id": 1, "beats": [{"key": k, "start": 15 + i * 4} for i, k in enumerate(("search", "load", "request", "execute"))], "writing_start": 40}
        jobs = program(scene, {})
        self.assertEqual(jobs[0]["key"], "opening")
        self.assertLess(jobs[0]["start"], 1)
        self.assertGreater(jobs[0]["ink_pixels"], 1000)

    def test_discovery_motion_has_room_after_required_ink(self):
        from video.pipeline.discovery_fx import motion_slot
        scene = {"beats": [{"key": k, "start": t} for k, t in [("loaded", 0), ("old", 5), ("blocked", 10), ("compare", 14)]], "writing_start": 27}
        ends = {"loaded": 4, "old": 9, "blocked": 13.9, "compare": 18}
        start, length = motion_slot(scene, "blocked", ends.__getitem__)
        self.assertGreaterEqual(start, ends["compare"])
        self.assertEqual(length, 2.4)
        self.assertLess(start + length, scene["writing_start"])


if __name__ == "__main__":
    unittest.main()
