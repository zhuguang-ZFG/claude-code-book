"""读者的验收用例；原始练习尚未实现，因此首次运行应失败。"""

import unittest

from src.mathutil import clamp


class ClampTests(unittest.TestCase):
    def test_below_lower_bound(self):
        self.assertEqual(clamp(-2, 0, 10), 0)

    def test_above_upper_bound(self):
        self.assertEqual(clamp(12, 0, 10), 10)

    def test_inside_interval(self):
        self.assertEqual(clamp(4.5, 0, 10), 4.5)

    def test_endpoints_are_included(self):
        self.assertEqual(clamp(0, 0, 10), 0)
        self.assertEqual(clamp(10, 0, 10), 10)

    def test_single_point_interval(self):
        for x in (-2, 3, 12):
            with self.subTest(x=x):
                self.assertEqual(clamp(x, 3, 3), 3)


if __name__ == "__main__":
    unittest.main()
