#!/usr/bin/env python3
"""Shared item catalogue and prompt builder for the persona-study export.

`export.py` (offline, for autopilot) and `build_report.py` (the browser basket) both read the
instruction text and the prompt shape from here, so a copied prompt and a generated file say the
same thing. Selection is per item: the browser stores only what the user ticked, the CLI filters
the catalogue below.
"""
import os
import re

import history

# The three task modes. Keep these exactly as they appear in the report's basket.
INSTR = {
    "fix": "Fix the items below. For each one: find the cause in the code, make the smallest change "
           "that fixes it, and add or adjust a test when the behaviour is testable. Finish with the "
           "project's check/test command and report, per item, what you changed and anything you skipped and why.",
    "investigate": "Investigate only; do not change any file. For each item: reproduce it or locate the "
                   "cause, cite file:line, say whether it is a real defect, and propose a fix with an "
                   "effort estimate (S/M/L).",
    "plan": "Write an implementation plan; do not edit files. Group related items, order them by user "
            "impact, call out dependencies and risks, and suggest how to verify each.",
}
MODE_LABEL = {"fix": "Fix them", "investigate": "Investigate only", "plan": "Write a plan"}
ORDER = ["Issue", "Bug", "Theme", "Regression", "Pain point", "Missing feature", "Request",
         "Removal request", "Roadmap item", "Keep as is"]
KIND_ALIAS = {
    "pain": "Pain point", "pain point": "Pain point", "wants": "Request", "want": "Request",
    "request": "Request", "remove": "Removal request", "removal": "Removal request",
    "missing": "Missing feature", "keep": "Keep as is", "good": "Keep as is", "liked": "Keep as is",
    "bug": "Bug", "issue": "Issue", "theme": "Theme", "roadmap": "Roadmap item",
    "regression": "Regression",
}
LIST_KINDS = {"Pain point": "bad", "Request": "wants", "Removal request": "would_remove",
              "Missing feature": "missing", "Keep as is": "good"}


def slug(s):
    return history.slug(s)


def item(kind, title, detail="", meta="", key="", id="", sev="", status=""):
    return {"kind": kind, "title": str(title), "detail": str(detail), "meta": str(meta),
            "key": key, "id": str(id), "sev": str(sev), "status": str(status)}


def _unique(base, used):
    n = 2
    key = base
    while key in used:
        key = f"{base}-{n}"
        n += 1
    used.add(key)
    return key


def _mentions(run, needles):
    """Same match build_report.py uses when synthesis.json omits theme hits."""
    hits = set()
    for r in run["reports"]:
        blob = " ".join([r.get("tagline", "")] + r.get("bad", []) + r.get("wants", []) +
                        r.get("missing", []) + r.get("would_remove", []) +
                        [b.get("title", "") + " " + b.get("detail", "") for b in r.get("bugs", [])]).lower()
        if any(x in blob for x in needles):
            hits.add(str(r.get("id")))
    return sorted(hits)


def catalog(run, runs=None):
    """Every reported item for a run, with a stable key for CLI selection."""
    syn = run.get("synthesis", {}) or {}
    out, used = [], set()
    for it in run.get("issues", []):
        out.append(item("Issue", it["title"], it["detail"],
                        "personas " + (it["who"] or "?"),
                        _unique("issue:" + it["id"], used), it["id"], it["sev"], it["status"]))
    for t in syn.get("themes", []) or []:
        hits = t.get("hits") or _mentions(run, t.get("needles", ()))
        meta = (f"reported by {len(hits)} of {run['metrics']['n']} personas"
                f" ({', '.join(map(str, hits))})")
        out.append(item("Theme", t["title"], str(t.get("body", "")) + " Suggested fix: " + str(t.get("fix", "")),
                        meta, _unique("theme:" + slug(t["title"]), used)))
    for col in syn.get("roadmap", []) or []:
        for entry in col.get("items", []) or []:
            try:
                title, detail, effort, measure = entry
            except (TypeError, ValueError):
                continue
            out.append(item("Roadmap item", title, detail,
                            f"effort {effort}; success measure: {measure}; priority {col.get('pri', '')}",
                            _unique("roadmap:" + slug(title), used)))
    for r in run["reports"]:
        pid = str(r.get("id"))
        name = r.get("name", "")
        for kind, field in LIST_KINDS.items():
            for i, text in enumerate(r.get(field, []) or []):
                out.append(item(kind, text, "",
                                f"persona {pid} {name} (skill {r.get('skill')}/10, {str(r.get('device', '')).split(',')[0]})",
                                _unique(f"persona:{pid}:{slug(kind)}:{i + 1}", used)))
        for i, b in enumerate(r.get("bugs", []) or []):
            if not isinstance(b, dict) or not b.get("title"):
                continue
            out.append(item("Bug", b["title"], b.get("detail", ""),
                            f"severity {b.get('severity', '?')}; url {b.get('url', '')}; persona {pid} {name}",
                            _unique(f"bug:{pid}:{i + 1}", used), sev=b.get("severity", "")))
    # regressions are derived, so they exist only on an exported run that has a predecessor
    if runs and len(runs) > 1:
        for reg in history.regressions(runs):
            out.append(item("Regression", f"{reg['name']} (#{reg['persona']}) regressed since {reg['prev_run']}",
                            reg["detail"], f"persona {reg['persona']}; baseline {reg['prev_run']}",
                            _unique("regression:" + reg["id"], used)))
    return out


def header(run, mode, prev=None, regressions_only=False):
    """The lines above the item list. Shared by the browser and the CLI."""
    where = " · ".join(x for x in [
        ("run " + run["id"]) if run.get("id") and run.get("id") != run.get("date") else "",
        run.get("date", ""),
        (run.get("branch", "") + (" @ " + run.get("commit", "") if run.get("commit") else "")) if run.get("branch") else
        (("@" + run["commit"]) if run.get("commit") else ""),
        run.get("label", ""),
    ] if x)
    base = ""
    if prev:
        gap = history.gap_days(prev, run)
        pdate = prev.get("date") or prev.get("id")
        pid = prev.get("id") if prev.get("id") and prev.get("id") != pdate else ""
        base = (f"Baseline: {pdate}" + (f" (run {pid})" if pid else "")
                + f" · {history.gap_label(gap)} earlier"
                + (f", {prev.get('commit', '')}" if prev.get("commit") else "") + ".")
    else:
        base = "Baseline: none, this is the first run in the series."
    return [
        "# Task from the " + (run.get("site") or "site") + " persona study (" + run.get("id", "") + ")",
        "",
        INSTR[mode],
        "",
        ("Repository: " + run["repo"] + ".") if run.get("repo") else
        "Repository: the project under study.",
        ("Read the repository's agent instructions first. Verify with " + run["verify"] + ".") if run.get("verify") else
        "Read the repository's agent instructions first; verify with the project's check/test command.",
        "Study: " + where,
        base,
        "These items were reported by simulated personas (AI role-play in Playwright against "
        + (run.get("web") or "a test copy of the site") + "). Treat each as a lead: reproduce it or find "
        "the cause in code before changing anything, and say so when an item does not reproduce or is a "
        "test-environment artefact.",
    ]


def block(it, n, with_ids=True):
    out = ["### " + str(n) + ". [" + it["kind"] + "] " + it["title"]]
    if it.get("id") and with_ids:
        out.append("- Id: " + it["id"])
    if it.get("sev"):
        out.append("- Severity: " + it["sev"])
    if it.get("status"):
        out.append("- Status: " + it["status"])
    if it.get("meta"):
        out.append("- Source: " + it["meta"])
    if it.get("detail"):
        out.append("- Detail: " + it["detail"])
    out.append("")
    return out


def build_prompt(items, mode, run, prev=None):
    """The exact Markdown a person copies, or a file the agent reads in autopilot."""
    if mode not in INSTR:
        raise ValueError("mode must be one of " + ", ".join(INSTR))
    items = sorted(items, key=lambda i: (ORDER.index(i["kind"]) if i["kind"] in ORDER else 99,
                                         i["key"] or i["title"]))
    lines = header(run, mode, prev)
    if any(i["kind"] == "Keep as is" for i in items):
        lines.append('Items marked "Keep as is" are things users liked: do not regress them.')
    lines += ["", "## Items (" + str(len(items)) + ")", ""]
    for n, it in enumerate(items, 1):
        lines += block(it, n)
    # collapse the same double blank lines the browser collapses
    out = []
    for line in lines:
        if line == "" and out and out[-1] == "":
            continue
        out.append(line)
    return "\n".join(out).rstrip() + "\n"


def parse_kinds(s):
    if not s:
        return None
    out = []
    for part in re.split(r"[,;]", s):
        p = part.strip()
        if not p:
            continue
        k = KIND_ALIAS.get(p.lower(), next((x for x in ORDER if x.lower() == p.lower()), p))
        out.append(k)
    return out
