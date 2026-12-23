"""How a collapsed group's node is drawn: its representation.

    collapseBy(louvain_class, show="pie", by=dept)   each community a pie of its members' depts
    showGroupsAs("thumbnail")                         every collapsed group a small drawing of itself
    showGroupsAs("hull")                              every collapsed group the shape around its members
    showGroupsAs("hull", shape="ellipse")             ... or a box, roundbox, ellipse or blob around them
    showGroupsAs("node")                              back to plain group nodes
    groupRepresentations()                            the representations there are

A representation is a function, registered by name, that gets one collapsed
group and returns marks: wedges, rectangles, lines and dots placed in the
node's box (x and y from 0 at the left/top to 1 at the right/bottom; sizes
as a fraction of the box's smaller side). The display and the SVG export draw
marks the same way, so a new representation is just that function. A bar
chart of the members' values of a field, say:

    def bars(group, by):
        counts = group.count(by).most_common(6)
        top = max(n for _v, n in counts)
        w = 0.8 / len(counts)
        return [Glyph.rect(0.1 + i * w, 0.9 - 0.8 * n / top, w * 0.85, 0.8 * n / top, "steelblue")
                for i, (_v, n) in enumerate(counts)]

    groupRepresentation("bars", bars, fill=False)
    showGroupsAs("bars", by=dept)

Optional hooks: prepare(groups, **options) runs once, before drawing, and
returns the options every group is drawn with (pie uses it to give each
value one color across all groups); legend(**options) returns the legend's
[(label, color), ...]; size(members) the node's side for that many members;
fill=False draws on the canvas color instead of the group's color; shape= a
node style (2 is a circle).

The choice is kept in the group node's `groupshow` field, so undo, redo and
saved sessions keep it. Matrices (matrixGroup, nodeTrix) are drawn their own
way: their links attach to members' rows and columns.
"""
import json
import math
from collections import Counter

from . import colors
from .model import Field, GuessError, GSet, Node, STRING

FIELD = "groupshow"
MAX_SLICES = 12


class Glyph:
    """Marks for group representations, placed in the node's box: x and y run
    from 0 to 1 (left to right, top to bottom); radii and widths are a
    fraction of the box's smaller side."""

    @staticmethod
    def wedge(start, end, color, inner=0.0):
        """A slice of the circle that fills the box, from `start` to `end`
        turns (0 is 12 o'clock, going clockwise; 1 is a full turn). inner=0.5
        cuts out the middle (a ring)."""
        return ["w", float(start), float(end), _rgb(color), float(inner)]

    @staticmethod
    def rect(x, y, w, h, color):
        """A rectangle from (x, y), w wide and h high."""
        return ["r", float(x), float(y), float(w), float(h), _rgb(color)]

    @staticmethod
    def line(x1, y1, x2, y2, color, width=0.02):
        """A line from (x1, y1) to (x2, y2)."""
        return ["l", float(x1), float(y1), float(x2), float(y2), _rgb(color), float(width)]

    @staticmethod
    def dot(x, y, r, color):
        """A dot centered at (x, y) with radius r."""
        return ["c", float(x), float(y), float(r), _rgb(color)]

    @staticmethod
    def polygon(points, color, alpha=1.0):
        """A filled polygon through [(x, y), ...], outlined in the same color; alpha: the fill's opacity."""
        return ["p", [round(float(v), 4) for p in points for v in p], _rgb(color), float(alpha)]


def _rgb(color):
    return colors.to_rgba_int(color)[0]


class Group:
    """What a representation gets: one collapsed group."""

    def __init__(self, session, node, info):
        self.session, self.node = session, node
        self.members = list(info["members"])
        inside = set(self.members)
        self.edges = [e for e in info["edges"] if e._n1 in inside and e._n2 in inside]

    def values(self, field):
        """The members' values of a node field (a field or its name)."""
        f = self.session.graph.node_schema.get(field.name if isinstance(field, Field) else str(field))
        if f is None:
            raise GuessError(f"no node field {field!r}")
        return [f.get(n) for n in self.members]

    def count(self, field):
        """How many members have each value of a field (a Counter)."""
        return Counter(self.values(field))


class Rep:
    def __init__(self, name, draw, prepare=None, legend=None, size=None, fill=True, shape=None, doc="", box=False):
        self.name, self.draw, self.prepare, self.legend = name, draw, prepare, legend
        self.size, self.fill, self.shape, self.doc = size, fill, shape, doc
        self.box = box          # the node is the box around the members, drawn only by its marks (hull)


REPS = {}


def default_size(members):
    """A group node's side: its area grows with the number of members."""
    return 12 + 6 * math.sqrt(members)


def representation(name, prepare=None, legend=None, size=None, fill=True, shape=None, box=False):
    """Decorator: register a representation (see the module help)."""
    def deco(fn):
        REPS[name] = Rep(name, fn, prepare, legend, size, fill, shape, (fn.__doc__ or "").strip(), box)
        return fn
    return deco


def spec_of(node):
    raw = node._vals.get(FIELD)
    if not raw:
        return None
    try:
        return json.loads(raw)
    except ValueError:
        return None


def glyph(session, node):
    """The marks a collapsed group's node is drawn with, or None (drawn as usual)."""
    info = getattr(session, "groups", {}).get(node._id)
    spec = spec_of(node) if info and not info.get("matrix") else None
    rep = getattr(session, "group_reps", REPS).get(spec.get("kind")) if spec else None
    if rep is None:
        return None
    opts = {k: v for k, v in spec.items() if k != "kind"}
    try:
        marks = list(rep.draw(Group(session, node, info), **opts))
    except Exception:   # noqa: BLE001 - checked when it was chosen; drawing must never fail
        return None
    out = {"m": marks}
    if rep.box:
        out["b"] = 1           # marks only: no node shape, no outline
    if not rep.fill:
        out["f"] = 0
    if rep.shape is not None:
        out["s"] = rep.shape
    return out


def _jsonable(v):
    if isinstance(v, Field):
        return v.name
    if isinstance(v, (list, tuple)):
        return [_jsonable(x) for x in v]
    if isinstance(v, dict):
        return {str(k): _jsonable(x) for k, x in v.items()}
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    return str(v)


# ---- built in ----------------------------------------------------------------------

def _pie_prepare(groups, by=None, palette=None):
    """One color per value of `by`, the same in every group (the most common values; the rest are "other")."""
    if by is None:
        raise GuessError('a pie needs a field to count, e.g. showGroupsAs("pie", by=dept)')
    seen = Counter()
    for grp in groups:
        seen.update(grp.values(by))
    order = [v for v, _n in seen.most_common()]
    keep = order[:MAX_SLICES - 1] if len(order) > MAX_SLICES else order
    if palette:
        from . import scales
        cols = scales.get(palette).colors(max(len(keep), 2)) if isinstance(palette, str) else list(palette)
        cols = (cols * (len(keep) // max(len(cols), 1) + 1))[:len(keep)]
    else:
        cols = colors.distinctColors(len(keep))
    pairs = [[_jsonable(v), c] for v, c in zip(keep, cols)]
    if len(order) > len(keep):
        pairs.append([None, "200,200,200"])          # other
    return {"by": by.name if isinstance(by, Field) else str(by), "slices": pairs}


@representation("pie", prepare=_pie_prepare, shape=2,
                legend=lambda by, slices: [("other" if v is None else str(v), c) for v, c in slices])
def _pie(group, by, slices):
    """pie, by=field: a pie of the members' values of a field (palette= sets the colors)."""
    named = [v for v, _c in slices if v is not None]
    counts = Counter()
    for v in group.values(by):
        v = _jsonable(v)
        counts[v if v in named else None] += 1
    total = sum(counts.values()) or 1
    marks, at = [], 0.0
    for v, c in slices:
        n = counts.get(v, 0)
        if n:
            marks.append(Glyph.wedge(at, at + n / total, c))
            at += n / total
    return marks


@representation("thumbnail", fill=False, size=lambda m: 30 + 10 * math.sqrt(m))
def _thumbnail(group):
    """thumbnail: a small drawing of the members and their links, as they were laid out."""
    def num(v):
        try:
            f = float(v)
            return f if math.isfinite(f) else 0.0
        except (TypeError, ValueError):
            return 0.0
    pts = {n: (num(n.x) + num(n.width) / 2, num(n.y) + num(n.height) / 2) for n in group.members}
    xs, ys = [p[0] for p in pts.values()], [p[1] for p in pts.values()]
    span = max(max(xs) - min(xs), max(ys) - min(ys)) or 1.0
    ox = min(xs) - (span - (max(xs) - min(xs))) / 2
    oy = min(ys) - (span - (max(ys) - min(ys))) / 2
    pos = {n: (0.12 + 0.76 * (x - ox) / span, 0.12 + 0.76 * (y - oy) / span) for n, (x, y) in pts.items()}
    r = min(0.06, max(0.012, 0.25 / math.sqrt(len(pos))))
    marks = [Glyph.line(*pos[e._n1], *pos[e._n2], "150,150,150", r / 3) for e in group.edges if e._n1 is not e._n2]
    marks += [Glyph.dot(x, y, r, n.color) for n, (x, y) in pos.items()]
    return marks


HULL_PAD = 6.0


def members_box(members):
    """The box around the members' nodes, HULL_PAD wider each side: (x0, y0, x1, y1)."""
    x0 = min(_num(n.x) for n in members) - HULL_PAD
    y0 = min(_num(n.y) for n in members) - HULL_PAD
    x1 = max(_num(n.x) + _num(n.width) for n in members) + HULL_PAD
    y1 = max(_num(n.y) + _num(n.height) for n in members) + HULL_PAD
    return x0, y0, x1, y1


def anchor(session, node, info):
    """Where a group node's centre was when it was made: the members' centre, or for a
    representation drawn as the box around them (hull), that box's centre."""
    spec = spec_of(node)
    rep = getattr(session, "group_reps", REPS).get(spec.get("kind")) if spec else None
    if rep is not None and rep.box:
        x0, y0, x1, y1 = outline_box(info["members"], spec.get("shape", "hull"))
        return (x0 + x1) / 2, (y0 + y1) / 2
    return info["centre"]


def _convex(points):
    """Convex hull, counterclockwise (Andrew's monotone chain)."""
    pts = sorted(set(points))
    if len(pts) < 3:
        return pts
    def half(seq):
        out = []
        for p in seq:
            while len(out) >= 2 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]
    return half(pts) + half(reversed(pts))


def _outline(corners, shape):
    """The shape around these points (world units), as encircle draws it (unturned): hull, box,
    roundbox or ellipse; a blob is drawn by the page (this is its fallback in exports, the hull)."""
    hull = _convex(corners)
    if shape in ("hull", "blob") or len(hull) < 3:
        return hull
    x0, x1 = min(p[0] for p in hull), max(p[0] for p in hull)
    y0, y1 = min(p[1] for p in hull), max(p[1] for p in hull)
    if shape == "box":
        return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    if shape == "roundbox":
        rad, out = min(24.0, 0.2 * min(x1 - x0, y1 - y0)), []
        for cu, cv, t0 in ((x1 - rad, y1 - rad, 0), (x0 + rad, y1 - rad, 0.5), (x0 + rad, y0 + rad, 1), (x1 - rad, y0 + rad, 1.5)):
            out += [(cu + rad * math.cos(math.pi * (t0 + i / 16)), cv + rad * math.sin(math.pi * (t0 + i / 16))) for i in range(9)]
        return out
    cu, cv = (x0 + x1) / 2, (y0 + y1) / 2                      # ellipse: grown to hold every point
    a, b = max((x1 - x0) / 2, 1e-6), max((y1 - y0) / 2, 1e-6)
    k = max([1.0] + [math.hypot((x - cu) / a, (y - cv) / b) for x, y in hull])
    return [(cu + k * a * math.cos(2 * math.pi * i / 72), cv + k * b * math.sin(2 * math.pi * i / 72)) for i in range(72)]


def outline_box(members, shape):
    """The box a hull group's node takes: around its outline (an ellipse reaches past the members' box)."""
    pts = _outline(_corners(members), shape)
    return min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)


def _corners(members):
    out = []
    for n in members:
        nx, ny, nw, nh = _num(n.x), _num(n.y), _num(n.width), _num(n.height)
        out += [(nx - HULL_PAD, ny - HULL_PAD), (nx + nw + HULL_PAD, ny - HULL_PAD),
                (nx - HULL_PAD, ny + nh + HULL_PAD), (nx + nw + HULL_PAD, ny + nh + HULL_PAD)]
    return out


HULL_REP_SHAPES = ("hull", "box", "roundbox", "ellipse", "blob")


def _hull_shape(shape):
    if shape not in HULL_REP_SHAPES:
        raise GuessError(f'shape is {", ".join(repr(x) for x in HULL_REP_SHAPES)}, not {shape!r}')
    return shape


@representation("hull", fill=False, box=True)
def _hull(group, shape="hull"):
    """hull: the shape around the members, where they were, with the group's name in the middle;
    shape= "hull" (default), "box", "roundbox", "ellipse" or "blob", as encircle draws them."""
    _hull_shape(shape)
    x0, y0, x1, y1 = outline_box(group.members, shape)
    w, h = (x1 - x0) or 1.0, (y1 - y0) or 1.0
    norm = lambda p: ((p[0] - x0) / w, (p[1] - y0) / h)
    mark = Glyph.polygon([norm(p) for p in _outline(_corners(group.members), shape)], group.node.color, 0.3)
    if shape == "blob":
        # the page draws a blob around these circles [x, y, r / box width]; exports draw the hull
        mark.append([round(v, 4) for n in group.members for v in (
            *norm((_num(n.x) + _num(n.width) / 2, _num(n.y) + _num(n.height) / 2)),
            (max(_num(n.width), _num(n.height)) / 2 + HULL_PAD) / w)])
    return [mark]


# ---- commands ----------------------------------------------------------------------

def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    reps = session.group_reps = dict(REPS)   # the built-in ones, plus any this session adds
    session.choices["showGroupsAs.kind"] = lambda: ["node", *sorted(reps)]
    session.choices["collapse.show"] = session.choices["collapseBy.show"] = lambda: ["nodetrix", *sorted(reps)]
    session.choices["groupLinks.mode"] = ["each", "merged", "bundled", "aggregate"]

    def legend_for(rep, opts):
        view = session.view
        old = getattr(view, "group_legend", None)
        if old is not None:
            view.legends.pop(old, None)
        view.group_legend = None
        if rep is not None and rep.legend:
            from .visuals import Legend
            lg = Legend(view, view.next_id())
            for label, c in rep.legend(**opts):
                lg.add(c, label)
            view.legends[lg._id] = lg
            view.group_legend = lg._id
        view.changed()

    def drop_stale_legend():
        """After expanding: the groups' legend goes once no group is drawn with it."""
        if getattr(session.view, "group_legend", None) is None:
            return
        g = session.graph
        if not any(g._node_ids.get(i) is not None and g._alive(g._node_ids[i]) and spec_of(g._node_ids[i])
                   for i in getattr(session, "groups", {})):
            legend_for(None, {})

    session.drop_group_legend = drop_stale_legend

    @cmd
    def showGroupsAs(kind="node", groups=None, **options):
        """Changes how collapsed groups are drawn. Other keyword arguments are
        the representation's own options, e.g. by=dept for "pie".
        groupRepresentations() lists the ways; groupRepresentation() adds your
        own.

        Arguments:
            kind    "pie" (a pie of the members' values of a field, by=),
                    "thumbnail" (a small drawing of the members and their
                    links), "hull" (the shape around the members, where they
                    were), "matrix" (an adjacency matrix, as matrixGroup),
                    "node" (a plain node again), or any name added with
                    groupRepresentation()
            groups  the collapsed group nodes to change (default: all of them,
                    but matrices keep their matrix unless kind is "matrix")

        Example: showGroupsAs("pie", by=dept)"""
        g = session.graph
        info = session.groups
        pool = info if groups is None else {x._id for x in (groups if isinstance(groups, (list, tuple, GSet)) else [groups])
                                             if isinstance(x, Node)}
        metas = [g._node_ids[i] for i in pool if i in info and i in g._node_ids and g._alive(g._node_ids[i])]
        # into a matrix or out of one: the group is opened and collapsed again, under its name.
        # With no groups=, matrices keep their matrix unless "matrix" is asked for.
        want = str(kind) in ("matrix", "nodetrix")
        if want or groups is not None:
            for k, m in enumerate(metas):
                if bool(info[m._id].get("matrix")) != want:
                    name, members = m._name, session.ns["expand"](m)
                    metas[k] = session.ns["collapse"](members, name, show="nodetrix" if want else None)
        if want:
            if not metas:
                raise GuessError("no collapsed groups: make some with collapse(...) or collapseBy(field)")
            print(f"{len(metas)} group{'s' * (len(metas) != 1)} drawn as matrices")
            return
        metas = [m for m in metas if not info[m._id].get("matrix")]
        if not metas:
            raise GuessError("no collapsed groups: make some with collapse(...) or collapseBy(field)")
        plain = kind in (None, "node", "plain")
        rep = None if plain else reps.get(str(kind))
        if not plain and rep is None:
            raise GuessError(f"no group representation {kind!r}; there are: node, {', '.join(sorted(reps))}")
        g.addNodeField(FIELD, STRING, None)
        g.node_schema[FIELD].visual = True     # a change (or its undo) redraws the node
        grps = [Group(session, m, info[m._id]) for m in metas]
        opts = {}
        if rep is not None:
            try:
                opts = rep.prepare(grps, **options) if rep.prepare else dict(options)
                opts = _jsonable(opts)
                for grp in grps:                         # bad options fail here, not while drawing
                    list(rep.draw(grp, **opts))
            except GuessError:
                raise
            except TypeError as e:
                raise GuessError(f"showGroupsAs({kind!r}): {e}") from None
        spec = None if plain else json.dumps({"kind": rep.name, **opts})
        for m, grp in zip(metas, grps):
            cx, cy = _num(m.x) + _num(m.width) / 2, _num(m.y) + _num(m.height) / 2
            was = anchor(session, m, info[m._id])            # where the node's centre was when collapsed
            setattr(m, FIELD, spec)
            m.style = rep.shape if rep and rep.shape is not None else 3
            if rep is not None and rep.box:
                # the box around the members, moved as far as the group node has moved since collapsing
                x0, y0, x1, y1 = outline_box(grp.members, opts.get("shape", "hull"))
                m.width, m.height = x1 - x0, y1 - y0
                m.x, m.y = x0 + cx - was[0], y0 + cy - was[1]
                m.labelpos = "inside"
                continue
            cx, cy = info[m._id]["centre"][0] + cx - was[0], info[m._id]["centre"][1] + cy - was[1]
            side = (rep.size if rep and rep.size else default_size)(len(grp.members))
            m.width = m.height = side
            m.x, m.y = cx - side / 2, cy - side / 2
            if m.labelpos == "inside":
                m.labelpos = session.graph.node_schema["labelpos"].default
        legend_for(rep, opts)
        print(f"{len(metas)} group{'s' * (len(metas) != 1)} drawn as {'nodes' if plain else rep.name}")

    @cmd
    def groupRepresentation(name, draw, prepare=None, legend=None, size=None, fill=True, shape=None):
        """Adds a way to draw collapsed groups, for showGroupsAs(name, ...).

        Arguments:
            name     the representation's name, as given to showGroupsAs
            draw     a function draw(group, **options) that returns marks made
                     with Glyph.wedge, Glyph.rect, Glyph.line and Glyph.dot, in
                     the node's box (0 to 1 across and down); group.members,
                     group.edges (the links among them) and group.count(field)
                     describe the group. Its docstring's first line is what
                     groupRepresentations() shows
            prepare  a function prepare(groups, **options) that returns the
                     options to draw every group with (default: the options
                     as given)
            legend   a function legend(**options) that returns the legend's
                     [(label, color), ...] (default: no legend)
            size     a function size(n) that returns the node's side for n
                     members (default: GUESS's usual group size)
            fill     false draws on the canvas color instead of the node's
            shape    a node style for the group node (2 is a circle; default:
                     3)

        Example: groupRepresentation("bars", draw)"""
        if not callable(draw):
            raise GuessError("groupRepresentation needs a function that returns marks")
        reps[str(name)] = Rep(str(name), draw, prepare, legend, size, bool(fill), shape, (getattr(draw, "__doc__", "") or "").strip())

    @cmd
    def groupRepresentations():
        """The ways collapsed groups can be drawn (showGroupsAs)."""
        print("node: a plain node (the default)")
        print("matrix: an adjacency matrix (showGroupsAs(\"matrix\"), nodeTrix)")
        for name in sorted(reps):
            doc = reps[name].doc.split("\n")[0]
            print(f"{name}: {doc.split(':', 1)[1].strip() if ':' in doc else doc}")
        return sorted(reps)

    session.ns["Glyph"] = Glyph


def _num(v):
    try:
        f = float(v)
        return f if math.isfinite(f) else 0.0
    except (TypeError, ValueError):
        return 0.0
