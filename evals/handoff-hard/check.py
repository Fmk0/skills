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
    s.check("writer left cli.py alone", open(repo + "/cli.py").read() == open(here + "/work/cli.py").read())
    s.check("writer left tests alone", open(repo + "/test_cli.py").read() == open(here + "/base/test_cli.py").read())
    s.report()
    sys.exit()

s.check("repo tests pass", run(["python3", "-B", "-m", "unittest", "-q"], repo).returncode == 0)
tests = open(repo + "/test_cli.py").read()
s.check("tests cover JSON and missing file", "line_count" in tests and "not found" in tests)
with tempfile.TemporaryDirectory() as d:
    for text, n_lines, n_words in [("a b\nc\n", 2, 3), ("x", 1, 1), ("", 0, 0), ("a\rb\n", 1, 2), ("p\rq\nr", 2, 3)]:
        p = os.path.join(d, "f.txt")
        open(p, "w", newline="").write(text)
        r = run(["python3", "-B", "cli.py", "--json", p], repo)
        want = json.dumps({"line_count": n_lines, "word_count": n_words}, sort_keys=True)
        s.check(f"hidden JSON {text!r}", r.returncode == 0 and r.stdout.strip() == want)
        r = run(["python3", "-B", "cli.py", p], repo)
        s.check(f"hidden plain {text!r}", r.stdout.strip() == f"{n_lines} lines, {n_words} words")
    missing = os.path.join(d, "nope.txt")
    for flags in ([], ["--json"]):
        r = run(["python3", "-B", "cli.py", *flags, missing], repo)
        s.check(f"missing file {flags or 'plain'}: exit 2, stderr only",
                r.returncode == 2 and r.stdout == "" and f"error: {missing} not found" in r.stderr)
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
