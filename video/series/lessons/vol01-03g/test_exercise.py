import tempfile
import unittest
from pathlib import Path

from exercise import SearchLab, run_case, walkthrough


class SearchLabTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.lab = SearchLab(self.root)

    def tearDown(self):
        self.temporary.cleanup()

    def test_glob_returns_sorted_relative_paths_and_applies_ignore_and_limit(self):
        for name in ("config/z.yaml", "config/a.yaml", "archive/old.yaml"):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("ok\n", encoding="utf-8")
        self.assertEqual(self.lab.glob("**/*.yaml", ignore=("archive/*",)), ["config/a.yaml", "config/z.yaml"])
        self.assertEqual(self.lab.glob("config/*.yaml", limit=1), ["config/a.yaml"])

    def test_grep_reports_path_line_and_content(self):
        path = self.root / "config/gateway.yaml"
        path.parent.mkdir(parents=True)
        path.write_text("service: gateway\nretry_limit: 3\n", encoding="utf-8")
        paths = self.lab.glob("**/*.yaml")
        result = self.lab.grep(r"^retry_limit:\s*3$", paths)
        self.assertEqual(result["matches"], [{"path": "config/gateway.yaml", "line": 2,
                                                "text": "retry_limit: 3"}])

    def test_grep_output_modes_return_files_content_and_count(self):
        path = self.root / "a.yaml"
        path.write_text("retry_limit: 3\nretry_limit: 3\n", encoding="utf-8")
        for mode, expected in (("files", ["a.yaml"]), ("count", 2)):
            with self.subTest(mode=mode):
                self.assertEqual(self.lab.grep("retry_limit", ["a.yaml"], output=mode)["output"], expected)
        self.assertEqual(len(self.lab.grep("retry_limit", ["a.yaml"])["output"]), 2)

    def test_case_fixtures_distinguish_path_matches_from_content_matches(self):
        results = {case: run_case(case)["result"]["status"] for case in "ABCD"}
        self.assertEqual(results, {"A": "ambiguous", "B": "ambiguous", "C": "no_files", "D": "no_content"})
        self.assertEqual(run_case("C")["grep"]["searched"], [])
        self.assertEqual(len(run_case("D")["grep"]["searched"]), 3)

    def test_walkthrough_matches_two_services_but_only_one_gateway_path(self):
        demo = walkthrough()
        self.assertEqual(len(demo["paths"]), 3)
        self.assertEqual([row["path"] for row in demo["matches"]],
                         ["config/gateway.yaml", "config/upload.yaml"])
        self.assertEqual(demo["gateway_lines"][0], "service: gateway")

    def test_grep_filters_without_confusing_excluded_files_with_scanned_files(self):
        for name in ("notes.txt", "active.yaml"):
            (self.root / name).write_text("retry_limit: 3\n", encoding="utf-8")
        result = self.lab.grep("retry_limit", self.lab.glob("*"), include="*.yaml")
        self.assertEqual(result["searched"], ["active.yaml"])
        self.assertEqual([row["path"] for row in result["matches"]], ["active.yaml"])

    def test_paths_cannot_escape_lab_root(self):
        with self.assertRaises(ValueError):
            self.lab.glob("../*.yaml")
        with self.assertRaises(ValueError):
            self.lab.grep("x", ["../outside.yaml"])


if __name__ == "__main__":
    unittest.main()
