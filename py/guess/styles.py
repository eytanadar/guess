"""Visual mappings and named styles (Cytoscape styles / Kumu perspectives), and
the data table. The style panel in the page writes these commands.

    labelBy(dept)                      labels from a field
    shapeBy(dept)                      a node shape per value
    legendFor(dept)                    a legend for the current coloring
    defineStyle("dept view", ["colorize(dept)", "legendFor(dept)"])
    applyStyle("dept view")            run a style's commands (one undo step)
    table(dept == 'dept3')             show elements in the data table
"""
import math

from . import colors, timeline
from .model import EDGE, NODE, Edge, Field, GSet, GuessError, Node, elements_of, encoded, group_by, natural_key, order_key, ordered_groups, field_ref

LEGEND_MAX = 300   # rows a legendFor legend lists when expanded

# node shapes cycled by shapeBy: circle, square, rounded square, triangle, diamond, hexagon, octagon
SHAPES = [2, 11, 1, 12, 13, 3, 14]     # circle, triangle, square, diamond, hexagon, rounded, octagon: most distinct first
# the order lineStyleBy / arrowheadBy hand out styles: the most distinct first
LINE_BY = ["solid", "dashed", "dotted", "double", "wave", "taper", "fuzzy"]
MARK_BY = ["dot", "square", "diamond", "triangle", "circle", "box", "cross"]       # values with no order
MARK_ORDERED = ["tick", "ticks2", "ticks3"]                                         # bins, numbers: low to high
HEAD_BY = ["triangle", "swept", "open", "diamond", "circle", "tee"]


def install(session):
    g = session.graph
    view = session.view

    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def field_arg(f, what):
        from .model import as_field
        return as_field(session.graph, f, what)

    @cmd
    def labelBy(field, show=True):
        """Sets each node's (or edge's) label to its value of a field.

        Arguments:
            field  the node or edge field whose values become the labels
            show   true (default) also shows the labels; false sets them without
                   showing"""
        f = field_arg(field, "labelBy")
        for x in f.elements():
            v = f.get(x)
            x.label = "" if v is None else (f"{v:g}" if isinstance(v, float) else str(v))
            if show:
                x.labelvisible = True

    @cmd
    def shapeBy(field, levels=None, transform="linear", ordered=None, order=None):
        """Gives node shapes by a field. Categories (text, or a field of group
        numbers such as louvain_class) get the most distinct shapes first:
        circle, triangle, square, diamond, hexagon, rounded square, octagon,
        then repeating; past five, shapes get hard to tell apart, so color is
        the better choice. Numbers get polygons with more sides for higher
        values: triangle, square, pentagon, and so on. legendFor(field,
        encoding="shape") explains them, in the same order with legendFor(...,
        order="value"). polygonBy(field) instead reads a whole-number field as
        the number of sides itself.

        Arguments:
            field      the node field
            levels     for numbers, how many shape steps, 2 to 10 (default: one
                       per value, at most 6, i.e. up to an octagon)
            transform  for numbers, how values are binned: "linear" (default),
                       "log", "sqrt" or "rank" (equal counts)
            ordered    true treats the values as numbers, false as categories
                       (default: guessed from the field; e.g. ordered=false for
                       1/2 codes)
            order      for categories, which value gets the first shape: the
                       field's own order (dept.order = ...; when it has none,
                       "count": the most common first), "count", "value" (dept2
                       before dept10), "text" (dept10 before dept2) or a list of
                       values (unlisted values follow, by count)

        Example: shapeBy(dept, order=['dept3', 'dept1'])"""
        f = field_arg(field, "shapeBy")
        encoded(f, "shape")
        if f.kind != NODE:
            raise GuessError("shapeBy needs a node field")
        vals = [(x, f.get(x)) for x in f.elements() if f.get(x) is not None]
        numeric = bool(vals) and all(isinstance(v, (int, float)) and not isinstance(v, bool) for _x, v in vals)
        if ordered is None:
            ordered = numeric and not getattr(f, "categorical", False)
        if ordered and not numeric:
            raise GuessError(f"shapeBy(..., ordered=true) needs numbers; {f.name} has values like {vals[0][1]!r}")
        if not ordered:
            groups = ordered_groups(f, order)
            for i, grp in enumerate(groups):
                grp.style = SHAPES[i % len(SHAPES)]
            if len(groups) > len(SHAPES):
                print(f"{len(groups)} values but {len(SHAPES)} shapes: some share a shape (colorize may suit better)")
            return
        distinct = sorted({v for _x, v in vals})
        n = min(len(distinct), 6) if levels is None else int(levels)
        if not 2 <= n <= 10:
            raise GuessError("levels should be between 2 and 10 (a triangle up to a 12-sided polygon)")
        tr = str(transform).lower()
        if tr not in ("linear", "log", "sqrt", "rank"):
            raise GuessError('transform should be "linear", "log", "sqrt" or "rank"')
        if len(distinct) <= n:                       # few values: one shape each, in order
            level = {v: i for i, v in enumerate(distinct)}
            step = lambda v: level[v]  # noqa: E731
        elif tr == "rank":                           # equal counts
            order = sorted(v for _x, v in vals)
            import bisect
            step = lambda v: min(n - 1, bisect.bisect_left(order, v) * n // len(order))  # noqa: E731
        else:
            if tr == "log" and distinct[0] <= 0:
                raise GuessError('transform="log" needs values above 0')
            if tr == "sqrt" and distinct[0] < 0:
                raise GuessError('transform="sqrt" needs values of 0 or more')
            t = {"linear": float, "log": math.log, "sqrt": math.sqrt}[tr]
            lo, hi = t(distinct[0]), t(distinct[-1])
            step = lambda v: min(n - 1, int((t(v) - lo) / (hi - lo) * n))  # noqa: E731
        for x, v in vals:
            x.style = 100 + 3 + step(v)              # polygon with 3, 4, 5, ... sides

    def per_value(field, what, attr, choices):
        f = field_arg(field, what)
        if f.kind != EDGE:
            raise GuessError(f"{what} needs an edge field")
        groups = sorted(group_by(f.elements(), f), key=len, reverse=True)
        for i, grp in enumerate(groups):
            setattr(grp, attr, choices[i % len(choices)])

    @cmd
    def lineStyleBy(field):
        """Gives each value of an edge field its own line style (solid, dashed,
        dotted, double, wave, taper, fuzzy, then repeating), the most common
        value first. One edge: e.linestyle = "dashed"; the styles are solid,
        dashed, dotted, taper (narrows toward the target), wave, double, fuzzy,
        gradient (source color to target color) and flow (dashes moving toward
        the target).

        Arguments:
            field  the edge field"""
        per_value(field, "lineStyleBy", "linestyle", LINE_BY)

    @cmd
    def edgeMarkBy(field, marks=None):
        """Puts a mark on each edge saying its value of an edge field: shapes (dot,
        square, diamond, triangle, circle, box, cross, then repeating), the most
        common value first; numbers and bins get tick, ticks2 and ticks3, low to
        high. One edge: e.edgemark = "dot", with markat (0 at the source to 1 at
        the target), marksize and markcolor. kind >> edgemark runs this.

        Arguments:
            field  the edge field
            marks  a list of marks to use in that order (e.g. ["dot", "tick"]),
                   or a dict that sets the listed values only (e.g.
                   {"bond": "slash2"}); default: the order above"""
        from .model import EDGE_MARKS
        f = field_arg(field, "edgeMarkBy")
        if f.kind != EDGE:
            raise GuessError("edgeMarkBy needs an edge field")
        def check(m):
            if m not in EDGE_MARKS:
                raise GuessError(f"edgeMarkBy: {m!r} isn't a mark; the marks are {', '.join(EDGE_MARKS)}")
            return m
        groups = [grp for grp in group_by(f.elements(), f) if f.get(grp[0]) is not None]
        if isinstance(marks, dict):
            want = {str(k): check(v) for k, v in marks.items()}
            for grp in groups:
                m = want.get(str(f.get(grp[0])))
                if m is not None:
                    grp.edgemark = m
            return
        if isinstance(marks, str):
            marks = [marks]
        vals = [f.get(grp[0]) for grp in groups]
        ordered = f.ranked or all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in vals)
        if marks is None and ordered and len(groups) <= len(MARK_ORDERED):
            marks, groups = MARK_ORDERED, sorted(groups, key=lambda grp: order_key(f)(f.get(grp[0])))
        else:
            marks = [check(m) for m in marks] if marks else MARK_BY
            groups = sorted(groups, key=len, reverse=True)
        for i, grp in enumerate(groups):
            grp.edgemark = marks[i % len(marks)]

    @cmd
    def arrowheadBy(field):
        """Gives each value of an edge field its own arrowhead (triangle, swept,
        open, diamond, circle, tee, then repeating), the most common value
        first; heads show on directed edges. One edge: e.arrowhead = "swept";
        "none" leaves the head off.

        Arguments:
            field  the edge field"""
        per_value(field, "arrowheadBy", "arrowhead", HEAD_BY)

    @cmd
    def polygon(sides):
        """The node style for a regular polygon, a corner at the top.
        polygonBy(field) sets one per node from a field.

        Arguments:
            sides  number of sides, 3 to 64

        Example: (dept == 'dept1').style = polygon(5)"""
        try:
            k = int(sides)
        except (TypeError, ValueError):
            raise GuessError(f"polygon needs a number of sides, got {sides!r}") from None
        if not 3 <= k <= 64:
            raise GuessError("polygon sides go from 3 to 64")
        return 100 + k

    @cmd
    def polygonBy(field, smallest=3, largest=12):
        """Draws each node as a regular polygon whose number of sides comes from a
        node field (as Gephi's Polygon Shaped Nodes): a whole-number field gives
        the sides directly; any other field gives each value its own polygon,
        3, 4, 5, … sides, the most common value first.

        Arguments:
            field     the node field
            smallest  fewest sides (default 3, at least 3)
            largest   most sides (default 12, at most 64)"""
        f = field_arg(field, "polygonBy")
        if f.kind != NODE:
            raise GuessError("polygonBy needs a node field")
        lo, hi = max(3, int(smallest)), min(64, int(largest))
        if lo > hi:
            raise GuessError("polygonBy needs smallest <= largest (3 to 64)")
        from .model import INT
        if f.type == INT:
            for n in f.elements():
                v = f.get(n)
                if v is not None:
                    n.style = 100 + min(hi, max(lo, int(v)))
            return
        groups = sorted(group_by(f.elements(), f), key=len, reverse=True)
        for i, grp in enumerate(groups):
            grp.style = 100 + lo + i % (hi - lo + 1)

    @cmd
    def legendFor(field, title=None, encoding="auto", order="auto", reverse=False):
        """Adds a legend explaining what the field shows on the graph, as the last
        command that used it set it up: the colors after colorize or colorBy
        (one entry per value, or a gradient for numbers), the node sizes (edge
        widths) after resize, with each row its node at that size, or the
        shapes after shapeBy. The legend follows the graph: run colorize, resize
        or the like again and it updates (until you add or remove entries
        yourself).

        Arguments:
            field     the node or edge field
            title     the legend's title (default: the field's name)
            encoding  "auto" (default: whatever last used the field), or "color",
                      "size", "width" or "shape" (a field nothing has used gets
                      colors)
            order     "auto" (default: sizes and color scales by value,
                      one-color-per-category legends by count), "value" (text in
                      natural order: dept2 before dept10) or "count" (largest
                      group first)
            reverse   true turns the order around"""
        return field_legend(field, title, "auto", "legendFor", encoding, order, reverse)

    def field_legend(field, title=None, mode="auto", what="legendFor", encoding="auto", order="auto", reverse=False):
        """legendFor, Legend(field) and GradientLegend(field)."""
        enc = ENCODINGS.get(str(encoding).lower())
        if enc is None:
            raise GuessError(f'{what}: encoding is "auto", "color", "size", "width" or "shape", not {encoding!r}')
        if order not in ORDERS:
            raise GuessError(f'{what}: order is "auto", "value" or "count", not {order!r}')
        f = field_arg(field, what)
        if enc == "auto":       # what the field drives now (colorize, resize, shapeBy …), the latest
            enc = (f.graph.encodings.get((f.kind, f.name)) or ["color"])[-1] if mode != "gradient" else "color"
        from .visuals import Legend
        vals = [f.get(x) for x in f.elements() if f.get(x) is not None]
        if not vals:
            raise GuessError(f"field '{f.name}' has no values")
        if mode == "gradient" and not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in vals):
            raise GuessError(f"{what} needs a numeric field; '{f.name}' has values like {vals[0]!r} "
                             f"(Legend({f.name}) lists the values)")
        if enc == "shape" and f.kind != NODE:
            raise GuessError(f'{what}: encoding="shape" is for node fields (edges have no shapes)')
        # one live legend per field and encoding: asking again replaces the earlier one
        for prev in [x for x in view.legends.values() if x._auto and x._auto["field"] == f.name and x._auto["kind"] == f.kind
                     and x._auto.get("enc", "color") == enc]:
            view.legends.pop(prev._id, None)
        lg = Legend(view, view.next_id())
        lg._auto = {"field": f.name, "kind": f.kind, "title": title, **({"mode": mode} if mode != "auto" else {}),
                    **({"enc": enc} if enc != "color" else {}), **({"order": order} if order != "auto" else {}),
                    **({"reverse": True} if reverse else {})}
        fill_legend(lg, f, title, mode, enc, order, bool(reverse))
        view.legends[lg._id] = lg
        view.changed()
        return lg
    session._field_legend = field_legend

    @cmd
    def removeLegend(legend):
        """Removes one legend (the × on a legend runs this).

        Arguments:
            legend  the legend, or its number (the one shown as <legend 2: …>)"""
        lid = getattr(legend, "_id", legend)
        if lid not in view.legends:
            raise GuessError(f"no legend {lid} (legends: {', '.join(map(str, view.legends)) or 'none'})")
        view.legends.pop(lid)
        view.changed()

    @cmd
    def removeLegends():
        """removeLegends() removes every legend."""
        if view.legends:
            view.legends.clear()
            view.changed()

    # ---- named styles ----------------------------------------------------------
    @cmd
    def defineStyle(name, commands):
        """Saves a named style: Gython lines that set colors, sizes, labels,
        legends or display settings. Styles are saved with the session; the
        style panel builds them for you.

        Arguments:
            name      the style's name
            commands  a list of Gython lines (or one line as a string)"""
        if isinstance(commands, str):
            commands = [commands]
        lines = [str(c) for c in commands if str(c).strip()]
        if not lines:
            raise GuessError("a style needs at least one command")
        view.styles[str(name)] = lines
        view.changed()

    @cmd
    def applyStyle(name):
        """Runs a style's commands (one undo step).

        Arguments:
            name  the saved style's name"""
        lines = view.styles.get(str(name))
        if lines is None:
            raise GuessError(f"no style {name!r} (styles: {', '.join(map(repr, view.styles)) or 'none'})")
        from . import compiler
        for line in lines:
            names = set()
            code = compiler.compile_gython(line, is_protected=session.is_protected, interactive=False,
                                           filename=f"<style {name}>", names=names)
            session._prepare_fields(names)
            exec(code, session.ns)

    @cmd
    def getStyles():
        """The saved styles: {name: [commands]}."""
        return {k: list(v) for k, v in view.styles.items()}

    @cmd
    def removeStyle(name):
        """Deletes a saved style.

        Arguments:
            name  the saved style's name"""
        if view.styles.pop(str(name), None) is None:
            raise GuessError(f"no style {name!r}")
        view.changed()

    # ---- data table ---------------------------------------------------------------
    @cmd
    def table(seq=None, *more, sort=None, descending=None, docked=None, columns=None, digits=None):
        """Opens the data table, or, after >>, prints a table in the console.
        table() opens the data table of all nodes; table(sel), table(freq > 10)
        or table(g.edges) shows just those. After >> it is an output format:
        x >> table prints x as a table in the console, x >> table(degree, dept,
        sort=degree) with those columns; x >> table(docked=true) opens the data
        table with x instead. columns= names the columns and digits= rounds
        them: highest(degree, 5) >> table(city, degree, columns=["airport",
        "city", "routes"], digits=2).

        Arguments:
            seq         the nodes or edges to show (default: all nodes); after >>,
                        the first column (a field)
            sort        a field to order the rows by (largest first)
            descending  false sorts smallest first
            docked      true (after >>) opens the data table instead of printing
            columns     the column headers: for rows of tuples, or for a table of
                        fields (every column, or the fields after the first);
                        with docked=true, the fields to show
            digits      decimals for the numbers: one for every column, or
                        {field: decimals}, e.g. digits={"betweenness": 0}

        Example: highest(betweenness, 5) >> table(degree, betweenness, columns=["person", "ties", "betweenness"], digits=1)"""
        if seq is None or isinstance(seq, (Field, str)):
            fields = [seq, *more] if seq is not None else list(more)
            opts = {"sort": sort} if sort is not None else {}
            if descending is not None:
                opts["descending"] = descending
            if docked is not None:
                opts["docked"] = docked
            if columns is not None:
                opts["columns"] = columns
            if digits is not None:
                opts["digits"] = digits
            if seq is None and not fields and not opts:
                session.emit({"type": "table", "kind": "n", "ids": None})
                return
            return session.out_formats["table"](*fields, **opts)
        from .statrows import rows_of
        stat = rows_of(seq)
        if stat is not None:               # table(fit): as fit >> table
            from .outformats import Formatted
            return Formatted(stat, session.out_formats["table"](*more))
        if more:
            raise GuessError("table(seq) takes one set of nodes or edges; for columns use "
                             "seq >> table(field, ...)")
        items = list(elements_of(seq)) if not isinstance(seq, (Node, Edge)) else [seq]
        if sort is not None:
            from .outformats import _field_name, _read, _sort_key
            name = _field_name(sort)
            items = sorted(items, key=lambda x: _sort_key(_read(x, name)),
                           reverse=True if descending is None else bool(descending))
        nodes = [x._id for x in items if isinstance(x, Node)]
        edges = [x._id for x in items if isinstance(x, Edge)]
        whole = sort is None
        only = {"fields": list(columns)} if columns else {}     # x >> table(degree, docked=true): those columns
        if seq is g.edges or (edges and not nodes):
            session.emit({"type": "table", "kind": "e", "ids": None if whole and _is_all(seq, g, EDGE) else edges, **only})
        else:
            session.emit({"type": "table", "kind": "n", "ids": None if whole and _is_all(seq, g, NODE) else nodes, **only})

    table._guess_format = "table"
    from .outformats import FormatCommand
    session.register_command("table", FormatCommand(table, session))     # x >> table["a", "b"]


def _is_all(seq, g, kind):
    return isinstance(seq, GSet) and getattr(seq, "annotation", None) == ("g.nodes" if kind == NODE else "g.edges")


ENCODINGS = {"auto": "auto", "color": "color", "colour": "color", "size": "size", "width": "size", "shape": "shape", "style": "shape"}


ORDERS = ("auto", "value", "count")


def _order(rows, value, size, order, reverse, key=natural_key):
    """Rows by value (ascending) or count (largest first); reverse turns it around."""
    out = sorted(rows, key=lambda r: key(value(r))) if order == "value" else sorted(rows, key=size, reverse=True)
    return out[::-1] if reverse else out


def fill_legend(lg, f, title=None, mode="auto", enc="color", order="auto", reverse=False):
    """(Re)build a legend's entries from the current colors of field f: a ramp
    when the colors follow the values smoothly, otherwise one entry per value
    (the 12 largest and "… N more" when there are many). mode="gradient" always
    makes the ramp (numbers only), mode="values" always lists the values."""
    elems = f.elements()
    vals = [(x, f.get(x)) for x in elems if f.get(x) is not None]
    lg._entries, lg._ramp = [], None
    if not vals:
        return
    if enc != "color":
        return _fill_encoding_legend(lg, f, vals, title, enc, order, reverse)
    numeric = all(isinstance(v, (int, float)) and not isinstance(v, bool) for _x, v in vals)
    groups = [grp for grp in group_by(elems, f) if f.get(grp[0]) is not None]
    if numeric and (mode == "gradient" or (mode == "auto" and len(groups) > 12 and _looks_like_gradient(groups, f))):
        lo = min(vals, key=lambda p: p[1])
        hi = max(vals, key=lambda p: p[1])
        lg._ramp = {"from": colors.to_rgba_int(lo[0].color)[0], "to": colors.to_rgba_int(hi[0].color)[0],
                    "min": _num(lo[1]), "max": _num(hi[1])}
        if title or mode == "gradient":
            lg._ramp["title"] = str(title or f.name)
        # the colors actually used, sampled at evenly spaced values, so a
        # midpoint color or an uneven scale shows in the ramp as it does on the graph
        span = hi[1] - lo[1]
        if span > 0:
            ordered = sorted(vals, key=lambda p: p[1])
            stops, k = [], 0
            for i in range(9):
                target = lo[1] + span * i / 8
                while k + 1 < len(ordered) and abs(ordered[k + 1][1] - target) <= abs(ordered[k][1] - target):
                    k += 1
                stops.append([round((ordered[k][1] - lo[1]) / span, 4), colors.to_rgba_int(ordered[k][0].color)[0]])
            lg._ramp["stops"] = stops
        return
    # by default colors that run along the values (a sequential palette, colorBy) go in
    # value order; one color per category (colorize): the largest group first
    if order == "auto":
        order = "value" if f.order is not None or (len(groups) >= 3 and _looks_like_gradient(groups, f)) else "count"
    groups = _order(groups, lambda grp: f.get(grp[0]), len, order, reverse, key=order_key(f))
    # long legends: the 12 largest groups, then "… N more" which expands (in the
    # page) to the rest, up to LEGEND_MAX rows; the extra rows carry hid=True
    shown = len(groups) if len(groups) <= 16 else 12
    # the name that reaches this field in Gython (an edge field hidden by a node field: Edge.x)
    name = field_ref(getattr(f, "graph", None), f.kind, f.name)
    ik = "n" if f.kind == NODE else "e"
    for k, grp in enumerate(groups[:LEGEND_MAX]):
        v = f.get(grp[0])
        lg._add(grp[0], f"{title + ': ' if title else ''}{v}", notify=False)
        # live rows: hover highlights these elements, right-click acts on the expression
        lg._entries[-1].update(ids=[x._id for x in grp], ik=ik, q=f"{name} == {v!r}")
        if k >= shown:
            lg._entries[-1]["hid"] = True
    if shown < len(groups):
        rest = groups[shown:]
        what = "nodes" if f.kind == NODE else "edges"
        lg._note(f"… {len(rest)} more ({sum(map(len, rest))} {what})", notify=False)
        lg._entries[-1].update(ids=[x._id for grp in rest for x in grp], ik=ik, more=True)
        if len(groups) > LEGEND_MAX:
            unlisted = groups[LEGEND_MAX:]
            lg._note(f"{len(unlisted)} smaller groups not listed ({sum(map(len, unlisted))} {what})", notify=False)
            lg._entries[-1].update(ids=[x._id for grp in unlisted for x in grp], ik=ik, hid=True)


def _fill_encoding_legend(lg, f, vals, title, enc, order="auto", reverse=False):
    """legendFor(field, encoding="size" | "shape"): rows showing the sizes (edge
    widths) or shapes the elements have, at values of the field: every value
    when there are few, else five values spread from lowest to highest (each
    row stands for the elements nearest its value)."""
    edge = f.kind != NODE
    ik = "e" if edge else "n"
    look = (lambda x: x.width) if edge else (lambda x: x.size)
    # one color when the elements share it, else a neutral gray (the color is some other encoding)
    cols = {colors.to_rgba_int(x.color)[0] for x, _v in vals[:2000]}
    c = cols.pop() if len(cols) == 1 else 0x9a9a9a
    # unless this field drives the colors too (colorBy(degree); resize(degree)): each row in its own
    own_color = "color" in getattr(f, "graph", None).encodings.get((f.kind, f.name), []) if getattr(f, "graph", None) else False
    shapes = {x.style for x, _v in vals[:2000]} if not edge else set()
    from .model import style_number
    s = style_number(shapes.pop()) if len(shapes) == 1 else 2
    numeric = all(isinstance(v, (int, float)) and not isinstance(v, bool) for _x, v in vals)
    name = field_ref(getattr(f, "graph", None), EDGE if edge else NODE, f.name)
    distinct = {v for _x, v in vals}
    binned = False
    if numeric and enc == "shape" and len(distinct) > len({x.style for x, _v in vals}):
        # binned (shapeBy on numbers): one row per shape, with the range of values it stands for
        bins = {}
        for x, v in vals:
            bins.setdefault(style_number(x.style), []).append((x, v))
        rows = []
        for members in bins.values():
            lo_v, hi_v = min(v for _x, v in members), max(v for _x, v in members)
            text = f"{_num(lo_v)}" if lo_v == hi_v else f"{_num(lo_v)} – {_num(hi_v)}"
            rows.append((members[0][0], text, [x._id for x, _v in members],
                         f"({name} >= {_num(lo_v)}) & ({name} <= {_num(hi_v)})", lo_v))
        rows.sort(key=lambda r: r[4], reverse=bool(reverse))
        rows = [r[:4] for r in rows]
        binned = True
    elif numeric and len(distinct) > 8 and enc == "size":
        ordered = sorted(vals, key=lambda p: p[1])
        lo, hi = ordered[0][1], ordered[-1][1]
        picks, k = [], 0
        for i in range(5):
            target = lo + (hi - lo) * i / 4
            while k + 1 < len(ordered) and abs(ordered[k + 1][1] - target) <= abs(ordered[k][1] - target):
                k += 1
            if not picks or picks[-1][1] != ordered[k][1]:
                picks.append(ordered[k])
        # each row: the elements whose value is nearest its value
        cuts = [(a[1] + b[1]) / 2 for a, b in zip(picks, picks[1:])]
        members = [[] for _ in picks]
        for x, v in vals:
            members[sum(v > cut for cut in cuts)].append(x._id)
        rows = [(x, _short(v), ids, None) for (x, v), ids in zip(picks, members)]
    else:
        rows = [(grp[0], f.get(grp[0]), [x._id for x in grp], f"{name} == {f.get(grp[0])!r}")
                for grp in group_by([x for x, _v in vals], f)]
    # by default: sizes small to large; shapes for categories by count, for numbers by value
    if order == "auto":
        order = "count" if enc == "shape" and not numeric else "value"
    if not binned:                            # binned rows are already in value order
        rows = _order(rows, lambda r: r[1], lambda r: len(r[2]), order, reverse)
    rows = rows[:LEGEND_MAX]
    for x, v, ids, q in rows:
        entry = {"k": ik, "c": colors.to_rgba_int(x.color)[0] if own_color else c, "a": 255, "t": f"{title + ': ' if title else ''}{v}", "ids": ids, "ik": ik}
        if enc == "size":
            entry["z"] = float(look(x))
        if edge:
            entry["w"] = float(x.width)
        else:
            entry["s"] = int(style_number(x.style)) if enc == "shape" else int(s)
        if q:
            entry["q"] = q
        lg._entries.append(entry)


def _looks_like_gradient(groups, f):
    """Do the colors follow the values smoothly (colorBy) rather than jump
    between unrelated colors (colorize)? Walking the values in order, a
    gradient's colors trace a short path (lowest → [middle →] highest); one
    color per category zigzags all over the color space."""
    def rgb(x):
        c, _a = colors.to_rgba_int(x.color)
        return ((c >> 16) & 255, (c >> 8) & 255, c & 255)
    pts = [rgb(grp[0]) for grp in sorted(groups, key=lambda grp: order_key(f)(f.get(grp[0])))]
    dist = lambda p, q: sum((a - b) ** 2 for a, b in zip(p, q)) ** 0.5
    path = sum(dist(p, q) for p, q in zip(pts, pts[1:]))
    lo, hi = pts[0], pts[-1]
    direct = max(dist(lo, m) + dist(m, hi) for m in pts)   # allows one middle stop
    return path <= 1.3 * direct + 10


def _short(v):
    """A number for a legend row: 4 significant digits (5690.9674 -> 5691)."""
    return _num(float(f"{float(v):.4g}"))


def _num(v):
    v = float(v)
    return int(v) if v.is_integer() else round(v, 4)


# ---------------------------------------------------------------------------
# data for the page's panels (table, filters, style panel, palette)
# ---------------------------------------------------------------------------

def _jsonv(v):
    if v is None or isinstance(v, (bool, int, str)):
        return v
    if isinstance(v, float):
        return v if math.isfinite(v) else None
    return str(v)


def table_data(graph, kind, ids=None):
    """Fields and rows for the data table: {"fields": [{name, type, editable}],
    "rows": [[id, label, v1, v2, ...], ...]}."""
    schema = graph.node_schema if kind == "n" else graph.edge_schema
    skip = {"name"} if kind == "n" else set()
    fields = [f for f in schema.values() if f.name not in skip]
    if ids is None:
        elems = graph._nodes_list() if kind == "n" else graph._edges_list()
    else:
        look = graph.node_by_id if kind == "n" else graph.edge_by_id
        elems = [x for x in map(look, ids) if x is not None]
    rows = []
    for x in elems:
        head = x._name if kind == "n" else repr(x)
        rows.append([x._id, head] + [_jsonv(f.get(x)) for f in fields])
    return {"fields": [{"name": f.name, "type": f.type, "editable": not f.readonly and f.compute is None}
                       for f in fields], "rows": rows}


def field_info(graph, kind, bins=24):
    """Per field: type, numeric range and histogram, or the most common values
    (for filters, the style panel and the command palette)."""
    schema = graph.node_schema if kind == "n" else graph.edge_schema
    elems = graph._nodes_list() if kind == "n" else graph._edges_list()
    out = []
    for f in schema.values():
        if f.name in ("name", "image", "node1", "node2"):
            continue
        vals = [f.get(x) for x in elems]
        vals = [v for v in vals if v is not None]
        info = {"name": f.name, "type": f.type, "builtin": f.builtin,
                "ref": field_ref(graph, NODE if kind == "n" else EDGE, f.name)}   # as code names it (Edge.x)
        nums = [float(v) for v in vals if isinstance(v, (int, float)) and not isinstance(v, bool)
                and math.isfinite(float(v))]
        if nums and len(nums) == len(vals):
            lo, hi = min(nums), max(nums)
            counts = [0] * bins
            for v in nums:
                k = 0 if hi == lo else min(bins - 1, int((v - lo) / (hi - lo) * bins))
                counts[k] += 1
            info.update(numeric=True, min=lo, max=hi, hist=counts, integer=all(float(v).is_integer() for v in nums))
        else:
            freq = {}
            for v in vals:
                key = _jsonv(v)
                freq[key] = freq.get(key, 0) + 1
            top = sorted(freq.items(), key=lambda kv: (-kv[1], str(kv[0])))
            info.update(numeric=False, values=[[k, c] for k, c in top[:60]], distinct=len(freq))
            if timeline.is_dates(vals[:500]):
                info["date"] = True
        out.append(info)
    return out


__all__ = ["install", "table_data", "field_info", "colors"]
