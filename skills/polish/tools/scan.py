#!/usr/bin/env python3
"""Open every reachable view at several screen sizes and record mechanical defects. No model needed.

Usage: python3 scan.py <study>/runs/<id> [--url URL] [--viewports desktop,mobile] [--max-views N]
                                         [--allow-writes]

Writes <run>/scan.md (short, personas read it), <run>/scan.json and <run>/shots/scan/*.png.

Views are the configured paths, same-origin links found on them, and each navigation button or tab, once
per "setup" (clicks that put the app in a mode). Settings live in study.json under "scan":
  {"paths": ["/"], "setups": {"default": []}, "nav": "nav a, nav button, [role=tab]",
   "viewports": ["desktop", "tablet", "mobile", "small"], "max_views": 30, "skip": ""}
A setup step is the name of a button or text to click; prefix "?" to click it only when it is showing
(a welcome dialog, a cookie banner).

Every request that is not GET, HEAD or OPTIONS is blocked unless --allow-writes, so a scan cannot change
data through them (WebSocket messages are not covered). Set AXE_PATH to an axe.min.js to add axe checks.
"""
import argparse
import json
import os
import re
import sys
from urllib.parse import urljoin, urlsplit

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from persona_browser import (Collector, PlaywrightError, click_error, first_visible, short_url,  # noqa: E402
                             sync_playwright, viewport_options)

DEFAULTS = {
    "paths": ["/"],
    "setups": {"default": []},
    "nav": "nav a, nav button, [role=tab]",
    "viewports": ["desktop", "tablet", "mobile", "small"],
    "max_views": 30,
    "skip": "",
}
DESTRUCTIVE = r"delete|remove|reset|clear|kill|sign ?out|log ?out|\bbuy\b|\bsell\b|submit|send|\bpay\b|checkout|purchase|confirm|publish|unsubscribe|deactivate"

KINDS = [
    ("scan", "Not scanned"),
    ("pageerror", "Uncaught page errors"),
    ("http", "Failed requests"),
    ("console", "Console errors"),
    ("blank", "Blank views"),
    ("nav", "Navigation that could not be clicked"),
    ("obscured", "Controls covered or unreachable"),
    ("overflow", "Page wider than the screen"),
    ("unnamed", "Controls with no accessible name"),
    ("noalt", "Images without alt text"),
    ("small", "Touch targets under 24px"),
    ("document", "Document basics"),
    ("axe", "axe violations"),
]

CHECKS_JS = r"""(touch) => {
  const vw = document.documentElement.clientWidth, vh = window.innerHeight, found = [];
  const add = (kind, detail) => found.push([kind, detail]);
  const nameOf = el => {
    const by = (el.getAttribute('aria-labelledby') || '').split(/\s+/).map(i => document.getElementById(i)?.innerText || '').join(' ');
    const label = el.labels && el.labels.length ? el.labels[0].innerText : '';
    const value = ['submit', 'button', 'reset'].includes(el.type) ? el.value : '';
    const inner = el.matches('input,select,textarea') ? el.placeholder : el.innerText;
    const child = el.querySelector && el.querySelector('img[alt]:not([alt=""]),svg title,[aria-label]');
    return (el.getAttribute('aria-label') || by.trim() || label || value || inner || el.title ||
      (child && (child.getAttribute('alt') || child.getAttribute('aria-label') || child.textContent)) || '')
      .trim().replace(/\s+/g, ' ').slice(0, 60);
  };
  // Descriptions avoid positions and counters so the same defect groups across views.
  const describe = el => {
    if (!el) return 'nothing';
    const cls = typeof el.className === 'string' ? el.className.trim().split(/\s+/).slice(0, 2).join('.') : '';
    const name = nameOf(el).slice(0, 40);
    return el.tagName.toLowerCase() + (el.id ? '#' + el.id : cls ? '.' + cls : '') + (name ? ` "${name}"` : '');
  };
  const shown = el => {
    const r = el.getBoundingClientRect();
    return r.width > 1 && r.height > 1 && el.checkVisibility({opacityProperty: true, visibilityProperty: true})
      && getComputedStyle(el).pointerEvents !== 'none' && !el.closest('[inert],[aria-hidden=true]');
  };
  const root = document.documentElement;
  if (root.scrollWidth > vw + 1) {
    const wide = [...document.body.querySelectorAll('*')].filter(el => {
      if (el.getBoundingClientRect().right <= vw + 1) return false;
      for (let p = el.parentElement; p && p !== document.body; p = p.parentElement)
        if (getComputedStyle(p).overflowX !== 'visible') return false;
      return el.parentElement.getBoundingClientRect().right <= vw + 1;
    });
    add('overflow', `${root.scrollWidth - vw > 100 ? 'over 100px' : 'under 100px'} too wide: ${wide.slice(0, 3).map(describe).join(', ') || 'cause not isolated'}`);
  }
  const controls = [...document.querySelectorAll('a[href],button,input:not([type=hidden]),select,textarea,[role=button],[role=tab]')].filter(shown);
  for (const el of controls) {
    if (!nameOf(el)) add('unnamed', describe(el));
    const r = el.getBoundingClientRect();
    const inline = el.tagName === 'A' && getComputedStyle(el).display === 'inline';
    if (touch && !inline && (r.width < 24 || r.height < 24)) add('small', describe(el));
  }
  // Under an open dialog or full-screen sheet, the page behind is covered on purpose.
  const layer = [...document.querySelectorAll('body *')].filter(el => {
    const r = el.getBoundingClientRect();
    const modal = el.matches('[aria-modal=true],dialog:modal') ||
      (getComputedStyle(el).position === 'fixed' && r.width >= vw * 0.95 && r.height >= vh * 0.9);
    return modal && shown(el) && el.contains(document.elementFromPoint(vw / 2, vh / 2));
  }).pop();
  for (const el of controls.filter(e => !e.disabled && (!layer || layer.contains(e))).slice(0, 250)) {
    el.scrollIntoView({block: 'center', inline: 'center', behavior: 'instant'});
    const r = el.getClientRects()[0];
    if (!r) continue;
    const x = r.left + r.width / 2, y = r.top + r.height / 2;
    if (x < 0 || x > vw || y < 0 || y > vh) { add('obscured', `${describe(el)} stays off-screen`); continue; }
    const top = document.elementFromPoint(x, y);
    const viaLabel = el.labels && [...el.labels].some(l => l.contains(top));
    if (top && !el.contains(top) && !viaLabel) add('obscured', `${describe(el)} is under ${describe(top)}`);
  }
  window.scrollTo(0, 0);
  for (const img of document.images) if (!img.hasAttribute('alt') && shown(img)) add('noalt', (img.getAttribute('src') || '').slice(0, 80));
  if (document.body.innerText.trim().length < 20) add('blank', 'almost no visible text');
  if (!root.lang) add('document', 'html element has no lang attribute');
  if (!document.title.trim()) add('document', 'page has no title');
  return found;
}"""


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40] or "root"


class Scan:
    def __init__(self, browser, base, cfg, run, allow_writes):
        self.browser, self.base, self.cfg, self.run, self.allow_writes = browser, base, cfg, run, allow_writes
        self.findings, self.views, self.blocked, self.skipped = {}, [], set(), set()
        self.deny = re.compile("|".join(x for x in (DESTRUCTIVE, cfg["skip"]) if x), re.I)
        self.shots = os.path.join(run, "shots", "scan")
        os.makedirs(self.shots, exist_ok=True)
        axe = os.environ.get("AXE_PATH")
        self.axe = axe if axe and os.path.exists(axe) else None

    def record(self, kind, detail, where):
        self.findings.setdefault((kind, detail), set()).add(where)

    def guard(self, route):
        request = route.request
        if self.allow_writes or request.method in ("GET", "HEAD", "OPTIONS"):
            return route.continue_()
        self.blocked.add(f"{request.method} {short_url(request.url)}")
        return route.abort("blockedbyclient")

    def view(self, viewport, setup, path, nav):
        """Load one view in a clean context, check it, and return (nav names, links) found on it."""
        options = viewport_options(viewport)
        where = f"{viewport} {setup}:{path}" + (f" > {nav}" if nav else "")
        context = self.browser.new_context(service_workers="block", **options)
        try:
            context.route("**/*", self.guard)
            page = context.new_page()
            errors = Collector(page)
            page.goto(urljoin(self.base, path), wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(1500)
            for step in self.cfg["setups"][setup]:
                problem = self.setup_step(page, step)
                if problem:
                    self.record("scan", f'setup step "{step}" failed: {problem}', where)
                    return {}, []
            if nav:
                errors.drain()
                index = self.nav_names(page).get(nav)
                if index is None:
                    return {}, []
                try:
                    page.locator(self.cfg["nav"]).nth(index).click(timeout=5000)
                except PlaywrightError:
                    self.record("nav", f'"{nav}" is visible but cannot be clicked', where)
                    return {}, []
                page.wait_for_timeout(1500)
            shot = f"{viewport}--{slug(setup)}--{slug(path)}--{slug(nav or 'page')}.png"
            page.screenshot(path=os.path.join(self.shots, shot))
            for kind, detail in errors.drain() + [tuple(f) for f in page.evaluate(CHECKS_JS, options["has_touch"])]:
                self.record(kind, detail, where)
            if self.axe:
                page.add_script_tag(path=self.axe)
                for v in page.evaluate("async () => (await axe.run()).violations.map(v => `${v.impact}: ${v.id} - ${v.help}`)"):
                    self.record("axe", v, where)
            self.views.append({"view": where, "shot": f"shots/scan/{shot}"})
            links = page.eval_on_selector_all("a[href]", "els => els.map(a => a.href)")
            return self.nav_names(page), links
        except PlaywrightError as e:
            self.record("scan", "view could not be loaded or checked: " + str(e).split("\n")[0][:200], where)
            return {}, []
        finally:
            context.close()

    def setup_step(self, page, step):
        """Click one setup control. Returns what went wrong, or None."""
        name, optional = step.lstrip("?"), step.startswith("?")
        target = first_visible([page.get_by_role("button", name=name, exact=True), page.get_by_text(name, exact=True)])
        if target is None:
            return None if optional else "nothing visible with that name"
        try:
            target.click(timeout=5000)
        except PlaywrightError as e:
            return None if optional else click_error(e)
        page.wait_for_timeout(800)
        return None

    def nav_names(self, page):
        """Visible navigation controls as {name: index among all matches}."""
        names = page.eval_on_selector_all(self.cfg["nav"], """els => els.map(e => {
          const r = e.getBoundingClientRect();
          if (r.width < 2 || r.height < 2 || e.disabled || getComputedStyle(e).visibility === 'hidden') return '';
          return (e.getAttribute('aria-label') || e.innerText || e.title || '').trim().replace(/\\s+/g, ' ').slice(0, 50);
        })""")
        found = {}
        for i, name in enumerate(names):
            if name and name not in found:
                found[name] = i
        return found

    def walk(self, viewport):
        origin = urlsplit(self.base).netloc
        for setup, clicks in self.cfg["setups"].items():
            queue, seen, count = [(p, None) for p in self.cfg["paths"]], set(self.cfg["paths"]), 0
            while queue and count < self.cfg["max_views"]:
                path, nav = queue.pop(0)
                names, links = self.view(viewport, setup, path, nav)
                count += 1
                if nav:
                    continue
                for name in names:
                    # The setup buttons switch mode; they are covered by their own setup.
                    if any(name == step.lstrip("?") for other in self.cfg["setups"].values() for step in other):
                        continue
                    if self.deny.search(name):
                        self.skipped.add(name)
                    else:
                        queue.append((path, name))
                for link in links:
                    parts = urlsplit(link)
                    target = short_url(link) + (f"#{parts.fragment}" if parts.fragment.startswith("/") else "")
                    if parts.netloc == origin and target not in seen and not self.deny.search(target):
                        seen.add(target)
                        queue.append((target, None))
            if queue:
                self.record("scan", f"view limit reached, {len(queue)} views left", f"{viewport} {setup}")

    def write(self, per_kind=12):
        rows = sorted(self.findings.items(), key=lambda kv: (-len(kv[1]), kv[0]))
        json.dump({
            "url": self.base, "views": self.views, "axe": bool(self.axe),
            "blocked_writes": sorted(self.blocked), "skipped_controls": sorted(self.skipped),
            "findings": [{"kind": k, "detail": d, "where": sorted(w)} for (k, d), w in rows],
        }, open(os.path.join(self.run, "scan.json"), "w"), indent=1)
        out = ["# Page scan", "",
               f"{len(self.views)} views of {self.base}. Screenshots: `shots/scan/`. Full data: `scan.json`.",
               "These are mechanical checks; confirm one on screen before calling it a bug."]
        for kind, title in KINDS:
            group = [(d, sorted(w)) for (k, d), w in rows if k == kind]
            if not group:
                continue
            out += ["", f"## {title} ({len(group)})"]
            for detail, where in group[:per_kind]:
                more = f" +{len(where) - 2}" if len(where) > 2 else ""
                out.append(f"- {detail} [{'; '.join(where[:2])}{more}]")
            if len(group) > per_kind:
                out.append(f"- … {len(group) - per_kind} more in scan.json")
        notes = []
        if not self.axe:
            notes.append("axe was not run (AXE_PATH unset); only the built-in accessibility checks ran.")
        if self.blocked:
            notes.append(f"Blocked {len(self.blocked)} write requests; errors that follow from them are scan artefacts: "
                         + ", ".join(sorted(self.blocked)[:6]))
        if self.skipped:
            notes.append("Not clicked (may change data): " + ", ".join(sorted(self.skipped)[:10]))
        if notes:
            out += ["", "## Limits"] + [f"- {n}" for n in notes]
        open(os.path.join(self.run, "scan.md"), "w").write("\n".join(out) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run")
    ap.add_argument("--url")
    ap.add_argument("--viewports")
    ap.add_argument("--max-views", type=int)
    ap.add_argument("--allow-writes", action="store_true")
    a = ap.parse_args()
    run = os.path.abspath(a.run)
    if not os.path.isdir(run):
        sys.exit(f"no such run folder: {run}")
    study_cfg = os.path.join(run, "..", "..", "study.json")
    cfg = {**DEFAULTS, **(json.load(open(study_cfg)).get("scan", {}) if os.path.exists(study_cfg) else {})}
    if a.viewports:
        cfg["viewports"] = a.viewports.split(",")
    if a.max_views:
        cfg["max_views"] = a.max_views
    run_json = os.path.join(run, "run.json")
    base = a.url or (json.load(open(run_json))["web"] if os.path.exists(run_json) else None)
    if not base:
        sys.exit("no site URL: pass --url or create the run with new_run.py")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        scan = Scan(browser, base, cfg, run, a.allow_writes)
        for viewport in cfg["viewports"]:
            scan.walk(viewport)
        browser.close()
    scan.write()
    print(f"{len(scan.views)} views, {len(scan.findings)} distinct findings -> {os.path.join(run, 'scan.md')}")
    sys.exit(0 if scan.views else 2)


if __name__ == "__main__":
    main()
