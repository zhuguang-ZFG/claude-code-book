"""Contract lesson evidence, narrative anchors, hidden answers and audio behavior."""

from copy import deepcopy
from importlib.util import find_spec
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
LESSON = ROOT / "video/series/lessons/vol01-03a"
AVAILABLE = all(find_spec(name) is not None for name in ("cv2", "numpy", "PIL"))
if AVAILABLE:
    import numpy as np
    from video.pipeline.contract_lesson import compose as plain
    from video.pipeline.contract_fx import compose, focus_events, FOCUS, ZOOMS
    from video.pipeline.contract_audio import effect_segment
    from video.pipeline.contract_package import package
    from video.pipeline.intro_lesson import moment


def execution():
    return json.loads(subprocess.check_output([sys.executable, "-X", "utf8", str(LESSON / "exercise.py"), "--json"]))


def synthetic(number):
    spec = json.loads((LESSON / "storyboard.json").read_text(encoding="utf-8"))["scenes"][number - 1]
    return {"id": number, "title": "工具契约", "story": spec, "beats": [
        {"key": b[1], "label": b[2], "start": 3 + i * 5} for i, b in enumerate(spec["beats"])],
        "writing_start": 40, "duration": 46, "frames": 1650, "start_frame": (number - 1) * 1650,
        "episode_total": 14, "reaction_beats": [(0, "咱们一起看", "look")],
        "cues": [{"start": 0, "end": 46, "text": "逐项检查调用单。"}]}


class ContractEvidence(unittest.TestCase):
    def test_twelve_executable_contracts(self):
        result = subprocess.run([sys.executable, "-X", "utf8", str(LESSON / "exercise.py"), "--test"], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Ran 12 tests", result.stderr)
        self.assertTrue(result.stderr.rstrip().endswith("OK"))

    def test_case_command_returns_only_selected_evidence(self):
        expected = execution()
        for key in "ABCD":
            row = json.loads(subprocess.check_output([sys.executable, "-X", "utf8", str(LESSON / "exercise.py"), "--case", key]))
            self.assertEqual(row, expected["cases"][key])
            self.assertNotIn("answers", row)

    def test_all_storyboard_anchors_are_unique_ordered_and_present(self):
        spec = json.loads((LESSON / "storyboard.json").read_text(encoding="utf-8"))
        speech = (LESSON / "script.md").read_text(encoding="utf-8")
        sections = speech.split("\n## ")[1:]
        self.assertEqual(len(sections), 14)
        for scene, section in zip(spec["scenes"], sections, strict=True):
            body = section.split("\n", 1)[1]
            anchors = [body.index(b[0]) for b in scene["beats"]]
            self.assertEqual(anchors, sorted(set(anchors)), scene["id"])
            self.assertEqual(len({b[1] for b in scene["beats"]}), len(scene["beats"]))
            self.assertIn(scene["writing"], body)


@unittest.skipUnless(AVAILABLE and Path("C:/Windows/Fonts/simkai.ttf").is_file(), "Local video environment required")
class ContractFrames(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.evidence = execution()
        cls.evidence["test_run"] = {"count": 12, "passed": True}

    def test_all_layouts_render_and_effects_keep_handwriting_subtitles(self):
        for number in range(1, 15):
            scene = synthetic(number)
            for t in (1, 18, 42, 49):
                baseline = np.asarray(plain(scene, t, self.evidence))
                actual = np.asarray(compose(scene, t, self.evidence))
                self.assertEqual(actual.shape, (1080, 1920, 3))
                np.testing.assert_array_equal(baseline[810:985], actual[810:985])

    def test_effect_focus_waits_for_explanation(self):
        for number, events in FOCUS.items():
            scene = synthetic(number)
            for key, _ in events:
                self.assertNotIn(key, [x[0] for x in focus_events(scene, moment(scene, key) - .01)])
                self.assertIn(key, [x[0] for x in focus_events(scene, moment(scene, key) + .3)])

    def test_zoom_has_no_history_dependent_animation_state(self):
        for number, (key, _) in ZOOMS.items():
            scene = synthetic(number)
            t = moment(scene, key) + 1
            expected = np.asarray(compose(scene, t, self.evidence))
            compose(scene, 0, self.evidence)
            np.testing.assert_array_equal(expected, np.asarray(compose(scene, t, self.evidence)))
            self.assertGreater(np.abs(expected.astype(float) - np.asarray(plain(scene, t, self.evidence))).sum(), 1000)

    def test_prediction_and_exercise_do_not_leak_answers(self):
        changed = deepcopy(self.evidence)
        for row in changed["answers"]:
            row.update(stage="wrong", inventory=999, executions=999, label="wrong")
        for number in (5, 12):
            scene = synthetic(number)
            for t in (18, 49):
                np.testing.assert_array_equal(np.asarray(compose(scene, t, self.evidence)), np.asarray(compose(scene, t, changed)))

    def test_answers_change_only_after_their_narrated_reveal(self):
        changed = deepcopy(self.evidence)
        changed["answers"][3]["inventory"] = 999
        scene = synthetic(13)
        before, after = moment(scene, "D") - .1, moment(scene, "D") + .1
        np.testing.assert_array_equal(np.asarray(plain(scene, before, self.evidence)), np.asarray(plain(scene, before, changed)))
        self.assertFalse(np.array_equal(np.asarray(plain(scene, after, self.evidence)), np.asarray(plain(scene, after, changed))))

    def test_archive_runs_without_site_packages_or_repository(self):
        scenes = [synthetic(i) for i in range(1, 15)]
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            package(output, {"scenes": scenes, "fps": 30, "evidence": self.evidence})
            extracted = output / "exercise"
            with zipfile.ZipFile(output / "exercise.zip") as archive:
                archive.extractall(extracted)
            data = json.loads(subprocess.check_output([sys.executable, "-I", "-S", "-X", "utf8", str(extracted / "exercise.py"), "--json"], cwd=extracted))
            self.assertEqual(data, {k: v for k, v in self.evidence.items() if k != "test_run"})
            self.assertIn("<details>", (output / "index.html").read_text(encoding="utf-8"))


@unittest.skipUnless(AVAILABLE, "NumPy required")
class ContractAudio(unittest.TestCase):
    def test_fault_tone_occurs_only_at_selected_cue(self):
        scene = {"story": {"sound_events": ["deny"]}, "beats": [{"key": "deny", "start": 2}]}
        signal = effect_segment(scene, 4000, 1000)
        self.assertEqual(float(np.max(np.abs(signal[700:1900]))), 0)
        self.assertGreater(float(np.max(np.abs(signal[2050:2300]))), .001)
        self.assertLess(float(np.max(np.abs(signal))), .02)
        np.testing.assert_array_equal(signal, effect_segment(scene, 4000, 1000))


if __name__ == "__main__":
    unittest.main()
