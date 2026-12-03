"""Handwriting must leave persistent ink and keep its pen out of captions."""

from importlib.util import find_spec
from pathlib import Path
import unittest
from unittest.mock import patch

AVAILABLE = all(find_spec(name) is not None for name in ("cv2", "numpy", "PIL"))
if AVAILABLE:
    import numpy as np
    from PIL import Image

    from video.pipeline import handdraw_overlay as overlay
    from video.pipeline.chat_pilot import compose


@unittest.skipUnless(AVAILABLE, "Optional video rendering dependencies are not installed")
class HanddrawPaths(unittest.TestCase):
    def test_disconnected_strokes_do_not_gain_pen_lift_lines(self):
        paths = [[(0, 0), (10, 0)], [(100, 50), (100, 60)]]
        visible, tip = overlay.partial_paths(paths, .75)
        self.assertEqual(visible, [[(0, 0), (10, 0)], [(100, 50), (100, 55)]])
        self.assertEqual(tip, (100, 55))
        self.assertEqual(overlay.partial_paths(paths, 0), ([], None))
        self.assertEqual(overlay.partial_paths(paths, 2), (paths, (100, 60)))

    def test_pen_never_changes_caption_pixels(self):
        if not overlay.PEN.exists():
            self.skipTest("Branded pen asset unavailable")
        for angle in (0, 90, -90):
            with self.subTest(angle=angle):
                image = Image.new("RGB", (1920, 1080), overlay.PAPER)
                before = np.asarray(image).copy()
                overlay.stamp_pen(image, (900, 830), angle)
                after = np.asarray(image)
                self.assertGreater(np.count_nonzero(after[:885] != before[:885]), 100)
                np.testing.assert_array_equal(after[885:], before[885:])

    def test_pen_avoids_headline_while_tracing_top_edges(self):
        if not overlay.PEN.exists():
            self.skipTest("Branded pen asset unavailable")
        for point in ((180, 300), (900, 330), (1765, 300)):
            with self.subTest(point=point):
                image = Image.new("RGB", (1920, 1080), overlay.PAPER)
                before = np.asarray(image).copy()
                overlay.stamp_pen(image, point, 90)
                after = np.asarray(image)
                np.testing.assert_array_equal(after[:280], before[:280])
                np.testing.assert_array_equal(after[885:], before[885:])
                x, y = point
                self.assertTrue(np.any(after[y-10:y+10, x-10:x+10] !=
                                       before[y-10:y+10, x-10:x+10]))


@unittest.skipUnless(AVAILABLE and Path("C:/Windows/Fonts/simkai.ttf").is_file(),
                     "The pilot uses a local Windows KaiTi font")
class HanddrawWriting(unittest.TestCase):
    def test_glyph_ink_accumulates_and_finishes_at_full_mask(self):
        for char in "停止退出异步生成器取消信号容量上限≠":
            with self.subTest(char=char):
                previous = np.asarray(overlay.glyph_frame(char, 43, 0)[0])
                self.assertFalse(previous.any())
                for step in range(1, 41):
                    current = np.asarray(overlay.glyph_frame(char, 43, step)[0])
                    self.assertTrue(np.all(current >= previous), f"Ink disappeared at {step}")
                    previous = current
                np.testing.assert_array_equal(previous, np.asarray(overlay.glyph(char, 43)[0]))

    def test_pen_remains_at_character_boundary(self):
        image = Image.new("RGB", (600, 150), overlay.PAPER)
        point = overlay.write_text(image, "停止", (40, 40), 43, overlay.INK, .5)
        self.assertIsNotNone(point)
        self.assertTrue(40 <= point[0] < 83)

    def test_handdraw_variant_changes_scene_but_preserves_subtitles(self):
        scene = {"id": 2, "title": "事件", "anchors": {
            "请求读文件": 1, "异步生成器": 6, "它运行到 yield": 10,
            "更新界面": 15, "再要下一个": 20},
            "cues": [{"start": 0, "end": 30, "text": "先交出一个事件。"}]}
        with patch.object(overlay, "apply_handdraw", wraps=overlay.apply_handdraw) as effect:
            plain = np.asarray(compose(scene, 11))
            effect.assert_not_called()
            written = np.asarray(compose({**scene, "handdrawn": True}, 11))
            effect.assert_called_once()
        self.assertGreater(np.count_nonzero(written[:885] != plain[:885]), 100)
        np.testing.assert_array_equal(written[885:], plain[885:])


if __name__ == "__main__":
    unittest.main()
