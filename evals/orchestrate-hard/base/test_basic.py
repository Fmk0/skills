import unittest


class Smoke(unittest.TestCase):
    def test_modules_import(self):
        import importer  # noqa: F401
        import money  # noqa: F401
        import report  # noqa: F401


if __name__ == "__main__":
    unittest.main()
