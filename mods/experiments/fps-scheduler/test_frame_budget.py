import unittest
from frame_budget import assess


class FrameBudgetTests(unittest.TestCase):
    def test_present_is_not_gpu_timing(self):
        rows = [dict(frame_service_ms=10,cpu_submit_ms=4,present_ms=5,limiter_wait_ms=0)]*19
        rows += [dict(frame_service_ms=18,cpu_submit_ms=4,present_ms=13,limiter_wait_ms=0)]
        result = assess(rows)
        self.assertTrue(result["targets"][90]["p95_fits"])
        self.assertFalse(result["targets"][60]["all_samples_fit"])
        self.assertFalse(result["targets"][120]["p95_fits"])
        self.assertFalse(result["gpu_timing_available"])
        self.assertIsNone(assess([])["targets"][60]["p95_fits"])
