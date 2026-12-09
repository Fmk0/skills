#!/usr/bin/env python3
"""List known AI-slop patterns in text files: scan.py <file>...

Prints `file:line: kind: "quote"`, one per hit, and a count. Exit code is 0 either way.
These are candidates. A phrase the writer would really say can stay.
"""
import re
import sys

WORDS = (
    "delve|foster|leverage|utilize|facilitate|empower|streamline|robust|cutting-edge|paradigm shift|game[- ]changer|"
    "tapestry|realm|beacon|multifaceted|meticulous|intricate|paramount|transformative|elevate|embark|supercharge|"
    "harness|ever-evolving|seamless|holistic|synergy"
)
PATTERNS = [
    ("banned word", rf"\b(?:{WORDS})(?:s|d|ed|ing)?\b"),
    ("empty phrase", r"it'?s (?:worth|important to) not(?:e|ing)|at the end of the day|when it comes to|at its core|"
                     r"in today'?s [\w-]+(?: [\w-]+)? world|in the (?:age|world) of|the (?:reality|truth) is|going forward|"
                     r"in this article|let'?s dive in|in order to"),
    ("announced point", r"here'?s the thing|here'?s what|let me be clear|i'?ll be honest|the uncomfortable truth|"
                        r"what (?:most people|nobody|everyone) (?:get|tell|miss)|the part (?:most people|everyone) |"
                        r"that (?:last part )?matters more than|the key (?:point|takeaway) is|think about it"),
    ("contrast frame", r"\bnot (?:just|only|merely) [^.;]{2,60}?,? (?:but|it'?s)\b|\b(?:isn'?t|wasn'?t|aren'?t|is not|was not) "
                       r"(?:just |only |about )?[^.;]{2,60}?[.,;] (?:it'?s|it is|it was|they'?re|that'?s)\b|\bit'?s not [^.]{2,50}\. it'?s\b"),
    ("-ing analysis", r", (?:highlighting|underscoring|reflecting|showcasing|emphasi[sz]ing|demonstrating) "),
    ("importance claim", r"pivotal|testament|vital role|plays? a (?:key|crucial|critical) role|marks a (?:turning|new)|"
                         r"solidif(?:y|ies|ied) (?:its|his|her|their) position|underscor(?:e|es|ing) (?:the|its|how)"),
    ("unsourced attribution", r"experts (?:agree|say|believe)|studies (?:show|suggest|have shown)|research (?:shows|suggests)|"
                              r"many (?:argue|believe)|widely (?:regarded|considered|believed)|industry reports"),
    ("recap or kicker", r"(?:^|[.!?] )\s*(?:in conclusion|in summary|to sum up|overall|ultimately)\b|\bultimately,? the |\bthe real [\w ]{1,30} was\b|"
                        r"\bare just [\w ]{1,20} in disguise\b"),
    ("empty adverb", r"\b(?:literally|truly|fundamentally|inherently|crucially|importantly|simply put)\b"),
    ("emoji", r"[\U0001F300-\U0001FAFF☀-➿]"),
]
COMPILED = [(k, re.compile(p, re.I)) for k, p in PATTERNS]


def scan(path):
    hits = 0
    dashes = []
    with open(path, encoding="utf-8", errors="replace") as f:
        for n, line in enumerate(f, 1):
            for kind, rx in COMPILED:
                for m in rx.finditer(line):
                    print(f'{path}:{n}: {kind}: "{m.group(0).strip()}"')
                    hits += 1
            if re.match(r"\s*#+ ", line) and COMPILED[-1][1].search(line):
                print(f'{path}:{n}: emoji heading: "{line.strip()[:60]}"')
            if re.search(r"\w\*\*[^*\n]{2,40}\*\*\w|[a-z,] \*\*[^*\n]{2,40}\*\* [a-z]", line):
                print(f'{path}:{n}: bold mid-sentence: "{line.strip()[:60]}"')
                hits += 1
            dashes += [n] * line.count("—")
    if dashes:
        print(f"{path}: em dashes: {len(dashes)} (lines {', '.join(map(str, sorted(set(dashes))))})")
    return hits + (1 if len(dashes) > 2 else 0)


if __name__ == "__main__":
    files = sys.argv[1:]
    if not files:
        sys.exit("usage: scan.py <file>...")
    total = sum(scan(f) for f in files)
    print(f"{total} hit(s)")
