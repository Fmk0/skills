# Routing: your models

Routing comes from the person's own setup, kept in **`${XDG_CONFIG_HOME:-$HOME/.config}/agent-skills/models.md`**. Read it first: a few hundred tokens instead of a catalog lookup on every run.

**Rebuild it** on first run, when it is more than 7 days old, when a listed model fails, or on `/orchestrate refresh`. List every model your harness can launch right now (its provider and model catalog tool if it has one, otherwise the models your subagent tool accepts), then pick the **best** model for each job. Best means best at that job, not best overall:

| Job | Best is | Effort |
|---|---|---|
| brainstorm | 2-4 free or cheapest models from different families: variety beats strength | lowest |
| scout | fast and cheap, reliable at tool calls and at reading large files | low |
| small | the cheapest model that gets a one-file edit right the first time | low |
| refactor | the strongest coder at a moderate price | medium |
| hard | the strongest reasoner, whatever it costs | high |
| review | the two strongest from different labs, so their blind spots differ | medium |

Rank models in this order of evidence:
1. **This person's track record** (bottom of the file) beats everything else.
2. **General knowledge:** a family's newest generation beats its older ones; its flagship beats its fast, mini or flash versions. Free variants are often rate-limited or trimmed: fine for brainstorming, risky for edits. When two models look alike, take the cheaper.
3. **Still unsure:** ask the person once and write the answer down. If you can't ask, treat the model as mid-tier and mark it `unranked`.

Write one row per job: the primary (provider, model id, the effort option's name and value) and a fallback, from a different provider where possible. Pass effort explicitly whenever a model has the option, because some default to high and quietly multiply the cost; leave it out for models that have none. The person can edit the file any time, and their edits win and survive rebuilds: keep rows they changed and their `Excluded:` line, and never route to an excluded model. A job with only one usable model gets that model. A review with only one lab gets two fresh contexts on the same model, and the report says so, since a model family grading itself misses its own blind spots.

**Track record:** when a model fails a brief twice, or a reviewer finds a real defect in its work, add one dated line under `## Track record` and demote it at the next rebuild. When a cheaper model keeps passing a job's briefs, promote it.

**No subagents at all:** run the same plan yourself, one task at a time, with the same briefs and checks.

