"""Export a numbered narration draft without inventing audio timestamps."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

from .voice import chunk_markdown


def prepare(script: Path, output: Path) -> dict:
    source = script.read_bytes()
    text = source.decode("utf-8-sig")
    headings = re.findall(r"^## (\d{2}) (.+)$", text, re.MULTILINE)
    sections = chunk_markdown(text)
    if not headings or len(headings) != len(sections):
        raise ValueError("Use one nonempty narration section per numbered ## heading")
    numbers = [int(number) for number, _ in headings]
    if numbers != list(range(1, len(numbers) + 1)):
        raise ValueError("Section numbers must be consecutive, starting at 01")
    # Never place new words next to an old audio manifest by overwriting a bundle.
    output.mkdir(parents=True, exist_ok=False)
    scenes = []
    for (number, title), speech in zip(headings, sections, strict=True):
        filename = f"scene-{number}.txt"
        payload = (speech + "\n").encode("utf-8")
        (output / filename).write_bytes(payload)
        scenes.append({
            "id": int(number), "title": title, "text_file": filename,
            "text_sha256": hashlib.sha256(payload).hexdigest(),
            "audio_file": None, "start_s": None, "duration_s": None,
        })
    manifest = {
        "schema_version": 1,
        "status": "awaiting_recording",
        "timing_method": None,
        "source_file": script.name,
        "source_sha256": hashlib.sha256(source).hexdigest(),
        "scenes": scenes,
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("script", type=Path)
    parser.add_argument("output", type=Path, help="New directory; existing paths are refused")
    args = parser.parse_args()
    result = prepare(args.script, args.output)
    print(f"Prepared {len(result['scenes'])} sections; recording and alignment pending")


if __name__ == "__main__":
    main()
