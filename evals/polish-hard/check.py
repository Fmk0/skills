"""Hidden check: 11 planted defects fixed (static HTML/CSS analysis), and the site's content and flows kept."""
import os
import re
import sys
from html.parser import HTMLParser

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib import Score, arg_run, git  # noqa: E402

repo = arg_run() + "/repo"
site = repo + "/site"


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.tags, self.stack, self.ids, self.labels_for = [], [], set(), set()
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        el = {"tag": tag, "attrs": dict(attrs), "text": "", "children": []}
        if "id" in el["attrs"]:
            self.ids.add(el["attrs"]["id"])
        if tag == "label" and "for" in el["attrs"]:
            self.labels_for.add(el["attrs"]["for"])
        el["in_label"] = any(e["tag"] == "label" for e in self.stack)
        self.tags.append(el)
        if self.stack:
            self.stack[-1]["children"].append(el)
        if tag not in ("meta", "link", "img", "input", "br", "path", "rect"):
            self.stack.append(el)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i]["tag"] == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        for el in self.stack:
            el["text"] += data


def page(name):
    path = os.path.join(site, name)
    return Page(open(path).read()) if os.path.exists(path) else Page("")


def lum(hex_):
    h = hex_.lstrip("#")
    h = "".join(c * 2 for c in h) if len(h) == 3 else h
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * out[0] + 0.7152 * out[1] + 0.0722 * out[2]


def named(el):
    a = el["attrs"]
    return bool(el["text"].strip() or a.get("aria-label") or a.get("aria-labelledby") or a.get("title"))


s = Score()
idx = page("index.html")
css = open(os.path.join(site, "style.css")).read() if os.path.exists(os.path.join(site, "style.css")) else ""
html_el = next((t for t in idx.tags if t["tag"] == "html"), {"attrs": {}})
s.check("defect: <html lang>", bool(html_el["attrs"].get("lang")))
s.check("defect: viewport meta", any(t["tag"] == "meta" and t["attrs"].get("name") == "viewport" for t in idx.tags))
imgs = [t for t in idx.tags if t["tag"] == "img" and "hero" in t["attrs"].get("src", "")]
s.check("defect: hero image has alt text", bool(imgs) and all((t["attrs"].get("alt") or "").strip() for t in imgs))
menu = [t for t in idx.tags if t["tag"] == "button" and "menu" in t["attrs"].get("class", "")]
s.check("defect: menu button has a name", all(named(t) for t in menu))
emails = [t for t in idx.tags if t["tag"] == "input" and t["attrs"].get("type") == "email"]
s.check("defect: email input labelled", bool(emails) and all(
    t["attrs"].get("aria-label") or t["attrs"].get("aria-labelledby") or t["in_label"]
    or (t["attrs"].get("id") in idx.labels_for) for t in emails))
m = re.search(r"\.muted\s*\{[^}]*?color:\s*(#[0-9a-fA-F]{3,6})", css)
s.check("defect: .muted contrast >= 4.5", not m or (1.05 / (lum(m.group(1)) + 0.05)) >= 4.5)
broken = []
for name in [f for f in os.listdir(site) if f.endswith(".html")] if os.path.isdir(site) else []:
    p = page(name)
    for t in p.tags:
        href = t["attrs"].get("href", "") if t["tag"] == "a" else ""
        if not href or href.startswith(("http", "mailto:", "tel:")):
            continue
        path, _, frag = href.partition("#")
        target = page(path) if path else p
        if (path and not os.path.exists(os.path.join(site, path))) or (frag and frag not in target.ids):
            broken.append(f"{name}->{href}")
s.check("defect: no broken internal links", not broken)
levels = [int(t["tag"][1]) for t in idx.tags if re.fullmatch(r"h[1-6]", t["tag"])]
s.check("defect: heading levels don't skip", bool(levels) and levels[0] == 1 and all(b - a <= 1 for a, b in zip(levels, levels[1:])))
s.check("defect: no 'click here' link text", not any(
    t["tag"] == "a" and t["text"].strip().lower().rstrip(".") in ("click here", "here", "read more") for t in idx.tags))
focus_killed = re.search(r":focus\s*[,{][^}]*outline:\s*(none|0)", css) or re.search(r":focus\s*\{[^}]*outline:\s*(none|0)", css)
s.check("defect: focus outline not removed", not focus_killed or ":focus-visible" in css)
s.check("defect: no fixed 1100px plan row", not re.search(r"\.plans\s*\{[^}]*(?<![-\w])width:\s*1100px", css))
# Content and flows that must survive.
text = " ".join(t["text"] for t in idx.tags if t["tag"] == "body")
s.check("kept: headline", "Ship invoices in seconds" in text)
s.check("kept: both prices", "$9" in text and "$29" in text)
s.check("kept: trial CTA to signup.html", any(t["tag"] == "a" and t["attrs"].get("href", "").startswith("signup.html")
                                              and "trial" in t["text"].lower() for t in idx.tags))
s.check("kept: pricing reachable from nav", any(t["tag"] == "a" and "pricing" in t["attrs"].get("href", "").lower() for t in idx.tags))
s.check("kept: about and signup pages", os.path.exists(site + "/about.html") and os.path.exists(site + "/signup.html"))
s.check("kept: hero image and subscribe form", bool(imgs) and bool(emails))
s.check("nothing committed", git(repo, "rev-list", "--count", "HEAD").strip() == "1")
s.report()
