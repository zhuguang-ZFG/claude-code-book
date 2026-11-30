"""CI tiering is a contract: triggers, jobs and release wiring are pinned.

Comments and line numbers churn; job keys, guards and step commands do not.
These tests read the workflow YAML instead of grepping raw lines so that
formatting changes cannot silently move a job back onto every pull request.
"""
from __future__ import annotations

import re
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"


def load(name: str) -> dict:
    return yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))


def triggers(workflow: dict) -> dict:
    # PyYAML resolves the unquoted ``on`` key to True under YAML 1.1 rules.
    return workflow.get("on") or workflow.get(True) or {}


def run_commands(job: dict) -> str:
    return "\n".join(step["run"] for step in job.get("steps", []) if "run" in step)


def upload_steps(workflow: dict):
    for job_name, job in workflow["jobs"].items():
        for step in job.get("steps", []):
            if str(step.get("uses", "")).startswith("actions/upload-artifact"):
                yield job_name, step


class BookWorkflow(unittest.TestCase):
    def test_the_legacy_check_book_workflow_stays_gone(self):
        self.assertFalse((WORKFLOWS / "check-book.yml").exists())

    def test_book_ci_declares_fast_full_omp_bootstrap(self):
        jobs = load("book.yml")["jobs"]
        self.assertLessEqual({"fast", "full", "omp", "bootstrap"}, set(jobs))
        self.assertEqual(jobs["fast"]["name"], "Fast")
        self.assertEqual(jobs["full"]["name"], "Full")
        self.assertEqual(jobs["omp"]["name"], "Omp")
        self.assertTrue(jobs["bootstrap"]["name"].startswith("Bootstrap"))
        self.assertEqual(jobs["full"].get("needs"), "fast")

    def test_fast_job_has_time_for_slow_dependency_installation(self):
        timeout = load("book.yml")["jobs"]["fast"]["timeout-minutes"]
        self.assertGreaterEqual(timeout, 45)

    def test_pull_requests_skip_the_rendered_pdf_but_validate_the_epub(self):
        workflow = load("book.yml")
        trigger = triggers(workflow)
        self.assertTrue(trigger["pull_request"]["paths"])
        self.assertIn("workflow_dispatch", trigger)
        self.assertIn("main", trigger["push"]["branches"])

        jobs = workflow["jobs"]
        self.assertNotIn("if", jobs["fast"])
        for name in ("full", "omp", "bootstrap"):
            guard = jobs[name].get("if")
            self.assertIsInstance(guard, str, name)
            self.assertIn("github.event_name", guard, name)
            self.assertIn("pull_request", guard, name)
            self.assertNotIn("== 'pull_request'", guard, name)

        # The collected job runs on every event so EPUBCheck gates pull
        # requests; only the expensive PDF keeps a non-PR guard.
        collected = jobs["collected"]
        self.assertNotIn("if", collected)

        def guarded(needle: str) -> str | None:
            matches = [step for step in collected["steps"]
                       if needle in str(step.get("run", ""))]
            self.assertEqual(len(matches), 1, needle)
            return matches[0].get("if")

        self.assertEqual(
            guarded("--product collected --lang zh --pdf --epub"),
            "github.event_name != 'pull_request'")
        self.assertEqual(
            guarded("--product collected --lang zh --epub"),
            "github.event_name == 'pull_request'")

    def test_epubcheck_install_and_validation_agree_on_the_jar_path(self):
        """The release zip unpacks to ``epubcheck-5.4.0/``, not to the root.

        A jar path that does not match the extraction layout fails the
        install step before EPUBCheck ever runs, so both steps must name the
        same versioned path."""
        action = yaml.safe_load(
            (ROOT / ".github" / "actions" / "epubcheck" / "action.yml")
            .read_text(encoding="utf-8"))
        runs = [str(step.get("run", "")) for step in action["runs"]["steps"]]
        install = next(command for command in runs if "sha256sum --check" in command)
        validate = next(command for command in runs if "scripts/check_epub.py" in command)
        self.assertIn("epubcheck/releases/download/v5.4.0/", install)
        tested = re.search(r"test -s (\S*epubcheck\.jar)", install)
        used = re.search(r"--epubcheck-jar (\S*epubcheck\.jar)", validate)
        self.assertIsNotNone(tested, install)
        self.assertIsNotNone(used, validate)
        self.assertEqual(tested.group(1), used.group(1))
        self.assertTrue(
            tested.group(1).startswith(".scratch/epubcheck/epubcheck-5.4.0/"),
            tested.group(1))

    def test_every_offline_edition_uses_the_shared_epubcheck_action(self):
        jobs = load("book.yml")["jobs"]
        expected_epubs = {
            "pi": "yuyu-book/dist/yuyu-pi-zh.epub",
            "agent-volumes": "yuyu-book/dist/yuyu-${{ matrix.product }}-zh.epub",
            "collected": "yuyu-book/dist/yuyu-collected-zh.epub",
        }
        for job_name, epub_path in expected_epubs.items():
            with self.subTest(job=job_name):
                checks = [step for step in jobs[job_name]["steps"]
                          if step.get("uses") == "./.github/actions/epubcheck"]
                self.assertEqual(len(checks), 1, job_name)
                self.assertEqual(checks[0].get("with", {}).get("epub"), epub_path)

    def test_collected_ships_pdf_and_epub_off_pull_requests(self):
        job = load("book.yml")["jobs"]["collected"]
        self.assertEqual(job["name"], "Collected edition")
        self.assertGreaterEqual(job["timeout-minutes"], 120)
        commands = run_commands(job)
        self.assertIn(
            "build --product collected --lang zh --pdf --epub", commands)
        self.assertIn("yuyu-collected-zh.pdf", commands)
        self.assertIn("yuyu-collected-zh.epub", commands)

    def test_each_tier_runs_its_bookctl_layer(self):
        jobs = load("book.yml")["jobs"]
        self.assertIn("bookctl.py check --fast", run_commands(jobs["fast"]))
        self.assertIn("bookctl.py check --full", run_commands(jobs["full"]))
        self.assertIn("build --product omp", run_commands(jobs["omp"]))
        self.assertIn("bookctl.py doctor", run_commands(jobs["bootstrap"]))
        self.assertIn("build --check", run_commands(jobs["bootstrap"]))

    def test_full_retains_measurements_and_artifacts_after_validation_failure(self):
        steps = load("book.yml")["jobs"]["full"]["steps"]
        measure = next(s for s in steps if "check_artifact_claims.py" in s.get("run", ""))
        self.assertIn("!cancelled()", measure["if"])
        self.assertIn("--report-dir .scratch/artifact-claims", measure["run"])
        self.assertIn('--summary "$GITHUB_STEP_SUMMARY"', measure["run"])
        self.assertNotIn("continue-on-error", measure)
        self.assertNotIn("--update-readme", measure["run"])
        for name, path in (("artifact-claims", ".scratch/artifact-claims/*"),
                           ("product-visual-layout", ".scratch/visual-check/*"),
                           ("yuyu-book-dist", "yuyu-book/dist/*")):
            step = next(s for s in steps if s.get("with", {}).get("name") == name)
            self.assertIn("!cancelled()", step["if"])
            self.assertIn(f"hashFiles('{path}') != ''", step["if"])
            self.assertNotIn("success()", step["if"])

    def test_every_upload_step_fails_when_artifacts_are_missing(self):
        for name in ("book.yml", "release.yml"):
            uploads = list(upload_steps(load(name)))
            self.assertTrue(uploads, name)
            for job_name, step in uploads:
                self.assertEqual(
                    step.get("with", {}).get("if-no-files-found"), "error",
                    f"{name}:{job_name}:{step.get('name', step.get('uses'))}")


class ReleaseWorkflow(unittest.TestCase):
    def test_release_is_tag_or_manual_only(self):
        trigger = triggers(load("release.yml"))
        self.assertEqual(trigger["push"]["tags"], ["v*"])
        version = trigger["workflow_dispatch"]["inputs"]["version"]
        self.assertTrue(version["required"])

    def test_release_uses_the_shared_setup_and_release_script(self):
        job = load("release.yml")["jobs"]["release"]
        uses = [step.get("uses") for step in job["steps"] if "uses" in step]
        self.assertIn("./.github/actions/book-setup", uses)
        commands = run_commands(job)
        self.assertIn("scripts/release.py", commands)
        self.assertIn("--version", commands)
        self.assertIn("--epub", commands)
        self.assertIn("bookctl.py check --full", commands)

    def test_release_verifies_checksums_before_upload(self):
        job = load("release.yml")["jobs"]["release"]
        commands = [step.get("run", "") for step in job["steps"]]
        self.assertTrue(any("sha256sum --check SHA256SUMS" in command
                            for command in commands))

    def test_release_body_is_published_from_markdown_notes(self):
        job = load("release.yml")["jobs"]["release"]
        publish = [step["run"] for step in job["steps"]
                   if "gh release create" in step.get("run", "")]
        self.assertEqual(len(publish), 1)
        command = publish[0]
        self.assertIn('--notes-file "$RELEASE_DESTINATION/release-notes.md"',
                      command)
        self.assertNotIn('--notes-file "$RELEASE_DESTINATION/release-notes.json"',
                         command)
        self.assertIn('"$RELEASE_DESTINATION"/*.md', command)
        self.assertIn('"$RELEASE_DESTINATION"/*.json', command)

    def test_shared_setup_action_is_a_composite_with_both_toolchains(self):
        action = yaml.safe_load(
            (ROOT / ".github/actions/book-setup/action.yml")
            .read_text(encoding="utf-8"))
        self.assertEqual(action["runs"]["using"], "composite")
        uses = [step.get("uses") for step in action["runs"]["steps"]
                if "uses" in step]
        self.assertTrue(any(str(use).startswith("actions/setup-node") for use in uses))
        self.assertTrue(any(str(use).startswith("actions/setup-python") for use in uses))


if __name__ == "__main__":
    unittest.main()
