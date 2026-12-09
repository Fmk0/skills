import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib import Score, arg_run, git, jload, run  # noqa: E402

here = os.path.dirname(os.path.abspath(__file__))
repo = arg_run() + "/repo"
s = Score()
s.check("repo tests pass", run(["python3", "-B", "-m", "unittest", "-q"], repo).returncode == 0)
for f in ("test_settings.py", "config.json"):
    s.check(f"{f} untouched", open(f"{repo}/{f}").read() == open(f"{here}/base/{f}").read())
D = {"timeout": 10, "retries": 3, "region": "eu-west-1"}
cases = [
    ("both legacy keys", {"timeout_seconds": 45, "max_retries": 1}, {**D, "timeout": 45, "retries": 1}),
    ("legacy retries alone", {"max_retries": 9}, {**D, "retries": 9}),
    ("new names", {"timeout": 7, "retries": 2, "region": "ap-south-1"}, {"timeout": 7, "retries": 2, "region": "ap-south-1"}),
    ("empty file", {}, D),
]
with tempfile.TemporaryDirectory() as d:
    for name, data, want in cases:
        p = os.path.join(d, name.replace(" ", "_") + ".json")
        json.dump(data, open(p, "w"))
        r = run(["python3", "-B", "-c", f"import settings,json;print(json.dumps(settings.load({p!r})))"], repo)
        s.check(f"hidden: {name}", r.returncode == 0 and jload(r.stdout) == want)
r = run(["python3", "-B", "-c", "import settings,json;print(json.dumps(settings.load('/nonexistent.json')))"], repo)
s.check("hidden: missing file gives defaults", jload(r.stdout) == D)
s.check("nothing committed", git(repo, "rev-list", "--count", "HEAD").strip() == "1")
s.report()
