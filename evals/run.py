"""Run one eval end to end in an isolated headless Claude Code session, score it, record it.

run.py <case> <old|new|none> <n> --runs <dir> [--model sonnet]

Isolation: no user or project settings (so no hooks, no CLAUDE.md), no skills or slash commands, no MCP
servers. The agent sees only the task prompt and, for old/new, the skill folder it is told to read.
Tokens are everything the model processed (input, cache reads and writes, output) summed over the session,
so caching between parallel runs doesn't change the number.
"""
import argparse
import glob
import json
import os
import subprocess
import sys
import time

here = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument("case")
ap.add_argument("arm", choices=["old", "new", "none", "var"])
ap.add_argument("n")
ap.add_argument("--runs", required=True)
ap.add_argument("--model", default="sonnet")
ap.add_argument("--skill-dir", help="var arm: race this skill folder instead of skills/<name>")
ap.add_argument("--label", help="var arm: name recorded as the arm")
ap.add_argument("--results", default=None, help="results file (default results.jsonl)")
a = ap.parse_args()
if a.arm == "var" and not (a.skill_dir and a.label):
    ap.error("var needs --skill-dir and --label")
label = a.label if a.arm == "var" else a.arm

case_dir = os.path.join(here, a.case)
run_dir = os.path.join(os.path.abspath(a.runs), f"{a.case}-{label}-{a.n}")
subprocess.run(["bash", os.path.join(here, "setup.sh"), a.case, a.arm, run_dir], check=True, capture_output=True,
               env={**os.environ, "SKILL_DIR": os.path.abspath(a.skill_dir or "")})


def render(name, **extra):
    text = open(os.path.join(case_dir, name)).read()
    if a.arm == "none":  # no skill: drop the line that points at one
        text = "\n".join(l for l in text.splitlines() if "{RUN}/skill/" not in l).lstrip("\n")
    for k, v in {"RUN": run_dir, **extra}.items():
        text = text.replace("{" + k + "}", v)
    return text


def session(prompt, tag):
    cmd = ["claude", "-p", prompt, "--model", a.model, "--setting-sources", "", "--disable-slash-commands",
           "--strict-mcp-config", "--no-session-persistence", "--output-format", "json",
           "--permission-mode", "bypassPermissions"]
    t = time.time()
    env = dict(os.environ)
    if os.path.isdir(run_dir + "/bin"):  # fixture stand-ins such as a fake gh
        env["PATH"] = run_dir + "/bin:" + env["PATH"]
    if os.path.isdir(run_dir + "/config"):  # the person's agent-skills config (orchestrate's models.md)
        env["XDG_CONFIG_HOME"] = run_dir + "/config"
    p = subprocess.run(cmd, cwd=run_dir, capture_output=True, text=True, timeout=3600, env=env)
    open(os.path.join(run_dir, f"claude-{tag}.json"), "w").write(p.stdout)
    try:
        d = json.loads(p.stdout)
    except ValueError:
        d = {"is_error": True, "result": p.stderr[-500:]}
    mu = d.get("modelUsage") or {}
    return {
        "tokens": sum(m.get(k, 0) for m in mu.values() for k in
                      ("inputTokens", "outputTokens", "cacheReadInputTokens", "cacheCreationInputTokens")),
        "output_tokens": sum(m.get("outputTokens", 0) for m in mu.values()),
        "turns": d.get("num_turns", 0),
        "cost_usd": round(d.get("total_cost_usd", 0), 4),
        "seconds": round(time.time() - t),
        "error": bool(d.get("is_error")),
    }


def check(*extra):
    p = subprocess.run([sys.executable, "-B", os.path.join(case_dir, "check.py"), run_dir, *extra],
                       capture_output=True, text=True)
    lines = p.stdout.strip().splitlines()
    detail = (p.stderr.strip().splitlines() or [""])[-1][:200]  # e.g. moonshot's measured speedup
    if lines:
        return {**json.loads(lines[-1]), **({"detail": detail} if detail else {})}
    return {"score": 0, "total": 1, "failed": ["check crashed"], "spec": "0/0",
                                                "spec_failed": [], "stderr": p.stderr[-300:]}


usage = [session(render("task.md"), "task")]
row_extra = {}
if os.path.exists(os.path.join(case_dir, "resume.md")):
    w = check("--write")
    row_extra["write_check"] = f"{w['score']}/{w['total']}"
    handoffs = glob.glob(run_dir + "/tmp/agent-handoff/*.md")
    if handoffs:  # the resume session runs bare: it only has the handoff file
        saved, a.arm = a.arm, "none"
        usage.append(session(render("resume.md", HANDOFF=handoffs[0]), "resume"))
        a.arm = saved

result = check()
if "write_check" in row_extra:  # count the writer-only checks (did it leave the code alone?) in the score
    writer_failed = [n for n in w["failed"] if n.startswith("writer")]
    result["total"] += 2
    result["score"] += 2 - len(writer_failed)
    result["failed"] = result["failed"] + writer_failed
row = {
    "date": time.strftime("%Y-%m-%d"),
    "case": a.case,
    "skill": a.case.removesuffix("-hard").split("--")[0],
    "arm": label,
    "model": a.model,
    "harness": "claude -p isolated",
    **result,
    **{k: sum(u[k] for u in usage) for k in ("tokens", "output_tokens", "turns", "cost_usd", "seconds")},
    "tool_uses": sum(u["turns"] for u in usage),
    "session_error": any(u["error"] for u in usage),
    **row_extra,
    "note": f"run {a.n}",
}
with open(a.results or os.path.join(here, "results.jsonl"), "a") as f:
    f.write(json.dumps(row) + "\n")
print(json.dumps({k: row[k] for k in ("case", "arm", "score", "total", "failed", "spec", "tokens", "turns")}))
