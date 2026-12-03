"""Render or verify volume one, lesson 03N."""

import argparse
from pathlib import Path

from . import review_artwork, timed_board_lesson
from .build_file_tools_lesson import ROOT


def main():
    lesson = ROOT / "video/series/lessons/vol01-03n"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "video/ch03/out/vol01-03n-v1")
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    output = args.output.resolve()
    if args.verify_only:
        timed_board_lesson.verify(output, review_artwork)
    else:
        timed_board_lesson.build(output, lesson, review_artwork, Path(__file__))


if __name__ == "__main__":
    main()
