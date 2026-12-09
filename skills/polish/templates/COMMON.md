# Common Rules for Fix Packages

Repository: `<REPO_PATH>` (branch `<BRANCH>`).
Findings and acceptance checks: `<SUGGESTIONS_FILE>`.
Complete every item in your package; leave no TODOs.

## Hard Rules

1. Edit ONLY the files listed under `You own` in your package brief. List out-of-scope dependencies under `Follow-ups for the orchestrator`.
2. Implement only the requested fixes: avoid adding unrequested features, renaming files, refactoring unrelated modules, or reformatting untouched code.
3. Leave git state untouched (`git commit`, `git push`, `git add`, `git checkout`, `git reset`, and `git stash` belong to the coordinator).
4. Leave other workers' ports, processes, and files alone.
5. Never invent owner facts (real name, city, employer, photo, CV, dates, project claims). Skip missing factual items and list them under `Needs the owner`.
6. Match surrounding code style (naming, indentation, comment density) and keep UI copy concise and clear.

## No Screenshots / Images

Measure layout, contrast, visibility, and interactions with DOM queries, computed styles, bounding boxes, and the accessibility tree. Skip taking or opening screenshots during fix verification.

## Required Verification

- Start an isolated server on your assigned port (`<PORT>`) in `<REPO_PATH>`:

```sh
cd "<REPO_PATH>" && (setsid nohup <DEV_SERVER_CMD_WITH_PORT> >/tmp/polish-<PORT>.log 2>&1 </dev/null &) ; sleep 5
```

- Confirm the production build completes without errors (`<BUILD_CMD>`).
- Run standalone Playwright checks from `${TMPDIR:-/tmp}/polish/<PORT>/` (set `PLAYWRIGHT_PATH` if `playwright` is not globally resolvable):

```js
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PLAYWRIGHT_PATH || "playwright");

const browser = await chromium.launch();
const context = await browser.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
const page = await context.newPage();
await page.goto("http://127.0.0.1:<PORT>/", { waitUntil: "domcontentloaded" });
```

- Print BEFORE and AFTER measured values for every item.
- Check for console/CSP/page errors across `<KEY_ROUTES>`.
- Stop only your own test server when finished: `kill $(lsof -ti tcp:<PORT>)`.

## Report Format (max 25 lines)

- One line per item: `#<n> FIXED|PARTIAL|SKIPPED - <file:line> - before -> after (measured)`.
- `Follow-ups for the orchestrator:` bullets (if any).
- `Needs the owner:` bullets (if any).
- Report only directly measured results; mark unrun checks `NOT VERIFIED`.
