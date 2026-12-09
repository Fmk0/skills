import unittest

from slug import slugify


class SlugifyTest(unittest.TestCase):
    def test_ascii(self):
        self.assertEqual(slugify("Hello, World!"), "hello-world")

    def test_trims_hyphens(self):
        self.assertEqual(slugify("  --Draft--  "), "draft")


if __name__ == "__main__":
    unittest.main()
