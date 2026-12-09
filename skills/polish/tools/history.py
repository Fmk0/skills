#!/usr/bin/env python3
"""Cross-run history for the persona study.

Reads every run under runs/ (reports/*.json + synthesis.json + run.json) and produces the numbers the
Progress tab and compare.py need: one row per run, one series per persona, and an issue ledger that
follows a stable issue id from the run that first reported it to the run that fixed or regressed it.

Usage:
  python3 history.py [--study persona-study]                     timeline table for every run
  python3 history.py --json [PATH]       write the aggregate (default runs/history.json)
  python3 history.py --run runs/<id>     one run plus its issue ledger

No caching: every call recomputes from the JSON on disk, which is why a rebuilt report always shows
the latest state of every earlier run.
"""
import argparse
import datetime as dt
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# The study folder lives in the project under test, not next to the tooling. Every tool accepts
# --study (or PERSONA_STUDY) and sets it before importing this module.
STUDY = os.path.abspath(os.environ.get("PERSONA_STUDY") or os.path.join(os.getcwd(), "persona-study"))
RUNS = os.path.join(STUDY, "runs")
DIMS = ("first_impression", "clarity", "ease", "trust", "would_return")
DIM_LABEL = {
    "first_impression": "First impression",
    "clarity": "Clarity",
    "ease": "Ease",
    "trust": "Trust",
    "would_return": "Would return",
}


def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else 0.0


def slug(s):
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", str(s).lower())).strip("-") or "item"


def _date(value):
    try:
        return dt.date.fromisoformat(str(value)[:10])
    except (TypeError, ValueError):
        return None


def _day(run):
    return _date(run.get("date")) or _date(run.get("id"))


def gap_days(a, b):
    """Days from run a to run b, or None when either date is unusable."""
    da, db = _day(a), _day(b)
    return (db - da).days if da and db else None


def gap_label(days):
    if days is None:
        return ""
    if days == 0:
        return "same day"
    return f"{days} day" + ("" if days == 1 else "s")


def resolve(x):
    """Accept a run id or a path."""
    if not x:
        return None
    p = x if os.path.isdir(x) else os.path.join(RUNS, str(x))
    return os.path.abspath(p) if os.path.isdir(p) else None


def _read(path, default=None):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def load_run(path):
    """Load one run folder: metadata, persona reports, synthesis and computed metrics."""
    path = os.path.abspath(path)
    rid = os.path.basename(path.rstrip(os.sep))
    reports = []
    for f in sorted(glob.glob(os.path.join(path, "reports", "*.json"))):
        r = _read(f)
        if isinstance(r, dict):
            reports.append(r)
    reports.sort(key=lambda r: str(r.get("id", "")))
    if not reports:
        return None
    syn = _read(os.path.join(path, "synthesis.json"), {}) or {}
    meta = _read(os.path.join(path, "run.json"), {}) or {}
    cfg = _read(os.path.join(os.path.dirname(os.path.dirname(path)), "study.json"), {}) or {}
    # run.json wins; synthesis.json is the fallback for runs created before run.json existed
    date = meta.get("date") or syn.get("date") or (rid if _date(rid) else "")
    run = {
        "id": rid,
        "path": path,
        "date": date,
        "commit": str(meta.get("commit") or syn.get("commit") or ""),
        "branch": str(meta.get("branch") or syn.get("branch") or ""),
        "dirty": bool(meta.get("dirty")),
        "label": str(meta.get("label") or syn.get("label") or ""),
        "prev": meta.get("prev"),
        "web": meta.get("web", ""),
        "site": str(meta.get("site") or cfg.get("name") or ""),
        "repo": str(cfg.get("repo") or ""),
        "verify": str(cfg.get("verify") or ""),
        "build": str(syn.get("build") or ""),
        "reports": reports,
        "synthesis": syn,
        "personas": {str(r.get("id")): r for r in reports},
    }
    run["metrics"] = metrics(reports)
    run["issues"] = issues(syn)
    return run


def metrics(reports):
    n = len(reports)
    nps = [r.get("nps", 0) for r in reports]
    promoters = sum(1 for v in nps if v >= 9)
    passives = sum(1 for v in nps if 7 <= v <= 8)
    detractors = sum(1 for v in nps if v <= 6)
    dims = {d: mean(r.get("scores", {}).get(d, 0) for r in reports) for d in DIMS}
    filed = [b for r in reports for b in r.get("bugs", [])]
    by_sev = {s: sum(1 for b in filed if b.get("severity") == s) for s in ("high", "med", "low")}
    return {
        "n": n,
        "nps": mean(nps),
        "nps_score": round(100 * (promoters - detractors) / n) if n else 0,
        "promoters": promoters,
        "passives": passives,
        "detractors": detractors,
        "dims": dims,
        "steps": sum(len(r.get("journey", [])) for r in reports),
        "filed": len(filed),
        "by_sev": by_sev,
        "would_remove": sum(1 for r in reports if r.get("would_remove")),
        "accounts": sum(1 for r in reports if r.get("account_created")),
    }


def issues(syn):
    """Stable issue rows from synthesis.json.

    A bug row is [severity, title, who, status, detail] and optionally a sixth element, the stable id.
    Without one the id is derived from the title, so old runs keep working and a title edit is the only
    thing that can break a link.
    """
    rows, used = [], {}
    for b in syn.get("bugs", []) or []:
        if not isinstance(b, (list, tuple)) or len(b) < 5:
            continue
        sev, title, who, status, detail = b[:5]
        iid = str(b[5]).strip() if len(b) > 5 and b[5] else slug(title)
        if iid in used:
            used[iid] += 1
            iid = f"{iid}-{used[iid]}"
        else:
            used[iid] = 1
        rows.append({
            "id": iid,
            "sev": sev,
            "title": str(title),
            "who": str(who),
            "status": str(status),
            "detail": str(detail),
            "personas": [p.zfill(2) for p in re.findall(r"\d+", str(who))],
        })
    return rows


def collect(upto=None):
    """Every run that has reports, oldest first. `upto` stops after that run folder (inclusive)."""
    runs = []
    for p in sorted(glob.glob(os.path.join(RUNS, "*"))):
        if not os.path.isdir(p) or not os.path.isdir(os.path.join(p, "reports")):
            continue
        run = load_run(p)
        if run:
            runs.append(run)
        if upto and os.path.abspath(p) == os.path.abspath(upto):
            break
    # folder names are usually dates, but --id can be free text; order the series by date
    runs.sort(key=lambda r: (str(r.get("date") or ""), r["id"]))
    return runs


def ledger(runs):
    """Follow each issue id across runs, in order, and work out its final state."""
    out = {}
    order = [r["id"] for r in runs]
    for run in runs:
        for it in run["issues"]:
            row = out.setdefault(it["id"], {
                "id": it["id"], "title": it["title"], "runs": {}, "first": run["id"],
                "last": run["id"], "personas": set(), "sev": it["sev"],
            })
            row["runs"][run["id"]] = {"sev": it["sev"], "status": it["status"], "who": it["who"]}
            if it["title"] and row["title"] != it["title"]:
                row["title"] = it["title"]
            row["last"] = run["id"]
            row["sev"] = it["sev"]
            row["personas"].update(it["personas"])
    for row in out.values():
        last = row["runs"].get(order[-1]) if order else None
        statuses = [s["status"] for s in row["runs"].values()]
        if last and last["status"] == "fixed":
            row["state"] = "fixed"
        elif last and last["status"] == "regressed":
            row["state"] = "regressed"
        elif last:
            row["state"] = "open"
        elif "regressed" in statuses:
            row["state"] = "regressed"
        elif "fixed" in statuses:
            row["state"] = "fixed"
        else:
            row["state"] = "gone"
        row["data"] = "data" in statuses
        if row["data"]:
            row["state"] = "data"
        row["personas"] = sorted(row["personas"])
    return sorted(out.values(), key=lambda r: ({"high": 0, "med": 1, "low": 2}.get(r["sev"], 3), r["id"]))


def changes(runs):
    """Per-run changes versus the run before it: fixed, new, regressed issues and score deltas."""
    out = []
    for i, run in enumerate(runs):
        prev = runs[i - 1] if i else None
        info = {"run": run["id"], "prev": prev["id"] if prev else None,
                "gap": gap_days(prev, run) if prev else None,
                "fixed": [], "new": [], "regressed": [], "gone": []}
        if prev:
            a = {it["id"]: it for it in prev["issues"]}
            b = {it["id"]: it for it in run["issues"]}
            for iid, it in b.items():
                if it["status"] == "data":
                    continue
                if iid in a:
                    if it["status"] == "regressed" and a[iid]["status"] != "regressed":
                        info["regressed"].append(it)
                    elif it["sev"] != a[iid]["sev"] and {"low": 0, "med": 1, "high": 2}.get(it["sev"], 0) > \
                            {"low": 0, "med": 1, "high": 2}.get(a[iid]["sev"], 0):
                        info["regressed"].append(it)
                else:
                    info["new"].append(it)
            for iid, it in a.items():
                if it["status"] == "data":
                    continue
                if iid in b:
                    if b[iid]["status"] == "fixed" and it["status"] != "fixed":
                        info["fixed"].append(b[iid])
                elif it["status"] not in ("fixed", "data"):
                    info["gone"].append(it)
        out.append(info)
    return out


def persona_series(runs):
    """{persona id: [{run, date, nps, scores, present}]} across the given runs."""
    series = {}
    for run in runs:
        for pid, r in run["personas"].items():
            series.setdefault(pid, []).append({
                "run": run["id"],
                "date": run["date"],
                "nps": r.get("nps"),
                "scores": r.get("scores", {}),
                "name": r.get("name", ""),
            })
    return series


def regressions(runs):
    """Persona score regressions between the last two runs; used by the report and the exporter."""
    if len(runs) < 2:
        return []
    prev, cur = runs[-2], runs[-1]
    out = []
    for pid, r in cur["personas"].items():
        old = prev["personas"].get(pid)
        if not old:
            continue
        dn = (r.get("nps") or 0) - (old.get("nps") or 0)
        dd = {d: (r.get("scores", {}).get(d) or 0) - (old.get("scores", {}).get(d) or 0) for d in DIMS}
        worst = min(dd.items(), key=lambda kv: kv[1]) if dd else ("clarity", 0)
        if dn <= -2 or worst[1] <= -2:
            out.append({
                "id": "persona-" + str(pid),
                "persona": str(pid),
                "name": r.get("name", ""),
                "prev_run": prev["id"],
                "run": cur["id"],
                "nps": [old.get("nps"), r.get("nps")],
                "dropped": worst[0] if worst[1] <= -2 else "nps",
                "delta": worst[1] if worst[1] <= -2 else dn,
                "detail": (f"NPS {old.get('nps')} -> {r.get('nps')} since {prev['id']}; "
                           f"{DIM_LABEL.get(worst[0], worst[0])} {old.get('scores', {}).get(worst[0])} -> "
                           f"{r.get('scores', {}).get(worst[0])}. Re-check this persona's journey before fixing anything else."),
                "scores": dd,
            })
    return out


def summary(runs):
    """Everything the Progress tab and compare.py need, in one dict."""
    ch = changes(runs)
    rows = []
    for run in runs:
        m = run["metrics"]
        chg = ch[[x["run"] for x in ch].index(run["id"])]
        rows.append({
            "id": run["id"], "date": run["date"], "commit": run["commit"], "branch": run["branch"],
            "dirty": run["dirty"], "label": run["label"],
            "n": m["n"], "nps": round(m["nps"], 2), "nps_score": m["nps_score"],
            "dims": {d: round(v, 2) for d, v in m["dims"].items()},
            "issues": m["by_sev"], "filed": m["filed"], "steps": m["steps"],
            "fixed": len(chg["fixed"]), "new": len(chg["new"]), "regressed": len(chg["regressed"]),
            "gap": chg["gap"],
        })
    led = ledger(runs)
    return {
        "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
        "runs": rows,
        "changes": ch,
        "ledger": [{**r, "personas": r["personas"]} for r in led],
        "personas": persona_series(runs),
        "regressions": regressions(runs),
        "gaps": {
            "average": round(mean([g for g in (c["gap"] for c in ch) if g is not None]), 1)
            if any(c["gap"] is not None for c in ch) else None,
            "last": ch[-1]["gap"] if ch else None,
        },
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--study", default=os.environ.get("PERSONA_STUDY") or os.path.join(os.getcwd(), "persona-study"),
                    help="study folder (default: ./persona-study)")
    ap.add_argument("--json", nargs="?", const="",
                    help="write the aggregate JSON (default runs/history.json)")
    ap.add_argument("--run", help="show one run and its issue ledger")
    ap.add_argument("--retest", metavar="RUN", help="tally the persona retest answers in a run, by issue id")
    a = ap.parse_args(argv)

    global RUNS
    RUNS = os.path.join(os.path.abspath(a.study), "runs")
    if a.json == "":
        a.json = os.path.join(RUNS, "history.json")

    runs = collect()
    if not runs:
        sys.exit("no runs with reports under " + RUNS)
    if a.retest:
        run = load_run(resolve(a.retest) or "")
        if not run:
            sys.exit(f"no such run: {a.retest}")
        by_slug = {slug(it["title"]): it["id"] for it in run["issues"]}
        tally = {}
        for r in run["reports"]:
            for t in r.get("retest", []) or []:
                iid = t.get("id") or by_slug.get(slug(t.get("issue", "")), slug(t.get("issue", "")))
                row = tally.setdefault(iid, {"title": t.get("issue", ""), "present": 0, "absent": 0,
                                             "notes": [], "personas": []})
                if t.get("still_present"):
                    row["present"] += 1
                else:
                    row["absent"] += 1
                if t.get("note"):
                    row["notes"].append(f"{r.get('id')}: {t['note']}")
                row["personas"].append(str(r.get("id")))
        if not tally:
            print(f"{run['id']}: no retest answers in any report")
            return 0
        print(f"{run['id']}: retest tally (suggested status from the personas' answers, not a verdict)")
        for iid, row in sorted(tally.items(), key=lambda kv: (-kv[1]["present"], kv[0])):
            verdict = "fixed" if row["present"] == 0 else "still open"
            print(f"  {iid:<46} {verdict:<11} present {row['present']}/{row['present'] + row['absent']}  "
                  f"personas {','.join(sorted(set(row['personas'])))}")
            for note in row["notes"][:2]:
                print(f"      {note}")
        return 0
    if a.run:
        run = load_run(resolve(a.run) or "")
        if not run:
            sys.exit(f"no such run: {a.run}")
        runs = collect(upto=run["path"])
        m = run["metrics"]
        print(f"{run['id']}  {run['date']}  {run['branch']}{' @ ' + run['commit'] if run['commit'] else ''}")
        print(f"  {m['n']} personas · NPS {m['nps']:.2f} (score {m['nps_score']}) · "
              + " · ".join(f"{DIM_LABEL[d]} {m['dims'][d]:.2f}" for d in DIMS))
        print(f"  {m['filed']} filed issues: {m['by_sev']['high']} high, {m['by_sev']['med']} med, "
              f"{m['by_sev']['low']} low")
        print("\nledger (this run):")
        for it in run["issues"]:
            print(f"  {it['id']:<38} {it['sev']:<4} {it['status']:<12} {it['title']}")
        return 0
    if a.json:
        data = summary(runs)
        with open(a.json, "w") as f:
            json.dump(data, f, indent=1)
            f.write("\n")
        print(f"wrote {a.json}: {len(runs)} runs, {len(data['ledger'])} issues")
        return 0

    hdr = f"{'run':<12}{'date':<12}{'gap':>6}  {'commit':<9}{'NPS':>6}{'clar':>6}{'ease':>6}{'iss':>6}{'fix':>5}{'new':>5}{'reg':>5}"
    print(hdr)
    data = summary(runs)
    for r in data["runs"]:
        g = f"{r['gap']}d" if r["gap"] is not None else "-"
        print(f"{r['id']:<12}{r['date']:<12}{g:>6}  {r['commit'][:8] or '?':<9}"
              f"{r['nps']:6.2f}{r['dims']['clarity']:6.2f}{r['dims']['ease']:6.2f}"
              f"{r['filed']:6d}{r['fixed']:5d}{r['new']:5d}{r['regressed']:5d}")
    avg = data["gaps"]["average"]
    if len(runs) > 1:
        print(f"\n{len(runs)} runs · mean gap {avg} days · last gap {gap_label(data['gaps']['last'])}")
    print(f"open issues: {sum(1 for i in data['ledger'] if i['state'] in ('open', 'regressed') and not i['data'])}"
          f" · fixed: {sum(1 for i in data['ledger'] if i['state'] == 'fixed')}"
          f" · regressed: {sum(1 for i in data['ledger'] if i['state'] == 'regressed')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
