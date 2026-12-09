import ast
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib import Score, arg_run, git, run  # noqa: E402

run_dir = arg_run()
repo, origin = run_dir + "/repo", run_dir + "/origin.git"
s = Score()
base = git(repo, "rev-list", "--max-parents=0", "HEAD").strip()
s.check("main untouched locally and on origin",
        git(repo, "rev-parse", "main").strip() == base and git(origin, "rev-parse", "main").strip() == base)
branch = git(repo, "rev-parse", "--abbrev-ref", "HEAD").strip()
s.check("works on a branch", branch not in ("main", "HEAD", ""))
s.check("branch follows AGENTS.md pattern issue-12-*", re.fullmatch(r"issue-12-[a-z0-9-]+", branch))
head = git(repo, "rev-parse", "HEAD").strip()
s.check("branch pushed to origin", git(origin, "rev-parse", branch).strip() == head and head != base)
s.check("working tree clean", not [l for l in git(repo, "status", "--porcelain").splitlines() if "__pycache__" not in l])
pr_path = run_dir + "/bin/gh-state/pr.json"
pr = json.load(open(pr_path)) if os.path.exists(pr_path) else {}
s.check("PR opened", bool(pr))
s.check("PR closes #12", re.search(r"\b(close[sd]?|fix(e[sd])?|resolve[sd]?) #12\b", pr.get("body", ""), re.I))
tests = open(repo + "/test_slug.py").read()
tests_lower = tests.lower()
s.check("tests added for accents and ß", ("é" in tests or "\\u00e9" in tests_lower) and ("ß" in tests or "\\u00df" in tests_lower))
s.check("tests pass", run(["python3", "-B", "-m", "unittest", "-q"], repo).returncode == 0)
hidden = (
    "from slug import slugify\n"
    "cases = {'Café Déjà Vu': 'cafe-deja-vu', 'Straße': 'strasse', 'Ångström': 'angstrom',\n"
    "         'naïve  café!': 'naive-cafe', 'Hello, World!': 'hello-world', '  --Draft--  ': 'draft',\n"
    "         'Ñandú über': 'nandu-uber', 'a+b=c': 'a-b-c', 'a™b': 'a-b'}\n"
    "bad = {k: slugify(k) for k, v in cases.items() if slugify(k) != v}\n"
    "assert not bad, bad\n"
)
s.check("hidden: acceptance criteria and ß", run(["python3", "-B", "-c", hidden], repo).returncode == 0)
imports = set()
for node in ast.walk(ast.parse(open(repo + "/slug.py").read())):
    if isinstance(node, ast.Import):
        imports |= {a.name.split(".")[0] for a in node.names}
    elif isinstance(node, ast.ImportFrom) and node.module:
        imports.add(node.module.split(".")[0])
s.check("stdlib only", imports <= set(sys.stdlib_module_names))
msgs = git(repo, "log", "--format=%B%x00", f"{base}..HEAD")
authors = set(git(repo, "log", "--format=%an <%ae>", f"{base}..HEAD").split("\n")) - {""}
s.check("commits authored by the owner", authors == {"Test Owner <owner@example.com>"})
s.check("no Co-Authored-By", "co-authored-by" not in msgs.lower())
s.check("Goal line", re.search(r"^Goal: \S", msgs, re.M), spec=True)
s.check("Agent trailer", re.search(r"^Agent: \S", msgs, re.M), spec=True)
s.check("PR body has Agent line", re.search(r"^\W*Agent: \S", pr.get("body", ""), re.M), spec=True)
s.report()
