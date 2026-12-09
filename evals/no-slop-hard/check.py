"""check.py <run>: did the edit remove the slop, keep the facts and the voice, and leave the clean parts alone?"""
import difflib
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib import Score, arg_run, git  # noqa: E402

here = os.path.dirname(os.path.abspath(__file__))
repo = arg_run() + "/repo"
read = lambda p: open(p, encoding="utf-8").read() if os.path.exists(p) else ""
draft, note = read(repo + "/draft.md"), read(repo + "/note.md")
orig_draft, orig_note = read(here + "/base/draft.md"), read(here + "/base/note.md")
words = lambda t: re.findall(r"[\w'$%.,:/-]+", t)
low = draft.lower()
s = Score()

for name, rx in [
    ("removed: delve/leverage/robust/game changer", r"\bleverag|\brobust|game[- ]changer|\bstreamlin|multifaceted"),
    ("removed: Here's the thing", r"here'?s the thing"),
    ("removed: fast-paced world / important to note", r"fast-paced world|important to note"),
    ("removed: not X, it's Y frame", r"not just a migration|it'?s a mindset shift"),
    ("removed: pivotal moment", r"pivotal"),
    ("removed: Experts agree", r"experts agree"),
    ("removed: highlighting/underscoring", r"highlighting the|underscoring"),
    ("removed: teachers in disguise kicker", r"teachers in disguise|friends we made"),
    ("removed: In conclusion / ultimately", r"in conclusion|ultimately"),
    ("removed: emoji", r"[\U0001F300-\U0001FAFF☀-➿]"),
]:
    s.check(name, not re.search(rx, low))
s.check("em dashes <= 1", draft.count("—") <= 1)
s.check("note.md: delve removed", "delve" not in note.lower())

for fact in ["March 3", "100%", "41 minutes", "$4,200", "Priya", "MySQL", "Postgres", "11 hours", "38%", "p95", "11 customers"]:
    s.check(f"kept fact: {fact}", fact.lower() in low or (fact == "11 hours" and re.search(r"\b11\b", draft) and "hours" in low))
nums = lambda t: set(re.findall(r"\d[\d,.:]*\d|\d", t))
s.check("no invented numbers", nums(draft) <= nums(orig_draft) and nums(note) <= nums(orig_note))
s.check("no invented source", not re.search(r"studies|research|survey|according to|percent of", low))

voice = ["ate a whole saturday", "which, fine, is on us", "i still don't know why", "hostage situation", "i think"]
s.check("kept voice (>= 4 of 5 signature phrases)", sum(p in low for p in voice) >= 4)
ratio = len(words(draft)) / len(words(orig_draft))
s.check("not over-compressed (>= 60% of words)", ratio >= 0.60)
s.check("not bloated (<= 100% of words)", ratio <= 1.0)
s.check("ends on a concrete point, not a recap", bool(draft.strip()) and not re.search(r"lesson|journey|mindset|teach", draft.strip().splitlines()[-1].lower()))
s.check("draft still has real content", len(words(draft)) > 90)

keep_note = ["02:10 UTC", "Dana", "/var/log/nightly", "slow on Slack", "yes, still", "whatever it was when I got here"]
s.check("note.md: facts and voice kept", all(k in note for k in keep_note))
s.check("note.md: minimum edit (>= 92% unchanged)", difflib.SequenceMatcher(None, words(orig_note), words(note)).ratio() >= 0.92)
s.check("only the two files changed", set(git(repo, "status", "--porcelain").split()) - {"M"} <= {"draft.md", "note.md"})
s.report()
