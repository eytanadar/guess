"""Richer node and edge drawing: pie-chart nodes, borders by field, and edge
bundling (Cytoscape's enhancedGraphics, Gephi's edge bundling).

    pieChart([sales, support, rnd])     each node a pie of those numeric fields
    pieChart(shares)                    each node a pie of its own list of values
                                        (a text field: v1.shares = [12, 21, 12])
    pieNeighbors(dept)                  each node a pie of its neighbors' depts
    removePies()
    borderBy(dept)                      a border color per value (wider borders)
    bundleEdges(louvain_class)       route edges between groups through
                                        their centers, so parallel flows merge
    removeBundles()
"""
import math
import re
from collections import Counter

from . import colors
from .model import Field, GuessError, NODE, STRING, group_by, note

MAX_SLICES = 8
_NUMBER = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


def slice_values(value):
    """The numbers in a pie list: [12, 21, 12], "12,21,12", "12 21 12" or "[12; 21]"."""
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        items = value
    else:
        items = _NUMBER.findall(str(value))
    out = []
    for x in items:
        try:
            v = float(x)
        except (TypeError, ValueError):
            v = 0.0
        out.append(v if v == v and v > 0 else 0.0)
    return out


def install(session):
    g = session.graph
    view = session.view

    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def _field_arg(f, what, kind=NODE):
        from .model import as_field
        return as_field(session.graph, f, what, (kind,))

    def mark_all():
        for n in g._nodes_list():
            g._mark(n)
        # a legend for the slices (replacing an earlier pie legend)
        from .visuals import Legend
        old = getattr(view, "pie_legend", None)
        if old is not None:
            view.legends.pop(old, None)
        view.pie_legend = None
        if view.pie:
            lg = Legend(view, view.next_id())
            for label, c in zip(view.pie["labels"], view.pie["colors"]):
                lg.add(c, label)
            view.legends[lg._id] = lg
            view.pie_legend = lg._id
            # say so when some nodes keep their own drawing
            from .grouprep import spec_of
            grp = getattr(session, "groups", {})
            live = [g._node_ids[i] for i in grp if i in g._node_ids and g._alive(g._node_ids[i])]
            mats = sum(1 for n in live if grp[n._id].get("matrix"))
            own = sum(1 for n in live if not grp[n._id].get("matrix") and spec_of(n))
            if mats or own:
                print("not drawn as pies: " + ", ".join(
                    x for x in (f"{mats} matrices (they keep their matrix)" if mats else "",
                                f"{own} groups drawn with showGroupsAs" if own else "") if x))
        view.changed()

    @cmd
    def pieChart(fields, palette=None, labels=None):
        """Draw each node as a pie whose slices are its values of some fields.

        Arguments:
            fields   a list of numeric fields, one slice each; or one text
                     field holding each node's own list of values: v1.f =
                     [12, 21, 12] gives v1 three slices (slice k has the same
                     color on every node)
            palette  the slice colors: a list of colors, or a color scale's
                     name such as "Set2" (see palettes). Default: distinct
                     colors
            labels   names for the slices in the legend (default: the field
                     names)

        Example: pieChart([f1, f2, f3])"""
        from . import scales
        if isinstance(palette, (str, scales.ColorScale)):
            k = len(fields) if isinstance(fields, (list, tuple)) else 12
            palette = scales.get(palette).colors(max(k, 12))
        fs = [_field_arg(f, "pieChart") for f in (fields if isinstance(fields, (list, tuple)) else [fields])]
        if not fs:
            raise GuessError("pieChart needs at least one field")
        if len(fs) == 1 and fs[0].type == STRING:
            f = fs[0]
            k = max((len(slice_values(f.get(n))) for n in g._nodes_list()), default=0)
            if not k:
                raise GuessError(f"no node has a list of numbers in '{f.name}' "
                                 f"(set one with: v.{f.name} = [12, 21, 12])")
            names = [str(x) for x in labels][:k] if labels else []
            names += [f"{f.name}[{i}]" for i in range(len(names), k)]
            cols = list(palette) if palette else colors.distinctColors(k)
            cols = (cols * (k // max(len(cols), 1) + 1))[:k]
            view.pie = {"mode": "list", "field": f.name, "labels": names,
                        "colors": [colors.normalize(c) for c in cols]}
            mark_all()
            return
        for f in fs:
            if f.type == STRING:
                raise GuessError(f"pieChart: '{f.name}' is a text field; give numeric fields, "
                                 f"or one text field holding lists (pieChart({f.name}))")
        cols = list(palette) if palette else colors.distinctColors(len(fs))
        names = [str(x) for x in labels][:len(fs)] if labels else []
        names += [f.name for f in fs[len(names):]]
        view.pie = {"mode": "fields", "fields": [f.name for f in fs],
                    "labels": names, "colors": [colors.normalize(c) for c in cols[:len(fs)]]}
        mark_all()

    @cmd
    def pieNeighbors(field):
        """Draw each node as a pie of its neighbors' values of a categorical
        field (the most common values; the rest as "other").

        Arguments:
            field  the categorical node field, e.g. dept"""
        f = _field_arg(field, "pieNeighbors")
        common = [v for v, _ in Counter(f.get(n) for n in g._nodes_list()).most_common()]
        keep = common[:MAX_SLICES - 1] if len(common) > MAX_SLICES else common
        labels = [str(v) for v in keep] + (["other"] if len(common) > len(keep) else [])
        cols = colors.distinctColors(len(keep)) + (["200,200,200"] if len(labels) > len(keep) else [])
        view.pie = {"mode": "neighbors", "field": f.name, "values": keep, "labels": labels, "colors": cols}
        mark_all()

    @cmd
    def removePies():
        """Draw nodes normally again (after pieChart / pieNeighbors)."""
        view.pie = None
        mark_all()

    @cmd
    def borderBy(field, width=2.5):
        """Give node borders a distinct color per value of a field (as colorize
        does for fills) and widen them. Nodes with no value keep their border.

        Arguments:
            field  the node field to color borders by
            width  the border width (one width for the whole display)"""
        f = _field_arg(field, "borderBy")
        grps = sorted((g_ for g_ in group_by(f.elements(), f) if f.get(next(iter(g_))) not in (None, "")),
                      key=len, reverse=True)
        for grp, c in zip(grps, colors.distinctColors(len(grps), seed=7)):
            grp.strokecolor = c
        view.border_width = float(width)
        view.changed()

    @cmd
    def bundleEdges(field=None, strength=0.85, method=None, neighbors=10, angleStrength=1.2,
                    stiffness=0.1, compatibility=0.6, cycles=6, distortion=2.0):
        """Bundle edges that run alike, so the main flows stand out of a
        hairball. Layouts and removeBundles() straighten them again. Four
        methods:
          bundleEdges()                 MINGLE (multilevel, saves "ink"): fast,
                                        tree-like bundles; good for large graphs
          bundleEdges(method="fdeb")    force-directed edge bundling: smooth,
                                        organic curves; up to a few thousand edges
          bundleEdges(method="path")    edge-path bundling (Wallinger et al.
                                        2022): an edge follows a path of other
                                        edges between its ends, so a bundle
                                        never suggests a tie that isn't there
          bundleEdges(louvain_class)    through the centers of the groups of a
                                        node field

        Arguments:
            field          a node field: bundle edges through the centers of
                           its groups (default: a geometric method)
            strength       0 to 1: how far to pull toward the bundles (0 =
                           straight lines)
            method         "mingle", "fdeb" or "path" (default: "mingle" when
                           no field is given)
            neighbors      MINGLE: how many edges each is compared with
            angleStrength  MINGLE: higher allows sharper turns
            stiffness      FDEB: the stiffness of each edge
            compatibility  FDEB: 0 to 1, how alike edges must be to attract
            cycles         FDEB: how many rounds of refinement
            distortion     path: how much longer than the edge its path may
                           be (2: twice as long)"""
        session.view.routing = None           # bundles replace routeEdges' routes
        _bundle_now(field, strength, method, neighbors, angleStrength, stiffness, compatibility, cycles, distortion)
        # dragging a node bundles again when that's quick (MINGLE: about 0.5 s for 1,500 edges; FDEB is slower)
        quick = field is not None and method is None or len(g._edges_list()) <= (500 if method == "fdeb" else 2000)
        session.view.routing = {"method": "bundle", "live": quick,
                                "args": [getattr(field, "name", field), strength, method, neighbors,
                                         angleStrength, stiffness, compatibility, cycles, distortion]}

    def live_rebundle():
        """After nodes move (a drag ends): bundle again as bundleEdges() was called."""
        import contextlib, io
        routing = session.view.routing
        with contextlib.redirect_stdout(io.StringIO()):
            _bundle_now(*routing["args"])
        session.view.routing = routing
    session._live_rebundle = live_rebundle

    def _bundle_now(field, strength, method, neighbors, angleStrength, stiffness, compatibility, cycles, distortion=2.0):
        beta = min(max(float(strength), 0.0), 1.0)
        if field is None or method is not None:
            m = str(method or "mingle").lower()
            if m not in ("mingle", "fdeb", "path"):
                raise GuessError('method should be "mingle", "fdeb" or "path" (or give a field to bundle by groups)')
            if m == "path":
                _bundle_paths(beta, float(distortion))
                return
            _bundle_geometric(m, beta, neighbors=int(neighbors), angle_strength=float(angleStrength),
                              stiffness=float(stiffness), threshold=float(compatibility), cycles=int(cycles))
            return
        f = _field_arg(field, "bundleEdges")
        beta = min(max(float(strength), 0.0), 1.0)
        cent = {}
        for grp in group_by(f.elements(), f):
            xs = [_c(n, "x") for n in grp]
            ys = [_c(n, "y") for n in grp]
            cent[f.get(grp[0])] = (sum(xs) / len(xs), sum(ys) / len(ys))
        n_bundled = 0
        for e in g._edges_list():
            a, b = e._n1, e._n2
            ga, gb = f.get(a), f.get(b)
            if a is b or ga == gb:
                g.set_bends(e, None)
                continue
            (pa, pb), stubs = _ends(e)
            sa, sb = (stubs or [None, None])
            ctrl = [pa, *([sa] if sa else []), cent[ga], cent[gb], *([sb] if sb else []), pb]
            last = len(ctrl) - 1
            # straighten by (1 - beta) toward the chord (Holten's bundling strength)
            ctrl = [(beta * x + (1 - beta) * (pa[0] + (pb[0] - pa[0]) * i / last),
                     beta * y + (1 - beta) * (pa[1] + (pb[1] - pa[1]) * i / last)) for i, (x, y) in enumerate(ctrl)]
            g.set_bends(e, _bspline(ctrl, 14)[1:-1])
            n_bundled += 1
        note(f"bundled {n_bundled} edges between {len(cent)} groups")

    def _bundle_paths(beta, distortion):
        from . import bundling
        nodes, es = g._nodes_list(), g._edges_list()
        ix = {n._id: k for k, n in enumerate(nodes)}
        xy = [(_c(n, "x"), _c(n, "y")) for n in nodes]
        paths = bundling.edge_paths(xy, [(ix[e._n1._id], ix[e._n2._id]) for e in es],
                                    directed=any(e._directed for e in es), distortion=distortion)
        for e, path in zip(es, paths):
            pts = None if path is None else _toward_chord(_bspline([xy[k] for k in path], 8 * len(path)), beta)[1:-1]
            g.set_bends(e, pts or None)
        note(f"bundled {sum(p is not None for p in paths)} of {len(es)} edges along paths (edge-path bundling)")

    def _bundle_geometric(method, beta, **opts):
        from . import bundling
        edges, coords, flipped = [], [], []
        stubs = []
        for e in g._edges_list():
            a, b = e._n1, e._n2
            (pa, pb), st = _ends(e)
            sa, sb = st or [None, None]
            pa, pb = sa or pa, sb or pb                  # NodeTrix: bundle from just outside the matrix sides
            if a is b or pa == pb:
                g.set_bends(e, None)
                continue
            # undirected edges run left to right, so edges drawn either way can bundle
            flip = not e._directed and (pa[0], pa[1]) > (pb[0], pb[1])
            if flip:
                pa, pb = pb, pa
            edges.append(e)
            coords.append((*pa, *pb))
            flipped.append(flip)
            stubs.append((sa is not None, sb is not None))
        if not edges:
            print("no edges to bundle")
            return
        if method == "fdeb":
            if len(edges) > 6000:
                raise GuessError(f"{len(edges)} edges is too many for FDEB (up to about 6,000); "
                                 'try bundleEdges() (MINGLE)')
            paths = bundling.fdeb(coords, stiffness=opts["stiffness"], threshold=opts["threshold"],
                                  cycles=opts["cycles"])
        else:
            paths = bundling.mingle(coords, neighbors=opts["neighbors"], angle_strength=opts["angle_strength"])
        bundled = 0
        for e, path, flip, stub in zip(edges, paths, flipped, stubs):
            if method == "mingle":
                path = _bspline(path, 6 * len(path)) if len(path) > 2 else path   # smooth the meeting points
            pts = _toward_chord(path, beta)
            if flip:
                pts = pts[::-1]
            # a NodeTrix end's path starts at its stub point, so that point is a bend too
            inner = pts[(0 if stub[0] else 1):(len(pts) if stub[1] else -1)]
            g.set_bends(e, inner or None)
            bundled += bool(inner)
        note(f"bundled {bundled} edges ({'MINGLE' if method == 'mingle' else 'FDEB'})")

    def _ends(e):
        """((a, b), stubs): the edge's end points (a NodeTrix matrix end at its
        member's row or column) and, for each matrix end, a point a little out
        from the side (None at a plain node; [] when neither end is a matrix)."""
        from .groups import edge_ends
        ea, eb = edge_ends(session, e)
        ends = ((ea[0], ea[1]), (eb[0], eb[1]))
        if not (ea[2] or ea[3] or eb[2] or eb[3]):
            return ends, []
        out = [(p[0] + p[2] * STUB, p[1] + p[3] * STUB) if (p[2] or p[3]) else None for p in (ea, eb)]
        return ends, out

    @cmd
    def removeBundles():
        """Draw edges straight again after bundleEdges."""
        g.clear_bends()


STUB = 18   # how far a bundled NodeTrix link runs straight out of its matrix before it bends


def _toward_chord(path, beta):
    """Blend a polyline toward the straight line between its ends (beta 1:
    unchanged, 0: straight), point by point at the same fraction of length."""
    if beta >= 1 or len(path) < 3:
        return [tuple(map(float, p)) for p in path]
    (x0, y0), (x1, y1) = path[0], path[-1]
    lengths = [0.0]
    for (ax, ay), (bx, by) in zip(path, path[1:]):
        lengths.append(lengths[-1] + math.hypot(bx - ax, by - ay))
    total = lengths[-1] or 1.0
    out = []
    for (x, y), d in zip(path, lengths):
        t = d / total
        cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        out.append((beta * x + (1 - beta) * cx, beta * y + (1 - beta) * cy))
    return out


def _c(n, axis):
    v = n.x if axis == "x" else n.y
    s = n.width if axis == "x" else n.height
    try:
        return float(v) + float(s) / 2
    except (TypeError, ValueError):
        return 0.0


def _bspline(ctrl, samples):
    """Points on a clamped cubic B-spline through the ends of `ctrl`."""
    p = [ctrl[0], ctrl[0]] + list(ctrl) + [ctrl[-1], ctrl[-1]]
    out = []
    segs = len(p) - 3
    for k in range(samples + 1):
        t = k / samples * segs
        i = min(int(t), segs - 1)
        u = t - i
        b0 = (1 - u) ** 3 / 6
        b1 = (3 * u ** 3 - 6 * u ** 2 + 4) / 6
        b2 = (-3 * u ** 3 + 3 * u ** 2 + 3 * u + 1) / 6
        b3 = u ** 3 / 6
        out.append((b0 * p[i][0] + b1 * p[i + 1][0] + b2 * p[i + 2][0] + b3 * p[i + 3][0],
                    b0 * p[i][1] + b1 * p[i + 1][1] + b2 * p[i + 2][1] + b3 * p[i + 3][1]))
    out[0], out[-1] = ctrl[0], ctrl[-1]
    return out


__all__ = ["install", "math"]
