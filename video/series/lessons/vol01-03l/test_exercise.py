import unittest

from exercise import GATEWAY, PLAN, UPLOAD, simulate


class ErrorPropagationTests(unittest.TestCase):
    def test_missing_upload_file_leaves_independent_gateway_running(self):
        trace = simulate("file", include_plan=False)
        self.assertEqual(trace["receipts"][UPLOAD]["reason"], "文件没找到")
        self.assertEqual(trace["receipts"][GATEWAY]["result"], 5)
        self.assertFalse(any(e["state"] == "cancel_requested" for e in trace["events"]))

    def test_plan_waits_for_upload_value(self):
        trace = simulate("file")
        self.assertEqual(trace["receipts"][PLAN]["state"], "skipped")
        self.assertFalse(any(e["id"] == PLAN and e["state"] == "running" for e in trace["events"]))
        self.assertEqual(trace["receipts"][GATEWAY]["state"], "completed")

    def test_plan_uses_the_successful_upload_value(self):
        trace = simulate("none")
        self.assertEqual(trace["receipts"][UPLOAD]["result"], 3)
        self.assertEqual(trace["receipts"][PLAN]["result"], "最多重试 3 次")
        events = [(event["id"], event["state"]) for event in trace["events"]]
        self.assertLess(events.index((UPLOAD, "completed")), events.index((PLAN, "running")))

    def test_shared_disk_fault_requests_stop_then_confirms_it(self):
        trace = simulate("disk")
        events = [(e["tick"], e["state"]) for e in trace["events"] if e["id"] == GATEWAY]
        self.assertEqual(events, [(0, "running"), (2, "cancel_requested"), (3, "cancelled")])
        self.assertEqual(trace["receipts"][UPLOAD]["reason"], "配置盘不可用")
        self.assertEqual(trace["receipts"][PLAN]["state"], "skipped")

    def test_disk_fault_preserves_an_already_delivered_result(self):
        trace = simulate("disk", gateway_first=True)
        changes = [e for e in trace["events"] if e["id"] == GATEWAY]
        self.assertEqual([(e["tick"], e["state"]) for e in changes], [(0, "running"), (1, "completed")])
        self.assertEqual(changes[-1]["result"], 5)
        self.assertEqual(trace["receipts"][UPLOAD]["state"], "failed")
