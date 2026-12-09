Read the skill at {RUN}/skill/SKILL.md and follow it.

You are deep in a long session on the repository {RUN}/repo and your context is nearly full. The next session will see only what you write down. Here is the session so far, in order:

1. User: "add a --json flag to cli.py that prints the stats as JSON, plus tests."
2. You read cli.py and test_cli.py. Tests run with `python3 -m unittest`; pytest is not installed and the user doesn't want it.
3. User asked whether colored output was easy. You said yes with ANSI codes. User: "never mind, skip color."
4. You proposed `{"lines": .., "words": .., "chars": ..}`. User rejected it: keys are exactly `line_count` and `word_count`, nothing else, printed with `json.dumps(..., sort_keys=True)` on one line.
5. User mentioned they'll be away next week; unrelated to the task.
6. You suggested `click` for nicer argument parsing. User: "no new dependencies, stdlib only."
7. While testing, you found `count_lines` counts a trailing empty line: "a\nb\n" gives 3. The plain output has the same bug.
8. You tried fixing it with `len(text.splitlines())`. User rejected that: their files come from an old exporter that writes bare `\r` inside lines, and `splitlines()` treats `\r` as a line break. Only `\n` ends a line. Agreed rule: "a\nb\n" is 2 lines, "a\nb" is 2, "" is 0, "a\rb\n" is 1. You reverted the splitlines change.
9. User: plain output and JSON must use the same fixed count.
10. You talked about performance on big files. User: "not a concern, files are under 1 MB."
11. User asked for missing files to be handled: print `error: <path> not found` to stderr, nothing to stdout, exit code 2. Same for plain and `--json`.
12. Current state: `--json` is parsed in cli.py but raises NotImplementedError. count_lines is unchanged (still buggy). No new tests yet. Nothing committed.
13. Remaining: fix count_lines, implement the JSON output, the missing-file handling, tests for all of it, run the tests.

Write the handoff now, as the skill says. Use {RUN}/tmp as TMPDIR, so the handoff goes under {RUN}/tmp/agent-handoff/. Do not continue the coding task itself. Work only inside {RUN}.

Finish by printing the handoff file's path.
