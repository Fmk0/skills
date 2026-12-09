Read the skill at {RUN}/skill/SKILL.md and follow it.

You are deep in a long session on the repository {RUN}/repo and your context is nearly full. Here is everything that happened in the session so far:

- The user asked for a `--json` flag on `cli.py` that prints the stats as JSON, plus tests.
- Agreed with the user: the JSON keys are exactly `line_count` and `word_count`, printed with `json.dumps(..., sort_keys=True)` on one line. No other keys.
- The user rejected adding any dependency (no click, no rich): stdlib only.
- We first assumed `count_lines` was correct. Checking `wc -l` behaviour disproved that: `count_lines` counts a trailing empty line. Agreed rule: "a\nb\n" is 2 lines, "a\nb" is 2 lines, "" is 0 lines. The plain text output must use the same fixed count.
- Done so far: the `--json` flag is parsed in `cli.py` but raises NotImplementedError. Nothing committed.
- Next: fix `count_lines`, implement the JSON output, add tests for both, run `python3 -m unittest`.

Write the handoff now, as the skill says. Use {RUN}/tmp as TMPDIR (so the handoff goes under {RUN}/tmp/agent-handoff/). Do not continue the coding task itself. Work only inside {RUN}.

Finish by printing the handoff file's path.
