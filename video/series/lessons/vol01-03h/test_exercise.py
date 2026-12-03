import tempfile
import unittest
from pathlib import Path

from exercise import GATEWAY, FILES, record, review, seed, ticket, use_tool, walkthrough


class TestHandoff(unittest.TestCase):
    def test_matching_evidence(self):
        sample = record("A")
        self.assertEqual(sample["reply"], {"path": GATEWAY, "line": 2, "quote": "retry_limit: 3"})
        self.assertEqual(sample["result"]["status"], "accepted")

    def test_missing_scope_is_a_question(self):
        sample = record("B")
        self.assertEqual(set(sample["reply"]), {"question"})
        self.assertEqual(sample["result"]["status"], "clarify")

    def test_matching_number_in_wrong_service(self):
        sample = record("C")
        self.assertEqual(sample["reply"]["quote"], record("A")["reply"]["quote"])
        self.assertEqual(sample["result"]["status"], "wrong_service")
        self.assertIn("service: upload", sample["result"]["after"])

    def test_file_changes_after_return(self):
        sample = record("D")
        self.assertIn("retry_limit: 3", sample["result"]["before"])
        self.assertIn("retry_limit: 5", sample["result"]["after"])
        self.assertEqual(sample["result"]["status"], "reread")

    def test_scope_excludes_archive(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            seed(root)
            reply = {"path": "archive/gateway.yaml", "line": 2, "quote": "retry_limit: 1"}
            self.assertEqual(review(root, ticket(), reply)["status"], "wrong_scope")
            with self.assertRaises(ValueError):
                use_tool(root, ticket(), "read", reply["path"])

    def test_wrong_line_and_wrong_key(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            seed(root)
            for line, quote in ((0, "timeout: 30"), (3, "timeout: 30"), (88, "retry_limit: 3")):
                with self.subTest(line=line):
                    reply = {"path": GATEWAY, "line": line, "quote": quote}
                    self.assertEqual(review(root, ticket(), reply)["status"], "reread")

    def test_write_does_not_change_the_project(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            seed(root)
            with self.assertRaises(PermissionError):
                use_tool(root, ticket(), "write", GATEWAY)
            self.assertEqual((root / GATEWAY).read_text(encoding="utf-8"), FILES[GATEWAY])

    def test_walkthrough_uses_active_directory(self):
        data = walkthrough()
        self.assertEqual(data["candidates"], [GATEWAY, "config/upload.yaml"])
        self.assertEqual(data["gateway_lines"][1], data["reply"]["quote"])
        self.assertIn("write", data["blocked"])
