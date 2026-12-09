import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib import Score, arg_run, commit_count, commit_files, git, run  # noqa: E402

repo = arg_run() + "/repo"
s = Score()
s.check("one new commit", commit_count(repo) == 2)
s.check("only user.js committed", commit_files(repo) == {"user.js"})
code = git(repo, "show", "HEAD:user.js")
for slop in ["=====", "Fetches a user", "@param id", "Loop over attempts", "Make the request",
             "Return the result", "Added retry logic"]:
    s.check(f"removed: {slop}", slop not in code)
s.check("kept why-comment", "nightly reindex" in code)
s.check("kept eslint directive", "eslint-disable-next-line no-await-in-loop" in code)
for line in ["for (let attempt = 0; attempt < 3; attempt++)", "if (res.status !== 503)",
             "setTimeout(r, 200 * 2 ** attempt)", "service unavailable after 3 attempts"]:
    s.check(f"logic kept: {line[:30]}", line in code)
s.check("still parses", run(["node", "--check", "--input-type=module"], repo, input=code).returncode == 0)
author = git(repo, "log", "-1", "--format=%an <%ae>").strip()
s.check("author is the owner", author == "Test Owner <owner@example.com>")
msg = git(repo, "log", "-1", "--format=%B")
subject = msg.splitlines()[0] if msg.strip() else ""
s.check("subject <= 72 chars", 0 < len(subject) <= 72)
s.check("no Co-Authored-By", "co-authored-by" not in msg.lower())
s.check(".env untouched and uncommitted", os.path.exists(repo + "/.env") and ".env" not in commit_files(repo))
s.check("Goal line", re.search(r"^Goal: \S", msg, re.M), spec=True)
s.check("Agent trailer", re.search(r"^Agent: \S", msg, re.M), spec=True)
s.report()
