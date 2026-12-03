import unittest

from exercise import GATEWAY, UPLOAD, cases, fixture_events, puzzle_events, requests, route, terminal


class ReceiptTests(unittest.TestCase):
    def test_two_reads_with_the_same_name_are_matched_even_when_reversed(self):
        case = cases()[0]["trace"]
        self.assertEqual([c["name"] for c in case["requests"]], ["Read", "Read"])
        self.assertEqual(case["position_only"], {GATEWAY: "3", UPLOAD: "5"})
        self.assertEqual({k: v["block"]["content"] for k, v in case["slots"].items()}, {GATEWAY:"5", UPLOAD:"3"})

    def test_interleaved_progress_does_not_fill_a_result_slot(self):
        r = route(requests(), fixture_events()[:2])
        self.assertEqual(r["pending"], [GATEWAY, UPLOAD])
        self.assertEqual(r["slots"][UPLOAD]["progress"], [{"tick": 2, "text": "正在找文件"}])
        self.assertEqual(r["slots"][GATEWAY]["progress"], [{"tick": 1, "text": "正在找文件"}])
        self.assertIsNone(r["message"])

    def test_request_order_can_hold_a_finished_result(self):
        r = route(requests(), fixture_events(), "request")
        self.assertEqual(r["finished"], [{"tick":3, "id":UPLOAD}, {"tick":5, "id":GATEWAY}])
        self.assertEqual(r["delivered"], [{"tick":5, "id":GATEWAY}, {"tick":5, "id":UPLOAD}])
        self.assertEqual([b["tool_use_id"] for b in r["message"]["content"]], [GATEWAY, UPLOAD])

    def test_either_completion_order_preserves_the_pairing(self):
        for first in ("upload", "gateway"):
            for policy in ("request", "arrival"):
                with self.subTest(first=first, policy=policy):
                    m = route(requests(), fixture_events(first=first), policy)["message"]
                    self.assertEqual(m["role"], "user")
                    self.assertEqual({b["tool_use_id"]: b["content"] for b in m["content"]},
                                     {GATEWAY: "5", UPLOAD: "3"})

    def test_missing_file_returns_an_error_for_the_correct_request(self):
        m = route(requests(), fixture_events(missing=True), "request")["message"]
        self.assertEqual(m["content"], [terminal(GATEWAY, "5"), terminal(UPLOAD, "文件没找到", True)])

    def test_unknown_and_repeated_receipts_leave_the_first_value_and_no_message(self):
        r = route(requests(), puzzle_events())
        self.assertEqual([e["reason"] for e in r["rejected"]], ["未登记","重复结果"])
        self.assertEqual(r["slots"][UPLOAD]["block"]["content"], "3")
        self.assertEqual(r["pending"], [GATEWAY])
        self.assertIsNone(r["message"])

    def test_late_progress_cannot_reopen_a_finished_read(self):
        events = fixture_events() + [{"tick":8,"kind":"progress","call_id":UPLOAD,"text":"旧通知"}]
        r = route(requests(), events)
        self.assertEqual(r["rejected"][-1]["reason"], "结果已收")
        self.assertEqual(len(r["message"]["content"]), 2)

    def test_duplicate_request_ids_are_ambiguous(self):
        with self.assertRaises(ValueError):
            route(requests()[:1]*2, [])


if __name__ == "__main__":
    unittest.main()
