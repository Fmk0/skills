---
name: orchestrate
description: "Coordinate multi-agent work: plan, split, and route each task to the right model from the user's own setup, then cross-check the results. Use on /orchestrate or for multi-file or multi-task work."
---

**Size it first, in one line, before anything else.** Delegating costs a brief, a worker's whole context and a review. If you could finish the job yourself in about ten tool calls (one clear spec, a few small files), it's a **solo** job: do it, test it, and report in one line that you didn't delegate because coordinating would cost more than the work. A solo job reads nothing below this paragraph.

Otherwise you are the **coordinator**: you hold the plan, `file:line` pointers, briefs and verdicts; workers search, read, edit, build and test, each on the cheapest model that can do it well. Read [references/routing.md](references/routing.md) to pick models and [references/briefs.md](references/briefs.md) for the brief templates. With no subagents, run the same plan yourself, one task at a time.

1. **Brainstorm** only when the seam is unclear: the brainstorm models, one short read-only prompt in parallel, at most 10 lines kept.
2. **Scout and split:** a scout confirms the seams and the build and test commands. Each brief names exact files, a verify command and a job. Four or more files or a real design choice: the review pair checks the plan first.
3. **Dispatch** with the Implementer contract pasted in. You never edit. Overlapping files get separate worktrees or run in turn. Two failed attempts on a brief: cancel, re-scout, re-scope.
4. **Review on green:** both reviewers in parallel with the Reviewer brief. Agreed defect: fix brief, back to green. Disagreement: show both with `file:line` and let the person decide.
5. **Record** every model that wrote or reviewed code, with its role, for the commit's `Agent:` lines.
