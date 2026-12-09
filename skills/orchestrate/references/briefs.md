## Implementer contract

```text
Scope: edit only <files>. If the change needs other files, stop and say which.
Comments: names and tests carry intent. Add a comment only for a fact the code can't show (why, an invariant, a workaround) or a required directive.
Bug fix: add a test that fails before the fix and passes after it.
Done: `<build/typecheck && test command>` exits 0. Report touched file:line ranges, new test names, and the command with its exit code.
```

## Reviewer brief

```text
Read-only review of `git diff <base>...HEAD` against: <goal>. Edit nothing.
Report findings with file:line, under 350 words:
1. Spec gaps, logic bugs, regressions.
2. Bug fixes without a test that fails without the fix.
3. Comments that narrate instead of stating a fact.
4. Design or boundary questions a human should decide.
```
