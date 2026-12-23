"""Charts linked to the graph (the original's jfreechart plots).

Each bar/slice carries the elements it represents, so hovering it highlights
them in the graph, and hovering elements elsewhere highlights their bar/slice.
Charts are snapshots: re-run the command to refresh.
"""
from . import colors
from . import colors as colors_mod
from .model import EDGE, NODE, Field, GuessError, Node, group_by, sort_by


class Chart:
    def __init__(self, session, cid, title):
        self._session = session
        self._id = cid
        self.title = title

    def close(self):
        """Remove the chart."""
        self._session.emit({"type": "ui", "op": "close", "id": self._id})

    def save(self, filename="chart.png"):
        """Save the chart as .svg, .png, .pdf (vector) or .json (Vega-Lite), e.g.
        plotHistogram(degree).save("degree.pdf")."""
        self._session.ns["exportChart"](self, filename)

    def __repr__(self):
        return f"<chart {self._id}: {self.title}>"


def _ids(elems):
    return [["n" if isinstance(e, Node) else "e", e._id] for e in elems]


def _color(elems):
    if not elems:
        return 0x9999AA
    return colors.to_rgba_int(elems[0].color, (150, 150, 170, 255))[0]


def _label(v):
    if isinstance(v, float):
        return f"{v:.4g}"
    return "(none)" if v is None else str(v)


def install(session):
    count = [0]

    def emit(kind, title, xlabel, ylabel, items, **extra):
        # the same chart (kind + title) re-plotted updates its panel in place
        # (a live chart recomputing, a watched cell, Run again)
        count[0] += 1
        cid = f"chart:{kind}:{title}"
        if getattr(session, "chart_inline", False):     # a chart format (x >> barchart): under its cell
            extra["inline"] = True
            cid += f":{session.running_cell}:{count[0]}"
        session.chart_out({"type": "chart", "id": cid, "kind": kind, "title": title,
                      "xlabel": xlabel, "ylabel": ylabel, "items": items,
                      **{k: v for k, v in extra.items() if v not in (None, False)}})
        return Chart(session, cid, title)

    session.chart_emit = emit         # for the chart formats (x >> barchart)

    def need_field(f):
        from .model import as_field
        return as_field(session.graph, f)

    def what(f):
        return "nodes" if f.kind == NODE else "edges"

    def _numeric(f):
        elems = [e for e in f.elements() if isinstance(f.get(e), (int, float)) and not isinstance(f.get(e), bool)]
        if not elems:
            raise GuessError(f"field '{f.name}' has no numeric values")
        return elems

    def _list_histogram(values, bins, log, title, horizontal=False):
        import math
        vals = [float(v) for v in values if isinstance(v, (int, float)) and not isinstance(v, bool)]
        if log:
            vals = [v for v in vals if v > 0]
        if not vals:
            raise GuessError("plotHistogram: no numbers to count")
        lo, hi = min(vals), max(vals)
        bins = max(1, int(bins))
        if log:
            llo, lhi = math.log10(lo), math.log10(hi)
            step = (lhi - llo) / bins or 1.0
            edges = [10 ** (llo + i * step) for i in range(bins + 1)]
            pick = lambda v: min(bins - 1, int((math.log10(v) - llo) / step))
        else:
            width = (hi - lo) / bins or 1.0
            edges = [lo + i * width for i in range(bins + 1)]
            pick = lambda v: min(bins - 1, int((v - lo) / width))
        counts = [0] * bins
        for v in vals:
            counts[pick(v)] += 1
        items = [{"label": f"{_label(edges[i])}–{_label(edges[i + 1])}", "value": c, "color": 0x4E79A7, "ids": []}
                 for i, c in enumerate(counts)]
        return emit("bar", str(title or "Histogram"), "value", "count", items, logY=bool(log), horizontal=bool(horizontal))

    session.chart_histogram = _list_histogram     # for x >> histogram

    def plotHistogram(field, bins=10, log=False, title=None, horizontal=False):
        """Histogram of a numeric field's values in `bins` equal-width bins.
        log=true uses bins of equal width on a log scale (for heavy-tailed
        values such as degree; values <= 0 are left out) and a log count axis.
        A list of numbers works too (eigenvalues, delivery times):
        plotHistogram([...], 20, title="Eigenvalues"). horizontal=true draws
        the bars across, one row per bin."""
        if isinstance(field, (list, tuple)) or (hasattr(field, "tolist") and not isinstance(field, Field)):
            return _list_histogram(list(field.tolist() if hasattr(field, "tolist") else field), bins, log, title, horizontal)
        f = need_field(field)
        elems = _numeric(f)
        if log:
            elems = [e for e in elems if f.get(e) > 0]
            if not elems:
                raise GuessError(f"field '{f.name}' has no values above 0 for a log histogram")
        vals = [float(f.get(e)) for e in elems]
        lo, hi = min(vals), max(vals)
        bins = max(1, int(bins))
        if log:
            import math
            llo, lhi = math.log10(lo), math.log10(hi)
            step = (lhi - llo) / bins or 1.0
            edges = [10 ** (llo + i * step) for i in range(bins)] + [hi]
            edges[0] = lo
            pick = lambda v: min(bins - 1, int((math.log10(v) - llo) / step))
        else:
            width = (hi - lo) / bins or 1.0
            edges = [lo + i * width for i in range(bins + 1)]
            pick = lambda v: min(bins - 1, int((v - lo) / width))
        buckets = [[] for _ in range(bins)]
        for e, v in zip(elems, vals):
            buckets[pick(v)].append(e)
        def q(i):
            a, b = edges[i], edges[i + 1]
            return f"({f.name} >= {a!r}) & ({f.name} {'<=' if i == bins - 1 else '<'} {b!r})"
        items = [{"label": f"{_label(edges[i])}–{_label(edges[i + 1])}",
                  "value": len(b), "color": _color(b), "ids": _ids(b), "q": q(i)} for i, b in enumerate(buckets)]
        return emit("bar", str(title or f"Histogram of {f.name}"), f.name, f"number of {what(f)}", items, logY=bool(log),
                    horizontal=bool(horizontal))

    def _ranges(xrange, yrange):
        out = {}
        for key, r in (("xRange", xrange), ("yRange", yrange)):
            if r is not None:
                lo, hi = float(r[0]), float(r[1])
                if not hi > lo:
                    raise GuessError(f"{key[0]}range needs (low, high) with high > low")
                out[key] = [lo, hi]
        return out

    def plotFrequency(field, log=False, cumulative=False, fit=False, kmin=None, shift=0):
        """plotFrequency(degree) plots, for each value of a numeric field, the
        fraction of nodes (or edges) with that value: the degree distribution
        p(k). log=true draws both axes on log scales (a power law is then a
        straight line; zeros are left out). cumulative=true plots the fraction
        with that value or more (the complementary cumulative distribution,
        smoother for heavy tails). Pointing at the chart highlights the
        elements with that value. fit=true adds a power law fitted by maximum
        likelihood (fitPowerLaw; kmin= fixes where it starts, shift= fits k + shift)
        as a dashed line."""
        f = need_field(field)
        elems = _numeric(f)
        from collections import Counter
        counts = Counter(f.get(e) for e in elems)
        n = len(elems)
        xs = sorted(counts)
        if cumulative:
            pts, left = [], n
            for x in xs:
                pts.append([x, left / n])
                left -= counts[x]
        else:
            pts = [[x, counts[x] / n] for x in xs]
        if log:
            pts = [p for p in pts if p[0] > 0 and p[1] > 0]
        series = [{"name": f.name, "color": 0x4E79A7, "points": pts}]
        if fit:
            r = session.ns["fitPowerLaw"](f, kmin=kmin, shift=shift)
            a, k0, share = r["alpha"], r["kmin"], r["n"] / n
            sh = float(shift)
            top = max(xs)
            lo = k0 if k0 > 0 else min([x for x in xs if x > 0] or [1])   # a shifted fit can start at k = 0
            ks_ = [lo * (top / lo) ** (i / 40) for i in range(41)] if top > lo else [lo]
            if cumulative:
                curve = [[k, share * ((k + sh - 0.5) / (k0 + sh - 0.5)) ** (1 - a)] for k in ks_]
            else:
                curve = [[k, share * (a - 1) / (k0 + sh - 0.5) * ((k + sh - 0.5) / (k0 + sh - 0.5)) ** (-a)]
                         for k in ks_]
            series.append({"name": f"fit: α = {a:.2f} ± {r['sigma']:.2f}, k ≥ {k0}" + (f", in k + {sh:g}" if sh else ""), "color": 0xE15759,
                           "points": [p for p in curve if not log or p[1] > 0], "dash": True})
        op = ">=" if cumulative else "=="
        ylabel = f"fraction with {f.name} ≥ x" if cumulative else "fraction"
        return emit("line", f"{'Cumulative distribution' if cumulative else 'Distribution'} of {f.name}", f.name, ylabel,
                    [], series=series,
                    xq=f"{f.name} {op} {{x}}", logX=bool(log), logY=bool(log), dots=True)

    def plotLine(data, title="Chart", xlabel="x", ylabel="y", log=False, logX=None, logY=None, dots=False,
                 xrange=None, yrange=None, dashed=None, highlight=None, palette=None, links=None):
        """plotLine(data) draws a line chart of [(x, y), ...] pairs;
        plotLine({"infected": pts1, "recovered": pts2}) draws one line per
        series. log=true makes both axes logarithmic (or logX=/logY= one of
        them; points <= 0 are left out). dots=true marks each point. A chart
        with the same title replaces the last one, so calling it in a loop
        updates it. yrange=(lo, hi) fixes the y axis (e.g. (0.8, 1) for values
        near 1), xrange= the x axis. dashed=["fit", ...] draws those series
        dashed and without dots (for theory curves and fits), and
        highlight=["this network"] draws those series' points large, so a single
        point stands out among simulated ones. palette={"infected": red,
        "infected (theory)": red} sets series colors, e.g. to give a theory
        curve its data's color; a list goes in series order, and a color
        scale's name (palette="Set2") takes its colors in turn.
        links={name: elements} ties a line to nodes or edges: pointing at it
        highlights them, clicking selects them, and pointing at them in the
        graph thickens the line."""
        default = [0x4E79A7, 0xE15759, 0x59A14F, 0xF28E2B, 0x76B7B2, 0xB07AA1, 0xEDC948]
        if isinstance(data, dict):
            named = list(data.items())
        else:
            named = [(ylabel, data)]
        lx = bool(log) if logX is None else bool(logX)
        ly = bool(log) if logY is None else bool(logY)
        series = []
        if isinstance(palette, str) or type(palette).__name__ == "ColorScale":
            from . import scales
            palette = scales.get(palette).colors(max(len(named), 1))
        for i, (name, pts) in enumerate(named):
            clean = []
            for p in pts:
                x, y = float(p[0]), float(p[1])
                if (lx and x <= 0) or (ly and y <= 0):
                    continue
                clean.append([x, y])
            col = default[i % len(default)]
            if isinstance(palette, dict) and name in palette:
                col = colors_mod.to_rgba_int(palette[name], (0, 0, 0, 255))[0]
            elif isinstance(palette, (list, tuple)) and i < len(palette):
                col = colors_mod.to_rgba_int(palette[i], (0, 0, 0, 255))[0]
            rec = {"name": str(name), "color": col, "points": clean}
            if dashed is not None and str(name) in {str(d) for d in ([dashed] if isinstance(dashed, str) else dashed)}:
                rec["dash"] = True
            if highlight is not None and str(name) in {str(d) for d in ([highlight] if isinstance(highlight, str) else highlight)}:
                rec["big"] = True
            if links and name in links:
                from .model import elements_of
                rec["of"] = _ids(list(elements_of(links[name])))
            series.append(rec)
        return emit("line", str(title), str(xlabel), str(ylabel), [], series=series, logX=lx, logY=ly,
                    dots=bool(dots), **_ranges(xrange, yrange))

    def plotScatter(x, y=None, log=False, logX=None, logY=None, ends=False, title=None, xlabel=None, ylabel=None,
                    line=None, xrange=None, yrange=None, elements=None):
        """plotScatter(degree, betweenness) plots one dot per node (or edge) at
        (x, y), in its own color; pointing at a dot highlights its element and
        clicking selects it. plotScatter(age, ends=true) plots, for every edge,
        the value of a node field at one end against the other (both ways round
        for undirected edges), which shows assortative mixing. Data works too:
        plotScatter([(x, y), ...]) or plotScatter({"name": points, ...}).
        log=true uses log scales on both axes (logX=/logY= for one; values <= 0
        are left out). line=[(x0, y0), (x1, y1), ...] adds a reference line,
        e.g. y = x. xrange=/yrange=(lo, hi) fix the axes. elements= plots just
        those nodes or edges. Dragging a box around dots selects them; the box
        stays, drag it to move it, right-click it for the menu, double-click it
        to clear it. A chart with the same title replaces the last one."""
        palette = [0x4E79A7, 0xE15759, 0x59A14F, 0xF28E2B, 0x76B7B2, 0xB07AA1, 0xEDC948]
        lx = bool(log) if logX is None else bool(logX)
        ly = bool(log) if logY is None else bool(logY)
        import numbers
        num = lambda v: isinstance(v, numbers.Real) and not isinstance(v, bool) and v == v
        ok = lambda a, b: num(a) and num(b) and (not lx or a > 0) and (not ly or b > 0)
        series = []
        if isinstance(x, (list, tuple, dict)):
            named = list(x.items()) if isinstance(x, dict) else [("points", x)]
            for i, (name, pts) in enumerate(named):
                clean = [[float(p[0]), float(p[1])] for p in pts if ok(p[0], p[1])]
                series.append({"name": str(name), "color": palette[i % len(palette)], "points": clean})
            title = title or "Scatter plot"
        elif ends:
            f = need_field(x)
            if f.kind != NODE:
                raise GuessError("plotScatter(field, ends=true) takes a node field")
            pts, cols, ids, labels = [], [], [], []
            for e in session.graph._edges_list():
                a, b = f.get(e._n1), f.get(e._n2)
                pairs = [(a, b)] if e._directed else [(a, b), (b, a)]
                for u, v in pairs:
                    if ok(u, v):
                        pts.append([float(u), float(v)])
                        cols.append(_color([e]))
                        ids.append([["e", e._id], ["n", e._n1._id], ["n", e._n2._id]])
                        labels.append(f"{e._n1._name} – {e._n2._name}")
            series.append({"name": "edges", "color": 0x4E79A7, "points": pts, "colors": cols, "ids": ids,
                           "labels": labels})
            title = title or f"{f.name} at either end of each edge"
            xlabel = xlabel or f"{f.name} at one end"
            ylabel = ylabel or f"{f.name} at the other"
        else:
            if y is None:
                raise GuessError("plotScatter(x, y) takes two fields (or plotScatter(field, ends=true))")
            fx, fy = need_field(x), need_field(y)
            if fx.kind != fy.kind:
                raise GuessError("plotScatter needs two node fields or two edge fields")
            pts, cols, ids, labels = [], [], [], []
            from .model import elements_of
            for e in (fx.elements() if elements is None else elements_of(elements)):
                a, b = fx.get(e), fy.get(e)
                if ok(a, b):
                    pts.append([float(a), float(b)])
                    cols.append(_color([e]))
                    ids.append(_ids([e]))
                    labels.append(repr(e) if not isinstance(e, Node) else e._name)
            series.append({"name": what(fx), "color": 0x4E79A7, "points": pts, "colors": cols, "ids": ids,
                           "labels": labels})
            title = title or f"{fy.name} against {fx.name}"
            xlabel, ylabel = xlabel or fx.name, ylabel or fy.name
        if line is not None:
            series.append({"name": "", "color": 0x888888, "points": [[float(p[0]), float(p[1])] for p in line
                                                                     if ok(p[0], p[1])], "line": True})
        return emit("line", str(title), str(xlabel or "x"), str(ylabel or "y"), [], series=series, logX=lx, logY=ly,
                    scatter=True, **_ranges(xrange, yrange))

    def showDendrogram(merges=None, nodes=None, heights=None, cut=None, field=None, title=None, paint=False):
        """showDendrogram() draws the tree of the last walktrapClusters() or
        fastGreedyClusters(); showDendrogram(merges, nodes) draws any
        hierarchy: merges is a list of pairs in merge order, where 0..n-1 are
        the nodes (leaves) and merge i makes cluster n + i (igraph's and
        scipy's convention). heights= gives each merge's height (default: its
        step). cut=k colors the k groups left when the last merges are undone,
        and field="name" also stores each node's group (0 = largest) in a node
        field. Pointing at a branch highlights its nodes; clicking selects them."""
        if merges is None:
            last = getattr(session, "last_dendrogram", None)
            if not last:
                raise GuessError("no hierarchy yet: run walktrapClusters() or fastGreedyClusters(), "
                                 "or pass showDendrogram(merges, nodes)")
            merges, leaves = last["merges"], last["nodes"]
            title = title or last["title"]
            heights = heights if heights is not None else last.get("heights")
        else:
            leaves = list(nodes) if nodes is not None else session.graph._nodes_list()
        leaves = [x for x in leaves if isinstance(x, Node)]
        n = len(leaves)
        merges = [(int(a), int(b)) for a, b in merges]
        if n < 1:
            raise GuessError("showDendrogram: no nodes")
        for i, (a, b) in enumerate(merges):
            if not (0 <= a < n + i and 0 <= b < n + i) or a == b:
                raise GuessError(f"showDendrogram: merge {i} ({a}, {b}) refers to a cluster that doesn't exist yet")
        hs = [float(h) for h in heights] if heights is not None else [float(i + 1) for i in range(len(merges))]
        if len(hs) != len(merges):
            raise GuessError("showDendrogram: one height per merge")
        kids = {n + i: (a, b) for i, (a, b) in enumerate(merges)}
        parent = {}
        for c, (a, b) in kids.items():
            parent[a] = parent[b] = c
        roots = [c for c in list(range(n)) + list(kids) if c not in parent]
        order, span = [], {}

        def walk(c):                                   # leaves left to right, without recursion limits
            stack = [(c, False)]
            while stack:
                x, done = stack.pop()
                if x < n:
                    span[x] = (len(order), len(order))
                    order.append(x)
                elif done:
                    a, b = kids[x]
                    span[x] = (min(span[a][0], span[b][0]), max(span[a][1], span[b][1]))
                else:
                    a, b = kids[x]
                    stack += [(x, True), (b, False), (a, False)]
        for r in roots:
            walk(r)
        xpos = {}
        for c in range(n):
            xpos[c] = span[c][0]
        clusters = []
        for i, (a, b) in enumerate(merges):
            c = n + i
            xpos[c] = (xpos[a] + xpos[b]) / 2
            ya = 0.0 if a < n else hs[a - n]
            yb = 0.0 if b < n else hs[b - n]
            clusters.append({"x": xpos[c], "y": hs[i], "a": [xpos[a], ya], "b": [xpos[b], yb],
                             "lo": span[c][0], "hi": span[c][1]})
        groups = []
        if cut is not None:
            k = max(1, int(cut))
            alive = set(range(n))
            for i, (a, b) in enumerate(merges):
                if len(alive) <= k:
                    break
                alive -= {a, b}
                alive.add(n + i)
            # largest first; ties by the smallest node index (the position in `nodes`) in each group
            ranked = sorted(alive, key=lambda c: (-(span[c][1] - span[c][0]), min(order[span[c][0]:span[c][1] + 1])))
            palette = [0x4E79A7, 0xE15759, 0x59A14F, 0xF28E2B, 0x76B7B2, 0xB07AA1, 0xEDC948, 0xFF9DA7,
                       0x9C755F, 0x86BCB6]
            groups, j = [], 0
            for c in ranked:
                if span[c][1] > span[c][0]:
                    col = palette[j % len(palette)]
                    j += 1
                else:
                    col = 0xB4B4B4                         # a group of one node: gray
                groups.append([span[c][0], span[c][1], col, (hs[c - n] if c >= n else 0.0)])
            if paint:
                for lo, hi, col, _h in groups:
                    for pos in range(lo, hi + 1):
                        leaves[order[pos]].color = f"{(col >> 16) & 255},{(col >> 8) & 255},{col & 255}"
            if field is not None:
                from .model import INT
                f = session.graph.addNodeField(str(field), INT, -1)
                for j, (lo, hi, _c, _h) in enumerate(groups):
                    for pos in range(lo, hi + 1):
                        f.set(leaves[order[pos]], j)
                print(f"{len(groups)} groups in {field}")
        leaf_rec = [{"id": leaves[c]._id, "label": str(leaves[c]._vals.get("label") or leaves[c]._name)} for c in order]
        return emit("dendrogram", str(title or "Dendrogram"), "", "height", [], leaves=leaf_rec,
                    clusters=clusters, dgroups=groups)

    def _sizes(f):
        groups = sorted(group_by(f.elements(), f), key=len, reverse=True)
        return [{"label": _label(getattr(grp[0], f.name)), "value": len(grp),
                 "color": _color(grp), "ids": _ids(grp), "q": f"{f.name} == {getattr(grp[0], f.name)!r}"}
                for grp in groups]

    def plotSizes(field, horizontal=False):
        """Bar chart of how many elements share each value of field (largest first).
        horizontal=true draws a row per value, which leaves room for long names."""
        f = need_field(field)
        return emit("bar", f"{f.name} group sizes", f.name, f"number of {what(f)}", _sizes(f), horizontal=bool(horizontal))

    def plotSizesPie(field):
        """Pie chart of how many elements share each value of field."""
        f = need_field(field)
        return emit("pie", f"{f.name} group sizes", f.name, f"number of {what(f)}", _sizes(f))

    def plotChord(field, weight=None, count=12):
        """Chord diagram of the links between the groups of a node field: each
        group an arc on a circle (its length the group's total links), each
        ribbon the links between two groups (its width at each end the flow out
        of that end; a ribbon back into the same arc is the links inside a
        group). Directed edges count from source to target; undirected ones
        both ways. weight= (an edge field) sums it instead of counting edges.
        Click an arc to select its nodes, a ribbon to select its edges.
        Chord diagrams read best with about ten groups (Wang et al.,
        CHORDination, 2024): beyond count (12) the smallest groups are merged
        into "(other)"; count=0 shows them all. With directed edges each
        ribbon fades from its main source to its target, as that study's
        experts preferred."""
        f = need_field(field)
        if f.kind != NODE:
            raise GuessError("plotChord(field) needs a node field, e.g. plotChord(dept)")
        wf = need_field(weight) if weight is not None else None
        if wf is not None and wf.kind != EDGE:
            raise GuessError("plotChord(field, weight) needs an edge field for weight, e.g. weight=weight")
        groups = sorted(group_by(f.elements(), f), key=len, reverse=True)
        other = []
        if count and len(groups) > int(count):
            other = [n for grp in groups[int(count) - 1:] for n in grp]
            groups = groups[:int(count) - 1] + [other]
        at = {}
        for i, grp in enumerate(groups):
            for nd in grp:
                at[nd._id] = i
        k = len(groups)
        M = [[0.0] * k for _ in range(k)]
        edges = {}
        for e in session.graph._edges_list():
            i, j = at.get(e._n1._id), at.get(e._n2._id)
            if i is None or j is None:
                continue
            w = wf.get(e) if wf is not None else 1
            w = float(w) if isinstance(w, (int, float)) and not isinstance(w, bool) and w > 0 else 0.0
            M[i][j] += w
            if not e._directed and i != j:
                M[j][i] += w
            edges.setdefault((min(i, j), max(i, j)), []).append(e)
        items = [{"label": "(other)" if grp is other else _label(getattr(grp[0], f.name)), "value": sum(M[i]),
                  "color": 0x9999AA if grp is other else _color(grp), "ids": _ids(grp),
                  **({} if grp is other else {"q": f"{f.name} == {getattr(grp[0], f.name)!r}"})}
                 for i, grp in enumerate(groups)]
        chords = [{"a": i, "b": j, "ab": M[i][j], "ba": M[j][i], "ids": _ids(es)}
                  for (i, j), es in sorted(edges.items()) if M[i][j] + M[j][i] > 0]
        unit = wf.name if wf is not None else "edges"
        directed = any(e._directed for e in session.graph._edges_list())
        return emit("chord", f"{f.name} chord diagram", f.name, unit, items, chords=chords, directed=directed)

    def plotDistrib(field, sortField=None, log=False, horizontal=False):
        """Each element's value of field, in rank order (or ordered by sortField).
        log=true draws the values on a log axis; horizontal=true draws a row
        per element, largest at the top. Dragging across bars selects them; the
        range stays, drag it to move it, right-click it for the menu,
        double-click it to clear it."""
        f = need_field(field)
        order = sort_by(f.elements(), need_field(sortField) if sortField is not None else f, descending=True)
        items = [{"label": repr(e), "value": f.get(e) if isinstance(f.get(e), (int, float)) else 0,
                  "color": _color([e]), "ids": _ids([e])} for e in order]
        return emit("distrib", f"Distribution of {f.name}", f"rank-ordered {what(f)}", f.name, items, logY=bool(log),
                    horizontal=bool(horizontal))


    def showMatrix(order=None, weight=None, nodes=None, title=None, numbers=False, rows=None, cols=None, matrix=None):
        """showMatrix() draws the adjacency matrix: a row and a column per
        node, and a dark cell where an edge joins them (darker for a bigger
        `weight` field value, when given). order=field sorts the rows and
        columns by that field (a community, a group, a degree), with lines
        between groups, so blocks and nested patterns show; nodes= limits it
        to some nodes. Rows run from the sending node to the receiving one
        for directed edges. Parallel edges add up; an undirected self-edge
        counts 2 on the diagonal (1 if directed), as in the usual definition.
        order="rcm" (reverse Cuthill-McKee) or order="seriation" (spectral, by
        the Fiedler vector) reorder rows and columns so that ties gather near
        the diagonal and blocks show without a field; order="dendrogram"
        uses the leaf order of the last hierarchy (hierarchicalClusters,
        walktrapClusters, ...).
        numbers=true writes each cell's value, zeros included (for small
        matrices). rows= and cols= give two sets of nodes for a rectangular
        matrix, e.g. the incidence matrix of a two-mode network:
        showMatrix(rows=(kind == 'group'), cols=(kind == 'person'), numbers=true).
        Hovering a cell highlights its edge and two nodes; clicking selects
        them. Up to 600 rows and columns. matrix= draws a matrix of values
        for every pair instead of the edges (communication(...),
        readMatrix(...); m.show() does the same)."""
        g = session.graph
        perm = str(order).lower() if isinstance(order, str) and str(order).lower() in ("rcm", "seriation", "dendrogram") else None
        f = need_field(order) if order is not None and perm is None else None
        if perm == "dendrogram":
            last = getattr(session, "last_dendrogram", None)
            if not last:
                raise GuessError('order="dendrogram" needs a hierarchy first, e.g. hierarchicalClusters()')
            from .cohesion import leaf_order
            rank = {last["nodes"][i]: r for r, i in enumerate(leaf_order(len(last["nodes"]), last["merges"]))}
        else:
            rank = _matrix_rank(g, perm) if perm else None
        import re as _re

        def natural(name):
            # n2 before n10: numbers inside names compare as numbers
            return [(0, int(t), "") if t.isdigit() else (1, 0, t.lower()) for t in _re.split(r"(\d+)", str(name)) if t]

        def key(n):
            if rank is not None:
                return (False, rank.get(n, 0), natural(n.name))
            v = f.get(n) if f is not None else None
            return (v is None, v if not isinstance(v, str) else v.lower(), natural(n.name))

        def shown(n):
            lab = getattr(n, "label", None)
            return str(lab) if lab not in (None, "") else n.name

        def ordered(seq):
            out = [n for n in seq if isinstance(n, Node) and n.visible]
            try:
                out.sort(key=key)
            except TypeError:
                out.sort(key=lambda n: (str(key(n)[1]), natural(n.name)))
            return out
        rect = rows is not None or cols is not None
        if rect:
            if rows is None or cols is None:
                raise GuessError("showMatrix needs both rows= and cols= for a rectangular matrix")
            rpool, cpool = ordered(rows), ordered(cols)
        else:
            rpool = cpool = ordered(nodes if nodes is not None else g.nodes)
        if max(len(rpool), len(cpool)) > 600:
            raise GuessError(f"showMatrix draws at most 600 rows and columns ({max(len(rpool), len(cpool))} given): pass nodes=")
        rat = {n._id: i for i, n in enumerate(rpool)}
        cat = {n._id: i for i, n in enumerate(cpool)}
        w = need_field(weight) if weight is not None else None
        acc = {}

        def put(r, c, v, eid):
            if (r, c) in acc:
                acc[(r, c)][0] += v
            else:
                acc[(r, c)] = [v, eid]
        if matrix is not None:      # a communication or other node matrix: a cell for every pair
            import math as _math
            eid = {}
            for e in g.edges:
                eid.setdefault((e._n1._id, e._n2._id), e._id)
                eid.setdefault((e._n2._id, e._n1._id), e._id)
            pos = {v._id: i for i, v in enumerate(matrix.nodes)}
            for n1 in rpool:
                for n2 in cpool:
                    i, j = pos.get(n1._id), pos.get(n2._id)
                    if i is None or j is None or i == j:
                        continue
                    x = float(matrix.values[i, j])
                    if _math.isfinite(x) and x != 0:
                        acc[(rat[n1._id], cat[n2._id])] = [x, eid.get((n1._id, n2._id), -1)]
        for e in (g.edges if matrix is None else ()):
            if not e.visible:
                continue
            v = w.get(e) if w is not None else 1
            v = float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else 1.0
            a, b = e._n1._id, e._n2._id
            if a == b:
                if a in rat and a in cat:
                    put(rat[a], cat[a], v if e.directed else 2 * v, e._id)
                continue
            if a in rat and b in cat:
                put(rat[a], cat[b], v, e._id)
            if not e.directed and b in rat and a in cat:
                put(rat[b], cat[a], v, e._id)
        cells = [[r, c, (int(v) if float(v).is_integer() else round(v, 4)), eid] for (r, c), (v, eid) in acc.items()]
        groups = [_label(f.get(n)) for n in rpool] if f is not None else None
        cgroups = [_label(f.get(n)) for n in cpool] if f is not None and rect else None
        name = title or (("Incidence matrix" if rect else "Adjacency matrix") + (f" by {f.name}" if f is not None else ""))
        extra = {}
        if rect:
            extra.update(clabels=[shown(n) for n in cpool], cids=[n._id for n in cpool], cgroups=cgroups)
        return emit("matrix", name, "", "", [], labels=[shown(n) for n in rpool], ids=[n._id for n in rpool],
                    cells=cells, groups=groups, weighted=w is not None or matrix is not None, numbers=bool(numbers), **extra)

    def liveCharts(on=True):
        """liveCharts() makes every chart live, now and from now on: each is
        recomputed after any command that changes the graph or the display.
        liveCharts(False) turns that off. (The Live button on a chart does it
        for one chart.)"""
        session.all_live = bool(on)
        if on:
            session.live_charts.update(session.chart_recipes)
            session._refresh_live()
        else:
            for cid in list(session.live_charts):
                session.emit({"type": "liveState", "id": cid, "live": False})
            session.live_charts.clear()

    def exportChart(chart=None, filename="chart.png"):
        """exportChart(chart, "name.pdf") saves a chart as an image: .svg
        (vector, colors and fonts written in), .png (three times screen
        resolution), .pdf (vector) or .json (a Vega-Lite spec with the data
        in it, for the Vega editor or Altair). chart is what a chart command returned
        (c = plotHistogram(degree)), a chart's title, or None for the newest
        chart. Like exportPNG, the file is downloaded, or added to the zip
        after startImages(), so a loop can save one per step:
            startImages("charts.zip")
            for f in [degree, pagerank, betweenness]:
                plotHistogram(f).save(f.name + ".svg")
            stopImages()
        The same as the save button in the chart's title bar."""
        import os
        shown = session.__dict__.get("shown_charts", {})
        if chart is None:
            if not shown:
                raise GuessError("no chart to save yet: make one first, e.g. plotHistogram(degree)")
            cid = next(reversed(shown))
        elif isinstance(chart, Chart):
            cid = chart._id
        else:
            key = getattr(chart, "_id", None) or str(chart)
            cid = key if key in shown else next((c for c, t in reversed(shown.items()) if t == key), None)
            if cid is None:
                titles = ", ".join(repr(t) for t in list(shown.values())[-5:]) or "none yet"
                raise GuessError(f"no chart called {key!r}; the latest: {titles}")
        name = os.path.basename(str(filename)) or "chart.png"
        fmt = name.rsplit(".", 1)[-1].lower() if "." in name else ""
        if fmt not in ("svg", "png", "pdf", "json"):
            raise GuessError(f'exportChart saves .svg, .png, .pdf or .json (Vega-Lite), not "{name}"')
        session.flush()
        session.emit({"type": "exportChart", "id": cid, "format": fmt, "name": name})

    for fn in (plotHistogram, plotFrequency, plotLine, plotScatter, showDendrogram, showMatrix, plotSizes, plotSizesPie, plotChord, plotDistrib, liveCharts, exportChart):
        session.register_command(fn.__name__, fn)


def _matrix_rank(g, how):
    """{node: position} ordering the adjacency matrix: reverse Cuthill-McKee, or spectral
    seriation (each component by its Fiedler vector, largest component first)."""
    import numpy as np
    from .groups import matrix_order
    nodes = [n for n in g._nodes_list() if n.visible]
    if how == "rcm":
        return {n: i for i, n in enumerate(matrix_order(nodes))}
    idx = {n: i for i, n in enumerate(nodes)}
    A = np.zeros((len(nodes), len(nodes)))
    for e in g._edges_list():
        i, j = idx.get(e._n1), idx.get(e._n2)
        if i is not None and j is not None and i != j:
            A[i, j] = A[j, i] = 1
    seen, comps = set(), []
    for s in range(len(nodes)):
        if s in seen:
            continue
        comp, stack = [], [s]
        seen.add(s)
        while stack:
            v = stack.pop()
            comp.append(v)
            for u in np.flatnonzero(A[v]).tolist():
                if u not in seen:
                    seen.add(u)
                    stack.append(u)
        comps.append(sorted(comp))
    out = []
    for c in sorted(comps, key=len, reverse=True):
        if len(c) < 3:
            out += c
            continue
        M = A[np.ix_(c, c)]
        L = np.diag(M.sum(1)) - M
        fiedler = np.linalg.eigh(L)[1][:, 1]
        if fiedler[0] > fiedler[-1]:
            fiedler = -fiedler                       # a fixed orientation, so reruns agree
        out += [c[k] for k in np.argsort(fiedler, kind="stable")]
    return {nodes[i]: r for r, i in enumerate(out)}
