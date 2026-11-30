"""Failing check for the exercise; run it before tracing."""
import unittest

from pricing import order_total


class OrderTotalCheck(unittest.TestCase):
    def test_coupon_applies_once_per_order(self):
        self.assertEqual(order_total([1200, 300], [1, 2], 500), 1300)


if __name__ == "__main__":
    unittest.main()
