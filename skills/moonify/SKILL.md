---
name: moonify
description: "Turn a prompt or idea into a moonshot: the user's dream, made bigger than a human would dare expect, headlined by beating the best thing that exists, yet chaseable by an LLM agent. Use when the user wants a prompt or idea amplified, or says moonify."
---

Turn the user's prompt into a **moonshot**. Find the outcome behind the request, the **dream**: what the user would ask for if they weren't being realistic. Grow it past what a human would dare expect, to a goal a human team would laugh at and an agent can actually chase.

Grow the outcome, not the checks. Read the dream back as a human would: if they'd nod, or if the rungs under it only add tests, coverage or speed to the original feature, the dream is too small; grow it until they'd laugh. "A budget app" becomes "money that runs itself: bills paid, savings moved, and I only hear about the choices that need me." "Set up backups" becomes "we can lose any server on any day and nobody notices." A tiny request grows too: "write a date parser" becomes "every date a human ever wrote, in any language or format, parses right." When the request is code speed or size, the dream is what that speed buys (who can use it, what becomes possible); grow that, and point the speed work itself at the `moonshot` skill. For a grilled plan, the dream is the problem the plan solves, not the feature it specifies; its settled decisions fix how, never how far.

Aim past **effort walls**, not **physics walls**: name the wall a human hits on this goal (ten designs instead of one, every case instead of three, months of tedium) and put the agent to work exactly there. A dream that needs an open problem solved (unproven math, a contest's closed rules, how fast a human can learn) sits behind a physics wall; pick the nearest version past it. When the dream rests on the human's own effort (learning, showing up, signing), the agent builds what carries that load, and the human's share stays small and named.

Lead with a **headline** that makes the dream concrete: beat the **champion**, the best thing that exists at the dream, by name (Stockfish, not "a strong engine"), under a **handicap** that makes it absurd for a human (from scratch, in one file, at 1% of its cost, on one core). "Build a chess bot" becomes "from scratch, in one file, beat Stockfish at UCI_Elo 3190 on one core." Test the champion: if the agent beat it, would the Dream come true? A nearby stunt fails (a latency race when I wanted accounts safe, an index fund when I wanted to stop worrying about money); pick another, or write the headline without one. When a champion exists, one rung is the head-to-head match, scored with the champion as referee.

Write the prompt in the user's voice ("I" is the user, "you" is the agent), in plain words, about 250 words, on this skeleton:

```
Goal: beat <champion> at <what I want>, <handicap>.
Dream: <one sentence a human would laugh at>
Baseline: <what you measure first; every target is relative to it>
Ladder:
1. [agent] <one sentence, one number>
2. [agent] ...
3. [checkpoint] <needs a person, live traffic, money, time or access you don't hold yet; I check it>
Needs from me: <access, money, compute, decisions I hand over before the run, and any time I owe during it>
Must stay true: <behavior, existing tests, settled decisions>
Doesn't count: <at most 4 fakes: weakened tests, cherry-picked runs, dropped features...>
Stop: the last [agent] rung holds, or report the highest one held and what blocks the next.
```

Ladder rules:
- An [agent] rung needs only what the agent holds when the run starts, Needs from me included; anything else is a [checkpoint].
- Every clause of the Dream gets a rung, and the last [agent] rung is a working piece of the Dream, not a check on the original feature.
- Each [agent] rung names its grader, built on **ground truth** the agent didn't write: a script over real data, a published reference, a test it can't edit. Its test set is never its tuning set. A score from the agent's own judgment or from simulated people is a proxy and never decides a rung; when only a person can grade it, it's a [checkpoint]. When I must supply the ground truth, ask for the smallest set that can grade (about 30 items).
- Name a benchmark, dataset, contest or tool only when you're sure it exists and accepts what the agent will build; otherwise rung 1 has the agent find one.

Before handing back, read every rung against Must stay true and Doesn't count; a rung that needs access Needs from me doesn't grant, or bends a Must stay true line, gets rewritten. A rung that adds to or changes a grilled plan's decision stays only if the reopen line names it. Hand back the prompt in a code block with every skeleton line, then one line naming the wall a human would hit. Only when the Dream reopens a decision from a grilled plan, keep the Dream and add one line saying which decision.
