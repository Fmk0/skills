# Synthesis Schema (`synthesis.json`)

`build_report.py` reads `runs/<id>/synthesis.json`; everything except `themes`, `bugs`, and `roadmap` is optional. `headline_html`, `lede_html`, `method_html`, and `caption_html` accept HTML; every other field is escaped.

## Example

```json
{
  "site": "Example",
  "title": "Example · persona usability review",
  "date": "2026-11-03",
  "build": "main at 1a2b3c4",
  "headline_html": "First run: the site explains itself,<br>the forms do not",
  "lede_html": "One paragraph, may use <code>HTML</code>.",
  "kpi_notes": {"clarity": "Why this number", "ease": "...", "first": "..."},
  "top_points": [{"quote": "In the persona's voice.", "text": "What it means."}],
  "good": [{"title": "What worked", "body": "Keep this."}],
  "wanted": [{"title": "Saved searches", "body": "...", "count": 8}],
  "remove": [{"title": "Dead toggle", "body": "...", "count": 5}],
  "missing": [{"title": "Journey gaps", "items": ["No onboarding.", "No way back."]}],
  "not_yet": ["More home-page widgets before the core flow is finished."],
  "themes": [{"key": "signup", "title": "Sign-up hides the rules", "body": "...", "fix": "...", "hits": ["01", "05"]}],
  "bugs": [["high", "Sign-up rules are hidden", "01,05,15", "open", "Detail, including how to reproduce.", "signup-rules-hidden"]],
  "roadmap": [{"pri": "P0", "when": "next", "label": "Close the first-run holes", "items": [["Show the name rules", "Put them under the field.", "S", "A beginner signs up without guessing."]]}],
  "images": [{"file": "images/01-home.jpg", "alt": "Home page at 1366x768", "caption_html": "The first screen."}],
  "method_html": "<div class=\"sectionhead\"><h2>Method</h2></div><p>How the run was set up, what was sandboxed, what the caveats are.</p>"
}
```

## Field Rules

- **`bugs`**: `[severity, title, persona_ids, status, detail, stable_id?]`.
  - `severity`: `high` | `med` | `low`
  - `persona_ids`: comma-separated two-digit IDs (for example `"01,05,15"`)
  - `status`: `open` | `fixed` | `regressed` | `verified` | `reported` | `data` (`data` marks environment artifacts rather than product bugs)
  - `stable_id`: optional explicit kebab-case ID. Always provide explicit IDs for issues tracked across runs; without one the title is slugged, and editing the title breaks ledger continuity.
- **`themes`**: `[{key, title, body, fix, hits? | needles?}]`. `themes[].hits` (array of persona IDs) is authoritative; `needles` are substrings used to match persona reports only when `hits` is absent.
- **`roadmap`**: `[{pri, when, label, items}]` where each item is `[title, detail, effort, success_measure]` and `effort` is `S`, `M`, or `L` (`pri` uses `P0`, `P1`, `P2`).
- **`good`, `wanted`, `remove`, `missing`, `not_yet`**: optional narrative sections that turn the output from a bare defect dump into a usability review.
- **`images`**: copy ~4 telling screenshots from `shots/` into `runs/<id>/images/` as JPEG (`build_report.py` resizes via Pillow when available and embeds them).
- **Retest carry-forward**: Carry open issue IDs from the baseline run forward and set each status (`fixed`, `regressed`, `open`) from what retesters observed; run `history.py --retest runs/<id>` to tally retest answers first.
