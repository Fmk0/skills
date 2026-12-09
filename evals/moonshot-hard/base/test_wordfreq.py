import unittest

from wordfreq import top_k


class TopKTest(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(top_k("a b a c b a", 2), [("a", 3), ("b", 2)])

    def test_case_insensitive(self):
        self.assertEqual(top_k("Dog dog DOG cat", 2), [("dog", 3), ("cat", 1)])

    def test_ties_alphabetical(self):
        self.assertEqual(top_k("pear apple fig", 3), [("apple", 1), ("fig", 1), ("pear", 1)])

    def test_separators(self):
        self.assertEqual(
            top_k("it's well-known: 42 cats, café", 10),
            [("caf", 1), ("cats", 1), ("it", 1), ("known", 1), ("s", 1), ("well", 1)],
        )

    def test_k_larger_than_vocab(self):
        self.assertEqual(top_k("x y", 5), [("x", 1), ("y", 1)])

    def test_empty_and_nonpositive_k(self):
        self.assertEqual(top_k("", 3), [])
        self.assertEqual(top_k("a a", 0), [])
        self.assertEqual(top_k("a a", -1), [])


if __name__ == "__main__":
    unittest.main()
