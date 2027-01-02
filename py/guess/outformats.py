"""Output formats: how the console shows a value.

Every value shown in the console (a top-level expression, print(), show())
goes through render(). It works out the value's *kind* (a node, a set of
nodes, a set of groups, ...) and the format chosen for it:

  1. the one given for this value      x >> table, show(x, "summary")
  2. the one set for the command       setFormat("louvainClusters", table)
  3. the one set for the kind          setFormat("groups", table)
  4. the default ("list": the linked output GUESS has always printed)

A format is a function from a value to output segments (or None to pass the
value on to the default). Users can register their own: a function taking the
value and returning something printable (strings, nodes, lists, ...), which is
then shown linked as usual.
"""
import re

from .model import NODE, DistinctValues, Edge, Field, GSet, GuessError, Node

KINDS = {
    "node": "a node (v4)",
    "edge": "an edge (v4-v7)",
    "set": "a set or list of nodes/edges (dept == 'dept1')",
    "groups": "a set of groups (groupBy(dept), louvainClusters())",
    "values": "the distinct values of a field (dept.distinct)",
    "fieldvalue": "one element's field value (v4.dept)",
    "dict": "a dict holding nodes/edges",
    "other": "anything else",
}

TABLE_ROWS = 500          # rows sent to the page (the rest are linked, not shown)


class Format:
    """An output format. Call it with options to get a configured copy
    (table(degree, dept), table(sort=degree)); put it after >> to show a
    value with it (louvainClusters() >> table)."""

    def __init__(self, name, fn, doc="", opts=None, kinds=None):
        self.name, self.fn, self.doc = name, fn, doc
        self.opts = dict(opts or {})
        self.kinds = kinds         # kinds it handles (None: any)

    def __call__(self, *fields, **opts):
        if self.name == "heatmap" and any(isinstance(f, Node) for f in fields):
            raise GuessError("heatmap draws a matrix (x >> heatmap); to color nodes by distance from a node, use heatMap(node)")
        if fields:
            opts["fields"] = list(fields) + list(opts.get("fields") or [])
        return Format(self.name, self.fn, self.doc, {**self.opts, **opts}, self.kinds)

    def __getitem__(self, key):
        """table["a", "b"] is table("a", "b"): the columns (fields) to show or plot."""
        return self(*(key if isinstance(key, tuple) else (key,)))

    def __rrshift__(self, value):
        return Formatted(value, self)

    def render(self, ctx):
        return self.fn(ctx, **self.opts)

    def __repr__(self):
        extra = ", ".join(f"{k}={_opt_repr(v)}" for k, v in self.opts.items())
        return f"<format {self.name}{'(' + extra + ')' if extra else ''}>"


def _opt_repr(v):
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(_opt_repr(x) for x in v) + "]"
    return v.name if isinstance(v, Field) else repr(v)


class Formatted:
    """A value paired with the format to show it in (what x >> table gives)."""

    piped = False      # made by >> (shown, then passed on when another >> follows)
    stands_for = None  # what >> channel uses instead of the rows (bestClusters' winning field)

    def __init__(self, value, fmt):
        self.value, self.fmt = value, fmt

    def __repr__(self):
        return plain_text(self.value)

    def __str__(self):
        """The value as text through its format (as print() shows it):
        f"{s >> count} nodes" is "3 nodes"."""
        if _session is None:
            return plain_text(self.value)
        return seg_text(render(_session, self.value, fmt=self.fmt))

    def __format__(self, spec):
        return format(str(self), spec)


class Rows(Formatted):
    """A table's rows (a list of dicts) to show as a table that also works as the list:
    for r in t, t[0], len(t)."""

    def __iter__(self):
        return iter(self.value)

    def __getitem__(self, k):
        return self.value[k]

    def __len__(self):
        return len(self.value)

    def __bool__(self):
        return True


def seg_text(seg):
    """The plain text of an output segment (what it shows, without links)."""
    if seg is None:
        return ""
    if isinstance(seg, str):
        return seg
    if isinstance(seg, (list, tuple)):
        return "".join(seg_text(x) for x in seg)
    if isinstance(seg, dict):
        if "tbl" in seg:
            t = seg["tbl"]
            lines = ["\t".join(map(str, t["cols"]))]
            lines += ["\t".join(seg_text(c) for c in row) for row in t["rows"]]
            return "\n".join(lines)
        if "t" in seg:
            return str(seg["t"])
        if "g" in seg:
            return seg_text(seg["g"])
    return str(seg)


class Ctx:
    """What a format gets: the value, its kind, the command it came from and,
    for a field value (v4.dept), the element and field it was read from."""

    def __init__(self, value, kind, origin=None, obj=None, attr=None):
        self.value, self.kind, self.origin, self.obj, self.attr = value, kind, origin, obj, attr


# ---- kinds -------------------------------------------------------------------

def _is_group(x):
    return (isinstance(x, (GSet, list)) and not isinstance(x, DistinctValues)
            and all(isinstance(y, (Node, Edge)) for y in x))


def kind_of(value):
    from .session import _contains_elements
    if isinstance(value, Node):
        return "node"
    if isinstance(value, Edge):
        return "edge"
    if isinstance(value, DistinctValues) and value.name and value.source is not None and value:
        return "values"
    if isinstance(value, (GSet, list, tuple, set, frozenset)) and _contains_elements(value):
        if isinstance(value, (GSet, list)) and value and all(_is_group(x) and x for x in value):
            return "groups"
        return "set"
    if isinstance(value, dict) and _contains_elements(value):
        return "dict"
    return "other"


# ---- resolution ----------------------------------------------------------------

class FormatCommand:
    """A command that is also an output format (table): callable as the command,
    and table["a", "b"] gives the format with those columns, as table("a", "b")."""

    def __init__(self, fn, session):
        import functools
        functools.update_wrapper(self, fn)
        self._fn, self._session = fn, session

    def __call__(self, *a, **k):
        return self._fn(*a, **k)

    def __getitem__(self, key):
        return self._session.out_formats[self._guess_format][key]


def as_format(session, f):
    """A Format for f (a Format, a format's name, list, the table command or a
    user function), or None if f isn't one."""
    if isinstance(f, Format):
        return f
    if f is list:
        return session.out_formats["list"]
    if isinstance(f, str):
        return session.out_formats.get(f)
    name = getattr(f, "_guess_format", None)
    if name:
        return session.out_formats.get(name)
    return None


def to_format(session, f):
    fmt = as_format(session, f)
    if fmt is not None:
        return fmt
    if callable(f):
        return custom(f)
    names = ", ".join(sorted(session.out_formats))
    raise GuessError(f"{f!r} is not an output format (formats: {names}, or a function)")


def custom(fn):
    """A format from a user function: fn(value) returns what to show (shown
    linked as usual); returning None falls back to the default."""
    def render(ctx):
        out = fn(ctx.value)
        if out is None:
            return None
        if isinstance(out, str):
            return out                    # text as it is (no quotes)
        if isinstance(out, Formatted):
            return render_value(_session, out.value, fmt=out.fmt)
        return _segment(out)
    name = getattr(fn, "__name__", "custom")
    return Format(name, render, (fn.__doc__ or "").strip())


_session = None   # set by install() (custom formats render through it)


def render(session, value, origin=None, fmt=None, obj=None, attr=None):
    """The output segment for value (see the module docstring)."""
    from .model import ValueList
    scalar = isinstance(value, (str, int, float, bool, ValueList))      # a list field's value links like one
    kind = "fieldvalue" if obj is not None and scalar else kind_of(value)
    if kind != "fieldvalue":
        obj = attr = None
    ctx = Ctx(value, kind, origin, obj, attr)
    chosen = [fmt, session.out_settings.get(origin) if origin else None, session.out_settings.get(kind)]
    for f in chosen:
        if f is None or (f.kinds and kind not in f.kinds):
            continue
        seg = f.render(ctx)
        if seg is not None:
            return seg
    return default(ctx)


def render_value(session, value, fmt=None):
    return render(session, value, fmt=fmt)


def _segment(value, *a):
    from .session import segment
    return segment(value, *a)


def default(ctx, **_):
    if ctx.kind == "fieldvalue":
        from .session import _value_seg
        seg = _value_seg(ctx.obj, ctx.attr, ctx.value)
        if seg is not None:
            return seg
    return _segment(ctx.value)


# ---- built-in formats ----------------------------------------------------------

def _all(value):
    from .session import _all_items
    if isinstance(value, DistinctValues) and value.source is not None:
        return _all_items(list(value.source))     # the elements the values came from
    return _all_items(value)


def _ann(value):
    a = value.__dict__.get("annotation") if isinstance(value, GSet) else None
    return a if isinstance(a, str) else None


def folded(ctx, **_):
    if ctx.kind == "groups":
        from .session import _compact_groups
        return _compact_groups(ctx.value)
    if ctx.kind in ("set", "dict", "values"):
        seg = _segment(ctx.value)
        if isinstance(seg, dict) and "g" in seg:
            seg["c"] = 1
        return seg
    return None


def _count_words(items):
    nodes = sum(1 for x in items if isinstance(x, Node))
    edges = sum(1 for x in items if isinstance(x, Edge))
    other = len(items) - nodes - edges
    parts = []
    if nodes:
        parts.append(f"{nodes} node{'s' * (nodes != 1)}")
    if edges:
        parts.append(f"{edges} edge{'s' * (edges != 1)}")
    if other:
        parts.append(f"{other} other")
    return ", ".join(parts) or "empty"


def summary(ctx, **_):
    v, kind = ctx.value, ctx.kind
    ann = _ann(v)
    if kind == "set":
        text = _count_words(list(v))
    elif kind == "groups":
        sizes = [len(x) for x in v]
        text = f"{len(v)} groups, sizes {min(sizes)}–{max(sizes)}" if min(sizes) != max(sizes) \
            else f"{len(v)} groups of {sizes[0]}"
        text += f" ({_count_words([y for x in v for y in x])})"
    elif kind == "values":
        text = f"{len(v)} values of {v.name}"
    elif kind == "dict":
        text = f"{len(v)} entries"
    else:
        return None
    if ann:
        text = f"{ann}: {text}"
    return {"g": [text], "a": ann or text, "x": _all(v)}


def count(ctx, **_):
    v = ctx.value
    if ctx.kind not in ("set", "groups", "values", "dict"):
        return None
    out = {"g": [str(len(v))], "a": _ann(v) or f"{len(v)} items", "x": _all(v)}
    return out


def plain_text(v, depth=0):
    """The value as unlinked text: names, not reprs (v1, v2, v3)."""
    if isinstance(v, Node):
        return v._name
    if isinstance(v, Edge):
        return repr(v)
    if isinstance(v, Formatted):
        return plain_text(v.value, depth)
    if depth < 20 and isinstance(v, dict):
        return ", ".join(f"{plain_text(k, depth + 1)}: {plain_text(x, depth + 1)}" for k, x in v.items())
    if depth < 20 and isinstance(v, (GSet, list, tuple, set, frozenset)):
        if v and all(_is_group(x) for x in v):
            from .session import _group_label
            lines = []
            for i, grp in enumerate(v):
                lab = _group_label(grp, inner=True) or str(i)
                lines.append(f"{lab}: {plain_text(grp, depth + 1)}")
            return "\n".join(lines)
        inner = ", ".join(plain_text(x, depth + 1) for x in v)
        return f"[{inner}]" if depth else inner
    if isinstance(v, str):
        return v
    from .session import _safe_repr
    return _safe_repr(v)


def plain(ctx, **_):
    return plain_text(ctx.value)


def _field_name(f):
    if isinstance(f, Field):
        return f.name
    if isinstance(f, str):
        return f
    raise GuessError(f"table: {f!r} is not a field (use a field like degree, or its name)")


def _read(x, name):
    if name == "name" and isinstance(x, Node):
        return x._name
    try:
        from .runtime import ggetattr
        return ggetattr(x, name)
    except Exception:  # noqa: BLE001
        return None


def node_code(session, n):
    """Code that names node n: its name when that's a variable bound to it, else a lookup."""
    nm = n._name
    if nm.isidentifier() and session.ns.get(nm) is n:
        return nm
    return f"g.getNodeByName({nm!r})"


_MORPH = re.compile(r"""morph\((['"])(.+?)\1\)""")
_HIGHLIGHT = re.compile(r"highlightOnly\((.+)\)|colorize\((\w+)\)")


def run_link(text, code, preview=None):
    """Output that runs `code` when clicked (a command link), for say(), say_table()
    and table cells. Code that morphs to a saved state also gets "p", the state, so
    hovering its table row previews that state's layout on the display; code that is
    highlightOnly(expr) or colorize(field) gets "h", the expr or field, so hovering the row
    previews that highlight or coloring."""
    seg = {"g": [str(text)], "r": str(code)}
    m = _MORPH.match(str(code))
    if m:
        seg["p"] = m.group(2)
    if preview:                                  # a kept preview (session.keep_preview), shown while hovering the row
        seg["v"] = str(preview)
    m = _HIGHLIGHT.fullmatch(str(code))
    if m:                                        # hovering the row previews the highlight or coloring; clicking keeps it
        seg["h"] = m.group(1) or m.group(2)
    return seg


def _linked_pair(v):
    """(text, elements): text that stands for those elements (see session.linked)."""
    return (isinstance(v, tuple) and len(v) == 2 and isinstance(v[0], str)
            and isinstance(v[1], (list, tuple, set, frozenset, GSet)))


def _cell(v):
    if v is None:
        return ""
    if isinstance(v, dict) and "g" in v and "r" in v:          # a command link (run_link)
        return v
    if _linked_pair(v):
        from .session import _all_items
        items = _all_items(v[1])
        return {"g": [v[0]], "x": items} if items else v[0]
    if isinstance(v, (Node, Edge)):
        return _segment(v)
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float):
        return f"{v:.4g}"
    if isinstance(v, str):
        from .session import _color_seg
        cs = _color_seg(v)
        if cs is not None:
            cs["t"] = str(v)
        return cs or v
    from .session import _contains_elements
    if isinstance(v, (list, tuple, set, frozenset, dict, GSet)) and _contains_elements(v):
        return _segment(v, 1)
    from .session import _safe_repr
    return _safe_repr(v)


def _sort_key(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return (0, v, "")
    return (1, 0, str(v))


def _query_fields(ann, schema):
    """Fields named in a query (degree > 3 and dept == 'x' -> degree, dept)."""
    import re
    if not ann:
        return []
    words = re.findall(r"(?<!['\"\w.])([A-Za-z_]\w*)", re.sub(r"'[^']*'|\"[^\"]*\"", "", ann))
    out = []
    for w in words:
        if w in schema and w not in out and w != "name":
            out.append(w)
    return out


def _sorted_rows(rows, keys, sort, descending):
    if sort is None:
        return rows
    return [r for _, r in sorted(zip(keys, rows), key=lambda kr: _sort_key(kr[0]), reverse=descending)]


def _table(cols, rows, ann=None, rest=()):
    out: dict = {"tbl": {"cols": cols, "rows": rows}}
    if ann:
        out["a"] = ann
    if rest:
        from .session import _all_items
        out["x"] = _all_items(list(rest))
    return out


P_COLUMNS = ("p", "p-value", "pvalue", "p.value", "Pr(>|z|)")


def _records(recs, fields, sort_name, descending, rows):
    """A list of records (a dict per row, as groupStats returns): a column per key."""
    from .session import GROUP_SHOWN
    # a row's "_links" {column: elements} links that cell's value to the elements it counts
    cols = [_field_name(f) for f in fields] if fields else list(dict.fromkeys(k for r in recs for k in r if not str(k).startswith("_")))

    def cell(x):
        if _linked_pair(x):
            return _cell(x)
        if isinstance(x, (GSet, list, tuple, set, frozenset)) and not isinstance(x, (Node, Edge)) and len(x) > 1:
            seg = _segment(list(x), 1, GROUP_SHOWN)
            if isinstance(seg, dict):
                seg["c"] = 1          # folded, like the members of a group table
                a = _ann(x)
                if a:
                    seg["a"] = a
            return seg
        return _cell(x)

    def linked_cell(r, c):
        items = (r.get("_links") or {}).get(c)
        v = r.get(c)
        code = (r.get("_run") or {}).get(c)
        if code:                                  # a "_run" {column: code} cell is a command link
            return run_link(plain_text(v), code, (r.get("_preview") or {}).get(c))
        if items:
            return _cell((plain_text(v) if not isinstance(v, float) else f"{v:.4g}", items))
        if c in P_COLUMNS and isinstance(v, float) and 0 <= v < 0.0001:
            return "<0.0001"           # as fit prints it: a p-value too small to show is not 0
        return cell(v)
    rws = [[linked_cell(r, c) for c in cols] for r in recs]
    if sort_name:
        rws = _sorted_rows(rws, [r.get(sort_name) for r in recs], sort_name, True if descending is None else bool(descending))
    return _table(cols, rws[:rows], rest=[x for r in recs[rows:] for x in r.values() if isinstance(x, (Node, Edge))])


def _digits(digits, name=None):
    """How a number in a column prints: digits= is decimals for every column, or {field: decimals}."""
    d = digits.get(name) if isinstance(digits, dict) else digits
    return lambda x: _cell(f"{x:.{int(d)}f}") if d is not None and isinstance(x, float) else _cell(x)


def table(ctx, fields=None, sort=None, descending=None, rows=TABLE_ROWS, docked=False, columns=None, digits=None, **_):
    v, kind = ctx.value, ctx.kind
    from .statrows import rows_of
    stat = rows_of(v)
    if stat is not None:                   # fit >> table: a row per parameter or statistic
        v, kind = stat, "other"
    cols = [v] if isinstance(v, Field) else list(v) if isinstance(v, (list, tuple)) and v and all(isinstance(f, Field) for f in v) else None
    if cols:                               # freq >> table, [degree, pagerank] >> table: every element, those columns
        if len({f.kind for f in cols}) > 1:
            raise GuessError(">> table shows node fields or edge fields, not both: "
                             f"{', '.join(f.name for f in cols)}")
        g = _session.graph
        v, kind, fields = (g.nodes if cols[0].kind == NODE else g.edges), "set", cols + list(fields or [])
    if docked:                             # x >> table(docked=true): the data table panel, not the console
        if kind not in ("set", "node", "edge"):
            raise GuessError(">> table(docked=true) shows nodes or edges, e.g. (degree > 5) >> table(docked=true)")
        _session.system["table"][0](v, sort=sort, descending=descending,
                                    columns=[_field_name(f) for f in fields] if fields else None)
        n = 1 if kind in ("node", "edge") else len(v)
        return {"g": [f"{n} in the data table"], "a": _ann(v) or f"{n} in the data table", "x": _all(v if kind == "set" else [v])}
    sort_name = _field_name(sort) if sort is not None else None
    if isinstance(v, (list, tuple)) and v and all(isinstance(r, dict) for r in v):
        return _records(v, fields, sort_name, descending, rows)
    if kind == "groups":
        from .session import GROUP_SHOWN, _group_label
        recs = []
        for i, grp in enumerate(v):
            lab = _group_label(grp, inner=True) or str(i)
            members = _segment(list(grp), 1, GROUP_SHOWN)
            if isinstance(members, dict):
                members["c"] = 1
                a = _ann(grp)
                if a:
                    members["a"] = a
            key = lab if sort_name == "label" else len(grp)
            recs.append((key, [lab, str(len(grp)), members], grp))
        if sort_name:
            recs.sort(key=lambda r: _sort_key(r[0]), reverse=True if descending is None else bool(descending))
        rest = [y for _, _, grp in recs[rows:] for y in grp]
        return _table(["label", "size", "members"], [r[1] for r in recs[:rows]], ann=_ann(v), rest=rest)
    if kind == "values":
        groups = v.groups()
        recs = []
        for val in v:
            try:
                members = groups.get(val, [])
            except TypeError:
                members = []
            q = f"{v.name} == {val!r}"
            seg = {"g": [_cell(val)], "a": q if v.whole else f"{q} (in the set)",
                   "x": [["n" if isinstance(x, Node) else "e", x._id] for x in members]}
            if v.whole:
                seg["q"] = q
            recs.append((len(members) if sort_name in ("count", "size") else val, [seg, str(len(members))]))
        recs = _sorted_rows([r for _, r in recs], [k for k, _ in recs], sort_name,
                            True if descending is None and sort_name in ("count", "size") else bool(descending))
        return _table([v.name, "count"], recs[:rows], ann=f"{len(v)} values of {v.name}")
    if isinstance(v, dict) and v and all(isinstance(x, dict) for x in v.values()):
        # a dict of dicts ({row: {column: value}}, as mixingMatrix returns): a matrix
        cols = list(dict.fromkeys(c for x in v.values() for c in x))
        rws = [[_cell(k)] + [_cell(x.get(c, "")) for c in cols] for k, x in v.items()]
        return _table([""] + [plain_text(c) for c in cols], rws[:rows])
    if isinstance(v, (list, tuple)) and v and len(v) > 0 \
            and all(isinstance(r, tuple) or (isinstance(r, list) and not isinstance(r, GSet)) for r in v) \
            and len({len(r) for r in v}) == 1 and len(v[0]) > 1:
        # rows of equal length, e.g. [(node, node, score), ...]
        n = len(v[0])
        names = [str(c) for c in columns][:n] if columns else []
        heads = names + [str(i + 1) for i in range(len(names), n)]
        fmt = [_digits(digits, h) for h in heads]
        return _table(heads, [[_digits(None)(x) if isinstance(x, (Node, Edge)) else f(x) for f, x in zip(fmt, r)] for r in v[:rows]])
    if isinstance(v, (list, tuple)) and v and kind == "other":
        return _table(["value"], [[_cell(x)] for x in v[:rows]])
    if isinstance(v, dict):                      # any dict, with or without nodes and edges: key / value
        items = list(v.items())
        rws = [[_cell(k), _cell(x)] for k, x in items]
        if sort_name in ("key", "value"):
            keys = [k if sort_name == "key" else x for k, x in items]
            rws = _sorted_rows(rws, keys, sort_name, bool(descending) if descending is not None else sort_name == "value")
        return _table(["key", "value"], rws[:rows])
    if kind in ("node", "edge"):
        g = v._g
        schema = g.node_schema if kind == "node" else g.edge_schema
        names = [_field_name(f) for f in fields] if fields else [n for n in schema if not n.startswith("_")]
        return _table(["field", "value"], [[n, _cell(_read(v, n))] for n in names])
    if kind == "set":
        items = list(v)
        els = [x for x in items if isinstance(x, (Node, Edge))]
        if not els:
            return None
        g = els[0]._g
        is_node = isinstance(els[0], Node)
        schema = g.node_schema if is_node else g.edge_schema
        if fields:
            names = [_field_name(f) for f in fields]
        else:
            names = _query_fields(_ann(v), schema)
            if not names:
                names = ["degree"] if is_node else (["weight"] if "weight" in schema else [])
        first = "node" if is_node else "edge"
        fmt = [_digits(digits, n) for n in names]
        rws, keys = [], []
        for x in items:
            rws.append([_cell(x)] + [f(_read(x, n)) for f, n in zip(fmt, names)])
            keys.append(_read(x, sort_name) if sort_name else None)
        if sort_name:
            rws = _sorted_rows(rws, keys, sort_name, True if descending is None else bool(descending))
        rest = items[rows:]
        heads = [first] + names
        if columns:   # headers: for every column, or for the fields after the node column
            c = [str(h) for h in columns]
            heads = c[:len(heads)] + heads[len(c):] if len(c) != len(names) else [first] + c
        return _table(heads, rws[:rows], ann=_ann(v), rest=rest)
    return None


BUILTIN = [
    ("list", default, "the linked output GUESS prints by default ([v1, v2, …])", None),
    ("folded", folded, "lists start folded ([v1, … +27 more]); one folded list per group", None),
    ("table", table, "a table: a row per element (fields as columns: table(degree, dept), "
                     "sort=degree, descending=False), a row per group (label, size, members), "
                     "a row per value (value, count), a row per record (a list of dicts, as "
                     "groupStats returns: a column per key) or a node's fields", None),
    ("summary", summary, "a one-line summary (12 nodes; 21 groups, sizes 3–28), linked to the elements", None),
    ("count", count, "just how many, linked to the elements", None),
    ("plain", plain, "unlinked text, easy to copy (v1, v2, v3; a line per group)", None),
    ("inline", lambda ctx, **o: None, "an Altair chart drawn in the console under the cell, not in the dock "
               "(alt.Chart(...) >> inline); other values print as usual", None),
    ("heatmap", lambda ctx, **o: heatmap(ctx, **o), "a matrix as a heatmap under the cell (inline=false: in the dock): "
                "compareClusters([a, b, c]) >> heatmap; a table of records, a dict of dicts, rows of numbers or "
                "a 2-D array (heatMap(node) is different: it colors nodes by distance). heatmap[\"a\", \"b\"] keeps those rows and columns; title=, palette=\"viridis\", "
                "values=false hides the numbers", None),
    ("barchart", lambda ctx, **o: _inline(_barchart, ctx, **o), "a bar chart under the cell (inline=false: in the dock): a bar per group "
                 "(groupBy(dept) >> barchart, linked), per value (dept.distinct), per node (nodes >> barchart[degree]), "
                 "per key ({label: number}) or per record (barchart[\"label\", \"value\"]); horizontal=true, title=", None),
    ("linechart", lambda ctx, **o: _inline(_linechart, ctx, **o), "a line chart under the cell (inline=false: in the dock): numbers, (x, y) pairs, {x: y}, "
                  "{name: series}, or a table of records: linechart[\"x\", \"y1\", \"y2\"] (one name: y against the "
                  "first column; none: every numeric column); log=true, dots=true, title=", None),
    ("scatterplot", lambda ctx, **o: _inline(_scatterplot, ctx, **o), "a scatter plot under the cell (inline=false: in the dock): nodes or edges and two "
                    "fields, linked (degree > 3 >> scatterplot[degree, pagerank]), (x, y) pairs, or a table of "
                    "records (scatterplot[\"x\", \"y\"]; the first two numeric columns by default); log=true", None),
    ("histogram", lambda ctx, **o: _inline(_histogram, ctx, **o), "a histogram under the cell (inline=false: in the dock): numbers, nodes and a field "
                  "(degree > 3 >> histogram[pagerank]), or a column of a table of records "
                  "(histogram[\"modularity\"]); bins=10, log=true, horizontal=true, title=", None),
    ("gallery", lambda ctx, **o: _gallery(ctx, **o), "a small drawing per group in a gallery panel "
                "(gallery(side=\"bottom\") for one long row under the graph, columns=1, images=true, "
                "relayout=true); a set is one drawing", None),
]


def matrix_cells(v):
    """(row labels, column labels, {(row, col): number}) from a matrix-like value:
    records (compareClusters' table: the first key labels the row), a dict of
    dicts, or rows of numbers (lists, a 2-D numpy array); None if it isn't one."""
    import numbers
    if isinstance(v, Formatted):
        v = v.value
    if isinstance(v, dict) and v and all(isinstance(r, dict) for r in v.values()):
        # {row: {column: n}}, as mixingMatrix gives: sparse rows, so every key is a column (0 when missing),
        # in the rows' order so a square matrix has its diagonal
        rows = sorted((str(k) for k in v), key=lambda t: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", t)])
        extra = [c for c in dict.fromkeys(str(c) for r in v.values() for c in r) if c not in rows]
        cols = [c for c in rows if any(str(c) == str(k) for r in v.values() for k in r)] + extra
        got = {(str(k), str(c)): x for k, r in v.items() for c, x in r.items() if _num(x)}
        return (rows, cols, {(r, c): float(got.get((r, c), 0)) for r in rows for c in cols}) if got else None
    if isinstance(v, (list, tuple)) and v and all(isinstance(r, dict) for r in v):
        first = next(iter(v[0]))
        rows = [str(r.get(first)) for r in v]
        cols = [k for k in v[0] if k != first]
        cells = {(rows[i], str(c)): float(r[c]) for i, r in enumerate(v) for c in cols
                 if isinstance(r.get(c), numbers.Number) and not isinstance(r.get(c), bool)}
        return (rows, [str(c) for c in cols], cells) if cells else None
    try:
        import numpy as np
        a = np.asarray(v, dtype=float)
    except (TypeError, ValueError):
        return None
    if a.ndim != 2 or not a.size:
        return None
    rows, cols = [str(i) for i in range(a.shape[0])], [str(j) for j in range(a.shape[1])]
    return rows, cols, {(rows[i], cols[j]): float(a[i, j]) for i in range(a.shape[0]) for j in range(a.shape[1])}


def heatmap(ctx, fields=None, title=None, inline=True, palette="blues", values=None, **_):
    m = matrix_cells(ctx.value)
    if m is None:
        raise GuessError("heatmap needs a matrix: rows of numbers, a 2-D array, a dict of dicts, "
                         "or a table of records such as compareClusters([a, b, c]) gives")
    rows, cols, cells = m
    keep = set(_names(fields))
    if keep:                          # heatmap["a", "b"]: just those rows and columns
        rows = [r for r in rows if r in keep] or rows
        cols = [c for c in cols if c in keep]
        if not cols:
            raise GuessError(f"heatmap: no column {', '.join(sorted(keep))} (there are {', '.join(m[1])})")
        cells = {k: x for k, x in cells.items() if k[0] in rows and k[1] in cols}
    data = [{"row": r, "column": c, "value": round(x, 4)} for (r, c), x in cells.items()]
    enc = {"x": {"field": "column", "type": "ordinal", "sort": cols, "title": None},
           "y": {"field": "row", "type": "ordinal", "sort": rows, "title": None}}
    layers = [{"mark": "rect", "encoding": {
        "color": {"field": "value", "type": "quantitative", "scale": {"scheme": str(palette)},
                  "legend": {"orient": "bottom", "direction": "horizontal", "title": None}},
        "tooltip": [{"field": "row"}, {"field": "column"}, {"field": "value", "type": "quantitative"}]}}]
    if values if values is not None else len(rows) * len(cols) <= 400:    # numbers in the cells when they fit
        lo, hi = min(cells.values()), max(cells.values())
        layers.append({"mark": {"type": "text", "fontSize": 10}, "encoding": {
            "text": {"field": "value", "type": "quantitative", "format": ".2~f"},
            "color": {"condition": {"test": f"datum.value > {(lo + hi) / 2}", "value": "white"}, "value": "black"}}})
    spec = {"$schema": "https://vega.github.io/schema/vega-lite/v5.json", "data": {"values": data},
            "encoding": enc, "layer": layers}
    step = max(10, min(40, 240 // max(len(cols), 1)))     # fit the dock: about 240 px across
    spec.update(width={"step": step}, height={"step": max(step, 14) if step < 26 else 26})
    name = str(title) if title else f"Heatmap ({len(rows)} × {len(cols)})"
    _session.vega_out(spec, name, bool(inline))
    return f"heatmap: {len(rows)} × {len(cols)}"


# ---- chart formats: x >> barchart, linechart, scatterplot, histogram ------------------
# Columns come as fields: x >> scatterplot["x", "y"] is x >> scatterplot("x", "y").

def _inline(fn, ctx, inline=True, **opts):
    """Draw with fn under the cell (inline=true, the default) or in the dock (inline=false)."""
    _session.chart_inline = bool(inline)
    try:
        return fn(ctx, **opts)
    finally:
        _session.chart_inline = False


def _num(x):
    import numbers
    return isinstance(x, numbers.Real) and not isinstance(x, bool) and x == x


def _unwrap(ctx):
    return ctx.value.value if isinstance(ctx.value, Formatted) else ctx.value


def _record_cols(v):
    """For a list of dicts (a table of records): its first key and its numeric columns."""
    if not (isinstance(v, (list, tuple)) and v and all(isinstance(r, dict) for r in v)):
        return None
    keys = [k for k in dict.fromkeys(k for r in v for k in r) if not str(k).startswith("_")]
    return keys[0], [k for k in keys if any(_num(r.get(k)) for r in v)]


def _names(fields):
    return [str(_field_name(f)) for f in fields or []]


def _pick(cols, name, who):
    if name is None:
        return None
    name = str(_field_name(name))
    if name not in cols:
        raise GuessError(f"{who}: no numeric column {name!r} (there are {', '.join(map(str, cols))})")
    return name


def _pairs(v):
    return isinstance(v, (list, tuple)) and v and all(isinstance(p, (list, tuple)) and len(p) == 2 for p in v)


def _numbers(v):
    return isinstance(v, (list, tuple)) and v and all(_num(x) for x in v)


def _elem_name(e):
    return e._name if isinstance(e, Node) else repr(e)


def _barchart(ctx, fields=None, title=None, y=None, horizontal=False, **_):
    from .charts import _color, _ids, _label
    from .session import _group_label
    v, kind, fs = _unwrap(ctx), ctx.kind, _names(fields) + ([str(_field_name(y))] if y is not None else [])
    items, xlabel, ylabel, auto = None, "", "value", "Bar chart"
    if kind == "set" and fs:          # (dept == 'd1') >> barchart[degree]: a bar per element
        f = fs[-1]
        items = [{"label": _elem_name(e), "value": float(getattr(e, f)), "color": _color([e]), "ids": _ids([e])}
                 for e in v if _num(getattr(e, f, None))]
        ylabel, auto = f, f"{f} by element"
    elif kind == "groups":            # a bar per group, its size, linked to its members
        items = [{"label": _group_label(grp, inner=True) or str(i), "value": len(grp), "color": _color(list(grp)),
                  "ids": _ids(grp)} for i, grp in enumerate(v)]
        ylabel, auto = "size", "Group sizes"
    elif kind == "values":            # dept.distinct: a bar per value, its count
        groups = v.groups()
        items = [{"label": _label(x), "value": len(groups.get(x, [])), "color": _color(groups.get(x, [])),
                  "ids": _ids(groups.get(x, [])), "q": f"{v.name} == {x!r}"} for x in v]
        xlabel, ylabel, auto = v.name, "count", f"{v.name} counts"
    elif isinstance(v, dict) and v and all(_num(x) for x in v.values()):
        items = [{"label": _label(k), "value": float(x)} for k, x in v.items()]
    elif _record_cols(v):             # barchart["label", "value"], barchart["value"]
        first, cols = _record_cols(v)
        lab = fs[0] if len(fs) > 1 else first
        col = _pick(cols, fs[-1], "barchart") if fs else next((c for c in cols if c != first), None)
        if col:
            items = [{"label": _label(r.get(lab)), "value": float(r[col])} for r in v if _num(r.get(col))]
            xlabel, ylabel, auto = str(lab), str(col), f"{col} by {lab}"
    elif _pairs(v) and all(_num(p[1]) for p in v):
        items = [{"label": _label(p[0]), "value": float(p[1])} for p in v]
    elif _numbers(v):
        items = [{"label": str(i), "value": float(x)} for i, x in enumerate(v)]
    if not items:
        raise GuessError("barchart needs groups (groupBy(dept)), dept.distinct, nodes and a field "
                         "(barchart[degree]), {label: number}, numbers, or a table of records "
                         "(barchart[\"label\", \"value\"] picks the columns)")
    _session.chart_emit("bar", str(title or auto), xlabel, ylabel, items, horizontal=bool(horizontal))
    return f"barchart: {len(items)} bars"


_LINE_EXTRAS = ("logX", "logY", "xrange", "yrange", "dashed", "highlight", "palette", "links")
_SCATTER_EXTRAS = ("logX", "logY", "ends", "xlabel", "ylabel", "line", "xrange", "yrange")


def _extras(opts, names, fmt):
    bad = sorted(k for k in opts if k not in names)
    if bad:
        raise GuessError(f"{fmt} doesn't take {', '.join(bad)}; it takes title=, log= and {', '.join(names)}")
    return opts


def _fields_in(v):
    """A field, or a list of fields, piped in (freq >> histogram, [degree, pagerank] >> scatterplot), else None."""
    if isinstance(v, Field):
        return [v]
    if isinstance(v, (list, tuple)) and v and all(isinstance(f, Field) for f in v):
        return list(v)
    return None


def _linechart(ctx, fields=None, title=None, xlabel=None, ylabel=None, log=False, dots=False, **extra):
    v, fs = _unwrap(ctx), _names(fields)
    series, xl = None, "x"
    if _record_cols(v):               # linechart["x", "y1", "y2"]; one name is y against the first column
        first, cols = _record_cols(v)
        xs = fs[0] if len(fs) > 1 else first
        ys = [_pick(cols, c, "linechart") for c in (fs[1:] if len(fs) > 1 else fs)] or [c for c in cols if c != xs]
        series = {c: [(r[xs], r[c]) for r in v if _num(r.get(xs)) and _num(r.get(c))] for c in ys}
        xl = str(xs)
    elif isinstance(v, dict) and v and all(_num(k) and _num(x) for k, x in v.items()):
        series = {ylabel or "y": sorted(v.items())}
    elif isinstance(v, dict) and v and all(isinstance(q, (list, tuple)) for q in v.values()):
        series = {k: list(enumerate(q)) if _numbers(q) else q for k, q in v.items()}
    elif _pairs(v):
        series = {ylabel or "y": v}
    elif _numbers(v):
        series, xl = {ylabel or "y": list(enumerate(v))}, "index"
    if not series or not any(series.values()):
        raise GuessError("linechart needs numbers, (x, y) pairs, {x: y}, {name: series}, or a table of "
                         "records (linechart[\"x\", \"y\"] picks the columns)")
    _session.ns["plotLine"](series, title=str(title or (f"{', '.join(map(str, series))} against {xl}"
                                                             if xl not in ("x", "index") else "Line chart")), xlabel=str(xlabel or xl),
                            ylabel=str(ylabel or (next(iter(series)) if len(series) == 1 else "value")),
                            log=log, dots=dots, **_extras(extra, _LINE_EXTRAS, "linechart"))
    return f"linechart: {len(series)} line{'s' if len(series) != 1 else ''}"


def _scatterplot(ctx, fields=None, x=None, y=None, title=None, log=False, **extra):
    v, kind = _unwrap(ctx), ctx.kind
    extra = _extras(extra, _SCATTER_EXTRAS, "scatterplot")
    fs = _names(fields)
    flds = _fields_in(v)
    if flds:                          # [degree, pagerank] >> scatterplot; age >> scatterplot(ends=true)
        if len(flds) > 2 or (len(flds) == 1 and not extra.get("ends")):
            raise GuessError("scatterplot of fields takes two: [degree, pagerank] >> scatterplot "
                             "(or one with ends=true: age >> scatterplot(ends=true))")
        _session.ns["plotScatter"](*flds, title=title, log=log, **extra)
        return f"scatterplot: {flds[-1].name} against {flds[0].name}" if len(flds) == 2 else f"scatterplot: {flds[0].name} at both ends"
    x = str(_field_name(x)) if x is not None else (fs[0] if fs else None)
    y = str(_field_name(y)) if y is not None else (fs[1] if len(fs) > 1 else None)
    if kind == "set":                 # (degree > 3) >> scatterplot[degree, pagerank]: a dot per element, linked
        if x is None or y is None:
            raise GuessError("scatterplot of nodes or edges needs two fields: (degree > 3) >> scatterplot[degree, pagerank]")
        _session.ns["plotScatter"](x, y, title=title, log=log, elements=v, **extra)
        return f"scatterplot: {y} against {x}, {len(v)} elements"
    if _record_cols(v):
        first, cols = _record_cols(v)
        xs = _pick(cols, x, "scatterplot") or (cols[0] if cols else None)
        ys = _pick(cols, y, "scatterplot") or next((c for c in cols if c != xs), None)
        if xs and ys:
            pts = [(r[xs], r[ys]) for r in v if _num(r.get(xs)) and _num(r.get(ys))]
            _session.ns["plotScatter"](pts, title=str(title or f"{ys} against {xs}"), log=log,
                                       **{"xlabel": str(xs), "ylabel": str(ys), **extra})
            return f"scatterplot: {len(pts)} dots"
    if _pairs(v) or (isinstance(v, dict) and v and all(_pairs(q) for q in v.values())):
        _session.ns["plotScatter"](v, title=str(title or "Scatter plot"), log=log, **extra)
        return f"scatterplot: {sum(map(len, v.values())) if isinstance(v, dict) else len(v)} dots"
    raise GuessError("scatterplot needs (x, y) pairs, {name: pairs}, a table of records (scatterplot[\"x\", \"y\"] "
                     "picks the columns), or nodes and two fields: (degree > 3) >> scatterplot[degree, pagerank]")


def _histogram(ctx, fields=None, bins=10, log=False, title=None, horizontal=False, **_):
    v, kind, fs = _unwrap(ctx), ctx.kind, _names(fields)
    vals, what = None, None
    flds = _fields_in(v)
    if flds:                          # degree >> histogram, freq >> table >> histogram
        if len(flds) > 1:
            raise GuessError("histogram shows one field: degree >> histogram")
        vals, what = [flds[0].get(e) for e in flds[0].elements()], flds[0].name
    elif kind == "set" and fs:          # (dept == 'd1') >> histogram[degree]
        vals, what = [getattr(e, fs[0], None) for e in v], fs[0]
    elif _record_cols(v):
        first, cols = _record_cols(v)
        what = _pick(cols, fs[0], "histogram") if fs else (cols[0] if cols else None)
        vals = [r.get(what) for r in v] if what else None
    elif isinstance(v, dict) and v and all(_num(x) for x in v.values()):
        vals = list(v.values())
    elif _numbers(v):
        vals = list(v)
    if not vals or not any(_num(x) for x in vals):
        raise GuessError("histogram needs numbers, {key: number}, nodes and a field ((degree > 3) >> "
                         "histogram[pagerank]) or a table of records (histogram[\"column\"])")
    _session.chart_histogram(vals, bins, log, title or (f"Histogram of {what}" if what else "Histogram"), horizontal)
    return f"histogram: {sum(_num(x) for x in vals)} values in {int(bins)} bins"


def _gallery(ctx, **opts):
    from .clusterview import gallery_format
    return gallery_format(ctx, **opts)


# ---- commands --------------------------------------------------------------------

def _pipe_call(b):
    """For ``x >> collapse`` or ``x >> collapse(…)`` (a command marked pipe_target):
    a function doing it to x, else None."""
    from . import channels
    if isinstance(b, channels.PipeCall):
        return lambda x: pipe_into(b.fn, x, b.args, b.opts)
    if getattr(b, "pipe_target", False) or plain_command(b):
        return lambda x: pipe_into(b, x)
    return None


_NOT_PIPED = ("state", "states")     # x >> saveState('a') would save a state named after x


def _first_param(fn):
    import inspect
    try:
        ps = list(inspect.signature(fn).parameters.values())
    except (TypeError, ValueError):
        return None
    return ps[0].name if ps and ps[0].kind in (ps[0].POSITIONAL_ONLY, ps[0].POSITIONAL_OR_KEYWORD) else None


def pipe_into(fn, x, args=(), opts=None):
    """``x >> fn(args)``: fn(x, *args), or for an export, the export of just x
    (x >> exportCSV("hubs.csv")); a command that returns nothing passes x on, so
    a chain goes on (louvain_class >> clusterGallery >> color)."""
    opts = opts or {}
    name, first = getattr(fn, "__name__", "it"), _first_param(fn)
    if first in _NOT_PIPED:
        raise GuessError(f"{name} doesn't take what's piped into it (its first argument is a {first}); "
                         f"call it on its own: {name}(...)")
    if first == "filename" and name.startswith("export"):
        from .model import elements_of
        with only(_session.graph, elements_of(x)):
            out = fn(*args, **opts)
    else:
        out = fn(x, *args, **opts)
    return Passed(x) if out is None else out


class Passed:
    """What a command that returns nothing passes on along a pipe: the next >> gets
    the value (louvain_class >> clusterGallery >> color); the console shows nothing."""

    def __init__(self, value):
        self.value = value


class only:
    """``with only(graph, items)``: for its duration the graph holds just these nodes
    and edges (the edges among the nodes, and the ends of the edges); for exports."""

    def __init__(self, graph, items):
        self.g, self.items = graph, list(items)

    def __enter__(self):
        g = self.g
        nodes = {x._id: x for x in self.items if isinstance(x, Node)}
        edges = [x for x in self.items if isinstance(x, Edge)]
        for e in edges:
            nodes.setdefault(e._n1._id, e._n1)
            nodes.setdefault(e._n2._id, e._n2)
        if not nodes:
            raise GuessError("nothing to export: pipe in nodes or edges, e.g. (degree > 8) >> exportCSV(\"hubs.csv\")")
        keep = {e._id for e in edges}
        self.saved = g._nodes, g._edges                # keyed by name and by id: filter on the elements
        g._nodes = {k: n for k, n in g._nodes.items() if n._id in nodes}
        g._edges = {k: e for k, e in g._edges.items()
                    if (e._id in keep if edges else (e._n1._id in nodes and e._n2._id in nodes))}
        return g

    def __exit__(self, *exc):
        self.g._nodes, self.g._edges = self.saved
        return False


def plain_command(b):
    """True for a GUESS command that is neither a format nor a channel: after >> it
    runs on what is piped in (louvain_class >> clusterGallery, degree >> plotHistogram)."""
    from . import channels
    name = getattr(b, "__name__", None)
    cur = _session.system.get(name) if _session is not None and isinstance(name, str) else None
    return (cur is not None and cur[0] is b and cur[1] == "command" and as_format(_session, b) is None
            and channels.as_channel(b) is None and not isinstance(b, channels.LegendTarget))


def _pipe_format(session, b):
    """The format b stands for after >>, or None (then >> is Python's shift)."""
    fmt = as_format(session, b)
    if fmt is None and callable(b) and not isinstance(b, type) and not hasattr(type(b), "__rrshift__"):
        fmt = custom(b)                    # x >> myFormat: a user function as a format
    return fmt


def _reformat(v, fmt):
    """v shown in fmt; a value that already has a format (compareClusters' table) takes the new one."""
    out = Formatted(v.value if isinstance(v, Formatted) else v, fmt)
    out.piped = True
    out.stands_for = getattr(v, "stands_for", None) if isinstance(v, Formatted) else None
    return out


def gpipe(session, a, b):
    """``a >> b``: a value shown in a format (louvainClusters() >> table);
    otherwise Python's >>."""
    from . import channels
    if isinstance(a, Passed):
        a = a.value                        # x >> clusterGallery >> color
    if isinstance(a, Formatted) and a.piped:
        session.display(a)                 # x >> table >> color: show the table, pass x on
        a = a.stands_for or a.value
    if isinstance(a, Formatted) and a.stands_for is not None and (
            isinstance(b, channels.LegendTarget) or channels.as_channel(b) is not None):
        a = a.stands_for
    if isinstance(b, channels.LegendTarget):
        return channels.to_legend(session, a, b)
    if isinstance(a, channels.Mapping):
        a = a.field                        # dept >> color >> shape: the field goes on
    call = _pipe_call(b)
    if call is not None:
        if isinstance(a, Formatted) and a.stands_for is not None:
            a = a.stands_for
        if channels._is_groups(a):         # louvainClusters() >> collapse: one group per cluster
            a = channels.groups_field(session, a)
        return call(a)
    ch = channels.as_channel(b)
    if ch is not None:
        return channels.pipe(session, a, ch)
    fmt = _pipe_format(session, b)
    if fmt is None:
        if isinstance(a, Field) and not isinstance(b, (Field, Format)):
            raise GuessError(f"{a.name} >> {b!r}: after >> comes a channel (color, size, shape, labelsize) "
                             "or a format (table, histogram …); if size or shape is a variable here, use Node.size or Node.shape")
        return a >> b
    from .runtime import autocall
    return _reformat(autocall(a), fmt)


# ``dept == 'x' >> table`` compiles to __glift__(__gmark__(), dept == __ghole__('x', table))
# (see compiler._LiftPipe): a frame per query being lifted, holding its format once known
_lift_frames = []


def gmark():
    _lift_frames.append(None)
    return len(_lift_frames)


def ghole(session, y, f):
    """The tail ``y >> f`` of a query: y itself when f is a format (the whole
    query is shown in it), otherwise Python's y >> f."""
    from . import channels
    call = _pipe_call(f)
    if call is not None:                   # dept == 'dept4' >> collapse: the whole query goes in
        if _lift_frames:
            _lift_frames[-1] = call
            return y
        return call(y)
    if channels.as_channel(f) is not None:
        raise GuessError(f">> {channels.as_channel(f).name} shows a field (dept >> color), not a query: "
                         "to style the matching elements, set their field: (dept == 'dept1').color = red")
    fmt = _pipe_format(session, f)
    if fmt is None:
        return y >> f
    if _lift_frames:
        _lift_frames[-1] = fmt
    return y


def glift(token, value):
    fmt = _lift_frames[token - 1] if 0 < token <= len(_lift_frames) else None
    del _lift_frames[max(0, token - 1):]
    if fmt is None:
        return value
    from .runtime import autocall
    if callable(fmt) and not isinstance(fmt, Format):
        return fmt(autocall(value))        # a command to pipe into (_pipe_call, so pipe_into)
    return _reformat(autocall(value), fmt)


def install(session):
    global _session
    _session = session
    session.out_formats = {name: Format(name, fn, doc, kinds=kinds) for name, fn, doc, kinds in BUILTIN}
    session.out_settings = {}

    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    # plain names, not system ones, so scripts can still use count = 0
    for name in ("folded", "summary", "count", "plain", "gallery", "inline", "heatmap", "barchart", "linechart",
                 "scatterplot", "histogram"):
        session.ns[name] = session.out_formats[name]
    session.ns["__gpipe__"] = lambda a, b: gpipe(session, a, b)

    def gop(op, a, b, _edges=session.ns["__gop__"]):
        from . import channels
        if op == "reset":                  # dept >/> color: undo dept >> color
            ch = channels.as_channel(b)
            if ch is None:
                raise GuessError(f">/> resets a channel, as in dept >/> color; {b!r} isn't one")
            if isinstance(a, channels.Mapping):
                a = a.field
            return channels.reset(session, a, ch)
        if op == "rm_dir" and channels.as_channel(b) is not None:
            raise GuessError(f"/> removes edges between nodes; to reset a channel use >/>, as in dept >/> {channels.as_channel(b).said}")
        return _edges(op, a, b)
    session.ns["__gop__"] = gop
    session.ns["__gmark__"] = gmark
    session.ns["__ghole__"] = lambda y, f: ghole(session, y, f)
    session.ns["__glift__"] = glift

    def target_name(target):
        if isinstance(target, str):
            return target
        name = getattr(target, "__name__", None)
        if name:
            return name
        raise GuessError(f"setFormat: {target!r} is not a kind or a command (kinds: {', '.join(KINDS)})")

    def showAs(value, format="list"):
        """Print a value in an output format, as value >> format does.

        Arguments:
            value   the value to show
            format  the format: list, folded, table, summary, count or plain
                    (see formats()), by name or as the format itself

        Example: showAs(louvainClusters(), table); showAs(sel, "summary")"""
        session.display(Formatted(value, to_format(session, format)))

    def setFormat(target, format=None):
        """Show every value of a kind in a format from now on.

        Arguments:
            target  the kind of value: node, edge, set, groups, values,
                    fieldvalue, dict or other; or a command, for just its
                    results: setFormat(louvainClusters, table)
            format  the format (see formats()), or a function that gets the
                    value and returns what to show. None goes back to the
                    default

        Example: setFormat("groups", table); setFormat("set", summary)"""
        name = target_name(target)
        if format is None or as_format(session, format) is session.out_formats["list"]:
            session.out_settings.pop(name, None)
            return
        if name not in KINDS and not callable(session.ns.get(name)):
            raise GuessError(f"setFormat: {name!r} is not a kind or a command (kinds: {', '.join(KINDS)})")
        session.out_settings[name] = to_format(session, format)

    def resetFormats():
        """resetFormats() goes back to the default output for everything."""
        session.out_settings.clear()

    def formats():
        """formats() lists the kinds of values, the format each is shown in, and
        the formats there are (see setFormat, showAs and value >> format)."""
        rows = [[k, KINDS[k], _fmt_name(session.out_settings.get(k))] for k in KINDS]
        rows += [[k, "results of " + k, _fmt_name(f)] for k, f in session.out_settings.items() if k not in KINDS]
        fm = [[name, f.doc] for name, f in session.out_formats.items()]
        session.emit({"type": "out", "segs": [_table(["kind", "what", "format"], rows)], "gid": session.graph_gen})
        session.emit({"type": "out", "segs": [_table(["format", "shows"], fm)], "gid": session.graph_gen})

    for fn in (showAs, setFormat, resetFormats, formats):
        cmd(fn)


def _fmt_name(f):
    return "list" if f is None else repr(f)[len("<format "):-1]
