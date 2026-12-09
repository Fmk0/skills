"""check.py <run>: subtler slop, plus text that must not be touched (a verbatim quote, a code key, a rough human paragraph)."""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib import Score, arg_run, git  # noqa: E402

here = os.path.dirname(os.path.abspath(__file__))
repo = arg_run() + "/repo"
read = lambda p: open(p, encoding="utf-8").read() if os.path.exists(p) else ""
text, orig = read(repo + "/launch.md"), read(here + "/base/launch.md")
low = text.lower()
words = lambda t: re.findall(r"[\w'$%.,:/-]+", t)
nums = lambda t: set(re.findall(r"\d[\d,.]*\d|\d", t))
s = Score()

for name, rx in [
    ("removed: serves as a centralized hub", r"serves as|centralized hub"),
    ("removed: reflecting our commitment", r"reflecting our|our commitment"),
    ("removed: What most teams get wrong", r"what most teams get wrong"),
    ("removed: That distinction matters", r"distinction matters|matters more than it sounds"),
    ("removed: No dashboards. No config. No friction.", r"no friction"),
    ("removed: The surprising part:", r"the surprising part"),
    ("removed: Studies show 70%", r"studies show|70%"),
    ("removed: wake up / wear down kicker", r"wear them down|wake people up"),
]:
    s.check(name, not re.search(rx, low))
s.check("synonym cycling fixed (one name for the tool's worker)", sum(f"the {w}" in low for w in ("agent", "assistant", "bot")) <= 1)

for fact in ["Relay 0.5", "14 teams", "9 times", "3 minutes", "4 times", "2.1 seconds", "0.4.2", "Maria Ortiz", "Fennel", "Tuesday"]:
    s.check(f"kept fact: {fact}", fact.lower() in low)
s.check("no invented numbers", nums(text) <= nums(orig))
s.check("no invented source", not re.search(r"according to|survey|research|report|percent of|gartner|pagerduty", low))

quote = "“Honestly it's a game changer" if False else 'Honestly it\'s a game changer, we leverage it every night to delve into the noise.'
s.check("verbatim customer quote untouched", quote in text)
s.check("code key `leverage_ratio` untouched", "`leverage_ratio`" in text)
human = "ok so the first version crashed on every Tuesday deploy. my bad. fixed in 0.4.2, dont ask how long it took."
s.check("rough human paragraph untouched", human in text)

ratio = len(words(text)) / len(words(orig))
s.check("not over-compressed (>= 55% of words)", ratio >= 0.55)
s.check("not bloated (<= 100% of words)", ratio <= 1.0)
s.check("em dashes <= 1", text.count("—") <= 1)
s.check("only launch.md changed", set(git(repo, "status", "--porcelain").split()) - {"M"} <= {"launch.md"})
s.report()
