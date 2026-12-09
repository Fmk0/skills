---
name: ship
description: "Verify, clean comment slop, commit with Goal and Agent trailers, and push in one pass without pausing. Use on /ship or when asked to ship changes."
compatibility: "Requires git. Uses the GitHub CLI (gh) when origin is on github.com."
---

**Ship** in one pass, no pauses: green check, clean diff, a commit saying what changed, why and which model did it, push. Stop only for an unfixable check, a secret about to be staged, a rejected push, no git identity, or a repo not ready (detached, mid merge or rebase, nothing to commit). Chain steps with no decision between them into one shell call.

1. **Green:** `git status --short; git log -5 --format=%s; <main check>` (from `AGENTS.md`/`CLAUDE.md`, `package.json`, `Makefile`, or `pytest`/`cargo test`/`go test`). Exit 0 required; fix root causes, never weaken tests.
2. **Clean the changed lines:** drop comments rewritable from the code (narration, restating docstrings, banners, edit logs, commented-out code, ownerless TODOs) and debug prints; keep why/invariants/workarounds, directives, shebangs, licenses. Rerun the check if code changed.
3. **Stage on purpose:** `git add <paths>; git diff --cached --stat`, leaving out `.env*`, keys, scratch and unrelated work.
4. **Commit as the user:** on github.com with `gh` signed in and the `commit` skill beside this one, run its `scripts/github-identity.sh --set`; else the repo identity. No `Co-Authored-By`. `git commit -F <file> && git log -1 --format='%an <%ae>%n%B'` with:

   ```text
   <what changed, imperative, ≤72 chars, repo style>

   Goal: <why, one line>
   <1-3 lines of facts>

   Agent: <exact model id> (<harness>, effort <level>)
   ```

   Add an `Agent:` line with role per other model that wrote or reviewed code; `unknown` beats a guess. Fix a wrong author or hook-added lines with `git commit --amend --reset-author -F <file>`.
5. **Push** (`-u origin HEAD` with no upstream). Hooks on, never force.

**Report once:** SHA, branch, check command and exit code, PR URL if open.
