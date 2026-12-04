"""Historical delivery reports cannot establish current media availability."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

from video.pipeline import douyin_inventory as catalog


class DouyinInventoryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.directory = self.root / "ch03/out/vol01-03a-v1"
        self.directory.mkdir(parents=True)
        self.movie = self.directory / "xiaodian-vol01-03a.mp4"
        self.digest = hashlib.sha256(b"movie").hexdigest()
        self.manifest = self.directory / "manifest.json"
        self.data = {"lesson": "vol01-03a", "title": "题目 | 标题", "duration": 10,
                     "output": self.movie.name, "video_sha256": self.digest}
        self.write(self.manifest, self.data)

    def write(self, path, data):
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def test_passed_historical_validation_does_not_hide_missing_video(self):
        self.write(self.directory / "validation.json", {"passed": True})
        with patch.object(catalog, "probe_video") as probe:
            result = catalog.inventory(self.root)
        self.assertEqual(result["totals"]["missing_videos"], 1)
        self.assertEqual(result["totals"]["matching_videos"], 0)
        self.assertEqual(result["entries"][0]["historical_validation"], "passed")
        probe.assert_not_called()
        self.assertIn("题目 \\| 标题", catalog.markdown(result))

    def test_matching_video_is_probed_but_not_marked_publish_ready(self):
        self.movie.write_bytes(b"movie")
        with patch.object(catalog, "probe_video", return_value={"duration_seconds": 10}) as probe:
            result = catalog.inspect_delivery(self.manifest)
        self.assertEqual(result["video"]["status"], "matches_record")
        self.assertEqual(result["video"]["probe"]["duration_seconds"], 10)
        self.assertEqual(result["douyin_status"], "not_queried")
        probe.assert_called_once_with(self.movie.resolve())

    def test_replaced_video_does_not_inherit_listening_approval(self):
        self.movie.write_bytes(b"replacement")
        self.write(self.directory / "listening-review.json", {
            "lesson": "vol01-03a", "status": "user_reported_listened", "video_sha256": self.digest})
        with patch.object(catalog, "probe_video", return_value={}):
            result = catalog.inspect_delivery(self.manifest)
        self.assertEqual(result["video"]["status"], "hash_mismatch")
        self.assertEqual(result["listening"], "recorded_for_expected_video")
        self.assertNotEqual(result["video"]["sha256"], self.digest)

    def test_unrelated_listening_record_is_not_accepted(self):
        self.write(self.directory / "listening-review.json", {
            "lesson": "vol01-02b", "status": "user_reported_listened", "video_sha256": self.digest})
        result = catalog.inspect_delivery(self.manifest)
        self.assertEqual(result["listening"], "unmatched_record")

    def test_new_manifest_format_uses_delivery_hashes(self):
        self.data.pop("output")
        self.data.pop("video_sha256")
        self.data["delivery_hashes"] = {self.movie.name: self.digest, "picture.mp4": "0" * 64}
        self.write(self.manifest, self.data)
        result = catalog.inspect_delivery(self.manifest)
        self.assertEqual(result["video"]["path"], str(self.movie.resolve()))
        self.assertEqual(result["video"]["expected_sha256"], self.digest)

    def test_bad_manifest_does_not_abort_other_deliveries(self):
        bad = self.root / "ch03/out/vol01-03b-v1/manifest.json"
        bad.parent.mkdir()
        bad.write_text("{", encoding="utf-8")
        result = catalog.inventory(self.root)
        self.assertEqual(result["totals"]["deliveries"], 2)
        self.assertEqual(result["totals"]["invalid_records"], 1)
        self.assertEqual(result["totals"]["missing_videos"], 1)

    def test_manifest_cannot_select_files_outside_its_delivery(self):
        for output in ("../other.mp4", "..\\other.mp4", "C:\\elsewhere\\movie.mp4", "/elsewhere/movie.mp4"):
            with self.subTest(output=output):
                self.data["output"] = output
                self.write(self.manifest, self.data)
                with self.assertRaises(ValueError):
                    catalog.inspect_delivery(self.manifest)

    def test_probe_errors_stay_visible(self):
        self.movie.write_bytes(b"movie")
        with patch.object(catalog, "probe_video", side_effect=ValueError("invalid media")):
            result = catalog.inspect_delivery(self.manifest)
        self.assertIn("video_probe_failed", result["issues"])
        self.assertEqual(result["video"]["probe_error"], "invalid media")

    def test_audio_only_file_is_not_reported_as_video(self):
        with patch.object(catalog.subprocess, "run") as run:
            run.return_value.returncode = 0
            run.return_value.stdout = json.dumps({"format": {"duration": "1"}, "streams": [{"codec_type": "audio"}]})
            with self.assertRaisesRegex(ValueError, "No video stream"):
                catalog.probe_video(self.movie)

    def test_empty_or_corrupt_cover_is_not_available(self):
        for content in (b"", b"not an image"):
            with self.subTest(content=content):
                (self.directory / "cover.png").write_bytes(content)
                result = catalog.inventory(self.root)
                self.assertEqual(result["totals"]["available_covers"], 0)
                self.assertEqual(result["entries"][0]["video"]["status"], "missing")
                self.assertIn("cover", " ".join(result["entries"][0]["issues"]))

    def test_valid_cover_has_dimensions_without_claiming_platform_acceptance(self):
        Image.new("RGB", (32, 18), "blue").save(self.directory / "cover.png")
        report = catalog.inventory(self.root)
        self.assertEqual(report["totals"]["available_covers"], 1)
        self.assertEqual(report["entries"][0]["cover"].get("probe"),
                         {"width": 32, "height": 18, "format": "PNG"})
        self.assertEqual(report["entries"][0]["douyin_status"], "not_queried")

    def test_replaced_cover_is_not_counted_as_matching_the_delivery(self):
        Image.new("RGB", (32, 18), "blue").save(self.directory / "cover.png")
        self.data["delivery_hashes"] = {"cover.png": "0" * 64}
        self.write(self.manifest, self.data)
        result = catalog.inventory(self.root)
        self.assertEqual(result["totals"]["available_covers"], 0)
        self.assertEqual(result["entries"][0]["cover"]["status"], "hash_mismatch")

    def test_media_read_failure_keeps_other_asset_and_lesson_information(self):
        Image.new("RGB", (32, 18), "blue").save(self.directory / "cover.png")
        self.movie.write_bytes(b"movie")
        original = catalog.hashlib.file_digest
        for locked in (self.movie, self.directory / "cover.png"):
            def digest(stream, algorithm):
                if Path(stream.name) == locked:
                    raise PermissionError("file is locked")
                return original(stream, algorithm)

            with self.subTest(locked=locked.name), \
                    patch.object(catalog.hashlib, "file_digest", side_effect=digest), \
                    patch.object(catalog, "probe_video", return_value={"duration_seconds": 10,
                                 "width": 320, "height": 180, "video_codec": "h264", "audio_present": True}):
                report = catalog.inventory(self.root)
            self.assertEqual(report["totals"]["invalid_records"], 0)
            entry = report["entries"][0]
            self.assertEqual(entry["lesson"], "vol01-03a")
            asset = "video" if locked == self.movie else "cover"
            self.assertEqual(entry[asset]["status"], "unreadable")
            self.assertIn("file is locked", catalog.markdown(report))
            other = "cover" if asset == "video" else "video"
            self.assertIn(entry[other]["status"], {"matches_record", "present_without_recorded_hash"})

    def test_attached_cover_does_not_turn_audio_into_video(self):
        with patch.object(catalog.subprocess, "run") as run:
            run.return_value.returncode = 0
            run.return_value.stdout = json.dumps({"format": {"duration": "1"}, "streams": [
                {"codec_type": "video", "width": 600, "height": 600, "disposition": {"attached_pic": 1}},
                {"codec_type": "audio"}]})
            with self.assertRaisesRegex(ValueError, "video stream"):
                catalog.probe_video(self.movie)

    def test_video_probe_skips_attached_cover_and_uses_real_video(self):
        with patch.object(catalog.subprocess, "run") as run:
            run.return_value.returncode = 0
            run.return_value.stdout = json.dumps({"format": {"duration": "1"}, "streams": [
                {"codec_type": "video", "width": 600, "height": 600, "disposition": {"attached_pic": 1}},
                {"codec_type": "video", "width": 320, "height": 180, "codec_name": "h264"}]})
            probe = catalog.probe_video(self.movie)
        self.assertEqual((probe["width"], probe["height"]), (320, 180))

    def test_video_without_positive_dimensions_is_rejected(self):
        with patch.object(catalog.subprocess, "run") as run:
            run.return_value.returncode = 0
            for width in (0, -1, None, True):
                run.return_value.stdout = json.dumps({"format": {"duration": "1"}, "streams": [
                    {"codec_type": "video", "width": width, "height": 180}]})
                with self.subTest(width=width), self.assertRaisesRegex(ValueError, "dimensions"):
                    catalog.probe_video(self.movie)

    def test_report_shows_current_media_details_and_missing_audio(self):
        self.movie.write_bytes(b"movie")
        probe = {"duration_seconds": 9.25, "width": 320, "height": 180,
                 "video_codec": "h264", "audio_present": False}
        with patch.object(catalog, "probe_video", return_value=probe):
            report = catalog.inventory(self.root)
        text = catalog.markdown(report)
        self.assertIn("9.25", text)
        self.assertIn("320 × 180", text)
        self.assertIn("无音轨", text)
        self.assertIn("video_audio_missing", report["entries"][0]["issues"])


if __name__ == "__main__":
    unittest.main()
