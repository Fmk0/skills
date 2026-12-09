---
name: polish
description: "Polish a website in waves until a goal is met: simulated personas in headless Playwright find issues, fixes land, cheap checks retest, a ledger tracks progress. Use on /polish or for UX audits and persona testing."
compatibility: "Python 3.10+ with Playwright; Node with Playwright for the check templates. Works with or without subagents."
---

Polish a site in **waves** until it meets a **goal**, spending as few model tokens as possible: scripts check everything a script can, and models only judge what needs judgment.

The tools live in this skill's `tools/` folder: `TOOLS="<this skill's folder>/tools"`. Use a Python that has Playwright (`python3 -c "import playwright"`; if it's missing, `pip install playwright && python3 -m playwright install chromium`). `README.md` is the manual for every file format.

## Set up once

- `python3 "$TOOLS/init.py"` creates `persona-study/` with `study.json` and `personas.md`. Fill in `study.json` (fields in `README.md`), above all `about` (everything a persona knows about the site), `url`, `known_limits` (things not to file as bugs) and `verify`.
- Trim `personas.md` to the 4-8 visitors who matter for this site.
- Serve a **production-like build**: dev servers skip compression and security headers and produce false findings. `templates/serve-prod.sh <build dir> <Caddyfile>` serves a static build behind Caddy in Docker; write a Caddyfile with `encode zstd gzip` and the site's real security headers. If `study.json` defines `start`, `bash "$TOOLS/serve.sh" up|down|reset` runs the server. On a live site, stay read-only.
- Agree the **goal** with the person in numbers, such as "0 open high-severity issues and every persona reaches its goal", and save it in `study.json` as `goal`.

## Wave 0: baseline

`python3 "$TOOLS/new_run.py" --label baseline`, then `python3 "$TOOLS/scan.py" persona-study/runs/<id>`. The scan is free (no model) and catches broken links, overflow, unnamed controls and console errors; if `scan.md` has a "Not scanned" section, fix `scan` in `study.json` and rerun. Then run every persona once, validate and synthesise.

## Each wave

1. **Fix.** Group open issues into packages that own different files (`templates/COMMON.md` and `templates/PKG-template.md`), each with measured BEFORE values and a numeric acceptance check. Make small shared-layout edits yourself before parallel workers start.
2. **Every fix leaves a check.** Each package adds its acceptance checks to `persona-study/checks.mjs` (start from `templates/verify.mjs`). They pile up into a regression suite that costs no model tokens: `BASE_URL=<url> ROUTES=/,/about/ node persona-study/checks.mjs` exits 1 on any failure (set `PLAYWRIGHT_PATH` if Node can't find Playwright). Before trusting a fix, confirm it is in the checkout actually being served (`git status`, `git worktree list`).
3. **Retest cheapest first.** Run `scan.py` and `checks.mjs` (both free). Then run only the personas with items in their `retest/NN.txt`, which `new_run.py --prev <last id>` writes, plus 1-2 personas not used last wave for fresh eyes. Run the full roster again only to confirm the goal once it looks met.
4. **Ledger.** `python3 "$TOOLS/history.py"` and `python3 "$TOOLS/compare.py" --study persona-study <prev> <id>` give one progress line per wave: open issues by severity, personas reaching their goal, failing checks. `history.py --retest persona-study/runs/<id>` tallies fixed, still-open and regressed retest items. Read those, not raw reports, unless a finding needs a closer look.

**Stop** when the confirming full run meets the goal, or after two waves that close no issues; then report what blocks the goal. Finish with `build_report.py` (`--lean` drops embedded images) and `node "$TOOLS/check_report.mjs"` for the HTML report.

## Running personas

One agent per persona, each told to read `runs/<id>/BRIEF.md`, given its persona line and `persona-NN@example.com`, and told to write `runs/<id>/reports/NN.json` (prompt in `templates/persona-task.md`). Personas need variety more than strength, so use free models first: the `brainstorm` row of `~/.config/agent-skills/models.md` if it exists. A persona whose report fails `validate.py` twice moves to the `small` row. Run 5-7 in parallel, spread personas across model families, and give the persona with the most varied results a second run on another model. Source code stays frozen while personas run. With no subagents, lean harder on `scan.py` and `checks.mjs` and run fewer personas yourself, one at a time.

`python3 "$TOOLS/validate.py" persona-study/runs/<id>` must exit 0. Relaunch missing or invalid reports and never write them by hand. Reproduce high-severity bugs yourself, then write `runs/<id>/synthesis.json` (`references/synthesis-schema.md`).

## Lessons that cost real time

- Measure with DOM queries, computed styles, bounding boxes and the accessibility tree. Screenshots cost tokens and hide the numbers.
- Keyboard tests need real `Tab` and `Escape` keystrokes; `element.focus()` misses focus traps and popovers that close on scroll.
- Parallel fixes collide on shared CSS class names, inline-script CSP hashes and JSON shapes that other pages read. Integrate on the production-like server and rerun the checks.
- Kill only your own server, by port (`kill $(lsof -ti tcp:<port>)`), never with a broad `pkill -f`.
- Never invent owner facts (names, photos, dates, claims); list them under "Needs the owner".
- Personas are simulations: report counts ("3 of 6 hit this"), not percentages. Use only test accounts and test data.
- `python3 "$TOOLS/export.py" persona-study/runs/<id> --open --high` turns findings into agent prompts without a browser.
