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

from .model import DistinctValues, Edge, Field, GSet, GuessError, Node

KINDS = {
    "node": "a node (v4)",
    "edge": "an edge (v4-v7)",
    "set": "a set or list of nodes/edges (dept == 'dept1')",
    "groups": "a set of groups (groupBy(dept), louvainClusters())",
    "values": "the distinct values of a field (dept.values)",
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
        if fields:
            opts["fields"] = list(fields) + list(opts.get("fields") or [])
        return Format(self.name, self.fn, self.doc, {**self.opts, **opts}, self.kinds)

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


def run_link(text, code):
    """Output that runs `code` when clicked (a command link), for say(), say_table()
    and table cells. Code that morphs to a saved state also gets "p", the state, so
    hovering its table row previews that state's layout on the display."""
    seg = {"g": [str(text)], "r": str(code)}
    m = _MORPH.match(str(code))
    if m:
        seg["p"] = m.group(2)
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


def _records(recs, fields, sort_name, descending, rows):
    """A list of records (a dict per row, as groupStats returns): a column per key."""
    from .session import GROUP_SHOWN
    # a row's "_links" {column: elements} links that cell's value to the elements it counts
    cols = [_field_name(f) for f in fields] if fields else list(dict.fromkeys(k for r in recs for k in r if k not in ("_links", "_run")))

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
            return run_link(plain_text(v), code)
        if items:
            return _cell((plain_text(v) if not isinstance(v, float) else f"{v:.4g}", items))
        return cell(v)
    rws = [[linked_cell(r, c) for c in cols] for r in recs]
    if sort_name:
        rws = _sorted_rows(rws, [r.get(sort_name) for r in recs], sort_name, True if descending is None else bool(descending))
    return _table(cols, rws[:rows], rest=[x for r in recs[rows:] for x in r.values() if isinstance(x, (Node, Edge))])


def table(ctx, fields=None, sort=None, descending=None, rows=TABLE_ROWS, **_):
    v, kind = ctx.value, ctx.kind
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
        return _table([str(i + 1) for i in range(n)], [[_cell(x) for x in r] for r in v[:rows]])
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
        rws, keys = [], []
        for x in items:
            rws.append([_cell(x)] + [_cell(_read(x, n)) for n in names])
            keys.append(_read(x, sort_name) if sort_name else None)
        if sort_name:
            rws = _sorted_rows(rws, keys, sort_name, True if descending is None else bool(descending))
        rest = items[rows:]
        return _table([first] + names, rws[:rows], ann=_ann(v), rest=rest)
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
    ("gallery", lambda ctx, **o: _gallery(ctx, **o), "a small drawing per group in a gallery panel "
                "(gallery(side=\"bottom\") for one long row under the graph, columns=1, images=true, "
                "relayout=true); a set is one drawing", None),
]


def _gallery(ctx, **opts):
    from .clusterview import gallery_format
    return gallery_format(ctx, **opts)


# ---- commands --------------------------------------------------------------------

def _pipe_format(session, b):
    """The format b stands for after >>, or None (then >> is Python's shift)."""
    fmt = as_format(session, b)
    if fmt is None and callable(b) and not isinstance(b, type) and not hasattr(type(b), "__rrshift__"):
        fmt = custom(b)                    # x >> myFormat: a user function as a format
    return fmt


def gpipe(session, a, b):
    """``a >> b``: a value shown in a format (louvainClusters() >> table);
    otherwise Python's >>."""
    fmt = _pipe_format(session, b)
    if fmt is None:
        return a >> b
    from .runtime import autocall
    return Formatted(autocall(a), fmt)


# ``dept == 'x' >> table`` compiles to __glift__(__gmark__(), dept == __ghole__('x', table))
# (see compiler._LiftPipe): a frame per query being lifted, holding its format once known
_lift_frames = []


def gmark():
    _lift_frames.append(None)
    return len(_lift_frames)


def ghole(session, y, f):
    """The tail ``y >> f`` of a query: y itself when f is a format (the whole
    query is shown in it), otherwise Python's y >> f."""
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
    return Formatted(autocall(value), fmt)


def install(session):
    global _session
    _session = session
    session.out_formats = {name: Format(name, fn, doc, kinds=kinds) for name, fn, doc, kinds in BUILTIN}
    session.out_settings = {}

    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    # plain names, not system ones, so scripts can still use count = 0
    for name in ("folded", "summary", "count", "plain", "gallery", "inline"):
        session.ns[name] = session.out_formats[name]
    session.ns["__gpipe__"] = lambda a, b: gpipe(session, a, b)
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
        """showAs(value, format) prints value in an output format, as value >> format
        does: showAs(louvainClusters(), table), showAs(sel, "summary"). Formats: list,
        folded, table, summary, count, plain (see formats())."""
        session.display(Formatted(value, to_format(session, format)))

    def setFormat(target, format=None):
        """setFormat(kind, format) shows every value of that kind in format from now
        on: setFormat("groups", table), setFormat("set", summary). The kind can
        instead be a command, for just its results: setFormat(louvainClusters, table).
        Kinds: node, edge, set, groups, values, fieldvalue, dict, other. format can
        be a function: it gets the value and returns what to show.
        setFormat(kind) (or format None) goes back to the default."""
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
