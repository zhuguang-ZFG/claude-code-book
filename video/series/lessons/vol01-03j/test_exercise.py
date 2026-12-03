import unittest

from exercise import PATH, compare, read_slip, schedule


class ReadyTests(unittest.TestCase):
    def test_even_parseable_input_needs_a_stop(self):
        trace = read_slip(stopped=False)
        self.assertIsNone(trace["start"])
        self.assertEqual([e["event"] for e in trace["events"]], ["fragment", "fragment"])

    def test_invalid_or_unpermitted_calls_never_read(self):
        for fragments, allowed, outcome in [(('{"path":',), True, "invalid"),
                                             (('{"path":5}',), True, "invalid"),
                                             (('{"path":"other"}',), True, "denied"),
                                             ((f'{{"path":"{PATH}"}}',), False, "denied")]:
            with self.subTest(fragments=fragments, allowed=allowed):
                trace = read_slip(fragments, allowed=allowed)
                self.assertEqual(trace["events"][-1]["event"], outcome)
                self.assertIsNone(trace["value"])

    def test_seat_and_permission_can_each_be_the_last_gate(self):
        self.assertEqual(read_slip()["start"], 8)
        self.assertEqual(read_slip(permit_at=12, seat_at=2)["start"], 12)
        self.assertEqual(read_slip(permit_at=0, seat_at=0)["start"], 3)
        self.assertEqual(read_slip()["value"], 5)

    def test_book_example_five_calls(self):
        stream, batch = compare().values()
        self.assertEqual([s["finish"] for s in stream["spans"]], [14, 18, 22, 26, 30])
        self.assertEqual([s["start"] for s in batch["spans"]], [20] * 5)
        self.assertEqual((stream["first_result"], batch["first_result"]), (14, 30))
        self.assertEqual(stream["all_results"], batch["all_results"])

    def test_one_seat(self):
        runs = compare(capacity=1)
        self.assertEqual([s["start"] for s in runs["stream"]["spans"]], [4, 14, 24, 34, 44])
        self.assertEqual([run["all_results"] for run in runs.values()], [54, 70])

    def test_slow_first_call_and_delivery_in_request_order(self):
        fast = schedule(first_ticks=30)
        ordered = schedule(first_ticks=30, ordered=True)
        self.assertEqual((fast["first_done_id"], fast["first_result"], fast["all_results"]), ("B", 18, 34))
        self.assertEqual([s["delivered"] for s in ordered["spans"]], [34] * 5)
        self.assertEqual([s["finish"] for s in ordered["spans"]], [34, 18, 22, 26, 30])

    def test_no_capacity_overrun_or_work_before_ready(self):
        for seats in range(1, 6):
            for trace in compare(capacity=seats, first_ticks=23).values():
                for s in trace["spans"]:
                    self.assertGreaterEqual(s["start"], s["ready"])
                for t in range(trace["all_results"] + 1):
                    self.assertLessEqual(sum(s["start"] <= t < s["finish"] for s in trace["spans"]), seats)


if __name__ == "__main__":
    unittest.main()
