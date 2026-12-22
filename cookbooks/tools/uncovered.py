"""List the commands in docs/API.md that no cookbook names, by API section.

    python3 cookbooks/tools/uncovered.py
"""
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
api = (ROOT / "docs/API.md").read_text()
cmds = {}
for sec in re.split(r"\n## ", api)[2:]:              # skip the preamble and the contents
    title = sec.split("\n", 1)[0]
    for m in re.finditer(r"^### `(\w+)\(", sec, re.M):
        cmds[m.group(1)] = title
used = set(re.findall(r"\b\w+\b", "".join(p.read_text() for p in ROOT.glob("cookbooks/*/cookbook.md"))))
missing = defaultdict(list)
for c, t in cmds.items():
    if c not in used:
        missing[t].append(c)
print(f"{len(cmds)} commands; {sum(map(len, missing.values()))} never named in a cookbook")
for t, cs in sorted(missing.items(), key=lambda kv: -len(kv[1])):
    print(f"\n## {t} ({len(cs)})\n" + ", ".join(sorted(cs)))
