#!/usr/bin/env python3
"""Validate persona reports in a run. Usage: python3 validate.py runs/<id>  (exit 1 on any problem)"""
import glob, json, os, re, sys

run = sys.argv[1] if len(sys.argv) > 1 else sys.exit(__doc__)
if not os.path.isdir(run):
    sys.exit(f"no such run folder: {run}")
expected = set()
pf = os.path.join(run, "personas.md")
if not os.path.exists(pf):
    sys.exit(f"no personas.md in {run}; was it created by new_run.py?")
if os.path.exists(pf):
    expected = {m.group(1) for m in re.finditer(r"^(\d\d) ", open(pf).read(), re.M)}
problems, seen = [], set()
DIMS = ("first_impression", "clarity", "ease", "trust", "would_return")
for f in sorted(glob.glob(os.path.join(run, "reports", "*.json"))):
    name = os.path.basename(f)
    try:
        r = json.load(open(f))
    except Exception as e:
        problems.append(f"{name}: invalid JSON ({e})"); continue
    seen.add(r.get("id"))
    def bad(msg): problems.append(f"{name}: {msg}")
    if r.get("id") != name[:-5]: bad(f"id {r.get('id')!r} does not match the filename")
    for k in ("name", "tagline", "device", "email", "profile_setup", "quote"):
        if not isinstance(r.get(k), str) or not r[k].strip(): bad(f"missing {k}")
    if not (isinstance(r.get("skill"), int) and 1 <= r["skill"] <= 10): bad("skill must be an int 1-10")
    if not (isinstance(r.get("nps"), int) and 0 <= r["nps"] <= 10): bad("nps must be an int 0-10")
    s = r.get("scores", {})
    for d in DIMS:
        if not (isinstance(s.get(d), int) and 1 <= s[d] <= 10): bad(f"scores.{d} must be an int 1-10")
    if len(set(s.get(d) for d in DIMS)) == 1: bad("all five scores identical: not credible")
    j = r.get("journey", [])
    if not 8 <= len(j) <= 16: bad(f"journey has {len(j)} steps, expected 8-16")
    for st in j:
        if not {"step", "ok", "friction", "note"} <= st.keys(): bad(f"journey step missing keys: {st.get('step')}"); break
    for k in ("good", "bad", "wants", "would_remove", "missing"):
        if not isinstance(r.get(k), list): bad(f"{k} must be a list")
    for b in r.get("bugs", []):
        if b.get("severity") not in ("low", "med", "high") or not b.get("title"): bad(f"bad bug entry {b.get('title')!r}")
    for t in r.get("retest", []):
        if "issue" not in t or "still_present" not in t: bad("retest entries need issue + still_present")
missing = sorted(expected - seen)
if missing: problems.append("no report yet for persona(s): " + ", ".join(missing))
print("\n".join(problems) if problems else f"ok: {len(seen)} reports valid")
sys.exit(1 if problems else 0)
