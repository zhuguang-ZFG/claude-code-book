"""The timeline witness must survive editor-added HTML attributes."""

from pathlib import Path
import tempfile
import unittest

from video.pipeline.model import VideoError
from video.pipeline.timeline import parse_index


class TimelineHtml(unittest.TestCase):
    def parse(self, markup):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "index.html"
            path.write_text(markup, encoding="utf-8")
            return parse_index(path)

    def test_editor_attributes_order_and_extra_classes_preserve_timeline(self):
        parsed = self.parse("""
            <div data-hf-id='editor-root' data-fps='30' data-height='1080'
                 data-width='1920' data-duration='12.5' id='root'>
              <div data-hf-id='second' data-duration='7.5' data-start='5'
                   data-composition-src='b.html' data-track-index='1'
                   class='selected clip' data-composition-id='b'></div>
              <div data-hf-id='first' class='clip' data-composition-id='a'
                   data-track-index='1' data-start='0' data-duration='5'
                   data-composition-src='a.html'></div>
              <div class='clip' data-track-index='9' data-start='0'
                   data-duration='12.5' data-composition-id='watermark'></div>
              <audio data-hf-id='voice' data-duration='12.5' src='voice.mp3'></audio>
            </div>
        """)
        self.assertEqual((parsed["width"], parsed["height"], parsed["fps"], parsed["duration_s"]),
                         (1920, 1080, 30, 12.5))
        self.assertEqual(parsed["scenes"], [
            {"id": "a", "source": "a.html", "start_s": 0.0, "duration_s": 5.0},
            {"id": "b", "source": "b.html", "start_s": 5.0, "duration_s": 7.5},
        ])
        self.assertEqual(parsed["audio"], {"path": "voice.mp3", "duration_s": 12.5})

    def test_commented_root_is_not_a_composition(self):
        with self.assertRaisesRegex(VideoError, "composition root"):
            self.parse('<!-- <div id="root" data-duration="1" data-width="1920" '
                       'data-height="1080" data-fps="30"> -->')

    def test_invalid_root_number_has_actionable_error(self):
        with self.assertRaisesRegex(VideoError, "composition root"):
            self.parse('<div id="root" data-duration="unknown" data-width="1920" '
                       'data-height="1080" data-fps="30"></div>')

    def test_invalid_clip_numbers_have_actionable_error(self):
        root = ('<div id="root" data-duration="12" data-width="1920" '
                'data-height="1080" data-fps="30">')
        for field, value in (("data-start", "unknown"),
                             ("data-duration", "nan"),
                             ("data-duration", "inf"),
                             ("data-duration", "-1")):
            with self.subTest(field=field, value=value):
                attributes = {"data-start": "0", "data-duration": "5"}
                attributes[field] = value
                clip_attributes = " ".join(
                    f'{name}="{number}"' for name, number in attributes.items())
                markup = (root + '<div class="clip" data-track-index="1" '
                          + clip_attributes + '></div></div>')
                with self.assertRaisesRegex(VideoError, "clip"):
                    self.parse(markup)
