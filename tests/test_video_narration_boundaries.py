"""Provider timing must refer to the actual narrated text."""

from io import BytesIO
import json
import unittest

from video.pipeline.synthesize_narration import caption_cues, fish_audio_events


def word(text, start, duration=.3):
    return {"type": "WordBoundary", "text": text,
            "offset": round(start * 1e7), "duration": round(duration * 1e7)}


class NarrationBoundaries(unittest.TestCase):
    def test_fish_audio_replaces_snapshots_and_applies_chunk_offsets(self):
        messages = [
            {"chunk_seq": 0, "chunk_audio_offset_sec": 0, "audio_base64": "YQ==",
             "alignment": {"segments": [{"text": "Hi", "start": .1, "end": .2}]}},
            {"chunk_seq": 0, "chunk_audio_offset_sec": 0, "audio_base64": "Yg==",
             "alignment": {"segments": [{"text": "Hi", "start": .1, "end": .4}]}},
            {"chunk_seq": 1, "chunk_audio_offset_sec": 1.5, "audio_base64": "Yw==",
             "alignment": {"segments": [{"text": "again", "start": .2, "end": .6}]}},
            {"chunk_seq": 1, "chunk_audio_offset_sec": 1.5, "audio_base64": "ZA==",
             "alignment": None},
        ]
        response = BytesIO("".join(f"data: {json.dumps(item)}\r\n\r\n"
                                   for item in messages).encode())
        audio = BytesIO()
        events = fish_audio_events(response, audio)
        self.assertEqual(audio.getvalue(), b"abcd")
        self.assertEqual(events, [word("Hi", .1), word("again", 1.7, .4)])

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
