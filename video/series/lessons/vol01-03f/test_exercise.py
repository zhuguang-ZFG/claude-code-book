import tempfile
import unittest
from pathlib import Path

from exercise import FileToolLab, run_case


class FileToolLabTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.lab = FileToolLab(self.root)

    def tearDown(self):
        self.temporary.cleanup()

    def test_read_returns_content_and_records_its_digest(self):
        (self.root / "settings.conf").write_text("mode = safe\n", encoding="utf-8")
        result = self.lab.read("settings.conf")
        self.assertEqual(result["content"], "mode = safe\n")
        self.assertEqual(self.lab.read_records["settings.conf"], result["sha256"])

    def test_edit_replaces_one_exact_match(self):
        (self.root / "settings.conf").write_text("timeout = 30\n", encoding="utf-8")
        result = self.lab.edit("settings.conf", "timeout = 30", "timeout = 60")
        self.assertEqual(result["status"], "replaced")
        self.assertEqual((self.root / "settings.conf").read_text(encoding="utf-8"), "timeout = 60\n")

    def test_edit_refuses_ambiguous_matches_without_changing_file(self):
        original = "api_timeout = 30\nupload_timeout = 30\n"
        (self.root / "settings.conf").write_text(original, encoding="utf-8")
        result = self.lab.edit("settings.conf", "= 30", "= 60")
        self.assertEqual((result["status"], result["matches"]), ("ambiguous", 2))
        self.assertEqual((self.root / "settings.conf").read_text(encoding="utf-8"), original)

    def test_edit_does_not_guess_when_old_content_is_gone(self):
        current = "timeout = 45\n"
        (self.root / "settings.conf").write_text(current, encoding="utf-8")
        result = self.lab.edit("settings.conf", "timeout = 30", "timeout = 60")
        self.assertEqual(result["status"], "not_found")
        self.assertEqual((self.root / "settings.conf").read_text(encoding="utf-8"), current)

    def test_write_creates_a_file_and_replaces_the_whole_existing_file(self):
        created = self.lab.write("new.conf", "mode = review\n")
        self.assertEqual(created["status"], "created")
        (self.root / "old.conf").write_text("old line\n", encoding="utf-8")
        replaced = self.lab.write("old.conf", "new complete file\n")
        self.assertEqual(replaced["status"], "whole_file_replaced")
        self.assertEqual(replaced["before"], "old line\n")
        self.assertEqual((self.root / "old.conf").read_text(encoding="utf-8"), "new complete file\n")

    def test_path_escape_and_empty_edit_are_rejected(self):
        with self.assertRaises(ValueError):
            self.lab.read("..\\outside.txt")
        (self.root / "settings.conf").write_text("mode = safe\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.lab.edit("settings.conf", "", "changed")

    def test_all_four_cases_show_the_intended_outcome(self):
        results = {case: run_case(case)["result"]["status"] for case in "ABCD"}
        self.assertEqual(results, {
            "A": "replaced", "B": "ambiguous", "C": "not_found", "D": "whole_file_replaced",
        })


if __name__ == "__main__":
    unittest.main()
