---
name: commit
description: "Clean comment slop, then commit with a factual message and Agent trailers naming the model that did the work, and push. Use on /commit or when asked to commit."
compatibility: "Requires git. Uses the GitHub CLI (gh) when origin is on github.com."
---

A commit tells a reader **what changed, why, and which agent model did it**. Chain every step that needs no decision into one shell call.

1. **State:** `git status --short; git diff --stat; git log -8 --format=%s`. Stop if not a repo, detached, mid merge/rebase/cherry-pick, or nothing to commit.
2. **Sweep the changed lines.** Delete comments someone fluent could rewrite from the code (narration, signature-restating docstrings, banners, edit logs, commented-out code, ownerless TODOs) and debug output. Keep facts the code can't show (why, invariants, upstream bugs), API contracts, directives, shebangs, license headers. Skip generated, vendored and Markdown files. Then `git diff --check` and the fast check.
3. **Stage on purpose:** `git add <paths>; git diff --cached --stat`. Stop and ask before staging `.env*`, keys or tokens, or mixing unrelated work.
4. **Author is the user:** on github.com with `gh` signed in, `bash <this skill's folder>/scripts/github-identity.sh --set`; else the repo's identity; none means stop and ask. No `Co-Authored-By`.
5. **Commit:** message in a temp file, `git commit -F <file> && git log -1 --format='%an <%ae>%n%B'`.

   ```text
   <what changed, imperative, ≤72 chars, repo style>

   Goal: <why, one line>
   <1-3 lines of facts>

   Agent: <exact model id> (<harness>, effort <level>)
   ```

   Add an `Agent:` line with its role for each other model that wrote or reviewed code; `Agent: unknown` beats a guess. Wrong author or hook-added lines: `git commit --amend --reset-author -F <file>`.
6. **Push** (`-u origin HEAD` with no upstream). Never force or skip hooks; on rejection, report and offer `git pull --rebase`.

**Report** SHA, subject, branch, comments removed, and anything left out.
