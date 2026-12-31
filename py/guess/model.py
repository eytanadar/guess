"""Graph model: Graph, Node, Edge, GSet (sets of graph elements) and Field.

Mirrors the semantics of com/hp/hpl/guess/{Graph,Node,Edge,Field}.java, with
field storage held in plain Python dicts instead of HSQLDB.
"""
import operator
import time as _time
import re

from . import colors

# --------------------------------------------------------------------------
# Field types
# --------------------------------------------------------------------------

STRING = "VARCHAR"
INT = "INTEGER"
DOUBLE = "DOUBLE"
BOOL = "BOOLEAN"
LIST = "LIST"

_TYPE_ALIASES = {
    "varchar": STRING, "string": STRING, "str": STRING, "longvarchar": STRING, "text": STRING,
    "int": INT, "integer": INT, "tinyint": INT, "smallint": INT, "bigint": INT,
    "double": DOUBLE, "float": DOUBLE, "real": DOUBLE, "decimal": DOUBLE, "numeric": DOUBLE,
    "boolean": BOOL, "bool": BOOL, "bit": BOOL,
    "list": LIST, "array": LIST,
}


def normalize_type(t):
    if t in (str,):
        return STRING
    if t in (int,):
        return INT
    if t in (float,):
        return DOUBLE
    if t in (bool,):
        return BOOL
    if t in (list, tuple):
        return LIST
    s = str(t).strip().lower()
    s = s.split("(")[0]
    if s in _TYPE_ALIASES:
        return _TYPE_ALIASES[s]
    raise ValueError(f"unsupported field type: {t!r}")


class ValueList(list):
    """A list field's value: reads like a list, but can't be changed in place
    (that would bypass undo and the display); assign a new list instead."""
    __slots__ = ()

    def __hash__(self):
        return hash(tuple(self))

    def _frozen(self, *a, **k):
        raise GuessError("a list field's value can't be changed in place; assign a new one, "
                         "e.g. n.fruit = n.fruit + ['kiwi']")

    append = extend = insert = remove = pop = clear = sort = reverse = __setitem__ = __delitem__ = _frozen
    __iadd__ = __imul__ = _frozen

    def __add__(self, other):
        return list(self) + list(other)


def _as_items(value):
    """A list field's value: from a list, tuple, set, or text (comma-separated)."""
    if isinstance(value, str):
        items = [x.strip() for x in value.split(",")]
        items = [x for x in items if x]
    elif isinstance(value, (list, tuple, set, frozenset)):
        items = list(value)
    else:
        items = [value]
    for x in items:
        if not isinstance(x, (str, int, float, bool)):
            raise TypeError("list fields hold text, numbers and true/false")
    return ValueList(items)


def coerce(ftype, value):
    if value is None:
        return None
    if ftype == LIST:
        return value if isinstance(value, ValueList) else _as_items(value)
    if ftype == STRING:
        if isinstance(value, (list, tuple)):
            return ",".join(str(x) for x in value)     # [12, 21, 12] -> "12,21,12" (pieChart reads it)
        return value if isinstance(value, str) else str(value)
    if ftype == INT:
        if isinstance(value, bool):
            return int(value)
        if isinstance(value, str):
            value = value.strip()
            if value == "":
                return None
            return int(float(value))
        return int(value)
    if ftype == DOUBLE:
        if isinstance(value, str):
            value = value.strip()
            if value == "":
                return None
        return float(value)
    if ftype == BOOL:
        if isinstance(value, str):
            return value.strip().lower() in ("true", "1", "yes", "t")
        return bool(value)
    return value


class GuessError(Exception):
    """User-facing error raised by GUESS operations."""


class TimeLimitReached(KeyboardInterrupt):
    """A run went past setTimeLimit() or timeLimit(): stops it like the Stop button."""


DEADLINE = [None]       # time.monotonic() after which long loops stop (setTimeLimit / timeLimit)


def check_time():
    """Long loops call this: past the deadline, stop as Stop would (layouts keep their positions)."""
    d = DEADLINE[0]
    if d is not None and _time.monotonic() > d[0]:
        DEADLINE[0] = None
        err = TimeLimitReached(f"time limit of {d[1]:g} s")
        err.limit = d                    # which limit fired: a timeLimit() block catches only its own
        raise err


QUIET = [0]             # > 0 while a statement that ends in `;` runs: note() prints nothing


def note(*parts, **kw):
    """A command's routine note: a line that reports what it just did and needs nothing
    from the user (generated, loaded, built, wrote, saved, added, removed ... with counts).
    It prints like print(), except while a statement ending in `;` runs. Warnings,
    "note:" advisories, results and anything a user prints always show: use print() for them.
    In a loop, the same note (numbers aside) prints three times, then a line says the rest are hidden."""
    if QUIET[0]:
        return
    key = re.sub(r"\d+(\.\d+)?", "#", " ".join(map(str, parts)))
    NOTES[key] = k = NOTES.get(key, 0) + 1
    if k <= 3:
        print(*parts, **kw)
    elif k == 4:
        print("(more notes like that hidden; end the line with ; to hide them all)")


NOTES = {}      # note text with numbers blanked -> times shown in this run (session.run clears it)


class _Quiet:
    """with __quiet__(): the compiler wraps statements that end in `;` (see compiler.hush)."""

    def __enter__(self):
        QUIET[0] += 1

    def __exit__(self, *exc):
        QUIET[0] -= 1


# The console's progress ring (docs/archive/PROGRESS_PLAN.md). The session sets the sink while a
# console cell runs; elsewhere (scripts, desktop Python, timers) progress() returns at once.
_PSINK = [None]          # where messages go (session.emit) or None
_PNEXT = [0.0]           # time.monotonic() before which progress() sends nothing
_PSPAN = [(0.0, 1.0)]    # the part of the ring the running work fills (progress_span)
PROGRESS_EVERY = 0.1     # seconds between messages


def progress(done, total, label=None):
    """Long loops call this with how far they are: the running cell's ring fills.
    Cheap in tight loops: it sends at most about 10 messages a second."""
    if _PSINK[0] is None:
        return
    now = _time.monotonic()
    if now < _PNEXT[0]:
        return
    _PNEXT[0] = now + PROGRESS_EVERY
    lo, hi = _PSPAN[0]
    f = min(max(done / total, 0.0), 1.0) if total else 0.0
    _PSINK[0]({"type": "progress", "frac": round(lo + (hi - lo) * f, 4), "label": label,
               "done": done, "total": total})


class progress_span:
    """with progress_span(0.5, 1.0): the work inside fills that part of the outer
    work's ring (a fit that runs a simulation), so the ring never jumps back."""

    def __init__(self, start, end):
        self.start, self.end = start, end

    def __enter__(self):
        self.outer = lo, hi = _PSPAN[0]
        _PSPAN[0] = (lo + (hi - lo) * self.start, lo + (hi - lo) * self.end)

    def __exit__(self, *exc):
        _PSPAN[0] = self.outer


def progress_range(n, label=None, start=0):
    """range(start, start + n) that reports progress as it goes; progress inside the
    loop's body fills that step's part of the ring (for it in progress_range(20, "iterations"))."""
    for i in range(n):
        progress(i, n, label)
        with progress_span(i / n, (i + 1) / n):
            yield start + i


# which line of the running cell is running: the compiler puts __at__(line) before each
# top-level statement, and __at__(line, 1) before calls in a top-level loop's body
_AT = {"line": None, "top": None, "shown": None, "t": 0.0, "next": 0.0, "acc": {}, "dwell": {}}
AT_EVERY = 0.25          # seconds between line messages from inside a loop


def progress_start(sink):
    """A console cell starts (sink: session.emit) or ends (None)."""
    _PSINK[0] = sink
    _PNEXT[0] = 0.0
    _PSPAN[0] = (0.0, 1.0)
    _AT.update(line=None, top=None, shown=None, t=_time.monotonic(), next=0.0, acc={}, dwell={})


def at_line(k, inner=0):
    """__at__: line k of the cell starts. Top-level lines are sent when they change.
    In a loop, the clock gates them, and a line known to be quick hands the ring to
    the line where the loop has spent its time (the next slow one runs soon again)."""
    a = _AT
    if not inner:
        a["top"] = k                     # output is labelled with the top-level line that made it
    if k == a["line"] or _PSINK[0] is None:
        return
    now = _time.monotonic()
    prev, d = a["line"], now - a["t"]
    a["line"], a["t"] = k, now
    if inner:
        a["dwell"][prev] = d
        a["acc"][prev] = a["acc"].get(prev, 0.0) + d
        if now < a["next"]:
            return
        a["next"] = now + AT_EVERY
        acc = a["acc"]
        if a["dwell"].get(k, AT_EVERY) < AT_EVERY and acc:
            k = max(acc, key=acc.get)
        acc.clear()
    else:
        a["acc"].clear()
    if k != a["shown"]:
        a["shown"] = k
        _PNEXT[0] = 0.0
        _PSPAN[0] = (0.0, 1.0)
        _PSINK[0]({"type": "at", "line": k})


# --------------------------------------------------------------------------
# Sets of graph elements
# --------------------------------------------------------------------------

def is_color_field(name):
    """Fields holding colors (color, strokecolor, labelcolor, ...): as Field.set."""
    return isinstance(name, str) and name.endswith("color")


def value_key(name, v):
    """The key a value groups under: colors by the color they mean (red,
    "#ff0000" and "255,0,0" are one), anything else as it is."""
    if is_color_field(name) and isinstance(v, str):
        c = colors.parse(v)
        if c is not None:
            return ("<color>", c)
    return v


def _distinct(name, values):
    out, seen = [], set()
    for v in values:
        k = value_key(name, v)
        try:
            if k in seen:
                continue
            seen.add(k)
        except TypeError:                 # unhashable: by identity
            if any(x is v for x in out):
                continue
        out.append(v)
    return out


def _no_formatted(what, other):
    """``degree > 3 >> myfmt`` that reached a query as degree > (3 >> myfmt)."""
    from .outformats import Formatted
    if isinstance(other, Formatted):
        name = getattr(other.fmt, "name", "format")
        raise GuessError(f"put the query in parentheses before >> {name}: ({what} ...) >> {name}")


class DistinctValues(list):
    """``dept.distinct``: each value once, remembering which elements have it,
    so the printed values link to them (hover 'dept1': the nodes in dept1)."""

    def __init__(self, items=(), name=None, source=None, whole=False):
        super().__init__(items)
        self.name = name          # the field's name
        self.source = source      # the elements the values came from
        self.whole = whole        # all of the field's elements (so `name == value` is the query)

    def groups(self):
        """value -> the elements with it (keyed by the values listed here, so a
        color spelled "#ff0000" on some elements joins the group of red)."""
        rep = {}
        for v in self:
            try:
                rep.setdefault(value_key(self.name, v), v)
            except TypeError:
                pass
        out = {}
        for e in self.source or ():
            v = getattr(e, self.name, None)
            try:
                k = value_key(self.name, v)
                out.setdefault(rep.get(k, v), []).append(e)
            except TypeError:       # unhashable value
                pass
        return out


class Values(list):
    """The values of one field over a set, e.g. ``(dept == "x").degree``: a list
    with summaries (.avg, .sum, .min, .max, .median, .distinct, .count)."""

    def _numeric(self):
        return [v for v in self if isinstance(v, (int, float)) and not isinstance(v, bool)]

    @property
    def count(self):
        return len(self)

    @property
    def sum(self):
        return sum(self._numeric())

    @property
    def avg(self):
        vals = self._numeric()
        return sum(vals) / len(vals) if vals else None

    mean = avg

    @property
    def median(self):
        vals = sorted(self._numeric())
        if not vals:
            return None
        m = len(vals) // 2
        return vals[m] if len(vals) % 2 else (vals[m - 1] + vals[m]) / 2

    @property
    def min(self):
        vals = [v for v in self if v is not None]
        return min(vals) if vals else None

    @property
    def max(self):
        vals = [v for v in self if v is not None]
        return max(vals) if vals else None

    # element-wise arithmetic: (g.nodes.degree * 2 + 4) is one value per element,
    # not list repetition. With a number, or another Values of the same length.
    def _zip(self, other, op):
        if isinstance(other, Values):
            if len(other) != len(self):
                raise GuessError(f"these lists of values have different lengths ({len(self)} and {len(other)})")
            pairs = zip(self, other)
        elif isinstance(other, (int, float)) and not isinstance(other, bool):
            pairs = ((v, other) for v in self)
        else:
            return NotImplemented
        out = Values(None if a is None or b is None else op(a, b) for a, b in pairs)
        out.__dict__.update({k: v for k, v in self.__dict__.items() if k == "_src"})
        return out

    def __add__(self, o):
        r = self._zip(o, operator.add)
        return list.__add__(self, o) if r is NotImplemented and isinstance(o, list) else r

    def __radd__(self, o):
        return self._zip(o, lambda a, b: b + a)

    def __sub__(self, o):
        return self._zip(o, operator.sub)

    def __rsub__(self, o):
        return self._zip(o, lambda a, b: b - a)

    def __mul__(self, o):
        return self._zip(o, operator.mul)

    def __rmul__(self, o):
        return self._zip(o, lambda a, b: b * a)

    def __truediv__(self, o):
        return self._zip(o, lambda a, b: a / b if b else None)

    def __rtruediv__(self, o):
        return self._zip(o, lambda a, b: b / a if a else None)

    def __floordiv__(self, o):
        return self._zip(o, lambda a, b: a // b if b else None)

    def __mod__(self, o):
        return self._zip(o, lambda a, b: a % b if b else None)

    def __pow__(self, o):
        return self._zip(o, operator.pow)

    def __neg__(self):
        return self._zip(-1, operator.mul)

    def map(self, mapping, default=None):
        """values.map({"a": red, "b": blue}, default=gray): each value looked up
        in mapping (a dict, or a function of the value)."""
        look = mapping if callable(mapping) else (lambda v: mapping.get(v, default))
        out = Values(look(v) for v in self)
        out.__dict__.update({k: v for k, v in self.__dict__.items() if k == "_src"})
        return out

    @property
    def distinct(self):
        out = _distinct(self.__dict__.get("_name"), self)
        src = self.__dict__.get("_src")
        return DistinctValues(out, self.__dict__.get("_name"), src) if src is not None else out


class FieldMap:
    """A field's values looked up in a mapping, one per element (Field.map)."""

    def __init__(self, field, mapping, default):
        self.field, self.default = field, default
        self.look = mapping if callable(mapping) else (lambda v: mapping.get(v, default))

    def __call__(self, elem):
        return self.look(self.field.get(elem))

    def __repr__(self):
        return f"{self.field.name}.map(...)"


class GSet(list):
    """An ordered collection of nodes/edges (or of other GSets).

    Attribute assignment broadcasts: ``g.nodes.color = red``.
    Attribute reads return a list of values: ``(freq > 10).freq``.
    ``&`` / ``|`` are order-preserving intersection / union; ``.difference(other)`` removes
    elements. (In Gython, ``a - b`` between nodes selects edges, as in the original.)

    ``s.grouplabel = "core"`` gives the set a label, printed inside its brackets
    (``[core: v1, v2, …]``); grouping commands label their groups themselves.
    """

    def __init__(self, items=(), annotation=None, grouplabel=None):
        super().__init__(items)
        object.__setattr__(self, "annotation", annotation)
        object.__setattr__(self, "grouplabel", grouplabel)

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)
        if name in ("grouplabel", "annotation"):     # (made without __init__)
            return None
        vals = Values(getattr(x, name) for x in self)
        vals._src, vals._name = [x for x in self if isinstance(x, (Node, Edge))], name
        return vals

    def __setattr__(self, name, value):
        if name in ("annotation", "grouplabel"):
            object.__setattr__(self, name, None if value is None else str(value) if name == "grouplabel" else value)
            return
        per = self._per_element(value)
        if per is not None:
            for x, v in zip(self, per):
                setattr(x, name, v)
            return
        fields = self._bulk_fields(name)
        if fields:
            for f in fields:
                f.set_all(self, value)
            return
        for x in self:
            setattr(x, name, value)

    def _per_element(self, value):
        """The value for each member when value gives one per member: a function
        of the member (s.width = lambda n: n.degree), a field (s.label = dept),
        a field's .map(...), or a Values / list as long as the set. None: one
        value for all (tuples are never split: (255, 0, 0) is a color)."""
        if isinstance(value, Field):
            return [value.get(x) for x in self]
        if isinstance(value, FieldMap):
            return [value(x) for x in self]
        if isinstance(value, Values) or (type(value) is list and value and len(value) == len(self)):
            if len(value) != len(self):
                raise GuessError(f"{len(value)} values for {len(self)} elements; give one value per element")
            return list(value)
        if callable(value) and not isinstance(value, (type, GSet)) and not hasattr(value, "_rgba"):
            return [value(x) for x in self]
        return None

    def _bulk_fields(self, name):
        """The fields for s.name = value when every member is a node (or every one an
        edge) of one graph and name is a plain field (or a node's size): each set in
        one pass (Field.set_all). None: set member by member."""
        if len(self) < 64:
            return None
        first = self[0]
        kind = type(first)
        if kind not in (Node, Edge):
            return None
        g = first._g
        if not all(type(x) is kind and x._g is g for x in self):
            return None
        schema = g.node_schema if kind is Node else g.edge_schema
        if kind is Node and name == "size":
            return [schema["width"], schema["height"]]
        f = schema.get(name)
        return [f] if f is not None else None

    def __contains__(self, x):
        """`n in s`: a hash lookup for nodes and edges (cached while the set is
        unchanged), so loops like [n for n in g.nodes if n in s] stay fast."""
        if len(self) < 24 or not isinstance(x, (Node, Edge)):
            return list.__contains__(self, x)
        d = self.__dict__
        key = (len(self), id(self[0]), id(self[-1]))
        cached = d.get("_idset")
        if cached is None or cached[0] != key:
            cached = (key, frozenset(map(id, self)))
            d["_idset"] = cached
        return id(x) in cached[1]

    # set algebra -----------------------------------------------------
    def __eq__(self, other):
        """Two sets are equal when they hold the same members, in any order
        (against a plain list, as lists: in order)."""
        if isinstance(other, (GSet, set, frozenset)):
            try:
                return set(self) == set(other)
            except TypeError:            # unhashable members (sets of groups)
                return all(x in other for x in self) and all(x in self for x in other)
        return list.__eq__(self, other)

    def __ne__(self, other):
        r = self.__eq__(other)
        return r if r is NotImplemented else not r

    __hash__ = None                       # as list: a set can change, so it isn't hashable

    def __add__(self, other):
        """``a + b`` on two sets: their union, as ``a | b`` (each member once,
        in order). With a plain list: list concatenation."""
        if isinstance(other, GSet):
            seen, out = set(), GSet()
            for x in list.__iter__(self):
                if id(x) not in seen:
                    seen.add(id(x))
                    out.append(x)
            for x in other:
                if id(x) not in seen:
                    seen.add(id(x))
                    out.append(x)
            return out
        return list.__add__(self, other)

    def __iadd__(self, other):
        if isinstance(other, GSet):
            seen = set(map(id, self))
            for x in other:
                if id(x) not in seen:
                    seen.add(id(x))
                    self.append(x)
            return self
        return list.__iadd__(self, other)

    def __and__(self, other):
        _no_formatted("…", other)
        other = _as_seq(other)
        if other is None:
            return NotImplemented
        keep = set(map(id, _flatten(other)))
        return GSet((x for x in _flatten(self) if id(x) in keep))

    def __rand__(self, other):
        _no_formatted("…", other)
        other = _as_seq(other)
        if other is None:
            return NotImplemented
        return GSet(other) & self

    def __or__(self, other):
        _no_formatted("…", other)
        other = _as_seq(other)
        if other is None:
            return NotImplemented
        seen = set()
        out = GSet()
        for x in list(_flatten(self)) + list(_flatten(other)):
            if id(x) not in seen:
                seen.add(id(x))
                out.append(x)
        return out

    def __ror__(self, other):
        _no_formatted("…", other)
        other = _as_seq(other)
        if other is None:
            return NotImplemented
        return GSet(other) | self

    def set(self, **fields):
        """Sets several fields on every member at once (each as s.field = value would)
        and gives back the set: (dept == 'dept1').set(color=red, size=3).

        Example: ((dept == 'dept1') <+> (dept == 'dept3')).set(weight=2)"""
        for name, value in fields.items():
            setattr(self, name, value)
        return self

    def difference(self, other):
        """The elements of this set that are not in other (order-preserving)."""
        seq = _as_seq(other)
        if seq is None:
            raise GuessError(f"can't remove {other!r} from a set")
        drop = set(map(id, _flatten(seq)))
        return GSet((x for x in _flatten(self) if id(x) not in drop))

    def __getitem__(self, key):
        if isinstance(key, str):
            # g.nodes["New York"]: the member with that name
            for x in self:
                if getattr(x, "_name", None) == key:
                    return x
            raise GuessError(f"no {'node' if any(isinstance(x, Node) for x in self[:1]) else 'element'} called {key!r} here")
        r = super().__getitem__(key)
        if isinstance(key, slice):
            return GSet(r, self.annotation)
        return r

    # helpers ----------------------------------------------------------
    def encircle(self, shape=None, color=None, **look):
        """s.encircle("blob") draws a shape around the set's nodes, as
        encircle(s, ...) does; again on the same nodes, it changes that shape."""
        g = next((x._g for x in elements_of(self)), None)
        fn = next((l.ns["encircle"] for l in getattr(g, "listeners", ()) if "encircle" in getattr(l, "ns", {})), None)
        if fn is None:
            raise GuessError("encircle needs a set of nodes or edges")
        return fn(self, shape, color, **look)

    def sortBy(self, field, descending=False):
        return sort_by(self, field, descending)

    def where(self, test):
        """g.edges.where(lambda e: e.node1.dept != e.node2.dept): the members for
        which test(member) is true, as a set (a query you write yourself)."""
        if not callable(test):
            raise GuessError("where() needs a function, e.g. s.where(lambda n: n.degree > 3)")
        ann = getattr(self, "annotation", None)
        return GSet((x for x in self if test(x)), annotation=f"({ann}) where …" if ann else "where …")

    def neighbors(self, hops=1, via=None, direction="both", keep=False):
        """s.neighbors(): the nodes one step from the set's nodes (and the ends of
        its edges). hops=3 goes up to three steps (None: as far as they reach);
        via= only steps along those edges, a set such as freq > 100 or a
        function of the edge; direction="out" or "in" follows directed edges
        one way (undirected edges always count); keep=true includes the
        starting nodes. E.g. v1.neighbors(hops=3, via=freq > 100)."""
        return neighbors_of(self, hops, via, direction, keep)

    def groupBy(self, field):
        return group_by(self, field)

    def groupAndSortBy(self, field):
        return group_by(self, field, sort=True)

    @property
    def nodes(self):
        """The nodes in the set plus the endpoints of its edges, e.g.
        (freq > 100).nodes: everyone involved in a heavy edge."""
        out, seen = [], set()
        for x in _flatten(self):
            for n in ((x,) if isinstance(x, Node) else (x._n1, x._n2) if isinstance(x, Edge) else ()):
                if id(n) not in seen:
                    seen.add(id(n))
                    out.append(n)
        return GSet(out, "nodes")

    @property
    def edges(self):
        """The edges in the set plus the edges touching its nodes, e.g.
        (dept == 'dept3').edges: every edge of department three."""
        out, seen = [], set()
        for x in _flatten(self):
            for e in ((x,) if isinstance(x, Edge) else x._inc.values() if isinstance(x, Node) else ()):
                if id(e) not in seen:
                    seen.add(id(e))
                    out.append(e)
        return GSet(out, "edges")


class _LiveSet(GSet):
    """g.nodes / g.edges, shared between calls until the graph changes. Changing
    the set itself (append, sort, a label...) first detaches it from the cache."""

    def _detach(self):
        c, label, _d = self.__dict__.pop("_cache", (None, None, None))
        if c is not None and c.get(label, (0, None))[1] is self:
            del c[label]

    def __getitem__(self, key):
        c, label, d = self.__dict__.get("_cache", (None, None, None))
        if isinstance(key, str) and label == "g.nodes" and key in d:
            return d[key]
        return super().__getitem__(key)

    def __contains__(self, x):
        c, label, d = self.__dict__.get("_cache", (None, None, None))
        if isinstance(x, str) and label == "g.nodes":        # "1" in g.nodes: by name, as g.nodes["1"]
            return x in d
        return super().__contains__(x)

    def __setattr__(self, name, value):
        if name in ("annotation", "grouplabel"):
            self._detach()
        super().__setattr__(name, value)


def _detaching(name):
    def f(self, *a, **k):
        self._detach()
        return getattr(GSet, name)(self, *a, **k)
    f.__name__ = name
    return f


for _m in ("append", "extend", "insert", "remove", "pop", "clear", "sort", "reverse",
           "__setitem__", "__delitem__", "__iadd__", "__imul__"):
    setattr(_LiveSet, _m, _detaching(_m))


def neighbors_of(start, hops=1, via=None, direction="both", keep=False):
    """The nodes within `hops` steps of start's nodes (see GSet.neighbors)."""
    if direction not in ("both", "out", "in"):
        raise GuessError('direction should be "both", "out" or "in"')
    if hops is not None and (not isinstance(hops, int) or hops < 1):
        raise GuessError("hops should be a whole number of steps, 1 or more (or None for no limit)")
    if via is None:
        ok = None
    elif callable(via) and not isinstance(via, (list, tuple, GSet)):
        ok = via
    else:
        allowed = {id(x) for x in _flatten([via] if isinstance(via, (Node, Edge)) else via) if isinstance(x, Edge)}
        ok = lambda e: id(e) in allowed  # noqa: E731
    first = GSet([start]).nodes if isinstance(start, (Node, Edge)) else GSet(start).nodes
    seen = {id(n) for n in first}
    frontier, out, step = list(first), [], 0
    while frontier and (hops is None or step < hops):
        step += 1
        nxt = []
        for n in frontier:
            for e in n._inc.values():
                if e._directed and direction != "both":
                    if (direction == "out") != (e._n1 is n):
                        continue
                if ok is not None and not ok(e):
                    continue
                o = e._n2 if e._n1 is n else e._n1
                if id(o) not in seen:
                    seen.add(id(o))
                    nxt.append(o)
        out += nxt
        frontier = nxt
    ann = getattr(start, "annotation", None) or getattr(start, "_name", None)
    return GSet((list(first) if keep else []) + out,
                f"within {hops} step{'s' if hops != 1 else ''} of {ann}" if ann and hops else
                f"reachable from {ann}" if ann else "neighbors")


def _as_seq(o):
    if isinstance(o, (Node, Edge)):
        return [o]
    if isinstance(o, (list, tuple, set, frozenset)):
        return list(o)
    return None


def _flatten(seq):
    for x in seq:
        if isinstance(x, (list, tuple, set, frozenset)):
            yield from _flatten(x)
        else:
            yield x


def degree_of(n):
    """A node's degree, a self-loop counting 2 (as networkx; handshake and Euler counts hold)."""
    return len(n._inc) + sum(e._n1 is e._n2 for e in n._inc.values())


def linked_pairs(edges):
    """How many different pairs of nodes the edges link (parallel edges count
    once, self-loops not at all): the numerator of density."""
    return len({frozenset((e._n1._id, e._n2._id)) for e in edges if e._n1 is not e._n2})


def density_of(edges, n):
    """Linked pairs over possible pairs, n(n-1)/2. If any edge is directed,
    linked ordered pairs over n(n-1) instead, an undirected edge linking both
    ways. Parallel edges count once, self-loops not at all."""
    edges = [e for e in edges if e._n1 is not e._n2]
    if n < 2:
        return 0.0
    if not any(e._directed for e in edges):
        return linked_pairs(edges) / (n * (n - 1) / 2)
    arcs = {(e._n1._id, e._n2._id) for e in edges} | {(e._n2._id, e._n1._id) for e in edges if not e._directed}
    return len(arcs) / (n * (n - 1))


def file_column(schema, name, keep=()):
    """The field name for a file column: a column named like a field GUESS
    computes or controls (degree, indegree, a node's name, ...) gets a trailing
    underscore instead of being dropped. `keep` lists names the format itself
    uses (a GDF's name, node1, node2, directed)."""
    f = schema.get(name)
    if f is not None and name not in keep and (f.compute is not None or f.readonly):
        return name + "_"
    return name


def elements_of(obj):
    """Yield the graph elements contained in obj (node, edge, or nested seqs)."""
    if isinstance(obj, (Node, Edge)):
        yield obj
    elif isinstance(obj, (list, tuple, set, frozenset)):
        for x in obj:
            yield from elements_of(x)


# --------------------------------------------------------------------------
# Fields
# --------------------------------------------------------------------------

NODE = "node"
EDGE = "edge"

_OPS = {
    "==": operator.eq, "!=": operator.ne, "<": operator.lt,
    "<=": operator.le, ">": operator.gt, ">=": operator.ge,
}


def encoded(field, enc):
    """colorize, resize, shapeBy ...: `field` now drives `enc` ("color", "size" or
    "shape") for its kind of element, and no other field does (legendFor's default)."""
    g = getattr(field, "graph", None)
    if g is None:
        return
    for (kind, name), encs in list(g.encodings.items()):
        if kind == field.kind and enc in encs:
            encs.remove(enc)
            if not encs:
                del g.encodings[(kind, name)]
    g.encodings.setdefault((field.kind, field.name), []).append(enc)


class Field:
    """A node or edge attribute. Comparing a field yields the matching elements.

    ``freq > 10`` -> GSet of edges; ``x > y`` -> nodes whose x exceeds y.
    """

    def __init__(self, graph, name, kind, ftype, default=None, *, visual=False,
                 readonly=False, compute=None, builtin=False):
        self.graph = graph
        self.name = name
        self.kind = kind
        self.type = ftype
        self.default = coerce(ftype, default)
        self.visual = visual
        self.readonly = readonly
        self.compute = compute
        self.builtin = builtin
        # computed fields (betweenness, component, ...): the graph version
        # their values describe; reading them on a changed graph recomputes
        # them once. None for ordinary fields and computed ones a user has
        # assigned to (their values are the user's from then on).
        self.lazy_at = None
        # made by a command (louvainClusters' louvain_class), not loaded or added by hand
        self.derived = False

    __hash__ = object.__hash__
    _order = None        # the order of the field's values: None (largest group first), "value", "text", "rank" or a list
    ranked = False       # the order is a ranking (bins, low to high): colorize gives a gradient

    @property
    def order(self):
        """dept.order = ["dept3", "dept1"] (those first, the rest after),
        "value" (natural order: dept2 before dept10), "text" (plain text order:
        dept10 before dept2) or "count" / None (the largest group first, the
        default). Colors from a categorical palette, distinct colors, legends
        and shapes follow it."""
        return self._order

    @order.setter
    def order(self, spec):
        self._order = check_order(self, spec)

    def __repr__(self):
        return self.name

    # value access -------------------------------------------------------
    def get(self, elem):
        if self.compute is not None:
            return self.compute(elem)
        if self.lazy_at is not None and self.lazy_at != self.graph._version:
            self.graph._refresh_lazy(self)
        return elem._vals.get(self.name, self.default)

    def out(self, elem):
        """get(), for writing to a file: a color name whose color depends on
        colorNames() (gray, orange ...) comes out as r,g,b."""
        v = self.get(elem)
        return colors.file_value(v) if is_color_field(self.name) else v

    def set(self, elem, value):
        self._store(elem, self._check(value))

    def set_all(self, elems, value):
        """The same value for every element (s.color = red): checked once, then stored."""
        v = self._check(value)
        for e in elems:
            self._store(e, v)

    def _check(self, value):
        """value as stored, or a GuessError."""
        if self.readonly:
            raise GuessError(f"field '{self.name}' is read-only")
        if self.name == "labelpos" and self.kind == NODE and value is not None:
            value = str(value).lower()
            if value not in LABEL_POSITIONS:
                raise GuessError(f"labelpos should be one of {', '.join(LABEL_POSITIONS)}, got {value!r}")
        if self.kind == EDGE and self.builtin and self.name in _EDGE_CHOICES and value is not None:
            value = str(value).lower()
            if value not in _EDGE_CHOICES[self.name]:
                raise GuessError(f"{self.name} should be one of {', '.join(_EDGE_CHOICES[self.name])}, got {value!r}")
        if self.name == "style" and self.kind == NODE and isinstance(value, str):
            value = style_number(value)  # n.style = 'triangle'
        if self.name == "labelsize" and value is not None and float(value) <= 0:
            raise GuessError("labelsize should be a positive scale (1 = normal)")
        if self.name.endswith("color") and value is not None:
            try:
                value = colors.normalize(value)
            except ValueError as e:
                raise GuessError(str(e)) from None
        try:
            return coerce(self.type, value)
        except (TypeError, ValueError):
            raise GuessError(
                f"cannot store {value!r} in {self.kind} field '{self.name}' ({self.type})"
            ) from None

    def _store(self, elem, v):
        j = self.graph.journal
        if j is not None:
            j.note(elem, self.name)
        if self.lazy_at is not None:
            self.lazy_at = None          # assigned by the user: no longer recomputed
        if self.name == "weight" and self.kind == EDGE:
            self.graph._version += 1     # weighted measures depend on it
        was = elem._vals.get(self.name, self.default) if self.name in ("visible", "x", "y") else None
        elem._vals[self.name] = v
        if self.name in self.graph.watched:
            self.graph.watched_changed = True
        if self.name == "visible" and bool(v) != bool(was):
            self.graph._visibility_cascade(elem, bool(v))
        if self.visual:
            if self.name in ("x", "y") and isinstance(elem, Node):
                self.graph.moved_nodes.add(elem._id)
                if self.graph.bends and was is not None:
                    self.graph._carry_bends(elem, self.name, float(v) - float(was))
            else:
                self.graph._mark_field(elem, self.name)

    def elements(self):
        return self.graph._nodes_list() if self.kind == NODE else self.graph._edges_list()

    def values(self):
        return [self.get(e) for e in self.elements()]

    # aggregates ---------------------------------------------------------
    def _numeric(self):
        return [v for v in self.values() if isinstance(v, (int, float)) and not isinstance(v, bool)]

    @property
    def max(self):
        vals = [v for v in self.values() if v is not None]
        return max(vals) if vals else None

    @property
    def min(self):
        vals = [v for v in self.values() if v is not None]
        return min(vals) if vals else None

    @property
    def avg(self):
        vals = self._numeric()
        return sum(vals) / len(vals) if vals else None

    @property
    def sum(self):
        return sum(self._numeric())

    @property
    def median(self):
        return Values(self.values()).median

    @property
    def count(self):
        return len(self.values())

    def __iter__(self):
        """``max(degree)``, ``for v in dept``: the field's values."""
        return iter(self.values())

    @property
    def distinct(self):
        out = _distinct(self.name, self.values())
        if self._order is not None and self.type != LIST:      # in the field's order (dept.order = ...)
            key = order_key(self)
            out.sort(key=lambda v: (v is None, key(v)))
        return DistinctValues(out, self.name, self.elements(), whole=True)

    # queries --------------------------------------------------------------
    def _query(self, sym, other):
        _no_formatted(f"{self.name} {sym}", other)
        if self.type == LIST and not isinstance(other, Field):
            return self._list_query(sym, other)
        op = _OPS[sym]
        out = GSet(annotation=f"{self.name} {sym} {_fmt(other)}")
        if isinstance(other, Field):
            if other.kind != self.kind:
                raise GuessError(f"cannot compare {self.kind} field '{self.name}' "
                                 f"with {other.kind} field '{other.name}'")
            for e in self.elements():
                a, b = self.get(e), other.get(e)
                if _safe(op, a, b):
                    out.append(e)
        else:
            other = _query_value(self, other)
            for e in self.elements():
                if _safe(op, self.get(e), other):
                    out.append(e)
            if not out:
                self._note_mismatch(sym, other)
        return out

    _NUMERIC = ("INTEGER", "INT", "DOUBLE", "FLOAT", "REAL", "BIGINT", "SMALLINT", "TINYINT", "DECIMAL", "NUMERIC")

    def _note_mismatch(self, sym, other):
        """`dept == 3` matches nothing because dept holds text: say so (once per field)."""
        numeric_field = str(self.type).upper() in self._NUMERIC
        is_num = isinstance(other, (int, float)) and not isinstance(other, bool)
        sample = next((v for v in self.values() if v is not None), None)
        if sample is None:
            return
        if numeric_field and isinstance(other, str):
            msg = f"note: {self.name} holds numbers, but {other!r} is text, so {self.name} {sym} {other!r} matches nothing"
        elif not numeric_field and str(self.type).upper() in ("VARCHAR", "STRING", "TEXT") and is_num is False \
                and isinstance(other, str) and other.lstrip("-").replace(".", "", 1).isdigit() \
                and not any(str(v) == other for v in self.values()):
            msg = (f"note: {self.name} holds text such as {sample!r}; nothing is {other!r} "
                   f"(compare with one of its values)")
        else:
            return
        noted = self.graph.__dict__.setdefault("_noted_mismatch", set())
        if (self.kind, self.name, type(other).__name__) in noted:
            return
        noted.add((self.kind, self.name, type(other).__name__))
        print(msg)

    def __eq__(self, other):
        return self._query("==", other)

    def __ne__(self, other):
        return self._query("!=", other)

    def __lt__(self, other):
        return self._query("<", other)

    def __le__(self, other):
        return self._query("<=", other)

    def __gt__(self, other):
        return self._query(">", other)

    def __ge__(self, other):
        return self._query(">=", other)

    def __getitem__(self, state):
        """``freq[1999]``: this field's values in a saved state. ``degree[v1]``
        is v1's value, and ``degree[dept == 'a']`` the values of a set's
        elements, in order (a state's name is never a node or a set)."""
        if isinstance(state, (Node, Edge)):
            return self.get(state)
        if isinstance(state, (GSet, list, tuple)) and all(isinstance(x, (Node, Edge)) for x in state):
            return [self.get(x) for x in state]
        from .states import field_in_state
        return field_in_state(self, state)

    def _list_query(self, sym, other):
        """A list field: == a list is the same items (any order); == one value
        is having it; != the opposite."""
        if sym not in ("==", "!="):
            raise GuessError(f"{self.name} holds lists: compare with == or != "
                             f"(or use {self.name}.hasAny(...) / {self.name}.hasAll(...))")
        if isinstance(other, (list, tuple, set, frozenset)):
            want = _key_set(other)
            test = lambda v: v is not None and _key_set(v) == want   # noqa: E731
        else:
            test = lambda v: v is not None and other in v           # noqa: E731
        out = GSet(annotation=f"{self.name} {sym} {_fmt(list(other) if isinstance(other, (tuple, set, frozenset)) else other)}")
        for e in self.elements():
            if test(self.get(e)) == (sym == "=="):
                out.append(e)
        return out

    def _items_query(self, values, need_all):
        if self.type != LIST:
            raise GuessError(f"{self.name} isn't a list field (make one with {'Node' if self.kind == NODE else 'Edge'}.name = [])")
        if len(values) == 1 and isinstance(values[0], (list, tuple, set, frozenset, GSet)):
            values = tuple(values[0])
        shown = ", ".join(_fmt(v) for v in values)
        out = GSet(annotation=f"{self.name}.{'hasAll' if need_all else 'hasAny'}({shown})")
        for e in self.elements():
            v = self.get(e) or ()
            if (all if need_all else any)(w in v for w in values):
                out.append(e)
        return out

    def hasAny(self, *values):
        """``fruit.hasAny('plum', 'apple')``: the elements whose list field has
        at least one of these values."""
        return self._items_query(values, False)

    def hasAll(self, *values):
        """``fruit.hasAll('plum', 'apple')``: the elements whose list field has
        every one of these values (and maybe others)."""
        return self._items_query(values, True)

    def find(self, value):
        """``dept.find('eng')``: the elements whose value is 'eng' (the same
        as ``dept == 'eng'``)."""
        return self._query("==", value)

    def bin(self, bins=5, method="quantile", name=None, right=False, labels=None):
        """``degree.bin(5) >> color``: a new field (degree_bin) holding each
        element's bin, labelled by its range ("3–9") and sorted low to high, so
        palettes, sizes and legends follow the bins. bins is a count or a list
        of cut points (degree.bin([3, 10])); method is how a count is split:
        "quantile" (the same number in each, the default), "equal" (equal
        width), "log" (exponential intervals), "jenks" (natural breaks),
        "stddev" (one standard deviation wide, around the mean), "headtail"
        (head/tail breaks, for heavy tails) or "pretty" (round numbers).
        name= names the new field. A value on a cut point goes in the upper
        bin; right=true puts it in the lower one, as R's cut does. labels= a
        list naming the bins, low to high (wealth.bin(3, labels=["low", "mid",
        "high"])), instead of their ranges."""
        from .binning import bin_field
        return bin_field(self, bins, method, name, right, labels)

    def map(self, mapping, default=None):
        """``g.nodes.color = tier.map({"gold": orange, "silver": gray}, default=white)``:
        each element's value looked up in mapping (a dict, or a function of the
        value), for setting a field on a set, one value per element."""
        return FieldMap(self, mapping, default)

    def isin(self, values):
        """``dept in ("a", "b")`` in Gython: the elements whose value is one of
        values."""
        _no_formatted(f"{self.name} in", values)
        if isinstance(values, (str, Field)) or not hasattr(values, "__iter__"):
            values = [values]
        if self.type == LIST:                  # a list field: having any of them
            return self.hasAny(*values)
        want = [_query_value(self, v) for v in values]
        shown = ", ".join(_fmt(v) for v in values)
        out = GSet(annotation=f"{self.name} in ({shown})")
        for e in self.elements():
            v = self.get(e)
            if any(_safe(operator.eq, v, w) for w in want):
                out.append(e)
        return out

    def like(self, pattern):
        """SQL LIKE: ``%`` matches any run, ``_`` any single character."""
        _no_formatted(f"{self.name} like", pattern)
        rx = _like_regex(str(pattern))
        out = GSet(annotation=f"{self.name} like {pattern!r}")
        for e in self.elements():
            v = self.get(e)
            if self.type == LIST:              # a list field: any of its items
                if v and any(rx.fullmatch(str(x)) for x in v):
                    out.append(e)
            elif v is not None and rx.fullmatch(str(v)):
                out.append(e)
        return out


def _key_set(values):
    """A list's items as a set, for comparing lists in any order (1 and 1.0 alike)."""
    return frozenset(values)


def field_ref(graph, kind, name):
    """How Gython code names a field: the bare name, or Edge.name for an edge
    field when a node field of the same name (stored, or computed on first
    read like betweenness) takes the bare name."""
    if kind != EDGE or graph is None:
        return name
    return f"Edge.{name}" if name in graph.node_schema or (NODE, name) in graph.lazy_fields else name


def as_field(graph, f, what="this", kinds=(NODE, EDGE)):
    """A field from a Field or its name ("degree"); a clear error otherwise,
    with a suggestion for a misspelt name."""
    if isinstance(f, Field):
        if f.kind not in kinds:
            raise GuessError(f"{what} needs a {' or '.join(kinds)} field, not the {f.kind} field '{f.name}'")
        return f
    if isinstance(f, str) and graph is not None:
        for kind in kinds:
            sch = graph.node_schema if kind == NODE else graph.edge_schema
            if f in sch:
                return sch[f]
        for kind in kinds:                       # a computed field not used yet ("pagerank")
            if (kind, f) in getattr(graph, "lazy_fields", {}):
                return graph._lazy_field(kind, f)
        import difflib
        pool = [n for kind in kinds for n in (graph.node_schema if kind == NODE else graph.edge_schema)]
        close = difflib.get_close_matches(f, pool, n=1, cutoff=0.7)
        hint = f" (did you mean '{close[0]}'?)" if close else ""
        raise GuessError(f"there's no {' or '.join(kinds)} field '{f}'{hint}")
    raise GuessError(f"{what} needs a field (e.g. dept, or \"dept\"), got {f!r}")


def _fmt(v):
    return v.name if isinstance(v, Field) else repr(v)


def _query_value(field, v):
    if isinstance(v, (Node, Edge)):
        return v
    if field.name == "style" and field.kind == NODE and isinstance(v, str):
        return style_number(v)        # style == 'triangle'
    if is_color_field(field.name) and isinstance(v, str) and not isinstance(v, colors.Color) \
            and colors.parse(v) is not None:
        return colors.Color(v)        # color == "#ff0000" matches red (Color compares by meaning)

    if isinstance(v, (int, float)) and not isinstance(v, bool) and str(field.type).upper() in (
            "INTEGER", "INT", "DOUBLE", "FLOAT", "REAL", "BIGINT", "SMALLINT", "TINYINT", "DECIMAL", "NUMERIC"):
        return v                      # numbers compare as given: degree < 4.75 is not degree < 4
    try:
        return coerce(field.type, v)
    except (TypeError, ValueError):
        return v


def _safe(op, a, b):
    if a is None or b is None:
        if op is operator.eq:
            return a is None and b is None
        if op is operator.ne:
            return not (a is None and b is None)
        return False
    try:
        return op(a, b)
    except TypeError:
        return False


_like_cache = {}


def _like_regex(pattern):
    rx = _like_cache.get(pattern)
    if rx is None:
        parts = []
        for ch in pattern:
            if ch == "%":
                parts.append(".*")
            elif ch == "_":
                parts.append(".")
            else:
                parts.append(re.escape(ch))
        rx = re.compile("".join(parts), re.DOTALL)
        _like_cache[pattern] = rx
    return rx


_COLOR_FIELDS = {"color", "strokecolor", "labelcolor"}


def _field_hint(schema, name):
    """' (did you mean 'color'?)' for a misspelt field name, or ''."""
    import difflib
    close = difflib.get_close_matches(name, [n for n in schema if n != name], n=1, cutoff=0.75)
    return f" (did you mean '{close[0]}'?)" if close else ""


def _new_field(g, kind, name, value):
    """v.score = 3 with no field score: make it (empty for the others), unless the
    name looks like a misspelt field."""
    schema, which = (g.node_schema, "Node") if kind == NODE else (g.edge_schema, "Edge")
    hint = _field_hint(schema, name)
    if hint or name.startswith("_") or not name.isidentifier():
        raise GuessError(f"no {kind} field '{name}'{hint}; to make one: {which}.{name} = {_default_for(value)}")
    note(f"new {kind} field {name}")
    return (g.addNodeField if kind == NODE else g.addEdgeField)(name, _infer_type(value), None)


def _keyword_field(schema, name):
    """n.class_ for a field called class (a Python keyword)."""
    import keyword
    if name.endswith("_") and keyword.iskeyword(name[:-1]) and name[:-1] in schema:
        return schema[name[:-1]]
    return None


def _read(f, elem, name):
    v = f.get(elem)
    if name in _COLOR_FIELDS and isinstance(v, str) and v:
        from .colors import Color
        return Color(v)            # so n.color == red and n.color.lighter(0.3) work
    if name == "style" and f.kind == NODE and type(v) is int:
        return Style(v)            # prints as 'triangle', still equal to 11
    return v


# ---- node shapes by name ------------------------------------------------------
# n.style = 'triangle' stores 11; the numbers still work. Several names may map to
# one number; the first listed is the one a style prints as.
STYLE_NAMES = {
    "rectangle": 1, "rect": 1, "box": 1, "square": 1,
    "circle": 2, "ellipse": 2, "oval": 2,
    "rounded": 3, "roundrect": 3, "roundedrectangle": 3,
    "image": 7,
    "triangle": 11, "diamond": 12, "hexagon": 13, "octagon": 14,
    "pentagon": 105, "heptagon": 107, "nonagon": 109, "decagon": 110,
}
_STYLE_PRINT = {}
for _n, _v in STYLE_NAMES.items():
    _STYLE_PRINT.setdefault(_v, _n)


def style_number(v):
    """A node style from its name ('triangle', 'polygon7') or number."""
    if not isinstance(v, str):
        return v
    key = v.strip().lower().replace(" ", "").replace("-", "").replace("_", "")
    if key.isdigit():
        return int(key)
    if key in STYLE_NAMES:
        return STYLE_NAMES[key]
    import re
    m = re.fullmatch(r"polygon\(?(\d+)\)?", key)
    if m and 3 <= int(m.group(1)) <= 64:
        return 100 + int(m.group(1))
    import difflib
    close = difflib.get_close_matches(key, STYLE_NAMES, n=1, cutoff=0.7)
    raise GuessError(f"no node style {v!r}" + (f" (did you mean {close[0]!r}?)" if close else "")
                     + f"; styles: {', '.join(dict.fromkeys(_STYLE_PRINT.values()))}, polygon3 … polygon64, or a number")


def style_name(n):
    """The name a style number prints as ('triangle'), or None."""
    if n in _STYLE_PRINT:
        return _STYLE_PRINT[n]
    if isinstance(n, int) and 103 <= n <= 164:
        return f"polygon{n - 100}"
    return None


class Style(int):
    """A node's style: a number that prints as its name and also equals it
    (v1.style == 'triangle' and v1.style == 11 are both true)."""

    def __repr__(self):
        name = style_name(int(self))
        return repr(name) if name else int.__repr__(self)

    def __str__(self):
        return style_name(int(self)) or int.__repr__(self)

    def __format__(self, spec):
        return format(str(self), spec) if spec == "" or not spec[-1:].isalpha() or spec[-1] == "s" else int.__format__(int(self), spec)

    def __eq__(self, other):
        if isinstance(other, str):
            try:
                return int(self) == style_number(other)
            except GuessError:
                return False
        return int.__eq__(self, other)

    def __ne__(self, other):
        r = self.__eq__(other)
        return r if r is NotImplemented else not r

    __hash__ = int.__hash__


def _default_for(value):
    """A sensible default to suggest for a new field holding values like this one."""
    if isinstance(value, bool):
        return "false"
    if isinstance(value, int):
        return "0"
    if isinstance(value, float):
        return "0.0"
    if isinstance(value, (list, tuple, set, frozenset)):
        return "[]"
    return "''"


def _infer_type(value):
    if isinstance(value, (list, tuple, set, frozenset)):
        return LIST
    if isinstance(value, bool):
        return BOOL
    if isinstance(value, int):
        return INT
    if isinstance(value, float):
        return DOUBLE
    return STRING


class FieldNamespace:
    """``Node.width`` / ``Edge.width`` disambiguation objects."""

    def __init__(self, graph, kind):
        object.__setattr__(self, "_graph", graph)
        object.__setattr__(self, "_kind", kind)

    def __getattr__(self, name):
        schema = self._graph.node_schema if self._kind == NODE else self._graph.edge_schema
        f = schema.get(name) or self._graph._lazy_field(self._kind, name) or _keyword_field(schema, name)
        if f is None and name in ("size", "shape"):     # channels for field >> Node.size (channels.py)
            from .channels import Channel
            return Channel(name, self._kind)
        if f is None:
            raise AttributeError(f"no {self._kind} field '{name}'{_field_hint(schema, name)}")
        return f

    def __setattr__(self, name, value):
        """``Node.score = 0`` makes a new node field, typed by its default (0: an
        integer field, 0.0: a number, "": text, false: true/false)."""
        schema = self._graph.node_schema if self._kind == NODE else self._graph.edge_schema
        which = "Node" if self._kind == NODE else "Edge"
        if name in schema or _keyword_field(schema, name) is not None:
            raise GuessError(f"{which}.{name} already exists; to set it everywhere: "
                             f"g.{'nodes' if self._kind == NODE else 'edges'}.{name} = {value!r}")
        if name.startswith("_") or not name.isidentifier():
            raise GuessError(f"'{name}' can't be a field name")
        add = self._graph.addNodeField if self._kind == NODE else self._graph.addEdgeField
        add(name, _infer_type(value), value)

    def setRangeField(self, field):
        """Node.setRangeField(span): the text field that holds existence ranges
        for `Node rcontains …` etc. (default: a field called range)."""
        if not isinstance(field, Field) or field.kind != self._kind:
            raise GuessError(f"setRangeField needs a {self._kind} field")
        self._graph.range_fields[self._kind] = field.name

    def rebuildRangeIndex(self):
        """Kept for old scripts: ranges are read when queried, so nothing to rebuild."""

    def __dir__(self):
        schema = self._graph.node_schema if self._kind == NODE else self._graph.edge_schema
        return list(schema) + ["setRangeField", "rebuildRangeIndex"]

    def __repr__(self):
        return "Node" if self._kind == NODE else "Edge"


# --------------------------------------------------------------------------
# Nodes and edges
# --------------------------------------------------------------------------

class Node:
    __slots__ = ("_g", "_id", "_name", "_vals", "_inc", "__weakref__")

    def __init__(self, graph, nid, name):
        object.__setattr__(self, "_g", graph)
        object.__setattr__(self, "_id", nid)
        object.__setattr__(self, "_name", name)
        object.__setattr__(self, "_vals", {})
        object.__setattr__(self, "_inc", {})  # edge id -> Edge

    def __getattr__(self, name):
        # a field from a header such as "_0" reads like any other; slots and dunders don't come here
        if name.startswith("_") and (name.startswith("__") or name in Node.__slots__ or name not in self._g.node_schema):
            raise AttributeError(name)
        g = self._g
        f = g.node_schema.get(name) or g._lazy_field(NODE, name) or _keyword_field(g.node_schema, name)
        if f is None:
            raise AttributeError(f"node '{self._name}' has no field '{name}'")
        return _read(f, self, name)

    def __setattr__(self, name, value):
        if name == "size":
            self.width = value
            self.height = value
            return
        f = self._g.node_schema.get(name) or _keyword_field(self._g.node_schema, name) or \
            _new_field(self._g, NODE, name, value)
        f.set(self, value)

    def __repr__(self):
        return self._name

    def __dir__(self):
        return sorted(set(self._g.node_schema) | {"size"} | {
            k for k in type(self).__dict__ if not k.startswith("_")})

    def set(self, **fields):
        """Sets several fields at once and gives back the node:
        addNode("zed").set(color=red, size=20).

        Example: v1.set(color=red, size=20)"""
        for name, value in fields.items():
            setattr(self, name, value)
        return self

    def __getitem__(self, state):
        from .states import element_in_state
        return element_in_state(self, state)

    @property
    def name(self):
        return self._name

    @property
    def size(self):
        return self.width

    # structure ------------------------------------------------------------
    @property
    def edges(self):
        """n.edges: every edge touching the node, as (n,).edges gives for a set."""
        return GSet(dict.fromkeys(self._inc.values()), f"edges of {self._name}")

    def getIncidentEdges(self):
        return GSet(self._inc.values())

    def getOutEdges(self):
        return GSet(e for e in self._inc.values() if not e._directed or e._n1 is self)

    def getInEdges(self):
        return GSet(e for e in self._inc.values() if not e._directed or e._n2 is self)

    def neighbors(self, hops=1, via=None, direction="both", keep=False):
        """n.neighbors(hops=2, via=freq > 100): the nodes within that many steps,
        along those edges only (see GSet.neighbors)."""
        return neighbors_of(self, hops, via, direction, keep)

    def getNeighbors(self):
        out = GSet()
        seen = set()
        for e in self._inc.values():
            o = e._n2 if e._n1 is self else e._n1
            if id(o) not in seen:
                seen.add(id(o))
                out.append(o)
        return out

    def getSuccessors(self):
        return GSet(dict.fromkeys(e.opposite(self) for e in self.getOutEdges()))

    def getPredecessors(self):
        return GSet(dict.fromkeys(e.opposite(self) for e in self.getInEdges()))


    def unweightedShortestPath(self, other):
        """The edges of a shortest path (fewest edges) to ``other``, following edge
        direction, as in the original: (v291.unweightedShortestPath(v376)).color = blue.
        Empty if there is no path; len(...) is the distance."""
        return self._shortest_path(other, weighted=False)

    def dijkstraShortestPath(self, other):
        """The edges of the shortest path to ``other`` using edge weights as lengths."""
        return self._shortest_path(other, weighted=True)

    def _shortest_path(self, other, weighted):
        import heapq
        if not isinstance(other, Node):
            raise GuessError("needs a target node")
        out = GSet(annotation=f"path {self._name} to {other._name}")
        if other is self:
            return out
        def steps(n):
            for e in n._inc.values():
                if e._directed and e._n1 is not n:
                    continue
                m = e.opposite(n)
                if m is not n:
                    yield e, m
        prev = {id(self): None}
        if weighted:
            dist = {id(self): 0.0}
            heap = [(0.0, 0, self)]
            k = 1
            while heap:
                d, _k, n = heapq.heappop(heap)
                if n is other:
                    break
                if d > dist[id(n)]:
                    continue
                for e, m in steps(n):
                    try:
                        w = abs(float(e._vals.get("weight", 1.0)))
                    except (TypeError, ValueError):
                        w = 1.0
                    nd = d + w
                    if nd < dist.get(id(m), float("inf")):
                        dist[id(m)] = nd
                        prev[id(m)] = (n, e)
                        heapq.heappush(heap, (nd, k, m))
                        k += 1
        else:
            frontier = [self]
            while frontier and id(other) not in prev:
                nxt = []
                for n in frontier:
                    for e, m in steps(n):
                        if id(m) not in prev:
                            prev[id(m)] = (n, e)
                            nxt.append(m)
                frontier = nxt
        if id(other) not in prev:
            return out
        path, n = [], other
        while prev[id(n)] is not None:
            n, e = prev[id(n)]
            path.append(e)
        out.extend(reversed(path))
        return out

    # graph elements are handles: copying one (e.g. networkx deep-copying a
    # graph that carries them as attributes) must give back the same element
    def __copy__(self):
        return self

    def __deepcopy__(self, memo):
        return self


class Edge:
    __slots__ = ("_g", "_id", "_n1", "_n2", "_directed", "_vals", "__weakref__")

    def __copy__(self):          # a handle, like Node
        return self

    def __deepcopy__(self, memo):
        return self

    def __init__(self, graph, eid, n1, n2, directed):
        object.__setattr__(self, "_g", graph)
        object.__setattr__(self, "_id", eid)
        object.__setattr__(self, "_n1", n1)
        object.__setattr__(self, "_n2", n2)
        object.__setattr__(self, "_directed", bool(directed))
        object.__setattr__(self, "_vals", {})

    def __getattr__(self, name):
        # a field from a header such as "_0" reads like any other; slots and dunders don't come here
        if name.startswith("_") and (name.startswith("__") or name in Edge.__slots__ or name not in self._g.edge_schema):
            raise AttributeError(name)
        g = self._g
        f = g.edge_schema.get(name) or g._lazy_field(EDGE, name) or _keyword_field(g.edge_schema, name)
        if f is None:
            raise AttributeError(f"edge {self!r} has no field '{name}'")
        return _read(f, self, name)

    def __setattr__(self, name, value):
        f = self._g.edge_schema.get(name) or _keyword_field(self._g.edge_schema, name) or \
            _new_field(self._g, EDGE, name, value)
        f.set(self, value)

    def __repr__(self):
        return f"{self._n1._name}{'->' if self._directed else '-'}{self._n2._name}"

    def set(self, **fields):
        """Sets several fields at once and gives back the edge, so it can go on a line
        that makes the edge: (a +> b).set(weight=3, cited=true).

        Example: (v1 +> v2).set(weight=3)"""
        for name, value in fields.items():
            setattr(self, name, value)
        return self

    def __getitem__(self, state):
        from .states import element_in_state
        return element_in_state(self, state)

    def __dir__(self):
        return sorted(set(self._g.edge_schema) | {
            k for k in type(self).__dict__ if not k.startswith("_")})

    def neighbors(self, hops=1, via=None, direction="both", keep=False):
        """e.neighbors(): the nodes next to the edge's two ends (keep=true
        includes the ends); hops, via and direction as in GSet.neighbors."""
        return neighbors_of(self, hops, via, direction, keep)

    def opposite(self, node):
        return self._n2 if node is self._n1 else self._n1

    def __iter__(self):
        """``a, b = e``: the two ends (node1, node2)."""
        return iter((self._n1, self._n2))

    def __contains__(self, node):
        """``n in e``: n is one of the edge's ends."""
        return node is self._n1 or node is self._n2

    def getNode1(self):
        return self._n1

    def getNode2(self):
        return self._n2


# --------------------------------------------------------------------------
# Graph
# --------------------------------------------------------------------------

# semantic zoom (zoom relative to the whole graph fitted; 0: no limit): the label shows from
# labelzoom in, the element is drawn from minzoom in and up to maxzoom
_ZOOM_FIELDS = [("labelzoom", DOUBLE, 0.0, True), ("minzoom", DOUBLE, 0.0, True), ("maxzoom", DOUBLE, 0.0, True)]

_NODE_BUILTINS = [
    # name, type, default, visual
    ("name", STRING, None, False),
    ("x", DOUBLE, 500.0, True),
    ("y", DOUBLE, 500.0, True),
    ("visible", BOOL, True, True),
    ("color", STRING, "cornflowerblue", True),
    ("strokecolor", STRING, None, True),
    ("strokewidth", DOUBLE, 0.0, True),     # border width; 0 = the display's (borderBy sets it for all)
    ("labelcolor", STRING, None, True),
    ("fixed", BOOL, False, False),
    ("style", INT, 2, True),
    ("width", DOUBLE, 10.0, True),
    ("height", DOUBLE, 10.0, True),
    ("label", STRING, None, True),
    ("image", STRING, None, True),
    ("labelvisible", BOOL, False, True),
    ("labelpos", STRING, "right", True),
    ("labelsize", DOUBLE, 1.0, True),
    ("labelrotation", DOUBLE, 0.0, True),    # degrees, clockwise; labels on the right turn around the node and stay upright
    *_ZOOM_FIELDS,
]

# where a node's label goes; "outside" lets GUESS pick a free side
LABEL_POSITIONS = ("right", "left", "above", "below", "inside", "outside")

_EDGE_BUILTINS = [
    ("color", STRING, "dandelion", True),
    ("labelcolor", STRING, None, True),
    ("visible", BOOL, True, True),
    ("width", DOUBLE, 2.0, True),
    ("weight", DOUBLE, 1.0, False),
    ("label", STRING, None, True),
    ("labelvisible", BOOL, False, True),
    ("labelsize", DOUBLE, 1.0, True),
    ("linestyle", STRING, "solid", True),
    ("arrowhead", STRING, "triangle", True),
    ("arc", DOUBLE, 0.0, True),           # circular-arc edges: the angle (degrees) at which the edge leaves its ends
    ("edgemark", STRING, "none", True),   # a glyph on the edge saying what kind it is
    ("markat", DOUBLE, 0.5, True),        # where along the edge, 0 (source) to 1 (target)
    ("marksize", DOUBLE, 1.0, True),
    ("markcolor", STRING, None, True),    # None: the edge's color
    *_ZOOM_FIELDS,
]

# how an edge's line is drawn, and the head on a directed edge's target end
LINE_STYLES = ("solid", "dashed", "dotted", "taper", "wave", "double", "fuzzy", "gradient", "flow", "fade")
ARROWHEADS = ("triangle", "swept", "open", "diamond", "circle", "tee", "none")
EDGE_MARKS = ("none", "dot", "circle", "square", "box", "diamond", "triangle", "tick", "ticks2", "ticks3",
              "slash", "slash2", "cross", "bar", "arrow", "chevron", "chevron2", "reverse")
_EDGE_CHOICES = {"linestyle": LINE_STYLES, "arrowhead": ARROWHEADS, "edgemark": EDGE_MARKS}


_UNSET = object()

class Journal:
    """What one command changed, so it can be undone: structural operations in
    order, each touched field value's previous value (first change only), and
    copies of g.deleted / g.bends if they changed."""

    __slots__ = ("ops", "values", "deleted", "bends", "first_node", "first_edge")

    def __init__(self, graph=None):
        self.ops = []          # ("add"|"rem", elem) | ("field"|"unfield", schema, name, Field)
        self.values = {}       # (id(elem), name) -> (elem, name, old value or _UNSET)
        self.deleted = None
        self.bends = None
        # ids only grow, so elements numbered from here on were added while this records: undoing
        # removes them outright, so their field changes needn't be kept (a quarter of a big load's memory)
        inf = float("inf")
        self.first_node = graph._next_node_id if graph is not None else inf
        self.first_edge = graph._next_edge_id if graph is not None else inf

    def note(self, elem, name):
        if elem._id >= (self.first_edge if isinstance(elem, Edge) else self.first_node):
            return
        key = (id(elem), name)
        if key not in self.values:
            self.values[key] = (elem, name, elem._vals.get(name, _UNSET))

    def __bool__(self):
        return bool(self.ops or self.values) or self.deleted is not None or self.bends is not None

    def size(self):
        return len(self.ops) + len(self.values) + len(self.deleted or ()) + len(self.bends or ())


class Graph:
    """The working graph, bound to ``g`` in the namespace."""

    def __init__(self):
        self.source = None        # where the graph came from (provenance.recording)
        self._nodes = {}          # name -> Node (insertion order)
        self._node_ids = {}       # id -> Node
        self._edges = {}          # id -> Edge (insertion order)
        self._n_directed = 0      # how many of them are directed (kept by addEdge, removeEdge and add)
        self._deleted = {}        # (kind, id) -> removed element, for add()
        self._next_node_id = 0
        self._next_edge_id = 0
        self.node_schema = {}
        self.edge_schema = {}
        self.listeners = []       # objects with optional on_* methods
        self.encodings = {}       # (kind, field) -> ["color", "size", "shape"]: what it drives now, latest last
        self.lazy_fields = {}     # (kind, name) -> callable(graph) -> {elem: value}
        self._version = 0         # bumped by every structural change (computed fields check it)
        self._dropped_lazy = set()   # computed fields in use when the graph was cleared
        self.states = {}          # filled in by states.install
        self.ranges = {}          # element -> [(lo, hi)], filled in by ranges.install
        self.bends = {}           # edge -> [(x, y), ...] route through these points
        self.journal = None       # Journal recording changes while a command runs (undo)
        self.range_fields = {NODE: "range", EDGE: "range"}   # text fields holding ranges
        self._clearing = False
        self.watched = frozenset()    # non-visual edge/node fields the view depends on (multiEdges order=, at=)
        self.watched_changed = False
        self._keep_names = False      # set while remove()/removeNode() run (names stay bound)
        self.reset_dirty()
        for name, t, d, vis in _NODE_BUILTINS:
            self.node_schema[name] = Field(self, name, NODE, t, d, visual=vis, builtin=True,
                                           readonly=(name == "name"),
                                           compute=(lambda n: n._name) if name == "name" else None)
        for name, fn in (("indegree", lambda n: len(n.getInEdges())),
                         ("outdegree", lambda n: len(n.getOutEdges())),
                         ("totaldegree", degree_of),
                         ("degree", degree_of)):     # the usual name for totaldegree
            self.node_schema[name] = Field(self, name, NODE, INT, 0, readonly=True,
                                           compute=fn, builtin=True)
        self.edge_schema["node1"] = Field(self, "node1", EDGE, STRING, readonly=True,
                                          compute=lambda e: e._n1, builtin=True)
        self.edge_schema["node2"] = Field(self, "node2", EDGE, STRING, readonly=True,
                                          compute=lambda e: e._n2, builtin=True)
        self.edge_schema["directed"] = Field(self, "directed", EDGE, BOOL, False, readonly=True,
                                             compute=lambda e: e._directed, builtin=True)
        # the manual's (bob->alice).source / .destination (None for undirected edges)
        self.edge_schema["source"] = Field(self, "source", EDGE, STRING, readonly=True,
                                           compute=lambda e: e._n1 if e._directed else None, builtin=True)
        self.edge_schema["destination"] = Field(self, "destination", EDGE, STRING, readonly=True,
                                                compute=lambda e: e._n2 if e._directed else None, builtin=True)
        for name, t, d, vis in _EDGE_BUILTINS:
            self.edge_schema[name] = Field(self, name, EDGE, t, d, visual=vis, builtin=True)

    # change tracking ------------------------------------------------------
    def reset_dirty(self):
        self.dirty_nodes = set()
        self.moved_nodes = set()  # nodes whose only visual change may be x/y
        self.dirty_edges = set()
        self.removed_nodes = set()
        self.removed_edges = set()
        # what the front end needs: whole records for these, or (session.flush) only the
        # fields named in *_fields for the rest of dirty_*
        self.full_nodes = set()
        self.full_edges = set()
        self.node_fields = set()
        self.edge_fields = set()

    def _mark(self, elem):
        """elem needs its whole record sent (new, or changed in a way no single field says)."""
        if isinstance(elem, Node):
            self.dirty_nodes.add(elem._id)
            self.full_nodes.add(elem._id)
        else:
            self.dirty_edges.add(elem._id)
            self.full_edges.add(elem._id)

    def _mark_field(self, elem, name):
        """elem's visual field name changed."""
        if isinstance(elem, Node):
            self.dirty_nodes.add(elem._id)
            self.node_fields.add(name)
        else:
            self.dirty_edges.add(elem._id)
            self.edge_fields.add(name)

    def set_bends(self, edge, points):
        """Route an edge through intermediate points (center coordinates)."""
        self._touch("bends")
        if points:
            self.bends[edge] = [(float(x), float(y)) for x, y in points]
        else:
            self.bends.pop(edge, None)
        self._mark(edge)

    def _carry_bends(self, node, axis, d):
        """A node moved by d along axis: move its bent edges' points along, each by a blend of
        its two ends' moves (more of the nearer end's), so routes and bundles stay attached."""
        if not d:
            return
        k = 0 if axis == "x" else 1
        for e in node._inc.values():
            pts = self.bends.get(e)
            if not pts:
                continue
            K = len(pts)
            out = []
            for i, p in enumerate(pts):
                w = (i + 1) / (K + 1)          # 0 near node1, 1 near node2
                share = (1 - w if e._n1 is node else 0) + (w if e._n2 is node else 0)
                q = list(p)
                q[k] += d * share
                out.append(tuple(q))
            self.set_bends(e, out)

    def clear_bends(self):
        for e in list(self.bends):
            self.set_bends(e, None)

    def _emit(self, event, *args):
        for listener in self.listeners:
            fn = getattr(listener, event, None)
            if fn is not None:
                fn(*args)

    # collections -----------------------------------------------------------
    @property
    def nodes(self):
        return self._live("g.nodes", self._nodes)

    @property
    def edges(self):
        return self._live("g.edges", self._edges)

    def _live(self, label, d):
        # built once per structural change: g.nodes["x"] in a loop was a copy of every node per call
        c = self.__dict__.setdefault("_live_sets", {})
        hit = c.get(label)
        if hit is None or hit[0] != self._version or len(hit[1]) != len(d):
            hit = c[label] = (self._version, _LiveSet(d.values(), label))
            object.__setattr__(hit[1], "_cache", (c, label, d))
        return hit[1]

    def _nodes_list(self):
        return list(self._nodes.values())

    def _edges_list(self):
        return list(self._edges.values())

    def getNodeByName(self, name):
        n = self._nodes.get(name)
        if n is None and isinstance(name, str):            # "Richard Alba", read in as Richard_Alba
            n = self._nodes.get(re.sub(r"\W+", "_", name).strip("_"))
        return n

    def node_by_id(self, nid):
        return self._node_ids.get(nid)

    def edge_by_id(self, eid):
        return self._edges.get(eid)

    def __repr__(self):
        return f"<graph: {len(self._nodes)} nodes, {len(self._edges)} edges>"

    # schema ---------------------------------------------------------------
    def addNodeField(self, name, ftype, default=None):
        return self._add_field(self.node_schema, NODE, name, ftype, default)

    def addEdgeField(self, name, ftype, default=None):
        return self._add_field(self.edge_schema, EDGE, name, ftype, default)

    def _add_field(self, schema, kind, name, ftype, default):
        if not str(name).isidentifier():
            raise GuessError(f"invalid field name: {name!r}")
        if name in schema:
            return schema[name]
        f = Field(self, name, kind, normalize_type(ftype), default)
        schema[name] = f
        if self.journal is not None:
            self.journal.ops.append(("field", schema, name, f))
        self._emit("on_field_added", f)
        return f

    def _rename_field(self, f, new):
        """Move a field's values to a new name (a loaded column that collides
        with a GUESS name); returns the new field."""
        schema = self.node_schema if f.kind == NODE else self.edge_schema
        nf = self._add_field(schema, f.kind, new, f.type, f.default)
        if getattr(f, "categorical", False):
            nf.categorical = True
        elems = self._nodes_list() if f.kind == NODE else self._edges_list()
        for elem in elems:
            if f.name in elem._vals:
                elem._vals[new] = elem._vals[f.name]
        del schema[f.name]
        if self.journal is not None:
            self.journal.ops.append(("unfield", schema, f.name, f))
        self._emit("on_field_removed", f)
        return nf

    def _lazy_field(self, kind, name):
        """Create computed-on-first-access fields such as betweenness/pagerank."""
        fn = self.lazy_fields.get((kind, name))
        if fn is None:
            return None
        values = fn(self)
        ftype = DOUBLE
        if isinstance(values, tuple):   # (values, type) for integer-valued statistics
            values, ftype = values
        schema = self.node_schema if kind == NODE else self.edge_schema
        f = Field(self, name, kind, ftype, 0 if ftype == INT else 0.0)
        for elem, v in values.items():
            elem._vals[name] = v
        f.lazy_at = self._version
        schema[name] = f
        self._emit("on_field_added", f)
        return f

    def _refresh_lazy(self, f):
        """Recompute a computed field for the current graph (it was computed
        before the graph changed). Values go straight in: not an undo step."""
        fn = self.lazy_fields.get((f.kind, f.name))
        f.lazy_at = self._version          # first, so reads inside fn don't recurse
        if fn is None:
            return
        values = fn(self)
        if isinstance(values, tuple):
            values = values[0]
        elems = self._nodes_list() if f.kind == NODE else self._edges_list()
        for elem in elems:
            elem._vals[f.name] = values.get(elem, f.default)

    def _adopt_computed(self):
        """Fields named like computed ones (from a file, a projection or a
        subgraph) may describe another graph: mark them stale so the first
        read recomputes them."""
        for (kind, name) in self.lazy_fields:
            schema = self.node_schema if kind == NODE else self.edge_schema
            f = schema.get(name)
            if f is not None and f.compute is None and not f.builtin:
                f.lazy_at = -1

    # mutation -------------------------------------------------------------
    def addNode(self, name, **attrs):
        name = str(name)
        if name in self._nodes:
            n = self._nodes[name]
        else:
            n = Node(self, self._next_node_id, name)
            self._next_node_id += 1
            self._nodes[name] = n
            self._node_ids[n._id] = n
            self._version += 1
            self._mark(n)
            if self.journal is not None:
                self.journal.ops.append(("add", n))
            self._emit("on_node_added", n)
        for k, v in attrs.items():
            setattr(n, k, v)
        return n

    def addEdge(self, n1, n2, directed=False, **attrs):
        n1 = self._resolve(n1)
        n2 = self._resolve(n2)
        e = Edge(self, self._next_edge_id, n1, n2, directed)
        self._next_edge_id += 1
        self._edges[e._id] = e
        self._n_directed += e._directed
        n1._inc[e._id] = e
        n2._inc[e._id] = e
        self._version += 1
        self._mark(e)
        if self.journal is not None:
            self.journal.ops.append(("add", e))
        for k, v in attrs.items():
            setattr(e, k, v)
        return e

    def addDirectedEdge(self, n1, n2, **attrs):
        return self.addEdge(n1, n2, True, **attrs)

    def addUndirectedEdge(self, n1, n2, **attrs):
        return self.addEdge(n1, n2, False, **attrs)

    def removeEdge(self, e):
        if self._edges.pop(e._id, None) is None:
            return False
        self._n_directed -= e._directed
        e._n1._inc.pop(e._id, None)
        e._n2._inc.pop(e._id, None)
        self._version += 1
        self.dirty_edges.discard(e._id)
        self.removed_edges.add(e._id)
        if self.journal is not None:
            self.journal.ops.append(("rem", e))
        return True

    def renameNode(self, n, new):
        """Give node n another name, keeping its place in the node order (undoable)."""
        n, new = self._resolve(n), str(new)
        old = n._name
        if new == old:
            return n
        if not new:
            raise GuessError("a node's name can't be empty")
        if new in self._nodes:
            raise GuessError(f"there is already a node named {new}")
        self._nodes = {(new if k == old else k): v for k, v in self._nodes.items()}
        object.__setattr__(n, "_name", new)   # Node.__setattr__ is for fields
        self._version += 1
        self._mark(n)
        if self.journal is not None:
            self.journal.ops.append(("rename", n, old))
        self._emit("on_node_renamed", n, old)
        return n

    def tidy_names(self, field=None):
        """After a file is read: name the nodes by `field` (a file column) if given, and make every
        name usable as a console variable (Richard Alba -> Richard_Alba; Jean-Paul -> Jean_Paul).
        Labels keep the text; repeats get _2, _3. Returns how many names changed."""
        nodes = self._nodes_list()
        if field is not None:
            f = self.node_schema.get(str(field)) or self.node_schema.get(f"{field}_")   # name -> name_
            if f is None:
                raise GuessError(f"id={field!r}: no node field {field!r} (fields: "
                                 + ", ".join(k for k, v in self.node_schema.items() if not v.builtin) + ")")
            want = [f.get(n) for n in nodes]
            if any(v in (None, "") for v in want):
                raise GuessError(f"id={field!r}: some nodes have no {f.name}")
            want = [str(int(v)) if isinstance(v, float) and v.is_integer() else str(v) for v in want]
        else:
            want = [n._name for n in nodes]
        new = [re.sub(r"\W+", "_", w).strip("_") or w for w in want]
        if new == [n._name for n in nodes]:
            return 0
        taken, out = set(), []
        for nm in new:
            k, nm2 = 1, nm
            while nm2 in taken:
                k += 1
                nm2 = f"{nm}_{k}"
            taken.add(nm2)
            out.append(nm2)
        renamed = []
        for n, text, nm in zip(nodes, want, out):
            old = n._name
            if nm == old:
                continue
            if n.label in (None, "", old):
                n.label = text
            object.__setattr__(n, "_name", nm)   # Node.__setattr__ is for fields
            if self.journal is not None:
                self.journal.ops.append(("rename", n, old))
            renamed.append((n, old))
        self._nodes = {n._name: n for n in nodes}   # once: renameNode would rebuild it per node
        self._version += 1
        for n, old in renamed:
            self._mark(n)
            self._emit("on_node_renamed", n, old)
        return len(renamed)

    def removeNode(self, n):
        n = self._resolve(n)
        for e in list(n._inc.values()):
            self.removeEdge(e)
        del self._nodes[n._name]
        self._version += 1
        del self._node_ids[n._id]
        self.dirty_nodes.discard(n._id)
        self.removed_nodes.add(n._id)
        if self.journal is not None:
            self.journal.ops.append(("rem", n))
        self._emit("on_node_removed", n)
        return True

    def remove(self, seq, keep=True):
        """Remove nodes and/or edges (nodes take their edges with them).

        Removed elements are kept in ``g.deleted`` and can be restored with
        ``add``; pass keep=False (``removeComplete``) to discard them.
        """
        items = list(elements_of(seq))
        removed = GSet(annotation="removed")
        for x in items:
            if isinstance(x, Edge) and x._id in self._edges:
                self.removeEdge(x)
                removed.append(x)
        for x in items:
            if isinstance(x, Node) and self._nodes.get(x._name) is x:
                removed.extend(x._inc.values())
                self.removeNode(x)
                removed.append(x)
        if keep and removed:
            self._touch("deleted")
            for x in removed:
                self._deleted[(type(x).__name__, x._id)] = x
        return removed

    @property
    def deleted(self):
        return GSet(self._deleted.values(), "deleted")

    def add(self, seq):
        """Restore previously removed nodes/edges (see ``remove``)."""
        items = list(elements_of(seq))
        restored = GSet(annotation="restored")
        self._touch("deleted")
        j = self.journal
        # both dicts are kept in id order, so the last id is the largest: elements put back after it
        # need no re-sort (redo re-adds a load one element at a time: sorting each time was quadratic)
        last_n = next(reversed(self._nodes.values()))._id if self._nodes else -1
        last_e = next(reversed(self._edges)) if self._edges else -1
        unsorted = False
        for x in items:
            if isinstance(x, Node) and x._name not in self._nodes and x._g is self:
                unsorted |= x._id < last_n
                last_n = max(last_n, x._id)
                self._nodes[x._name] = x
                self._node_ids[x._id] = x
                self._version += 1
                object.__setattr__(x, "_inc", {})
                self.removed_nodes.discard(x._id)
                self._mark(x)
                self._deleted.pop(("Node", x._id), None)
                if j is not None:
                    j.ops.append(("add", x))
                self._emit("on_node_added", x)
                restored.append(x)
        for x in items:
            if (isinstance(x, Edge) and x._id not in self._edges and x._g is self
                    and self._nodes.get(x._n1._name) is x._n1 and self._nodes.get(x._n2._name) is x._n2):
                unsorted |= x._id < last_e
                last_e = max(last_e, x._id)
                self._edges[x._id] = x
                self._n_directed += x._directed
                x._n1._inc[x._id] = x
                x._n2._inc[x._id] = x
                self._version += 1
                self.removed_edges.discard(x._id)
                self._mark(x)
                self._deleted.pop(("Edge", x._id), None)
                if j is not None:
                    j.ops.append(("add", x))
                restored.append(x)
        # restored elements went in at the end: put them back where they were (ids grow in creation order)
        if unsorted:
            self._nodes = dict(sorted(self._nodes.items(), key=lambda kv: kv[1]._id))
            self._edges = dict(sorted(self._edges.items()))
        return restored

    def clear(self):
        """Empty the graph for a new one: every node and edge, and every field
        that isn't built in, so nothing of the old graph lingers. Computed
        fields that were in use (pagerank, ...) are computed again for the new
        graph once it is loaded (Session.scene). Undo restores all of it."""
        self._clears = getattr(self, "_clears", 0) + 1   # readers tell a new graph from one they added to
        self._clearing = True
        self.encodings.clear()
        try:
            for n in list(self._nodes.values()):
                self.removeNode(n)
        finally:
            self._clearing = False
        for schema in (self.node_schema, self.edge_schema):
            for name, f in reversed(list(schema.items())):     # so undo re-adds them in order
                if f.builtin:
                    continue
                del schema[name]
                if (f.kind, name) in self.lazy_fields:
                    self._dropped_lazy.add((f.kind, name))   # recomputed for the new graph
                if self.journal is not None:
                    self.journal.ops.append(("unfield", schema, name, f))
                self._emit("on_field_removed", f)
        self._touch("deleted")
        self._touch("bends")
        self._deleted.clear()
        self.bends.clear()
        self._emit("on_graph_cleared")

    def _visibility_cascade(self, elem, visible):
        """The visibility rules of the manual (§5), one step deep:
        hiding a node hides its edges; showing a node shows its edges to other
        visible nodes; showing an edge shows its endpoints."""
        def put(x, value):
            if bool(x._vals.get("visible", True)) == value:
                return
            if self.journal is not None:
                self.journal.note(x, "visible")
            x._vals["visible"] = value
            self._mark(x)
        if isinstance(elem, Node):
            for e in elem._inc.values():
                other = e.opposite(elem)
                if not visible:
                    put(e, False)
                elif other is elem or other._vals.get("visible", True):
                    put(e, True)
        elif visible:
            put(elem._n1, True)
            put(elem._n2, True)

    def __getattr__(self, name):
        # g.gemLayout(), g.colorize(…): every command is also a Graph method (compat.py)
        if not name.startswith("_"):
            look = self.__dict__.get("command_lookup")
            fn = look(name) if look else None
            if fn is not None:
                return fn
        raise AttributeError(f"'Graph' object has no attribute {name!r}")

    # undo ------------------------------------------------------------------
    def _touch(self, what):
        """Remember g._deleted / g.bends as they were before this command changed them."""
        j = self.journal
        if j is not None and getattr(j, what) is None:
            setattr(j, what, dict(self._deleted if what == "deleted" else self.bends))

    def _alive(self, x):
        if isinstance(x, Node):
            return self._nodes.get(x._name) is x
        return self._edges.get(x._id) is x

    def revert(self, j):
        """Undo the changes recorded in journal j; returns the journal of the
        reversal (reverting that one redoes)."""
        outer = self.journal
        inv = self.journal = Journal()
        try:
            for op in reversed(j.ops):
                kind, x = op[0], op[1]
                if kind == "add":
                    if self._alive(x):
                        (self.removeNode if isinstance(x, Node) else self.removeEdge)(x)
                elif kind == "rem":
                    if not self._alive(x):
                        self.add([x])
                elif kind == "rename":
                    if self._alive(x):
                        self.renameNode(x, op[2])     # journals the way back into inv
                elif kind == "field":
                    _k, schema, name, f = op
                    if schema.get(name) is f:
                        del schema[name]
                        inv.ops.append(("unfield", schema, name, f))
                        self._emit("on_field_removed", f)
                elif kind == "unfield":
                    _k, schema, name, f = op
                    if name not in schema:
                        schema[name] = f
                        inv.ops.append(("field", schema, name, f))
                        self._emit("on_field_added", f)
            for elem, name, old in j.values.values():
                inv.note(elem, name)
                if old is _UNSET:
                    elem._vals.pop(name, None)
                else:
                    elem._vals[name] = old
                if self._alive(elem):
                    if name in ("x", "y") and isinstance(elem, Node):
                        self.moved_nodes.add(elem._id)
                    else:
                        self._mark(elem)
            if j.deleted is not None:
                self._touch("deleted")
                self._deleted.clear()
                self._deleted.update(j.deleted)
            if j.bends is not None:
                self._touch("bends")
                for e in set(self.bends) | set(j.bends):
                    if self._alive(e):
                        self._mark(e)
                self.bends.clear()
                self.bends.update(j.bends)
        finally:
            self.journal = outer
        return inv

    def _resolve(self, n):
        if isinstance(n, Node):
            if self._nodes.get(n._name) is not n:
                raise GuessError(f"node {n._name} is not in the graph")
            return n
        node = self.getNodeByName(str(n))
        if node is None:
            raise GuessError(f"no such node: {n!r}")
        return node

    # edge selection (Gython ->, <-, <->, ?) ---------------------------------
    def select_edges(self, op, a, b):
        left = [x for x in elements_of(a) if isinstance(x, Node)]
        right = [x for x in elements_of(b) if isinstance(x, Node)]
        right_ids = {id(x) for x in right}
        out = GSet(annotation=f"{_side(a)} {_OPSYM[op]} {_side(b)}")
        seen = set()
        for n in left:
            for e in n._inc.values():
                if e._id in seen:
                    continue
                if op == "dir":
                    ok = e._directed and e._n1 is n and id(e._n2) in right_ids
                elif op == "rdir":
                    ok = e._directed and e._n2 is n and id(e._n1) in right_ids
                elif op == "bi":
                    ok = (not e._directed) and id(e.opposite(n)) in right_ids
                else:  # any
                    ok = id(e.opposite(n)) in right_ids
                if ok:
                    seen.add(e._id)
                    out.append(e)
        if isinstance(a, Node) and isinstance(b, Node) and len(out) == 1:
            return out[0]
        return out


_OPSYM = {"dir": "->", "rdir": "<-", "bi": "<->", "any": "?"}


def _side(x):
    if isinstance(x, GSet) and x.annotation:
        return f"({x.annotation})"
    if isinstance(x, (Node, Edge)):
        return repr(x)
    return "(...)"


# --------------------------------------------------------------------------
# Grouping / sorting
# --------------------------------------------------------------------------

def check_order(field, spec):
    """An order for field's values, checked: None, "value", "text", "rank" or a list of its values."""
    if spec is None or spec == "count":
        return None
    if spec in ("value", "text", "rank"):    # "rank": sorted, as "value"; a palette's colors from its first (pajek too)
        return spec
    if isinstance(spec, (list, tuple)) and not isinstance(spec, str):
        have = {field.get(e) for e in field.elements()}
        unknown = [v for v in spec if v not in have]
        if unknown:
            raise GuessError(f"{field.name} has no value {unknown[0]!r} (an order lists values of the field)")
        return list(spec)
    raise GuessError(f'{field.name}.order is "count", "value", "text", "rank", a list of values or None')


def order_key(field, spec="field"):
    """Sort key for a field's values in an order (by default the field's own,
    else natural order: dept2 before dept10). A list puts its values first."""
    spec = getattr(field, "order", None) if spec == "field" else spec
    if spec == "text":
        return lambda v: (1, "" if v is None else str(v))
    order = {v: i for i, v in enumerate(spec)} if isinstance(spec, list) else {}
    return lambda v: (0, order[v]) if v in order else (1, natural_key(v))


def ordered_groups(field, order=None):
    """field's groups of equal value in an order (None: the field's own): the
    largest first for "count" (or a field with no order), else by order_key."""
    spec = getattr(field, "order", None) if order is None else check_order(field, order)
    groups = group_by(field.elements(), field)
    if spec is None:
        return sorted(groups, key=len, reverse=True)
    key = order_key(field, spec)
    return sorted(groups, key=lambda grp: key(field.get(grp[0])))


def natural_key(v):
    """Sort key with text in natural order (dept2 before dept10); otherwise as _sort_key."""
    if isinstance(v, str):
        import re
        return (2, "", tuple((0, int(p), "") if p.isdigit() else (1, 0, p.lower()) for p in re.split(r"(\d+)", v) if p))
    return _sort_key(v)


def _sort_key(v):
    # None sorts first; mixed types sort by type name then value
    if v is None:
        return (0, "", 0)
    if isinstance(v, (int, float)):
        return (1, "", v)
    return (2, type(v).__name__, str(v))


def sort_by(seq, field, descending=False):
    items = list(elements_of(seq))
    name = field.name if isinstance(field, Field) else str(field)
    items.sort(key=lambda e: _sort_key(getattr(e, name)), reverse=descending)
    return GSet(items, f"sorted by {name}")


def group_by(seq, field, sort=False):
    name = field.name if isinstance(field, Field) else str(field)
    groups, rep = {}, {}
    for e in elements_of(seq):
        v = getattr(e, name)
        k = value_key(name, v)
        try:
            v = rep.setdefault(k, v)        # colors: one group for red, "#ff0000", "#FF0000"
        except TypeError:
            pass
        groups.setdefault(v, []).append(e)
    keys = list(groups)
    if sort:
        keys.sort(key=_sort_key)
    return GSet((GSet(groups[k], f"{name} == {k!r}") for k in keys), f"grouped by {name}")


def scatter_position(name, size=500.0):
    """A starting position for a node that has none: spread over a size x size
    square, but fixed by the node's name (not random), so the same graph always
    starts, and so lays out, the same way, in the browser and natively alike."""
    import zlib
    h = zlib.crc32(str(name).encode("utf-8"))
    h2 = zlib.crc32(str(name).encode("utf-8") + b"#")
    return (h % 100003) / 100003 * size, (h2 % 100003) / 100003 * size


def unplaced(graph):
    """True when every node is still at its scatter_position: the graph came
    without coordinates and nothing has laid it out yet."""
    nodes = graph._nodes_list()
    return bool(nodes) and all((n.x, n.y) == scatter_position(n._name) for n in nodes)
