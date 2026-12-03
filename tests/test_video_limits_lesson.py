"""Check the teaching boundaries, actual book guard, and visible state ordering."""

from importlib.util import find_spec
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
import zipfile

from video.pipeline.voice import chunk_markdown

ROOT = Path(__file__).resolve().parents[1]
LESSON = ROOT / "video/series/lessons/vol01-02c"
EXPERIMENT = runpy.run_path(str(LESSON / "exercise.py"))
AVAILABLE = all(find_spec(name) is not None for name in ("cv2", "numpy", "PIL"))
if AVAILABLE:
    import numpy as np
    from PIL import Image
    from video.pipeline.chat_pilot import finish, PAPER
    from video.pipeline.intro_lesson import attach, moment
    from video.pipeline.limits_lesson import compose, output_count
    from video.pipeline.limits_package import package


def synthetic(number):
    story = json.loads((LESSON / "storyboard.json").read_text(encoding="utf-8"))["scenes"][number - 1]
    text = chunk_markdown((LESSON / "script.md").read_text(encoding="utf-8"))[number - 1]
    events = [{"type": "WordBoundary", "text": char, "offset": round(i * .2 * 1e7), "duration": 1000000}
              for i, char in enumerate(text) if char.isalnum()]
    return attach({"id": number, "title": "测试", "text": text, "events": events,
                   "duration": len(text) * .2 + 1, "cues": []}, story)


class LimitsContent(unittest.TestCase):
    def test_storyboard_anchors_and_prediction_pauses(self):
        story = json.loads((LESSON / "storyboard.json").read_text(encoding="utf-8"))
        chunks = chunk_markdown((LESSON / "script.md").read_text(encoding="utf-8"))
        self.assertEqual(len(chunks), 14)
        for scene, text in zip(story["scenes"], chunks, strict=True):
            with self.subTest(scene=scene["id"]):
                positions = [text.index(beat[0]) for beat in scene["beats"]]
                self.assertEqual(positions, sorted(set(positions)))
                self.assertIn(scene["writing"], text)
                self.assertTrue(scene["objective"])
        for index in (2, 6):
            self.assertGreaterEqual(story["scenes"][index]["hold_seconds"], 5)
        self.assertGreaterEqual(story["scenes"][11]["hold_seconds"], 8)


class LimitsExecution(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = EXPERIMENT["experiment"]()

    def test_input_retry_does_not_shrink_and_compact_keeps_constraints(self):
        unchanged, compact = (self.data["input"][key] for key in ("unchanged", "compact"))
        self.assertEqual([r["units"] for r in unchanged["requests"]], [14, 14, 14])
        self.assertEqual(unchanged["accepted"], 0)
        self.assertEqual([r["units"] for r in compact["requests"]], [14, 8])
        self.assertEqual(compact["accepted"], 1)
        self.assertTrue(compact["constraint_preserved"])
        self.assertEqual(self.data["lossy"], {"units": 6, "constraint_preserved": False, "sent": False})

    def test_compacting_can_still_fail_with_a_finite_exit(self):
        row = self.data["input"]["still_large"]
        self.assertEqual([r["units"] for r in row["requests"]], [24, 18])
        self.assertEqual((row["accepted"], row["status"]), (0, "input_limit"))

    def test_continuation_has_history_and_restart_repeats(self):
        good, restart = (self.data["output"][key] for key in ("continue", "restart"))
        self.assertEqual(good["pieces"], EXPERIMENT["PLAN"])
        self.assertEqual(good["status"], "end_turn")
        request = good["requests"][1]["messages"]
        self.assertEqual(request[1]["lines"], EXPERIMENT["PLAN"][:2])
        self.assertEqual(request[2]["role"], "user")
        self.assertEqual((len(restart["pieces"]), restart["unique_lines"]), (6, 2))
        self.assertTrue(all(r["messages"] == restart["requests"][0]["messages"] for r in restart["requests"]))

    def test_budget_exhaustion_does_not_claim_completion(self):
        row = self.data["output"]["limited"]
        self.assertEqual((row["accepted"], row["status"], row["unique_lines"]), (2, "request_limit", 4))
        for value in (0, -1, True, 1.5):
            for name in ("input_experiment", "output_experiment"):
                with self.subTest(value=value, name=name), self.assertRaises(ValueError):
                    EXPERIMENT[name](max_requests=value)

    def test_original_protocol_rejects_both_partial_cases_before_side_effects(self):
        self.assertEqual(len(self.data["protocol"]), 2)
        for row in self.data["protocol"]:
            self.assertEqual((row["error"], row["executions"], row["inventory"]), ("ProtocolError", 0, 5))
        self.assertEqual([r["inventory"] for r in self.data["replay"]], [3, 1])
        self.assertEqual([r["executions"] for r in self.data["replay"]], [1, 2])

    def test_repeated_run_produces_identical_evidence(self):
        self.assertEqual(EXPERIMENT["experiment"](), self.data)
        result = subprocess.check_output([sys.executable, "-X", "utf8", str(LESSON / "exercise.py"), "--json"])
        self.assertEqual(json.loads(result), self.data)


@unittest.skipUnless(AVAILABLE and Path("C:/Windows/Fonts/simkai.ttf").is_file(), "Local video environment required")
class LimitsFrames(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = EXPERIMENT["experiment"]()

    def test_output_does_not_arrive_before_its_narrated_anchor(self):
        for number, key, before, after in [(7, "partial", 0, 2), (8, "second", 2, 4),
                                           (8, "third", 4, 5), (9, "second", 2, 4)]:
            scene = synthetic(number)
            self.assertEqual(output_count(scene, moment(scene, key) - .01), before)
            self.assertEqual(output_count(scene, moment(scene, key)), after)

    def test_all_frames_support_random_seek_and_protect_subtitles(self):
        for number in range(1, 15):
            scene = synthetic(number)
            with self.subTest(scene=number):
                for beat in scene["beats"]:
                    self.assertEqual(compose(scene, beat["start"] + .8, self.data).size, (1920, 1080))
                t = scene["writing_start"] + 1
                scene["cues"] = [{"start": 0, "end": scene["duration"], "text": "材料、回答和动作，咱们分开查。"}]
                expected = np.asarray(compose(scene, t, self.data))
                compose(scene, 0, self.data)
                np.testing.assert_array_equal(expected, np.asarray(compose(scene, t, self.data)))
                caption = np.asarray(finish(Image.new("RGB", (1920, 1080), PAPER), scene, t))
                np.testing.assert_array_equal(expected[897:978], caption[897:978])

    def test_exercise_keeps_answers_hidden(self):
        scene = synthetic(12)
        changed = {**self.data, "answers": [{**row, "requests": 999, "accepted": 999,
                    "status": "wrong"} for row in self.data["answers"]]}
        t = scene["duration"] + 3
        np.testing.assert_array_equal(np.asarray(compose(scene, t, self.data)),
                                      np.asarray(compose(scene, t, changed)))

    def test_packaged_exercise_runs_isolated_and_preserves_book_source(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            package(output, {"scenes": [], "fps": 30, "evidence": self.data})
            extracted = output / "extract"
            with zipfile.ZipFile(output / "exercise.zip") as archive:
                archive.extractall(extracted)
            self.assertEqual((extracted / "tool_roundtrip.py").read_bytes(),
                             (ROOT / "examples/harness/tool_roundtrip.py").read_bytes())
            result = subprocess.check_output([sys.executable, "-I", "-S", "-X", "utf8",
                                               str(extracted / "exercise.py"), "--json"], cwd=extracted)
            self.assertEqual(json.loads(result), self.data)
            page = (output / "index.html").read_text(encoding="utf-8")
            self.assertIn("<details><summary>", page)
            self.assertNotIn("Node.js", page)


if __name__ == "__main__":
    unittest.main()
