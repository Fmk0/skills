#!/usr/bin/env python3
"""Export persona-study feedback as a prompt file for an AI agent.

The browser basket in report.html does the same thing by hand. This is the headless path: it reads
runs/<id>/*.json, selects items, and writes the prompt to runs/<id>/exports/, so an autopilot loop
can turn a study into work without a browser.

Usage:
  python3 export.py [--study DIR] runs/<id> --open --high        # open high issues, mode=fix
  python3 export.py runs/<id> --issue install-guide-missing
  python3 export.py runs/<id> --all --kind Theme,Pain point --mode plan
  python3 export.py runs/<id> --regressions --mode investigate --stdout
  python3 export.py runs/<id> --list                             # keys you can pass to --key

Options:
  --study DIR                   study folder (default: ./persona-study)
  --mode fix|investigate|plan   task text (default fix)
  --issue ID[,ID]               stable issue ids (see --list)
  --key KEY[,KEY]               exact catalogue keys
  --kind K[,K]                  restrict to kinds, e.g. Issue,Theme,Roadmap item
  --persona NN[,NN]             restrict to items sourced from a persona
  --open                        issues still open (not fixed, not test-data 'data')
  --high                        only high severity (with --open/--all)
  --all                         every item in the catalogue (respects --kind/--persona)
  --regressions                 issues and personas that regressed since the previous run
  --out FILE                    default runs/<id>/exports/<mode>-<date>.md; '-' prints
  --json[=FILE]                 also write the selected items as JSON
  --stdout                      print instead of writing a file
  --list                        print the catalogue and exit
"""
import argparse
import glob
import json
import os
import re
import signal
import sys

if "--study" in sys.argv:
    _i = sys.argv.index("--study")
    os.environ["PERSONA_STUDY"] = sys.argv[_i + 1]
    del sys.argv[_i:_i + 2]

import exportlib
import history

if hasattr(signal, "SIGPIPE"):
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)

HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = history.RUNS


def split(v):
    out = []
    for s in v or []:
        out += [x.strip() for x in s.split(",") if x.strip()]
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run", nargs="?", help="run id or path (default: newest)")
    ap.add_argument("--study", default=os.environ.get("PERSONA_STUDY") or os.path.join(os.getcwd(), "persona-study"),
                    help="study folder (default: ./persona-study)")
    ap.add_argument("--mode", default="fix", choices=list(exportlib.INSTR))
    ap.add_argument("--issue", action="append", default=[])
    ap.add_argument("--key", action="append", default=[])
    ap.add_argument("--kind", action="append", default=[])
    ap.add_argument("--persona", action="append", default=[])
    ap.add_argument("--open", action="store_true")
    ap.add_argument("--high", action="store_true")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--regressions", action="store_true")
    ap.add_argument("--out")
    ap.add_argument("--json", nargs="?", const="")
    ap.add_argument("--stdout", action="store_true")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args(argv)

    path = history.resolve(a.run) or next(
        (p for p in reversed(sorted(glob.glob(os.path.join(RUNS, "*")))) if os.path.isdir(p)), None)
    run = history.load_run(path) if path else None
    if not run:
        sys.exit("no run found (pass runs/<id>)")
    runs = history.collect(upto=run["path"])
    prev = runs[-2] if len(runs) > 1 else None
    items = exportlib.catalog(run, runs)
    kinds = set(exportlib.parse_kinds(",".join(a.kind)) or [])
    personas = {p.zfill(2) for p in split(a.persona)}
    wanted_ids = set(split(a.issue))
    wanted_keys = set(split(a.key))

    if a.list:
        for it in items:
            print(f"{it['key']:<64} {it['kind']:<15} {it['sev'] or '-':<5} {it['title'][:70]}")
        print(f"\n{len(items)} items. Use --issue <id>, --key <key>, or --open/--all.")
        return 0

    def keep(it):
        if kinds and it["kind"] not in kinds:
            return False
        if personas and not any(re.search(r"persona\s+" + re.escape(p) + r"\b", it["meta"]) for p in personas):
            return False
        return True

    selected = []
    if wanted_ids or wanted_keys:
        for it in items:
            if it["id"] in wanted_ids or it["key"] in wanted_keys or it["key"].split(":", 1)[-1] in wanted_ids:
                selected.append(it)
    if a.open:
        selected += [it for it in items if it["kind"] == "Issue"
                     and it["status"] not in ("fixed", "data") and keep(it)]
    if a.all:
        selected += [it for it in items if keep(it)]
    if a.regressions:
        selected += [it for it in items if it["kind"] == "Regression" and keep(it)]
        selected += [it for it in items if it["kind"] == "Issue" and it["status"] == "regressed" and keep(it)]
    explicit = bool(wanted_ids or wanted_keys or a.open or a.all or a.regressions)
    if not selected and not explicit:
        # a bare invocation means "everything still open", the autopilot default
        selected = [it for it in items if it["kind"] == "Issue"
                    and it["status"] not in ("fixed", "data") and keep(it)]
    if a.high:
        selected = [it for it in selected if it["sev"] == "high"]
    if not selected:
        sys.exit("no items matched; run with --list to see the catalogue")

    # dedupe by key, preserving catalogue order
    seen, picked = set(), []
    for it in items:
        if it in selected and it["key"] not in seen:
            seen.add(it["key"])
            picked.append(it)
    if not picked:
        sys.exit("no items matched; run with --list to see the catalogue")

    text = exportlib.build_prompt(picked, a.mode, run, prev)
    out = a.out
    if a.stdout or out == "-":
        sys.stdout.write(text)
    else:
        if not out:
            os.makedirs(os.path.join(run["path"], "exports"), exist_ok=True)
            out = os.path.join(run["path"], "exports", f"{a.mode}-{run['date'] or run['id']}.md")
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        with open(out, "w") as f:
            f.write(text)
        print(f"wrote {out}: {len(picked)} items, mode {a.mode}, run {run['id']}")
    if a.json is not None:
        jpath = a.json or (os.path.splitext(out)[0] + ".json" if out and out != "-" else "")
        if jpath:
            with open(jpath, "w") as f:
                json.dump({
                    "run": run["id"], "date": run["date"], "commit": run["commit"],
                    "branch": run["branch"], "baseline": prev["id"] if prev else None,
                    "mode": a.mode, "instructions": exportlib.INSTR[a.mode],
                    "items": [{k: it[k] for k in ("kind", "title", "detail", "meta", "id", "sev", "status")}
                              for it in picked],
                }, f, indent=1)
                f.write("\n")
            print(f"wrote {jpath}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
