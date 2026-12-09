---
name: no-slop
description: Remove AI-sounding patterns from a draft while keeping the writer's voice, or audit one without rewriting. Use on /no-slop or when asked to de-slop, tighten or humanize writing.
---

Slop is a sentence nobody in particular wrote. Remove it with the smallest edit, and leave the writer's voice, facts and rough edges alone.

## The run

1. **Read all of it.** Note what makes it theirs: vocabulary, bluntness, humor, hedges they mean, asides. Those stay.
2. **Scan.** `python3 <this skill's folder>/scripts/scan.py <files>` prints `file:line: kind: "quote"` for known patterns. It finds candidates only: quoted speech, code and a phrase the writer would plausibly say stay.
3. **Audit only** (asked to flag, check or scan): report each hit as `line: "quote" → fix in a few words`. Change nothing, give no score, don't guess whether an AI wrote it. Offer the edit.
4. **Edit.** Fix hits in place, then rescan: what's left should be hits you chose to keep. Reread once for what the scan can't see.
5. **Report** the edited text (or the files changed), then at most five lines on what you cut, grouped by pattern.

## What counts as slop

A sentence is slop when it could move unchanged into another writer's piece on another subject, or when it tells the reader what to think instead of showing why. Replace it with a fact, example or consequence already in the draft, or cut it.

- **Filler words and phrases:** `delve`, `leverage`, `robust`, `game changer`, "it's important to note", "in today's world", and adverbs that carry nothing (`just`, `truly`, `fundamentally`).
- **Announcing the point:** "Here's the thing", "let me be clear", "what most people miss", "that matters more than it sounds". State the point.
- **Contrast frames and reveals:** "not X, it's Y" becomes Y. A colon that stages a drumroll becomes a plain sentence.
- **Importance without a fact:** "a pivotal moment", "underscoring", "highlighting the commitment to". Say what happened and let the reader weigh it.
- **Attribution with no source:** "experts agree", "studies show". Name the source, or cut the claim. Never invent one.
- **Rhythm:** a run of same-shaped sentences or stacked fragments. Fix only when it reads robotic.
- **Endings:** a closing aphorism or a paragraph that recaps. Delete it and end on the last concrete point or next action.
- **Formatting:** emoji in headings, bold in mid-sentence, bullets where two sentences read better, headers over two lines, em dashes (none in short copy, two at most in long).

## What stays

- Every fact, name, number, date and quote, unchanged. Never add or generalize one. If a claim needs a source you don't have, flag it.
- Blunt, funny and rough lines, profanity, real hedges like "I think", digressions that give the writer a character.
- The structure, unless the structure is the problem. Say why if you move anything.

**Done when:** the rescan shows only deliberate keeps, every number and name matches the original, and the writer would recognize the piece as theirs.
