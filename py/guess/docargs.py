"""The `Arguments:` block of a command docstring.

    Arguments:
        name        what it is (one or more lines; continuation lines go
                    deeper than the names)
        other       ...

split(doc) returns (text before, [(name, description)], text after).
"""
import re

_ARG = re.compile(r"(\*{0,2}\w+)(?:\s{2,}(.*))?$")


def split(doc):
    lines = (doc or "").split("\n")
    try:
        i = next(k for k, l in enumerate(lines) if l.strip() == "Arguments:")
    except StopIteration:
        return doc or "", [], ""
    args, base, col, j = [], None, None, i + 1
    while j < len(lines):
        l = lines[j]
        if not l.strip():
            j += 1
            continue
        ind = len(l) - len(l.lstrip())
        if ind == 0:
            break
        if base is None:
            base = ind
        m = _ARG.match(l.strip()) if ind == base else None
        if m:
            args.append([m.group(1), (m.group(2) or "").strip()])
            col = len(l) - len(l.lstrip()) + l.strip().find(m.group(2)) if m.group(2) else None
        elif ind > base and args:
            col = ind if col is None else col
            if ind > col:                       # a nested table: keep its line breaks
                args[-1][1] += "\n " + l[col:].rstrip()
            elif "\n" in args[-1][1] and args[-1][1].rsplit("\n", 1)[1].startswith(" "):
                args[-1][1] += "\n" + l.strip()      # text after a nested table
            else:
                args[-1][1] = (args[-1][1] + " " + l.strip()).strip()
        else:
            break
        j += 1
    before = "\n".join(lines[:i]).rstrip()
    after = "\n".join(lines[j:]).strip("\n")
    return before, [tuple(a) for a in args], after
