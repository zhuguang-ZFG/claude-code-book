"""Livelier scenes must preserve deterministic timing and readable captions."""

from importlib.util import find_spec
from pathlib import Path
import unittest

AVAILABLE = all(find_spec(name) is not None for name in ("cv2", "numpy", "PIL"))
if AVAILABLE:
    import numpy as np
    from PIL import Image

    from video.pipeline.chat_pilot import compose
    from video.pipeline.lively_overlay import burst, ease_out, reaction, settle, trail


def scene_three():
    return {"id": 3, "title": "取消与背压", "handdrawn": True,
            "anchors": dict(zip(("return 方法", "打断不了", "取消信号还得传下去",
                                 "响应这个信号", "释放资源", "界面处理得慢",
                                 "这叫背压", "自己的缓冲区", "容量上限"),
                                (10, 14, 18, 24, 28, 36, 39, 43, 47), strict=True)),
            "cues": [{"start": 0, "end": 55, "text": "咱们顺着这条线看看。"}]}


@unittest.skipUnless(AVAILABLE, "Optional video dependencies are unavailable")
class LivelyTiming(unittest.TestCase):
    def test_motion_stops_at_endpoints(self):
        for fn in (ease_out, settle):
            self.assertAlmostEqual(fn(-1), 0)
            self.assertAlmostEqual(fn(0), 0)
            self.assertAlmostEqual(fn(1), 1)
            self.assertAlmostEqual(fn(10), 1)
        self.assertLess(max(settle(i / 100) for i in range(101)), 1.1)

    def test_reaction_does_not_claim_cleanup_before_response(self):
        scene = scene_three()
        self.assertEqual(reaction(scene, 23.99)[1], "等它响应")
        self.assertEqual(reaction(scene, 24)[1], "收到回应了")
        self.assertEqual(reaction(scene, 27.99)[1], "收到回应了")
        self.assertEqual(reaction(scene, 28)[1], "收好尾了")
        self.assertEqual(reaction(scene, 43)[1], "这边还在写")

    def test_short_accents_are_absent_before_and_after_their_window(self):
        for age in (-.1, 2):
            image = Image.new("RGB", (500, 300), "white")
            before = image.tobytes()
            burst(image, (200, 150), age)
            trail(image, (50, 100), (300, 100), age)
            self.assertEqual(image.tobytes(), before)


@unittest.skipUnless(AVAILABLE and Path("C:/Windows/Fonts/simkai.ttf").is_file(),
                     "Rendering uses local Windows fonts")
class LivelyFrames(unittest.TestCase):
    def test_random_access_matches_sequential_frame_and_preserves_captions(self):
        scene = scene_three()
        lively = {**scene, "lively": True}
        for t in (1, 18.3, 24.2, 28.4, 43.2, 47.2):
            with self.subTest(time=t):
                expected = np.asarray(compose(lively, t)).copy()
                compose(lively, 49.9)
                actual = np.asarray(compose(lively, t))
                np.testing.assert_array_equal(actual, expected)
                previous = np.asarray(compose(scene, t))
                np.testing.assert_array_equal(actual[885:], previous[885:])
                self.assertGreater(np.count_nonzero(actual[:885] != previous[:885]), 100)


if __name__ == "__main__":
    unittest.main()
