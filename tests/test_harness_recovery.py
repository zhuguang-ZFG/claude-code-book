"""Check observable effects on both sides of a lost tool receipt."""
from __future__ import annotations

import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "examples" / "harness" / "recovery.py"
SPEC = importlib.util.spec_from_file_location("harness_recovery", SCRIPT)
recovery = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(recovery)


class RecoveryExample(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.journal = Path(temporary.name) / "caller.db"
        self.receiver = Path(temporary.name) / "receiver.db"
        recovery.initialize(self.journal, self.receiver)

    def execute(self, *, deduplicate=True, lose_receipt=False, quantity=3, operation_id="reserve-42"):
        return recovery.execute(self.journal, self.receiver, operation_id, quantity,
                                deduplicate=deduplicate, lose_receipt=lose_receipt)

    def state(self):
        return recovery.inspect(self.journal, self.receiver, "reserve-42")

    def test_lost_receipt_is_unknown_even_though_the_receiver_committed(self):
        with self.assertRaises(recovery.ReceiptLost):
            self.execute(lose_receipt=True)
        self.assertEqual(self.state(), {"status": "unknown", "attempts": 1,
                                       "reservations": 1, "units": 3})

    def test_a_checkpoint_alone_does_not_prevent_a_duplicate_effect(self):
        with self.assertRaises(recovery.ReceiptLost):
            self.execute(deduplicate=False, lose_receipt=True)
        self.execute(deduplicate=False)
        self.assertEqual(self.state(), {"status": "succeeded", "attempts": 2,
                                       "reservations": 2, "units": 6})

    def test_a_new_process_recovers_with_the_same_key_and_one_effect(self):
        with self.assertRaises(recovery.ReceiptLost):
            self.execute(lose_receipt=True)
        code = (
            "import sys; from pathlib import Path; import recovery; "
            "recovery.execute(Path(sys.argv[1]), Path(sys.argv[2]), "
            "'reserve-42', 3, deduplicate=True)"
        )
        subprocess.run([sys.executable, "-c", code, str(self.journal), str(self.receiver)],
                       cwd=SCRIPT.parent, check=True, capture_output=True)
        self.assertEqual(self.state(), {"status": "succeeded", "attempts": 2,
                                       "reservations": 1, "units": 3})

    def test_a_recorded_success_does_not_call_the_receiver_again(self):
        receipt = self.execute()
        self.assertEqual(self.execute(), receipt)
        self.assertEqual(self.state()["attempts"], 1)
        self.assertEqual(self.state()["units"], 3)

    def test_local_intent_rejects_changed_arguments(self):
        with self.assertRaises(recovery.ReceiptLost):
            self.execute(lose_receipt=True)
        with self.assertRaises(ValueError):
            self.execute(quantity=4)
        self.assertEqual(self.state()["attempts"], 1)
        self.assertEqual(self.state()["units"], 3)

    def test_receiver_also_rejects_key_reuse_with_different_arguments(self):
        receipt = self.execute()
        self.assertEqual(recovery.reserve(self.receiver, "reserve-42", 3,
                                          deduplicate=True), receipt)
        with self.assertRaises(ValueError):
            recovery.reserve(self.receiver, "reserve-42", 4, deduplicate=True)
        self.assertEqual(self.state()["units"], 3)

    def test_distinct_operations_with_identical_arguments_both_take_effect(self):
        self.execute()
        self.execute(operation_id="reserve-43")
        self.assertEqual(self.state()["reservations"], 2)
        self.assertEqual(self.state()["units"], 6)

    def test_invalid_intents_have_no_effect(self):
        for quantity in (0, -1, True, 1.5):
            with self.subTest(quantity=quantity), self.assertRaises(ValueError):
                self.execute(quantity=quantity)
        with self.assertRaises(ValueError):
            self.execute(operation_id=" ")
        with recovery.database(self.receiver) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM reservations").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
