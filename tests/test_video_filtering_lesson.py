"""Keep the filtering lesson's narration, exercise and delivery consistent."""

import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
LESSON = ROOT / "video/series/lessons/vol01-03d"


class FilteringLessonTests(unittest.TestCase):
    def evidence(self):
        return json.loads(subprocess.check_output([sys.executable, "-X", "utf8", str(LESSON / "exercise.py"), "--json"]))

    def test_original_book_experiments_are_unchanged(self):
        for name in ("tool_visibility.py", "tool_roundtrip.py"):
            self.assertEqual((LESSON / name).read_bytes(), (ROOT / "examples/harness" / name).read_bytes())

    def test_narration_anchors_are_unique_and_in_teaching_order(self):
        spec = json.loads((LESSON / "storyboard.json").read_text(encoding="utf-8"))
        sections = re.split(r"^## \d{2} .+$", (LESSON / "script.md").read_text(encoding="utf-8"), flags=re.MULTILINE)[1:]
        self.assertEqual(len(sections), 14)
        for section, scene in zip(sections, spec["scenes"], strict=True):
            phrases = [b[0] for b in scene["beats"]] + [scene["writing"]]
            self.assertTrue(all(section.count(p) == 1 for p in phrases), scene["id"])
            positions = [section.index(p) for p in phrases]
            self.assertEqual(positions, sorted(set(positions)), scene["id"])

    def test_same_request_can_have_different_permission_results(self):
        rows = self.evidence()["rows"]
        self.assertEqual(rows["denied"]["request"], rows["ready"]["request"])
        self.assertEqual((rows["denied"]["inventory"], rows["ready"]["inventory"]), (5, 3))
        self.assertEqual(rows["mode"]["result"], rows["disabled"]["result"])
        self.assertNotEqual(rows["mode"]["selection"]["trace"], rows["disabled"]["selection"]["trace"])

    def test_package_runs_in_isolation_and_bundles_document_links(self):
        from video.pipeline.filtering_package import package
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            package(out, {"scenes": [], "fps": 30, "evidence": self.evidence()})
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
        from video.pipeline.filtering_handdraw import program
        scene = {"id": 1, "beats": [{"key": k, "start": 15 + i * 4} for i, k in enumerate(("catalog", "config", "request", "execute"))], "writing_start": 40}
        jobs = program(scene, {})
        self.assertEqual(jobs[0]["key"], "opening")
        self.assertLess(jobs[0]["start"], 1)
        self.assertGreater(jobs[0]["ink_pixels"], 1000)

    def test_motion_waits_for_ink_and_stays_before_handwriting(self):
        from video.pipeline.filtering_fx import motion_slot
        scene = {"beats": [{"key": k, "start": t} for k, t in [("request", 0), ("limit", 5), ("deny", 10), ("separate", 14)]], "writing_start": 27}
        ends = {"request": 4, "limit": 9, "deny": 13.9, "separate": 18}
        start, length = motion_slot(scene, "deny", ends.__getitem__)
        self.assertGreaterEqual(start, ends["separate"])
        self.assertEqual(length, 2.4)
        self.assertLess(start + length, scene["writing_start"])


if __name__ == "__main__":
    unittest.main()
