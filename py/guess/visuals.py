"""Display-level objects: convex hulls, legends, background, arrow sizes.

These live in the session and are sent to the front end as one "overlay"
message whenever they change (they are small). Hull geometry is computed by
the renderer from the member nodes' current positions, so hulls follow
layouts and dragging automatically.
"""
import base64
import mimetypes
import os
import sys

from . import colors, densitymap, multiedges, zoomgroups
from .model import NODE, Edge, GSet, GuessError, Node, elements_of, note

DEFAULT_CURVATURE = 1.2    # Gephi's default arc curviness (radius = length / curvature)


HULL_SHAPES = ("hull", "box", "roundbox", "ellipse", "blob", "bubble", "map", "line")


def _hull_shape(shape):
    s = str(shape).lower()
    if s not in HULL_SHAPES:
        raise GuessError('the shape around a group is "hull", "box", "roundbox", "ellipse", "blob", "bubble", "map" or "line"')
    return s


def _stroke_color(v):
    return None if v is None else colors.normalize(v)


HULL_LABEL_POSITIONS = ("auto", "top", "bottom", "left", "right", "center")
HULL_LABEL_SHAPES = ("none", "pill", "box")


def _one_of(name, options):
    def check(v):
        v = str(v).lower()
        if v not in options:
            raise GuessError(f"{name} should be one of {', '.join(map(repr, options))}, not {v!r}")
        return v
    return check


def _label_size(v):
    v = float(v)
    if v <= 0:
        raise GuessError("labelsize should be a positive scale (1 = normal)")
    return v


# a hull's look: name -> (default, how a new value is checked); undo and saving go through this
_HULL_LOOK = {"shape": ("hull", _hull_shape), "rotate": (False, bool), "padding": (6.0, float),
              "connect": (False, bool), "strokecolor": (None, _stroke_color), "strokewidth": (1.0, float),
              "visible": (True, bool),
              # its label, with the controls node and edge labels have
              "label": (None, lambda v: None if v is None or v is False else str(v)),
              "labelvisible": (True, bool), "labelcolor": (None, _stroke_color), "labelsize": (1.0, _label_size),
              "labelpos": ("auto", _one_of("labelpos", HULL_LABEL_POSITIONS)),
              "labelshape": ("none", _one_of("labelshape", HULL_LABEL_SHAPES)),
              "labeloutline": (True, bool),
              # where a dragged label sits: (dx, dy) from the middle of the shape, in graph units
              "labelat": (None, lambda v: None if v is None else (float(v[0]), float(v[1])))}


# the Properties panel's columns for a shape: its look, in the data table's form
_HULL_TYPES = {"color": "VARCHAR", "shape": "VARCHAR", "rotate": "BOOLEAN", "padding": "DOUBLE", "connect": "BOOLEAN",
               "strokecolor": "VARCHAR", "strokewidth": "DOUBLE", "visible": "BOOLEAN", "label": "VARCHAR",
               "labelvisible": "BOOLEAN", "labelcolor": "VARCHAR", "labelsize": "DOUBLE", "labelpos": "VARCHAR",
               "labelshape": "VARCHAR", "labeloutline": "BOOLEAN"}


def hull_table(view, ids):
    """{"fields": [...], "rows": [[id, title, values...]]} for these shapes (all if ids is None)."""
    def val(h, k):
        v = h.color if k == "color" else getattr(h, k)
        return v if v is None or isinstance(v, (bool, int, float, str)) else str(v)
    hulls = [h for i, h in view.hulls.items() if ids is None or i in ids]
    return {"fields": [{"name": k, "type": t, "editable": True} for k, t in _HULL_TYPES.items()],
            "rows": [[h._id, f"shape {h._id}" + (f": {h.label}" if h.label else ""), *(val(h, k) for k in _HULL_TYPES)]
                     for h in hulls]}


class Hulls(list):
    """Several shapes (from encircleBy or getConvexHulls); a setting set on
    the list is set on each: getConvexHulls().labelsize = 10."""

    def __setattr__(self, name, value):
        for h in self:
            setattr(h, name, value)


class ConvexHull:
    """A shaded shape around a group of nodes: its convex hull (the default),
    a box or an ellipse, either upright or turned to fit the group (rotate),
    or a blob (metaballs: a soft outline that hugs the nodes, in pieces if
    the group is spread out, or one piece with connect=true), or a bubble
    (Bubble Sets: one piece that bends around the nodes outside the group),
    a map region (GMap: the plane nearest its nodes) or a line (LineSets).
    Returned by encircle and encircleBy (and a set's .encircle()); .color
    (the fill), .strokecolor (None: a darker fill), .strokewidth (0: no
    outline), .shape, .rotate, .padding, .connect and .visible can be
    changed, and removeConvexHull(h) takes it away. Its label: .label (the
    text), .labelvisible, .labelcolor (None: a darker fill), .labelsize,
    .labelpos ("auto", the default: just outside the shape, where it is
    clear of other shapes and nodes, toward the outside of the graph;
    or "top", "bottom", "left", "right", "center"; dragging the label pins it,
    .labelat = (dx, dy) from the shape's middle), .labelshape ("none", "pill" or "box": a background
    behind the text) and .labeloutline (a halo). Made from a query string
    (encircle("dept == 'dept3'")) it is live: .query, re-run whenever the
    graph changes. Hovering it in the console highlights it and its nodes."""

    def __init__(self, view, hid, nodes, color, shape="hull", rotate=False, padding=6, query=None, auto=False, **look):
        object.__setattr__(self, "_view", view)
        object.__setattr__(self, "_query", query)
        object.__setattr__(self, "_auto", bool(auto))   # a default color: the page picks its opacity for the theme
        object.__setattr__(self, "_id", hid)
        object.__setattr__(self, "_nodes", nodes)
        object.__setattr__(self, "_color", colors.normalize(color))
        object.__setattr__(self, "_look", {k: d for k, (d, _) in _HULL_LOOK.items()})
        for k, v in dict(look, shape=shape, rotate=rotate, padding=padding).items():
            self._set(k, v)

    def _set(self, name, value):
        if name not in _HULL_LOOK:
            raise GuessError(f"convex hulls have no setting '{name}' ({', '.join(['color', *_HULL_LOOK])})")
        self._look[name] = _HULL_LOOK[name][1](value)

    @property
    def nodes(self):
        return GSet(self._nodes, f"hull {self._id}")

    @property
    def color(self):
        return self._color

    @property
    def query(self):
        return self._query

    def __getattr__(self, name):
        if name in _HULL_LOOK:
            return self._look[name]
        raise AttributeError(name)

    def __setattr__(self, name, value):
        if name == "color":
            object.__setattr__(self, "_color", colors.normalize(value))
            object.__setattr__(self, "_auto", False)
        else:
            self._set(name, value)
            if name == "labelpos":
                self._look["labelat"] = None     # a chosen side replaces a dragged spot
        self._view.changed()

    def changed_look(self):
        """The settings that differ from the defaults (for saving)."""
        return {k: v for k, v in self._look.items() if v != _HULL_LOOK[k][0]}

    def __repr__(self):
        sh, rot = self._look["shape"], self._look["rotate"]
        kind = sh if sh in ("hull", "blob", "bubble", "map", "line") else ("turned " if rot else "") + sh
        if sh == "blob" and self._look["connect"]:
            kind = "connected blob"
        live = f", live: {self._query}" if self._query else ""
        hidden = ", hidden" if not self._look["visible"] else ""
        named = f" {self._look['label']!r}" if self._look["label"] else ""
        return f"<{kind} {self._id}{named}: {len(self._nodes)} nodes{live}{hidden}>"

    def record(self):
        rgb, a = colors.to_rgba_int(self._color)
        L = self._look
        r = {"i": self._id, "nodes": [n._id for n in self._nodes], "c": rgb, "a": a}
        if L["shape"] != "hull":
            r["sh"] = L["shape"]
        if L["rotate"]:
            r["rot"] = True
        if L["padding"] != 6:
            r["pad"] = L["padding"]
        if L["connect"]:
            r["join"] = True
        if self._auto:
            r["auto"] = True
        if L["strokecolor"] is not None:
            r["sc"], r["sa"] = colors.to_rgba_int(L["strokecolor"])
        if L["strokewidth"] != 1:
            r["sw"] = L["strokewidth"]
        if L["label"] and L["labelvisible"]:
            r["lb"] = L["label"]
            if L["labelcolor"] is not None:
                r["lc"] = colors.to_rgba_int(L["labelcolor"])[0]
            if L["labelsize"] != 1:
                r["lz"] = L["labelsize"]
            if L["labelpos"] != "auto":
                r["lp"] = L["labelpos"]
            if L["labelshape"] != "none":
                r["lsh"] = L["labelshape"]
            if not L["labeloutline"]:
                r["lo"] = False
            if L["labelat"] is not None:
                r["la"] = list(L["labelat"])
        return r


class Legend:
    """A legend box on the display: l = Legend(); l.add(bob, "managers").
    Entries snapshot the look of the node, edge or hull at the time they are
    added. Given a field, it explains it exactly as legendFor does.

    Arguments:
        field     a field to explain (default: an empty legend to fill with
                  .add)
        title     the legend's title (default: the field's name)
        encoding  with a field: "color", "size", "width" or "shape" (default:
                  chosen from the field)
        order     with a field: the order of its entries, as in legendFor
        reverse   with a field: true reverses that order

    Example: Legend(dept, encoding="shape", order="value")"""

    def __init__(self, view, lid):
        self._view = view
        self._id = lid
        self._entries = []
        self._ramp = None       # a color ramp (GradientLegend, or legendFor on a gradient)
        self._auto = None       # legendFor: {"field", "kind", "title"}; rebuilt when colors change

    def add(self, obj, annotation):
        """add(node, edge, hull or color, text) adds an entry. A legend made by
        legendFor stops following the colors once you change it yourself."""
        self._auto = None
        self._add(obj, annotation)

    def _add(self, obj, annotation, notify=True):
        if isinstance(obj, (list, tuple, GSet)) and len(obj) == 1:   # e.g. lg.add(v1 - v2, "…")
            obj = obj[0]
        if isinstance(obj, Node):
            rgb, a = colors.to_rgba_int(obj.color)
            entry = {"k": "n", "c": rgb, "a": a, "s": obj.style, "t": str(annotation)}
        elif isinstance(obj, Edge):
            rgb, a = colors.to_rgba_int(obj.color)
            entry = {"k": "e", "c": rgb, "a": a, "w": obj.width, "t": str(annotation)}
            if obj.edgemark not in (None, "none"):
                entry["mk"] = obj.edgemark
                if obj.markcolor:
                    entry["mc"] = colors.to_rgba_int(obj.markcolor)[0]
        elif isinstance(obj, ConvexHull):
            rgb, a = colors.to_rgba_int(obj.color)
            entry = {"k": "h", "c": rgb, "a": a, "t": str(annotation)}
        elif isinstance(obj, str) and colors.parse(obj) is not None:
            rgb, a = colors.to_rgba_int(obj)
            entry = {"k": "n", "c": rgb, "a": a, "s": 1, "t": str(annotation)}
        else:
            raise GuessError("Legend.add needs a node, edge, convex hull or color")
        self._entries = [e for e in self._entries if e["t"] != entry["t"]] + [entry]
        if notify:
            self._view.changed()

    def note(self, text):
        """A line of text with no swatch, e.g. "… 32 more"."""
        self._auto = None
        self._note(text)

    def _note(self, text, notify=True):
        self._entries = [e for e in self._entries if e["t"] != str(text)] + [{"k": "x", "c": 0, "a": 0, "t": str(text)}]
        if notify:
            self._view.changed()

    def remove(self, annotation=None):
        """remove(text) drops one entry; remove() deletes the whole legend."""
        if annotation is None:
            self._view.legends.pop(self._id, None)
        else:
            self._auto = None
            self._entries = [e for e in self._entries if e["t"] != str(annotation)]
        self._view.changed()

    def removeAll(self):
        self._auto = None
        self._entries = []
        self._view.changed()

    def __repr__(self):
        if self._ramp:
            return f"<gradient legend {self._id}: {self._ramp['min']} to {self._ramp['max']}>"
        return f"<legend {self._id}: {len(self._entries)} entries>"

    def record(self):
        r = {"i": self._id, "entries": self._entries}
        if self._ramp:
            r["ramp"] = self._ramp
        if self._auto:
            r["auto"] = self._auto
        return r

    def refresh(self):
        """legendFor legends: rebuild from the field's current colors. True if
        anything changed."""
        if not self._auto:
            return False
        g = self._view.session.graph
        schema = g.node_schema if self._auto["kind"] == NODE else g.edge_schema
        f = schema.get(self._auto["field"])
        if f is None:
            return False
        from .styles import fill_legend
        before = (self._entries, self._ramp)
        fill_legend(self, f, self._auto.get("title"), self._auto.get("mode", "auto"), self._auto.get("enc", "color"),
                    self._auto.get("order", "auto"), self._auto.get("reverse", False))
        return (self._entries, self._ramp) != before


class GradientLegend(Legend):
    """A color ramp legend. GradientLegend(start, end, lo, hi) shows the ramp
    from color start at value lo to color end at value hi;
    GradientLegend(palette="viridis", lo=0, hi=10) shows a palette (see
    palettes; GradientLegend("viridis", 0, 10) is the same).
    GradientLegend(field, title) shows a numeric field's current colors from
    its lowest to its highest value (after colorBy), and follows them.

    Arguments:
        start    the color at lo, or a numeric field, or a palette's name
        end      the color at hi (with a field: the title)
        lo       the value at the start (default 0)
        hi       the value at the end (default 1)
        ticks    a tick mark every this many units (default: none)
        palette  a palette's name, instead of start and end"""

    def __init__(self, view, lid, start, end, lo=0, hi=1, ticks=None):
        super().__init__(view, lid)
        self._ramp = {"from": colors.to_rgba_int(start)[0], "to": colors.to_rgba_int(end)[0],
                      "min": lo, "max": hi}
        if ticks:
            self._ramp["ticks"] = float(ticks)



def _ink(color):
    """A drawing's color as (rgb, alpha); None: the theme's text color."""
    if color is None:
        return None, 1.0
    return colors.to_rgba_int(colors.normalize(color))


def _uncolor(rgb, a):
    return colors.Color._make((rgb >> 16) & 255, (rgb >> 8) & 255, rgb & 255, round(a * 255))


def _choice(name, options):
    def check(v):
        if v not in options:
            raise GuessError(f"{name} is one of {', '.join(map(repr, options))}")
        return v
    return check


# a drawing's settings: name -> (record key, check); which apply depends on its kind
_DRAWING_SET = {"x": ("x", float), "y": ("y", float), "x1": ("x1", float), "y1": ("y1", float),
                "x2": ("x2", float), "y2": ("y2", float), "r": ("r", float), "w": ("ww", float), "h": ("hh", float),
                "text": ("t", str), "size": ("s", float), "anchor": ("an", _choice("anchor", ("start", "middle", "end"))),
                "width": ("w", float), "lineWidth": ("w", float),
                "style": ("st", _choice("style", ("solid", "dashed", "dotted"))), "arrow": ("ar", bool)}


class Drawing:
    """A line, text, box or circle drawn on the display (drawLine, drawText,
    drawRect, drawCircle). Its settings can be changed: d.text = "hub",
    d.color = red, d.size, d.x, d.y (and x1..y2, r, w, h, width, style,
    arrow, fill, as it was made with); d.move(dx, dy) shifts it and
    .remove() takes it away. getDrawing(7) finds the one numbered 7."""

    def __init__(self, view, did):
        object.__setattr__(self, "_view", view)
        object.__setattr__(self, "_id", did)

    def _rec(self):
        return next((d for d in self._view.drawings if d["i"] == self._id), None)

    def _live(self):
        d = self._rec()
        if d is None:
            raise GuessError(f"drawing {self._id} has been removed")
        return d

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)
        d = self._live()
        if name == "color":
            return None if d["c"] is None else _uncolor(d["c"], d["a"])
        if name == "fill" and "f" in d:
            return None if d["f"] is None else _uncolor(d["f"], d["fa"])
        key = _DRAWING_SET.get(name, (None,))[0]
        if key not in d:
            raise AttributeError(f"a {d['k']} drawing has no {name!r}")
        return d[key]

    def __setattr__(self, name, value):
        d = self._live()
        if name == "color":
            d["c"], d["a"] = _ink(value)
        elif name == "fill" and "f" in d:
            d["f"], d["fa"] = (None, 0.0) if value is None else colors.to_rgba_int(colors.normalize(value))
        else:
            key, check = _DRAWING_SET.get(name, (None, None))
            if key not in d:
                have = [k for k, (rk, _) in _DRAWING_SET.items() if rk in d] + ["color"] + (["fill"] if "f" in d else [])
                raise GuessError(f"a {d['k']} drawing has no setting {name!r} ({', '.join(have)})")
            d[key] = check(value)
        self._view.changed()

    def move(self, dx, dy):
        """Shift the drawing by (dx, dy) in graph units."""
        d = self._live()
        for k in ("x", "x1", "x2"):
            if k in d:
                d[k] += float(dx)
        for k in ("y", "y1", "y2"):
            if k in d:
                d[k] += float(dy)
        self._view.changed()

    def remove(self):
        self._view.drawings = [d for d in self._view.drawings if d["i"] != self._id]
        self._view.changed()

    def __eq__(self, other):
        return isinstance(other, Drawing) and other._id == self._id

    def __hash__(self):
        return hash(("drawing", self._id))

    def __repr__(self):
        d = self._rec()
        if d is None:
            return f"<drawing {self._id}: removed>"
        on = f" on {dict(n='node', e='edge', h='shape')[d['on'][0]]} {d['on'][1]}" if d.get("on") else ""
        if d["k"] == "text":
            return f"<drawing {self._id}: text {d['t']!r}{on}>"
        return f"<drawing {self._id}: {d['k']}{on}>"


def _copy_group(g):
    return {**g, "look": dict(g["look"]), "queries": list(g["queries"]), "removed": list(g["removed"])}


class View:
    def __init__(self, session):
        self.session = session
        self.hulls = {}
        self.legends = {}
        self.background = None      # None: the theme's background (white, or dark in dark mode)
        self.image = None           # {"url", "x", "y"}
        self.arrow = {"length": None, "width": None}
        self.curvature = 0.0        # 0 = straight edges; > 0 = Gephi-style curves
        self.lombardi = False       # lombardiEdges(live=true): dragging a node refits its edges' arcs
        self.edge_color = "original"  # or source / target / mixed (node colors)
        self.directed = "taper"     # how directed edges show direction: taper / fade / arrow (directedEdges)
        self.labels = {"outline": False, "cull": False, "along": False, "placement": "candidates", "screen": False, "by": None, "padding": 0.0,
                       "auto": True}
        self.styles = {}            # name -> [Gython lines] (defineStyle / applyStyle)
        self.pie = None             # pie-chart nodes (glyphs.py)
        self.drag = {}              # declarative dragging context: ring, axes
        self.guides = []            # labeled lines drawn under the graph (hive plot axes)
        self.map = None             # geoLayout's outlines: {"rings", "fill", "stroke"}
        self.density = None         # densityMap() settings (densitymap.py)
        self.multi = None           # multiEdges() settings (multiedges.py); None: the default fan
        self.zoom_groups = None     # zoomGroups() settings (zoomgroups.py); None: off
        self.routing = None         # routeEdges(): method, padding, live, the routed edges (gv.py)
        self.guides_note = ""
        self.drawings = []          # drawLine/drawText/drawRect/drawCircle records (plain dicts)
        self.hull_groups = []       # live encircleBy: {"field", "shape", "smallest", "look", "label", "queries", "removed"}
        self.border_width = 0.75
        self.raise_changed = True   # a node or edge whose appearance changes is drawn on top
        self.hover_fields = {"n": [], "e": []}   # fields the hover tooltip shows at once (hoverFields)
        self.sel_style = None       # selectionStyle(): {"color", "width", "dim", "hideLabels"}; None = the default
        self.hover_style = None     # hoverStyle(): {"color", "width", "dim", "neighbors"}; None = the default
        # highlightOnly(): {"nodes": [ids], "edges": [ids], "dim", "v"} drawn bright, the rest faded; None = off.
        # shortcut: not kept in saved sessions (ids change on load), only in states
        self.emphasis = None
        self.meta = None            # metaNetwork(): the node field holding each node's class; None = "nodeclass"
        self._next = 1
        self.dirty = True
        self.version = 0

    def changed(self):
        self.dirty = True
        self.version += 1

    def reset_for_new_graph(self):
        """A new graph was loaded: drop what belonged to the old one (legends,
        hulls, hive plot axes, pies, drag context, slides, and the geoLayout map
        and background image, which are placed in the old graph's coordinates).
        Display preferences (background color, curved edges, edge colors,
        label options, styles) stay."""
        had = bool(self.legends or self.hulls or self.guides or self.pie or self.drag or getattr(self, "slides", None)
                   or self.map or self.image or self.drawings or getattr(self, "messages", None)
                   or self.density or self.zoom_groups or self.emphasis)
        self.messages = {}
        self.emphasis = None                  # highlightOnly() named the old graph's ids
        self.zoom_groups = None
        self.routing = None
        self.meta = None
        self.map = None
        self.density = None
        self.drawings = []
        self.image = None
        self.legends = {}
        self.hulls = {}
        self.hull_groups = []
        self.guides = []
        self.guides_note = ""
        self.drag = {}
        self.pie = None
        self.pie_legend = None
        self.group_legend = None
        if getattr(self, "slides", None):
            self.slides = []
            self.session.emit({"type": "slides", "slides": [], "index": None})
        if had:
            self.changed()

    def refresh_hull_groups(self):
        """encircleBy shapes follow their field: a new value gets a shape, a value
        that is gone (or now too small) loses its one (after each command)."""
        if self.hull_groups and self.session.graph is not None:
            self.session._refresh_hull_groups()

    def refresh_legends(self):
        """Bring legendFor legends up to date with the colors (after each command)."""
        if any(lg._auto for lg in self.legends.values()):
            if [lg.refresh() for lg in list(self.legends.values())].count(True):
                self.changed()

    def _drag_record(self):
        return dict(self.drag)

    def _message_records(self):
        """Messages whose route still exists (an edge deleted under one drops it)."""
        g = self.session.graph
        out = []
        for m in self.messages.values():
            if all(g._node_ids.get(n._id) is n for n in m._nodes) and all(g._edges.get(e._id) is e for e in m._edges):
                out.append(m.record())
        return out

    def capture(self):
        """Everything undo needs to put the view back as it is now."""
        return {"hulls": [(h, (h._color, h._auto), list(h._nodes), dict(h._look)) for h in self.hulls.values()],
                "legends": [(lg, list(lg._entries), lg._ramp, lg._auto) for lg in self.legends.values()],
                "background": self.background, "image": self.image, "arrow": dict(self.arrow),
                "curvature": self.curvature, "edge_color": self.edge_color, "labels": dict(self.labels),
                "directed": self.directed, "lombardi": self.lombardi,
                "styles": {k: list(v) for k, v in self.styles.items()},
                "pie": self.pie, "border_width": self.border_width,
                "slides": [dict(s) for s in getattr(self, "slides", [])],
                "guides": [dict(x) for x in self.guides], "guides_note": self.guides_note,
                "map": self.map, "density": self.density, "multi": self.multi, "zoom_groups": self.zoom_groups, "routing": self.routing, "raise_changed": self.raise_changed,
                "drawings": [dict(d) for d in self.drawings],
                "hull_groups": [_copy_group(g) for g in self.hull_groups],
                "messages": [(m, list(m._nodes), list(m._edges), dict(m._look)) for m in self.messages.values()],
                "hover_fields": {k: list(v) for k, v in self.hover_fields.items()},
                "sel_style": self.sel_style, "hover_style": self.hover_style, "meta": self.meta,
                "emphasis": self.emphasis}

    def restore(self, snap):
        self.hulls = {}
        for h, (color, auto), nodes, look in snap["hulls"]:
            object.__setattr__(h, "_color", color)
            object.__setattr__(h, "_auto", auto)
            h._look.update(look)
            h._nodes[:] = nodes
            self.hulls[h._id] = h
        self.legends = {}
        for lg, entries, ramp, auto in snap["legends"]:
            lg._entries, lg._ramp, lg._auto = list(entries), ramp, auto
            self.legends[lg._id] = lg
        self.background, self.image = snap["background"], snap["image"]
        self.arrow, self.curvature = dict(snap["arrow"]), snap["curvature"]
        self.edge_color, self.labels = snap["edge_color"], dict(snap["labels"])
        self.directed = snap.get("directed", "taper")
        self.lombardi = snap.get("lombardi", False)
        self.styles = {k: list(v) for k, v in snap.get("styles", {}).items()}
        self.pie, self.border_width = snap.get("pie"), snap.get("border_width", 0.75)
        self.slides = [dict(s) for s in snap.get("slides", [])]
        self.guides = [dict(x) for x in snap.get("guides", [])]
        self.guides_note = snap.get("guides_note", "")
        self.map = snap.get("map")
        self.density = snap.get("density")
        self.multi = snap.get("multi")
        self.zoom_groups = snap.get("zoom_groups")
        self.routing = snap.get("routing")
        self.meta = snap.get("meta")
        self.drawings = [dict(d) for d in snap.get("drawings", [])]
        self.hull_groups = [_copy_group(g) for g in snap.get("hull_groups", [])]
        self.messages = {}
        for m, nodes, edges, look in snap.get("messages", []):
            m._nodes[:], m._edges[:] = nodes, edges
            m._look.update(look)
            self.messages[m._id] = m
        self.raise_changed = snap.get("raise_changed", True)
        self.hover_fields = {k: list(v) for k, v in snap.get("hover_fields", {"n": [], "e": []}).items()}
        self.sel_style = snap.get("sel_style")
        self.hover_style = snap.get("hover_style")
        self.emphasis = snap.get("emphasis")
        self.session.emit({"type": "slides", "slides": [{"note": s["note"]} for s in self.slides], "index": None})
        for n in self.session.graph._nodes_list():
            self.session.graph._mark(n)
        self.changed()

    def next_id(self):
        self._next += 1
        return self._next

    def record(self):
        live = self.session.graph._node_ids
        hulls = []
        for h in self.hulls.values():
            if h._query:
                ok, nodes = self.session._query_nodes(h._query)
                if ok:
                    h._nodes[:] = nodes
            h._nodes[:] = [n for n in h._nodes if live.get(n._id) is n]
            if h._look["visible"]:
                hulls.append(h.record())
        bg = None if self.background is None else colors.to_rgba_int(self.background, (255, 255, 255, 255))[0]
        return {"type": "overlay", "background": bg, "image": self.image, "arrow": self.arrow,
                "curvature": self.curvature, "edgeColor": self.edge_color, "directedStyle": self.directed,
                "lombardi": self.lombardi, "groupLinks": getattr(self.session, "group_links", None), "labels": dict(self.labels), "styles": list(self.styles),
                "borderWidth": self.border_width, "raiseChanged": self.raise_changed, "selStyle": self.sel_style, "hoverStyle": self.hover_style,
                "emphasis": self.emphasis, "hoverFields": {k: list(v) for k, v in self.hover_fields.items()}, "drag": self._drag_record(),
                "guides": self.guides, "guidesNote": self.guides_note, "map": self.map, "drawings": self.drawings, "hulls": hulls,
                "density": densitymap.record(self.session, self.density),
                "multi": multiedges.record(self.session, self.multi),
                "zoomGroups": zoomgroups.record(self.session, self.zoom_groups),
                "messages": self._message_records(), "legends": [l.record() for l in self.legends.values()]}


def _data_url(path):
    with open(path, "rb") as fh:
        data = fh.read()
    mime = mimetypes.guess_type(path)[0] or "image/png"
    return f"data:{mime};base64,{base64.b64encode(data).decode()}"


def image_url(source):
    """What the display loads for an image: a file as a data URL, SVG markup
    ("<svg ...>...</svg>") as one too, an emoji ("🐱": a short text with no
    plain-ASCII characters) as a picture of it, anything else (a URL) as it is."""
    import os
    text = str(source).strip()
    if 0 < len(text) <= 16 and all(ord(c) > 127 for c in text):
        text = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><text x="50" y="54" font-size="88" '
                f'text-anchor="middle" dominant-baseline="middle">{text}</text></svg>')
    if text.startswith(("<svg", "<?xml")):
        return f"data:image/svg+xml;base64,{base64.b64encode(text.encode()).decode()}"
    try:
        return _data_url(source) if os.path.exists(source) else source
    except OSError:
        return source


def install(session):
    session.choices["setEdgeColorMode.mode"] = ["original", "source", "target", "mixed"]
    view = View(session)
    session.view = view
    reg = session.register_command

    def _hull_nodes(seq):
        nodes = []
        seen = set()
        for x in elements_of(seq):
            for n in ((x,) if isinstance(x, Node) else (x._n1, x._n2) if isinstance(x, Edge) else ()):
                if id(n) not in seen:
                    seen.add(id(n))
                    nodes.append(n)
        return nodes

    def _query_nodes(expr):
        """(True, nodes) for a live hull's query (plain queries only), else (False, None)."""
        ok, value = session._plain_eval(expr)
        if not ok or isinstance(value, (str, int, float, bool)) or value is None:
            return False, None
        return True, _hull_nodes(value)
    session._query_nodes = _query_nodes
    session._encircle = lambda *a, **k: _encircle(*a, **k)    # for commands that pick the color (motifLayout, showOverlaps)

    # a new shape's look; reusing one changes only what is given
    _NEW = {"shape": "ellipse", "rotate": True, "padding": 10}

    def encircle(seq, shape=None, color=None, **look):
        """Draws a shaded shape around a group of nodes (edges contribute their
        endpoints). Also as a set's method: (dept == 'dept3').encircle("blob").
        Settings, given as name=value after the color: rotate=false keeps a box
        or ellipse upright; padding= is the room left around the nodes;
        connect=true keeps a blob in one piece (bridged along the shortest links
        between members); strokecolor= (default a darker fill) and strokewidth=
        (0: none) style the outline; visible=false hides it. label="Core" names
        it, shown just outside the shape in an empty spot (toward the outer edge
        of the graph, clear of other shapes); labelpos=, labelsize=,
        labelcolor=, labelshape= ("pill", "box") and labeloutline= style the
        label as for node labels. Encircling the same nodes (or the same query)
        again changes that shape instead of adding another: only the settings
        given change. Returns the shape: .color, .strokecolor, .strokewidth,
        .shape, .rotate, .padding, .connect and .visible change it;
        removeConvexHull(hull) removes it and removeConvexHulls() removes them
        all.

        Arguments:
            seq    the nodes (or edges), or a query as a string, encircle("dept
                   == 'dept3'", "blob"), for a live shape: its nodes are whatever
                   the query matches as the graph changes
            shape  "ellipse" (the default), turned to fit; "box"; "roundbox", a
                   box with rounded corners; "hull", the convex hull; "blob", a
                   soft outline hugging the nodes (metaballs); "bubble", a Bubble
                   Set (Collins et al. 2009): one outline that winds around the
                   nodes not in the group, so it doesn't take them in; "map", a
                   country on a map (GMap, Gansner et al. 2010): the part of the
                   plane nearer its nodes than any other node, out to about the
                   layout's spacing (plus padding), so neighbouring groups share
                   borders; "line", a LineSet (Alper et al. 2011): a smooth band
                   threaded through the nodes in a short route, padding wide on
                   each side (groups may overlap)
            color  the fill color (default: each group gets its own light color)"""
        before = list(view.hulls)
        h = _encircle(seq, shape, color, False, **look)
        _earlier_note(before, [h])
        return h

    def _earlier_note(before, made):
        """After new shapes: say that the ones drawn before are still there, with a link
        that removes just those."""
        from .model import QUIET
        from .outformats import run_link
        mine = {getattr(h, "_id", None) for h in made}
        old = [i for i in before if i in view.hulls and i not in mine]
        if old and not QUIET[0]:
            n = len(old)
            session.say(f"note: {n} shape{'s' if n > 1 else ''} drawn before {'are' if n > 1 else 'is'} still shown. ",
                        run_link("Remove them" if n > 1 else "Remove it", f"removeConvexHulls({old!r})"))

    def _encircle(seq, shape, color, auto, **look):
        """encircle; auto: a color chosen by a command, its opacity left to the theme."""
        if shape is not None:
            look["shape"] = shape
        query = None
        if isinstance(seq, str):
            query = seq.strip()
            ok, nodes = _query_nodes(query)
            if not ok:
                raise GuessError(f"encircle(\"{query}\"): a live shape needs a plain query "
                                 "(names, fields, comparisons, & | not; no calls)")
            same = [h for h in view.hulls.values() if h._query == query]
        else:
            nodes = _hull_nodes(seq)
            if not nodes:
                raise GuessError("a shape around a group needs nodes or edges")
            key = {id(n) for n in nodes}
            same = [h for h in view.hulls.values() if not h._query and {id(n) for n in h._nodes} == key]
        if same:
            h = same[0]
            for k, v in look.items():
                h._set(k, v)
            if color is not None:
                object.__setattr__(h, "_color", colors.normalize(color))
                object.__setattr__(h, "_auto", auto)
            view.changed()
            return h
        if color is None:
            auto = True
            pal = colors.distinctColors(12)
            color = f"{pal[len(view.hulls) % len(pal)]},55"
        h = ConvexHull(view, view.next_id(), nodes, color, query=query, auto=auto, **{**_NEW, **look})
        view.hulls[h._id] = h
        view.changed()
        return h

    def encircleBy(field, shape="ellipse", smallest=2, **look):
        """Draws one shape around each group of nodes that share a value of a node
        field, each in its own color: encircleBy(louvain_class), encircleBy(dept,
        "box"), encircleBy(dept, "blob", connect=true). Settings, given as
        name=value: label=true names each shape after its group's value
        (label="Group {}" puts the value in a text); the others (rotate,
        padding, connect, strokecolor, strokewidth, visible, labelpos,
        labelsize, labelshape, ...) are as in encircle. The shapes are live:
        when the field changes (say after clustering again) they follow, a new
        value gets a shape and a value that has gone loses its one. Returns the
        shapes (set a setting on all of them at once: shapes.labelsize = 1.5);
        removeConvexHulls() removes them.

        Arguments:
            field     the node field whose values make the groups
            shape     as in encircle (default "ellipse")
            smallest  the fewest members a group needs to get a shape (default 2)"""
        from .model import NODE, as_field
        f = as_field(session.graph, field, "encircleBy")
        if f.kind != NODE:
            raise GuessError("encircleBy needs a node field")
        label = look.pop("label", None)
        spec = next((g for g in view.hull_groups if g["field"] == f.name), None)
        if spec is None:
            spec = {"field": f.name, "shape": "ellipse", "smallest": int(smallest), "look": {}, "label": None,
                    "queries": [], "removed": []}
            view.hull_groups.append(spec)
        spec["smallest"] = int(smallest)
        if shape is not None:
            spec["shape"] = shape
        spec["look"].update(look)
        if label is not None:
            spec["label"] = label
        spec["removed"] = []
        before = list(view.hulls)
        hulls = _refresh_group(spec, restyle=True)
        view.changed()
        _earlier_note(before, hulls)
        return Hulls(hulls)

    def _group_label(spec, v):
        label = spec["label"]
        if label is True:
            return str(v)
        if isinstance(label, str) and "{}" in label:
            return label.format(v)
        return label or None

    def _refresh_group(spec, restyle=False):
        """Bring one encircleBy's shapes up to date; returns them, biggest group first."""
        from .model import as_field, group_by
        g = session.graph
        if spec["field"] not in g.node_schema:
            return []
        f = as_field(g, spec["field"], "encircleBy")
        groups = [grp for grp in sorted(group_by(f.elements(), f), key=len, reverse=True)
                  if len(grp) >= spec["smallest"] and f.get(grp[0]) not in (None, "")]
        by_query = {h._query: h for h in view.hulls.values() if h._query}
        out, keep = [], set()
        for grp in groups:
            v = f.get(grp[0])
            q = f"{spec['field']} == {v!r}"
            keep.add(q)
            if q in spec["removed"]:
                continue
            h = by_query.get(q)
            if h is None or restyle:
                n = len(spec["queries"])
                if q not in spec["queries"]:
                    spec["queries"].append(q)
                pal = colors.distinctColors(24)
                color = None if h is not None else f"{pal[n % len(pal)]},55"
                lb = _group_label(spec, v)
                h = _encircle(q, spec.get("shape", "ellipse"), color, True, **spec["look"], **({"label": lb} if lb else {}))
            out.append(h)
        for q in list(spec["queries"]):            # a value that has gone (or shrunk): its shape goes too
            if q not in keep:
                spec["queries"].remove(q)
                h = by_query.get(q)
                if h is not None:
                    view.hulls.pop(h._id, None)
        return out

    def _refresh_hull_groups():
        before = {(h._id, len(h._nodes)) for h in view.hulls.values()}
        for spec in view.hull_groups:
            _refresh_group(spec)
        if {(h._id, len(h._nodes)) for h in view.hulls.values()} != before:
            view.changed()
    session._refresh_hull_groups = _refresh_hull_groups

    def getConvexHull(number):
        """The shape with this number, to change it: getConvexHull(7).label =
        "Core".

        Arguments:
            number  the shape's number, as printed: <ellipse 7 ...>"""
        h = view.hulls.get(getattr(number, "_id", number))
        if h is None:
            raise GuessError(f"no shape {number} (shapes: {', '.join(map(str, view.hulls)) or 'none'})")
        return h

    def removeConvexHull(hull):
        """Removes one shape drawn by encircle.

        Arguments:
            hull  the shape, or its number (as printed: <ellipse 7 ...>)"""
        h = getConvexHull(hull)
        view.hulls.pop(h._id, None)
        for spec in view.hull_groups:               # an encircleBy shape stays gone
            if h._query in spec["queries"]:
                spec["removed"].append(h._query)
        view.changed()

    def removeConvexHulls(seq=None):
        """Removes shapes drawn by encircle and encircleBy.

        Arguments:
            seq  the shapes to remove (default: all of them)"""
        if seq is None:
            view.hulls.clear()
            view.hull_groups.clear()
        else:
            for h in seq:
                if getattr(h, "_id", h) in view.hulls:
                    removeConvexHull(h)
            # an encircleBy with none of its shapes left is over, not following the field any more
            left = {h._query for h in view.hulls.values() if h._query}
            view.hull_groups[:] = [s for s in view.hull_groups if left.intersection(s["queries"])]
        view.changed()

    def getConvexHulls():
        """getConvexHulls(): every shape drawn by encircle and encircleBy that
        is currently shown. Set a setting on all of them at once:
        getConvexHulls().labelsize = 10."""
        return Hulls(view.hulls.values())

    def _is_field(x):
        from .model import Field
        if isinstance(x, Field):
            return True
        g = session.graph
        return (isinstance(x, str) and g is not None and colors.parse(x) is None
                and (x in g.node_schema or x in g.edge_schema or any(k[1] == x for k in getattr(g, "lazy_fields", {}))))

    def make_legend(field=None, title=None, encoding="auto", order="auto", reverse=False):
        if field is not None:
            return session._field_legend(field, title, "auto", "Legend", encoding, order, reverse)
        if (encoding, order, reverse) != ("auto", "auto", False):
            raise GuessError("encoding=, order= and reverse= need a field: Legend(dept, encoding='shape')")
        lg = Legend(view, view.next_id())
        view.legends[lg._id] = lg
        view.changed()
        return lg
    make_legend.__name__ = "Legend"
    make_legend.__doc__ = Legend.__doc__

    def make_gradient(start=None, end=None, lo=0, hi=1, ticks=None, palette=None):
        if palette is not None:
            if start is not None:
                raise GuessError("GradientLegend takes start and end colors or palette=, not both")
            if end is not None:             # GradientLegend(palette="viridis", ...) given lo, hi by keyword
                raise GuessError("GradientLegend(palette=...) takes lo= and hi=, not end=")
            from . import scales
            sc = scales.get(palette)
            return _scale_legend(sc, lo, hi, ticks)
        if start is None:
            raise GuessError("GradientLegend(start, end, lo, hi), GradientLegend(palette=..., lo=, hi=) "
                            "or GradientLegend(field)")
        if _is_field(start):
            # GradientLegend(degree[, title]): the field's colors from its lowest to highest value
            return session._field_legend(start, end, "gradient", "GradientLegend")
        from . import scales
        sc = scales.find(start)
        if sc is not None and not sc.categorical:
            # GradientLegend("viridis", lo, hi[, ticks]): the positions shift by one
            lo_, hi_ = (0 if end is None else end), (1 if end is None else lo)
            ticks = hi if hi != 1 else ticks
            return _scale_legend(sc, lo_, hi_, ticks)
        if end is None:
            raise GuessError("GradientLegend(start, end, lo, hi), GradientLegend(palette=..., lo=, hi=) "
                             "or GradientLegend(field)")
        lg = GradientLegend(view, view.next_id(), start, end, lo, hi, ticks)
        view.legends[lg._id] = lg
        view.changed()
        return lg
    def _scale_legend(sc, lo, hi, ticks):
        if sc.categorical:
            raise GuessError(f"{sc.name} is a categorical scale; a gradient legend needs a sequential "
                             "or diverging one")
        stops = [sc.at(i / 16) for i in range(17)]
        lg = GradientLegend(view, view.next_id(), stops[0], stops[-1], lo, hi, ticks)
        lg._ramp["stops"] = [[round(i / 16, 4), colors.to_rgba_int(c)[0]] for i, c in enumerate(stops)]
        lg._ramp["title"] = sc.label
        view.legends[lg._id] = lg
        view.changed()
        return lg

    make_gradient.__name__ = "GradientLegend"
    make_gradient.__doc__ = GradientLegend.__doc__

    def setDisplayBackground(color):
        """Sets the display's background color. Only the graph changes: labels and
        default colors switch to suit a light or dark background, while the
        console and toolbar keep the app's theme.

        Arguments:
            color  the color, or None to go back to the theme's (white, or dark in
                   dark mode)"""
        view.background = None if color is None else colors.normalize(color)
        view.changed()

    def getDisplayBackground():
        """The display background color, or None when it follows the light/dark theme."""
        return view.background

    def setBackgroundImage(source, x=0, y=0):
        """Shows an image behind the graph.

        Arguments:
            source  a file you opened, or a URL
            x       where its left edge goes, in graph coordinates (default 0)
            y       where its top edge goes, in graph coordinates (default 0)"""
        url = source
        if os.path.exists(source):
            url = _data_url(source)
        view.image = {"url": url, "x": float(x), "y": float(y)}
        view.changed()

    def removeBackgroundImage():
        """Remove the background image set with setBackgroundImage."""
        view.image = None
        view.changed()

    def overrideArrowLength(length):
        """Fixes the arrowhead length for all directed edges.

        Arguments:
            length  the length in graph units, or None to go back to the default"""
        view.arrow["length"] = None if length is None else float(length)
        view.changed()

    def overrideArrowWidth(width):
        """Fixes the arrowhead width for all directed edges.

        Arguments:
            width  the width in graph units, or None to go back to the default"""
        view.arrow["width"] = None if width is None else float(width)
        view.changed()

    def curvedEdges(on=True):
        """Draws every edge as a circular arc. Directed edges run clockwise from
        source to target, as in Gephi's preview, so a->b and b->a separate and
        direction reads without arrows. Undirected edges have no direction to
        show: up to 150 edges, each bows to whichever side crosses fewer edges
        and nodes; on bigger graphs they all bow the same way on screen (drawn
        left to right), so a hub's edges mirror rather than spin.

        Arguments:
            on  true for arcs, false for straight lines, or the curvature k from
                0 to 2: the arc radius is edge length / k (default 1.2, as in
                Gephi; 2 gives semicircles)"""
        if isinstance(on, bool) or on is None:
            view.curvature = DEFAULT_CURVATURE if on else 0.0
        else:
            c = float(on)
            if not 0 <= c <= 2:
                raise GuessError("curvature should be between 0 (straight) and 2 (semicircles)")
            view.curvature = c
        view.changed()

    def setEdgeColorMode(mode="original"):
        """Sets which color each edge is drawn in, as in Gephi's preview.

        Arguments:
            mode  "original" (the default): the edge's own color field; "mixed":
                  the blend of its endpoints' colors; "source" or "target": that
                  endpoint's color

        Example: setEdgeColorMode("mixed")"""
        mode = str(mode).lower()
        if mode not in ("original", "source", "target", "mixed"):
            raise GuessError('edge color mode is "original", "source", "target" or "mixed"')
        view.edge_color = mode
        view.changed()

    def directedEdges(style="taper"):
        """Sets how directed edges show which way they go. Holten and van Wijk's
        user study (CHI 2009) found tapered edges were read fastest and most
        accurately, dark-to-light next, and standard arrows among the worst, and
        that adding a second cue did not help, so the default uses the taper
        alone. An edge's own arrowhead or linestyle still applies: dashed, dotted
        and similar styles keep an arrowhead, since they cannot show direction.

        Arguments:
            style  "taper" (the default): wide at the source, narrowing to a point
                   at the target, with no arrowhead; "fade": dark at the source,
                   light at the target; "arrow": a line with an arrowhead at the
                   target"""
        s = str(style).lower()
        s = {"tapered": "taper", "arrows": "arrow", "arrowhead": "arrow", "arrowheads": "arrow",
             "intensity": "fade", "dark-to-light": "fade"}.get(s, s)
        if s not in ("taper", "fade", "arrow"):
            raise GuessError('directedEdges takes "taper", "fade" or "arrow"')
        view.directed = s
        view.changed()

    def labelOutlines(on=True):
        """Draws a halo in the background color around labels so they stay readable
        over edges.

        Arguments:
            on  true draws the halo, false turns it off"""
        view.labels["outline"] = bool(on)
        view.changed()

    def labelFont(family=None, weight=None):
        """Draws labels (and drawText) in another font. labelFont() goes back to the
        default (Helvetica).

        Arguments:
            family  a font installed on this computer or loaded by the page, with
                    fallbacks after commas ("Avenir, Helvetica, sans-serif");
                    generic names serif, sans-serif and monospace always work
            weight  "normal", "bold" or a number from 100 to 900

        Example: labelFont("Georgia")"""
        if family is not None:
            family = str(family).strip()
            if not family or any(ch in family for ch in ';{}<>"\\'):
                raise GuessError('labelFont takes a font name, e.g. labelFont("Georgia") or labelFont("Menlo, monospace")')
        if weight is not None:
            weight = str(weight).strip().lower()
            if weight not in ("normal", "bold") and not (weight.isdigit() and 100 <= int(weight) <= 900):
                raise GuessError('weight is "normal", "bold" or a number from 100 to 900')
        view.labels["font"] = family
        view.labels["weight"] = weight
        view.changed()

    def listFonts(*names):
        """listFonts() lists the fonts on this computer that labelFont can use,
        from a list of common ones (system, web-safe and popular free fonts):
        a browser can't list every installed font, so each is checked by
        measuring sample text against the generic fallbacks. listFonts("Fira
        Code", "Lato") checks just these. The generic names serif,
        sans-serif and monospace always work and are not listed."""
        from .fontcheck import available_fonts
        return available_fonts([str(n) for n in names] or None)

    def raiseChanged(on=True):
        """Draws a node or edge on top of the others once its appearance changes
        (color, size, shape, label, visibility), so what you just changed isn't
        hidden under its neighbors; edges stay under nodes. On by default.

        Arguments:
            on  true raises changed elements, false keeps the drawing order fixed"""
        view.raise_changed = bool(on)
        view.changed()

    def hoverFields(*fields, nodes=None, edges=None):
        """Sets the fields the tooltip shows as soon as the pointer is on a node or
        edge; by default it shows only the label. Waiting a moment shows every
        field. hoverFields() goes back to labels only. View → Labels and
        tooltips → Hover fields… picks them from a list.

        Arguments:
            nodes  a list of node fields for nodes' tooltips (for a field both
                   kinds have, such as color)
            edges  a list of edge fields for edges' tooltips

        Fields named first, as in hoverFields(dept, degree), go to nodes'
        tooltips if they are node fields and to edges' if edge fields; a kind
        you don't mention keeps its fields."""
        from .model import EDGE, NODE, as_field
        g = session.graph
        new = {}
        for f in fields:
            fld = as_field(g, f, "hoverFields")
            new.setdefault("n" if fld.kind == NODE else "e", []).append(fld.name)
        for key, kind, given in (("n", NODE, nodes), ("e", EDGE, edges)):
            if given is not None:
                if isinstance(given, str) or not hasattr(given, "__iter__"):
                    given = [given]
                new[key] = [as_field(g, f, "hoverFields", kinds=(kind,)).name for f in given]
        if not fields and nodes is None and edges is None:
            new = {"n": [], "e": []}
        for key, names in new.items():
            view.hover_fields[key] = list(dict.fromkeys(names))
        view.changed()

    def edgeLabelsAlong(on=True):
        """Turns edge labels to run along their edges (kept upright, so they read
        left to right).

        Arguments:
            on  true runs them along their edges, false keeps them horizontal (the
                default)"""
        view.labels["along"] = bool(on)
        view.changed()

    def excentricLens(on=True, radius=None, autoSize=None, maxLabels=None):
        """Turns on the lens tool (the toolbar's Lens): a circle that follows the
        pointer and lists the labels of the nodes under it beside it, each joined
        to its node by a line (excentric labeling). The wheel resizes it,
        Shift+wheel scrolls long lists; a click pins it, and then clicking a
        label selects its node (Shift: add or remove), "Select" takes everything
        under the lens, and the color bars filter the list. Settings not given
        keep their values.

        Arguments:
            on         true turns it on, false off
            radius     the lens radius, in pixels
            autoSize   true sizes the lens to the density under it
            maxLabels  the most labels listed on each side"""
        msg = {"type": "lens", "on": bool(on)}
        if radius is not None:
            msg["radius"] = float(radius)
        if autoSize is not None:
            msg["auto"] = bool(autoSize)
        if maxLabels is not None:
            msg["max"] = int(maxLabels)
        session.emit(msg)

    def fisheyeLens(on=True, distortion=None, radius=None, mode=None, sizes=None, focus=None):
        """Turns on a graphical fisheye (Sarkar & Brown 1992, as in Pajek's
        FishEye): nodes near the pointer spread apart, those farther away crowd
        together, edges and labels following them. Each node's distance from the
        focus, normalized by the radius, becomes (d+1)x/(dx+1) for distortion d.
        Display only: x and y, layouts and the selection don't change (a node
        dragged under the lens lands where it is dropped).

        Arguments:
            on          true turns it on, false off
            distortion  d, 0 or more (default 3)
            radius      in pixels (default 250); 0 distorts the whole view
            mode        "polar" (the default) distorts radially, "cartesian" along
                        x and y separately
            sizes       true grows nodes by the local magnification
            focus       a node or (x, y) to fix the focus there (default: it
                        follows the pointer)"""
        msg = {"type": "fisheye", "on": bool(on)}
        if distortion is not None:
            if float(distortion) < 0:
                raise GuessError("distortion should be 0 or more")
            msg["distortion"] = float(distortion)
        if radius is not None:
            if float(radius) < 0:
                raise GuessError("radius should be 0 (the whole view) or more pixels")
            msg["radius"] = float(radius)
        if mode is not None:
            m = str(mode).lower()
            if m not in ("polar", "cartesian"):
                raise GuessError('mode should be "polar" or "cartesian"')
            msg["mode"] = m
        if sizes is not None:
            msg["sizes"] = bool(sizes)
        if on:
            if focus is None:
                msg["focus"] = None
            elif isinstance(focus, Node):
                msg["focus"] = [float(focus.x) + float(focus.width) / 2, float(focus.y) + float(focus.height) / 2]
            else:
                try:
                    fx, fy = focus
                    msg["focus"] = [float(fx), float(fy)]
                except (TypeError, ValueError):
                    raise GuessError("focus should be a node or (x, y)")
        session.emit(msg)

    def labelPlacement(method="candidates"):
        """Chooses how labels with labelpos "outside" (and edge labels, which slide
        along their edge) find room. Both methods avoid other labels, nodes and
        edges.

        Arguments:
            method  "candidates" (the default) tries 16 positions around each
                    node, biggest nodes first, then re-places labels that still
                    collide; "particles" also searches further out, ring by ring,
                    and draws a leader line to labels it places away from their
                    node"""
        m = str(method).lower()
        if m not in ("candidates", "particles"):
            raise GuessError('method should be "candidates" or "particles"')
        view.labels["placement"] = m
        view.changed()

    def constantLabelSize(on=True, size=None):
        """Keeps labels the same size on screen as you zoom (they grow with the
        graph otherwise); each label appears once there is room for it and stays
        as you zoom further in, so zooming in reveals more labels. Labels inside
        nodes keep fitting their nodes.

        Arguments:
            on    true keeps them constant, false turns it off
            size  the size in pixels (default 10; a node's labelsize still scales
                  its own label)"""
        view.labels["screen"] = bool(on)
        if size is not None:
            if float(size) <= 0:
                raise GuessError("size is a label height in pixels, e.g. 14")
            view.labels["screenSize"] = float(size)
        view.changed()

    def optimizeLabels(seconds=2):
        """Moves node labels off edges, nodes and other labels where there is room
        nearby (right of the node is still preferred), by simulated annealing;
        edge labels slide along their edge. Labels at the default labelpos
        "right" become "outside" so they can move; other positions (left,
        above...) stay put. The result stays until the graph is replaced,
        labelPlacement changes or you run it again. Good before exporting a
        figure.

        Arguments:
            seconds  how long to search (default 2)"""
        g = session.graph
        if "labelpos" in g.node_schema:
            for n in g._nodes_list():
                if n.labelpos == "right":
                    n.labelpos = "outside"
        session.emit({"type": "labels", "op": "optimize", "ms": int(float(seconds) * 1000)})

    def autoPlaceLabels(on=True):
        """When labels are shown on a graph with up to 300 of them, places them to
        avoid overlaps automatically: a short optimizeLabels() search when they
        appear, after a layout and after a node drag. Labels at the default
        labelpos "right" may move; the field is not changed. Off while
        hideOverlappingLabels() is on. On by default.

        Arguments:
            on  true places them automatically, false leaves them where labelpos says"""
        view.labels["auto"] = bool(on)
        view.changed()

    def hideOverlappingLabels(on=True, by=None, padding=0):
        """Hides labels that would overlap another label, rechecked as you zoom.

        Arguments:
            on       true hides them, false shows all
            by       a node field: the nodes with the highest values keep their
                     labels, e.g. by=pagerank (the values when you run it;
                     default: bigger nodes win)
            padding  pixels kept free around each label (default 0)"""
        from .model import as_field
        pri = None
        if by is not None:
            f = as_field(session.graph, by)
            if f.kind != NODE:
                raise GuessError("hideOverlappingLabels(by=...) takes a node field")
            pri = []
            for n in session.graph._nodes_list():
                v = f.get(n)
                if isinstance(v, (int, float)) and not isinstance(v, bool) and v == v:
                    pri += [n._id, float(v)]
        if float(padding) < 0:
            raise GuessError("padding can't be negative")
        view.labels.update(cull=bool(on), by=pri, padding=float(padding))
        view.changed()

    def select(seq=None, edges=False):
        """Selects nodes on the display and binds them to `sel`, as a box, lasso or
        shift-click does; select() clears the selection. On the display:
        shift-drag draws a box, alt-drag a lasso, shift-click adds or removes one
        node.

        Arguments:
            seq    the nodes to select (edges select their endpoints; default:
                   none, clearing the selection)
            edges  true keeps edges selected as edges, as Edit mode does"""
        ids, eids, seen = [], [], set()
        for x in (elements_of(seq) if seq is not None else ()):
            if edges and isinstance(x, Edge):
                if ("e", x._id) not in seen:
                    seen.add(("e", x._id))
                    eids.append(x._id)
                continue
            for n in ((x,) if isinstance(x, Node) else (x._n1, x._n2) if isinstance(x, Edge) else ()):
                if n._id not in seen:
                    seen.add(n._id)
                    ids.append(n._id)
        session.set_selection(ids, eids)
        session.emit({"type": "select", "nodes": ids, "edges": eids} if eids else {"type": "select", "nodes": ids})
        return session.ns["sel"]

    def _look(old, color, width, dim, flag, on):
        """selectionStyle/hoverStyle settings: the old ones updated; all None = the default (None)."""
        if all(x is None for x in (color, width, dim, on)):
            return None
        st = dict(old or {})
        if color is not None:
            st["color"] = colors.to_rgba_int(color)[0]
        if width is not None:
            if float(width) <= 0:
                raise GuessError("width is the outline's width in pixels, e.g. 3")
            st["width"] = float(width)
        if dim is not None:
            d = 0.15 if dim is True else 1.0 if dim is False else float(dim)
            if not 0 <= d <= 1:
                raise GuessError("dim is the opacity of the rest, from 0 (hidden) to 1 (no fading)")
            st["dim"] = d
        if on is not None:
            st[flag] = bool(on)
        return st

    def selectionStyle(color=None, width=None, dim=None, hideLabels=None):
        """Sets how the selection shows (display only: no node or edge changes).
        Settings not given keep their values; selectionStyle() with none goes
        back to the default (a blue outline, nothing faded). For anything else,
        onSelect() runs your own code.

        Arguments:
            color       the outline color round selected nodes
            width       the outline width, in pixels
            dim         the opacity, 0-1, of everything not selected while
                        something is (true: 0.15); edges stay bright when both
                        ends are selected
            hideLabels  true hides the labels of nodes not selected"""
        view.sel_style = _look(view.sel_style, color, width, dim, "hideLabels", hideLabels)
        view.changed()

    def hoverStyle(color=None, width=None, dim=None, neighbors=None):
        """Sets how the highlight shows when you point at a node or edge (in the
        graph, or in the console, a table or a chart). Settings not given keep
        their values; hoverStyle() with none goes back to the default. Display
        only. vf.defaultNodeHighlights(false) turns the graph's hover highlight
        off.

        Arguments:
            color      the outline color of what you point at
            width      the outline width, in pixels
            dim        the opacity, 0-1, of everything else while something is
                       highlighted (true: 0.15)
            neighbors  false fades a node's own edges and neighbors too (they stay
                       bright by default)"""
        view.hover_style = _look(view.hover_style, color, width, dim, "neighbors", neighbors)
        view.changed()

    hook = {"fn": None, "made": []}      # onSelect: its function, and what it changed: (element, field, before, after)

    def _undo_hook():
        """Put back what the onSelect function changed, where nothing has changed it since."""
        for el, fname, before, after in reversed(hook["made"]):
            try:
                if getattr(el, fname) == after:
                    setattr(el, fname, before)
            except Exception:  # noqa: BLE001 - the element (or field) is gone
                pass
        hook["made"] = []

    def _run_hook(_ids=None):
        fn = hook["fn"]
        had = bool(hook["made"])
        _undo_hook()
        g = session.graph
        sel = session.ns.get("sel") or ()
        if fn is None or not sel:
            if had:
                session.flush()
            return
        chosen = {n._id for n in sel}
        elems = g._nodes_list() + g._edges_list()
        before = [dict(e._vals) for e in elems]
        try:
            fn(GSet(sel, "selection"), GSet((n for n in g._nodes_list() if n._id not in chosen), "not selected"))
        except Exception as e:  # noqa: BLE001 - the user's function: report, keep the selection
            session.emit({"type": "error", "text": f"onSelect: {type(e).__name__}: {e}", "summary": f"onSelect: {e}"})
        made = []
        for el, old in zip(elems, before):
            if el._vals != old:
                schema = g.node_schema if isinstance(el, Node) else g.edge_schema
                for fname in set(old) | set(el._vals):
                    if fname in schema and old.get(fname, schema[fname].default) != el._vals.get(fname, schema[fname].default):
                        made.append((el, fname, old.get(fname, schema[fname].default), el._vals.get(fname, schema[fname].default)))
        hook["made"] = made
        session.flush()

    def onSelect(fn=None):
        """Runs a function each time the selection changes. Whatever it changes
        (colors, sizes, labels, visibility...) is put back before the next run
        and when the selection is cleared, so it reads as a highlight:
            def look(sel, rest):
                sel.color = red
                rest.labelvisible = false
            onSelect(look)
        A value something else changed meanwhile is left alone. The changes
        aren't undo steps, but a session saved while something is selected keeps
        them. For outline colors and fading, selectionStyle() is faster.

        Arguments:
            fn  called as fn(sel, rest): sel the selected nodes, rest the others;
                None (or nothing) stops it and puts things back"""
        if fn is not None and not callable(fn):
            raise GuessError("onSelect takes a function of (sel, rest), e.g. def look(sel, rest): sel.color = red")
        hook["fn"] = fn
        _run_hook()

    session.select_hook = _run_hook
    session.set_selection([])

    collecting = {"name": None}

    LEGEND_SIDES = (None, "right", "left", "top", "bottom", "inside")

    def _export(fmt):
        def fn(filename=f"guess.{fmt}", legends=None):
            if legends not in LEGEND_SIDES:
                raise GuessError(f'export{fmt.upper()}: legends is "right", "left", "top", "bottom", "inside" '
                                 f"or None, not {legends!r}")
            # the display catches up first (it waits for animations too), so an
            # export inside a loop shows that step
            session.flush()
            msg = {"type": "export", "format": fmt, "name": os.path.basename(filename)}
            if legends:
                msg["legends"] = legends
            session.emit(msg)
            if fmt == "svg":
                _svg_without_app(filename)
        fn.__name__ = f"export{fmt.upper()}"
        if fmt in ("gif", "ps", "eps"):
            intro = ("(downloaded by the browser): an image of the current view inside the file. "
                     "For vector output use exportSVG or exportPDF.")
        else:
            intro = ("(downloaded by the browser, or added to the zip after startImages())."
                     + (" Vector: the whole graph, not just the visible area." if fmt in ("svg", "pdf") else "")
                     + (" A script run outside the app (python, Jupyter) writes a plain SVG itself, without"
                        " legends, hulls or drawings." if fmt == "svg" else ""))
        fn.__doc__ = (f"Saves the display as {fmt.upper()} {intro}\n\n"
                      "Arguments:\n"
                      f"    filename  the file to save (default guess.{fmt})\n"
                      '    legends   where the legends go: "right", "left", "top" or "bottom" puts\n'
                      "              them beside the graph so they never cover it, \"inside\" over\n"
                      "              its top-right corner, as on screen (default: left out)\n\n"
                      f'Example: export{fmt.upper()}("fig.{fmt}", legends="right")')
        return fn

    def _svg_without_app(filename):
        """A script run outside the app (python, Jupyter) has no browser to draw
        the picture: write a plain SVG from the fields instead."""
        if sys.platform != "emscripten" and not str(filename).lower().endswith(".zip"):
            from .tikz import write_svg
            with open(filename, "w", encoding="utf-8") as fh:
                fh.write(write_svg(session.graph, view))
            note(f"wrote {filename} (drawn without the app: no legends, hulls or drawings)")

    FIGURE_FORMATS = {"pdf": "pdf", "svg": "svg", "png": "png", "jpg": "jpg", "jpeg": "jpg"}
    POINTS_PER = {"in": 72, "cm": 72 / 2.54, "mm": 72 / 25.4, "pt": 1, "px": 0.75}

    def _figure(what, width, height, units, legends, fontsize, background):
        """figure() and printFigure()'s settings, checked, with sizes in points."""
        if units not in POINTS_PER:
            raise GuessError(f'{what}: units is "in", "cm", "mm", "pt" or "px", not {units!r}')
        if legends not in LEGEND_SIDES:
            raise GuessError(f'{what}: legends is "right", "left", "top", "bottom", "inside" or None, not {legends!r}')
        out = {}
        for name, v in (("width", width), ("height", height)):
            if v is not None:
                if not isinstance(v, (int, float)) or v <= 0:
                    raise GuessError(f"{what}: {name} is a positive number (in {units}), not {v!r}")
                out[name] = float(v) * POINTS_PER[units]
        if fontsize is not None:
            if not isinstance(fontsize, (int, float)) or fontsize <= 0:
                raise GuessError(f"{what}: fontsize is the legends' text size in points, not {fontsize!r}")
            out["fontsize"] = float(fontsize)
        elif "width" in out or "height" in out:
            out["fontsize"] = 8.0
        if legends:
            out["legends"] = legends
        if background is not None:
            if str(background).lower() in ("none", "transparent"):
                out["background"] = "none"
            else:
                rgb = colors.parse(background)
                if rgb is None:
                    raise GuessError(f"{what}: background is a color, \"none\" or None (as on screen), not {background!r}")
                out["background"] = "#%02x%02x%02x" % tuple(rgb[:3])
        return out

    def figure(filename="figure.pdf", width=None, height=None, units="in", dpi=300, legends=None,
               fontsize=None, background=None):
        """Saves the whole graph as a figure for a paper: PDF or SVG (vector) or PNG
        or JPEG, by the file's ending. Labels and legends take colors that suit
        the background. File → Export → Figure… sets all of this in a dialog.
            figure("fig1.pdf", width=8.5, units="cm", legends="right")
            figure("fig1.png", width=3.5, dpi=600, legends="bottom", background="white")

        Arguments:
            filename    the file to save; its ending (.pdf, .svg, .png, .jpg) sets
                        the format
            width       the printed width, in units; with height too, the figure
                        fits inside both, keeping its shape (default: one point per
                        unit of the graph)
            height      the printed height, in units
            units       "in", "cm", "mm", "pt" or "px"
            dpi         dots per inch for PNG and JPEG (default 300)
            legends     "right", "left", "top" or "bottom" puts the legends beside
                        the graph, "inside" over its top-right corner (default:
                        left out)
            fontsize    the legends' text size in points (default 8 when a size is
                        given)
            background  "white", "black" (any color), or "none" for transparent
                        PNG and SVG (default: the display's)"""
        name = os.path.basename(str(filename))
        base = name[:-4] if name.lower().endswith(".zip") else name     # "fig.pdf.zip": a zipped PDF
        fmt = FIGURE_FORMATS.get(os.path.splitext(base)[1].lower().lstrip("."))
        if fmt is None:
            raise GuessError(f"figure: the file name ends in .pdf, .svg, .png or .jpg (or one of those and .zip), not {name!r}")
        if not isinstance(dpi, (int, float)) or not 10 <= dpi <= 2400:
            raise GuessError(f"figure: dpi is a number from 10 to 2400, not {dpi!r}")
        opts = _figure("figure", width, height, units, legends, fontsize, background)
        session.flush()
        session.emit({"type": "export", "format": fmt, "name": name, "figure": {**opts, "dpi": dpi}})
        if fmt == "svg":
            _svg_without_app(filename)

    def printFigure(legends="inside", background=None):
        """Prints the whole graph (File → Print…, ⌘P); the system's print
        dialog picks the printer and paper, and the graph is scaled to fit the
        page.

        Arguments:
            legends     "inside" where they are on screen, "right", "left", "top"
                        or "bottom" beside the graph, or None to leave them out
            background  a color for the paper, e.g. "white" to save ink on a dark
                        display (setDisplayBackground(white) also switches label
                        colors to suit; default: the display's)"""
        opts = _figure("printFigure", None, None, "in", legends, None, background)
        session.flush()
        session.emit({"type": "export", "format": "print", "name": "print", "figure": opts})

    def startImages(filename="images.zip"):
        """Collects the images that exportPNG() and the other exports save into one
        zip file, downloaded by stopImages(), instead of downloading each:
            startImages('frames.zip')
            for t in range(1990, 2001):
                showTime(t, 'year', 1)
                exportPNG('year_%d.png' % t)
            stopImages()
        Each export shows the display as it is at that point in the script.
        Repeated names get -2, -3, ... added.

        Arguments:
            filename  the zip file's name (default images.zip)"""
        if collecting["name"]:
            raise GuessError(f"already collecting images for {collecting['name']} (call stopImages() first)")
        name = os.path.basename(str(filename)) or "images.zip"
        if not name.lower().endswith(".zip"):
            name = os.path.splitext(name)[0] + ".zip"
        collecting["name"] = name
        session.emit({"type": "images", "op": "start", "name": name})

    def stopImages():
        """Stop collecting images (see startImages) and download the zip."""
        if not collecting["name"]:
            raise GuessError("no images are being collected (use startImages)")
        collecting["name"] = None
        session.flush()
        session.emit({"type": "images", "op": "stop"})

    recording = {"on": False}

    def startMovie(fps=30, filename="guess.webm"):
        """Records the display (graph canvas) as a video until stopMovie():
        WebM, MP4 (where the browser can record it; else WebM) or an
        animated GIF (at most 25 frames a second, 800 pixels wide).
        Everything shown (layouts, morphs, edits, panning) is captured.

        Arguments:
            fps       frames per second (default 30)
            filename  the video's name, ending in .webm, .mp4 or .gif
                      (default guess.webm)"""
        name = os.path.basename(str(filename))
        if not name.lower().endswith((".webm", ".mp4", ".gif")):
            name = os.path.splitext(name)[0] + ".webm"
        recording["on"] = True
        session.emit({"type": "movie", "op": "start", "fps": int(fps), "name": name})

    def stopMovie():
        """Stop recording and download the video."""
        if not recording["on"]:
            raise GuessError("no movie is being recorded (use startMovie)")
        recording["on"] = False
        session.emit({"type": "movie", "op": "stop"})

    # ---- drawings: plain lines, text and shapes in graph coordinates ----------------
    def _line_style(style):
        style = str(style)
        if style not in ("solid", "dashed", "dotted"):
            raise GuessError('style is "solid", "dashed" or "dotted"')
        return style

    def _anchor(on):
        """on= a node, edge or shape: the drawing's coordinates are from its middle, and it moves with it."""
        if on is None:
            return None
        if isinstance(on, (list, tuple, GSet)) and len(on) == 1:
            on = on[0]
        if isinstance(on, Node):
            return ["n", on._id]
        if isinstance(on, Edge):
            return ["e", on._id]
        if isinstance(on, ConvexHull):
            return ["h", on._id]
        raise GuessError("on= is a node, an edge or a shape from encircle")

    def _add_drawing(rec, on=None):
        anchor = _anchor(on)
        if anchor:
            rec["on"] = anchor
        rec["i"] = view.next_id()
        view.drawings.append(rec)
        view.changed()
        return Drawing(view, rec["i"])

    def drawLine(x1, y1, x2, y2, color=None, width=1.5, style="solid", arrow=False, on=None):
        """Draws a line on the display, under the graph, in graph coordinates (the
        same as node x and y; a node's center is n.x + n.width/2, n.y +
        n.height/2). Returns the drawing (.remove(), .move(dx, dy), .color =
        ...).

        Arguments:
            x1        where the line starts: x
            y1        where the line starts: y
            x2        where it ends (the arrowhead's end): x
            y2        where it ends: y
            color     the line's color (default: the theme's text color)
            width     its width (default 1.5)
            style     "solid", "dashed" or "dotted"
            arrow     true puts an arrowhead at (x2, y2)
            on        a node (or a shape) to measure the points from its middle;
                      the drawing then moves with it

        Example: drawLine(0, 0, 100, 50, arrow=true)"""
        c, a = _ink(color)
        return _add_drawing({"k": "line", "x1": float(x1), "y1": float(y1), "x2": float(x2), "y2": float(y2),
                             "c": c, "a": a, "w": float(width), "st": _line_style(style), "ar": bool(arrow)}, on)

    def drawText(x, y=None, text=None, color=None, size=14, anchor="middle", on=None):
        """Writes text on the display in graph coordinates, above the graph. Given
        a node (or an edge, or a shape from encircle) instead of x and y, it pins
        a note just above the node (the middle of the edge) that moves with it.

        Arguments:
            x       the text's x, or the node, edge or shape to pin it to
            y       the text's y (graph coordinates), or the text when x is a node
            text    the text
            color   its color (default: the theme's text color)
            size    its size in graph units: it zooms with the graph (default 14)
            anchor  which part of the text sits at x: "start", "middle" or "end"
            on      a node (or a shape) to measure (x, y) from its middle; the
                    text then moves with it

        Example: drawText(0, -40, "Before"), drawText(v1, "hub")"""
        if anchor not in ("start", "middle", "end"):
            raise GuessError('anchor is "start", "middle" or "end"')
        if text is None and _anchorable(x):
            on, text = x, y
            n = on[0] if isinstance(on, (list, tuple, GSet)) else on
            x, y = 0.0, (-(n.height / 2) - float(size) * 0.8 if isinstance(n, Node)
                         else -float(size) * 0.8 if isinstance(n, Edge) else 0.0)
        if text is None or y is None:
            raise GuessError('drawText(x, y, "text") or drawText(node, "text")')
        c, a = _ink(color)
        return _add_drawing({"k": "text", "x": float(x), "y": float(y), "t": str(text), "c": c, "a": a,
                             "s": float(size), "an": anchor}, on)

    def _anchorable(x):
        return isinstance(x, (Node, Edge, ConvexHull)) or (isinstance(x, (list, tuple, GSet)) and len(x) == 1
                                                           and isinstance(x[0], (Node, Edge, ConvexHull)))

    def _shape(kind, geom, color, fill, lineWidth, style, on):
        c, a = _ink(color)
        f, fa = (None, 0.0) if fill is None else colors.to_rgba_int(colors.normalize(fill))
        return _add_drawing({"k": kind, **geom, "c": c, "a": a, "f": f, "fa": fa,
                             "w": float(lineWidth), "st": _line_style(style)}, on)

    def drawRect(x, y, w, h, color=None, fill=None, lineWidth=1.5, style="solid", on=None):
        """Draws a box with its top-left corner at (x, y) (graph coordinates),
        under the graph. Returns the drawing.

        Arguments:
            x          the top-left corner's x
            y          the top-left corner's y
            w          the width
            h          the height
            color      the outline color (default: the theme's text color)
            fill       a color to fill it, e.g. "255,200,0,60" for a translucent
                       one (default: not filled)
            lineWidth  the outline's width; 0 leaves it out (default 1.5)
            style      "solid", "dashed" or "dotted"
            on         a node (or a shape) to measure the points from its middle;
                       the drawing then moves with it"""
        return _shape("rect", {"x": float(x), "y": float(y), "ww": float(w), "hh": float(h)},
                      color, fill, lineWidth, style, on)

    def drawCircle(x, y, r, color=None, fill=None, lineWidth=1.5, style="solid", on=None):
        """Draws a circle (graph coordinates), under the graph. Returns the
        drawing.

        Arguments:
            x          the center's x
            y          the center's y
            r          the radius
            color      the outline color (default: the theme's text color)
            fill       a color to fill it (default: not filled)
            lineWidth  the outline's width; 0 leaves it out (default 1.5)
            style      "solid", "dashed" or "dotted"
            on         a node (or a shape) to measure the points from its middle;
                       the drawing then moves with it"""
        return _shape("circle", {"x": float(x), "y": float(y), "r": float(r)}, color, fill, lineWidth, style, on)

    def removeDrawing(d):
        """Removes one drawing (from drawLine, drawText, drawRect or drawCircle).

        Arguments:
            d  the drawing, or its number"""
        i = d._id if isinstance(d, Drawing) else int(d)
        view.drawings = [x for x in view.drawings if x["i"] != i]
        view.changed()

    def clearDrawings():
        """Remove every drawing made with drawLine, drawText, drawRect and drawCircle."""
        if view.drawings:
            view.drawings = []
            view.changed()

    def getDrawings():
        """The drawings on the display."""
        return [Drawing(view, d["i"]) for d in view.drawings]

    def getDrawing(number):
        """The drawing with this number, to change it: getDrawing(7).text = "hub".

        Arguments:
            number  the drawing's number, as printed: <drawing 7: ...>"""
        if not any(d["i"] == number for d in view.drawings):
            raise GuessError(f"no drawing {number} (drawings: {', '.join(str(d['i']) for d in view.drawings) or 'none'})")
        return Drawing(view, number)

    for fn in (drawLine, drawText, drawRect, drawCircle, removeDrawing, clearDrawings, getDrawings, getDrawing):
        reg(fn.__name__, fn)

    reg("figure", figure)
    reg("printFigure", printFigure)
    reg("startMovie", startMovie)
    reg("stopMovie", stopMovie)
    reg("startImages", startImages)
    reg("stopImages", stopImages)

    for fmt in ("png", "jpg", "svg", "gif", "pdf", "ps", "eps"):
        f = _export(fmt)
        reg(f.__name__, f)

    for fn in (encircle, encircleBy, removeConvexHull, removeConvexHulls, getConvexHulls, getConvexHull,
               setDisplayBackground, getDisplayBackground, setBackgroundImage,
               removeBackgroundImage, overrideArrowLength, overrideArrowWidth, curvedEdges,
               setEdgeColorMode, directedEdges, labelOutlines, labelFont, listFonts, hideOverlappingLabels, edgeLabelsAlong, raiseChanged, hoverFields,
               labelPlacement, constantLabelSize, optimizeLabels, autoPlaceLabels, selectionStyle, hoverStyle, onSelect, excentricLens, fisheyeLens, select):
        reg(fn.__name__, fn)
    # Legend()/GradientLegend() are constructors: don't auto-call on a bare name
    session._bind("Legend", make_legend, kind="command")
    session._bind("GradientLegend", make_gradient, kind="command")
