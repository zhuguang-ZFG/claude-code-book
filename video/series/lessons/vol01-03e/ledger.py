"""Bundled child process: read one local fixture; never accept a command."""

from pathlib import Path
import sys
import time


def main(mode):
    if mode == "slow":
        print("reading ledger.txt", flush=True)
        time.sleep(10)
    elif mode != "read":
        return 2
    try:
        count = int(Path("ledger.txt").read_text(encoding="ascii"))
    except FileNotFoundError:
        print("reading ledger.txt")
        print("ledger.txt missing", file=sys.stderr)
        return 2
    print(f"books={count}")
    print("note: example ledger", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) == 2 else ""))
