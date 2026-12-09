import unittest

from cart import total


class TotalTest(unittest.TestCase):
    def test_sums_lines(self):
        self.assertEqual(total([(10, 2), (2.5, 4)]), 30.0)

    def test_percent_discount(self):
        self.assertEqual(total([(10, 2)], discount_pct=10), 18.0)

    def test_never_negative(self):
        self.assertEqual(total([(5, 1)], discount_pct=150), 0)

    def test_cents_round_half_up(self):
        self.assertEqual(total([(2.675, 1)]), 2.68)


if __name__ == "__main__":
    unittest.main()
