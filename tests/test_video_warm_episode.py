"""The full episode must keep the approved opening and time every later scene."""

from importlib.util import find_spec
import json
from pathlib import Path
import unittest

from video.pipeline.voice import chunk_markdown

ROOT = Path(__file__).resolve().parents[1]
CHAPTER = ROOT / "video/chapters/ch02"
AVAILABLE = all(find_spec(name) is not None for name in ("cv2", "numpy", "PIL"))
if AVAILABLE:
    import numpy as np
    from video.pipeline.chat_pilot import anchor, compose
    from video.pipeline.warm_episode import attach, phase_at, specifications, TERMINALS


class WarmContent(unittest.TestCase):
    def test_approved_opening_is_unchanged_and_all_21_sections_exist(self):
        full = chunk_markdown((CHAPTER / "script-warm-full.md").read_text(encoding="utf-8"))
        pilot = chunk_markdown((CHAPTER / "script-warm-pilot.md").read_text(encoding="utf-8"))
        self.assertEqual(len(full), 21)
        self.assertEqual(full[:3], pilot)

    def test_every_story_anchor_occurs_once_in_spoken_order(self):
        sections = chunk_markdown((CHAPTER / "script-warm-full.md").read_text(encoding="utf-8"))
        specs = json.loads((CHAPTER / "warm-storyboard.json").read_text(encoding="utf-8"))["scenes"]
        self.assertEqual([s["id"] for s in specs], list(range(4, 22)))
        for spec in specs:
            with self.subTest(scene=spec["id"]):
                spoken = sections[spec["id"] - 1]
                positions = [spoken.index(beat[0]) for beat in spec["beats"]]
                self.assertEqual(positions, sorted(set(positions)))
                self.assertTrue(spec["writing"])

    def test_plain_edition_has_21_sections_and_ordered_story_anchors(self):
        sections = chunk_markdown((CHAPTER / "script-plain-full.md").read_text(encoding="utf-8"))
        specs = json.loads((CHAPTER / "plain-storyboard.json").read_text(encoding="utf-8"))["scenes"]
        self.assertEqual(len(sections), 21)
        self.assertEqual([s["id"] for s in specs], list(range(4, 22)))
        for spec in specs:
            with self.subTest(scene=spec["id"]):
                positions = [sections[spec["id"] - 1].index(beat[0]) for beat in spec["beats"]]
                self.assertEqual(positions, sorted(set(positions)))


def synthetic_scene(number, plain=False):
    """A real script with artificial timing for tests only, never an audio export."""
    script = "script-plain-full.md" if plain else "script-warm-full.md"
    speech = chunk_markdown((CHAPTER / script).read_text(encoding="utf-8"))[number - 1]
    events = [{"type": "WordBoundary", "text": char, "offset": int(i * .2 * 1e7),
               "duration": 1000000} for i, char in enumerate(speech) if char.isalnum()]
    scene = {"id": number, "title": "测试", "text": speech, "events": events,
             "duration": len(speech) * .2 + 1, "handdrawn": True, "lively": True,
             "episode_total": 21, "cues": [], "plain": plain}
    attach(scene, anchor)
    return scene


@unittest.skipUnless(AVAILABLE, "Optional video dependencies unavailable")
class WarmTimeline(unittest.TestCase):
    def test_each_scene_has_serial_pen_jobs_and_a_readable_final_hold(self):
        for number in specifications():
            scene = synthetic_scene(number)
            with self.subTest(scene=number):
                jobs = scene["drawing_jobs"]
                self.assertGreaterEqual(jobs[1]["start"], jobs[0]["start"] + jobs[0]["duration"])
                self.assertLessEqual(jobs[-1]["start"] + jobs[-1]["duration"], scene["duration"] - .5)
                self.assertEqual(phase_at(scene, -.001), -1)
                for i, beat in enumerate(scene["story"]["beats"]):
                    self.assertEqual(phase_at(scene, beat["start"]), i)

    def test_terminal_identifiers_match_the_book(self):
        source = (ROOT / "第一部分-基础篇/02-对话循环-Agent的心跳.md").read_text(encoding="utf-8")
        self.assertEqual(len(TERMINALS), 10)
        for key, _ in TERMINALS:
            self.assertIn(f"| `{key}` |", source)


@unittest.skipUnless(AVAILABLE and Path("C:/Windows/Fonts/simkai.ttf").is_file(),
                     "Video rendering uses local Windows fonts")
class WarmFrames(unittest.TestCase):
    def test_plain_diagrams_render_with_serial_handwriting(self):
        for number in range(4, 22):
            scene = synthetic_scene(number, plain=True)
            with self.subTest(scene=number):
                jobs = scene["drawing_jobs"]
                self.assertGreaterEqual(jobs[1]["start"], jobs[0]["start"] + jobs[0]["duration"])
                self.assertLessEqual(jobs[1]["start"] + jobs[1]["duration"], scene["duration"] - .5)
                for beat in scene["story"]["beats"]:
                    self.assertEqual(compose(scene, beat["start"] + .5).size, (1920, 1080))

    def test_all_layouts_render_and_random_seek_preserves_subtitles(self):
        for number in range(4, 22):
            scene = synthetic_scene(number)
            with self.subTest(scene=number):
                t = scene["drawing_jobs"][1]["start"] + 1
                scene["cues"] = [{"start": 0, "end": scene["duration"], "text": "咱们一起看。"}]
                expected = np.asarray(compose(scene, t)).copy()
                compose(scene, .5)
                np.testing.assert_array_equal(expected, np.asarray(compose(scene, t)))
                plain = np.asarray(compose({**scene, "cues": []}, t))
                self.assertTrue(np.any(expected[897:978] != plain[897:978]))
                np.testing.assert_array_equal(expected[:885], plain[:885])
                self.assertEqual(expected.shape, (1080, 1920, 3))


if __name__ == "__main__":
    unittest.main()
