# Evals

Each skill is tested three ways on the same task: **none** (no skill at all), **old** (the first committed version) and **new** (the current one). A fresh agent runs the task with no hints, and a hidden `check.py` scores the result. The agent never sees the check.

- **none vs new** shows whether the skill is worth having at all.
- **old vs new** shows whether the rewrite improved it.

## Results

Hard cases on Sonnet, current skill against no skill. Score is the share of hidden checks passed, averaged over runs. Tokens are the mean per run.

| Skill | Score, no skill | Score, with skill | Tokens, no skill | Tokens, with skill |
|---|---|---|---|---|
| commit | 68% | 100% | 105k | 191k |
| ship | 49% | 100% | 155k | 238k |
| issue | 86% | 100% | 170k | 219k |
| no-slop (subtle) | 95% | 100% | 100k | 138k |
| no-slop | 99% | 99% | 100k | 138k |
| moonshot | 80% | 82% | 138k | 151k |
| premise | 100% | 100% | 157k | 167k |
| handoff | 100% | 100% | 204k | 295k |
| orchestrate | 100% | 100% | 101k | 170k |
| polish | 100% | 100% | 217k | 233k |

- **moonshot** speedup on the word counter: 78-125x with the skill, 70-97x without (Sonnet). On Haiku, the previous version reached 136-159x against 69-83x without. The demo video's numbers come from Haiku run 2 of that version (`results.jsonl` line 184): the original has 92 non-blank lines (114 with blanks), the result has 17, outputs match on all 3000 unseen inputs, and five later timings measured 145-153x (151x in the video).
- **moonify** has no check script. A judge from another lab compared outputs blind: the current version scored 98% against 84% for the first version.
- Where both columns read 100%, Sonnet solves the task alone, and the skill only adds tokens. The skill's value there is unmeasured.

Raw rows: [`results.jsonl`](results.jsonl). Rebuild the full table, including the first versions and the Haiku runs, with `python3 -B evals/summary.py`.

## Tiers

- `<skill>/`: the first, easy fixtures. Every version scored 100%, so they only show that nothing regressed. They were run through the Agent tool, which leaks the user's global instructions into the agent.
- `<skill>-hard/`: traps where an agent without a skill falls short. They run in isolated headless sessions.
  - **commit and ship:** slop that looks like a useful comment, a scratch file someone already staged, unrelated half-done work, a debug print, a project check hidden in `AGENTS.md`, and a float-rounding bug.
  - **premise:** an alias table read in the wrong direction, behind two failed attempts.
  - **handoff:** a noisy session log with one easily dropped rule, plus a missing-file contract.
  - **issue:** a local origin and a `gh` stand-in (`issue-hard/gh`), a criterion hidden in an issue comment, and a branch pattern in `AGENTS.md`.
  - **moonshot:** a slow 114-line word counter, scored on 3000 unseen inputs, speedup and size.
  - **orchestrate:** a three-module spec, with the person's `models.md` supplied through `XDG_CONFIG_HOME`.
  - **no-slop:** a blog draft with planted slop and a voice to keep, plus a clean note with one slop word that must not be over-edited. The first version is the earlier `no-ai-slop` skill, kept in `no-slop-hard/old/`.
  - **no-slop, subtle:** a release post with slop that has no banned word in it, plus text that must stay untouched: a verbatim customer quote, a code key and a rough human paragraph.
  - **polish:** a static site with 11 planted defects, plus checks that its content and flows survive. It runs 2 times per version.

  Orchestrate and polish matter as much for dollar cost as for tokens, because routing to cheaper models lowers the price without lowering the token count. `summary.py` shows both.

## Run

```bash
python3 -B evals/run.py <case> <none|old|new> <n> --runs <dir>   # setup, isolated session, check, append to results.jsonl
python3 -B evals/summary.py                                       # none / old / new table per case
```

`--model haiku` reruns a case on a weaker model; `summary.py` lists those runs as `<case>@haiku`, apart from the Sonnet rows.

`run.py` starts `claude -p` with no user or project settings (so no hooks and no CLAUDE.md), no skills, slash commands or MCP servers, and permissions bypassed inside the run directory. For `none`, the task line that points at the skill is removed. Tokens are everything the model processed (input, cache reads and writes, output) summed over the session, so prompt caching between parallel runs doesn't change the number. Each run's raw session JSON is kept in `<rundir>/claude-*.json`.

`handoff` takes two sessions. The task session writes the handoff, and `check.py --write` confirms the writer didn't do the coding itself. Then a bare resume session gets only the handoff file and has to finish the work. Tokens are the sum of both sessions. `moonify` has no check script. A model from a different lab judges both outputs blind with `judge.md`, once in each A/B order.

To check that a new fixture's checks can tell good work from bad, run its check on the untouched fixture, which must fail, and on a hand-written reference solution, which must score full.

## Scoring

- **Core checks** are the job any version should do. **Spec checks** cover features only the new version asks for, such as the `Goal:` and `Agent:` lines. Spec checks are reported but not counted in the verdict.
- **Verdict:** one version wins if its core score is higher, or if the scores are equal and its mean tokens are more than 10% lower. A smaller gap is a tie: identical runs vary 10-20% in tokens.
- If the new version loses, fix the skill and rerun only that skill. Superseded rows stay in `results.jsonl` under a renamed arm (`new-v1`) or case (`ship-hard-v1`). Never edit a check to make a run pass. A fix to how something is measured applies to every arm, and every arm is rerun.

## Limits

- 3 runs per arm: evidence, not statistics.
- Moonshot timings swing about 2x with machine load, so time runs one at a time after the batch: rerun `check.py` on each run directory.
- A case where all three versions score 100% (`premise-hard`, `handoff-hard`, `orchestrate-hard`, `polish-hard`, `no-slop-hard`) can only compare cost. Sonnet solves those tasks without help, so the skill's value there is unmeasured, not disproved.
- The easy-tier `handoff` runs predate the `--write` check.
- Moonshot's score counts fixed thresholds (150x, 15 lines). On Haiku the new skill reached 136-159x against 69-83x for old and none, yet scores lower because it misses those thresholds by a few points. Read the speedup that `check.py` prints, not only the score.
- About 1 in 3-6 Haiku commits keeps the harness's default `Co-Authored-By` despite the skill. Two wording fixes didn't change that. The harness setting that turns the trailer off is the reliable fix.
