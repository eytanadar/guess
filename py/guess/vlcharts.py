"""Altair (Vega-Lite) charts in the dock, linked to the graph.

    import altair as alt          # or just use alt.…: it's imported on first use
    alt.Chart(nodeData("degree", "dept")).mark_point().encode(x="degree", y="dept")

A cell whose value is an Altair chart shows it in the dock; showChart(chart)
does the same from a script. nodeData()/edgeData() give the rows for a chart:
one per node (edge), carrying its id in `_node` (`_edge`), so marks for single
elements link to them. Marks that summarize many (a bar of count() by dept,
a bin) link through a query built from the fields they're grouped by.
"""
from .model import EDGE, NODE, Edge, Field, GuessError, Node, elements_of, field_ref

# Vega-Lite types for GUESS field types
_VL_TYPE = {"INTEGER": "quantitative", "DOUBLE": "quantitative", "BOOLEAN": "nominal", "VARCHAR": "nominal"}
# display plumbing left out of nodeData() unless asked for
_PLUMBING = {"x", "y", "visible", "strokecolor", "labelcolor", "fixed", "style", "width", "height", "image",
             "labelvisible", "labelsize", "labelpos", "node1", "node2", "source", "destination", "label"}


class GraphData(dict):
    """Rows for an Altair chart ({"values": [...]}, which Altair takes as inline
    data). .rows is the list; .types the Vega-Lite type of each field, so
    shorthand like x="degree" knows degree is a number."""

    def __init__(self, rows, types, kind, others=(), call="nodeData", remake=None):
        super().__init__(values=rows)
        self._remake = remake
        self.rows = rows
        self.types = types
        self.kind = kind
        self.others = set(others)     # graph fields not in these rows (for a clear error)
        self.call = call

    def refresh(self):
        """Recompute the rows from the graph as it is now (live charts)."""
        if self._remake is not None:
            new = self._remake()
            self["values"] = self.rows = new.rows
            self.types = new.types

    def __repr__(self):
        cols = list(self.rows[0]) if self.rows else []
        return f"<{len(self.rows)} {'node' if self.kind == NODE else 'edge'} rows: {', '.join(cols)}>"


def _rows(g, kind, elems, fields):
    schema = g.node_schema if kind == NODE else g.edge_schema
    if not fields:
        fields = [name for name in schema if name not in _PLUMBING]
    names = []
    for f in fields:
        if isinstance(f, Field):
            names.append(f.name)
        elif isinstance(f, str):
            if f not in schema and f not in getattr(g, "lazy_fields", {}):
                from .model import as_field
                names.append(as_field(g, f).name)      # raises with "did you mean"
            else:
                names.append(f)
        else:
            raise GuessError(f"nodeData/edgeData take field names or fields, not {type(f).__name__}")
    from .model import as_field
    resolved = [as_field(g, n) for n in names]
    key = "_node" if kind == NODE else "_edge"
    rows = []
    for e in elems:
        r = {key: e._id, "name": e._name if kind == NODE else repr(e)}
        for f in resolved:
            v = f.get(e)
            r[f.name] = v if isinstance(v, (int, float, str, bool)) or v is None else str(v)
        rows.append(r)
    types = {"name": "nominal"}
    for f in resolved:
        types[f.name] = _VL_TYPE.get(f.type, "nominal")
    lazy = [name for (k, name) in getattr(g, "lazy_fields", {}) if k == ("node" if kind == NODE else "edge")]
    others = [n for n in [*schema, *lazy] if n not in types]
    return GraphData(rows, types, kind, others, "nodeData" if kind == NODE else "edgeData")


def _graph_datas(chart):
    """The GraphData rows anywhere in a chart (layers, concatenations, facets)."""
    out, todo, seen = [], [chart], set()
    while todo:
        c = todo.pop()
        if id(c) in seen:
            continue
        seen.add(id(c))
        d = getattr(c, "data", None)
        if isinstance(d, GraphData):
            out.append(d)
        for attr in ("layer", "hconcat", "vconcat", "concat"):
            v = getattr(c, attr, None)
            if isinstance(v, list):
                todo.extend(v)
        sp = getattr(c, "spec", None)
        if sp is not None and hasattr(sp, "to_dict"):
            todo.append(sp)
    return out


def _patch_altair(alt):
    """Shorthand on GraphData: Altair can only infer types from data frames, so
    give it the types from the graph's schema."""
    import altair.utils as au
    import altair.utils.core as core
    if getattr(core.parse_shorthand, "_guess", False):
        return
    orig = core.parse_shorthand

    def parse_shorthand(shorthand, data=None, *args, **kwargs):
        if isinstance(data, GraphData):
            out = orig(shorthand, None, *args, **kwargs)
            if "type" not in out and "field" in out and "aggregate" not in out:
                fld = str(out["field"])
                t = data.types.get(fld)
                if t:
                    out["type"] = t
                elif fld in data.others:
                    have = [repr(k) for k in data.types if k != "name"]
                    raise GuessError(f"{fld} isn't in the chart's data: add it, as in "
                                     f"{data.call}({', '.join(have + [repr(fld)])})")
            return out
        return orig(shorthand, data, *args, **kwargs)

    parse_shorthand._guess = True
    core.parse_shorthand = parse_shorthand
    au.parse_shorthand = parse_shorthand
    try:
        from altair.vegalite.v6.schema import channels
        channels.parse_shorthand = parse_shorthand
    except ImportError:   # another Altair major version: shorthand needs explicit types
        pass
    try:
        alt.data_transformers.disable_max_rows()     # graphs often have more than 5000 rows
    except Exception:   # noqa: BLE001
        pass


def is_altair(v):
    """An Altair chart (Chart, LayerChart, HConcatChart, …)."""
    t = type(v)
    return (t.__module__ or "").startswith("altair.") and t.__name__.endswith("Chart") and hasattr(v, "to_dict")


def _auto_title(spec):
    """A panel title from the encoding: "pagerank vs degree", "count by dept"."""
    enc = spec.get("encoding") or {}
    def name(ch):
        d = enc.get(ch)
        if not isinstance(d, dict):
            return None
        agg, f = d.get("aggregate"), d.get("field")
        if agg == "count":
            return "count"
        if agg and f:
            return f"{agg} of {f}"
        return f
    x, y = name("x"), name("y")
    if x and y:
        return f"{y} by {x}" if enc["y"].get("aggregate") or enc["x"].get("aggregate") == "count" else f"{y} vs {x}"
    return x or y or "Chart"


def _fill_types(spec, types):
    """Any encoding field still without a type gets one from the graph schema."""
    if isinstance(spec, dict):
        enc = spec.get("encoding")
        if isinstance(enc, dict):
            for ch in enc.values():
                for d in (ch if isinstance(ch, list) else [ch]):
                    if isinstance(d, dict) and "field" in d and "type" not in d and "aggregate" not in d:
                        t = types.get(str(d["field"]))
                        if t:
                            d["type"] = t
        for v in spec.values():
            _fill_types(v, types)
    elif isinstance(spec, list):
        for v in spec:
            _fill_types(v, types)


def install(session):
    count = [0]

    def nodeData(*args):
        """nodeData(field, ...) or nodeData(nodes, field, ...): one row per node
        for an Altair chart, with `name`, the fields given (all data fields when
        none are) and `_node`, the node's id, which links each mark to its node.
        alt.Chart(nodeData("degree", "dept")).mark_point().encode(x="degree", y="dept")"""
        nodes = None
        if args and not isinstance(args[0], (str, Field)):
            nodes, args = args[0], args[1:]
        fixed = None if nodes is None else [x for x in elements_of(nodes) if isinstance(x, Node)]

        def make():
            gr = session.graph
            elems = gr._nodes_list() if fixed is None else [n for n in fixed if gr._nodes.get(n._name) is n]
            return _rows(gr, NODE, elems, list(args))
        d = make()
        d._remake = make
        return d

    def edgeData(*args):
        """edgeData(field, ...) or edgeData(edges, field, ...): one row per edge
        (`name` is "a-b"), with `_edge`, the edge's id, for linking."""
        edges = None
        if args and not isinstance(args[0], (str, Field)):
            edges, args = args[0], args[1:]
        fixed = None if edges is None else [x for x in elements_of(edges) if isinstance(x, Edge)]

        def make():
            gr = session.graph
            elems = gr._edges_list() if fixed is None else [e for e in fixed if e._id in gr._edges]
            return _rows(gr, EDGE, elems, list(args))
        d = make()
        d._remake = make
        return d

    def showChart(chart, title=None, inline=False):
        """Show an Altair chart in the dock (a cell whose value is a chart does
        this by itself). Hovering a mark highlights its nodes, clicking
        selects them, right-click opens the element menu; interval selections
        (brushes) select what they cover.

        Arguments:
            chart   an Altair chart
            title   the panel's title (default: the chart's own title, or one
                    made from its fields)
            inline  true draws it in the console under the cell instead (as
                    chart >> inline)"""
        if not is_altair(chart):
            raise GuessError("showChart needs an Altair chart (alt.Chart(...))")
        import altair as alt
        _patch_altair(alt)
        if session._refreshing is not None:
            for d in _graph_datas(chart):
                d.refresh()
        spec = chart.to_dict()
        g = session.graph
        types = {}
        for kind, schema in ((NODE, g.node_schema), (EDGE, g.edge_schema)):
            for name, f in schema.items():
                types.setdefault(name, _VL_TYPE.get(f.type, "nominal"))
        _fill_types(spec, types)
        if title is None:
            t = spec.get("title")
            title = t if isinstance(t, str) else (t.get("text") if isinstance(t, dict) else None) or _auto_title(spec)
            if isinstance(title, list):
                title = " ".join(map(str, title))
        emit(spec, title, inline)
        return None

    def emit(spec, title, inline=False):
        """Send a Vega or Vega-Lite spec to the dock (a live chart keeps its panel)."""
        g = session.graph
        cell = session.running_cell
        count[0] += 1
        if session._refreshing is not None:
            cid = session._refreshing               # a live chart recomputing: same panel
        else:
            # the same cell re-run (Run again, a watched cell) updates its chart in place
            cid = f"vega:{cell}:{session.chart_seq}" if cell is not None else f"vega:x{count[0]}"
            session.chart_seq += 1
        msg = {"type": "vega", "id": cid, "title": str(title), "spec": spec, "cell": cell,
               "fields": {"n": list(g.node_schema), "e": list(g.edge_schema)}}
        if inline:
            msg["inline"] = True
        session.chart_out(msg)

    session.vega_out = emit           # for formats that draw (x >> heatmap)

    def wordCloud(field, count=80, stopwords=None, minLength=3):
        """Show the most frequent words in a text field as a word cloud in the
        dock (as Gephi's Word Cloud plugin), sized by how many times each
        occurs. Hovering a word lights up the nodes (or edges) whose text
        contains it; clicking selects them. Common English words are left
        out.

        Arguments:
            field      a node or edge text field
            count      how many words to show
            stopwords  more words to leave out, a list
            minLength  the shortest word kept, in letters"""
        import re
        from .builders import STOPWORDS
        from .model import as_field
        f = as_field(session.graph, field, "wordCloud")
        stop = STOPWORDS | {str(w).lower() for w in (stopwords or [])}
        counts, where = {}, {}
        for x in f.elements():
            v = f.get(x)
            if v is None:
                continue
            for w in re.findall(r"[^\W\d_][\w'-]*", str(v).lower()):
                w = w.strip("'-")
                if len(w) < int(minLength) or w in stop:
                    continue
                counts[w] = counts.get(w, 0) + 1
                where.setdefault(w, []).append(x._id)
        if not counts:
            raise GuessError(f"field '{f.name}' has no words to show")
        words = sorted(counts, key=lambda w: (-counts[w], w))[:max(1, int(count))]
        key = "_nodes" if f.kind == NODE else "_edges"
        rows = [{"text": w, "count": counts[w], "angle": (0, 0, -30, 0, 30)[i % 5],
                 key: sorted(set(where[w]))[:5000]} for i, w in enumerate(words)]
        from . import colors
        palette = ["#" + "".join(f"{int(c):02x}" for c in str(rgb).split(",")[:3])
                   for rgb in colors.distinctColors(min(len(words), 12))]
        spec = {
            "$schema": "https://vega.github.io/schema/vega/v6.json",
            "width": 520, "height": 320, "padding": 4, "autosize": "pad",
            "data": [{"name": "table", "values": rows}],
            "scales": [{"name": "color", "type": "ordinal", "domain": {"data": "table", "field": "text"},
                        "range": palette}],
            "marks": [{
                "type": "text", "from": {"data": "table"},
                "encode": {
                    "enter": {"text": {"field": "text"}, "align": {"value": "center"},
                              "baseline": {"value": "alphabetic"}, "fill": {"scale": "color", "field": "text"},
                              "cursor": {"value": "pointer"},
                              "tooltip": {"signal": "datum.text + ': ' + datum.count"}},
                    "update": {"fillOpacity": {"value": 1}},
                    "hover": {"fillOpacity": {"value": 0.6}},
                },
                "transform": [{"type": "wordcloud", "size": [{"signal": "width"}, {"signal": "height"}], "text": {"field": "text"},
                               "rotate": {"field": "datum.angle"}, "font": "Helvetica Neue, Arial, sans-serif",
                               "fontSize": {"field": "datum.count"}, "fontWeight": "bold",
                               "fontSizeRange": [11, 54], "padding": 2}],
            }],
        }
        emit(spec, f"words in {f.name}")
        return None

    def _node_table(fields, call, most, cap):
        """Rows for plotParallel/plotScatterMatrix: numeric node fields (a default
        handful when none are given), at most `cap` nodes (a fixed random sample)."""
        import random
        from . import colors
        from .model import as_field
        g = session.graph
        if not fields:
            fields = [n for n, f in g.node_schema.items()
                      if f.type in ("INTEGER", "DOUBLE") and n not in _PLUMBING and n != "strokewidth"][:most]
        fs = [as_field(g, f, call, (NODE,)) for f in fields]
        if len(fs) < 2:
            raise GuessError(f"{call} needs two or more numeric node fields, as in {call}(degree, pagerank)")
        for f in fs:
            if f.type not in ("INTEGER", "DOUBLE"):
                raise GuessError(f"{call}: '{f.name}' isn't a numeric field")
        nodes = [n for n in g._nodes_list()
                 if all(isinstance(f.get(n), (int, float)) and not isinstance(f.get(n), bool) for f in fs)]
        total = len(nodes)
        if total > cap:
            keep = set(random.Random(0).sample(range(total), cap))
            nodes = [n for i, n in enumerate(nodes) if i in keep]
        if not nodes:
            raise GuessError(f"{call}: no node has numbers in all of {', '.join(f.name for f in fs)}")
        rows = [{"_node": n._id, "name": n._name, "_color": "#%06x" % colors.to_rgba_int(n.color, (150, 150, 170, 255))[0],
                 **{f.name: f.get(n) for f in fs}} for n in nodes]
        note = f" ({cap} of {total} nodes)" if total > cap else ""
        return fs, rows, note


    def plotParallel(*fields, color=None, title=None):
        """Draw parallel coordinates in the dock: one line per node across an
        axis per numeric node field given (default: the graph's numeric
        fields, up to 6), each axis scaled to its own min–max (labeled in real
        values). Dragging along an axis draws a box that selects the nodes in
        that range and grays the other lines; drag the box to move it, and
        boxes on several axes must all hold (double-click clears one).
        Pointing at a line highlights its node. Draws at most 1000 nodes (a
        random sample); a brush still selects every matching node.

        Arguments:
            color  a node field to color the lines by (default: each node's
                   own color)
            title  the chart's title

        Example: plotParallel(degree, pagerank, betweenness)"""
        fs, rows, note = _node_table(fields, "plotParallel", 6, 1000)
        col = {"field": "_color", "type": "nominal", "scale": None, "legend": None}
        if color is not None:                # color by a field instead of the nodes' own colors
            from .model import as_field
            cf = as_field(session.graph, color, "color=", (NODE,))
            by = {n._id: cf.get(n) for n in session.graph._nodes_list()}
            for r in rows:
                v = by.get(r["_node"])
                r[cf.name] = v if isinstance(v, (int, float, str, bool)) or v is None else str(v)
            col = {"field": cf.name, "type": _VL_TYPE.get(cf.type, "nominal")}
        span = {}
        for f in fs:
            vals = [r[f.name] for r in rows]
            lo, hi = min(vals), max(vals)
            span[f.name] = lo, (hi if hi > lo else lo + 1)
        for r in rows:
            for f in fs:
                lo, hi = span[f.name]
                r["_n_" + f.name] = (r[f.name] - lo) / (hi - lo)
        # a line stays colored while it passes through every axis's box
        inside = " && ".join(f"(!length(data('axis{i}_store')) || vlSelectionTest('axis{i}_store', datum))"
                             for i in range(len(fs)))
        tip = [{"field": "name", "type": "nominal"}] + [{"field": f.name, "type": "quantitative"} for f in fs]
        # [axis0, lines0, axis1, ...]: each axis in its own narrow strip (so its box covers
        # only that axis), lines drawn past their view's edges to meet the axes' centers
        AX = 24
        L = max(50, 200 // max(1, len(fs) - 1))
        reach = AX / 2 / L
        views = []
        for i, f in enumerate(fs):
            lo, hi = span[f.name]
            views.append({"width": AX, "height": 300, "layer": [{
                "mark": {"type": "tick", "orient": "horizontal", "color": "#888", "size": 8},
                "params": [{"name": f"axis{i}", "select": {"type": "interval", "encodings": ["y"],
                                                           "translate": True, "zoom": False}}],
                "encoding": {"x": {"datum": 0.5, "type": "quantitative", "scale": {"domain": [0, 1]}, "axis": None},
                             "y": {"field": f.name, "type": "quantitative", "scale": {"domain": [lo, hi], "nice": False, "zero": False},
                                   "axis": {"title": f.name, "titleAngle": 0, "titleY": -10, "titleX": 0,
                                            "titleAlign": "center", "grid": False, "offset": -AX / 2}}}}]})
            if i == len(fs) - 1:
                break
            views.append({"width": L, "height": 300, "mark": {"type": "rule", "strokeWidth": 1},
                          "encoding": {"x": {"datum": -reach, "type": "quantitative", "scale": {"domain": [0, 1]}, "axis": None},
                                       "x2": {"datum": 1 + reach},
                                       "y": {"field": "_n_" + f.name, "type": "quantitative", "scale": {"domain": [0, 1]}, "axis": None},
                                       "y2": {"field": "_n_" + fs[i + 1].name}, "tooltip": tip,
                                       "color": {"condition": {"test": inside, **col}, "value": "#bbb"},
                                       "strokeOpacity": {"condition": {"test": inside, "value": 0.7}, "value": 0.15}}})
        spec = {"$schema": "https://vega.github.io/schema/vega-lite/v6.json", "data": {"values": rows},
                "hconcat": views, "spacing": 0, "bounds": "flush", "config": {"view": {"stroke": None}}}
        emit(spec, title or "Parallel coordinates" + note)

    def plotScatterMatrix(*fields, title=None):
        """Show a scatter plot for every pair of the numeric node fields given
        (default: the graph's numeric fields, up to 4), one dot per node in
        its color. Dragging a box in any cell selects the nodes in it and
        grays the others in every cell (double-click clears). Draws at most
        8000 dots in all (a random sample of nodes); a brush still selects
        every matching node.

        Arguments:
            title  the chart's title

        Example: plotScatterMatrix(degree, pagerank, betweenness)"""
        fs = fields or ()
        n = len(fs) if fs else 4
        fs, rows, note = _node_table(fs, "plotScatterMatrix", 4, max(100, 8000 // (n * n)))
        names = [f.name for f in fs]
        col = {"field": "_color", "type": "nominal", "scale": None, "legend": None}
        spec = {"$schema": "https://vega.github.io/schema/vega-lite/v6.json", "data": {"values": rows},
                "repeat": {"row": names, "column": names[::-1]},
                "spec": {"width": max(60, 180 // len(fs)), "height": max(60, 180 // len(fs)), "mark": {"type": "point", "filled": True, "size": 18},
                         "params": [{"name": "brush", "select": {"type": "interval", "resolve": "global"}}],
                         "encoding": {"x": {"field": {"repeat": "column"}, "type": "quantitative", "scale": {"zero": False}},
                                      "y": {"field": {"repeat": "row"}, "type": "quantitative", "scale": {"zero": False}},
                                      "color": {"condition": {"param": "brush", **col}, "value": "#bbb"},
                                      "tooltip": [{"field": "name", "type": "nominal"}] + [{"field": m, "type": "quantitative"} for m in names]}}}
        emit(spec, title or "Scatter matrix" + note)

    def plotUpset(*sets, max=40, title=None):
        """Draw an UpSet plot in the dock: how many nodes (or edges) have each
        exact combination of sets. Each set given is an item of a list field
        (plotUpset(fruit): one set per fruit), a field of overlapping groups
        such as cpm_classes ("0;2": one set per group), a true/false field, or
        a query or set of elements (plotUpset(fruit, degree > 5)). Bars on top
        count each combination (largest first); the dots below show which
        sets make it up; bars beside count each set. Pointing at a bar or a
        column of dots highlights its elements, clicking selects them
        (shift-click adds), right-click gives the selection menu. Elements in
        none of the sets aren't counted.

        Arguments:
            max    the most combinations to show
            title  the chart's title"""
        from .model import LIST, BOOL, GSet, as_field
        g = session.graph
        if not sets:
            raise GuessError("plotUpset needs sets: a list field (plotUpset(fruit)), true/false fields, "
                             "or queries (plotUpset(dept == 'dept1', degree > 5))")
        # each set: (name, kind, test(element) -> bool, query when in, query when out)
        parts, kinds = [], set()
        for i, a in enumerate(sets):
            if isinstance(a, str) and not isinstance(a, GSet):
                a = as_field(g, a, "plotUpset")
            if isinstance(a, Field):
                q = field_ref(g, a.kind, a.name)
                kinds.add(a.kind)
                if a.type == LIST:
                    counts = {}
                    for e in a.elements():
                        for item in a.get(e) or ():
                            counts[item] = counts.get(item, 0) + 1
                    for item in sorted(counts, key=lambda x: (-counts[x], str(x))):
                        parts.append((str(item), (lambda e, f=a, it=item: it in (f.get(e) or ())),
                                      f"{q} == {item!r}", f"{q} != {item!r}"))
                elif a.type == BOOL:
                    parts.append((a.name, (lambda e, f=a: f.get(e) is True), f"{q} == true", f"{q} != true"))
                elif any(isinstance(a.get(e), str) and ";" in a.get(e) for e in a.elements()):
                    # overlapping memberships ("0;2": cpm_classes, bigclam_classes, ...): one set per group
                    split = lambda e, f=a: [x for x in str(f.get(e) or "").split(";") if x]
                    counts = {}
                    for e in a.elements():
                        for item in split(e):
                            counts[item] = counts.get(item, 0) + 1
                    for item in sorted(counts, key=lambda x: (-counts[x], int(x) if x.lstrip("-").isdigit() else 0, x)):
                        parts.append((f"{a.name} {item}", (lambda e, sp=split, it=item: it in sp(e)), None, None))
                else:
                    raise GuessError(f"plotUpset: '{a.name}' holds one value each; give a list field, a "
                                     f"true/false field, or queries such as {a.name} == ...")
            else:
                els = list(elements_of(a))
                if not els:
                    continue
                kinds.add(NODE if isinstance(els[0], Node) else EDGE)
                ids = {id(e) for e in els}
                name = str(getattr(a, "grouplabel", None) or getattr(a, "annotation", None) or f"set {i + 1}")
                parts.append((name, (lambda e, ids=ids: id(e) in ids), None, None))
        if len(kinds) > 1:
            raise GuessError("plotUpset: the sets should all be nodes or all be edges")
        if not parts:
            raise GuessError("plotUpset: those sets are empty")
        if len(parts) > 20:
            raise GuessError(f"plotUpset: {len(parts)} sets is too many to read; give at most 20")
        kind = kinds.pop() if kinds else NODE
        key = "_nodes" if kind == NODE else "_edges"
        elems = g._nodes_list() if kind == NODE else g._edges_list()
        combos = {}
        member = [[] for _ in parts]
        for e in elems:
            sig = tuple(k for k, p in enumerate(parts) if p[1](e))
            for k in sig:
                member[k].append(e._id)
            if sig:
                combos.setdefault(sig, []).append(e._id)
        if not combos:
            raise GuessError("plotUpset: no element is in any of these sets")
        exprs = all(p[2] for p in parts)

        def expr_of(sig):
            if not exprs:
                return None
            return " & ".join(f"({parts[k][2] if k in sig else parts[k][3]})" for k in range(len(parts)))
        order = sorted(combos, key=lambda sig: (-len(combos[sig]), len(sig), sig))
        shown, note = order[:int(max)], (f" (largest {int(max)} of {len(order)} combinations)" if len(order) > int(max) else "")
        names = [p[0] for p in parts]
        crow, mrow, lrow = [], [], []
        for o, sig in enumerate(shown):
            label = " & ".join(names[k] for k in sig)
            link = {key: combos[sig], "_expr": expr_of(sig), "label": label}
            crow.append({"order": o, "size": len(combos[sig]), **link})
            for k, nm in enumerate(names):
                mrow.append({"order": o, "set": nm, "in": k in sig, **link})
            lrow.append({"order": o, "set": names[sig[0]], "set2": names[sig[-1]], **link})
        srow = [{"set": nm, "size": len(member[k]), key: member[k],
                 "_expr": parts[k][2], "label": nm} for k, nm in enumerate(names)]
        W, H = min(260, 22 * len(shown) + 20), 20 * len(names)     # narrower columns rather than wider than the dock
        xs = {"field": "order", "type": "ordinal", "scale": {"domain": list(range(len(shown)))}, "axis": None}
        import builtins                  # max= is the number of combinations here
        LX = builtins.max(30, min(140, 7 * builtins.max(len(nm) for nm in names) + 12))   # room for the longest set name
        ys = {"field": "set", "type": "nominal", "scale": {"domain": names}, "title": None,
              "axis": {"minExtent": LX, "maxExtent": LX, "labelLimit": LX - 6, "ticks": False, "domain": False}}
        tip = [{"field": "label", "title": "sets"}, {"field": "size", "type": "quantitative"}]
        top = {"data": {"name": "combos"}, "width": W, "height": 130, "mark": {"type": "bar", "color": "#4c78a8"},
               "encoding": {"x": xs, "y": {"field": "size", "type": "quantitative", "title": None,
                                           "axis": {"minExtent": LX, "maxExtent": LX, "format": "d", "tickMinStep": 1}},
                            "tooltip": tip}}
        matrix = {"width": W, "height": H, "layer": [
            {"data": {"name": "matrix"}, "mark": {"type": "circle", "size": 110, "opacity": 1},
             "encoding": {"x": xs, "y": ys, "color": {"condition": {"test": "datum['in']", "value": "#4c78a8"}, "value": "#ccc"},
                          "tooltip": [{"field": "label", "title": "sets"}]}},
            {"data": {"name": "lines"}, "mark": {"type": "rule", "strokeWidth": 2, "color": "#4c78a8"},
             "encoding": {"x": xs, "y": ys, "y2": {"field": "set2"}}}]}
        SW = 70      # set sizes, left of the set names, growing leftward (as in UpSet)
        sizes = {"data": {"name": "sets"}, "width": SW, "height": H, "mark": {"type": "bar", "color": "#888"},
                 "encoding": {"y": {**ys, "axis": None},
                              "x": {"field": "size", "type": "quantitative", "title": "set size",
                                    "scale": {"reverse": True},
                                    "axis": {"format": "d", "tickMinStep": 1, "tickCount": 3, "labelFlush": True}},
                              "tooltip": [{"field": "set"}, {"field": "size", "type": "quantitative"}]}}
        spec = {"$schema": "https://vega.github.io/schema/vega-lite/v6.json",
                "datasets": {"combos": crow, "matrix": mrow, "lines": lrow, "sets": srow},
                # a 2 x 2 grid: (blank, combination sizes) over (set sizes, dot matrix)
                "concat": [{"data": {"name": "sets"}, "width": SW, "height": 130, "mark": {"type": "point", "opacity": 0},
                            "encoding": {"x": {"datum": 0, "type": "quantitative", "axis": None},
                                         "y": {"datum": 0, "type": "quantitative", "axis": None}}},
                           top, sizes, matrix],
                "columns": 2, "spacing": 4,
                "padding": {"left": 24, "top": 6, "right": 6, "bottom": 6},   # the set-size axis starts at the left edge
                "config": {"view": {"stroke": None}}}
        emit(spec, title or "UpSet" + note)

    def _samples(data, column, by, call):
        """[(panel, group, values)] from a list of numbers, {name: numbers}, or a table (the
        rows of ergmGOF, simulateERGM, simulateEGP, ...: a list of dicts) with column= one
        column or several (a panel each) and by= a column whose values group the rows."""
        from .outformats import Formatted

        def nums(vs, what):
            out = [float(v) for v in vs if isinstance(v, (int, float)) and not isinstance(v, bool)]
            if not out:
                raise GuessError(f"{call}: {what} has no numbers")
            return out
        if isinstance(data, Formatted):
            data = data.value
        if isinstance(data, dict):
            if column is not None or by is not None:
                raise GuessError(f"{call}: column= and by= are for tables; a dict already names its series")
            return [(None, str(k), nums(v, repr(k))) for k, v in data.items()]
        data = list(data)
        if data and all(isinstance(r, dict) for r in data):
            cols = [column] if isinstance(column, str) else list(column or [])
            if not cols:
                raise GuessError(f"{call}: say which column of the table to draw, e.g. column=\"edges\" "
                                 f"(columns: {', '.join(map(str, data[0]))})")
            for c in cols + ([by] if by is not None else []):
                if c not in data[0]:
                    raise GuessError(f"{call}: the table has no column {c!r} (columns: {', '.join(map(str, data[0]))})")
            if by is None:
                return [(None, c, nums([r[c] for r in data], c)) for c in cols]
            groups = list(dict.fromkeys(r[by] for r in data))
            return [(c if len(cols) > 1 else None, str(k), nums([r[c] for r in data if r[by] == k], f"{c} at {k}"))
                    for c in cols for k in groups]
        if by is not None or column is not None:
            raise GuessError(f"{call}: column= and by= are for tables")
        return [(None, "value", nums(data, "the list"))]

    def _observed(observed, series):
        """[(panel or series name, value)] from observed=: a number, or {name: number}."""
        if observed is None:
            return []
        if isinstance(observed, dict):
            return [(str(k), float(v)) for k, v in observed.items()]
        keys = {p for p, _g, _v in series if p is not None} or {None}
        return [(k, float(observed)) for k in keys]

    def plotBox(data, column=None, by=None, observed=None, title=None, xlabel=None, ylabel=None):
        """Draw box plots in the dock: for each series the median, the
        middle half as a box and whiskers to the furthest value within 1.5
        box lengths, values beyond as dots (as R's boxplot). For simulated
        statistics: simulateEGP's runs by checkpoint, simulateERGM's draws,
        a knock-out experiment's repetitions.

        Arguments:
            data      a list of numbers, {"name": numbers, ...} for a box
                      each, or a table (simulateERGM, simulateEGP, ... or a
                      list of dicts)
            column    for a table, the column to draw, or a list of columns
                      (a box each, or with by= a panel each)
            by        for a table, a column whose values each get a box,
                      e.g. "events" for simulateEGP's checkpoints
            observed  the observed value drawn as a black line: a number,
                      or {"edges": 88, ...} per panel or box
            title     the chart's title
            xlabel    the x axis label
            ylabel    the y axis label

        Example: t = simulateEGP(edges + triangle, coef=[-2, 0.1], events=150, checkpoints=25, runs=25, save=false); plotBox(t, ["edges", "triangle"], by="events")"""
        series = _samples(data, column, by, "plotBox")
        rows = [{"panel": p, "group": gr, "order": k, "value": v}
                for k, (p, gr, vals) in enumerate(series) for v in vals]
        obs = _observed(observed, series)
        x = {"field": "group", "type": "ordinal", "sort": {"field": "order"}, "title": xlabel or by}
        y = {"field": "value", "type": "quantitative", "title": ylabel, "scale": {"zero": False}}
        layer = [{"mark": {"type": "boxplot", "extent": 1.5, "color": "#4E79A7"}, "encoding": {"x": x, "y": y}}]
        panels = any(p is not None for p, _g, _v in series)
        for key, v in obs:                         # a line across the panel's boxes, or one box's tick
            for k, (p, gr, _vals) in enumerate(series):
                if (p if panels else gr) == key or key is None:
                    rows.append({"panel": p, "group": gr, "order": k, "observed": v})
        if obs:
            layer[0]["transform"] = [{"filter": "isValid(datum.value)"}]
            layer.append({"transform": [{"filter": "isValid(datum.observed)"}],
                          "mark": {"type": "line", "point": {"color": "black"}, "color": "black"},
                          "encoding": {"x": x, "y": {"field": "observed", "type": "quantitative"},
                                       "tooltip": [{"field": "group"}, {"field": "observed"}]}})
        body = {"width": 300 if panels else 420, "height": 220, "layer": layer}
        spec = {"$schema": "https://vega.github.io/schema/vega-lite/v6.json", "data": {"values": rows},
                **({"facet": {"field": "panel", "type": "nominal", "title": None}, "columns": 2,
                    "resolve": {"scale": {"y": "independent"}}, "spec": body} if panels else body)}
        emit(spec, title or "Box plot")

    def _kde(x, points=100):
        """A Gaussian kernel density with R's default bandwidth (bw.nrd0), as density()."""
        import numpy as np
        x = np.asarray(x, float)
        iqr = np.subtract(*np.percentile(x, [75, 25])) / 1.34
        hi = x.std(ddof=1) if len(x) > 1 else 0.0
        h = 0.9 * (min(hi, iqr) or hi or abs(x[0]) or 1.0) * len(x) ** -0.2
        grid = np.linspace(x.min() - 3 * h, x.max() + 3 * h, points)
        d = np.exp(-0.5 * ((grid[:, None] - x[None, :]) / h) ** 2).sum(1) / (len(x) * h * np.sqrt(2 * np.pi))
        return grid, d, h

    def plotDensity(data, column=None, by=None, observed=None, title=None, xlabel=None, ylabel="density"):
        """Draw density curves in the dock, smoothed histograms of the values
        (a Gaussian kernel with R's default bandwidth, as R's
        plot(density(x))), one curve per series; observed values are dashed
        vertical lines. For simulated statistics against the observed one
        (simulateERGM(..., count=1000)), or degree distributions.

        Arguments:
            data      a list of numbers, {"name": numbers, ...} for a curve
                      each, or a table (simulateERGM, simulateEGP, ... or a
                      list of dicts)
            column    for a table, the column to draw, or a list of columns
                      (a curve each)
            by        for a table, a column whose values each get a curve
            observed  values to mark: a number, or {"name": number, ...}
            title     the chart's title
            xlabel    the x axis label
            ylabel    the y axis label

        Example: t = simulateERGM("sum", coef=[0.3], response="nominations", count=500, monitor="transitiveweights"); plotDensity(t, "transitiveweights.min.max.min", observed=ergmStats("transitiveweights", response="nominations"))"""
        series = _samples(data, column, by, "plotDensity")
        rows = []
        for p, gr, vals in series:
            xs, ds, _h = _kde(vals)
            name = gr if p is None else f"{p} {gr}"
            rows += [{"series": name, "x": round(float(a), 6), "density": float(b)} for a, b in zip(xs, ds)]
        obs = observed
        if isinstance(obs, dict) and len(series) == 1 and set(map(str, obs)) == {series[0][1]}:
            obs = list(obs.values())[0]
        marks = ([{"series": str(k), "observed": float(v)} for k, v in obs.items()] if isinstance(obs, dict)
                 else [] if obs is None else [{"series": "observed", "observed": float(obs)}])
        color = {"field": "series", "type": "nominal", "title": None,
                 **({"legend": None} if len(series) == 1 else {})}
        layer = [{"data": {"values": rows}, "mark": {"type": "line"},
                  "encoding": {"x": {"field": "x", "type": "quantitative", "title": xlabel or (series[0][1] if len(series) == 1 else None),
                                     "scale": {"zero": False}},
                               "y": {"field": "density", "type": "quantitative", "title": ylabel},
                               "color": color}}]
        if marks:
            layer.append({"data": {"values": marks}, "mark": {"type": "rule", "strokeDash": [4, 3], "color": "black"},
                          "encoding": {"x": {"field": "observed", "type": "quantitative"},
                                       "tooltip": [{"field": "series"}, {"field": "observed"}]}})
        emit({"$schema": "https://vega.github.io/schema/vega-lite/v6.json", "width": 420, "height": 240,
              "layer": layer}, title or "Density")

    for fn in (nodeData, edgeData, showChart, wordCloud, plotParallel, plotScatterMatrix, plotUpset, plotBox,
               plotDensity):
        session.register_command(fn.__name__, fn)


def ensure_alt(session):
    """`alt` used without importing it: import altair as alt (and fix shorthand)."""
    import altair as alt
    _patch_altair(alt)
    session.ns.setdefault("alt", alt)
    return alt


__all__ = ["install", "is_altair", "GraphData", "ensure_alt"]
