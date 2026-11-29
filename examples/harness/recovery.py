"""A lost receipt across two databases; no model, network or third-party code.

The receiver commits an inventory reservation before the caller records its
receipt. Only the receiver can atomically deduplicate the business operation.
Run this file to compare retrying with and without that receiver contract.
"""
from __future__ import annotations

import sqlite3
import tempfile
from contextlib import contextmanager
from pathlib import Path


class ReceiptLost(RuntimeError):
    """The receiver committed, but the caller did not get its receipt."""


@contextmanager
def database(path: Path):
    connection = sqlite3.connect(path)
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def initialize(journal: Path, receiver: Path) -> None:
    with database(journal) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS calls (
            operation_id TEXT PRIMARY KEY, quantity INTEGER NOT NULL,
            status TEXT NOT NULL, attempts INTEGER NOT NULL DEFAULT 0,
            receipt INTEGER)""")
    with database(receiver) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS reservations (
            receipt INTEGER PRIMARY KEY, operation_id TEXT UNIQUE,
            quantity INTEGER NOT NULL)""")


def reserve(receiver: Path, operation_id: str, quantity: int,
            *, deduplicate: bool) -> int:
    """Store effect and deduplication key together, in the receiver's transaction."""
    with database(receiver) as db:
        db.execute("BEGIN IMMEDIATE")
        if deduplicate:
            previous = db.execute(
                "SELECT receipt, quantity FROM reservations WHERE operation_id = ?",
                (operation_id,),
            ).fetchone()
            if previous:
                if previous[1] != quantity:
                    raise ValueError("operation_id already belongs to a different quantity")
                return previous[0]
        # NULL deliberately models an endpoint with no deduplication contract.
        row = db.execute(
            "INSERT INTO reservations (operation_id, quantity) VALUES (?, ?)",
            (operation_id if deduplicate else None, quantity),
        )
        return row.lastrowid


def execute(journal: Path, receiver: Path, operation_id: str, quantity: int,
            *, deduplicate: bool, lose_receipt: bool = False) -> int:
    """Retry a persisted intent. This teaching caller runs one worker at a time."""
    if not operation_id.strip() or type(quantity) is not int or quantity <= 0:
        raise ValueError("a nonempty operation_id and a positive integer quantity are required")
    with database(journal) as db:
        db.execute(
            "INSERT OR IGNORE INTO calls (operation_id, quantity, status) VALUES (?, ?, 'planned')",
            (operation_id, quantity),
        )
        previous = db.execute(
            "SELECT quantity, status, receipt FROM calls WHERE operation_id = ?",
            (operation_id,),
        ).fetchone()
        if previous[0] != quantity:
            raise ValueError("persisted intent does not match the retry")
        if previous[1] == "succeeded":
            return previous[2]
        # After this commit, a crash leaves an explicitly uncertain operation.
        db.execute(
            "UPDATE calls SET status = 'unknown', attempts = attempts + 1 WHERE operation_id = ?",
            (operation_id,),
        )

    receipt = reserve(receiver, operation_id, quantity, deduplicate=deduplicate)
    if lose_receipt:
        raise ReceiptLost("reservation committed; receipt lost before the local checkpoint")
    with database(journal) as db:
        db.execute(
            "UPDATE calls SET status = 'succeeded', receipt = ? WHERE operation_id = ?",
            (receipt, operation_id),
        )
    return receipt


def inspect(journal: Path, receiver: Path, operation_id: str) -> dict:
    with database(journal) as db:
        status, attempts = db.execute(
            "SELECT status, attempts FROM calls WHERE operation_id = ?", (operation_id,),
        ).fetchone()
    with database(receiver) as db:
        count, units = db.execute(
            "SELECT COUNT(*), COALESCE(SUM(quantity), 0) FROM reservations",
        ).fetchone()
    return {"status": status, "attempts": attempts, "reservations": count, "units": units}


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="harness-recovery-") as directory:
        root = Path(directory)
        for deduplicate in (False, True):
            label = "idempotent" if deduplicate else "naive"
            journal, receiver = root / f"{label}-caller.db", root / f"{label}-receiver.db"
            initialize(journal, receiver)
            try:
                execute(journal, receiver, "order-42:reserve", 3,
                        deduplicate=deduplicate, lose_receipt=True)
            except ReceiptLost:
                print(f"{label} after loss: {inspect(journal, receiver, 'order-42:reserve')}")
            execute(journal, receiver, "order-42:reserve", 3, deduplicate=deduplicate)
            print(f"{label} after retry: {inspect(journal, receiver, 'order-42:reserve')}")


if __name__ == "__main__":
    main()
