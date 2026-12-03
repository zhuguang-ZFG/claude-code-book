"""Verify the teaching fault, observable contracts, and narration-driven frames."""

from importlib.util import find_spec
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

from video.pipeline.voice import chunk_markdown

ROOT = Path(__file__).resolve().parents[1]
LESSON = ROOT / "video/series/lessons/vol01-02d"
AVAILABLE = all(find_spec(name) is not None for name in ("cv2", "numpy", "PIL"))
if AVAILABLE:
    import numpy as np
    from PIL import Image
    from video.pipeline.chat_pilot import finish, PAPER
    from video.pipeline.intro_lesson import attach, moment
    from video.pipeline.testing_lesson import compose, test_phase as phase_at, budget_state
    from video.pipeline.testing_package import package


def execution():
    return json.loads(subprocess.check_output([sys.executable, "-X", "utf8", str(LESSON / "exercise.py"), "--json"], timeout=20))


def synthetic(number):
    story = json.loads((LESSON / "storyboard.json").read_text(encoding="utf-8"))["scenes"][number - 1]
    text = chunk_markdown((LESSON / "script.md").read_text(encoding="utf-8"))[number - 1]
    events = [{"type": "WordBoundary", "text": char, "offset": round(i * .2 * 1e7), "duration": 1000000}
              for i, char in enumerate(text) if char.isalnum()]
    return attach({"id": number, "title": "测试", "text": text, "events": events,
                   "duration": len(text) * .2 + 1, "cues": []}, story)


class TestingContent(unittest.TestCase):
    def test_anchors_order_and_exercise_pause(self):
        story = json.loads((LESSON / "storyboard.json").read_text(encoding="utf-8"))
        chunks = chunk_markdown((LESSON / "script.md").read_text(encoding="utf-8"))
        self.assertEqual(len(chunks), 14)
        for scene, text in zip(story["scenes"], chunks, strict=True):
            with self.subTest(scene=scene["id"]):
                indexes = [text.index(beat[0]) for beat in scene["beats"]]
                self.assertEqual(indexes, sorted(set(indexes)))
                self.assertIn(scene["writing"], text)
        self.assertGreaterEqual(story["scenes"][4]["hold_seconds"], 5)
        self.assertGreaterEqual(story["scenes"][11]["hold_seconds"], 8)


class TestingExecution(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = execution()

    def test_fault_only_changes_actual_request_not_internal_history_or_inventory(self):
        good, bad = self.data["records"]["allow"], self.data["faulty"]
        for key in ("inventory", "status", "executions", "history"):
            self.assertEqual(good[key], bad[key])
        self.assertEqual(len(good["requests"]), len(bad["requests"]))
        self.assertEqual(good["requests"][0], bad["requests"][0])
        self.assertTrue(good["result_in_later_request"])
        self.assertFalse(bad["result_in_later_request"])
        self.assertEqual(bad["requests"][1], good["requests"][1][:-1])

    def test_weak_green_strong_red_then_original_green(self):
        weak, red, green = (self.data["tests"][name] for name in ("weak_faulty", "strong_faulty", "strong_original"))
        self.assertEqual((weak["run"], weak["failures"], weak["errors"]), (1, 0, 0))
        self.assertEqual((red["run"], red["failures"], red["errors"]), (7, 1, 0))
        self.assertEqual(red["failed_tests"], ["test_tool_result_reaches_next_request"])
        self.assertEqual((green["run"], green["failures"], green["errors"]), (7, 0, 0))

    def test_protocol_business_and_budget_have_distinct_answers(self):
        rows = self.data["records"]
        self.assertEqual((rows["allow"]["status"], rows["allow"]["inventory"]), ("end_turn", 3))
        self.assertEqual((rows["direct"]["status"], rows["direct"]["inventory"]), ("end_turn", 5))
        self.assertEqual((rows["limit"]["status"], rows["limit"]["inventory"]), ("request_limit", 3))
        self.assertEqual(len(rows["limit"]["requests"]), 1)
        self.assertEqual(rows["limit"]["executions"], 1)

    def test_rejections_leave_inventory_unchanged(self):
        for name in ("deny", "max_tokens", "incomplete_json"):
            row = self.data["records"][name]
            self.assertEqual((row["inventory"], row["executions"]), (5, 0))
            if name != "deny":
                self.assertEqual(row["status"], "ProtocolError")

    def test_fresh_fixtures_and_repeatable_evidence(self):
        self.assertEqual(self.data["isolation"], {"shared": [3, 1], "fresh": [3, 3]})
        self.assertEqual(execution(), self.data)

    def test_cli_exit_status_preserves_intentional_failure(self):
        for flag, expected in (("--test", 0), ("--demo-red", 1)):
            result = subprocess.run([sys.executable, "-X", "utf8", str(LESSON / "exercise.py"), flag], capture_output=True)
            self.assertEqual(result.returncode, expected)
            self.assertIn(b"Ran 7 tests", result.stderr)
            self.assertIn(b"FAILED (failures=1)" if expected else b"OK", result.stderr)


@unittest.skipUnless(AVAILABLE and Path("C:/Windows/Fonts/simkai.ttf").is_file(), "Local video environment required")
class TestingFrames(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = execution()

    def test_red_green_and_side_effect_states_follow_narration(self):
        scene = synthetic(7)
        self.assertIsNone(phase_at(scene, moment(scene, "red") - .01))
        self.assertEqual(phase_at(scene, moment(scene, "red")), "strong_faulty")
        self.assertEqual(phase_at(scene, moment(scene, "green") - .01), "strong_faulty")
        self.assertEqual(phase_at(scene, moment(scene, "green")), "strong_original")
        scene = synthetic(10)
        state = budget_state(scene, moment(scene, "execute"))
        self.assertTrue(state["executed"])
        self.assertFalse(state["recorded"] or state["stopped"] or state["sent"])
        self.assertTrue(budget_state(scene, moment(scene, "stop"))["recorded"])

    def test_frames_random_seek_and_subtitle_safety(self):
        for number in range(1, 15):
            scene = synthetic(number)
            with self.subTest(scene=number):
                for beat in scene["beats"]:
                    self.assertEqual(compose(scene, beat["start"] + .8, self.data).size, (1920, 1080))
                t = scene["writing_start"] + 1
                scene["cues"] = [{"start": 0, "end": scene["duration"], "text": "咱们核对实际第二次请求。"}]
                expected = np.asarray(compose(scene, t, self.data))
                compose(scene, 0, self.data)
                np.testing.assert_array_equal(expected, np.asarray(compose(scene, t, self.data)))
                caption = np.asarray(finish(Image.new("RGB", (1920, 1080), PAPER), scene, t))
                np.testing.assert_array_equal(expected[897:978], caption[897:978])

    def test_table_hides_answers_until_next_scene(self):
        scene = synthetic(12)
        changed = {**self.data, "answers": [{**r, "inventory": 999, "status": "wrong", "result_in_later_request": True}
                                           for r in self.data["answers"]]}
        t = scene["duration"] + 3
        np.testing.assert_array_equal(np.asarray(compose(scene, t, self.data)), np.asarray(compose(scene, t, changed)))

    def test_package_is_standalone_even_without_site_packages(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            package(output, {"scenes": [], "fps": 30, "evidence": self.data})
            extracted = output / "extracted"
            with zipfile.ZipFile(output / "exercise.zip") as archive:
                archive.extractall(extracted)
            self.assertEqual((extracted / "tool_roundtrip.py").read_bytes(), (ROOT / "examples/harness/tool_roundtrip.py").read_bytes())
            command = [sys.executable, "-I", "-S", "-X", "utf8", str(extracted / "exercise.py")]
            self.assertEqual(json.loads(subprocess.check_output([*command, "--json"], cwd=extracted)), self.data)
            for flag, code in (("--test", 0), ("--demo-red", 1)):
                self.assertEqual(subprocess.run([*command, flag], cwd=extracted, capture_output=True).returncode, code)
            result = subprocess.run([sys.executable, "-X", "utf8", "-m", "unittest", "test_exercise", "-v"], cwd=extracted, capture_output=True)
            self.assertEqual(result.returncode, 0)
            self.assertIn(b"Ran 7 tests", result.stderr)


if __name__ == "__main__":
    unittest.main()
