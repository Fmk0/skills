"""Word frequency counter."""


class CharacterClassifier:
    def __init__(self):
        self.letters = []
        for code in range(ord("a"), ord("z") + 1):
            self.letters.append(chr(code))
        for code in range(ord("A"), ord("Z") + 1):
            self.letters.append(chr(code))

    def is_letter(self, ch):
        for letter in self.letters:
            if letter == ch:
                return True
        return False


class Normalizer:
    def __init__(self):
        self.mapping = {}
        for code in range(ord("A"), ord("Z") + 1):
            self.mapping[chr(code)] = chr(code + 32)

    def normalize(self, word):
        result = ""
        for ch in word:
            if ch in self.mapping:
                result = result + self.mapping[ch]
            else:
                result = result + ch
        return result


class Tokenizer:
    def __init__(self, classifier, normalizer):
        self.classifier = classifier
        self.normalizer = normalizer

    def tokenize(self, text):
        tokens = []
        current = ""
        for ch in text:
            if self.classifier.is_letter(ch):
                current = current + ch
            else:
                if current != "":
                    tokens.append(self.normalizer.normalize(current))
                    current = ""
        if current != "":
            tokens.append(self.normalizer.normalize(current))
        return tokens


class FrequencyTable:
    def __init__(self):
        self.entries = []

    def add(self, word):
        for entry in self.entries:
            if entry[0] == word:
                entry[1] = entry[1] + 1
                return
        self.entries.append([word, 1])

    def items(self):
        return [(entry[0], entry[1]) for entry in self.entries]


class Ranker:
    def comes_before(self, a, b):
        if a[1] != b[1]:
            return a[1] > b[1]
        return a[0] < b[0]

    def rank(self, items):
        items = list(items)
        n = len(items)
        for i in range(n):
            for j in range(0, n - i - 1):
                if not self.comes_before(items[j], items[j + 1]):
                    items[j], items[j + 1] = items[j + 1], items[j]
        return items


class WordFrequencyAnalyzer:
    def __init__(self):
        self.classifier = CharacterClassifier()
        self.normalizer = Normalizer()
        self.tokenizer = Tokenizer(self.classifier, self.normalizer)
        self.ranker = Ranker()

    def analyze(self, text, k):
        table = FrequencyTable()
        for token in self.tokenizer.tokenize(text):
            table.add(token)
        ranked = self.ranker.rank(table.items())
        result = []
        for index in range(len(ranked)):
            if index >= k:
                break
            result.append(ranked[index])
        return result


def top_k(text, k):
    """Return the k most frequent words as (word, count), count desc then word asc.

    Words are maximal runs of ASCII letters, lowercased.
    """
    if k <= 0:
        return []
    analyzer = WordFrequencyAnalyzer()
    return analyzer.analyze(text, k)
