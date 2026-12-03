"""Exercise actual cancellation, sampled states, and narration-driven visuals."""

from importlib.util import find_spec
import json
from pathlib import Path
import shutil
import subprocess
import unittest

from video.pipeline.voice import chunk_markdown

ROOT = Path(__file__).resolve().parents[1]
LESSON = ROOT / "video/series/lessons/vol01-02b"
NODE = shutil.which("node")
AVAILABLE = all(find_spec(name) is not None for name in ("cv2", "numpy", "PIL"))
if AVAILABLE:
    import numpy as np
    from PIL import Image
    from video.pipeline.chat_pilot import finish, PAPER
    from video.pipeline.intro_lesson import attach, moment
    from video.pipeline.stream_lesson import compose, cancellation_state


def execution():
    return json.loads(subprocess.check_output([NODE, str(LESSON / "exercise.mjs"), "--json"], timeout=15))


def synthetic(number):
    story = json.loads((LESSON / "storyboard.json").read_text(encoding="utf-8"))["scenes"][number - 1]
    text = chunk_markdown((LESSON / "script.md").read_text(encoding="utf-8"))[number - 1]
    events = [{"type": "WordBoundary", "text": char, "offset": round(i * .2 * 1e7), "duration": 1000000}
              for i, char in enumerate(text) if char.isalnum()]
    return attach({"id": number, "title": "测试", "text": text, "events": events,
                   "duration": len(text) * .2 + 1, "cues": []}, story)


class StreamContent(unittest.TestCase):
    def test_storyboard_anchors_are_in_order(self):
        story = json.loads((LESSON / "storyboard.json").read_text(encoding="utf-8"))
        chunks = chunk_markdown((LESSON / "script.md").read_text(encoding="utf-8"))
        self.assertEqual(len(chunks), 14)
        for scene, text in zip(story["scenes"], chunks, strict=True):
            with self.subTest(scene=scene["id"]):
                positions = [text.index(beat[0]) for beat in scene["beats"]]
                self.assertEqual(positions, sorted(set(positions)))
                self.assertIn(scene["writing"], text)
                self.assertTrue(scene["objective"])
        self.assertGreaterEqual(story["scenes"][2]["hold_seconds"], 5)
        self.assertGreaterEqual(story["scenes"][6]["hold_seconds"], 5)
        self.assertGreaterEqual(story["scenes"][11]["hold_seconds"], 8)


@unittest.skipUnless(NODE, "Node.js required for async-generator experiments")
class StreamExecution(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = execution()

    def test_pulling_pauses_but_background_buffer_keeps_working(self):
        pull, buffer = self.data["pull"], self.data["buffer"]
        self.assertEqual((pull["beforeFirst"], pull["whilePaused"], pull["produced"]), (0, 1, 3))
        self.assertEqual([row["value"]["id"] for row in pull["received"]], [1, 2, 3])
        self.assertEqual(pull["terminal"], {"value": {"status": "complete"}, "done": True})
        self.assertTrue(pull["cleaned"] and buffer["cleaned"] and buffer["backgroundJoined"])
        self.assertEqual(buffer["whilePaused"], {"displayed": [1], "produced": 4, "buffered": [3, 4], "dropped": 1})
        self.assertLessEqual(max(len(row["buffered"]) for row in buffer["trace"] if "buffered" in row), buffer["capacity"])

    def test_return_queues_without_interrupting_pending_next(self):
        row = self.data["cancellation"][0]
        self.assertFalse(row["beforeRelease"]["operationExited"])
        self.assertFalse(row["beforeRelease"]["cleanup"])
        self.assertFalse(row["beforeRelease"]["closeSettled"])
        self.assertFalse(row["firstResult"]["done"])
        self.assertTrue(row["closeResult"]["done"])
        events = [e["action"] for e in row["trace"]]
        self.assertLess(events.index("close_requested"), events.index("release_gate"))
        self.assertLess(events.index("release_gate"), events.index("operation_complete"))
        self.assertLess(events.index("operation_complete"), events.index("cleanup"))

    def test_signal_requires_listener_and_cancellation_does_not_undo_inventory(self):
        wired, ignored = self.data["cancellation"][1:]
        self.assertTrue(wired["immediately"]["signalAborted"])
        self.assertFalse(wired["immediately"]["operationExited"])
        self.assertFalse(wired["immediately"]["cleanup"])
        self.assertTrue(wired["beforeRelease"]["operationExited"] and wired["beforeRelease"]["cleanup"])
        self.assertTrue(wired["beforeRelease"]["cancellationObserved"])
        self.assertEqual(wired["firstResult"], {"value": {"status": "aborted"}, "done": True})
        self.assertTrue(ignored["beforeRelease"]["signalAborted"])
        self.assertFalse(ignored["beforeRelease"]["operationExited"] or ignored["beforeRelease"]["cleanup"])
        for row in self.data["cancellation"]:
            self.assertEqual(row["final"]["inventory"], 3)
            self.assertTrue(row["final"]["cleanup"] and row["final"]["operationExited"])
            self.assertTrue(row["final"]["closeSettled"])

    def test_three_scenarios_are_repeatable(self):
        for _ in range(2):
            self.assertEqual(execution(), self.data)


@unittest.skipUnless(AVAILABLE and NODE and Path("C:/Windows/Fonts/simkai.ttf").is_file(), "Local video environment required")
class StreamFrames(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = execution()

    def test_cancel_animation_keeps_notification_exit_and_cleanup_separate(self):
        scene = synthetic(9)
        sent = cancellation_state(scene, moment(scene, "request") + .1)
        self.assertTrue(sent["signal"])
        self.assertFalse(sent["exited"] or sent["cleanup"])
        exited = cancellation_state(scene, moment(scene, "exit"))
        self.assertTrue(exited["exited"])
        self.assertFalse(exited["cleanup"])
        self.assertFalse(exited["released"])
        for number in (8, 10):
            scene = synthetic(number)
            for t in (moment(scene, "request"), moment(scene, "release") - .1):
                s = cancellation_state(scene, t)
                self.assertFalse(s["exited"] or s["cleanup"])
                self.assertEqual(s["inventory"], 3)

    def test_frames_render_deterministically_with_protected_subtitles(self):
        for number in range(1, 15):
            scene = synthetic(number)
            with self.subTest(scene=number):
                for beat in scene["beats"]:
                    self.assertEqual(compose(scene, beat["start"] + .8, self.data).size, (1920, 1080))
                t = scene["writing_start"] + 1
                scene["cues"] = [{"start": 0, "end": scene["duration"], "text": "咱们看同一时点的记录。"}]
                expected = np.asarray(compose(scene, t, self.data))
                compose(scene, 0, self.data)
                np.testing.assert_array_equal(expected, np.asarray(compose(scene, t, self.data)))
                caption = np.asarray(finish(Image.new("RGB", (1920, 1080), PAPER), scene, t))
                np.testing.assert_array_equal(expected[897:978], caption[897:978])

    def test_exercise_hides_answers(self):
        scene = synthetic(12)
        original = np.asarray(compose(scene, scene["duration"] + 3, self.data))
        changed = {**self.data, "answers": [{**row, "inventory": 999, "signal": False,
                    "exitedBeforeRelease": False, "cleanedBeforeRelease": False} for row in self.data["answers"]]}
        np.testing.assert_array_equal(original, np.asarray(compose(scene, scene["duration"] + 3, changed)))


if __name__ == "__main__":
    unittest.main()
