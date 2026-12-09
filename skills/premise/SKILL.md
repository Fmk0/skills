---
name: premise
description: "2-strike debug breaker. After two failed fix-and-verify attempts on the same target, test the shared assumption before trying a third patch."
---

Two fixes for the same bug failed in a row. Both rested on a **premise** nobody checked, and a third guess will most likely rest on it too.

Write the premise as one sentence: "I assumed X runs before Y", "I assumed field Z is set in this payload". Then run **one probe**: the smallest read-only command that proves or breaks it, such as a search, one test with its log, or a single print. If code you've already read breaks the premise, that read was the probe.

If the probe breaks the premise, you've found the real cause: fix that and rerun the test. If the premise holds, stop patching and report what you proved and what is still unknown. Leave test assertions alone unless the spec itself changed.
