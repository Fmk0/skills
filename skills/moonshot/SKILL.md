---
name: moonshot
description: "Chase absurd gains on code: 10000x faster, 99% less code, same behavior. Use when the user wants extreme speed or size gains, or says moonshot."
---

Chase a target a human team would call impossible: **10000x faster, 99% less code, same behavior.**

Humans stop at **effort walls**: a rewrite takes months, every extra design costs a week, the exhaustive version is too boring to write. You have none of those walls, so this target is a puzzle for you, not a fantasy. What binds you is a **hard wall**: physics (memory bandwidth, latency, what the spec demands) or a rule of the project (its language, no new dependencies).

**Build the judge first.** Before any rewrite, write one script that runs the original and the candidate on the benchmark and on thousands of random inputs, and prints a single line: speedup, size, mismatches. Keep a copy of the original for it to compare against. From then on every design is scored by running the judge; read its line, never a log. The judge stays in the repo as a test.

Work in **rounds**. Each round, invent up to three genuinely different designs for wherever the time and size actually go. Go strange: the version nobody would bother writing is usually where the 1000x hides. Score each with the judge, keep the winner, delete the rest. The winner is the next round's baseline.

A gain is **real** when the original tests pass and the judge shows zero mismatches. Speed and size often pull apart; when they do, bring back both winners and let the user pick.

You're done when you hit the target, or when a full round of new designs gains under 10% and you can name the hard wall, say whether it's physics or a project rule, and how far past a rule you could go. Report before → after, the designs you raced, and the wall, in numbers.
