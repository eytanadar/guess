"""What a dropped file could be for, beyond opening it as a new graph: the page asks
uses(session, path) and runs the one answer, or offers a choice when there are several.

  Pajek .clu / .vec / .per / .cls        readPartition / readVector / readPermutation / readCluster
  numbers under a *Vertices header       the same, by what the numbers look like
  a table that names this graph's nodes  open as a new graph, or read it against this graph:
                                         item-set pairs (readSets), a matrix (readMatrix),
                                         a list of names (readNames)

[] means nothing special: the page opens it the usual way (makeFromFile, execfile, ...)."""
import keyword
import os
import re

_NUM = re.compile(r"[-+]?(\d+\.?\d*|\.\d+)([eE][-+]?\d+)?")
_INT = re.compile(r"[-+]?\d+")
_TABLES = {".csv", ".tsv", ".txt", ".tab"}


def _var(session, stem, fallback):
    """A variable name for a result: the file's name when that's free, else fallback."""
    name = re.sub(r"\W", "_", stem)
    ok = lambda n: n.isidentifier() and not keyword.iskeyword(n) and n not in session.ns  # noqa: E731
    return name if ok(name) else fallback if ok(fallback) else fallback + "_"


def _pajek_values(text):
    """(values, had a header) when the text is one number per line under an optional
    *Vertices header (Pajek .clu/.vec/.per/.cls), else None."""
    lines = [s for s in (raw.strip() for raw in text.splitlines()) if s and not s.startswith("%")]
    header = bool(lines) and re.fullmatch(r"\*vertices\s+\d+", lines[0], re.I) is not None
    vals = lines[1:] if header else lines
    if not vals or not all(_NUM.fullmatch(v) for v in vals):
        return None
    return vals, header


def uses(session, path):
    """[[label, code], ...] for the file at path (see the module docstring)."""
    if path.lower().endswith(".zip"):                     # several graph files inside: pick one
        from .connectors import zip_graphs
        from .project import is_project
        if is_project(path):                              # a GUESS project: unpack it and run __init__.gy
            return [["a GUESS project: run its __init__.gy", f"openProject({path!r})".replace("'", '"')]]
        inside = zip_graphs(path)
        q = repr(path).replace("'", '"')
        return [[m, f"makeFromFile({q}, {m!r})".replace("'", '"')] for m in inside] if len(inside) > 1 else []
    if path.lower().endswith((".gz", ".bz2", ".xz", ".zst")):
        return []
    with open(path, encoding="utf-8-sig", errors="replace") as fh:
        text = fh.read(262144)
    ext = os.path.splitext(path)[1].lower()
    q = repr(path).replace("'", '"')
    pv = _pajek_values(text)
    by_ext = {".clu": "readPartition", ".vec": "readVector", ".per": "readPermutation", ".cls": "readCluster"}
    if pv is not None and (ext in by_ext or pv[1]):
        vals = pv[0]
        if ext in by_ext:
            return [[by_ext[ext], f"{by_ext[ext]}({q})"]]
        if not all(_INT.fullmatch(v) for v in vals):
            return [["a Pajek vector: a number for each node", f"readVector({q})"]]
        ints = [int(v) for v in vals]
        n = len(session.graph._nodes)
        out = [["a Pajek partition: a class for each node", f"readPartition({q})"]]
        if sorted(ints) == list(range(1, len(ints) + 1)):
            out.append(["a Pajek permutation: each node's place in an order", f"readPermutation({q})"])
        if len(ints) < n and len(set(ints)) == len(ints) and all(1 <= i <= n for i in ints):
            out.append(["a Pajek cluster: some of the nodes, by number", f"readCluster({q})"])
        return out
    if ext not in _TABLES or not session.graph._nodes:
        return []
    from .gexf import _rows, rows_kind
    kind, rows = rows_kind(_rows(text))
    if len(rows) < 2 or kind in ("edges", "nodes"):         # Source/Target or Id columns: a graph, as always
        return []
    names = {str(x).lower() for n in session.graph._nodes_list() for x in (n._name, n.label) if x is not None}
    share = lambda cells: sum(c.lower() in names for c in cells) / max(1, len(cells))  # noqa: E731
    stem = os.path.splitext(os.path.basename(path))[0]
    new = ["a new graph (replacing this one)", f"makeFromFile({q})"]
    width = max(len(r) for r in rows)
    if kind == "matrix" and share(rows[0][1:]) >= 0.5:
        m = _var(session, stem, "matrix_")
        return [new, ["a matrix over this graph's nodes (readMatrix)", f"{m} = readMatrix({q})\n{m}"]]
    if width == 1 and share([r[0] for r in rows]) >= 0.5:
        s = _var(session, stem, "named")
        return [new, ["a list of this graph's nodes, to select (readNames)", f"{s} = readNames({q})\nselect({s})"]]
    if width >= 2:
        first, second = [r[0] for r in rows[1:]], [r[1] for r in rows[1:] if len(r) > 1]
        if share(first) >= 0.5 and share(second) < 0.2:
            s = _var(session, stem, "sets")
            return [new, ["sets of this graph's nodes, e.g. gene → term, for enrichment (readSets)",
                          f"{s} = readSets({q})\nlen({s})"]]
    return []
