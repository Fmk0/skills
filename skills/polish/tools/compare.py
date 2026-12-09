#!/usr/bin/env python3
"""Compare two persona-study runs. Usage: python3 compare.py [--study DIR] [old] [new]  (ids or paths)

With no arguments it compares the last two runs. The same numbers are in the report's Progress tab;
this is the terminal summary, including the issue ledger and the retest tally.
"""
import argparse
import os
import sys

if "--study" in sys.argv:
    _i = sys.argv.index("--study")
    os.environ["PERSONA_STUDY"] = sys.argv[_i + 1]
    del sys.argv[_i:_i + 2]

import history

DIMS = history.DIMS


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--study", default=os.environ.get("PERSONA_STUDY") or os.path.join(os.getcwd(), "persona-study"))
    ap.add_argument("runs", nargs="*", help="[old] [new] run ids or paths")
    a = ap.parse_args(argv)
    history.RUNS = os.path.join(os.path.abspath(a.study), "runs")
    argv = a.runs
    runs = history.collect()
    if len(runs) < 2 and len(argv) < 2:
        sys.exit("need at least two runs, or pass two ids: python3 compare.py <old> <new>")
    if len(argv) >= 2:
        pa, pb = history.resolve(argv[0]), history.resolve(argv[1])
        if not pa or not pb:
            sys.exit("could not find both runs")
        a, b = history.load_run(pa), history.load_run(pb)
        pair = history.collect()
        ia = next((i for i, r in enumerate(pair) if r["path"] == a["path"]), None)
        ib = next((i for i, r in enumerate(pair) if r["path"] == b["path"]), None)
        if ia is None or ib is None or ib < ia:
            sys.exit("runs must be in chronological order and inside runs/")
        runs = pair[ia:ib + 1]
    A, B = runs[-2], runs[-1]
    data = history.summary(runs)
    ch = data["changes"][-1]

    def row(label, fa, fb, fmt="{:7.2f}"):
        a, b = fa(A["metrics"]), fb(B["metrics"])
        d = b - a
        print(f"{label:<20}{fmt.format(a):>12}{fmt.format(b):>12}{d:+9.2f}")

    print(f"{'':<20}{A['id']:>12}{B['id']:>12}{'delta':>9}")
    print(f"{'':<20}{A['date']:>12}{B['date']:>12}")
    print(f"{'gap':<20}{'':>12}{history.gap_label(history.gap_days(A, B)):>12}")
    print(f"{'build':<20}{(A['commit'] or '?'):>12}{(B['commit'] or '?'):>12}  ({B.get('branch') or '?'})")
    print()
    row("NPS (0-10)", lambda m: m["nps"], lambda m: m["nps"])
    for d in DIMS:
        row(history.DIM_LABEL[d], lambda m, d=d: m["dims"][d], lambda m, d=d: m["dims"][d])
    row("issues / persona", lambda m: m["filed"] / m["n"], lambda m: m["filed"] / m["n"])
    row("high / persona", lambda m: m["by_sev"]["high"] / m["n"], lambda m: m["by_sev"]["high"] / m["n"])
    print(f"\nissues filed: {A['metrics']['filed']} -> {B['metrics']['filed']} "
          f"(high {A['metrics']['by_sev']['high']} -> {B['metrics']['by_sev']['high']})")
    print(f"ledger: {len(ch['fixed'])} fixed, {len(ch['new'])} new, {len(ch['regressed'])} regressed, "
          f"{len(ch['gone'])} no longer listed")
    for label, items in (("fixed", ch["fixed"]), ("new", ch["new"]),
                         ("regressed", ch["regressed"]), ("not listed", ch["gone"])):
        for it in items:
            print(f"  {label:<11}{it['id']:<46} {it['title'][:60]}")

    print("\nper persona NPS (same id in both runs):")
    for pid in sorted(set(A["personas"]) & set(B["personas"])):
        old, new = A["personas"][pid].get("nps"), B["personas"][pid].get("nps")
        mark = "  equal" if old == new else ""
        print(f"  {pid} {B['personas'][pid]['name']:<10}{old:>3} -> {new:>3} ({new - old:+d}){mark}")
    missing = sorted(set(A["personas"]) - set(B["personas"]))
    extra = sorted(set(B["personas"]) - set(A["personas"]))
    if missing:
        print("  missing in new run: " + ", ".join(missing))
    if extra:
        print("  new in this run: " + ", ".join(extra))

    fixed_retest, open_retest = [], []
    for r in B["reports"]:
        for t in r.get("retest", []):
            (open_retest if t.get("still_present") else fixed_retest).append(f"{r['id']}: {t.get('issue', '')}")
    if fixed_retest or open_retest:
        print(f"\nretest: {len(fixed_retest)} no longer reproduce, {len(open_retest)} still present")
        for s in fixed_retest:
            print("  fixed  " + s)
        for s in open_retest:
            print("  open   " + s)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
