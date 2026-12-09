import unittest

from cli import count_words


class CountTest(unittest.TestCase):
    def test_words(self):
        self.assertEqual(count_words("a b\nc"), 3)


if __name__ == "__main__":
    unittest.main()
