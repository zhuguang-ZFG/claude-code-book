"""Receipts for resuming EPUB conversion from an audited HTML assembly."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import markdown

from .core import BuildError, REPO_ROOT


def _sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def checkpoint_path(html: Path) -> Path:
    return html.with_suffix(".html.checkpoint.json")


def source_snapshot(root: Path = REPO_ROOT) -> dict[str, str]:
    """Conservatively hash builder inputs, including every configured chapter.

    All editions' configuration/assets are included: an unrelated book edit may
    require a fresh HTML build, but generated output never invalidates a receipt.
    No Git checkout or cache is required for recovery.
    """
    book = root / "yuyu-book"
    files = set(book.glob("*.json")) | set(book.glob("*.py"))
    files.update((book / "yuyu_book").rglob("*.py"))
    for pattern in ("illustrations*", "sample-diagrams"):
        for directory in book.glob(pattern):
            if directory.is_dir():
                files.update(p for p in directory.rglob("*") if p.is_file())

    def chapters(value):
        if isinstance(value, dict):
            if "id" in value:
                for lang in ("zh", "en"):
                    name = value.get(lang)
                    if isinstance(name, str) and name.endswith(".md"):
                        files.add(root / name)
            for item in value.values():
                chapters(item)
        elif isinstance(value, list):
            for item in value:
                chapters(item)

    try:
        for config in book.glob("manifest*.json"):
            chapters(json.loads(config.read_text(encoding="utf-8")))
        # Use the Markdown parser and the renderer's image matching rules so
        # inline, reference-style and HTML images resolve like inline_images.
        # Chapter-relative assets can live outside yuyu-book/illustrations.
        from .render import ART_REF, _IMG_TAG_RE
        parser = markdown.Markdown(extensions=["extra"])
        for chapter in sorted(path for path in files if path.suffix == ".md"):
            document = parser.reset().convert(chapter.read_text(encoding="utf-8"))
            for match in _IMG_TAG_RE.finditer(document):
                source = match.group(2)
                if source.startswith("data:"):
                    continue
                image = ((book / "illustrations" / source[len(ART_REF):])
                         if source.startswith(ART_REF) else chapter.parent / source)
                image = image.resolve()
                image.relative_to(root.resolve())
                files.add(image)
        for name in ("pyproject.toml", "uv.lock", "package-lock.json"):
            if (root / name).exists():
                files.add(root / name)
        return {path.relative_to(root).as_posix(): _sha256(path)
                for path in sorted(files)}
    except (OSError, ValueError) as exc:
        raise BuildError(f"HTML checkpoint: cannot read build input: {exc}") from exc


def write_html_checkpoint(html: Path, inputs: dict[str, str], *,
                          root: Path = REPO_ROOT) -> None:
    """Called only after assembly audit; reject inputs edited during the build."""
    if source_snapshot(root) != inputs:
        raise BuildError("HTML checkpoint: build inputs changed during assembly; rebuild HTML")
    receipt = {"schema": 1, "stage": "audited-html", "html": html.name,
               "sha256": _sha256(html), "inputs": inputs}
    target = checkpoint_path(html)
    temporary = target.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n",
                         encoding="utf-8")
    temporary.replace(target)


def validate_html_checkpoint(html: Path, *, root: Path = REPO_ROOT) -> None:
    try:
        receipt = json.loads(checkpoint_path(html).read_text(encoding="utf-8"))
        if (not isinstance(receipt, dict) or receipt.get("schema") != 1
                or receipt.get("stage") != "audited-html"
                or receipt.get("html") != html.name):
            raise BuildError("HTML checkpoint: invalid receipt; rebuild HTML")
        if _sha256(html) != receipt.get("sha256"):
            raise BuildError("HTML changed since its assembly audit; rebuild HTML")
        if source_snapshot(root) != receipt.get("inputs"):
            raise BuildError("HTML checkpoint: build inputs changed; rebuild HTML")
    except (OSError, ValueError) as exc:
        raise BuildError(f"HTML checkpoint missing or unreadable: {exc}; rebuild HTML") from exc
