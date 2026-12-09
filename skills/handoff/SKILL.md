---
name: handoff
description: "Write a compact git-anchored handoff file outside the repo before clearing or switching threads, around ~90k tokens or after repeated stalled fixes."
---

A **handoff** lets a fresh session resume from one short read instead of re-deriving everything. Write one when context passes ~90k tokens, the thread runs long, or fixes keep stalling.

Anchor it to git first: `git status -sb; git log -3 --oneline`. Outside a repo, use the folder name and `no-git`.

Write `${TMPDIR:-/tmp}/agent-handoff/<repo>-<branch>.md` (create the folder with `mkdir -p -m 700`), at most 40 lines, never inside the working tree:

- **Anchor:** absolute repo path, branch, short HEAD, clean or dirty
- **Done:** files changed and commit SHAs
- **Next:** the exact next step
- **Decided:** choices already agreed, so nobody argues them again
- **Disproved:** assumptions this session proved wrong
- **Verify first:** the narrowest command to run on resume

Give the user the path and suggest a fresh session that starts by reading it.
