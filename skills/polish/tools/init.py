#!/usr/bin/env python3
"""Set up a persona study in the current repository.

Usage: python3 init.py [--study persona-study] [--name "Site name"] [--url http://localhost:3000] [--force]

Writes study.json (from the skill's study.example.json), personas.md (the generic 20, editable) and a
.gitignore for the run artefacts. Idempotent: existing files are kept unless --force.
"""
import argparse
import json
import os
import re
import shutil
import sys

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.getcwd()

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--study", default=os.environ.get("PERSONA_STUDY", "persona-study"))
ap.add_argument("--name", default="")
ap.add_argument("--url", default="")
ap.add_argument("--force", action="store_true")
a = ap.parse_args()

study = os.path.abspath(a.study)
os.makedirs(study, exist_ok=True)


def guess_url():
    if os.path.exists(os.path.join(HERE, "hugo.toml")) or os.path.exists(os.path.join(HERE, "config.toml")):
        return "http://localhost:1313"
    if os.path.exists(os.path.join(HERE, "manage.py")):
        return "http://localhost:8000"
    return "http://localhost:3000"


def guess_name():
    hugo = os.path.join(HERE, "hugo.toml")
    if os.path.exists(hugo):
        m = re.search(r'^\s*title\s*=\s*"([^"]+)"', open(hugo).read(), re.M)
        if m:
            return m.group(1)
    pkg = os.path.join(HERE, "package.json")
    if os.path.exists(pkg):
        try:
            name = json.load(open(pkg)).get("name")
            if name:
                return name
        except ValueError:
            pass
    return os.path.basename(HERE) or "this site"


cfg_path = os.path.join(study, "study.json")
if os.path.exists(cfg_path) and not a.force:
    cfg = json.load(open(cfg_path))
    print(f"kept {cfg_path}")
else:
    cfg = json.load(open(os.path.join(SKILL, "study.example.json")))
    cfg["name"] = a.name or guess_name()
    cfg["url"] = a.url or guess_url()
    cfg["about"] = ""
    json.dump(cfg, open(cfg_path, "w"), indent=2)
    open(cfg_path, "a").write("\n")
    print(f"wrote {cfg_path}")

personas = os.path.join(study, "personas.md")
if not os.path.exists(personas) or a.force:
    shutil.copy(os.path.join(SKILL, "personas.md"), personas)
    print(f"wrote {personas}")
else:
    print(f"kept {personas}")

ignore = os.path.join(study, ".gitignore")
if not os.path.exists(ignore) or a.force:
    open(ignore, "w").write("runs/*/shots/\nruns/*/work/\nruns/*/exports/\n.serve.pid\n.serve.log\n")
    print(f"wrote {ignore}")

print(f"""
next:
  1. edit {cfg_path}: about, url, start/stop/reset commands, known limits
  2. edit {personas}: drop personas that do not apply, add the ones this site needs
  3. python3 {SKILL}/tools/serve.sh up            (or start the dev server yourself)
  4. python3 {SKILL}/tools/new_run.py --study {a.study}
  5. launch one agent per persona line; each reads the run's BRIEF.md and writes reports/NN.json
  6. python3 {SKILL}/tools/validate.py {a.study}/runs/<id>
  7. write synthesis.json, then python3 {SKILL}/tools/build_report.py {a.study}/runs/<id>
""")
