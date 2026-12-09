#!/usr/bin/env python3
"""Scaffold a persona-study run.

Usage: python3 new_run.py [--study persona-study] [--id 2026-11-03] [--prev <run-id>]
                          [--url http://localhost:3000] [--label "after the auth fixes"]

Creates <study>/runs/<id>/ with: BRIEF.md rendered for this run, personas.md, reports/ (agents write
NN.json here), shots/ and work/ (gitignored), retest/NN.txt (issues the previous run found on each
persona's path) and a synthesis.json skeleton. Prints the exact next steps.
"""
import argparse
import datetime
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--study", default=os.environ.get("PERSONA_STUDY", "persona-study"))
ap.add_argument("--id", default=datetime.date.today().isoformat())
ap.add_argument("--date", default="", help="run date (default: the id when it is a date, else today)")
ap.add_argument("--prev", help="baseline run id (default: the newest run with reports)")
ap.add_argument("--url", help="override study.json's url")
ap.add_argument("--label", default="")
a = ap.parse_args()

STUDY = os.path.abspath(a.study)
os.environ["PERSONA_STUDY"] = STUDY
sys.path.insert(0, HERE)
import history

CFG_PATH = os.path.join(STUDY, "study.json")
if not os.path.exists(CFG_PATH):
    sys.exit(f"no {CFG_PATH}; run tools/init.py in the repository first")
CFG = json.load(open(CFG_PATH))
RUNS = os.path.join(STUDY, "runs")


def git(*args):
    try:
        return subprocess.run(["git", "-C", STUDY, *args], capture_output=True, text=True,
                              check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


commit = git("rev-parse", "--short", "HEAD")
branch = git("rev-parse", "--abbrev-ref", "HEAD")
dirty = bool(git("status", "--porcelain", "--untracked-files=no"))

web = a.url or CFG.get("url") or ""
if not web:
    sys.exit("no site URL: set \"url\" in study.json or pass --url")
run = os.path.join(RUNS, a.id)
if os.path.exists(run):
    sys.exit(f"{run} already exists; pick another --id")
try:
    run_date = a.date or datetime.date.fromisoformat(a.id).isoformat()
except ValueError:
    run_date = a.date or datetime.date.today().isoformat()
prev = a.prev or next((r["id"] for r in reversed(history.collect())), None)
for d in ("reports", "shots", "retest", "work"):
    os.makedirs(os.path.join(run, d))

personas_src = os.path.join(STUDY, "personas.md")
if not os.path.exists(personas_src):
    personas_src = os.path.join(SKILL, "personas.md")

brief = open(os.path.join(SKILL, "BRIEF.md")).read()
site = CFG.get("name") or os.path.basename(STUDY)
values = {
    "{{SITE}}": site,
    "{{ABOUT}}": CFG.get("about") or f"{site} is the site under test.",
    "{{URL}}": web,
    "{{DATE}}": run_date,
    "{{RUN}}": run,
    "{{STUDY}}": STUDY,
    "{{TOOLS}}": HERE,
    "{{KNOWN_LIMITS}}": CFG.get("known_limits") or "No known environment limits.",
    "{{SIGNUP}}": CFG.get("signup") or "Create an account only if the persona would; use persona-{NN}@example.com.",
    "{{ADMIN}}": CFG.get("admin") or "not needed for this site",
}
for k, v in values.items():
    brief = brief.replace(k, v)
open(os.path.join(run, "BRIEF.md"), "w").write(brief)
shutil.copy(personas_src, os.path.join(run, "personas.md"))

n_retest = 0
if prev:
    prev_run = history.load_run(os.path.join(RUNS, prev))
    per = {}
    for it in (prev_run["issues"] if prev_run else []):
        if it["status"] in ("fixed", "data"):
            continue
        for pid in it["personas"]:
            per.setdefault(pid.zfill(2), []).append(f"[{it['sev']}] {it['id']} — {it['title']}")
    for pid, items in per.items():
        open(os.path.join(run, "retest", pid + ".txt"), "w").write("\n".join(items) + "\n")
        n_retest += len(items)

json.dump({
    "id": a.id, "date": run_date, "commit": commit, "branch": branch, "dirty": dirty,
    "label": a.label, "prev": prev, "web": web, "site": site,
}, open(os.path.join(run, "run.json"), "w"), indent=1)

json.dump({
    "site": site,
    "title": f"{site} · persona usability review",
    "date": run_date,
    "build": (f"{branch} at {commit}" if commit else ""),
    "headline_html": "", "lede_html": "", "kpi_notes": {}, "top_points": [],
    "good": [], "wanted": [], "remove": [], "missing": [], "not_yet": [],
    "themes": [], "bugs": [], "roadmap": [], "images": [], "method_html": "", "verdict_html": "",
}, open(os.path.join(run, "synthesis.json"), "w"), indent=1)

print(f"""created {run}
  site      {web}
  build     {(branch + ' @ ' + commit) if commit else 'unknown'}{' (working tree dirty)' if dirty else ''}
  baseline  {prev or 'none'}{f' ({n_retest} retest items carried forward)' if prev else ''}

next:
  0. with the site running: python3 {HERE}/scan.py {run}
  1. launch one agent per line of {run}/personas.md; each reads {run}/BRIEF.md plus its line,
     and writes {run}/reports/NN.json (5-7 at a time; relaunch any that get rate-limited)
  2. python3 {HERE}/validate.py {run}
  3. read every report, then fill {run}/synthesis.json (schema in README.md)
  4. copy about four telling screenshots from shots/ to {run}/images/ as JPEG
  5. python3 {HERE}/build_report.py {run}
     node {HERE}/check_report.mjs {run}/report.html
  6. python3 {HERE}/history.py --study {STUDY}
     python3 {HERE}/compare.py --study {STUDY} {prev or '<old-run>'} {a.id}
  7. python3 {HERE}/export.py {run} --open --high   (prompt for an AI agent, no browser)""")
