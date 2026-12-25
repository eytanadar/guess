"""Generate docs/API.md from the live session: every Gython command with its
signature and docstring, grouped by the module that defines it, plus the
built-in fields. Run from py/:  .venv/bin/python tools/gen_api_docs.py
"""
import inspect
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from guess import Session  # noqa: E402
from guess.analysis import LAZY  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parents[2] / "docs" / "API.md"

from guess import docargs, helpdata  # noqa: E402

SECTIONS = helpdata.GROUPS


def signature(name, fn):
    try:
        sig = str(inspect.signature(fn))
    except (TypeError, ValueError):
        sig = "(...)"
    return f"{name}{sig}"


def markdown(doc):
    """A docstring as Markdown: runs of indented lines (the tables and examples in
    docstrings) become code blocks, so they keep their line breaks; prose wraps."""
    out, block = [], []
    for line in doc.split("\n"):
        if line.startswith(" ") and line.strip():
            block.append(line)
            continue
        if block:
            pad = min(len(b) - len(b.lstrip()) for b in block)
            out += ["", "```", *(b[pad:] for b in block), "```", ""]
            block = []
        out.append(line)
    if block:
        pad = min(len(b) - len(b.lstrip()) for b in block)
        out += ["", "```", *(b[pad:] for b in block), "```"]
    return "\n".join(out).strip("\n")


def arg_item(name, desc):
    """One list item; nested tables (lines starting with a space) become code blocks."""
    first, *rest = desc.split("\n")
    out, code = [f"- `{name}`: {first}"], []
    for l in rest + [""]:
        if l.startswith(" "):
            code.append(l[1:])
            continue
        if code:
            pad = min(len(c) - len(c.lstrip()) for c in code)
            out += ["", "  ```", *("  " + c[pad:] for c in code), "  ```"]
            code = []
        if l:
            out += ["", "  " + l]
    return out


def main():
    s = Session(lambda m: None)
    groups = {}
    commands = dict(s.system)
    commands.update({n: (o, "command") for n, o in s.ns.items() if hasattr(o, "formula_args") and n not in s.system})
    for name, (obj, kind) in sorted(commands.items(), key=lambda kv: kv[0].lower()):
        if kind != "command" or not callable(obj) or getattr(obj, "__name__", name) != name:
            continue                                  # old names (colorScale, clusterView) aren't listed
        groups.setdefault(helpdata.group_of(name, obj), []).append((name, obj))
    lines = [
        "# Gython API reference",
        "",
        "Generated from the docstrings by `py/tools/gen_api_docs.py`; do not edit by hand.",
        "In the console, `help(name)` shows the same text, and hovering a command name",
        "in an executed cell shows it as a tooltip.",
        "",
        "Commands can be called without parentheses when they take no arguments",
        "(`gemLayout` is `gemLayout()`). Colors are names (`red`), `\"r,g,b[,a]\"` or `\"#rrggbb\"`.",
        "",
        "## Contents",
        "",
    ]
    order = [k for k, _ in SECTIONS] + sorted(set(groups) - {k for k, _ in SECTIONS})
    titles = dict(SECTIONS)
    for k in order:
        if k in groups:
            title = titles.get(k, k)
            anchor = title.lower().replace(",", "").replace("(", "").replace(")", "").replace(":", "").replace(" ", "-")
            lines.append(f"- [{title}](#{anchor}) ({len(groups[k])})")
    lines += ["- [Examples](#examples)", "- [Fields](#fields)", "- [Gython syntax](#gython-syntax)", ""]
    for k in order:
        if k not in groups:
            continue
        lines += [f"## {titles.get(k, k)}", ""]
        for name, fn in groups[k]:
            doc = inspect.getdoc(fn) or ""
            lines += [f"### `{signature(name, fn)}`", ""]
            before, args, after = docargs.split(doc)
            lines += [markdown(before) if before else "_(no description)_", ""]
            if args:
                lines += ["**Arguments**", ""]
                for a, d in args:
                    lines += arg_item(a, d)
                lines.append("")
            if after:
                lines += [markdown(after), ""]
    lines += ["## Examples", "", "The same examples are searchable in the app's Help panel and command palette (Cmd/Ctrl+K).", ""]
    for group, items in helpdata.EXAMPLES:
        lines += [f"### {group}", ""]
        for title, code, _tags in items:
            lines += [f"**{title}**", "", "```python", code, "```", ""]
    g = s.graph
    lines += ["## Fields", "", "Built-in node fields:", "", "| field | type | default |", "|---|---|---|"]
    for f in g.node_schema.values():
        lines.append(f"| `{f.name}` | {f.type} | {f.default!r}{' (read-only)' if f.readonly else ''} |")
    lines += ["", "Built-in edge fields:", "", "| field | type | default |", "|---|---|---|"]
    for f in g.edge_schema.values():
        lines.append(f"| `{f.name}` | {f.type} | {f.default!r}{' (read-only)' if f.readonly else ''} |")
    lines += ["", "Computed node fields (calculated the first time they are used, by name or",
              "as `n.<field>`; `recompute()` after editing the graph): "
              + ", ".join(f"`{k}`" for k in LAZY) + "; edge field `betweenness`.", ""]
    lines += [
        "## Gython syntax", "",
        "Gython is Python 3 plus these graph operators (see the CHI 2006 paper):", "",
        "| expression | meaning |", "|---|---|",
        "| `freq > 10` | elements whose field matches (`==`, `!=`, `<`, `>`, `<=`, `>=`, `like`) |",
        "| `(freq > 10).color = blue` | setting a field on a set sets it on every element |",
        "| `a & b`, `a \\| b` | intersection / union of element sets |",
        "| `a -> b`, `a <- b` | directed edges from a to b / from b to a |",
        "| `a <-> b`, `a - b` | undirected edges between a and b |",
        "| `a ? b` | any edges between a and b |",
        "| `s.difference(t)` | set difference |",
        "| `bob[1999].color` | a value in a saved state |",
        "| `Node rcontains 5` | range queries (`rcontains`, `roverlaps`, `rcontained`) |",
        "| `g.nodes`, `g.edges` | all nodes / edges |",
        "| `sel` | the current display selection |",
        "",
    ]
    OUT.write_text("\n".join(lines))
    print(f"wrote {OUT} ({sum(len(v) for v in groups.values())} commands)")


if __name__ == "__main__":
    main()
