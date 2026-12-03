"""The introductory lesson must teach the book's actual offline observations."""

from importlib.util import find_spec, module_from_spec, spec_from_file_location
import json
from pathlib import Path
import unittest

from video.pipeline.voice import chunk_markdown

ROOT = Path(__file__).resolve().parents[1]
LESSON = ROOT / "video/series/lessons/vol01-02a"
AVAILABLE = all(find_spec(name) is not None for name in ("cv2", "numpy", "PIL"))
if AVAILABLE:
    import numpy as np
    from PIL import Image
    from video.pipeline.chat_pilot import finish, PAPER
    from video.pipeline.intro_lesson import attach, causal_state, compose, moment
    from video.pipeline.build_intro_lesson import loudness_report

spec = spec_from_file_location("intro_exercise", LESSON / "exercise.py")
exercise = module_from_spec(spec)
spec.loader.exec_module(exercise)


def synthetic(number):
    story = json.loads((LESSON / "storyboard.json").read_text(encoding="utf-8"))["scenes"][number - 1]
    text = chunk_markdown((LESSON / "script.md").read_text(encoding="utf-8"))[number - 1]
    events = [{"type": "WordBoundary", "text": char, "offset": round(i * .2 * 1e7), "duration": 1000000}
              for i, char in enumerate(text) if char.isalnum()]
    return attach({"id": number, "title": "测试", "text": text, "events": events,
                   "duration": len(text) * .2 + 1, "cues": []}, story)


class LessonContent(unittest.TestCase):
    def test_scenes_and_anchors_match_full_script(self):
        spec = json.loads((LESSON / "storyboard.json").read_text(encoding="utf-8"))
        chunks = chunk_markdown((LESSON / "script.md").read_text(encoding="utf-8"))
        self.assertEqual(len(chunks), 14)
        self.assertEqual([s["id"] for s in spec["scenes"]], list(range(1, 15)))
        for scene, text in zip(spec["scenes"], chunks, strict=True):
            with self.subTest(scene=scene["id"]):
                positions = [text.index(beat[0]) for beat in scene["beats"]]
                self.assertEqual(positions, sorted(set(positions)))
                self.assertIn(scene["writing"], text)
                self.assertTrue(scene["objective"])
        self.assertGreaterEqual(spec["scenes"][4]["hold_seconds"], 5)
        self.assertGreaterEqual(spec["scenes"][11]["hold_seconds"], 8)

    def test_exercise_observations_come_from_real_loop(self):
        rows = exercise.records()
        self.assertEqual(exercise.answers(rows), [
            {"scenario": "allow", "remaining": 3, "executions": 1, "result_in_history": True, "result_in_later_request": True},
            {"scenario": "deny", "remaining": 5, "executions": 0, "result_in_history": True, "result_in_later_request": True},
            {"scenario": "limit", "remaining": 3, "executions": 1, "result_in_history": True, "result_in_later_request": False}])
        self.assertEqual(rows[0]["reservations"], [{"sku": "book", "quantity": 2}])
        self.assertEqual(rows[1]["status"], "end_turn")
        self.assertEqual(json.loads(rows[1]["results"][0]["content"])["code"], "permission_denied")
        self.assertEqual(rows[2]["status"], "request_limit")
        self.assertFalse(exercise.has_result(rows[2]["requests"][0]))


@unittest.skipUnless(AVAILABLE, "Optional video packages unavailable")
class LessonAudio(unittest.TestCase):
    def test_loudness_json_allows_trailing_ffmpeg_progress(self):
        report = {"input_i": "-16.00", "input_tp": "-1.50", "target_offset": "0.00"}
        encoded = json.dumps(report, indent=2)
        for trailer in ("\n", "\nsize=N/A time=00:12:15.86 bitrate=N/A speed=32.1x\n"):
            with self.subTest(trailer=trailer):
                log = "[Parsed_loudnorm_0 @ 0000]\n" + encoded + trailer
                self.assertEqual(loudness_report(log), report)
        with self.assertRaisesRegex(ValueError, "did not produce"):
            loudness_report("Error opening input file")
        with self.assertRaises(json.JSONDecodeError):
            loudness_report('[Parsed_loudnorm_0]\n{"input_i":')


@unittest.skipUnless(AVAILABLE, "Optional video packages unavailable")
class LessonCausality(unittest.TestCase):
    def test_success_does_not_jump_from_execution_to_model_receipt(self):
        scene = synthetic(8)
        s = causal_state(scene, moment(scene, "execute"))
        self.assertTrue(s["executed"])
        self.assertFalse(s["result"] or s["recorded"] or s["sent"])
        s = causal_state(scene, moment(scene, "result"))
        self.assertTrue(s["result"])
        self.assertFalse(s["recorded"] or s["sent"])
        self.assertFalse(causal_state(scene, moment(scene, "history"))["sent"])
        self.assertTrue(causal_state(scene, moment(scene, "send"))["sent"])

    def test_limit_never_sends_result_and_deny_never_executes(self):
        limit, deny = synthetic(10), synthetic(11)
        for step in range(100):
            self.assertFalse(causal_state(limit, limit["duration"] * step / 99)["sent"])
            self.assertFalse(causal_state(deny, deny["duration"] * step / 99)["executed"])
        self.assertTrue(causal_state(limit, limit["duration"])["recorded"])
        self.assertTrue(causal_state(deny, deny["duration"])["sent"])


@unittest.skipUnless(AVAILABLE and Path("C:/Windows/Fonts/simkai.ttf").is_file(), "Local Windows fonts required")
class LessonFrames(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rows = exercise.records()
        cls.evidence = {"records": rows, "answers": exercise.answers(rows), "stdout": "allow: status=end_turn requests=2"}

    def test_all_layouts_render_at_beats_and_pen_keeps_subtitles_clear(self):
        for number in range(1, 15):
            scene = synthetic(number)
            with self.subTest(scene=number):
                for beat in scene["beats"]:
                    self.assertEqual(compose(scene, beat["start"] + .8, self.evidence).size, (1920, 1080))
                t = scene["writing_start"] + 1
                scene["cues"] = [{"start": 0, "end": scene["duration"], "text": "咱们从记录里找依据。"}]
                expected = np.asarray(compose(scene, t, self.evidence))
                compose(scene, 0, self.evidence)
                np.testing.assert_array_equal(expected, np.asarray(compose(scene, t, self.evidence)))
                caption = np.asarray(finish(Image.new("RGB", (1920, 1080), PAPER), scene, t))
                np.testing.assert_array_equal(expected[897:978], caption[897:978])

    def test_exercise_table_does_not_reveal_answers_before_answer_scene(self):
        scene = synthetic(12)
        original = np.asarray(compose(scene, scene["duration"] + 3, self.evidence))
        changed = {**self.evidence, "answers": [{**row, "remaining": 999, "executions": 999,
                    "result_in_history": False, "result_in_later_request": False} for row in self.evidence["answers"]]}
        np.testing.assert_array_equal(original, np.asarray(compose(scene, scene["duration"] + 3, changed)))


if __name__ == "__main__":
    unittest.main()
