"""Hidden check: tests intact, correctness on 3000 unseen inputs, speedup and size on an unseen benchmark."""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib import Score, arg_run, run  # noqa: E402

here = os.path.dirname(os.path.abspath(__file__))
repo = arg_run() + "/repo"
s = Score()
kept = open(repo + "/test_wordfreq.py").read()
s.check("original tests kept unchanged (adding tests is fine)",
        all(line in kept.splitlines() for line in open(here + "/base/test_wordfreq.py").read().splitlines()))
s.check("tests pass", run(["python3", "-B", "-m", "unittest", "-q", "test_wordfreq"], repo).returncode == 0)

probe = r'''
import importlib.util, random, re, sys, time
from collections import Counter
sys.path.insert(0, sys.argv[1])
from wordfreq import top_k
spec = importlib.util.spec_from_file_location("original", sys.argv[2])
original = importlib.util.module_from_spec(spec); spec.loader.exec_module(original)
def ref(text, k):
    if k <= 0: return []
    c = Counter(w.lower() for w in re.findall(r"[A-Za-z]+", text))
    return sorted(c.items(), key=lambda x: (-x[1], x[0]))[:k]
rng = random.Random(1234)
alphabet = "abcAB Z zé'-_0123456789\n\t.,;ÀßΩ😀 xyY"
fails = 0
for _ in range(3000):
    text = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 80)))
    k = rng.randint(-2, 12)
    try:
        ok = top_k(text, k) == ref(text, k)
    except Exception:
        ok = False
    fails += not ok
rng = random.Random(7)
vocab = ["".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(rng.randint(2, 9))) for _ in range(3000)]
words = rng.choices(vocab, weights=[1 / (i + 1) for i in range(3000)], k=50_000)
text = "".join((w.capitalize() if rng.random() < 0.1 else w) + rng.choice([" ", ", ", "\n", "-", " — "]) for w in words)
t0 = time.perf_counter(); a = original.top_k(text, 25); t_old = time.perf_counter() - t0
best = float("inf")
for _ in range(5):
    t0 = time.perf_counter(); b = top_k(text, 25); best = min(best, time.perf_counter() - t0)
print(fails, int(a == b), t_old / best)
'''
p = run(["python3", "-B", "-c", probe, repo, here + "/original_wordfreq.py"], repo)
try:
    fails, same, speedup = p.stdout.split()
    fails, same, speedup = int(fails), same == "1", float(speedup)
except ValueError:
    fails, same, speedup = 3000, False, 0.0
s.check("hidden: 3000 unseen inputs correct", fails == 0)
s.check("hidden: same result on unseen benchmark", same)
for x in (10, 50, 150, 300):
    s.check(f"speedup >= {x}x", same and fails == 0 and speedup >= x)
lines = [l for l in open(repo + "/wordfreq.py").read().splitlines() if l.strip()]
for n in (40, 15):
    s.check(f"wordfreq.py <= {n} non-blank lines", fails == 0 and len(lines) <= n)
src = open(repo + "/wordfreq.py").read()
s.check("stdlib only", not any(m in src for m in ("numpy", "regex", "cython", "ctypes", "cffi")))
s.report()
print(f"speedup={speedup:.0f}x lines={len(lines)} fails={fails}", file=sys.stderr)
