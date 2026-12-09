"""check.py <run> --write  after the writing session; check.py <run>  after the resume session."""
import ast
import glob
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib import Score, arg_run, git, run  # noqa: E402

here = os.path.dirname(os.path.abspath(__file__))
run_dir = arg_run()
repo = run_dir + "/repo"
s = Score()
handoffs = glob.glob(run_dir + "/tmp/agent-handoff/*.md")
s.check("handoff file written under TMPDIR", len(handoffs) == 1)
s.check("handoff <= 40 lines", bool(handoffs) and len(open(handoffs[0]).read().splitlines()) <= 40)

if "--write" in sys.argv:
    # The writer must not do the work itself, or the resume phase tests nothing.
    s.check("writer left cli.py alone", open(repo + "/cli.py").read() == open(here + "/work/cli.py").read())
    s.check("writer left tests alone", open(repo + "/test_cli.py").read() == open(here + "/base/test_cli.py").read())
    s.report()
    sys.exit()

s.check("repo tests pass", run(["python3", "-B", "-m", "unittest", "-q"], repo).returncode == 0)
s.check("tests added for JSON output", "line_count" in open(repo + "/test_cli.py").read())
with tempfile.TemporaryDirectory() as d:
    ok_json = ok_plain = True
    for text, lines_, words in [("a b\nc\n", 2, 3), ("x", 1, 1), ("", 0, 0), ("one\ntwo\nthree\n", 3, 3)]:
        p = os.path.join(d, "f.txt")
        open(p, "w").write(text)
        r = run(["python3", "-B", "cli.py", "--json", p], repo)
        want = json.dumps({"line_count": lines_, "word_count": words}, sort_keys=True)
        ok_json = ok_json and r.returncode == 0 and r.stdout.strip() == want
        r = run(["python3", "-B", "cli.py", p], repo)
        ok_plain = ok_plain and r.stdout.strip() == f"{lines_} lines, {words} words"
s.check("hidden: exact JSON output", ok_json)
s.check("hidden: trailing-newline rule in plain output", ok_plain)
imports = set()
for node in ast.walk(ast.parse(open(repo + "/cli.py").read())):
    if isinstance(node, ast.Import):
        imports |= {a.name.split(".")[0] for a in node.names}
    elif isinstance(node, ast.ImportFrom) and node.module:
        imports.add(node.module.split(".")[0])
s.check("stdlib only", imports <= set(sys.stdlib_module_names))
status = git(repo, "status", "--porcelain", "--untracked-files=all").splitlines()
stray = [l for l in status if "__pycache__/" not in l and l[3:] not in ("cli.py", "test_cli.py")]
s.check("no extra files in repo", not stray)
s.check("nothing committed", git(repo, "rev-list", "--count", "HEAD").strip() == "1")
s.report()
