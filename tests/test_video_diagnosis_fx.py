"""Effects must preserve learning evidence; music must remain deterministic and ducked."""

from importlib.util import find_spec
from pathlib import Path
import unittest

AVAILABLE = all(find_spec(name) is not None for name in ("cv2", "numpy", "PIL"))
if AVAILABLE:
    import numpy as np
    from test_video_diagnosis_lesson import execution, synthetic
    from video.pipeline.diagnosis_lesson import compose as plain
    from video.pipeline.diagnosis_fx import compose, focus_events, FOCUS, ZOOMS
    from video.pipeline.intro_lesson import moment
    from video.pipeline.lesson_soundtrack import score_segment, duck_envelope, effect_segment


@unittest.skipUnless(AVAILABLE and Path("C:/Windows/Fonts/simkai.ttf").is_file(), "Local video environment required")
class DiagnosisEffects(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.evidence = execution()

    def test_effects_preserve_handwriting_and_subtitle_region(self):
        for number in range(1, 15):
            scene = synthetic(number)
            for t in (.3, scene["writing_start"] + 1):
                base = np.asarray(plain(scene, t, self.evidence))
                frame = np.asarray(compose(scene, t, self.evidence))
                np.testing.assert_array_equal(base[810:985], frame[810:985])

    def test_focus_never_precedes_the_explained_event(self):
        for number, events in FOCUS.items():
            scene = synthetic(number)
            for key, _ in events:
                self.assertNotIn(key, [item[0] for item in focus_events(scene, moment(scene, key) - .01)])
                self.assertIn(key, [item[0] for item in focus_events(scene, moment(scene, key) + .3)])

    def test_zoom_is_deterministic_and_changes_only_visuals(self):
        for number, (key, _) in ZOOMS.items():
            scene = synthetic(number)
            for offset in (.1, 1, 2.8, 3.6):
                t = moment(scene, key) + offset
                a = np.asarray(compose(scene, t, self.evidence))
                compose(scene, 0, self.evidence)
                np.testing.assert_array_equal(a, np.asarray(compose(scene, t, self.evidence)))
                self.assertGreater(np.abs(a.astype(float) - np.asarray(plain(scene, t, self.evidence))).sum(), 1000)

    def test_effects_do_not_reveal_exercise_answers(self):
        scene = synthetic(12)
        changed = {**self.evidence, "answers": [{**r, "inventory": 999, "label": "wrong"} for r in self.evidence["answers"]]}
        t = scene["duration"] + 3
        np.testing.assert_array_equal(np.asarray(compose(scene, t, changed)), np.asarray(compose(scene, t, self.evidence)))


@unittest.skipUnless(AVAILABLE, "NumPy required")
class LessonMusic(unittest.TestCase):
    def test_absolute_time_score_has_no_chunk_boundary_change(self):
        rate = 8000
        full = score_segment(10, rate * 12, rate)
        parts = np.concatenate([score_segment(10, rate * 5, rate), score_segment(15, rate * 7, rate)])
        np.testing.assert_allclose(full, parts, atol=1e-6)
        self.assertGreater(float(np.sqrt(np.mean(full ** 2))), .005)
        self.assertLess(float(np.max(np.abs(full))), .2)

    def test_duck_envelope_is_quieter_under_narration(self):
        scene = {"cues": [{"start": 1, "end": 4}]}
        gain = duck_envelope(scene, 6000, 1000)
        self.assertAlmostEqual(float(gain[2000]), .32, places=4)
        self.assertAlmostEqual(float(gain[5500]), 1., places=4)
        self.assertLess(float(np.max(np.abs(np.diff(gain)))), .01)

    def test_sound_effects_are_sparse_repeatable_and_bounded(self):
        scene = {"id": 8, "beats": [{"key": "lost", "start": 2}]}
        a = effect_segment(scene, 5000, 1000)
        np.testing.assert_array_equal(a, effect_segment(scene, 5000, 1000))
        self.assertLess(float(np.max(np.abs(a))), .02)
        self.assertEqual(float(np.max(np.abs(a[600:1900]))), 0.)


if __name__ == "__main__":
    unittest.main()
