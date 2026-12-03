"""Keep diagnosis evidence, unknown state, captions and exercises consistent."""

from copy import deepcopy
from importlib.util import find_spec
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile

from video.pipeline.voice import chunk_markdown

ROOT = Path(__file__).resolve().parents[1]
LESSON = ROOT / "video/series/lessons/vol01-02e"
AVAILABLE = all(find_spec(name) is not None for name in ("cv2", "numpy", "PIL"))
if AVAILABLE:
    import numpy as np
    from PIL import Image
    from video.pipeline.chat_pilot import finish, PAPER
    from video.pipeline.intro_lesson import attach, moment
    from video.pipeline.diagnosis_lesson import compose, normal_state, receipt_state
    from video.pipeline.diagnosis_package import package


def execution():
    command = [sys.executable, "-X", "utf8", str(LESSON / "exercise.py")]
    data = json.loads(subprocess.check_output([*command, "--json"], timeout=20))
    tests = subprocess.run([*command, "--test"], capture_output=True, text=True, check=True, timeout=20)
    data["test_run"] = {"count": int(re.search(r"Ran (\d+) tests", tests.stderr)[1]),
                        "passed": tests.stderr.rstrip().endswith("OK")}
    return data


def synthetic(number):
    story = json.loads((LESSON / "storyboard.json").read_text(encoding="utf-8"))["scenes"][number - 1]
    text = chunk_markdown((LESSON / "script.md").read_text(encoding="utf-8"))[number - 1]
    events = [{"type": "WordBoundary", "text": char, "offset": round(i * .2 * 1e7), "duration": 1000000}
              for i, char in enumerate(text) if char.isalnum()]
    return attach({"id": number, "title": "测试", "text": text, "events": events,
                   "duration": len(text) * .2 + 1, "cues": []}, story)


class DiagnosisContent(unittest.TestCase):
    def test_narration_anchors_and_pauses(self):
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


class DiagnosisExecution(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = execution()

    def test_nine_standalone_contracts_pass(self):
        self.assertEqual(self.data["test_run"], {"count": 9, "passed": True})

    def test_independent_cli_cases_do_not_print_diagnosis(self):
        for key, expected in self.data["challenges"].items():
            actual = json.loads(subprocess.check_output([sys.executable, "-X", "utf8", str(LESSON / "exercise.py"), "--case", key]))
            self.assertEqual(actual, {k: v for k, v in expected.items() if k not in {"scenario", "diagnosis"}})

    def test_same_inventory_is_not_the_same_failure(self):
        rows = self.data["answers"]
        self.assertEqual([row["inventory"] for row in rows], [3, 5, 3, 3])
        self.assertEqual(len({row["diagnosis"] for row in rows}), 4)
        self.assertEqual([row["requests"] for row in rows], [1, 2, 2, 1])

    def test_actual_requests_prove_delivery_and_final_history_has_limited_scope(self):
        rows = self.data["cases"]
        self.assertTrue(rows["normal"]["result_in_later_request"])
        self.assertTrue(rows["deny"]["result_in_later_request"])
        self.assertFalse(rows["drop"]["result_in_later_request"])
        self.assertEqual(rows["normal"]["history"], rows["drop"]["history"])
        self.assertIsNone(rows["receipt_lost"]["history"])

    def test_replay_and_fresh_reference_do_not_claim_rollback(self):
        self.assertEqual([row["inventory"] for row in self.data["retry"]], [3, 1])
        self.assertEqual(self.data["reference"]["inventory_before"], 5)
        self.assertEqual(self.data["reference"]["inventory"], 3)
        self.assertEqual(execution(), self.data)


@unittest.skipUnless(AVAILABLE and Path("C:/Windows/Fonts/simkai.ttf").is_file(), "Local video environment required")
class DiagnosisFrames(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = execution()

    def test_animation_waits_for_actual_narration_boundary(self):
        scene = synthetic(3)
        self.assertFalse(normal_state(scene, moment(scene, "execute") - .01)["execute"])
        state = normal_state(scene, moment(scene, "execute"))
        self.assertTrue(state["execute"])
        self.assertFalse(state["return"] or state["second"] or state["done"])
        scene = synthetic(8)
        state = receipt_state(scene, moment(scene, "execute"))
        self.assertTrue(state["executed"])
        self.assertFalse(state["lost"] or state["history_known"] or state["second_request"])
        self.assertFalse(receipt_state(scene, scene["duration"])["history_known"])

    def test_all_beats_render_and_random_seek_preserves_subtitles(self):
        for number in range(1, 15):
            scene = synthetic(number)
            with self.subTest(scene=number):
                for beat in scene["beats"]:
                    self.assertEqual(compose(scene, beat["start"] + .8, self.data).size, (1920, 1080))
                t = scene["writing_start"] + 1
                scene["cues"] = [{"start": 0, "end": scene["duration"], "text": "先查账本，再决定下一步。"}]
                expected = np.asarray(compose(scene, t, self.data))
                compose(scene, 0, self.data)
                np.testing.assert_array_equal(expected, np.asarray(compose(scene, t, self.data)))
                caption = np.asarray(finish(Image.new("RGB", (1920, 1080), PAPER), scene, t))
                np.testing.assert_array_equal(expected[897:978], caption[897:978])

    def test_challenge_does_not_reveal_answer_values(self):
        scene = synthetic(12)
        altered = deepcopy(self.data)
        for row in altered["answers"]:
            row.update(inventory=999, requests=999, executions=999, label="提前泄露")
        t = scene["duration"] + 3
        np.testing.assert_array_equal(np.asarray(compose(scene, t, self.data)), np.asarray(compose(scene, t, altered)))

    def test_answers_are_revealed_one_row_at_a_time(self):
        scene = synthetic(13)
        altered = deepcopy(self.data)
        altered["answers"][-1]["inventory"] = 999
        before = moment(scene, "D") - .01
        after = moment(scene, "D") + .1
        np.testing.assert_array_equal(np.asarray(compose(scene, before, self.data)), np.asarray(compose(scene, before, altered)))
        self.assertFalse(np.array_equal(np.asarray(compose(scene, after, self.data)), np.asarray(compose(scene, after, altered))))

    def test_zip_runs_without_repo_or_site_packages(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            package(output, {"scenes": [], "fps": 30, "evidence": self.data})
            extracted = output / "extracted"
            with zipfile.ZipFile(output / "exercise.zip") as archive:
                archive.extractall(extracted)
            self.assertEqual((extracted / "tool_roundtrip.py").read_bytes(), (ROOT / "examples/harness/tool_roundtrip.py").read_bytes())
            command = [sys.executable, "-I", "-S", "-X", "utf8", str(extracted / "exercise.py")]
            expected = {k: v for k, v in self.data.items() if k != "test_run"}
            self.assertEqual(json.loads(subprocess.check_output([*command, "--json"], cwd=extracted)), expected)
            tests = subprocess.run([*command, "--test"], cwd=extracted, capture_output=True)
            self.assertEqual(tests.returncode, 0)
            self.assertIn(b"Ran 9 tests", tests.stderr)
            discovered = subprocess.run([sys.executable, "-I", "-S", "-X", "utf8", "-m", "unittest", "discover", "-s", str(extracted), "-v"], cwd=extracted, capture_output=True)
            self.assertEqual(discovered.returncode, 0)
            self.assertIn(b"Ran 9 tests", discovered.stderr)


if __name__ == "__main__":
    unittest.main()
