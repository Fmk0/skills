#!/usr/bin/env python3
"""Shared Playwright session for persona agents and scan.py.

    import sys; sys.path.insert(0, "<this folder>")
    from persona_browser import session

    with session("<run folder>", "07", "mobile") as s:
        s.goto("/")                  # or s.resume() for the page the last script ended on
        s.controls()                 # print what can be clicked or filled
        s.click("Trade")
        s.fill("Symbol", "NVDA")
        s.shot("02-trade")           # prints the path to put in the report
        s.text()

Cookies, localStorage and the last URL carry over between scripts of the same persona. Console errors,
page errors and failed requests print after each action. s.page is the raw Playwright page.
"""
import contextlib
import json
import os
import re
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import sync_playwright

VIEWPORTS = {
    "desktop": (1280, 800, False),
    "wide": (1920, 1080, False),
    "tablet": (768, 1024, True),
    "mobile": (390, 844, True),
    "small": (360, 640, True),
}


def viewport_options(name):
    """A preset name or "WIDTHxHEIGHT" (touch below 800px wide) -> browser context options."""
    if name in VIEWPORTS:
        w, h, touch = VIEWPORTS[name]
    else:
        m = re.fullmatch(r"(\d+)x(\d+)", name)
        if not m:
            raise ValueError(f"unknown viewport {name!r}; use {', '.join(VIEWPORTS)} or WIDTHxHEIGHT")
        w, h = int(m[1]), int(m[2])
        touch = w < 800
    return {"viewport": {"width": w, "height": h}, "has_touch": touch, "is_mobile": touch}


def short_url(url):
    p = urlsplit(url)
    return (p.path or "/") + (f"?{p.query}" if p.query else "")


def first_visible(locators):
    for loc in locators:
        for i in range(min(loc.count(), 20)):
            if loc.nth(i).is_visible():
                return loc.nth(i)
    return None


def click_error(error):
    """The useful part of a Playwright click failure."""
    blocker = re.search(r"(<[^\n]{0,120}) intercepts pointer events", str(error))
    return f"covered by {blocker[1]}" if blocker else str(error).split("\n")[0]


class Collector:
    """Records console errors, page errors and failed requests of one page."""

    def __init__(self, page):
        self.events = []
        page.on("pageerror", lambda e: self._add("pageerror", str(e)))
        page.on("console", self._console)
        page.on("response", self._response)
        page.on("requestfailed", self._failed)

    def _add(self, kind, detail):
        self.events.append((kind, " ".join(detail.split())[:240]))

    def _console(self, message):
        text = message.text
        # Failed loads are already recorded with their URL by the request handlers.
        if message.type == "error" and not text.startswith("Failed to load resource"):
            self._add("console", text)

    def _response(self, response):
        if response.status >= 400:
            self._add("http", f"{response.status} {response.request.method} {short_url(response.url)}")

    def _failed(self, request):
        reason = request.failure or ""
        # ABORTED is a navigation cancelling its own requests; BLOCKED_BY_CLIENT is scan.py's write guard.
        if "ERR_ABORTED" not in reason and "ERR_BLOCKED_BY_CLIENT" not in reason:
            self._add("http", f"{reason} {request.method} {short_url(request.url)}")

    def drain(self):
        events, self.events = self.events, []
        return events


CONTROLS_JS = """() => {
  const out = [];
  for (const el of document.querySelectorAll('a[href],button,input,select,textarea,[role=button],[role=tab],[role=menuitem]')) {
    const r = el.getBoundingClientRect(), s = getComputedStyle(el);
    if (r.width < 2 || r.height < 2 || s.visibility === 'hidden' || el.type === 'hidden') continue;
    const name = (el.getAttribute('aria-label') || (el.labels && el.labels[0] && el.labels[0].innerText) ||
      el.innerText || el.placeholder || el.title || el.value || '').trim().replace(/\\s+/g, ' ').slice(0, 50);
    out.push(`${el.getAttribute('role') || el.tagName.toLowerCase()}: ${name || '(no name)'}${el.disabled ? ' [disabled]' : ''}`);
  }
  return [...new Set(out)];
}"""


class Session:
    def __init__(self, page, base, work, shots, persona):
        self.page, self.base, self.work, self.shots, self.persona = page, base, work, shots, persona
        self.errors = Collector(page)

    def _settle(self, wait_ms=1000):
        with contextlib.suppress(PlaywrightError):
            self.page.wait_for_load_state("domcontentloaded", timeout=10000)
        self.page.wait_for_timeout(wait_ms)
        for kind, detail in dict.fromkeys(self.errors.drain()):
            print(f"! {kind}: {detail}")

    def goto(self, path="/"):
        self.page.goto(urljoin(self.base, path), wait_until="domcontentloaded", timeout=30000)
        self._settle(1500)

    def resume(self):
        last = Path(self.work, "last_url.txt")
        self.goto(last.read_text().strip() if last.exists() else "/")

    def click(self, name):
        """Click the visible control with this name. Prints the options and returns False if there is none."""
        locators = []
        for exact in (True, False):
            locators += [self.page.get_by_role(r, name=name, exact=exact) for r in ("button", "link", "tab", "menuitem")]
            locators += [self.page.get_by_label(name, exact=exact), self.page.get_by_text(name, exact=exact)]
        target = first_visible(locators)
        if target is None:
            print(f"x nothing visible named {name!r}")
            self.controls()
            return False
        try:
            target.click(timeout=5000)
        except PlaywrightError as e:
            print(f"x could not click {name!r}: {click_error(e)}")
            return False
        self._settle()
        return True

    def fill(self, label, value):
        locators = [self.page.get_by_label(label), self.page.get_by_placeholder(label),
                    self.page.get_by_role("textbox", name=label)]
        target = first_visible(locators)
        if target is None:
            print(f"x no visible field named {label!r}")
            self.controls()
            return False
        try:
            target.fill(str(value), timeout=5000)
        except PlaywrightError as e:
            print(f"x could not fill {label!r}: " + str(e).split("\n")[0])
            return False
        self._settle(400)
        return True

    def controls(self, limit=60):
        items = self.page.evaluate(CONTROLS_JS)
        print("\n".join(items[:limit]) + (f"\n… {len(items) - limit} more" if len(items) > limit else ""))

    def text(self, limit=1500, selector="body"):
        body = re.sub(r"\n\s*\n+", "\n", self.page.locator(selector).first.inner_text(timeout=5000))
        print(body[:limit] + (f"\n… {len(body) - limit} more characters" if len(body) > limit else ""))

    def shot(self, name, full=False):
        self.page.screenshot(path=os.path.join(self.shots, f"{name}.png"), full_page=full)
        print(f"shot {self.persona}/{name}.png -> {os.path.join(self.shots, name)}.png")


@contextlib.contextmanager
def session(run, persona, viewport="desktop", url=None, **context_options):
    run = os.path.abspath(run)
    base = url or json.loads(Path(run, "run.json").read_text())["web"]
    work, shots = os.path.join(run, "work", persona), os.path.join(run, "shots", persona)
    os.makedirs(work, exist_ok=True)
    os.makedirs(shots, exist_ok=True)
    state = os.path.join(work, "state.json")
    options = {**viewport_options(viewport), **context_options}
    if os.path.exists(state):
        options.setdefault("storage_state", state)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(**options)
        s = Session(context.new_page(), base, work, shots, persona)
        try:
            yield s
        finally:
            with contextlib.suppress(PlaywrightError):
                context.storage_state(path=state)
                if s.page.url.startswith("http"):
                    Path(work, "last_url.txt").write_text(s.page.url)
            browser.close()
