"""Tools for the mathematics of networks (Newman, Networks, ch. 6): region
adjacency networks from maps, graph coloring, edge crossings, expanding a
multiplex network into layers, and spectra."""
import math

import numpy as np

from .algorithms import store_partition
from .model import GuessError, Node


def install(session):
    reg = session.register_command

    def g():
        return session.graph

    def makeFromMap(region="usa"):
        """Makes the network of neighboring regions on a map: an edge wherever two
        share a border (touching at a single point, like the Four Corners,
        doesn't count). Nodes get `abbrev`, `latitude`, `longitude` (and
        `continent` for countries) and are placed on a map. Such networks are
        planar (when each region is one piece of land), which is why four colors
        always suffice to color a map. Data: Natural Earth 1:50m, public domain.

        Arguments:
            region  "usa" (default; the lower 48 states) or "world" (countries)"""
        from . import regiondata
        key = str(region).lower()
        data = {"usa": regiondata.USA, "us": regiondata.USA, "world": regiondata.WORLD}.get(key)
        if data is None:
            raise GuessError('makeFromMap knows "usa" and "world"')
        import networkx as nx
        G = nx.Graph()
        for name, info in data["nodes"].items():
            attrs = {"label": name, "abbrev": info["abbrev"], "longitude": info["pos"][0], "latitude": info["pos"][1]}
            if "continent" in info:
                attrs["continent"] = info["continent"]
            G.add_node(name.replace(" ", "_").replace(".", "").replace("'", "").replace("-", "_").replace(",", ""),
                       **attrs)
        ident = {name: name.replace(" ", "_").replace(".", "").replace("'", "").replace("-", "_").replace(",", "")
                 for name in data["nodes"]}
        G.add_edges_from((ident[a], ident[b]) for a, b in data["edges"])
        session.ns["fromNetworkX"](G)
        if key in ("usa", "us"):
            session.ns["geoLayout"](projection="albers", map="usa")
        else:
            session.ns["geoLayout"](projection="equirectangular", map="world")

    def colorGraph(strategy="DSATUR", show=True, name="color_class"):
        """Gives every node a color class (0, 1, 2, ...) so that no two neighbors
        share one, using as few as it can find (greedy coloring). Returns the
        classes (as groups, largest first: len(colorGraph()) is the number of
        colors). Planar networks (maps) never need more than four, though greedy
        methods sometimes use five.

        Arguments:
            strategy  the order nodes are colored in: "DSATUR" (default),
                      "largest_first", "smallest_last" or "random_sequential"
            show      true (default) also colors the nodes by class
            name      node field to store the class in (default "color_class")"""
        import networkx as nx
        strategies = {"dsatur": "saturation_largest_first", "largest_first": "largest_first",
                      "smallest_last": "smallest_last", "random_sequential": "random_sequential"}
        st = strategies.get(str(strategy).lower())
        if st is None:
            raise GuessError('strategy is "DSATUR", "largest_first", "smallest_last" or "random_sequential"')
        G = session.ns["toNetworkX"](directed=False)
        col = nx.coloring.greedy_color(G, strategy=st)
        gr = g()
        classes = {}
        for k, v in col.items():
            if str(k) in gr._nodes:
                classes.setdefault(v, []).append(gr._nodes[str(k)])
        out = store_partition(gr, classes.values(), name, "color class")
        if show:
            session.ns["colorize"](gr.node_schema[str(getattr(name, "name", name))])
        return out

    def _centre(n):
        return n.x + n.width / 2, n.y + n.height / 2

    def edgeCrossings(pairs=False):
        """Counts the pairs of edges that cross in the current drawing, with edges
        as they are drawn: straight, routed through bends (bundling, orthogonal
        routing) or curved (curvedEdges); edges sharing a node don't count. A
        planar network can be drawn with no crossings; finding such a drawing is
        another matter.

        Arguments:
            pairs  true returns the crossing pairs of edges instead of the count

        Example: for e1, e2 in edgeCrossings(pairs=true): e1.color = red"""
        from .edgepaths import edge_path
        gr = g()
        k = getattr(session.view, "curvature", 0.0) if gr is session.graph else 0.0
        edges = [e for e in gr.edges if e.visible and e.node1.visible and e.node2.visible and e.node1 is not e.node2]
        segs = []
        for e in edges:
            path = edge_path(gr, e, k)
            xs, ys = [p[0] for p in path], [p[1] for p in path]
            segs.append((e, path, min(xs), max(xs), min(ys), max(ys)))
        segs.sort(key=lambda s: s[2])

        def cross(p, q):
            """Two polylines cross (a proper crossing of any two of their segments)."""
            for (x1, y1), (x2, y2) in zip(p, p[1:]):
                for (u1, v1), (u2, v2) in zip(q, q[1:]):
                    if max(u1, u2) < min(x1, x2) or min(u1, u2) > max(x1, x2) or max(v1, v2) < min(y1, y2) or min(v1, v2) > max(y1, y2):
                        continue
                    if (orient(x1, y1, x2, y2, u1, v1) * orient(x1, y1, x2, y2, u2, v2) < 0 and
                            orient(u1, v1, u2, v2, x1, y1) * orient(u1, v1, u2, v2, x2, y2) < 0):
                        return True
            return False

        def orient(ax, ay, bx, by, cx, cy):
            v = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
            return 0 if abs(v) < 1e-9 else (1 if v > 0 else -1)
        out, count = [], 0
        if not segs:
            return out if pairs else count
        import numpy as np
        m = len(segs)
        LX = np.array([s_[2] for s_ in segs]); HX = np.array([s_[3] for s_ in segs])
        LY = np.array([s_[4] for s_ in segs]); HY = np.array([s_[5] for s_ in segs])
        A = np.array([s_[0]._n1._id for s_ in segs]); B = np.array([s_[0]._n2._id for s_ in segs])
        straight = np.array([len(s_[1]) == 2 for s_ in segs])
        P0 = np.array([s_[1][0] for s_ in segs], float); P1 = np.array([s_[1][-1] for s_ in segs], float)

        def sign(ax, ay, bx, by, cx, cy):
            v = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)      # as orient(), elementwise
            return np.where(np.abs(v) < 1e-9, 0, np.where(v > 0, 1, -1))
        for i in range(m):
            # candidates: later edges overlapping in x (sorted by left end), then in y, sharing no node
            stop = int(np.searchsorted(LX, HX[i], side="right"))
            j = np.arange(i + 1, max(stop, i + 1))
            j = j[~((HY[j] < LY[i]) | (LY[j] > HY[i]))]
            j = j[(A[j] != A[i]) & (A[j] != B[i]) & (B[j] != A[i]) & (B[j] != B[i])]
            if not len(j):
                continue
            hits = []
            if straight[i]:
                js = j[straight[j]]                  # segment against segment, in numpy
                x1, y1 = P0[i]; x2, y2 = P1[i]
                u1, v1, u2, v2 = P0[js, 0], P0[js, 1], P1[js, 0], P1[js, 1]
                box = ~((np.maximum(u1, u2) < min(x1, x2)) | (np.minimum(u1, u2) > max(x1, x2)) |
                        (np.maximum(v1, v2) < min(y1, y2)) | (np.minimum(v1, v2) > max(y1, y2)))
                hit = box & (sign(x1, y1, x2, y2, u1, v1) * sign(x1, y1, x2, y2, u2, v2) < 0) & \
                    (sign(u1, v1, u2, v2, x1, y1) * sign(u1, v1, u2, v2, x2, y2) < 0)
                hits.extend(js[hit].tolist())
                j = j[~straight[j]]
            hits.extend(int(x) for x in j if cross(segs[i][1], segs[x][1]))
            count += len(hits)
            if pairs:
                out.extend((segs[i][0], segs[x][0]) for x in sorted(hits))
        return out if pairs else count

    def expandLayers(field, order=None, directed=False, name="layers"):
        """Turns a multiplex network (one set of nodes, several kinds of edge, told
        apart by an edge field) into a multilayer one in a new graph tab: a copy
        of every node in each layer it has edges in, the layer's edges between
        the copies, and "interlayer" edges joining each node's copies in
        consecutive layers. Copies keep the node's position and get `layer` and
        `original`; run isometricLayout(layer) to stack the layers. use(name)
        goes back to the original (the message names it).

        Arguments:
            field     the edge field whose values are the layers
            order     a list of the layer values, in order (default: sorted);
                      edges with other values are left out
            directed  true points the interlayer edges forward, as for time: a
                      temporal network where nothing travels back in time
            name      the new graph's name (default "layers")

        Example: expandLayers(kind)"""
        from .model import as_field
        gr = g()
        f = as_field(gr, field, "expandLayers")
        if f.kind == "node":
            raise GuessError("expandLayers needs an edge field, e.g. expandLayers(kind)")
        values = sorted({f.get(e) for e in gr.edges if f.get(e) is not None}, key=str) if order is None else list(order)
        if not values:
            raise GuessError(f"no edges have a value of {f.name}")
        import networkx as nx
        H = nx.DiGraph() if directed else nx.Graph()
        present = {}
        for e in gr.edges:
            lay = f.get(e)
            if lay not in values:
                continue
            for n in (e.node1, e.node2):
                present.setdefault(n.name, set()).add(lay)
        nodes = {n.name: n for n in gr.nodes}

        def cid(v, lay):
            return f"{v}__{values.index(lay)}"
        for v, lays in present.items():
            n = nodes[v]
            for lay in lays:
                H.add_node(cid(v, lay), original=v, layer=str(lay), label=n.label or v, pos=(n.x, n.y))
        for e in gr.edges:
            lay = f.get(e)
            if lay in values:
                a, b = cid(e.node1.name, lay), cid(e.node2.name, lay)
                H.add_edge(a, b, kind="intralayer", layer=str(lay))
                if directed and not e.directed:
                    H.add_edge(b, a, kind="intralayer", layer=str(lay))
        for v, lays in present.items():
            seq = [lay for lay in values if lay in lays]
            for a, b in zip(seq, seq[1:]):
                H.add_edge(cid(v, a), cid(v, b), kind="interlayer", layer="")
        session.ns["fromNetworkX"](H, str(name))
        for e in g().edges:
            if e.kind == "interlayer":
                e.linestyle = "dashed"
        print(f"{len(values)} layers: {', '.join(map(str, values))}")

    def spectrum(matrix="laplacian"):
        """Returns the eigenvalues of a matrix of the graph (visible nodes and
        edges). Direction and weights are ignored (edges count once each way).
        The Laplacian has as many zero eigenvalues as the network has
        components; the second smallest is the algebraic connectivity.

        Arguments:
            matrix  "laplacian" (default; L = D - A, smallest first),
                    "adjacency" (A, largest first) or "normalized" (the
                    normalized Laplacian I - D^-1/2 A D^-1/2, smallest first)"""
        import numpy as np
        nodes = [n for n in g().nodes if n.visible]
        idx = {n._id: i for i, n in enumerate(nodes)}
        A = np.zeros((len(nodes), len(nodes)))
        for e in g().edges:
            a, b = idx.get(e._n1._id), idx.get(e._n2._id)
            if a is None or b is None or a == b or not e.visible:
                continue
            A[a, b] = A[b, a] = 1
        m = str(matrix).lower()
        k = A.sum(axis=1)
        if m == "laplacian":
            M = np.diag(k) - A
        elif m == "adjacency":
            M = A
        elif m in ("normalized", "normalised"):
            d = np.where(k > 0, 1 / np.sqrt(np.where(k > 0, k, 1)), 0)
            M = np.eye(len(nodes)) - d[:, None] * A * d[None, :]
        else:
            raise GuessError('matrix is "laplacian", "adjacency" or "normalized"')
        vals = np.linalg.eigvalsh(M) if len(nodes) else np.array([])
        vals = [0.0 if abs(v) < 1e-9 else float(v) for v in vals]
        return sorted(vals, reverse=(m == "adjacency"))

    def plotSpectrum(matrix="laplacian"):
        """Charts the eigenvalues in order, one dot each: count the zeros of the
        Laplacian to count components; a small second eigenvalue means the
        network nearly splits in two.

        Arguments:
            matrix  "laplacian" (default), "adjacency" or "normalized", as for
                    spectrum()"""
        vals = spectrum(matrix)
        name = {"laplacian": "Laplacian", "adjacency": "adjacency matrix"}.get(str(matrix).lower(), "normalized Laplacian")
        return session.ns["plotLine"]([(i + 1, v) for i, v in enumerate(vals)], title=f"Eigenvalues of the {name}",
                                      xlabel="rank", ylabel="eigenvalue", dots=True)


    # ---- Lombardi-style drawings (circular-arc edges, even angles at nodes) ---------------------
    def _arc_setup():
        """Edges between distinct visible nodes, with each end's chord angle."""
        edges = [e for e in g().edges if e.visible and e.node1 is not e.node2 and e.node1.visible and e.node2.visible]
        ends = {}
        for e in edges:
            (x1, y1), (x2, y2) = _centre(e.node1), _centre(e.node2)
            a1 = math.atan2(y2 - y1, x2 - x1)
            # (edge, sign, chord angle): the tangent at this end is chord + sign * theta
            ends.setdefault(e.node1._id, []).append((e, 1, a1))
            ends.setdefault(e.node2._id, []).append((e, -1, a1 + math.pi))
        return edges, ends

    def _wrap(a):
        return (a + math.pi) % (2 * math.pi) - math.pi

    def _tangents(ends, theta):
        return {v: sorted(((c + s * theta[e._id]) % (2 * math.pi), e, s) for e, s, c in lst)
                for v, lst in ends.items()}

    def lombardiness():
        """lombardiness() scores how close the drawing is to a Lombardi drawing,
        0-100: 100 when every node's edges leave it at equal angles (as
        measured by their tangents, so arcs count; see lombardiEdges). Nodes
        with one edge are always perfect (Chernobelskiy et al., GD 2011)."""
        edges, ends = _arc_setup()
        theta = {e._id: math.radians(e.arc or 0.0) for e in edges}
        total, count = 0.0, 0
        for v, tang in _tangents(ends, theta).items():
            d = len(tang)
            if d < 2:
                continue
            angles = [t for t, _, _ in tang]
            for i in range(d):
                gap = (angles[(i + 1) % d] - angles[i]) % (2 * math.pi)
                total += abs(gap - 2 * math.pi / d)
                count += 1
        return 100.0 if not count else 100 - 100 * (total / count) / math.pi

    def lombardiEdges(iterations=300, maxAngle=70, live=None):
        """Turns the edges into circular arcs, without moving any node, so that
        each node's edges leave it as evenly spread as possible (a
        "near-Lombardi" drawing, after the artist Mark Lombardi; Chernobelskiy
        et al., GD 2011). Each edge's bend is the angle, in degrees, at which it
        leaves its ends, stored in its `arc` field (0 = straight). Returns
        lombardiness() before and after. straightenEdges() undoes it.

        Arguments:
            iterations  how many rounds of adjusting the arcs (default 300)
            maxAngle    the largest bend, in degrees (default 70)
            live        true also keeps it so: dragging a node refits the arcs of
                        its edges as it moves; false stops that (the arcs stay,
                        and nothing else is done). Default: leave as it is"""
        if live is not None:
            view = session.view
            view.lombardi = bool(live)
            view.changed()
            if not live:
                return None
        edges, ends = _arc_setup()
        if not edges:
            return (100.0, 100.0)
        before = lombardiness()
        theta = {e._id: math.radians(e.arc or 0.0) for e in edges}
        cap = math.radians(float(maxAngle))
        for it in range(int(iterations)):
            push = {e._id: 0.0 for e in edges}
            for v, tang in _tangents(ends, theta).items():
                d = len(tang)
                if d < 2:
                    continue
                step = 2 * math.pi / d
                # the best evenly spaced fan for this node: rotate the ideal template onto the tangents
                offs = [tang[i][0] - i * step for i in range(d)]
                rot = math.atan2(sum(math.sin(o) for o in offs), sum(math.cos(o) for o in offs))
                for i, (t, e, sg) in enumerate(tang):
                    want = rot + i * step
                    push[e._id] += sg * _wrap(want - t) / 2
            rate = 0.6 * (1 - it / max(1, int(iterations))) + 0.05
            for e in edges:
                theta[e._id] = max(-cap, min(cap, theta[e._id] + rate * push[e._id]))
        for e in edges:
            e.arc = round(math.degrees(theta[e._id]), 2)
        return (round(before, 1), round(lombardiness(), 1))

    def straightenEdges():
        """straightenEdges() makes every edge straight again: no arcs (arc = 0,
        from lombardiEdges), no bends (from edge routing or bundleEdges) and no
        curves (curvedEdges(true)). Parallel edges between the same two nodes
        still curve apart, so each stays visible."""
        for e in g().edges:
            if e.arc:
                e.arc = 0.0
        g().clear_bends()
        view = session.view
        view.routing = None
        if view.curvature or view.lombardi:
            view.curvature, view.lombardi = 0.0, False
            view.changed()

    def lombardiLayout(iterations=400, seed=0):
        """Makes a Lombardi-style drawing: circular-arc edges, with each node's
        edges leaving it at (nearly) equal angles. It is the tangent-based
        spring embedder of Chernobelskiy et al. (GD 2011): attraction (d - k)/d
        along edges and repulsion k^2/d^3 between all pairs place the nodes,
        while a tangential force turns each edge's chord so that the angles both
        ends want for it agree, and each node's fan of edge tangents turns to
        fit; edges then get the arc that matches (stored in `arc`, as by
        lombardiEdges). Returns lombardiness() of the straight-line drawing it
        starts from and of the result. Best for small and medium graphs (up to a
        few hundred nodes).

        Arguments:
            iterations  how many steps to run (default 400)
            seed        seed for the random starting positions (default 0)"""
        import random
        nodes = [n for n in g().nodes if n.visible]
        if not nodes:
            return (100.0, 100.0)
        rnd = random.Random(seed)
        n = len(nodes)
        idx = {nd._id: i for i, nd in enumerate(nodes)}
        pos = np.array([[rnd.uniform(-1, 1), rnd.uniform(-1, 1)] for _ in nodes])
        edges = [e for e in g().edges if e.visible and e.node1._id in idx and e.node2._id in idx and e.node1 is not e.node2]
        pairs = [(idx[e.node1._id], idx[e.node2._id]) for e in edges]
        inc = [[] for _ in nodes]                      # per node: (edge index, sign)
        for k_, (i, j) in enumerate(pairs):
            inc[i].append((k_, 1))
            inc[j].append((k_, -1))
        theta = [0.0] * len(pairs)
        k = 1.0 / math.sqrt(max(n, 1))
        steps = int(iterations)
        t0 = 0.15
        cap = math.radians(75)
        pi_ = np.array([i for i, _ in pairs], dtype=int)
        pj_ = np.array([j for _, j in pairs], dtype=int)
        # shortcut: repulsion is a dense n x n step (n = 2000 is ~100 MB a step); chunk it for bigger graphs
        for it in range(steps):
            # every pair at once: sum_j (p_i - p_j) f_ij = p_i * sum_j f_ij - (f @ p)_i
            dx = pos[:, 0, None] - pos[None, :, 0]
            dy = pos[:, 1, None] - pos[None, :, 1]
            d = np.sqrt(dx * dx + dy * dy)
            d[d == 0] = 1e-6
            f = (k * k * 0.05) / (d * d * d)
            np.fill_diagonal(f, 0.0)
            disp = pos * f.sum(1)[:, None] - f @ pos
            if len(pairs):
                ev_ = pos[pi_] - pos[pj_]
                de = np.hypot(ev_[:, 0], ev_[:, 1])
                de[de == 0] = 1e-6
                pull = ev_ * ((de - k) / de * 0.5)[:, None]
                np.subtract.at(disp, pi_, pull)
                np.add.at(disp, pj_, pull)
            if it > steps * 0.25:
                # each node's ideal fan: equal angles, turned to fit its current tangents
                chord = np.arctan2(pos[pj_, 1] - pos[pi_, 1], pos[pj_, 0] - pos[pi_, 0]).tolist() if len(pairs) else []
                want = {}
                for v in range(n):
                    d = len(inc[v])
                    if d < 2:
                        continue
                    tang = sorted(((chord[e] + (0 if sg > 0 else math.pi) + sg * theta[e]) % (2 * math.pi), e, sg)
                                  for e, sg in inc[v])
                    step = 2 * math.pi / d
                    offs = [tang[q][0] - q * step for q in range(d)]
                    rot = math.atan2(sum(math.sin(o) for o in offs), sum(math.cos(o) for o in offs))
                    for q, (t, e, sg) in enumerate(tang):
                        want[(e, sg)] = rot + q * step
                for e, (i, j) in enumerate(pairs):
                    cu, cv = chord[e], chord[e] + math.pi
                    wu, wv = want.get((e, 1)), want.get((e, -1))
                    tu = _wrap(wu - cu) if wu is not None else theta[e]          # the arc u would like
                    tv = -_wrap(wv - cv) if wv is not None else theta[e]         # the arc v would like
                    theta[e] = max(-cap, min(cap, theta[e] + 0.5 * ((tu + tv) / 2 - theta[e])))
                    if wu is None or wv is None:
                        continue
                    # tangential force: turn the chord so both ends' wishes agree
                    phi = max(-0.3, min(0.3, (tu - tv) / 2))
                    dx, dy = pos[j][0] - pos[i][0], pos[j][1] - pos[i][1]
                    c, s_ = math.cos(phi * 0.5), math.sin(phi * 0.5)
                    rx, ry = dx * c - dy * s_ - dx, dx * s_ + dy * c - dy
                    disp[j, 0] += 0.9 * rx / 2
                    disp[j, 1] += 0.9 * ry / 2
                    disp[i, 0] -= 0.9 * rx / 2
                    disp[i, 1] -= 0.9 * ry / 2
            temp = t0 * (steps - it) / steps
            dl = np.hypot(disp[:, 0], disp[:, 1])
            dl[dl == 0] = 1e-9
            pos += disp / dl[:, None] * np.minimum(dl, temp)[:, None]
        pos = pos.tolist()
        xs, ys = [p[0] for p in pos], [p[1] for p in pos]
        span = max(max(xs) - min(xs), max(ys) - min(ys)) or 1
        scale = 60 * math.sqrt(n) / span
        for nd, (x, y) in zip(nodes, pos):
            nd.x, nd.y = (x - min(xs)) * scale, (y - min(ys)) * scale
        straightenEdges()
        before = lombardiness()
        for e, t in zip(edges, theta):
            e.arc = round(math.degrees(t), 2)
        lombardiEdges(iterations=150)                  # polish the arcs for the final positions
        return (round(before, 1), round(lombardiness(), 1))

    for fn in (makeFromMap, colorGraph, edgeCrossings, expandLayers, spectrum, plotSpectrum, lombardiness,
               lombardiEdges, straightenEdges, lombardiLayout):
        reg(fn.__name__, fn)
