"""Per case: the no-skill baseline (none), the first version (old) and the current one (new).

Columns: mean core score, spec checks, mean tokens processed, mean turns.
Verdict, new vs old: new wins if its core score is higher, or equal with mean tokens more than TIE_BAND lower.
A gap inside the band is a tie: identical runs vary 10-20% in tokens (measured), so with 3 runs a smaller gap is noise.
Value, new vs none: does the skill beat no skill at all? Spec checks (features only the new version asks
for) are reported, not counted.
"""
import json
import os
from collections import defaultdict
from statistics import mean

TIE_BAND = 0.10
ARMS = ("none", "old", "new")

rows = [json.loads(l) for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.jsonl")) if l.strip()]
SONNET = ("sonnet",)
for r in rows:  # other models get their own rows: case@model
    r["case"] = r.get("case", r["skill"]) + ("" if r.get("model", "sonnet") in SONNET else "@" + r["model"])
by = defaultdict(list)
for r in rows:
    by[(r["case"], r["arm"])].append(r)


def stats(rs):
    spec = [r["spec"] for r in rs if r.get("spec") and r["spec"] != "0/0"]
    return {
        "n": len(rs),
        "core": mean(r["score"] / r["total"] for r in rs),
        "spec": (sum(int(x.split("/")[0]) for x in spec), sum(int(x.split("/")[1]) for x in spec)),
        "tok": mean(r["tokens"] for r in rs),
        "usd": mean(r.get("cost_usd", 0) for r in rs),
        "turns": mean(r.get("turns", r.get("tool_uses", 0)) for r in rs),
        "errors": sum(bool(r.get("session_error")) for r in rs),
    }


def compare(a, b):
    """Verdict for b against a."""
    if b["core"] != a["core"]:
        return "better (score)" if b["core"] > a["core"] else "WORSE (score)"
    gap = (b["tok"] - a["tok"]) / a["tok"]
    return "tie" if abs(gap) <= TIE_BAND else ("better (tokens)" if gap < 0 else "WORSE (tokens)")


pct = lambda x: f"{x:.0%}"
spec = lambda s: f"{s[0]}/{s[1]}" if s[1] else "-"
ktok = lambda s: f"{s['tok'] / 1000:.0f}" + (f" ${s['usd']:.2f}" if s["usd"] else "")
turns = lambda s: f"{s['turns']:.1f}"
print(f"{'case':<24}{'n':>6}  {'core none/old/new':<19}{'spec old/new':<14}{'ktok $ none/old/new':<36}{'turns':<16}{'new vs old':<17}new vs none")
for case in dict.fromkeys(r["case"] for r in rows):
    st = {arm: stats(by[(case, arm)]) for arm in ARMS if by.get((case, arm))}
    if "old" not in st or "new" not in st:
        continue
    cols = lambda f: "/".join(f(st[a]) if a in st else "-" for a in ARMS)
    n = "/".join(str(st[a]["n"]) for a in ARMS if a in st)
    errs = sum(s["errors"] for s in st.values())
    print(f"{case:<24}{n:>6}  {cols(lambda s: pct(s['core'])):<19}"
          f"{spec(st['old']['spec']) + ' / ' + spec(st['new']['spec']):<14}"
          f"{cols(ktok):<36}{cols(turns):<16}"
          f"{compare(st['old'], st['new']):<17}{compare(st['none'], st['new']) if 'none' in st else '-'}"
          + (f"  ({errs} session errors)" if errs else ""))
