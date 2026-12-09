---
name: issue
description: "Take a GitHub issue to a reviewed PR: branch, test-first fix, fresh-context review, commit with Goal and Agent trailers, open the PR. Use on /issue N or when asked to work an issue."
compatibility: "Requires git and the GitHub CLI (gh)."
---

The issue's **acceptance criteria are the spec**; everything else serves them. Ask for the issue number if it's missing.

1. **Read.** `gh issue view N --json title,body,comments` (cap long threads with `| head -c 6000`). Write down the acceptance criteria; if the issue has none, derive them and state them in the PR. Read the repo's `AGENTS.md` or `CLAUDE.md` for build and test commands. Branch from the updated default branch as `fix/N-slug` or `feat/N-slug`, or the repo's own pattern.
2. **Build test-first.** For a bug, start with a test that fails for the reported reason. Match the surrounding style. Run narrow tests while working and the full relevant suite at the end.
3. **Review sized to the diff.** Under about 150 changed lines in three files or fewer: review it yourself in one separate pass that starts from `git diff <default>...HEAD`, not from memory, against the criteria. Bigger: give a read-only reviewer with a fresh context (a new subagent, not a fork) the issue text, the criteria and the diff. Either way, check: criteria met, repo conventions followed, bugs, missing tests, regressions.
4. **Fix every finding**, or give a one-line reason it's wrong or out of scope. Rerun the suite.
5. **Ship.** Commit the way the `commit` skill does: comment sweep, the user as author, then `Goal:` and one `Agent:` line per model that wrote or reviewed code, with its exact model id and role. No `Co-Authored-By` lines. Push and open the PR with `Closes #N`. The PR body carries the goal, what changed, the test commands with their results, and the Agent lines.

**Report** the PR URL, the checks run with their results, and the findings fixed or declined.
