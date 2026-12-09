"""Shared helpers for eval checks. Each check prints one JSON result line."""
import json
import subprocess
import sys


def git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True).stdout


def run(cmd, cwd, **kw):
    """A timeout or a missing binary is a failed run, not a crashed check."""
    try:
        return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=120, **kw)
    except (subprocess.TimeoutExpired, FileNotFoundError) as e:
        return subprocess.CompletedProcess(cmd, 1, "", str(e))


def jload(text):
    try:
        return json.loads(text)
    except ValueError:
        return None


class Score:
    """Shared criteria decide old-vs-new; spec criteria only apply to the new version's own rules."""

    def __init__(self):
        self.shared, self.spec = [], []

    def check(self, name, ok, spec=False):
        (self.spec if spec else self.shared).append((name, bool(ok)))

    def report(self):
        passed = sum(ok for _, ok in self.shared)
        out = {
            "score": passed,
            "total": len(self.shared),
            "failed": [n for n, ok in self.shared if not ok],
            "spec_failed": [n for n, ok in self.spec if not ok],
            "spec": f"{sum(ok for _, ok in self.spec)}/{len(self.spec)}",
        }
        print(json.dumps(out))


def commit_files(repo):
    return set(git(repo, "show", "--name-only", "--format=", "HEAD").split())


def commit_count(repo):
    return int(git(repo, "rev-list", "--count", "HEAD").strip() or 0)


def arg_run():
    return sys.argv[1].rstrip("/")
