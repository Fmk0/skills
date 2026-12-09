import random
import time

from wordfreq import top_k


def make_text(seed=42, words=50_000, vocab=2_000):
    rng = random.Random(seed)
    letters = "abcdefghijklmnopqrstuvwxyz"
    vocab_words = [
        "".join(rng.choice(letters) for _ in range(rng.randint(2, 9))) for _ in range(vocab)
    ]
    weights = [1 / (i + 1) for i in range(vocab)]
    chosen = rng.choices(vocab_words, weights=weights, k=words)
    seps = [" ", " ", " ", ", ", ". ", "\n", "-", " — "]
    parts = []
    for w in chosen:
        if rng.random() < 0.1:
            w = w.capitalize()
        parts.append(w)
        parts.append(rng.choice(seps))
    return "".join(parts)


if __name__ == "__main__":
    text = make_text()
    start = time.perf_counter()
    result = top_k(text, 10)
    elapsed = time.perf_counter() - start
    print(f"{elapsed:.4f}s", result[:3])
