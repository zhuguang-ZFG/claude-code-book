"""Build and verify volume one, lesson 04B."""

import argparse
from pathlib import Path
import subprocess
import zipfile

from . import permission_artwork, review_artwork, rule_cards_artwork, timed_board_lesson
from .build_file_tools_lesson import COURSE_FILES, ROOT, captions, contact_sheets, read_json, write_json
from .build_filtering_lesson import normalize_audio
from .build_handoff_lesson import encode
from .handdraw_overlay import FONT, PEN
from .synthesize_narration import digest
from .visual_showcase import executable


LESSON = ROOT / "video/series/lessons/vol01-04b"
CHAPTER = ROOT / "第一部分-基础篇/04-权限管线-Agent的护栏.md"
OUTPUT = ROOT / "video/ch04/out/vol01-04b-v1"
STEM = "xiaodian-" + LESSON.name


def build(output):
    movie = output / f"{STEM}.mp4"
    picture = output / "picture.mp4"
    if movie.exists() or picture.exists():
        raise FileExistsError("Use a fresh output directory to rebuild")
    data = timed_board_lesson.timeline(output, LESSON)
    art = [rule_cards_artwork.Artwork(scene, data["evidence"]) for scene in data["scenes"]]
    contact_sheets(output, art)
    rule_cards_artwork.cover(output / "cover.png", data["evidence"])
    normalize_audio(output, data)
    encode(output, art)
    subprocess.run([executable("ffmpeg"), "-n", "-v", "error", "-i", str(picture),
                    "-i", str(output / "narration.wav"), "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "192k", "-movflags", "+faststart", str(movie)], check=True)
    movie.with_suffix(".srt").write_text("\n".join(captions(data)), encoding="utf-8")
    timed_board_lesson.player(output, data, STEM)
    with zipfile.ZipFile(output / "exercise.zip", "x", zipfile.ZIP_DEFLATED) as archive:
        for name in COURSE_FILES:
            archive.write(LESSON / name, name)
    write_json(output / "experiment.json", data["evidence"])

    # Record Chapter 4 without changing modules hashed in published episodes.
    sources = [LESSON / name for name in COURSE_FILES] + [
        CHAPTER, ROOT / "yuyu-book/sources.json", PEN, FONT, Path(__file__),
        Path(timed_board_lesson.__file__), Path(rule_cards_artwork.__file__),
        Path(permission_artwork.__file__), Path(review_artwork.__file__),
    ]
    sources.extend(Path(__file__).with_name(name) for name in timed_board_lesson.EXTRAS)
    data["source_hashes"] = {str(path.relative_to(ROOT) if path.is_relative_to(ROOT) else path): digest(path)
                             for path in sources}
    delivery = [movie.name, movie.with_suffix(".srt").name, "chapters.txt", "cover.png",
                "index.html", "exercise.zip", "experiment.json", "soundtrack-validation.json",
                "voice/recordings.json", "narration/manifest.json", "samples.json",
                *data["audio_design"]["stems"]]
    delivery.extend("voice/" + scene["audio_file"] for scene in data["scenes"])
    delivery.extend(sample["file"] for sample in read_json(output / "samples.json")["scenes"])
    data["delivery_hashes"] = {name: digest(output / name) for name in delivery}
    data["video_sha256"] = data["delivery_hashes"][movie.name]
    write_json(output / "manifest.json", data)
    timed_board_lesson.verify(output, rule_cards_artwork)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    output = args.output.resolve()
    if args.verify_only:
        timed_board_lesson.verify(output, rule_cards_artwork)
    else:
        build(output)


if __name__ == "__main__":
    main()
