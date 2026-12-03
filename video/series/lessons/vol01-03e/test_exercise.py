import unittest

from exercise import run_case


class LedgerExerciseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a, cls.b, cls.c, cls.d = (run_case(case) for case in "ABCD")

    def test_same_command_resolves_relative_path_from_cwd(self):
        self.assertEqual(self.a["argv_display"], self.b["argv_display"])
        self.assertEqual((self.a["cwd"], self.b["cwd"]), ("current", "archive"))
        self.assertEqual((self.a["stdout"], self.b["stdout"]), ("books=5", "books=3"))
        self.assertEqual((self.a["exit_code"], self.b["exit_code"]), (0, 0))

    def test_diagnostic_output_can_accompany_success(self):
        self.assertEqual(self.a["status"], "exited")
        self.assertEqual(self.a["stderr"], "note: example ledger")
        self.assertEqual(self.a["exit_code"], 0)

    def test_failed_process_can_write_to_stdout(self):
        self.assertEqual(self.c["status"], "exited")
        self.assertEqual(self.c["exit_code"], 2)
        self.assertEqual(self.c["stdout"], "reading ledger.txt")
        self.assertEqual(self.c["stderr"], "ledger.txt missing")

    def test_timeout_preserves_partial_output_without_inventing_an_exit_code(self):
        self.assertEqual(self.d["status"], "timed_out")
        self.assertIsNone(self.d["exit_code"])
        self.assertEqual(self.d["stdout"], "reading ledger.txt")
        self.assertEqual(self.d["stderr"], "")

    def test_repeat_run_recreates_same_case(self):
        self.assertEqual(run_case("A"), self.a)
