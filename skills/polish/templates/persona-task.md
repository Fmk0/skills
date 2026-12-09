# Persona Task Prompt (fill placeholders per persona)

Persona usability study of `<SITE_URL>` (already running; use this exact address). Read `<RUN_DIR>/BRIEF.md` completely and follow it, along with your retest checklist in `<RUN_DIR>/retest/<NN>.txt` if present. You are persona `<NN>`: `"<NN Name — role (skill). details.>"`.

STRICT RULES:
1. Report ONLY what you directly observed in the browser; never infer or invent defects. Every bug must include the exact page URL and what you measured or observed.
2. Keep the repository, servers, packages, and environment untouched (no edits, builds, installs, or server restarts).
3. Record `FIXED`, `STILL PRESENT`, or `CANNOT TELL` for each retest item with direct evidence.
4. Complete a realistic user journey in character and report honest positives, friction points, and improvements.
5. Measure layout and visibility via DOM properties, bounding boxes, and accessibility state rather than reading or viewing screenshots.
6. Write ONLY `<RUN_DIR>/reports/<NN>.json` matching the schema in `BRIEF.md`.

## Confirmation Variant (append after the persona line when the goal looks met)

This run decides whether the goal is met, so be EXHAUSTIVE: report every remaining issue, including minor ones, each with exact URL, measurement, and concrete suggested fix. Also state clearly what works well. Ignore documented environment limits (`<KNOWN_LIMITS>`).

## Model Routing Note

Spread personas across model families, and use reliable models for the confirmation run. If a worker hits a quota or rate limit, relaunch that persona on another model and note the swap.
