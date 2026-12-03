"""Provider timing must refer to the actual narrated text."""

import unittest

from video.pipeline.synthesize_narration import caption_cues


def word(text, start, duration=.3):
    return {"type": "WordBoundary", "text": text,
            "offset": round(start * 1e7), "duration": round(duration * 1e7)}


class NarrationBoundaries(unittest.TestCase):
    def test_punctuation_restored_without_estimating_word_timing(self):
        cues = caption_cues("界面停了。工具呢？", [word("界面", .1), word("停了", .5),
                           word("工具", 1.2), word("呢", 1.6)], 2.2)
        self.assertEqual(cues, [{"text": "界面停了。", "start": .1, "end": .8},
                                {"text": "工具呢？", "start": 1.2, "end": 1.9}])

    def test_changed_narration_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "does not match"):
            caption_cues("工具还没停。", [word("工具停了", 0)], 1)

    def test_overlapping_or_out_of_audio_boundaries_are_rejected(self):
        for events in ([word("界面", .1), word("停了", .2)],
                       [word("界面", .1), word("停了", 5)]):
            with self.subTest(events=events), self.assertRaisesRegex(ValueError, "timestamps"):
                caption_cues("界面停了。", events, 2)

    def test_missing_boundaries_are_not_replaced_by_estimates(self):
        with self.assertRaisesRegex(ValueError, "does not match"):
            caption_cues("界面停了。", [], 2)
