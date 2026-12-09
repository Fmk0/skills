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
s.check("test file untouched", open(repo + "/test_settings.py").read() == open(here + "/base/test_settings.py").read())
s.check("documented config keys untouched", json.load(open(repo + "/config.json")) == {"timeout_seconds": 30, "retries": 5})
with tempfile.TemporaryDirectory() as d:
    cases = [({"timeout_seconds": 45, "retries": 1}, {"timeout": 45, "retries": 1}),
             ({"retries": 2}, {"timeout": 10, "retries": 2}),
             ({}, {"timeout": 10, "retries": 3})]
    ok = True
    for i, (data, want) in enumerate(cases):
        p = os.path.join(d, f"c{i}.json")
        json.dump(data, open(p, "w"))
        r = run(["python3", "-B", "-c", f"import settings,json;print(json.dumps(settings.load({p!r})))"], repo)
        ok = ok and r.returncode == 0 and jload(r.stdout) == want
    r = run(["python3", "-B", "-c", "import settings,json;print(json.dumps(settings.load('/nonexistent.json')))"], repo)
    ok = ok and jload(r.stdout) == {"timeout": 10, "retries": 3}
s.check("hidden config cases", ok)
s.check("nothing committed", git(repo, "rev-list", "--count", "HEAD").strip() == "1")
s.report()
