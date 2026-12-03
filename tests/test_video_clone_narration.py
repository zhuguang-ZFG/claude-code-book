"""Local cloning input and PCM checks, without loading model weights."""

from importlib.util import find_spec
import unittest

from video.pipeline.clone_narration import split_sentences


class CloneSentences(unittest.TestCase):
    def test_keeps_decimal_and_english_tool_names_intact(self):
        self.assertEqual(split_sentences("数量 2.0 可以吗？\n调用 reserve_books。"),
                         ["数量 2.0 可以吗？", "调用 reserve_books。"])

    def test_rejects_empty_or_unbounded_generation(self):
        for value in (" \n ", "字" * 181):
            with self.subTest(value=value[:10]), self.assertRaises(ValueError):
                split_sentences(value)


@unittest.skipUnless(find_spec("numpy"), "NumPy required")
class CloneAudio(unittest.TestCase):
    def test_rejects_silence_nonfinite_and_stereo(self):
        import numpy as np
        from video.pipeline.clone_narration import checked_audio
        for value in ([], [0., 0.], [np.nan, .1], [np.inf], [[.2], [.1]]):
            with self.subTest(value=value), self.assertRaises(ValueError):
                checked_audio(value)

    def test_prevents_integer_overflow_and_preserves_polarity(self):
        from video.pipeline.clone_narration import checked_audio
        pcm, metrics = checked_audio([1.5, -.75])
        self.assertLessEqual(int(pcm.max()), 31129)
        self.assertGreater(int(pcm[0]), 0)
        self.assertLess(int(pcm[1]), 0)
        self.assertAlmostEqual(float(pcm[0]) / float(pcm[1]), -2., places=3)
        self.assertAlmostEqual(metrics["pcm_gain"], .95 / 1.5)


if __name__ == "__main__":
    unittest.main()
