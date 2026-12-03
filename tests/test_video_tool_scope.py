"""Check the 03B teaching evidence against the original book behavior."""

import importlib.util
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
LESSON = ROOT / "video/series/lessons/vol01-03b"


def load_exercise():
    spec = importlib.util.spec_from_file_location("scope_exercise", LESSON / "exercise.py")
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(LESSON))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.pop(0)
    return module


class ToolScopeEvidence(unittest.TestCase):
    def test_hidden_call_stops_before_permission_or_execution(self):
        row = load_exercise().scenario("hidden")
        self.assertEqual(row["offered"], ["stock"])
        self.assertEqual(row["result"]["code"], "not_offered")
        self.assertEqual(row["policy_calls"], [])
        self.assertEqual((row["executions"], row["inventory"]), (0, 5))

    def test_same_offered_tool_can_wait_deny_succeed_or_fail(self):
        exercise = load_exercise()
        expected = {"ask": (0, 5, "permission_required"),
                    "deny": (0, 5, "permission_denied"),
                    "allow": (1, 3, "ok"), "unavailable": (1, 5, "tool_error")}
        for name, value in expected.items():
            with self.subTest(name=name):
                row = exercise.scenario(name)
                self.assertEqual(row["offered"], ["reserve"])
                self.assertEqual((row["executions"], row["inventory"], row["result"].get("code", "ok")), value)

    def test_runs_are_independent_and_original_code_is_preserved(self):
        exercise = load_exercise()
        self.assertEqual(exercise.scenario("allow"), exercise.scenario("allow"))
        for filename in ("tool_roundtrip.py", "tool_visibility.py"):
            self.assertEqual((LESSON / filename).read_bytes(), (ROOT / "examples/harness" / filename).read_bytes())

    def test_storyboard_phrases_exist_in_order_and_end_with_writing(self):
        import json
        import re
        spec = json.loads((LESSON / "storyboard.json").read_text(encoding="utf-8"))
        script = (LESSON / "script.md").read_text(encoding="utf-8")
        sections = re.split(r"^## \d{2} .+$", script, flags=re.MULTILINE)[1:]
        self.assertEqual(len(sections), 14)
        for section, scene in zip(sections, spec["scenes"], strict=True):
            positions = [section.index(beat[0]) for beat in scene["beats"]]
            self.assertEqual(positions, sorted(set(positions)))
            self.assertGreater(section.index(scene["writing"]), positions[-1])

    def test_opening_draws_problem_before_first_narrated_tool_card(self):
        import json
        from video.pipeline.tool_scope_handdraw import program
        story = json.loads((LESSON / "storyboard.json").read_text(encoding="utf-8"))["scenes"][0]
        scene = {"id": 1, "beats": [{"key": beat[1], "start": 12 + 5 * i}
                                     for i, beat in enumerate(story["beats"])],
                 "writing_start": 35}
        jobs = program(scene, {"rows": {}})
        self.assertEqual(jobs[0]["key"], "opening")
        self.assertLess(jobs[0]["start"], 1)
        self.assertGreater(jobs[0]["ink_pixels"], 1000)

    def test_card_motion_waits_for_space_between_pen_jobs(self):
        from video.pipeline.tool_scope_fx import motion_slot
        scene = {"beats": [{"key": key, "start": t} for key, t in
                           [("allow", 0), ("execute", 4), ("move", 8), ("result", 11.72)]],
                 "writing_start": 30}
        ends = {"allow": 3.6, "execute": 7.6, "move": 11.6, "result": 15.32}
        start, length = motion_slot(scene, "move", ends.__getitem__)
        self.assertGreater(start, ends["result"])
        self.assertEqual(length, 2.4)
        self.assertLess(start + length, scene["writing_start"])


if __name__ == "__main__":
    unittest.main()
