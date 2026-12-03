"""Course preparation must trace every actual book chapter without inventing completion."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from video.pipeline import collection_curriculum as curriculum


class Curriculum(unittest.TestCase):
    def test_source_hash_is_independent_of_line_endings(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "chapter.md"
            line_feed = b"# Title\n## Section\n"
            hashes = []
            with patch.object(curriculum, "ROOT", root):
                for content in (line_feed, line_feed.replace(b"\n", b"\r\n")):
                    source.write_bytes(content)
                    hashes.append(curriculum.source_record("chapter.md")["sha256"])
            self.assertEqual(hashes[0], hashes[1])

    def test_manifest_hash_is_independent_of_line_endings(self):
        hashes = []
        for newline in ("\n", "\r\n"):
            with tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                book = root / "yuyu-book"
                book.mkdir()
                collected = {
                    "volumes": [{
                        "id": "volume-1",
                        "manifest": "manifest.json",
                        "title": {"zh": "Volume 1"},
                        "reading": {"zh": "Read"},
                    }],
                }
                manifest = {
                    "parts": [{
                        "title": {"zh": "Part 1"},
                        "units": [{"id": "chapter-1", "zh": "chapter.md"}],
                    }],
                }
                (book / "manifest-collected.json").write_bytes(
                    json.dumps(collected, indent=2).replace("\n", newline).encode("utf-8")
                )
                (book / "manifest.json").write_bytes(
                    json.dumps(manifest, indent=2).replace("\n", newline).encode("utf-8")
                )
                (root / "chapter.md").write_bytes(b"# Chapter\n## Section\n".replace(
                    b"\n", newline.encode("ascii")
                ))
                with patch.object(curriculum, "ROOT", root):
                    result, _ = curriculum.generate()
                hashes.append(result["volumes"][0]["manifest_sha256"])
        self.assertEqual(hashes[0], hashes[1])

    def test_fenced_examples_are_not_counted_as_lesson_sections(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            raw = ("# 课程\r\n## 真小节\r\n````python\r\n## 假小节\r\n```\r\n"
                   "````not-a-close\r\n## 仍在代码内\r\n````\r\n### 下一节\r\n"
                   "~~~text\r\n## 又是假小节\r\n~~~\r\n").encode("utf-8")
            (root / "chapter.md").write_bytes(raw)
            with patch.object(curriculum, "ROOT", root):
                result = curriculum.source_record("chapter.md")
            self.assertEqual([h["title"] for h in result["headings"]], ["真小节", "下一节"])
            canonical = raw.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
            self.assertEqual(result["sha256"], hashlib.sha256(canonical).hexdigest())

    def test_missing_title_is_an_error(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "chapter.md").write_text("## 没有标题", encoding="utf-8")
            with patch.object(curriculum, "ROOT", root), self.assertRaises(ValueError):
                curriculum.source_record("chapter.md")

    def test_full_collection_matches_manifests_and_stays_planned(self):
        result, documents = curriculum.generate()
        source = json.loads((curriculum.ROOT / result["source"]).read_text(encoding="utf-8"))
        self.assertEqual(len(result["volumes"]), len(source["volumes"]))
        for volume in result["volumes"]:
            manifest = json.loads((curriculum.ROOT / "yuyu-book" / volume["manifest"]).read_text(encoding="utf-8"))
            expected = [(u["id"], u["zh"]) for p in manifest["parts"] for u in p["units"]]
            self.assertEqual([(c["id"], c["path"]) for c in volume["chapters"]], expected)
            self.assertTrue(all(c["production_status"] == "planned" for c in volume["chapters"]))
        for name, expected in documents.items():
            self.assertEqual((curriculum.SERIES / name).read_text(encoding="utf-8"), expected, name)


if __name__ == "__main__":
    unittest.main()
