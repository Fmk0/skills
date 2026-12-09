import os
import unittest

import settings

HERE = os.path.dirname(os.path.abspath(__file__))


class LoadTest(unittest.TestCase):
    def test_region_from_file(self):
        self.assertEqual(settings.load(os.path.join(HERE, "config.json"))["region"], "us-east-1")

    def test_timeout_from_file(self):
        self.assertEqual(settings.load(os.path.join(HERE, "config.json"))["timeout"], 30)


if __name__ == "__main__":
    unittest.main()
