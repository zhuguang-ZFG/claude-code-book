"""Do not let visual embellishments reverse the lesson's causal order."""

from importlib.util import find_spec
from pathlib import Path
import unittest

from video.pipeline.voice import chunk_markdown

AVAILABLE = all(find_spec(name) for name in ("PIL", "numpy", "cv2"))
if AVAILABLE:
    import numpy as np
    from video.pipeline.chat_pilot import finish, PAPER
    from video.pipeline.visual_episode import compose, prepare, state, writing_start
    from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def synthetic(number):
    script = (ROOT / "video/chapters/ch02/script-plain-full.md").read_text(encoding="utf-8")
    value = chunk_markdown(script)[number - 1]
    events = [{"type": "WordBoundary", "text": char, "offset": round(i * .2 * 1e7),
               "duration": 1000000} for i, char in enumerate(value) if char.isalnum()]
    return prepare({"id": number, "title": "test", "text": value, "events": events,
                    "duration": len(value) * .2 + 1, "cues": [], "episode_total": 21})


@unittest.skipUnless(AVAILABLE, "Optional video packages unavailable")
class VisualCausality(unittest.TestCase):
    def test_display_stop_is_never_mistaken_for_tool_exit(self):
        scene = synthetic(1)
        stop = scene["visual_anchors"]["你按了停止"]
        self.assertFalse(state(scene, stop - .01)["stopped_display"])
        self.assertTrue(state(scene, stop)["stopped_display"])
        self.assertFalse(state(scene, scene["duration"])["exit_confirmed"])

    def test_next_request_has_to_arrive_before_result_is_delivered(self):
        scene = synthetic(2)
        request = scene["visual_anchors"]["再要下一个"]
        self.assertFalse(state(scene, request - .01)["next_requested"])
        self.assertTrue(state(scene, request)["next_requested"])
        self.assertFalse(state(scene, request)["next_arrived"])
        self.assertFalse(state(scene, request + 1.21)["result_ready"])
        self.assertFalse(state(scene, request + 2.81)["result_delivered"])
        self.assertTrue(state(scene, request + 4.01)["result_delivered"])
        self.assertFalse(state(scene, request + 9)["history_saved"])

    def test_cancellation_response_cleanup_and_exit_are_separate(self):
        scene = synthetic(3)
        a = scene["visual_anchors"]
        sent = state(scene, a["取消信号还得传下去"])
        self.assertTrue(sent["signal_sent"])
        self.assertFalse(sent["tool_responded"])
        responded = state(scene, a["响应这个信号"])
        self.assertTrue(responded["tool_responded"])
        self.assertFalse(responded["cleanup_started"])
        self.assertFalse(state(scene, a["释放资源"])["file_closed"])
        self.assertFalse(state(scene, a["关掉文件"])["exit_confirmed"])
        self.assertTrue(state(scene, a["finally"] + 1)["exit_confirmed"])

    def test_backpressure_does_not_stop_independent_buffering(self):
        scene = synthetic(3)
        a = scene["visual_anchors"]
        self.assertFalse(state(scene, a["界面处理得慢"] - .01)["pressure"])
        s = state(scene, a["容量上限"])
        self.assertTrue(s["pressure"] and s["independent_tool"] and s["capacity"])

    def test_replaced_dependencies_do_not_imply_side_effect_isolation(self):
        scene = synthetic(13)
        self.assertEqual(state(scene, 0)["installed"], 0)
        last = state(scene, scene["duration"])
        self.assertEqual(last["installed"], 4)
        self.assertTrue(last["outside_scope"])
        self.assertFalse(last["all_side_effects_isolated"])

    def test_missing_phrase_fails_instead_of_guessing_timing(self):
        with self.assertRaises(ValueError):
            prepare({"id": 1, "text": "another script", "events": []})


@unittest.skipUnless(AVAILABLE and Path("C:/Windows/Fonts/simkai.ttf").exists(), "Local Windows fonts required")
class VisualFrames(unittest.TestCase):
    def test_random_seek_and_pen_never_change_caption_pixels(self):
        for number in (1, 2, 3, 13):
            scene = synthetic(number)
            scene["cues"] = [{"start": 0, "end": scene["duration"], "text": "先看看它做了什么。"}]
            t = writing_start(scene) + 1.1
            with self.subTest(number=number):
                expected = np.asarray(compose(scene, t))
                compose(scene, 0)
                np.testing.assert_array_equal(expected, np.asarray(compose(scene, t)))
                caption = np.asarray(finish(Image.new("RGB", (1920, 1080), PAPER), scene, t))
                np.testing.assert_array_equal(expected[897:978], caption[897:978])
                without = np.asarray(compose({**scene, "cues": []}, t))
                np.testing.assert_array_equal(expected[:885], without[:885])

    def test_important_states_are_visibly_distinct(self):
        scene = synthetic(3)
        a = scene["visual_anchors"]
        waiting = np.asarray(compose(scene, a["取消信号还得传下去"] + .1))
        done = np.asarray(compose(scene, a["finally"] + 1))
        self.assertGreater(np.count_nonzero(waiting[380:700] != done[380:700]), 5000)


if __name__ == "__main__":
    unittest.main()
