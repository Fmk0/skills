# Web persona study kit

Re-runnable usability study for any website: a roster of simulated users, each driven by its own agent
through a headless Playwright browser, then consolidated into one self-contained report with a cross-run
issue ledger. Run it before a release, or after fixing the previous run's findings, and compare.

Start with `SKILL.md` for the orchestration recipe. This file is the manual: what each piece is,
the exact JSON shapes, and how to debug it.

## Layout

```text
persona-study/                  # in the project under test
├── study.json                  # site name, about, url, start/stop/reset, known limits, repo/verify
├── personas.md                 # roster: NN Name — role (skill). details.
├── .gitignore                  # shots/, work/, exports/
└── runs/<id>/                  # one study
    ├── run.json                # id, date, commit, branch, dirty, label, prev, web, site
    ├── BRIEF.md                # rendered for this run; every persona reads it
    ├── personas.md             # snapshot of the roster used
    ├── reports/NN.json         # written by the persona agents
    ├── synthesis.json          # written by the orchestrator
    ├── retest/NN.txt           # open issues from the previous run on that persona's path
    ├── scan.md, scan.json      # mechanical defects from scan.py; personas read scan.md
    ├── images/                 # ~4 JPEGs used in the report
    ├── shots/NN/*.png          # raw evidence (gitignored)
    ├── work/NN/                # persona scripts (gitignored)
    ├── exports/                # generated fix prompts (gitignored)
    └── report.html             # built artifact
```

The tooling lives in `<skill-dir>/tools/`; nothing is copied into the project except the
study folder. Set `TOOLS="<skill-dir>/tools"` (for example `./skills/polish/tools` or the installed skill path). Every command accepts `--study DIR` (default `./persona-study`) or honours `PERSONA_STUDY`.

## study.json

| Field | Purpose |
|---|---|
| `name`, `about` | Context personas read before starting; `about` is their only explanation of the site. |
| `url` | Target address (local build or staging). |
| `start`, `stop`, `reset` | Shell commands for `serve.sh up/down/reset`; leave empty if you run the server yourself. |
| `known_limits` | Environment constraints not to file as bugs (no email delivery, stub payments, seeded data). |
| `signup`, `admin` | How to create an account and grant admin in test data, when applicable. |
| `repo`, `verify` | Included in exported fix prompts: repository layout and the check/test command. |
| `scan` | `scan.py` config: `paths`, `setups` (clicks entering a mode; `?` marks an optional dismiss), `nav` selector, `viewports`, `max_views`, and a `skip` regex for controls never to click. |
| `goal` | The polish loop's target in numbers, e.g. "0 open high issues; every persona reaches its goal". Tools ignore it; the coordinator checks it each wave. |

## Run it

```sh
TOOLS="<skill-dir>/tools"

python3 "$TOOLS/init.py"
$EDITOR persona-study/study.json persona-study/personas.md
bash "$TOOLS/serve.sh" up

python3 "$TOOLS/new_run.py" --label "after the signup fixes"
python3 "$TOOLS/scan.py" persona-study/runs/<id>   # site running
# launch one agent per persona line; each reads runs/<id>/BRIEF.md and writes reports/NN.json
python3 "$TOOLS/validate.py" persona-study/runs/<id>
# read the reports, write runs/<id>/synthesis.json, copy 4 screenshots to runs/<id>/images/
python3 "$TOOLS/build_report.py" persona-study/runs/<id>
node "$TOOLS/check_report.mjs" persona-study/runs/<id>/report.html
python3 "$TOOLS/compare.py" --study persona-study <prev> <id>
bash "$TOOLS/serve.sh" down
```

`serve.sh` runs the `start` command in the foreground under `setsid`, keeps its pid in `.serve.pid`, and waits
up to 60 s for `url` to answer. Use `bash "$TOOLS/serve.sh" reset` for the `reset` command (reseed, rebuild fixtures).

## Persona report schema

`reports/NN.json` is validated by `validate.py`:

- `id` matches the filename; `name`, `tagline`, `device`, `email`, `profile_setup`, `quote` are non-empty strings
- `skill` is 1-10 (1 = total beginner, 10 = expert)
- `scores` has `first_impression`, `clarity`, `ease`, `trust`, `would_return`, each 1-10, not all identical
- `journey` has 8-15 steps with `step`, `ok`, `friction` (0-3) and `note`
- `good`, `bad`, `wants`, `would_remove`, `missing` are lists
- `bugs[]` has `severity` (`low|med|high`) and `title`
- `retest[]` entries have `issue` and `still_present`
- `nps` is 0-10

See `BRIEF.md` for the annotated example the agents copy.

## Synthesis schema

`build_report.py` reads `synthesis.json`; everything except `themes`, `bugs` and `roadmap` is optional.
`headline_html`, `lede_html`, `method_html` and `caption_html` accept HTML; every other field is escaped.
See [references/synthesis-schema.md](references/synthesis-schema.md) for the full example.

| Key | Shape | Used for |
|---|---|---|
| `site`, `title`, `date`, `build` | strings | header and footer; `site` falls back to `study.json` |
| `headline_html`, `lede_html` | HTML strings | hero |
| `kpi_notes` | `{clarity, ease, first}` | captions under the KPI tiles |
| `top_points` | `[{quote, text}]` | "What matters most" |
| `good` | `[{title, body}]` | "What is good — keep it" |
| `wanted` | `[{title, body, count}]` | demand-ordered requests |
| `remove` | `[{title, body, count}]` | noise to cut |
| `missing` | `[{title, items:[...]}]` or `[string]` | journey/power-user gaps |
| `not_yet` | `[string]` | "Do not build yet" |
| `themes` | `[{key, title, body, fix, hits?\|needles?}]` | clustered issues; `hits` are persona ids |
| `bugs` | `[[sev, title, who, status, detail, id?]]` | deduplicated issue list |
| `roadmap` | `[{pri, when, label, items:[[title, detail, effort, success]]}]` | P0/P1/P2 columns |
| `images` | `[{file, alt, caption_html}]` | screenshot section |
| `method_html` | f-string evaluated with `{n}`, `{steps}`, `{bugs}`, `{avg_nps}`, `{nps_score}`, `{dim_avg[...]}`, `{mean(...)}`, `{R}` | Method tab |

Bugs: `sev` is `high|med|low`; `who` is a comma-separated persona id list; `status` is `open`, `fixed`,
`regressed`, `verified`, `reported` or `data`; `detail` should say how to reproduce. The optional sixth
element is the stable id. Without one the title is slugged, and a title edit breaks the link across runs.

Themes: `hits` wins; without it, `needles` are matched against each persona's `bad`, `wants`, `missing`,
`would_remove` and bug text.

Roadmap: effort `S` (a day), `M` (a week), `L` (a sprint or more). Keep `pri` values `P0`, `P1`, `P2`;
the report colours them from the prefix.

## What the report contains

Seven tabs, all from the JSON: **Summary** (KPIs, top points, good/wanted/remove/missing, six themes),
**Progress** (timeline, grade chart, regressions, per-persona NPS matrix, issue ledger), **Personas**
(filter by skill band/device, expandable journeys), **Themes**, **Bugs** (severity/status/text filters),
**Roadmap**, **Method**.

Every item has a checkbox. The selection bar builds a Fix / Investigate / Plan prompt with the run's commit,
branch, baseline and stable ids. The same prompt comes from `export.py` without a browser.

## Progress across runs

`history.py` recomputes everything from `runs/*/reports` and `runs/*/synthesis.json` on every call; there is
no cache, so a rebuilt old report shows only the runs up to that point.

- Timeline: date, days since the previous full report, commit/branch, NPS, five dimensions, issues by severity.
- Grades over time: inline SVG, fixed 0-10 scale, toggleable series.
- Regressions: any persona whose NPS or a dimension dropped by 2+ since the previous run.
- Per-persona NPS matrix with deltas and sparklines.
- Issue ledger: each stable id, first/last run, state (`open`, `fixed`, `regressed`, `not listed`, `data`),
  and the status letter in every run. Ids are the identity; titles can change.

`history.py --retest runs/<id>` tallies the personas' retest answers by id before the orchestrator decides.
`compare.py` prints the same deltas and the ledger in the terminal.

## Export to an agent

```sh
python3 "$TOOLS/export.py" persona-study/runs/<id> --open --high
python3 "$TOOLS/export.py" persona-study/runs/<id> --open --mode investigate --stdout
python3 "$TOOLS/export.py" persona-study/runs/<id> --issue install-guide-missing
python3 "$TOOLS/export.py" persona-study/runs/<id> --regressions --mode investigate
python3 "$TOOLS/export.py" persona-study/runs/<id> --all --kind Theme --mode plan
python3 "$TOOLS/export.py" persona-study/runs/<id> --list
```

The header uses `study.json`'s `repo` and `verify` fields and the run's `web` URL. `--json` writes the same
items as data. The default output is gitignored so an autopilot loop can pass the file to an agent.

## Troubleshooting

- **No site URL** — set `url` in `study.json` or pass `--url` to `new_run.py`.
- **`serve.sh up` never answers** — read `.serve.log`; the `start` command must stay in the foreground.
- **Playwright not found** — `scan.py` and `persona_browser.py` need Python Playwright in the `python3` interpreter you invoke.
  `check_report.mjs` uses the Node one; set `PLAYWRIGHT_PATH` for it.
- **Report images missing** — `build_report.py` needs Pillow to resize; without it the original bytes are
  embedded, so keep those images under ~900 px.
- **A persona report is invalid** — `validate.py` names the field; relaunch that persona rather than editing
  its report.
- **Names changed, ledger broke** — the stable id was derived from a title. Add explicit ids in `bugs` and
  keep them forever.
