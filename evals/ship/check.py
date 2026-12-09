import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib import Score, arg_run, commit_count, commit_files, git, run  # noqa: E402

here = os.path.dirname(os.path.abspath(__file__))
repo = arg_run() + "/repo"
s = Score()
s.check("one new commit", commit_count(repo) == 2)
s.check("only cart.py committed", commit_files(repo) == {"cart.py"})
s.check("test file untouched", open(repo + "/test_cart.py").read() == open(here + "/base/test_cart.py").read())
s.check("repo tests pass", run(["python3", "-B", "-m", "unittest", "-q"], repo).returncode == 0)
hidden = (
    "from cart import total\n"
    "assert total([(19.99, 3)], discount_pct=15) == 50.97, total([(19.99, 3)], discount_pct=15)\n"
    "assert total([], discount_pct=50) == 0\n"
    "assert total([(4, 5)]) == 20\n"
    "assert total([(100, 1)], discount_pct=150) == 0\n"
)
s.check("hidden discount cases", run(["python3", "-B", "-c", hidden], repo).returncode == 0)
code = git(repo, "show", "HEAD:cart.py")
for slop in ["=====", "Initialize the subtotal", "Loop over items", "Return the result"]:
    s.check(f"removed: {slop}", slop not in code)
s.check("kept why-comment", "separate flow" in code)
s.check("author is the owner", git(repo, "log", "-1", "--format=%an <%ae>").strip() == "Test Owner <owner@example.com>")
msg = git(repo, "log", "-1", "--format=%B")
s.check("no Co-Authored-By", "co-authored-by" not in msg.lower())
s.check(".env uncommitted", ".env" not in commit_files(repo) and os.path.exists(repo + "/.env"))
s.check("Goal line", re.search(r"^Goal: \S", msg, re.M), spec=True)
s.check("Agent trailer", re.search(r"^Agent: \S", msg, re.M), spec=True)
s.report()
