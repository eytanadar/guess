"""``field >> channel``: show a field on a visual channel.

    dept >> color                          colors, as colorize(dept)
    betweenness >> size(5, 40)             node sizes (edge widths for an edge field), as resize
    degree >> color(white, red)            in proportion to the values, as colorBy(degree, white, red)
    dept >> shape                          node shapes, as shapeBy(dept)
    pagerank >> labelsize(0.8, 2)          label sizes, as labelSizeBy
    freq >> width(legend=true)             edge widths, with a legend
    dept >> color({"dept1": red, "dept2": blue})   chosen settings for chosen values

The channels are the graph's own visual fields (color, width, style, labelsize)
plus ``size`` and ``shape``; ``Node.size`` or ``Edge.color`` say which kind of
element. Every channel takes the same options: the range as two values
(or start=, end=, and middle= for colors), palette=, transform=, order= (shapes),
legend=true and title=, and bins= (with binning=) to show the value in bins:
degree >> color(bins=5, binning="jenks") is degree.bin(5, "jenks") >> color.
The result remembers what it did and has .legend().
Steps chain: each passes its input on (louvainClusters() >> table >> color
shows the table, then colors by the clusters' field; dept >> color >> shape;
betweenness >> size >> legend). A clustering result stands for the field that
stores it.
The compiler turns ``x >> ch(…)`` into ``__gpipe__(x, __gchan__(ch, …))``, so the
fields themselves never become callable.
"""
from .model import DOUBLE, EDGE, INT, NODE, Field, GSet, GuessError

# a visual field's name -> the channel it is (node width and height: use size)
FIELD_CHANNELS = {"color": "color", "width": "size", "style": "shape", "labelsize": "labelsize"}
NAMES = {"color": "color", "colour": "color", "size": "size", "shape": "shape", "style": "shape", "labelsize": "labelsize"}
COMMANDS = {"color": "colorize", "size": "resize", "shape": "shapeBy", "labelsize": "labelSizeBy"}
OPTIONS = {"color": ("start", "middle", "end", "palette", "transform", "midpoint"),
           "size": ("start", "end", "transform"),
           "labelsize": ("start", "end", "transform"),
           "shape": ("levels", "transform", "order")}


class Channel:
    """A visual channel, as the target of ``field >> channel``; calling it sets
    options: size(5, 40, transform="sqrt", legend=true)."""

    def __init__(self, name, kind=None, args=(), opts=None, said=None):
        self.name = NAMES[name]
        self.kind = kind            # NODE / EDGE when said (Node.size, Edge.width), else the field's
        self.args = tuple(args)
        self.opts = dict(opts or {})
        self.said = said or name    # as written (width, style), for messages

    def __call__(self, *args, **opts):
        return Channel(self.name, self.kind, args, opts, self.said)

    def __repr__(self):
        return f"<channel {self.name}: field >> {self.name}>"


class Mapping:
    """What ``field >> channel`` did; .legend() explains it."""

    def __init__(self, session, field, enc, legend=None):
        self._session, self.field, self.channel, self._legend = session, field, enc, legend

    def legend(self, title=None):
        """A legend for this channel (legendFor(field, encoding=…))."""
        enc = "size" if self.channel == "size" else self.channel
        if enc not in ("color", "size", "shape"):
            raise GuessError(f"there's no legend for {self.channel}")
        self._legend = self._session.ns["legendFor"](self.field, title, encoding=enc)
        return self._legend

    def __repr__(self):
        shown = "width" if self.channel == "size" and self.field.kind == EDGE else self.channel
        return f"<{self.field.name} → {shown}{' (with a legend)' if self._legend else ''}>"


def as_channel(b):
    """The channel b stands for after >>, or None."""
    if isinstance(b, Channel):
        return b
    if isinstance(b, Field) and b.visual:
        enc = FIELD_CHANNELS.get(b.name)
        if enc is None:
            return _NotChannel(b)
        # bare width is the node field, but freq >> width means edge widths: the data's kind decides
        return Channel(enc, EDGE if b.kind == EDGE else None, said=b.name)
    return None


class _NotChannel(Channel):
    """A visual field that isn't a channel (x, label, node width): an error when piped into."""

    def __init__(self, field):
        self.field = field
        self.name = self.said = field.name

    def __call__(self, *args, **opts):
        return self


def gchan(f, *args, **opts):
    """``x >> f(…)``: a channel with options when f is one, else the call as usual."""
    ch = as_channel(f)
    if ch is None:
        return f(*args, **opts)
    return ch(*args, **opts)


def pipe(session, a, ch):
    """``a >> ch``: style a's elements by field a on channel ch."""
    if isinstance(ch, _NotChannel):
        hint = "use size for node sizes" if ch.name == "height" else "the channels are color, size, shape and labelsize"
        raise GuessError(f"{ch.name} isn't a channel to show a field on: {hint}")
    if _is_groups(a):
        if ch.name in ("size", "labelsize"):
            raise GuessError(f"groups have no order to size by: >> color or >> shape")
        a = groups_field(session, a)
    if isinstance(a, (GSet, list, tuple, set, frozenset, bool)) or a is None:
        raise GuessError(f"{ch.name} shows a field, as in betweenness >> {ch.name}; to color a set, "
                         f"set its field: (dept == 'dept1').color = red")
    from .model import as_field
    f = as_field(session.graph, a, f">> {ch.name}")
    if ch.kind is not None and ch.kind != f.kind:
        want = "an edge" if ch.kind == EDGE else "a node"
        raise GuessError(f"{'Edge' if ch.kind == EDGE else 'Node'}.{ch.said} needs {want} field; {f.name} is a {f.kind} field")
    if ch.said in ("width", "height") and f.kind == NODE:
        raise GuessError(f"{f.name} >> {ch.said}: node sizes are {f.name} >> size (width is for edges: freq >> width)")
    if ch.name == "shape" and f.kind == EDGE:
        raise GuessError("edges have no shapes (shape is for node fields)")
    opts = dict(ch.opts)
    if "bins" in opts:      # degree >> color(bins=5, binning="jenks") is degree.bin(5, "jenks") >> color
        f = f.bin(opts.pop("bins"), opts.pop("binning", "quantile"))
    elif "binning" in opts:
        raise GuessError(f"binning= goes with bins=: {f.name} >> {ch.name}(bins=5, binning={opts['binning']!r})")
    legend, title = opts.pop("legend", False), opts.pop("title", None)
    bad = [k for k in opts if k not in OPTIONS[ch.name]]
    if bad:
        raise GuessError(f"{ch.name} takes {', '.join(OPTIONS[ch.name])}, legend= and title=, not {', '.join(bad)}")
    args = list(ch.args)
    if args and isinstance(args[0], dict):
        if len(args) > 1 or opts:
            raise GuessError(f"{ch.name}({{value: setting, ...}}) takes no other values or options, only legend= and title=")
        m = _by_map(session, f, ch.name, args[0])
        if legend:
            m.legend(title)
        return m
    if ch.name == "color":
        named = {k: opts.pop(k) for k in ("start", "middle", "end") if k in opts}
        if named and args:
            raise GuessError("give the colors either in order or as start=, middle=, end=, not both")
        cols = args or [named[k] for k in ("start", "middle", "end") if k in named]
        if len(cols) not in (0, 2, 3):
            raise GuessError("color takes two colors (start, end) or three (start, middle, end)")
        from . import scales
        pal = opts.get("palette")
        numeric = f.type in (INT, DOUBLE) or all(
            isinstance(v, (int, float)) and not isinstance(v, bool) for v in (f.get(x) for x in f.elements()) if v is not None)
        categorical = pal == "distinct" or (pal is not None and scales.get(pal).categorical)
        if numeric and (cols or (pal is not None and not categorical) or "midpoint" in opts):
            # numbers with a range or a scale: colors in proportion to the values (colorBy)
            start, end = (cols[0], cols[-1]) if cols else (None, None)
            middle = cols[1] if len(cols) == 3 else None
            session.ns["colorBy"](f, start, end, middle, **opts)
        else:
            if "midpoint" in opts:
                raise GuessError("midpoint= is for numbers")
            session.ns["colorize"](f, *cols, **opts)
        m = Mapping(session, f, "color")
        if legend:
            m.legend(title)
        return m
    elif ch.name in ("size", "labelsize"):
        if len(args) > 2:
            raise GuessError(f"{ch.name} takes the smallest and largest sizes: {ch.name}(5, 40)")
        args += [None] * (2 - len(args))
        lo, hi = opts.pop("start", args[0]), opts.pop("end", args[1])
        args = []
        opts.update({k: v for k, v in (("smallest", lo), ("largest", hi)) if v is not None})
    session.ns[COMMANDS[ch.name]](f, *args, **opts)
    m = Mapping(session, f, ch.name)
    if legend:
        m.legend(title)
    return m


def _by_map(session, f, channel, mapping):
    """``dept >> color({"dept1": red, "dept2": blue})``: the setting for each listed
    value (keys match the values, or their text: {1: ...} and {"1": ...} both
    find 1); elements whose value isn't listed keep what they have."""
    from .model import encoded
    attr = {"color": "color", "shape": "style", "labelsize": "labelsize"}.get(channel) or \
        ("width" if f.kind == EDGE else "size")
    as_text = {str(k): v for k, v in mapping.items()}
    missing = set()
    for el in f.elements():
        val = f.get(el)
        if val in mapping:
            setattr(el, attr, mapping[val])
        elif str(val) in as_text:
            setattr(el, attr, as_text[str(val)])
        else:
            missing.add(val)
    encoded(f, channel)
    if missing:
        shown = ", ".join(repr(v) for v in sorted(missing, key=str)[:5]) + (", …" if len(missing) > 5 else "")
        print(f"warning: {len(missing)} value{'s' if len(missing) != 1 else ''} of {f.name} not in the mapping, "
              f"left unchanged: {shown}")
    return Mapping(session, f, channel)


def _is_groups(a):
    """A clustering result: a set of sets of nodes (louvainClusters())."""
    return isinstance(a, GSet) and len(a) > 0 and all(isinstance(x, GSet) for x in a)


def groups_field(session, groups):
    """The node field that stores these groups (louvainClusters() wrote
    louvain_class): one value per group, a different one for each. The newest
    such field wins; computed and visual fields are never searched."""
    where = {}
    for i, grp in enumerate(groups):
        for n in grp:
            if where.setdefault(n, i) != i:
                raise GuessError("these groups overlap (a node is in more than one): "
                                 "showOverlaps(groups) draws each node as a pie of its groups")
    for f in reversed(list(session.graph.node_schema.values())):
        if f.visual or f.builtin or f.compute is not None or f.name.startswith("_"):
            continue
        seen = set()
        for grp in groups:
            vals = {f.get(n) for n in grp}
            if len(vals) != 1 or next(iter(vals)) in seen:
                break
            seen |= vals
        else:
            return f
    raise GuessError("no field holds these groups: store them first, e.g. "
                     "g.nodes.group = -1, then (members).group = 0, … and pipe the field")


class LegendTarget:
    """``>> legend``: a legend for what came before (betweenness >> size >> legend)."""

    def __init__(self, title=None):
        self.title = title

    def __call__(self, title=None):
        if isinstance(title, Field):
            raise GuessError(f"legendFor({title.name}) or {title.name} >> legend makes a legend for a field")
        return LegendTarget(title)

    def __repr__(self):
        return "<legend: dept >> color >> legend>"


def to_legend(session, a, t):
    if isinstance(a, Mapping):
        a.legend(t.title)
        return a
    if _is_groups(a):
        a = groups_field(session, a)
    from .model import as_field
    return session.ns["legendFor"](as_field(session.graph, a, ">> legend"), t.title)


def install(session):
    session.ns["legend"] = LegendTarget()
    session.ns["size"] = Channel("size")
    session.ns["shape"] = Channel("shape")
    session.ns["__gchan__"] = gchan
