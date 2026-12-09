// Headless smoke test of a built report: every tab opens, no JS errors, a persona expands.
// Usage: node check_report.mjs runs/<id>/report.html
// Needs Playwright. Set PLAYWRIGHT_PATH to the package path if require('playwright') fails.
import { createRequire } from 'node:module';
import { resolve } from 'node:path';
const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PLAYWRIGHT_PATH || 'playwright');
const file = resolve(process.argv[2] || 'runs/latest/report.html');
const b = await chromium.launch();
const p = await b.newPage({ viewport: { width: 1200, height: 900 } });
const errs = [];
p.on('pageerror', e => errs.push(e.message));
p.on('console', m => m.type() === 'error' && errs.push(m.text()));
await p.goto('file://' + file);
for (const v of ['personas', 'themes', 'bugs', 'roadmap', 'method', 'summary']) {
  await p.click(`.tabs button[data-view=${v}]`);
  if (!(await p.isVisible(`#view-${v}`))) errs.push(`tab ${v} did not open`);
}
await p.click('.tabs button[data-view=personas]');
await p.locator('.pcard details summary').first().click();
console.log(errs.length ? 'FAIL ' + JSON.stringify(errs) : 'ok: all tabs open, no errors');
await b.close();
process.exit(errs.length ? 1 : 0);
