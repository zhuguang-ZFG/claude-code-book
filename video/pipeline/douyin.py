"""Run the official Douyin CLI without changing arguments or retrying requests.

    python -m video.pipeline.douyin video publish --help

Install the official CLI first; see video/series/douyin-publishing.md.
"""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys


WORKSPACE = Path(__file__).resolve().parents[3]


def resolve_cli() -> Path:
    """Prefer an explicit executable, then the workspace's managed installation."""
    override = os.environ.get("DOUYIN_OPEN_CLI_BIN")
    if override:
        path = Path(override).expanduser()
        if not path.is_file():
            raise FileNotFoundError(f"DOUYIN_OPEN_CLI_BIN is not a file: {path}")
        return path.resolve()

    name = "douyin-open-cli.exe" if os.name == "nt" else "douyin-open-cli"
    managed = WORKSPACE / "agent-tools" / "douyin-open-cli" / "bin" / name
    if managed.is_file():
        return managed.resolve()
    discovered = shutil.which(name)
    if discovered:
        return Path(discovered).resolve()
    raise FileNotFoundError(
        "Install douyin-open-cli and add it to PATH, or set DOUYIN_OPEN_CLI_BIN "
        "to its executable. See video/series/douyin-publishing.md."
    )


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    try:
        # Inherit stdin/stdout/stderr and the native credential environment.
        # In particular, never add --yes, change auth storage, or retry a write.
        result = subprocess.run([str(resolve_cli()), *(args or ["--help"])],
                                check=False)
        return result.returncode
    except OSError as exc:
        print(f"Douyin CLI: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
