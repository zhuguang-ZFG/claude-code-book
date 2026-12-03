"""Regression checks for actual pen drawing throughout the lesson body."""

from copy import deepcopy
from importlib.util import find_spec
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

AVAILABLE = all(find_spec(name) is not None for name in ("cv2", "numpy", "PIL"))
ROOT = Path(__file__).resolve().parents[1]
if AVAILABLE:
    import numpy as np
    from video.pipeline import contract_lesson as original
    if find_spec("video.pipeline.contract_handdraw"):
        from video.pipeline import contract_handdraw as drawing
    else:
        drawing = original


def scene(number):
    story = json.loads((ROOT / "video/series/lessons/vol01-03a/storyboard.json").read_text(encoding="utf-8"))["scenes"][number - 1]
    return {"id": number, "title": "工具契约", "story": story,
            "beats": [{"key": b[1], "label": b[2], "start": 3 + i * 7} for i, b in enumerate(story["beats"])],
            "writing_start": 43, "duration": 51, "frames": 1680, "start_frame": (number - 1) * 1680,
            "episode_total": 14, "reaction_beats": [(0, "一起看", "look")],
            "cues": [{"start": 0, "end": 51, "text": "我们先查这张调用单。"}]}


@unittest.skipUnless(AVAILABLE and Path("C:/Windows/Fonts/simkai.ttf").is_file(), "Local video environment required")
class ContractHanddraw(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.evidence = json.loads(subprocess.check_output([
            sys.executable, "-X", "utf8", str(ROOT / "video/series/lessons/vol01-03a/exercise.py"), "--json"]))
        cls.evidence["test_run"] = {"count": 12, "passed": True}

    def test_pen_draws_body_instead_of_only_intro_and_takeaway(self):
        for number, t in ((1, 4), (3, 11), (7, 4), (10, 11), (13, 4)):
            with self.subTest(scene=number), patch.object(drawing, "stamp_pen", wraps=drawing.stamp_pen) as pen:
                drawing.compose(scene(number), t, self.evidence)
                self.assertTrue(pen.called, "Narrated body content must be drawn by the pen")

    def test_panel_ink_accumulates_and_does_not_pop_in_complete(self):
        s = scene(3)
        with patch.object(drawing, "stamp_pen"):
            images = [np.asarray(drawing.compose(s, t, self.evidence))[350:530, 190:890] for t in (.3, 1.3, 2.8, 6.5)]
        ink = [np.max(a, axis=2) < 190 for a in images]
        self.assertGreater(int(ink[-1].sum()), 1000)
        self.assertLess(int(ink[0].sum()), int(ink[-1].sum()) * .2)
        self.assertGreater(int(ink[2].sum()), int(ink[1].sum()))
        for a, b in zip(ink, ink[1:]):
            self.assertTrue(np.all(~a | b), "Previously drawn ink disappeared")

    def test_subtitles_remain_pixel_identical(self):
        for number in (1, 3, 8, 13):
            s = scene(number)
            for t in (.4, 4, 12, 45):
                np.testing.assert_array_equal(
                    np.asarray(original.compose(s, t, self.evidence))[885:985],
                    np.asarray(drawing.compose(s, t, self.evidence))[885:985])

    def test_undrawn_text_has_no_faint_ghost_pixels(self):
        s = scene(7)
        pixels = np.asarray(drawing.body_frame(s, s["beats"][0]["start"], self.evidence)[0])
        paper = np.all(pixels == (246, 240, 228), axis=2)
        card = np.all(pixels == (255, 252, 245), axis=2)
        self.assertTrue(np.all(paper | card), "Unwritten antialiased text leaked through the blank surface")

    def test_seeking_does_not_change_the_drawing(self):
        s = scene(3)
        expected = np.asarray(drawing.compose(s, 11.2, self.evidence))
        drawing.compose(s, 47, self.evidence)
        drawing.compose(s, .1, self.evidence)
        np.testing.assert_array_equal(expected, np.asarray(drawing.compose(s, 11.2, self.evidence)))

    def test_future_answer_does_not_leak_through_drawing(self):
        changed = deepcopy(self.evidence)
        changed["answers"][3].update(inventory=999, label="错误答案")
        for number, t in ((12, 38), (13, 19)):
            s = scene(number)
            np.testing.assert_array_equal(np.asarray(drawing.compose(s, t, self.evidence)),
                                          np.asarray(drawing.compose(s, t, changed)))


@unittest.skipUnless(AVAILABLE, "Local video dependencies required")
class NarrationTimeline(unittest.TestCase):
    def test_serialized_reaction_beats_keep_the_same_timeline(self):
        from video.pipeline.build_contract_handdraw import validate_timeline

        data = {"scenes": [scene(1)], "frames": 1680}
        validate_timeline(data, json.loads(json.dumps(data)))

    def test_actual_timing_and_frame_changes_are_rejected(self):
        from video.pipeline.build_contract_handdraw import validate_timeline

        data = {"scenes": [scene(1)], "frames": 1680}
        base = json.loads(json.dumps(data))
        for change in ("beat", "frame"):
            changed = deepcopy(data)
            if change == "beat":
                changed["scenes"][0]["beats"][0]["start"] += .1
            else:
                changed["frames"] += 1
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "narration timeline"):
                validate_timeline(changed, base)


if __name__ == "__main__":
    unittest.main()
