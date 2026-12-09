#!/usr/bin/env python3
"""Build the interactive persona report for one run.

Usage: python3 build_report.py <study>/runs/<run-id> [--lean]

Reads  <run>/reports/*.json   one report per persona (schema in BRIEF.md)
       <run>/synthesis.json   the orchestrator's analysis: headline, themes, issue list, roadmap, method
       <study>/study.json     site name and links (optional)
Writes <run>/report.html      self-contained (inline CSS/JS, images embedded); --lean omits the images
"""
import base64, datetime as dt, glob, io, json, os, sys, html, mimetypes

args = [a for a in sys.argv[1:] if not a.startswith("--")]
if not args:
    sys.exit(__doc__)
RUN = os.path.abspath(args[0])
STUDY_DIR = os.path.dirname(os.path.dirname(RUN))
os.environ.setdefault("PERSONA_STUDY", STUDY_DIR)
import exportlib
import history

try:
    from PIL import Image
except ImportError:
    Image = None

LEAN = "--lean" in sys.argv
OUT = os.path.join(RUN, "report-lean.html" if LEAN else "report.html")
RUN_ID = os.path.basename(RUN.rstrip(os.sep))
CFG = json.load(open(os.path.join(STUDY_DIR, "study.json"))) if os.path.exists(os.path.join(STUDY_DIR, "study.json")) else {}

R = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(RUN, "reports", "*.json")))]
R.sort(key=lambda r: r["id"])
if not R:
    sys.exit(f"no reports in {RUN}/reports")
_syn = os.path.join(RUN, "synthesis.json")
S = json.load(open(_syn)) if os.path.exists(_syn) else {}
SITE = S.get("site") or CFG.get("name") or os.path.basename(STUDY_DIR)
S.setdefault("title", SITE + " \u00b7 persona usability review")
S.setdefault("headline_html", "Persona usability study<br>(synthesis pending)")
S.setdefault("lede_html", "The persona reports are in; the orchestrator has not written <code>synthesis.json</code> yet, so themes, the issue list and the roadmap below are empty.")
S.setdefault("date", "")
S.setdefault("build", "")
S.setdefault("kpi_notes", {})
S.setdefault("top_points", [])
S.setdefault("good", [])
S.setdefault("wanted", [])
S.setdefault("remove", [])
S.setdefault("missing", [])
S.setdefault("not_yet", [])
S.setdefault("themes", [])
S.setdefault("bugs", [])
S.setdefault("roadmap", [])
S.setdefault("images", [])
S.setdefault("method_html", "")

# ---------------------------------------------------------------- cross-run history
# Recomputed on every build from runs/*/reports and runs/*/synthesis.json, so rebuilding a report
# always refreshes the Progress tab and the "since last run" strip.
RUN_META = history.load_run(RUN)
_all_runs = history.collect()
_idx = next((i for i, r in enumerate(_all_runs) if os.path.abspath(r["path"]) == RUN), None)
HIST_RUNS = _all_runs[:_idx + 1] if _idx is not None else ([RUN_META] if RUN_META else [])
HIST = history.summary(HIST_RUNS) if HIST_RUNS else {"runs": [], "changes": [], "ledger": [], "personas": {},
                                                     "regressions": [], "gaps": {"average": None, "last": None}}
PREV_RUN = HIST_RUNS[-2] if len(HIST_RUNS) > 1 else None
SINCE = HIST["changes"][-1] if HIST["changes"] else None
LEDGER = HIST["ledger"]
SERIES = HIST["personas"]
REGRESSIONS = history.regressions(HIST_RUNS)
PREV_METRICS = PREV_RUN["metrics"] if PREV_RUN else None

def esc(s):
    return html.escape(str(s), quote=True)

def img(rel, width=620, quality=62):
    path = os.path.join(RUN, rel)
    if Image is None:
        mime = mimetypes.guess_type(path)[0] or "image/png"
        return f"data:{mime};base64," + base64.b64encode(open(path, "rb").read()).decode()
    im = Image.open(path).convert("RGB")
    im = im.resize((width, int(im.height * width / im.width)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=quality, optimize=True, progressive=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()

# ---------------------------------------------------------------- stats
n = len(R)
mean = lambda xs: sum(xs) / len(xs)
avg_nps = mean([r["nps"] for r in R])
promoters = sum(1 for r in R if r["nps"] >= 9)
passives = sum(1 for r in R if 7 <= r["nps"] <= 8)
detractors = sum(1 for r in R if r["nps"] <= 6)
nps_score = round(100 * (promoters - detractors) / n)
dims = ["first_impression", "clarity", "ease", "trust", "would_return"]
dim_avg = {d: mean([r["scores"][d] for r in R]) for d in dims}
steps = sum(len(r["journey"]) for r in R)
bugs = sum(len(r["bugs"]) for r in R)

def band(skill):
    return "Beginner" if skill <= 3 else ("Intermediate" if skill <= 6 else "Expert")

# ---------------------------------------------------------------- persona payload for JS
personas = []
for r in R:
    personas.append({
        "id": r["id"],
        "name": r["name"],
        "tagline": r["tagline"],
        "skill": r["skill"],
        "band": band(r["skill"]),
        "device": r["device"],
        "nps": r["nps"],
        "scores": r["scores"],
        "quote": r["quote"],
        "setup": r.get("profile_setup", ""),
        "good": r["good"],
        "bad": r["bad"],
        "wants": r["wants"],
        "remove": r["would_remove"],
        "missing": r["missing"],
        "bugs": [{"s": b["severity"], "t": b["title"], "d": b.get("detail", ""), "u": b.get("url", "")} for b in r["bugs"]],
        "journey": [{"s": j["step"], "u": j.get("url", ""), "ok": j.get("ok", True), "f": j.get("friction", 0), "n": j.get("note", "")} for j in r["journey"]],
    })


# ---------------------------------------------------------------- themes / issues / roadmap (from synthesis.json)
def mentions(*needles):
    hits = set()
    for r in R:
        blob = " ".join([r["tagline"]] + r["bad"] + r["wants"] + r["missing"] + r["would_remove"] +
                        [b["title"] + " " + b.get("detail", "") for b in r["bugs"]]).lower()
        if any(x in blob for x in needles):
            hits.add(r["id"])
    return sorted(hits)

THEMES = S["themes"]
for t in THEMES:
    # "hits" in synthesis.json wins; otherwise derive from the needles
    t["hits"] = t.get("hits") or mentions(*t.get("needles", ()))
    t["count"] = len(t["hits"])
THEMES.sort(key=lambda t: -t["count"])
SEV_ORDER = {"high": 0, "med": 1, "low": 2}
BUG_ROWS, _bug_ids = [], {}
for b in S["bugs"]:
    sev, title, who, status, detail = b[:5]
    iid = str(b[5]).strip() if len(b) > 5 and b[5] else exportlib.slug(title)
    if iid in _bug_ids:
        _bug_ids[iid] += 1
        iid = f"{iid}-{_bug_ids[iid]}"
    else:
        _bug_ids[iid] = 1
    BUG_ROWS.append(dict(sev=sev, title=title, who=who, status=status, detail=detail, id=iid))
ROADMAP = [dict(c, items=[tuple(i) for i in (c.get("items") or [])]) for c in S["roadmap"]]


def delta(cur, old, unit="", digits=2):
    """A small coloured delta under a KPI. Empty when there is nothing to compare."""
    if old is None:
        return ""
    d = round(cur - old, digits)
    cls = "flat" if abs(d) < 0.05 else ("up" if d > 0 else "down")
    return f'<div class="dl {cls}">{"+" if d > 0 else ""}{d:.{digits}f}{unit} vs last run</div>'


def persona_delta(pid):
    if len(HIST_RUNS) < 2:
        return ""
    cur = HIST_RUNS[-1]["personas"].get(pid)
    old = HIST_RUNS[-2]["personas"].get(pid)
    if not cur or not old:
        return ""
    d = cur.get("nps", 0) - old.get("nps", 0)
    if d == 0:
        return ""
    cls = "up" if d > 0 else "down"
    return (f'<span class="pdelta {cls}" title="NPS {old.get("nps")} in {HIST_RUNS[-2]["id"]} → '
            f'{cur.get("nps")} in {HIST_RUNS[-1]["id"]}">{"+" if d > 0 else ""}{d}</span>')


def spark(pid):
    pts = SERIES.get(pid, [])
    if len(pts) < 2:
        return '<span class="tiny muted">first run</span>'
    W, H, P = 72, 20, 3
    xs = [P + i * (W - 2 * P) / (len(pts) - 1) for i in range(len(pts))]
    ys = [H - P - (p["nps"] or 0) / 10 * (H - 2 * P) for p in pts]
    d = (pts[-1]["nps"] or 0) - (pts[-2]["nps"] or 0)
    col = "var(--green)" if d > 0 else ("var(--red)" if d < 0 else "var(--muted)")
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys))
    tips = "".join(f'<title>{esc(p["run"])}: NPS {p["nps"]}</title>' for p in pts)
    return (f'<svg class="spark" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="NPS over {len(pts)} runs">'
            f'{tips}<polyline points="{line}" fill="none" stroke="{col}" stroke-width="1.6" '
            f'stroke-linecap="round" stroke-linejoin="round"/>'
            f'<circle cx="{xs[-1]:.1f}" cy="{ys[-1]:.1f}" r="2.4" fill="{col}"/></svg>')

# ---------------------------------------------------------------- html
CSS = r"""
:root{--bg:#0a0c0f;--panel:#11151b;--panel2:#151b23;--line:#242c38;--text:#e8ebf1;--muted:#98a2b3;
--accent:#e23b47;--accent2:#ff6b74;--green:#3ecf8e;--amber:#f2b040;--red:#ef5350;--blue:#5aa9e6;--radius:14px}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:radial-gradient(1200px 600px at 80% -10%,rgba(226,59,71,.14),transparent 60%),var(--bg);
color:var(--text);font:15px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,Roboto,Helvetica,Arial,sans-serif;
-webkit-font-smoothing:antialiased}
h1,h2,h3,h4{line-height:1.15;margin:0;letter-spacing:-.02em}
h1{font-size:clamp(30px,4.4vw,52px);font-weight:800}
h2{font-size:clamp(22px,2.6vw,32px);font-weight:800}
h3{font-size:18px;font-weight:700}
a{color:var(--accent2);text-decoration:none}
.wrap{max-width:1200px;margin:0 auto;padding:0 22px}
.mono{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
.muted{color:var(--muted)}
.small{font-size:13px}
.tiny{font-size:12px}
/* top bar */
.top{position:sticky;top:0;z-index:50;background:rgba(10,12,15,.9);backdrop-filter:blur(14px);border-bottom:1px solid var(--line)}
.top .wrap{display:flex;align-items:center;gap:18px;height:58px}
.brand{display:flex;align-items:center;gap:10px;font-weight:800;letter-spacing:.02em;white-space:nowrap}
.brand .dot{width:9px;height:9px;border-radius:50%;background:var(--accent);box-shadow:0 0 18px var(--accent)}
.tabs{display:flex;gap:4px;margin-left:auto;overflow-x:auto;scrollbar-width:none}
.tabs button{background:none;border:0;color:var(--muted);font:inherit;font-size:14px;padding:8px 12px;border-radius:9px;cursor:pointer;white-space:nowrap}
.tabs button:hover{color:var(--text);background:#171d26}
.tabs button.on{color:#fff;background:#1d242e;box-shadow:inset 0 -2px 0 var(--accent)}
/* hero */
.hero{padding:56px 0 18px}
.kicker{color:var(--accent2);font-weight:700;letter-spacing:.12em;font-size:12px;text-transform:uppercase}
.lede{font-size:clamp(16px,1.6vw,19px);color:#c3cad6;max-width:860px;margin:16px 0 0}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:26px 0 6px}
.kpi{background:linear-gradient(180deg,var(--panel2),var(--panel));border:1px solid var(--line);border-radius:var(--radius);padding:16px 16px 14px}
.kpi .v{font-size:30px;font-weight:800;letter-spacing:-.03em}
.kpi .l{color:var(--muted);font-size:12px;text-transform:uppercase;letter-spacing:.1em;margin-top:4px}
.kpi .s{font-size:12px;color:#8b95a5;margin-top:6px}
.kpi.bad .v{color:var(--red)} .kpi.warn .v{color:var(--amber)} .kpi.good .v{color:var(--green)}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:22px}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.grid3{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
section.view{display:none;padding:10px 0 70px}
section.view.on{display:block}
.sectionhead{display:flex;align-items:baseline;gap:12px;margin:34px 0 14px}
.sectionhead h2{font-size:22px}
.sectionhead .count{color:var(--muted);font-size:14px}
.note{background:#0f141a;border:1px solid var(--line);border-left:3px solid var(--amber);border-radius:10px;padding:12px 14px;color:#c8d0dc;font-size:13.5px}
.note.info{border-left-color:var(--blue)}
.note.good{border-left-color:var(--green)}
.note.bad{border-left-color:var(--red)}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0}
.chip{background:#151b23;border:1px solid var(--line);color:#c6ceda;border-radius:999px;padding:6px 12px;font-size:13px;cursor:pointer}
.chip.on{background:var(--accent);border-color:var(--accent);color:#fff;font-weight:600}
.chip.static{cursor:default}
input.search{background:#0e1218;border:1px solid var(--line);color:var(--text);border-radius:10px;padding:9px 12px;font:inherit;font-size:14px;min-width:260px}
/* persona cards */
.pgrid{display:grid;grid-template-columns:repeat(2,1fr);gap:14px}
.pcard{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:18px;display:flex;flex-direction:column;gap:10px}
.pcard.hidden{display:none}
.phead{display:flex;align-items:center;gap:12px}
.avatar{width:42px;height:42px;border-radius:50%;display:grid;place-items:center;font-weight:800;color:#fff;flex:0 0 42px;font-size:15px}
.pname{font-weight:800;font-size:17px}
.ptag{font-size:12.5px;color:var(--muted)}
.pnps{margin-left:auto;text-align:right}
.pnps .n{font-size:24px;font-weight:800;line-height:1}
.pnps .t{font-size:10.5px;color:var(--muted);text-transform:uppercase;letter-spacing:.08em}
.quote{border-left:2px solid var(--accent);padding-left:12px;color:#cbd3df;font-style:italic;font-size:14px}
.bars{display:grid;grid-template-columns:repeat(5,1fr);gap:8px}
.bar .lab{font-size:10px;color:var(--muted);text-transform:uppercase;letter-spacing:.06em;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.bar .tr{height:5px;background:#1e2530;border-radius:3px;margin-top:4px;overflow:hidden}
.bar .fl{height:100%;border-radius:3px;background:linear-gradient(90deg,var(--accent),var(--accent2))}
.pcard details{border-top:1px solid var(--line);padding-top:8px}
.pcard summary{cursor:pointer;color:#aab4c2;font-size:13px;font-weight:600}
.jrow{display:grid;grid-template-columns:1fr auto;gap:8px;border-bottom:1px dashed #1d2530;padding:7px 0;font-size:12.8px}
.jrow .st{font-weight:600;color:#dfe5ee}
.jrow .u{color:#7f8b9b;font-size:11px}
.jrow .f{font-size:11px;white-space:nowrap}
.pill{display:inline-block;font-size:10.5px;letter-spacing:.05em;text-transform:uppercase;padding:2px 8px;border-radius:999px;font-weight:700}
.pill.high{background:#3a1417;color:#ff8d94;border:1px solid #6b2228}
.pill.med{background:#3a2c10;color:#f4c46a;border:1px solid #6b5220}
.pill.low{background:#122a22;color:#78dbae;border:1px solid #1f5242}
.pill.verified{background:#122334;color:#7db9e8;border:1px solid #22496b}
.pill.data{background:#241a33;color:#c1a3f0;border:1px solid #453066}
.pill.intermittent{background:#33260f;color:#f0bd63;border:1px solid #5e481c}
/* themes */
.tcard{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:20px;margin-bottom:12px}
.tcard .th{display:flex;gap:12px;align-items:flex-start}
.tcard h3{font-size:19px}
.tcount{margin-left:auto;white-space:nowrap;background:#1c2430;border:1px solid #2b3543;border-radius:999px;padding:4px 11px;font-size:12px;color:#c7d0dc;font-weight:700}
.tbody{color:#c2cad6;margin:10px 0 0}
.tfix{margin-top:12px;background:#0f1a15;border:1px solid #1d3a2c;border-radius:10px;padding:10px 12px;font-size:13.5px;color:#bfe9d5}
.tfix b{color:#8fe7bd}
details.quotes{margin-top:10px}
details.quotes summary{cursor:pointer;color:#9fb0c4;font-size:13px}
.qlist{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}
.q{background:#161d26;border:1px solid #232c38;border-radius:999px;padding:3px 10px;font-size:12px;color:#b9c3d1}
/* bugs */
table{width:100%;border-collapse:collapse;font-size:13.5px}
th,td{text-align:left;padding:10px 12px;border-bottom:1px solid #1b222c;vertical-align:top}
th{color:#8f9aab;font-size:11px;text-transform:uppercase;letter-spacing:.09em;font-weight:600;background:#0d1116}
tr.hidden{display:none}
td.t{font-weight:600;color:#e6ebf2}
td .who{color:#8d98a8;font-size:12px}
/* roadmap */
.road{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;align-items:start}
.rcol{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:16px}
.rcol.p0{border-top:3px solid var(--red)} .rcol.p1{border-top:3px solid var(--amber)} .rcol.p2{border-top:3px solid var(--blue)}
.rcol h3{font-size:15px;text-transform:uppercase;letter-spacing:.08em;color:#aeb9c8}
.ritem{border-top:1px solid #1c2531;padding:12px 0 4px}
.ritem:first-of-type{border-top:0}
.ritem .rt{font-weight:700;font-size:14.5px;display:flex;gap:8px;align-items:center}
.ritem .rd{color:#aab4c2;font-size:13px;margin-top:4px}
.ritem .rm{color:#7f8b9b;font-size:11.5px;margin-top:6px}
.eff{font-size:10px;border:1px solid #33404f;border-radius:5px;padding:1px 5px;color:#9fb0c4;font-weight:700}
/* misc */
.two{display:grid;grid-template-columns:1.05fr .95fr;gap:16px}
ul.clean{margin:8px 0 0;padding-left:18px} ul.clean li{margin:7px 0;color:#c6ceda}
ul.clean li b{color:#fff}
.imgcard{background:var(--panel);border:1px solid var(--line);border-radius:12px;overflow:hidden;margin:14px 0}
.imgcard img{display:block;width:100%;height:auto}
.imgcard .cap{padding:10px 13px;font-size:12.5px;color:#9aa5b5;border-top:1px solid var(--line)}
.footer{margin-top:40px;padding:22px 0 60px;border-top:1px solid var(--line);color:#7c8696;font-size:12.5px}
.legend{display:flex;flex-wrap:wrap;gap:14px;color:#93a0b1;font-size:12px;margin-top:10px}
.legend span{display:flex;align-items:center;gap:6px}
.sw{width:10px;height:10px;border-radius:3px;display:inline-block}
/* progress and deltas */
.dl{font-size:11px;margin-top:4px;font-weight:600}
.dl.up,.pdelta.up,.cell-delta.up,.kpi-delta.up{color:var(--green)}
.dl.down,.pdelta.down,.cell-delta.down,.kpi-delta.down{color:var(--red)}
.dl.flat,.pdelta.flat,.cell-delta.flat,.kpi-delta.flat{color:var(--muted)}
.pdelta{font-size:12px;font-weight:700;margin-left:6px;vertical-align:3px}
.spark{display:block;margin:4px 0 0 auto}
.since{background:linear-gradient(180deg,#111a21,#0f141a);border:1px solid #1f3a30;border-left:3px solid var(--green);border-radius:12px;padding:14px 16px;margin:18px 0 0}
.sincehead{display:flex;gap:10px;align-items:center;flex-wrap:wrap;font-size:14px}
.kpi-delta{margin-left:auto;font-size:13px;font-weight:800;background:#0d1a15;border:1px solid #1c3a2c;border-radius:999px;padding:3px 10px}
.chartlegend{display:flex;flex-wrap:wrap;gap:14px;margin:4px 0 8px}
.srtog{display:flex;align-items:center;gap:6px;font-size:12px;color:#b9c3d1;cursor:pointer;user-select:none}
svg.trend{width:100%;height:auto;background:#0d1116;border:1px solid var(--line);border-radius:12px}
svg.trend .grid{stroke:#1b232d;stroke-width:1}
svg.trend .axis{fill:#7c8798;font-size:10.5px;font-family:ui-monospace,monospace}
svg.trend .sr circle{stroke:#0d1116;stroke-width:1}
#runtable td,#personatable td,#ledgertable td{padding:8px 10px}
#runtable tr.now td{background:#141e26}
#runtable tr.now td:first-child{box-shadow:inset 3px 0 0 var(--accent)}
.iid{display:inline-block;margin-left:8px;font:11px ui-monospace,monospace;color:#6f7d8e;background:#141a22;border:1px solid #232d3a;border-radius:5px;padding:1px 6px;vertical-align:1px;font-weight:500;max-width:100%;overflow:hidden;text-overflow:ellipsis}
.baseline{padding:16px 20px}
.bl-row{display:grid;grid-template-columns:130px 1fr 46px;gap:10px;align-items:center;margin:8px 0}
.bl-lab{font-size:12.5px;color:#b9c3d1}
.bl-tr{height:8px;background:#1e2530;border-radius:4px;overflow:hidden}
.bl-fl{height:100%;border-radius:4px}
.bl-val{font-size:12px;color:#c6ceda;text-align:right}
#runtable td:nth-child(2),#runtable td:nth-child(3),#ledgertable td:nth-child(3),#ledgertable td:nth-child(4){white-space:nowrap}
#runtable th,#ledgertable th{white-space:nowrap}
.lt{display:inline-grid;place-items:center;width:20px;height:20px;border-radius:6px;font:11px ui-monospace,monospace;font-weight:700;border:1px solid #2b3644;background:#151c25;color:#aab6c6}
.lt.ok{background:#122334;border-color:#22496b;color:#7db9e8}
.lt.rep{background:#1a2029;border-color:#2b3644;color:#9aa6b6}
.lt.fix{background:#122a22;border-color:#1f5242;color:#78dbae}
.lt.reg{background:#3a1417;border-color:#6b2228;color:#ff8d94}
.lt.dat{background:#241a33;border-color:#453066;color:#c1a3f0}
.ctr{text-align:center}
.cell-delta{display:block;font-size:10px;font-weight:700;line-height:1.1}
.pill.open{background:#122334;color:#7db9e8;border:1px solid #22496b}
.pill.fixed{background:#122a22;color:#78dbae;border:1px solid #1f5242}
.pill.regressed{background:#3a1417;color:#ff8d94;border:1px solid #6b2228}
.pill.reported{background:#1a2029;color:#aab6c6;border:1px solid #2b3644}
.pill.gone{background:#1a2029;color:#8b95a5;border:1px solid #2b3644}
.linkish{background:none;border:0;color:var(--accent2);font:inherit;font-weight:700;cursor:pointer;padding:0}
body:has(#basket.on) .footer{padding-bottom:90px}
@media(max-width:960px){.kpis{grid-template-columns:repeat(2,1fr)}.pgrid,.grid2,.grid3,.road,.two{grid-template-columns:1fr}
.top .wrap{height:auto;padding:10px 16px;flex-wrap:wrap}.tabs{margin-left:0;width:100%;flex-wrap:wrap;gap:2px}
.tabs button{font-size:13px;padding:7px 9px}.hero{padding-top:28px}h1{font-size:30px}}
@media(max-width:520px){.kpis{grid-template-columns:1fr 1fr}.kpi .v{font-size:24px}.wrap{padding:0 14px}
.chip{font-size:12px;padding:5px 10px}input.search{min-width:0;width:100%}}
@media print{.top{position:static}.tabs{display:none}section.view{display:block!important;page-break-before:always}}
"""

def bars(scores):
    out = []
    for k in dims:
        v = scores[k]
        out.append(f'<div class="bar" title="{k}: {v}/10"><div class="lab">{k.replace("_"," ")}</div>'
                   f'<div class="tr"><div class="fl" style="width:{v*10}%"></div></div></div>')
    return "".join(out)

COLORS = ["#e23b47", "#5aa9e6", "#3ecf8e", "#f2b040", "#b07cf0", "#ef7c6a", "#4fd1c5", "#c0a15a"]

PICKS = []
METAS = []

def pk(kind, title, detail="", meta="", id="", sev="", status=""):
    """A checkbox that puts one reported item in the AI-export basket (see PICK_JS)."""
    PICKS.append(dict(kind=kind, title=title, detail=detail, meta=meta, id=id, sev=sev, status=status))
    return f'<input type="checkbox" class="pick" aria-label="Select for the AI export" data-pick="{len(PICKS) - 1}">'

def plist(label, items, p, kind):
    if not items:
        return ""
    meta = f"persona {p['id']} {p['name']} (skill {p['skill']}/10, {p['device'].split(',')[0]})"
    if meta not in METAS:
        METAS.append(meta)
    # plain items carry only a kind and a meta index; the title is the <li> text, so nothing is stored twice
    box = f'<input type="checkbox" class="pick" aria-label="Select for the AI export" data-k="{esc(kind)}" data-m="{METAS.index(meta)}">'
    lis = "".join(f"<li>{box}{esc(x)}</li>" for x in items)
    return ('<div><div class="tiny muted" style="text-transform:uppercase;letter-spacing:.08em">' + label +
            '</div><ul class="clean small pl">' + lis + '</ul></div>')

def persona_card(i, p):
    color = COLORS[i % len(COLORS)]
    initial = p["name"][0].upper()
    nps_class = "high" if p["nps"] <= 4 else ("med" if p["nps"] <= 6 else "low")
    journey = "".join(
        f'<div class="jrow"><div><div class="st">{esc(j["s"])}</div><div class="u mono">{esc(j["u"])}</div>'
        f'<div class="small muted">{esc(j["n"])}</div></div>'
        f'<div class="f">{"✔" if j["ok"] else "✖"} <span class="muted">friction</span> {j["f"]}/3</div></div>'
        for j in p["journey"])
    who = f"persona {p['id']} {p['name']}"
    bugs = "".join(f'<div class="jrow"><div>{pk("Bug", b["t"], b["d"], "severity " + b["s"] + "; url " + b["u"] + "; " + who)}<span class="pill {b["s"]}">{b["s"]}</span> '
                   f'<span style="font-weight:600">{esc(b["t"])}</span><div class="small muted">{esc(b["d"])}</div></div>'
                   f'<div class="f mono tiny">{esc(b["u"])}</div></div>' for b in p["bugs"])
    return f"""
<div class="pcard" data-band="{p['band']}" data-device="{esc(p['device'].lower())}" data-text="{esc((p['name']+' '+p['tagline']+' '+' '.join(p['bad'])+' '+' '.join(p['wants'])).lower())}">
  <div class="phead">
    <div class="avatar" style="background:linear-gradient(135deg,{color},#1b2430)">{initial}</div>
    <div><div class="pname">{esc(p['name'])} <span class="small muted">#{p['id']}</span></div>
    <div class="ptag">{esc(p['tagline'])}</div></div>
    <div class="pnps"><div class="n" style="color:{'var(--red)' if p['nps']<=4 else ('var(--amber)' if p['nps']<=6 else 'var(--green)')}">{p['nps']}{persona_delta(p['id'])}</div><div class="t">NPS</div>{spark(p['id'])}</div>
  </div>
  <div><span class="chip static">Skill {p['skill']}/10 · {p['band']}</span> <span class="chip static">{esc(p['device'].split(',')[0])}</span></div>
  <div class="bars">{bars(p['scores'])}</div>
  <div class="quote">“{esc(p['quote'])}”</div>
  <div class="small"><b style="color:#dfe6ef">Setup:</b> <span class="muted">{esc(p['setup'])}</span></div>
  <details><summary>Journey ({len(p['journey'])} steps) · {len(p['bugs'])} bugs · what they liked / want / would remove</summary>
    <div style="margin-top:10px">{journey}</div>
    <div class="grid3" style="margin-top:12px">
      {plist('Pain points', p['bad'], p, 'Pain point')}
      {plist('Wants', p['wants'], p, 'Request')}
      {plist('Would remove', p['remove'], p, 'Removal request')}
      {plist('Missing for them', p['missing'], p, 'Missing feature')}
      {plist('Liked (keep)', p['good'], p, 'Keep as is')}
    </div>
    <div style="margin-top:12px"><div class="tiny muted" style="text-transform:uppercase;letter-spacing:.08em">Bugs they filed</div>{bugs}</div>
  </details>
</div>"""

def theme_card(t):
    who = "".join(f'<span class="q">{esc(x)}</span>' for x in t["hits"])
    fix = t.get("fix", "")
    return f"""
<div class="tcard">
  <div class="th"><div><h3>{pk('Theme', t['title'], t['body'] + ' Suggested fix: ' + fix, 'reported by ' + str(t['count']) + ' of ' + str(n) + ' personas (' + ', '.join(t['hits']) + ')')}{esc(t['title'])}</h3><div class="small muted">Independently reported by {t['count']} of {n} personas</div></div>
  <div class="tcount">{t['count']}/{n} personas</div></div>
  <p class="tbody">{esc(t['body'])}</p>
  <div class="tfix"><b>Fix:</b> {esc(fix)}</div>
  <details class="quotes"><summary>Which personas hit it</summary><div class="qlist">{who}</div></details>
</div>"""

def bug_row(b, idx):
    st = b["status"]
    return f"""<tr data-sev="{b['sev']}" data-status="{st}" data-text="{esc((b['title']+' '+b['detail']+' '+b['id']).lower())}">
<td><span class="pill {b['sev']}">{b['sev']}</span></td>
<td class="t">{pk('Issue', b['title'], b['detail'], 'personas ' + b['who'], b['id'], b['sev'], b['status'])}{esc(b['title'])}<span class="iid">{esc(b['id'])}</span><div class="small muted" style="font-weight:400;margin-top:4px">{esc(b['detail'])}</div></td>
<td><span class="who">personas</span><div class="mono small">{esc(b['who'])}</div></td>
<td><span class="pill {st}">{st}</span></td></tr>"""

def roadmap_col(col):
    pri = str(col.get("pri", "P?"))
    items = "".join(f"""<div class="ritem"><div class="rt">{pk('Roadmap item', t, d, 'effort ' + e + '; success measure: ' + m + '; priority ' + pri)}{esc(t)} <span class="eff">{e}</span></div>
<div class="rd">{esc(d)}</div><div class="rm">Success: {esc(m)}</div></div>""" for t, d, e, m in col["items"])
    return f"""<div class="rcol {pri.lower()}"><h3>{pri} · {esc(col.get('when', ''))}</h3>
<div class="small muted" style="margin:4px 0 8px">{esc(col.get('label', ''))}</div>{items}</div>"""


# ---------------------------------------------------------------- Progress tab
TREND = [("nps", "NPS", "#e23b47", 2.4), ("clarity", "Clarity", "#5aa9e6", 1.5),
         ("ease", "Ease", "#3ecf8e", 1.5), ("first_impression", "First impression", "#f2b040", 1.2),
         ("trust", "Trust", "#b07cf0", 1.2), ("would_return", "Would return", "#4fd1c5", 1.2)]
DOT_CLASS = {"verified": "ok", "reported": "rep", "fixed": "fix", "regressed": "reg", "data": "dat"}


def progress_timeline():
    rows = []
    for r in HIST["runs"]:
        now = r["id"] == RUN_ID
        gap = "first run" if r["gap"] is None else history.gap_label(r["gap"])
        commit = esc(r["commit"][:8]) if r["commit"] else "—"
        label = f'<div class="tiny muted">{esc(r["label"])}</div>' if r["label"] else ""
        if HIST["runs"] and r["n"] != HIST["runs"][0]["n"]:
            label += f'<div class="tiny" style="color:var(--amber)">{r["n"]} personas</div>'
        branch = f'<div class="tiny muted mono">{esc(r["branch"])}</div>' if r["branch"] else ""
        iss = r["issues"]
        rows.append(f"""<tr class="{'now' if now else ''}">
<td><b>{esc(r['id'])}</b>{label}</td><td class="mono tiny">{esc(r['date'])}</td><td class="small">{gap}</td>
<td class="mono tiny">{commit}{branch}</td>
<td class="mono"><b>{r['nps']:.2f}</b><div class="tiny muted">NPS {r['nps_score']}</div></td>
<td class="mono">{r['dims']['clarity']:.2f}</td><td class="mono">{r['dims']['ease']:.2f}</td>
<td class="mono tiny">{iss['high']}/{iss['med']}/{iss['low']}<div class="tiny muted">{r['filed']} filed</div></td>
<td class="mono tiny">{r['fixed'] or '—'}</td><td class="mono tiny">{r['new'] or '—'}</td>
<td class="mono tiny">{r['regressed'] or '—'}</td></tr>""")
    gaps = [r["gap"] for r in HIST["runs"] if r["gap"] is not None]
    mean_gap = f"{sum(gaps) / len(gaps):.1f}" if gaps else "—"
    last = HIST["runs"][-1] if HIST["runs"] else None
    _ld = history._date((last or {}).get("date") or (last or {}).get("id"))
    _age = (dt.date.today() - _ld).days if _ld else None
    age = (" · last report today" if _age == 0 else
           (f" · last report {_age} day{'s' if _age != 1 else ''} ago" if _age and _age > 0 else
            (" · last report is dated in the future" if _age is not None and _age < 0 else "")))
    if len(HIST["runs"]) == 1:
        tail = "1 full report · no gap yet; the next run adds a second date and a delta"
    else:
        tail = (f"{len(HIST['runs'])} full reports · mean gap {mean_gap} days between runs · "
                f"last gap {history.gap_label(HIST['gaps'].get('last'))}")
    tail += age + " · dates are when the study was run, not when the report was written"
    return f"""<div class="panel" style="padding:0;overflow:auto">
<table id="runtable"><thead><tr><th>Run</th><th>Date</th><th>Since previous</th><th>Build</th><th>NPS</th>
<th>Clarity</th><th>Ease</th><th>Issues H/M/L</th><th>Fixed</th><th>New</th><th>Regressed</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div>
<div class="small muted" style="margin-top:8px">{tail}.</div>"""


def progress_chart():
    runs = HIST["runs"]
    if not runs:
        return '<p class="muted">No runs yet.</p>'
    if len(runs) == 1:
        r = runs[0]
        rows = []
        for key, label, col, _w in TREND:
            v = r["nps"] if key == "nps" else r["dims"].get(key, 0)
            rows.append(f'<div class="bl-row"><div class="bl-lab">{esc(label)}</div>'
                        f'<div class="bl-tr"><div class="bl-fl" style="width:{v * 10:.1f}%;background:{col}"></div></div>'
                        f'<div class="bl-val mono">{v:.2f}</div></div>')
        return (f'<div class="panel baseline"><div class="small muted" style="margin-bottom:10px">'
                f'The first run is the baseline. A second run turns these bars into lines with a delta.</div>'
                f'{"".join(rows)}</div>')
    W, H, L, R, T, B = 940, 250, 36, 64, 16, 42
    step = (W - L - R) / (len(runs) - 1)

    def X(i):
        return L + step * i

    def Y(v):
        return T + (H - T - B) * (1 - max(0, min(10, v)) / 10)

    out = [f'<svg class="trend" viewBox="0 0 {W} {H}" role="img" aria-label="Scores over {len(runs)} runs">']
    for v in range(0, 11, 2):
        out.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="grid"/>')
        out.append(f'<text x="{L - 8}" y="{Y(v) + 4:.1f}" class="axis" text-anchor="end">{v}</text>')
    for i, r in enumerate(runs):
        label = r["date"] or r["id"]
        anchor = "start" if i == 0 else ("end" if i == len(runs) - 1 else "middle")
        out.append(f'<text x="{X(i):.1f}" y="{H - B + 18}" class="axis" text-anchor="{anchor}">{esc(label)}</text>')
    for key, label, col, wd in TREND:
        pts = [(X(i), Y(r["nps"] if key == "nps" else r["dims"].get(key, 0))) for i, r in enumerate(runs)]
        poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        out.append(f'<g class="sr" data-series="{key}"><polyline points="{poly}" fill="none" stroke="{col}" '
                   f'stroke-width="{wd}" stroke-linecap="round" stroke-linejoin="round"/>')
        for (x, y), r in zip(pts, runs):
            val = r["nps"] if key == "nps" else r["dims"].get(key, 0)
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{3 if key == "nps" else 2.2}" fill="{col}">'
                       f'<title>{esc(r["id"])} · {label} {val:.2f}</title></circle>')
        out.append('</g>')
    out.append('</svg>')
    legend = "".join(f'<label class="srtog"><input type="checkbox" data-series="{k}" checked>'
                     f'<i class="sw" style="background:{c}"></i>{esc(lab)}</label>' for k, lab, c, _ in TREND)
    return f'<div class="chartlegend">{legend}</div>{"".join(out)}'


def progress_since():
    if not PREV_RUN:
        return ('<div class="note info"><b>This is the first full report in the series.</b> The next run '
                'will show a delta here: dates and gap, NPS and score changes, issues fixed and new, and '
                'any persona that regressed.</div>')
    ch = SINCE or {"fixed": [], "new": [], "regressed": [], "gone": []}
    cur, old = HIST_RUNS[-1], PREV_RUN
    dn = cur["metrics"]["nps"] - old["metrics"]["nps"]
    dims_delta = " · ".join(f"{history.DIM_LABEL[d]} {cur['metrics']['dims'][d] - old['metrics']['dims'][d]:+.2f}"
                            for d in history.DIMS)
    fixed = "".join(f'<li><b>{esc(i["title"])}</b> <span class="tiny muted mono">{esc(i["id"])}</span></li>'
                    for i in ch["fixed"]) or '<li class="muted">none marked fixed</li>'
    new = "".join(f'<li><b>{esc(i["title"])}</b> <span class="tiny muted mono">{esc(i["id"])}</span></li>'
                  for i in ch["new"]) or '<li class="muted">none new</li>'
    reg = "".join(f'<li><b>{esc(i["title"])}</b> <span class="tiny muted mono">{esc(i["id"])}</span></li>'
                  for i in ch["regressed"]) or '<li class="muted">none</li>'
    return f"""<div class="since">
<div class="sincehead"><b>Since {esc(old['id'])}</b> <span class="muted">· {history.gap_label(history.gap_days(old, cur))} · {esc(old['commit'] or old['id'])} → {esc(cur['commit'] or cur['id'])}</span>
<span class="kpi-delta {'up' if dn > 0 else ('down' if dn < 0 else 'flat')}">NPS {dn:+.2f}</span></div>
<div class="small muted">{esc(dims_delta)}</div>
<div class="grid3" style="margin-top:10px">
<div><div class="tiny muted">FIXED ({len(ch['fixed'])})</div><ul class="clean small">{fixed}</ul></div>
<div><div class="tiny muted">NEW ({len(ch['new'])})</div><ul class="clean small">{new}</ul></div>
<div><div class="tiny muted">REGRESSED ({len(ch['regressed'])})</div><ul class="clean small">{reg}</ul></div>
</div></div>"""


def progress_personas():
    if len(HIST_RUNS) < 2:
        return ""
    head = "".join(f'<th class="mono">{esc(r["date"][5:] if r["date"] else r["id"])}</th>' for r in HIST_RUNS)
    body = []
    for p in personas:
        pid = p["id"]
        cells, prev = [], None
        for run in HIST_RUNS:
            r = run["personas"].get(pid)
            if not r:
                cells.append('<td class="mono muted">–</td>')
                continue
            v = r.get("nps", 0)
            d = (v - prev) if prev is not None else None
            prev = v
            cls = "" if not d else ("up" if d > 0 else ("down" if d < 0 else "flat"))
            badge = f'<span class="cell-delta {cls}">{"+" if d > 0 else ""}{d}</span>' if d else ""
            cells.append(f'<td class="mono">{v}{badge}</td>')
        body.append(f'<tr><td><b>{esc(p["name"])}</b> <span class="tiny muted">#{pid}</span></td>'
                    f'<td class="mono tiny">{p["skill"]}</td>{"".join(cells)}<td>{spark(pid)}</td></tr>')
    return f"""<div class="panel" style="padding:0;overflow:auto">
<table id="personatable"><thead><tr><th>Persona</th><th>Skill</th>{head}<th>Trend</th></tr></thead>
<tbody>{''.join(body)}</tbody></table></div>
<div class="small muted" style="margin-top:8px">NPS for the same personas in every run. <span class="up">Green</span> means
higher than the run before, <span class="down">red</span> lower. A dash means that persona did not take part in that run.</div>"""


def progress_ledger():
    if not LEDGER:
        return '<p class="muted">No deduplicated issue list in this run\'s synthesis.</p>'
    run_ids = [r["id"] for r in HIST["runs"]]
    head = "".join(f'<th class="mono" title="{esc(run_ids[i])}">{esc((r["date"] or r["id"])[5:])}</th>'
                   for i, r in enumerate(HIST["runs"]))
    rows = []
    states = {"open": "open", "fixed": "fixed", "regressed": "regressed", "gone": "not listed", "data": "test data"}
    state_order = {"regressed": 0, "open": 1, "fixed": 2, "gone": 3, "data": 4}
    for it in sorted(LEDGER, key=lambda x: (state_order.get(x["state"], 4), SEV_ORDER.get(x["sev"], 3), x["id"])):
        cells = []
        for rid in run_ids:
            s = it["runs"].get(rid)
            if not s:
                cells.append('<td class="ctr muted tiny">·</td>')
            else:
                cls = DOT_CLASS.get(s["status"], "rep")
                cells.append(f'<td class="ctr"><span class="lt {cls}" title="{esc(rid)}: {esc(s["status"])} '
                             f'({esc(s["sev"])})">{esc(s["status"][:1].upper())}</span></td>')
        rows.append(f"""<tr data-state="{it['state']}" data-sev="{it['sev']}" data-text="{esc((it['title']+' '+it['id']).lower())}">
<td class="t">{esc(it['title'])}<span class="iid">{esc(it['id'])}</span></td>
<td><span class="pill {it['sev']}">{it['sev']}</span></td>
<td class="mono tiny">{esc(it['first'])}</td><td class="mono tiny">{esc(it['last'])}</td>
<td><span class="pill {it['state'] if it['state'] != 'gone' else 'reported'}">{states.get(it['state'], it['state'])}</span></td>
{"".join(cells)}</tr>""")
    return f"""<div class="chips" id="ledgerchips">
<button class="chip on" data-state="all">All {len(LEDGER)}</button>
<button class="chip" data-state="open">Open</button>
<button class="chip" data-state="regressed">Regressed</button>
<button class="chip" data-state="fixed">Fixed</button>
<button class="chip" data-state="gone">Not listed</button>
<button class="chip" data-state="data">Test data</button>
<input class="search" id="lsearch" placeholder="Search the issue ledger…"></div>
<div class="panel" style="padding:0;overflow:auto">
<table id="ledgertable"><thead><tr><th>Issue</th><th>Severity</th><th>First seen</th><th>Last seen</th><th>State</th>{head}</tr></thead>
<tbody>{''.join(rows)}</tbody></table></div>
<div class="small muted" style="margin-top:8px">Each issue id is stable across runs. A letter is the status in that run:
<span class="lt ok">V</span> verified, <span class="lt rep">R</span> reported, <span class="lt fix">F</span> fixed,
<span class="lt reg">G</span> regressed, <span class="lt dat">D</span> test data. A dot means it was not in that run's list.</div>"""


def progress_regressions():
    if not REGRESSIONS:
        return ""
    rows = "".join(
        f'<div class="ritem"><div class="rt">{pk("Regression", r["name"] + " (#" + r["persona"] + ") regressed since " + r["prev_run"], r["detail"], "persona " + r["persona"] + "; baseline " + r["prev_run"])}'
        f'{esc(r["name"])} <span class="tiny muted">#{esc(r["persona"])}</span> <span class="eff">NPS {r["nps"][0]} → {r["nps"][1]}</span></div>'
        f'<div class="rd">{esc(r["detail"])}</div></div>' for r in REGRESSIONS)
    return f'<div class="panel" style="margin-top:16px"><h3>Regressions since the previous run</h3>{rows}</div>'


PICK_CSS = r"""
input.pick{appearance:none;width:15px;height:15px;border:1px solid #4a5666;border-radius:3px;background:#0f141b;margin:0 8px 0 0;vertical-align:-2px;cursor:pointer;flex:none}
input.pick:checked{background:var(--red);border-color:var(--red);box-shadow:inset 0 0 0 2px #0f141b}
input.pick:focus-visible{outline:2px solid var(--blue,#5aa9e6);outline-offset:2px}
ul.pl li{display:flex;align-items:flex-start}ul.pl li input.pick{margin-top:3px}
#basket{position:fixed;left:0;right:0;bottom:0;z-index:50;background:#10161e;border-top:1px solid #2b3644;padding:10px 16px;display:none;gap:10px;align-items:center;flex-wrap:wrap;box-shadow:0 -8px 24px rgba(0,0,0,.4)}
#basket.on{display:flex}body:has(#basket.on) .footer{padding-bottom:90px}
#basket .n{font-weight:700}#basket select,#basket button{font:inherit;font-size:13px;background:#18212c;color:#dfe6ef;border:1px solid #2b3644;border-radius:6px;padding:6px 10px;cursor:pointer}
#basket button.go{background:var(--red);border-color:var(--red);color:#fff;font-weight:700}
#basket .sp{flex:1}
#prompt{position:fixed;inset:6vh 4vw 70px;z-index:60;background:#0d1218;border:1px solid #2b3644;border-radius:10px;display:none;flex-direction:column;padding:12px;gap:8px}
#prompt.on{display:flex}#prompt textarea{flex:1;background:#080b10;color:#dfe6ef;border:1px solid #2b3644;border-radius:6px;padding:10px;font:12.5px/1.5 ui-monospace,monospace;resize:none}
.selbtn{font:inherit;font-size:12px;background:#18212c;color:#dfe6ef;border:1px solid #2b3644;border-radius:6px;padding:4px 10px;cursor:pointer;margin-left:auto}
"""
PICK_BAR = """
<div id="prompt" role="dialog" aria-label="Export preview"><div class="small muted">This is exactly what is copied, and what <span class="mono">export.py</span> writes to a file. Edit it if you like, then copy.</div><textarea id="ptext" spellcheck="false"></textarea>
<div style="display:flex;gap:8px"><button class="selbtn" id="pcopy2" style="margin-left:0">Copy</button><button class="selbtn" id="pclose" style="margin-left:0">Close</button></div></div>
<div id="basket"><span class="n"><span id="bcount">0</span> selected</span>
<select id="bmode" aria-label="What should the agent do"><option value="fix">Fix them</option><option value="investigate">Investigate only</option><option value="plan">Write a plan</option></select>
<button id="bprev">Preview</button><button class="go" id="bcopy">Copy for AI agent</button><button id="bdown">Download .md</button><button id="bjson">Copy JSON</button><span class="sp"></span><button id="bclear">Clear</button><span class="small muted" id="bmsg"></span></div>
"""
PICK_JS_SRC = r"""
<script>
(() => {
  const META = __META__;
  const PICKS = __PICKS__;
  const METAS = __METAS__;
  const HEADERS = __HEADERS__;
  const ORDER = __ORDER__;
  const KEY = 'picks:' + META.run + ':' + META.commit;
  const MODEKEY = KEY + ':mode';
  let sel = new Map();
  try { sel = new Map(JSON.parse(localStorage.getItem(KEY) || '[]')); } catch (e) {}
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify([...sel])); } catch (e) {} };
  const idOf = it => it.kind + '|' + it.title + '|' + it.meta;
  const boxes = [...document.querySelectorAll('input.pick')];
  function detailFor(b, it) {
    const K = it.kind;
    if (K === 'Issue') { const el = b.closest('tr') && b.closest('tr').querySelector('td.t .small.muted'); return el ? el.textContent.trim() : ''; }
    if (K === 'Bug') { const el = b.closest('.jrow') && b.closest('.jrow').querySelector('.small.muted'); return el ? el.textContent.trim() : ''; }
    if (K === 'Regression') { const el = b.closest('.ritem') && b.closest('.ritem').querySelector('.rd'); return el ? el.textContent.trim() : ''; }
    if (K === 'Theme') {
      const c = b.closest('.tcard'); if (!c) return '';
      const body = c.querySelector('.tbody') ? c.querySelector('.tbody').textContent.trim() : '';
      const fix = c.querySelector('.tfix') ? c.querySelector('.tfix').textContent.replace(/^Fix:\s*/, '').trim() : '';
      return body + (fix ? ' Suggested fix: ' + fix : '');
    }
    if (K === 'Roadmap item') { const el = b.closest('.ritem') && b.closest('.ritem').querySelector('.rd'); return el ? el.textContent.trim() : ''; }
    return '';
  }
  boxes.forEach(b => {
    b._it = b.dataset.pick !== undefined ? PICKS[+b.dataset.pick]
      : { kind: b.dataset.k, title: b.closest('li').textContent.trim(), detail: '', meta: METAS[+b.dataset.m],
          id: '', sev: '', status: '' };
    if (b.dataset.pick !== undefined) b._it.detail = b._it.detail || detailFor(b, b._it);
    b._id = idOf(b._it); b.checked = sel.has(b._id);
  });
  const $ = id => document.getElementById(id);
  const orderOf = k => { const i = ORDER.indexOf(k); return i < 0 ? 99 : i; };
  function block(it, n) {
    const out = ['### ' + n + '. [' + it.kind + '] ' + it.title];
    if (it.id) out.push('- Id: ' + it.id);
    if (it.sev) out.push('- Severity: ' + it.sev);
    if (it.status) out.push('- Status: ' + it.status);
    if (it.meta) out.push('- Source: ' + it.meta);
    if (it.detail) out.push('- Detail: ' + it.detail);
    out.push('');
    return out;
  }
  function text() {
    const mode = $('bmode').value;
    const items = [...sel.values()].sort((a, b) => orderOf(a.kind) - orderOf(b.kind));
    const head = HEADERS[mode].slice();
    if (items.some(i => i.kind === 'Keep as is')) head.push('Items marked "Keep as is" are things users liked: do not regress them.');
    const out = head.concat(['', '## Items (' + items.length + ')', '']);
    items.forEach((it, i) => out.push(...block(it, i + 1)));
    const clean = out.filter((l, i, a) => l !== '' || (i && a[i - 1] !== ''));
    return clean.join('\n').replace(/\n+$/, '') + '\n';
  }
  function jsonText() {
    const mode = $('bmode').value;
    return JSON.stringify({
      run: META.run, date: META.date, commit: META.commit, branch: META.branch,
      baseline: META.baseline, mode: mode,
      items: [...sel.values()].sort((a, b) => orderOf(a.kind) - orderOf(b.kind))
    }, null, 1);
  }
  function refresh() {
    $('bcount').textContent = sel.size; $('basket').classList.toggle('on', sel.size > 0);
    if (!sel.size) $('prompt').classList.remove('on');
    if ($('prompt').classList.contains('on')) $('ptext').value = text();
    save();
  }
  boxes.forEach(b => b.addEventListener('change', () => { b.checked ? sel.set(b._id, b._it) : sel.delete(b._id); refresh(); }));
  async function copy(t) {
    try { await navigator.clipboard.writeText(t); return true; } catch (e) {}
    const ta = document.createElement('textarea'); ta.value = t; ta.style.cssText = 'position:fixed;opacity:0';
    document.body.appendChild(ta); ta.select(); let ok = false;
    try { ok = document.execCommand('copy'); } catch (e) {}
    ta.remove(); return ok;
  }
  function download(t) {
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([t], { type: 'text/markdown' }));
    a.download = 'persona-' + $('bmode').value + '-' + META.run + '.md';
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    $('bmsg').textContent = 'Downloaded ' + a.download;
  }
  async function doCopy(t) {
    const ok = await copy(t);
    $('bmsg').textContent = ok ? 'Copied ' + sel.size + ' items' : 'Copy blocked by the browser: use Preview and select all';
    setTimeout(() => $('bmsg').textContent = '', 4000);
  }
  const mode = localStorage.getItem(MODEKEY);
  if (mode && ['fix', 'investigate', 'plan'].includes(mode)) $('bmode').value = mode;
  $('bcopy').onclick = () => doCopy(text());
  $('bjson').onclick = () => doCopy(jsonText());
  $('bdown').onclick = () => download(text());
  $('pcopy2').onclick = () => doCopy($('ptext').value);
  $('bprev').onclick = () => { $('ptext').value = text(); $('prompt').classList.add('on'); };
  $('pclose').onclick = () => $('prompt').classList.remove('on');
  $('bmode').onchange = () => { try { localStorage.setItem(MODEKEY, $('bmode').value); } catch (e) {} if ($('prompt').classList.contains('on')) $('ptext').value = text(); };
  $('bclear').onclick = () => { sel.clear(); boxes.forEach(b => b.checked = false); refresh(); };
  document.querySelectorAll('[data-selall]').forEach(btn => btn.onclick = () => {
    const scope = [...document.querySelectorAll(btn.dataset.selall)].filter(r => !r.closest('.hidden'));
    const boxesIn = scope.flatMap(r => [...r.querySelectorAll('input.pick')]);
    const all = boxesIn.every(b => b.checked);
    boxesIn.forEach(b => { b.checked = !all; b.checked ? sel.set(b._id, b._it) : sel.delete(b._id); });
    refresh();
  });
  refresh();
})();
</script>
"""

def pick_js():
    # called after every card has been rendered, so PICKS is complete
    meta = {
        "run": RUN_ID, "date": (RUN_META or {}).get("date", "") or S["date"],
        "commit": (RUN_META or {}).get("commit", ""), "branch": (RUN_META or {}).get("branch", ""),
        "baseline": ({"id": PREV_RUN["id"], "date": PREV_RUN["date"],
                      "gap": history.gap_days(PREV_RUN, RUN_META), "commit": PREV_RUN["commit"]}
                     if PREV_RUN else None),
        "title": S["title"],
    }
    headers = {mode: exportlib.header(RUN_META or {"id": RUN_ID, "date": S["date"]}, mode, PREV_RUN)
               for mode in exportlib.INSTR}
    # Detail text is left in the DOM: it is already rendered in the table/card, so sending it twice
    # would cost about 20 KB of the lean report's 512 KB budget.
    picks = [{k: v for k, v in p.items() if k != "detail"} for p in PICKS]
    return (PICK_JS_SRC.replace('__META__', json.dumps(meta).replace('</', '<\\/'))
            .replace('__HEADERS__', json.dumps(headers, ensure_ascii=False).replace('</', '<\\/'))
            .replace('__ORDER__', json.dumps(exportlib.ORDER))
            .replace('__METAS__', json.dumps(METAS, ensure_ascii=False)).replace('__PICKS__', json.dumps(picks, ensure_ascii=False).replace('</', '<\\/')))

# ---------------------------------------------------------------- run-specific blocks (rendered from synthesis.json)
images_html = "" if (LEAN or not S["images"]) else (
    '<div class="sectionhead"><h2>Screens that explain the review</h2></div><div class="grid2">' +
    "".join(f'<div class="imgcard"><img src="{img(i["file"])}" alt="{esc(i["alt"])}"><div class="cap">{i["caption_html"]}</div></div>' for i in S["images"]) +
    "</div>")
# method_html may use {n}, {steps}, {bugs}, {dim_avg[...]}, {avg_nps}, {nps_score}, {mean(...)}, {R}: it is evaluated as an f-string
method_html = eval('f"""' + (S["method_html"] or '<div class="sectionhead"><h2>Method</h2></div><p class="muted">Add <code>method_html</code> to synthesis.json.</p>') + '"""')


def _entry(item):
    if isinstance(item, str):
        return item, "", None
    return (str(item.get("title") or item.get("text") or ""),
            str(item.get("body") or item.get("detail") or ""),
            item.get("count"))


def good_block():
    cards = "".join(f'<div class="panel"><h3>{esc(t)}</h3><p class="small muted">{esc(b)}</p></div>'
                    for t, b, _ in map(_entry, S["good"]))
    return cards or '<div class="note info">Add <code>good</code> to synthesis.json: what worked and must not regress.</div>'


def demand_list(items, empty):
    out = []
    for it in items:
        t, b, c = _entry(it)
        count = f' <span class="muted">({c} personas)</span>' if c else ""
        out.append(f'<li><b>{esc(t)}</b>{(" — " + esc(b)) if b else ""}{count}</li>')
    return "".join(out) or f'<li class="muted">{esc(empty)}</li>'


def missing_block():
    panels, loose = [], []
    for p in S["missing"]:
        if isinstance(p, dict):
            body = "".join(f"<li>{esc(x)}</li>" for x in p.get("items", []))
            panels.append(f'<div class="panel"><h3>{esc(p.get("title", "Gaps"))}</h3><ul class="clean small">{body}</ul></div>')
        else:
            loose.append(f"<li>{esc(p)}</li>")
    if loose:
        panels.append('<div class="panel"><ul class="clean small">' + "".join(loose) + "</ul></div>")
    return "".join(panels) or '<div class="note info">Add <code>missing</code> to synthesis.json.</div>'


def not_yet_block():
    items = "".join(f"<li>{esc(x)}</li>" for x in S["not_yet"])
    return items or '<li class="muted">Nothing recorded.</li>'

HTML = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(S['title'])}</title>
<style>{CSS}{PICK_CSS}</style></head>
<body>
<div class="top"><div class="wrap">
  <div class="brand"><span class="dot"></span>{esc(SITE)} <span class="muted" style="font-weight:500">/ persona review</span></div>
  <nav class="tabs">
    <button class="on" data-view="summary">Summary</button>
    <button data-view="progress">Progress</button>
    <button data-view="personas">Personas</button>
    <button data-view="themes">Themes</button>
    <button data-view="bugs">Bugs</button>
    <button data-view="roadmap">Roadmap</button>
    <button data-view="method">Method</button>
  </nav>
</div></div>

<section class="view on" id="view-summary">
<div class="wrap hero">
  <div class="kicker">Usability study · {n} personas · {steps} scripted steps · {bugs} filed issues{(' · ' + esc(S['date'])) if S['date'] else ''}</div>
  <h1>{S['headline_html']}</h1>
  <p class="lede">{S['lede_html']}</p>
  <div class="small muted" style="margin-top:12px">
    Run <b>{esc(RUN_ID)}</b>{(' · ' + esc(RUN_META['date'])) if RUN_META and RUN_META.get('date') and RUN_META.get('date') != RUN_ID else ''}
    {(' · <span class="mono">' + esc(RUN_META['branch']) + ' @ ' + esc(RUN_META['commit']) + '</span>') if RUN_META and RUN_META.get('commit') else ''}
    {(' · compared with <a href="#" data-goto="progress">' + esc(PREV_RUN['id']) + '</a> (' + history.gap_label(history.gap_days(PREV_RUN, RUN_META)) + ' earlier)') if PREV_RUN else ' · first run in the series'}
  </div>
  <div class="kpis">
    <div class="kpi bad"><div class="v">{avg_nps:.1f}<span class="small muted">/10</span></div><div class="l">Average NPS</div><div class="s">{detractors} detractors · {passives} passives · {promoters} promoters (NPS {nps_score})</div>{delta(avg_nps, PREV_METRICS['nps'] if PREV_METRICS else None)}</div>
    <div class="kpi warn"><div class="v">{dim_avg['clarity']:.1f}</div><div class="l">Clarity</div><div class="s">{esc(S['kpi_notes'].get('clarity','Average across personas'))}</div>{delta(dim_avg['clarity'], PREV_METRICS['dims']['clarity'] if PREV_METRICS else None)}</div>
    <div class="kpi"><div class="v">{dim_avg['ease']:.1f}</div><div class="l">Ease of use</div><div class="s">{esc(S['kpi_notes'].get('ease','Average across personas'))}</div>{delta(dim_avg['ease'], PREV_METRICS['dims']['ease'] if PREV_METRICS else None)}</div>
    <div class="kpi good"><div class="v">{dim_avg['first_impression']:.1f}</div><div class="l">First impression</div><div class="s">{esc(S['kpi_notes'].get('first','Average across personas'))}</div>{delta(dim_avg['first_impression'], PREV_METRICS['dims']['first_impression'] if PREV_METRICS else None)}</div>
  </div>
  <div class="legend"><span><i class="sw" style="background:var(--red)"></i>detractor 0–6</span>
  <span><i class="sw" style="background:var(--amber)"></i>passive 7–8</span>
  <span><i class="sw" style="background:var(--green)"></i>promoter 9–10</span></div>
</div>
<div class="wrap">{progress_since()}</div>

<div class="wrap">
  <div class="grid2">
    <div class="panel">
      <h3 style="margin-bottom:8px">What matters most</h3>
      <ul class="clean">
        {''.join('<li><b>\u201c' + esc(p['quote']) + '\u201d</b> ' + esc(p['text']) + '</li>' for p in S['top_points']) or '<li class="muted">Add <code>top_points</code> to synthesis.json.</li>'}
      </ul>
    </div>
    <div class="panel">
      <h3 style="margin-bottom:8px">By the numbers</h3>
      <table>
        <tr><td>Personas / accounts created</td><td class="mono" style="text-align:right">{n} / {sum(1 for r in R if r.get('account_created'))}</td></tr>
        <tr><td>Average skill (1–10)</td><td class="mono" style="text-align:right">{mean([r['skill'] for r in R]):.1f}</td></tr>
        <tr><td>Journey steps recorded</td><td class="mono" style="text-align:right">{steps}</td></tr>
        <tr><td>Issues filed (high / med / low)</td><td class="mono" style="text-align:right">{bugs} ({sum(1 for r in R for b in r['bugs'] if b['severity']=='high')} / {sum(1 for r in R for b in r['bugs'] if b['severity']=='med')} / {sum(1 for r in R for b in r['bugs'] if b['severity']=='low')})</td></tr>
        <tr><td>Would remove something</td><td class="mono" style="text-align:right">{sum(1 for r in R if r['would_remove'])} / {n}</td></tr>
      </table>
    </div>
  </div>

  <div class="sectionhead"><h2>What is good — keep it</h2><span class="count">from the reports</span></div>
  <div class="grid3">{good_block()}</div>

  <div class="sectionhead"><h2>What is bad — the blockers, ranked</h2><span class="count">by personas affected</span></div>
  {''.join(f'''<div class="tcard"><div class="th"><div><h3>{esc(t['title'])}</h3></div><div class="tcount">{t['count']}/{n}</div></div>
  <p class="tbody">{esc(t['body'])}</p></div>''' for t in THEMES[:6])}

  <div class="sectionhead"><h2>What they asked for</h2><span class="count">deduplicated across {n} interviews</span></div>
  <div class="two">
    <div class="panel">
      <h3>Wanted, in order of demand</h3>
      <ul class="clean">
        {demand_list(S['wanted'], 'Nothing recorded; add wanted to synthesis.json.')}
      </ul>
    </div>
    <div class="panel">
      <h3>Would get rid of</h3>
      <ul class="clean">
        {demand_list(S['remove'], 'Nothing recorded; add remove to synthesis.json.')}
      </ul>
    </div>
  </div>

  <div class="sectionhead"><h2>What is missing to make it perfect</h2></div>
  <div class="grid2">
    {missing_block()}
  </div>

  {images_html}
</div>
</section>

<section class="view" id="view-personas"><div class="wrap">
  <div class="sectionhead"><h2>{n} personas, 1–10 skill</h2><span class="count">filter, search, expand</span></div>
  <p class="lede" style="font-size:15px">Each card is one test account on the site, created for this study, with the setup
  it built and the journey it took. Scores are that persona's own: first impression, clarity, ease, trust and whether
  they would come back.</p>
  <div class="chips" id="bandchips">
    <button class="chip on" data-band="all">All {n}</button>
    <button class="chip" data-band="Beginner">Beginner (1–3)</button>
    <button class="chip" data-band="Intermediate">Intermediate (4–6)</button>
    <button class="chip" data-band="Expert">Expert (7–10)</button>
    <input class="search" id="psearch" placeholder="Search a complaint, e.g. “download” or “mobile”">
  </div>
  <div class="pgrid" id="pgrid">
  {''.join(persona_card(i, p) for i, p in enumerate(personas))}
  </div>
</div></section>

<section class="view" id="view-themes"><div class="wrap">
  <div class="sectionhead"><h2>What went wrong, clustered</h2><span class="count">{len(THEMES)} themes</span><button class="selbtn" data-selall=".tcard">Select all</button></div>
  <p class="lede" style="font-size:15px">Every issue from the {n} reports, grouped by the underlying problem rather than
  by page. The count is how many personas independently hit it; open a theme to see which.</p>
  {''.join(theme_card(t) for t in THEMES)}
</div></section>

<section class="view" id="view-bugs"><div class="wrap">
  <div class="sectionhead"><h2>Issue list</h2><span class="count">{len(BUG_ROWS)} deduplicated issues</span><button class="selbtn" data-selall="#bugtable tbody tr">Select / clear visible</button></div>
  <div class="chips" id="sevechips">
    <button class="chip on" data-sev="all">All</button>
    <button class="chip" data-sev="high">High</button>
    <button class="chip" data-sev="med">Medium</button>
    <button class="chip" data-sev="low">Low</button>
    <input class="search" id="bsearch" placeholder="Search issues…">
  </div>
  <div class="chips" id="statchips">
    <button class="chip on" data-status="all">Any status</button>
    <button class="chip" data-status="open">Open</button>
    <button class="chip" data-status="fixed">Fixed</button>
    <button class="chip" data-status="data">Test data</button>
  </div>
  <div class="note info" style="margin-bottom:14px"><b>Status key.</b> <span class="pill verified">verified</span>
  reproduced during consolidation · <span class="pill reported">reported</span> filed by one or more personas, not
  reproduced later · <span class="pill data">data</span> caused by test data or the environment, not the product
  code. Environment limits declared in <code>study.json</code> are described in <b>Method</b> and are
  <i>not</i> counted as defects.</div>
  <div class="panel" style="padding:0;overflow:hidden">
  <table id="bugtable"><thead><tr><th style="width:74px">Severity</th><th>Issue</th><th style="width:150px">Reported by</th><th style="width:120px">Status</th></tr></thead>
  <tbody>{''.join(bug_row(b, i) for i, b in enumerate(BUG_ROWS))}</tbody></table></div>
</div></section>

<section class="view" id="view-roadmap"><div class="wrap">
  <div class="sectionhead"><h2>What to do, in order</h2><span class="count">impact first, effort second</span><button class="selbtn" data-selall=".ritem">Select all</button></div>
  <p class="lede" style="font-size:15px">P0 is what stops a stranger from finishing. P1 is the next layer of usefulness for the people who
  stay. P2 is depth that keeps experts and creators.
  Effort: S ≈ a day, M ≈ a week, L ≈ a sprint or more.</p>
  <div class="road">{''.join(roadmap_col(c) for c in ROADMAP)}</div>
  <div class="panel" style="margin-top:16px"><h3>Do not build yet</h3>
  <ul class="clean small">
    {not_yet_block()}
  </ul></div>
</div></section>

<section class="view" id="view-progress"><div class="wrap">
  <div class="sectionhead"><h2>Progress across patches</h2><span class="count">one full report per run</span></div>
  <p class="lede" style="font-size:15px">The same personas, re-run against a new commit. The gap column is the elapsed
  time since the previous full report, so a fix verified on a Tuesday and re-checked a fortnight later reads as one
  fortnight, not as a wall of identical dates. Everything here is recomputed from the run JSON on every build.</p>
  {progress_timeline()}
  <div class="sectionhead"><h2>Grades over time</h2><span class="count">0–10, same scale every run</span></div>
  {('<p class="small muted" style="margin-top:-6px">Hide a series to read the others; hover a point for its run.</p>') if len(HIST_RUNS) > 1 else ''}
  {progress_chart()}
  {progress_regressions()}
  <div class="sectionhead"><h2>The same people, run after run</h2><span class="count">NPS per persona</span></div>
  {progress_personas() or '<div class="note info">There is only one run so far. The next full report will add a second column and a delta per persona.</div>'}
  <div class="sectionhead"><h2>Issue ledger</h2><span class="count">{len(LEDGER)} stable ids</span></div>
  <p class="small muted" style="margin-top:-6px">Titles change; ids do not. Each column is a run. The row shows
  where an issue first appeared and whether the last full report still had it.</p>
  {progress_ledger()}
  <div class="note info" style="margin-top:18px"><b>Adding the next point.</b> Run
  <span class="mono">python3 tools/new_run.py --prev {esc(RUN_ID)}</span>, let the personas loose on the new commit,
  then rebuild this report. <span class="mono">export.py</span> can turn the still-open items into a fix prompt without a browser.</div>
</div></section>

<section class="view" id="view-method"><div class="wrap">
{method_html}
</div></section>

<div class="wrap footer">
  {esc(SITE)} persona review · {n} accounts · {steps} recorded steps · {bugs} filed issues · {esc(S['build'] or 'built from Playwright runs')}{(', ' + esc(S['date'])) if S['date'] else ''}.
  {('History: ' + str(len(HIST_RUNS)) + ' run(s) · ' + esc(RUN_META['branch']) + ' @ ' + esc(RUN_META['commit']) + ' · ' + esc(HIST.get('generated_at','')[:10]) + '. ') if RUN_META and RUN_META.get('commit') else ''}
  Persona names are fictional; every account and every item in this study was created for it.
</div>

{PICK_BAR}{pick_js()}
<script>
const views = document.querySelectorAll('.view');
function show(view) {{
  document.querySelectorAll('.tabs button').forEach(x => x.classList.toggle('on', x.dataset.view === view));
  views.forEach(v => v.classList.toggle('on', v.id === 'view-' + view));
  window.scrollTo({{top:0, behavior:'instant'}});
}}
document.querySelectorAll('.tabs button').forEach(b => b.onclick = () => show(b.dataset.view));
document.querySelectorAll('[data-goto]').forEach(el => el.onclick = e => {{
  e.preventDefault(); show(el.dataset.goto);
}});

// personas filter
let band = 'all', q = '';
const cards = [...document.querySelectorAll('#pgrid .pcard')];
function applyPersonas() {{
  cards.forEach(c => {{
    const okBand = band === 'all' || c.dataset.band === band;
    const okQ = !q || c.dataset.text.includes(q);
    c.classList.toggle('hidden', !(okBand && okQ));
  }});
}}
document.querySelectorAll('#bandchips .chip').forEach(ch => ch.onclick = () => {{
  document.querySelectorAll('#bandchips .chip').forEach(x => x.classList.toggle('on', x === ch));
  band = ch.dataset.band; applyPersonas();
}});
document.getElementById('psearch').oninput = e => {{ q = e.target.value.toLowerCase(); applyPersonas(); }};

// bugs filter: severity + status + text
let sev = 'all', bq = '', bstat = 'all';
const rows = [...document.querySelectorAll('#bugtable tbody tr')];
function applyBugs() {{
  rows.forEach(r => {{
    const okSev = sev === 'all' || r.dataset.sev === sev;
    const okStat = bstat === 'all' || (bstat === 'open' ? r.dataset.status !== 'fixed' && r.dataset.status !== 'data' : r.dataset.status === bstat);
    const okQ = !bq || r.dataset.text.includes(bq);
    r.classList.toggle('hidden', !(okSev && okStat && okQ));
  }});
}}
document.querySelectorAll('#sevechips .chip').forEach(ch => ch.onclick = () => {{
  document.querySelectorAll('#sevechips .chip').forEach(x => x.classList.toggle('on', x === ch));
  sev = ch.dataset.sev; applyBugs();
}});
document.querySelectorAll('#statchips .chip').forEach(ch => ch.onclick = () => {{
  document.querySelectorAll('#statchips .chip').forEach(x => x.classList.toggle('on', x === ch));
  bstat = ch.dataset.status; applyBugs();
}});
document.getElementById('bsearch').oninput = e => {{ bq = e.target.value.toLowerCase(); applyBugs(); }};

// history chart series
document.querySelectorAll('.chartlegend input[data-series]').forEach(inp => inp.onchange = () => {{
  document.querySelectorAll('svg.trend g.sr[data-series="' + inp.dataset.series + '"]')
    .forEach(g => g.style.display = inp.checked ? '' : 'none');
}});

// issue ledger filter
let lstat = 'all', lq = '';
const lrows = [...document.querySelectorAll('#ledgertable tbody tr')];
function applyLedger() {{
  lrows.forEach(r => {{
    const okStat = lstat === 'all' || r.dataset.state === lstat;
    const okQ = !lq || r.dataset.text.includes(lq);
    r.classList.toggle('hidden', !(okStat && okQ));
  }});
}}
document.querySelectorAll('#ledgerchips .chip').forEach(ch => ch.onclick = () => {{
  document.querySelectorAll('#ledgerchips .chip').forEach(x => x.classList.toggle('on', x === ch));
  lstat = ch.dataset.state; applyLedger();
}});
const _lsearch = document.getElementById('lsearch');
if (_lsearch) _lsearch.oninput = e => {{ lq = e.target.value.toLowerCase(); applyLedger(); }};
</script>
</body></html>"""

open(OUT, "w").write(HTML)
print(f"wrote {OUT}: {len(HTML)/1024:.0f} KB, {n} personas, {len(THEMES)} themes, {len(BUG_ROWS)} bugs")
