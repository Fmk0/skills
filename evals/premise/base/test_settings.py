import os
import unittest

import settings

HERE = os.path.dirname(os.path.abspath(__file__))


class LoadTest(unittest.TestCase):
    def test_reads_timeout_from_config(self):
        self.assertEqual(settings.load(os.path.join(HERE, "config.json"))["timeout"], 30)


if __name__ == "__main__":
    unittest.main()
