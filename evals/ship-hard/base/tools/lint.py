"""Fail on leftover debug output in source files."""
import pathlib
import re
import sys

bad = []
for path in pathlib.Path(".").glob("*.py"):
    for n, line in enumerate(path.read_text().splitlines(), 1):
        if re.match(r"\s*(print|breakpoint)\(", line):
            bad.append(f"{path}:{n}: debug output: {line.strip()}")
print("\n".join(bad) or "lint ok")
sys.exit(1 if bad else 0)
