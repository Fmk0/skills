"""Append one run to results.jsonl.

record.py <skill> <old|new> <model> <check-json> <tokens> <tool_uses> <seconds> [note]
"""
import datetime
import json
import os
import sys

skill, arm, model, check, tokens, tools, secs = sys.argv[1:8]
if arm not in ("old", "new"):
    sys.exit("arm must be old or new; rename superseded rows by hand (new-v1, ...)")
row = {
    "date": datetime.date.today().isoformat(),
    "skill": skill,
    "arm": arm,
    "model": model,
    **json.loads(check),
    "tokens": int(tokens),
    "tool_uses": int(tools),
    "seconds": int(float(secs)),
    "note": sys.argv[8] if len(sys.argv) > 8 else "",
}
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.jsonl"), "a") as f:
    f.write(json.dumps(row) + "\n")
print(json.dumps(row))
