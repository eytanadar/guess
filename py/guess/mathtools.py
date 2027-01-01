"""Tools for the mathematics of networks (Newman, Networks, ch. 6): region
adjacency networks from maps, graph coloring, edge crossings, expanding a
multiplex network into layers, and spectra."""
import math

import numpy as np

from . import igr
from .algorithms import store_partition
from .model import GSet, GuessError, Node, note
from .roles import kmeans_best


def smo(K, y, C, tol=1e-6):
    """Soft-margin SVM dual by SMO (Platt 1998): min 1/2 a'Qa - sum(a), Q = yy'K,
    0 <= a <= C, y'a = 0, two coordinates at a time. The pair is the maximal
    violating one, the second picked by second-order gain (Fan, Chen and Lin 2005).
    Returns (alpha, rho); the decision value is K[:, sv] @ (alpha y)[sv] - rho."""
    n = len(y)
    a = np.zeros(n)
    G = -np.ones(n)                                    # gradient Qa - 1
    d = K.diagonal()
    for _ in range(max(100000, 100 * n)):
        up = ((y > 0) & (a < C)) | ((y < 0) & (a > 0))
        low = ((y < 0) & (a < C)) | ((y > 0) & (a > 0))
        v = -y * G
        i = np.flatnonzero(up)[np.argmax(v[up])]
        cand = low & (v < v[i])
        if not cand.any() or v[i] - v[low].min() < tol:
            break
        eta = np.maximum(d[i] + d - 2 * K[i], 1e-12)
        gain = np.where(cand, (v[i] - v) ** 2 / eta, -1)
        j = int(np.argmax(gain))
        # move a_i by y_i t and a_j by -y_j t (keeps y'a), t from the 1-D Newton step, clipped to the box
        t = (v[i] - v[j]) / eta[j]
        t = min(t, C - a[i] if y[i] > 0 else a[i], a[j] if y[j] > 0 else C - a[j])
        a[i] += y[i] * t
        a[j] -= y[j] * t
        G += y * (K[:, i] - K[:, j]) * t
    v = -y * G
    free = (a > 1e-12) & (a < C - 1e-12)
    rho = float(np.mean(y[free] * G[free])) if free.any() else -(v[up].max() + v[low].min()) / 2
    return np.where(a > 1e-12, a, 0.0), rho


MATRIX_ERROR = 'matrix is "laplacian", "normalized", "adjacency", "randomwalk", "lazy" or "bethe"'
DENSE_MAX = 500          # nodes: up to here spectrum(k=) takes every eigenvalue densely and keeps k


def _bethe_r(k):
    """The Bethe Hessian's r (Saade, Krzakala and Zdeborova 2014): sqrt(<d^2>/<d> - 1)."""
    return math.sqrt(max(float((k * (k - 1)).sum() / k.sum()), 1e-12)) if k.sum() > 0 else 1.0


def lanczos(f, n, k, seed=0, tol=1e-10):
    """(values, vectors) of the k largest eigenpairs of a symmetric n x n operator
    f(x) = Mx, largest first: Lanczos with full reorthogonalisation, extended until
    the largest Ritz pair settles. Each run starts orthogonal to the pairs already
    found, so a repeated eigenvalue (a zero of the Laplacian per component,
    symmetric graphs) turns up once per run until a run finds nothing above the k-th."""
    # shortcut: no restarts or shift-invert, so memory and time grow with the run (n = 20k: 1-75 s,
    # slowest for the Laplacian of a graph with hubs); add LOBPCG or CG shift-invert if bigger graphs need it
    rng = np.random.default_rng(seed)
    V, vals = np.zeros((n, 0)), np.zeros(0)
    m = 2 * k + 20
    while V.shape[1] < n:
        room = n - V.shape[1]
        Q = np.zeros((n, min(m, room)))
        a, b = [], []
        q = rng.standard_normal(n)
        for _ in range(2):
            q -= V @ (V.T @ q)
        Q[:, 0] = q / np.linalg.norm(q)
        t, closed = 0, False
        while True:
            while t < Q.shape[1]:
                w = f(Q[:, t])
                a.append(Q[:, t] @ w)
                for B in (V, Q[:, :t + 1], V, Q[:, :t + 1]):  # twice: classical Gram-Schmidt loses orthogonality
                    w -= B @ (B.T @ w)
                b.append(np.linalg.norm(w))
                t += 1
                if b[-1] <= 1e-12 * max(1.0, max(map(abs, a))):   # the Krylov space is closed: every Ritz pair is exact
                    b[-1], closed = 0.0, True
                    break
                w /= b[-1]
                if t < Q.shape[1]:
                    Q[:, t] = w
            theta, S = np.linalg.eigh(np.diag(a) + np.diag(b[:-1], 1) + np.diag(b[:-1], -1))
            theta, S = theta[::-1], S[:, ::-1]
            ok = np.abs(b[-1] * S[-1]) <= tol * max(1.0, np.abs(theta).max())
            if ok[0] or closed or t >= room:
                break
            Q = np.hstack([Q, np.zeros((n, min(t, room - t)))])   # the largest hasn't settled: a longer run
            Q[:, t] = w
        m = t
        floor = np.sort(vals)[::-1][k - 1] if len(vals) >= k else -np.inf
        new = ok & (theta > floor + tol * max(1.0, np.abs(theta).max()))
        if not new.any():
            break
        V = np.hstack([V, Q[:, :t] @ S[:, new]])
        vals = np.r_[vals, theta[new]]
    top = np.argsort(-vals, kind="stable")[:k]
    return vals[top], V[:, top]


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

    def crossing_index():
        """The drawn edges (in sweep order) and index arrays I, J of the pairs that cross, in
        edgeCrossings' order; layoutStats reads these without making pairs of edges."""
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

        if not segs:
            return [], np.zeros(0, np.intp), np.zeros(0, np.intp)
        m = len(segs)
        LX = np.array([s_[2] for s_ in segs]); HX = np.array([s_[3] for s_ in segs])
        LY = np.array([s_[4] for s_ in segs]); HY = np.array([s_[5] for s_ in segs])
        A = np.array([s_[0]._n1._id for s_ in segs]); B = np.array([s_[0]._n2._id for s_ in segs])
        straight = np.array([len(s_[1]) == 2 for s_ in segs])
        P0 = np.array([s_[1][0] for s_ in segs], float); P1 = np.array([s_[1][-1] for s_ in segs], float)

        def sign(ax, ay, bx, by, cx, cy):
            v = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)      # orientation; under 1e-9 counts as collinear
            return np.where(np.abs(v) < 1e-9, 0, np.where(v > 0, 1, -1))
        # every edge's polyline as segments, flattened: edge e's are nseg[e] rows from first[e]
        nseg = np.array([len(s_[1]) - 1 for s_ in segs], np.intp)
        first = np.concatenate([[0], np.cumsum(nseg)[:-1]])
        pts = [np.asarray(s_[1], float) for s_ in segs]
        S0 = np.concatenate([q[:-1] for q in pts]) if pts else np.zeros((0, 2))
        S1 = np.concatenate([q[1:] for q in pts]) if pts else np.zeros((0, 2))
        SLX, SHX = np.minimum(S0[:, 0], S1[:, 0]), np.maximum(S0[:, 0], S1[:, 0])
        SLY, SHY = np.minimum(S0[:, 1], S1[:, 1]), np.maximum(S0[:, 1], S1[:, 1])

        def polylines_cross(I, J, chunk=4_000_000):
            """For each pair (I[k], J[k]): a proper crossing between any of their segments."""
            out = np.zeros(len(I), bool)
            per = nseg[I] * nseg[J]
            ends = np.cumsum(per)
            lo = 0
            while lo < len(I):
                hi = int(np.searchsorted(ends, (ends[lo] - per[lo]) + chunk, "right"))
                hi = min(max(hi, lo + 1), len(I))
                c_ = per[lo:hi]
                K = np.repeat(np.arange(lo, hi), c_)
                r = np.arange(len(K)) - np.repeat(np.cumsum(c_) - c_, c_)
                nj = nseg[J[K]]
                a_, b_ = first[I[K]] + r // nj, first[J[K]] + r % nj
                box = ~((SHX[b_] < SLX[a_]) | (SLX[b_] > SHX[a_]) | (SHY[b_] < SLY[a_]) | (SLY[b_] > SHY[a_]))
                K, a_, b_ = K[box], a_[box], b_[box]              # most segment pairs are nowhere near
                x1, y1, x2, y2 = S0[a_, 0], S0[a_, 1], S1[a_, 0], S1[a_, 1]
                u1, v1, u2, v2 = S0[b_, 0], S0[b_, 1], S1[b_, 0], S1[b_, 1]
                h = (sign(x1, y1, x2, y2, u1, v1) * sign(x1, y1, x2, y2, u2, v2) < 0) & \
                    (sign(u1, v1, u2, v2, x1, y1) * sign(u1, v1, u2, v2, x2, y2) < 0)
                out[lo:hi] = np.bincount(K[h] - lo, minlength=hi - lo) > 0
                lo = hi
            return out

        stop = np.searchsorted(LX, HX, side="right")
        cnt = np.maximum(stop - np.arange(m) - 1, 0)   # later edges overlapping in x (sorted by left end)
        ends = np.cumsum(cnt)
        found_i, found_j = [np.zeros(0, np.intp)], [np.zeros(0, np.intp)]
        row = 0
        while row < m:
            # candidate pairs for a run of rows at a time (about 4M), in row order then column order
            last = int(np.searchsorted(ends, (ends[row] - cnt[row]) + 4_000_000, side="right"))
            last = min(max(last, row + 1), m)
            rows = np.arange(row, last)
            c_ = cnt[row:last]
            I = np.repeat(rows, c_)
            J = np.arange(len(I)) - np.repeat(np.cumsum(c_) - c_, c_) + I + 1
            keep = ~((HY[J] < LY[I]) | (LY[J] > HY[I]))
            keep &= (A[J] != A[I]) & (A[J] != B[I]) & (B[J] != A[I]) & (B[J] != B[I])
            I, J = I[keep], J[keep]
            hit = np.zeros(len(I), bool)
            both = straight[I] & straight[J]
            si, sj = I[both], J[both]
            x1, y1, x2, y2 = P0[si, 0], P0[si, 1], P1[si, 0], P1[si, 1]
            u1, v1, u2, v2 = P0[sj, 0], P0[sj, 1], P1[sj, 0], P1[sj, 1]
            box = ~((np.maximum(u1, u2) < np.minimum(x1, x2)) | (np.minimum(u1, u2) > np.maximum(x1, x2)) |
                    (np.maximum(v1, v2) < np.minimum(y1, y2)) | (np.minimum(v1, v2) > np.maximum(y1, y2)))
            hit[both] = box & (sign(x1, y1, x2, y2, u1, v1) * sign(x1, y1, x2, y2, u2, v2) < 0) & \
                (sign(u1, v1, u2, v2, x1, y1) * sign(u1, v1, u2, v2, x2, y2) < 0)
            rest = np.flatnonzero(~both)                     # a routed or curved edge: every segment pair
            if len(rest):
                hit[rest] = polylines_cross(I[rest], J[rest])
            found_i.append(I[hit])
            found_j.append(J[hit])
            row = last
        return [s_[0] for s_ in segs], np.concatenate(found_i), np.concatenate(found_j)

    def edgeCrossings(pairs=False):
        """Counts the pairs of edges that cross in the current drawing, with edges
        as they are drawn: straight, routed through bends (bundling, orthogonal
        routing) or curved (curvedEdges); edges sharing a node don't count. A
        planar network can be drawn with no crossings; finding such a drawing is
        another matter.

        Arguments:
            pairs  true returns the crossing pairs of edges instead of the count

        Example: for e1, e2 in edgeCrossings(pairs=true): e1.color = red"""
        edges, I, J = crossing_index()
        if pairs:
            return [(edges[a_], edges[b_]) for a_, b_ in zip(I.tolist(), J.tolist())]
        return len(I)

    session.crossing_index = crossing_index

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

    def _pairs(weight, who):
        """(visible nodes, rows, cols, values): the nonzero entries of A, each pair
        both ways round; unweighted, a linked pair is 1, weighted, parallel edges add up."""
        from .model import as_field
        wf = None if weight is None else as_field(g(), weight, f"{who}'s weight=", ("edge",))
        nodes = [n for n in g().nodes if n.visible]
        idx = {n._id: i for i, n in enumerate(nodes)}
        ab, ws = [], []
        for e in g().edges:
            a, b = idx.get(e._n1._id), idx.get(e._n2._id)
            if a is None or b is None or a == b or not e.visible:
                continue
            ab.append((a, b))
            if wf is not None:
                try:
                    ws.append(float(wf.get(e)))
                except (TypeError, ValueError):
                    raise GuessError(f"{who}: {wf.name} has values that aren't numbers") from None
        P = np.array(ab, np.int64).reshape(-1, 2)
        if wf is None:
            P = np.unique(np.sort(P, axis=1), axis=0)
        w = np.ones(len(P)) if wf is None else np.array(ws)
        return nodes, np.r_[P[:, 0], P[:, 1]], np.r_[P[:, 1], P[:, 0]], np.r_[w, w]

    def _matrix(matrix, weight, who, pairs=None):
        """(visible nodes, the matrix) for spectrum and spectralBisection."""
        nodes, i, j, w = pairs or _pairs(weight, who)
        A = np.zeros((len(nodes), len(nodes)))
        np.add.at(A, (i, j), w)

        m = str(matrix).lower()
        k = np.abs(A).sum(axis=1)       # negative weights: the signed Laplacian (Kunegis et al. 2010)
        if m == "laplacian":
            return nodes, np.diag(k) - A
        if m == "adjacency":
            return nodes, A
        if m in ("normalized", "normalised"):
            d = np.where(k > 0, 1 / np.sqrt(np.where(k > 0, k, 1)), 0)
            return nodes, np.eye(len(nodes)) - d[:, None] * A * d[None, :]

        if m in ("randomwalk", "lazy"):
            P = A / np.where(k > 0, k, 1)[:, None]
            return nodes, P if m == "randomwalk" else (np.eye(len(nodes)) + P) / 2
        if m == "bethe":
            r = _bethe_r(k)
            return nodes, np.diag(r * r - 1 + k) - r * A
        raise GuessError(MATRIX_ERROR)

    def _eigen(matrix, weight, k, who):
        """(visible nodes, eigenvalues in spectrum's order, eigenvectors as columns),
        the first k only if k is given (Lanczos past DENSE_MAX nodes)."""
        m = str(matrix).lower()
        if m not in ("laplacian", "normalized", "normalised", "adjacency", "randomwalk", "lazy", "bethe"):
            raise GuessError(MATRIX_ERROR)
        top = m in ("adjacency", "randomwalk", "lazy")             # largest first
        walk = m in ("randomwalk", "lazy")
        sym = "normalized" if walk else m                       # P = D^-1 A is similar to I - L_sym
        pairs = _pairs(weight, who)
        nodes, i, j, w = pairs
        n = len(nodes)
        k = n if k is None else max(0, min(int(k), n))
        deg = np.bincount(i, np.abs(w), n)
        if n == 0:
            vals, vecs = np.zeros(0), np.zeros((0, 0))
        elif k == n or n <= DENSE_MAX:
            vals, vecs = np.linalg.eigh(_matrix(sym, weight, who, pairs)[1])
        else:
            def Ax(x):
                return np.bincount(i, w * x[j], n)
            d = np.where(deg > 0, 1 / np.sqrt(np.where(deg > 0, deg, 1)), 0)
            r = _bethe_r(deg)
            f = {"laplacian": lambda x: deg * x - Ax(x), "adjacency": Ax, "bethe": lambda x: (r * r - 1 + deg) * x - r * Ax(x),
                 }.get(sym, lambda x: x - d * Ax(d * x))
            sign = 1 if m == "adjacency" else -1                 # Lanczos finds the largest: negate for the smallest
            vals, vecs = lanczos(lambda x: sign * f(x), n, k)
            vals = sign * vals
        if walk:
            vals = np.where(np.abs(vals) < 1e-9, 0, vals)        # so the stationary value prints as 1
            vals = 1 - vals if m == "randomwalk" else 1 - vals / 2
            vecs = vecs / np.sqrt(np.where(deg > 0, deg, 1))[:, None]        # right eigenvectors of P
            vecs = vecs / np.maximum(np.linalg.norm(vecs, axis=0), 1e-300)
        order = np.argsort(-vals if top else vals, kind="stable")[:k]
        return nodes, vals[order], vecs[:, order]

    def spectrum(matrix="laplacian", weight=None, vectors=False, k=None):
        """Returns the eigenvalues of a matrix of the graph (visible nodes and
        edges). Direction is ignored (edges count once each way).
        The Laplacian has as many zero eigenvalues as the network has
        components; the second smallest is the algebraic connectivity.

        Arguments:
            matrix   "laplacian" (default; L = D - A, smallest first),
                     "adjacency" (A, largest first), "normalized" (the
                     normalized Laplacian I - D^-1/2 A D^-1/2, smallest first),
                     "randomwalk" (P = D^-1 A, largest first; an isolated
                     node's row is 0), "lazy" ((I + P)/2, largest first: 1
                     minus its second value is the spectral gap that sets how
                     fast a walk mixes) or "bethe" (the Bethe Hessian
                     (r^2 - 1)I - rA + D, r = sqrt(<d^2>/<d> - 1), smallest
                     first: its negative values count the communities, Saade
                     et al. 2014)
            weight   an edge field used as the entries of A (R's
                     laplacian_matrix of a weighted graph); default: 1 per
                     linked pair. With negative weights (a sign field) D sums
                     their absolute values: the signed Laplacian, whose
                     smallest eigenvalue is 0 exactly when the network is
                     balanced
            vectors  true returns (values, vectors): vectors[i] is the
                     eigenvector of values[i] as {node: value}
            k        only the first k values (smallest, or largest for
                     "adjacency", "randomwalk" and "lazy"); past 500 nodes a
                     Lanczos solver finds them without the full matrix, so
                     large graphs take seconds instead of minutes

        Example: vals, vecs = spectrum(weight=weight, vectors=true)"""
        nodes, vals, vecs = _eigen(matrix, weight, k, "spectrum")
        out = [0.0 if abs(v) < 1e-9 else float(v) for v in vals]
        if not vectors:
            return out
        return out, [dict(zip(nodes, vecs[:, i].tolist())) for i in range(len(out))]

    def spectralBisection(weight=None, name="fiedler"):
        """Splits the graph in two by the signs of the Fiedler vector (the
        eigenvector of the Laplacian's second smallest eigenvalue; Fiedler
        1973): stores each node's entry in a node field and returns the two
        sides, negative first. Visible nodes only; direction ignored. On a
        graph in several pieces the split follows the pieces.

        Arguments:
            weight  an edge field used as the Laplacian's weights; default: 1
                    per linked pair
            name    the node field for the Fiedler vector

        Example: spectralBisection(weight) then colorize(fiedler)"""
        import numpy as np
        nodes, L = _matrix("laplacian", weight, "spectralBisection")
        if len(nodes) < 2:
            raise GuessError("spectralBisection needs at least two visible nodes")
        vals, vecs = np.linalg.eigh(L)
        v = vecs[:, 1]
        if v[0] > v[-1]:
            v = -v                                          # a fixed orientation, so reruns agree
        f = g().addNodeField(str(getattr(name, "name", name)), "DOUBLE", 0.0)
        for n, x in zip(nodes, v.tolist()):
            f.set(n, x)
        print(f"algebraic connectivity {vals[1]:.6g}")
        neg = [n for n, x in zip(nodes, v) if x < 0]
        pos = [n for n, x in zip(nodes, v) if x >= 0]
        return GSet([GSet(neg, f"{name} < 0"), GSet(pos, f"{name} >= 0")], "spectral bisection")

    def laplacianMatrix(matrix="laplacian", weight=None):
        """Returns a matrix of the graph (visible nodes; direction ignored) as a
        matrix object: m.values is the numpy matrix, rows in the order of
        m.nodes; m.at(a, b), m.row(v) and m.show() as for kernelMatrix.

        Arguments:
            matrix  "laplacian" (default), "normalized", "adjacency",
                    "randomwalk", "lazy" or "bethe", as for spectrum()
            weight  an edge field used as the entries of A; default: 1 per
                    linked pair

        Example: L = laplacianMatrix("normalized")"""
        from .communication import NodeMatrix
        nodes, M = _matrix(matrix, weight, "laplacianMatrix")
        return NodeMatrix(session, nodes, M, f"{str(matrix).lower()} matrix")

    def spectralClusters(count, weight=None, seed=0, name="spectral_class"):
        """Splits the graph into count clusters by spectral clustering (Ng,
        Jordan and Weiss 2002): the eigenvectors of the count smallest
        eigenvalues of the normalized Laplacian place each node, each node's
        row is scaled to length 1, and k-means groups the rows (best of 10
        starts). Visible nodes only; direction ignored. Returns the clusters.

        Arguments:
            count   how many clusters
            weight  an edge field used as the weights; default: unweighted
            seed    seed for k-means
            name    node field for the cluster, 0 = largest

        Example: spectralClusters(3)"""
        count = int(count)
        nodes, vals, X = _eigen("normalized", weight, count, "spectralClusters")
        if not 1 <= count <= len(nodes):
            raise GuessError(f"spectralClusters needs a count between 1 and the {len(nodes)} visible nodes")
        X = X / np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-12)
        lab = kmeans_best(X, count, seed)
        out = store_partition(g(), [[nodes[i] for i in np.flatnonzero(lab == c)] for c in range(count)], name, "cluster")
        note(f"spectral clustering ({igr.weight_note(weight is not None and str(getattr(weight, 'name', weight)))}): "
              f"{len(out)} clusters ({name})")
        return out

    def betheHessianClusters(count=None, seed=0, name="bethe_class"):
        """Finds communities with the Bethe Hessian H = (r^2 - 1)I - rA + D,
        r = sqrt(<d^2>/<d> - 1) (Saade, Krzakala and Zdeborova 2014): like
        nonBacktrackingClusters it works in sparse networks down to the limit
        where communities can be found at all, and the number of its negative
        eigenvalues says how many there are, but H is n x n and symmetric, so
        it is quicker. k-means (best of 10 starts) groups the nodes by the
        eigenvectors of the count smallest eigenvalues. Visible nodes;
        direction and weights ignored. Returns the communities.

        Arguments:
            count  how many communities (default: the number of negative
                   eigenvalues)
            seed   seed for k-means
            name   node field for the community, 0 = largest

        Example: betheHessianClusters()"""
        n = sum(1 for v in g().nodes if v.visible)
        if n == 0:
            raise GuessError("betheHessianClusters: no visible nodes")
        if count is None:
            k = min(n, 8)
            while True:
                nodes, vals, X = _eigen("bethe", None, k, "betheHessianClusters")
                if vals[-1] >= 0 or k == n:
                    break
                k = min(n, 2 * k)
            found = int((vals < 0).sum())
            count = max(1, found)
        else:
            count = max(1, min(int(count), n))
            nodes, vals, X = _eigen("bethe", None, count, "betheHessianClusters")
            found = None
        lab = kmeans_best(X[:, :count], count, seed) if count > 1 else np.zeros(n, int)
        out = store_partition(g(), [[nodes[i] for i in np.flatnonzero(lab == c)] for c in range(count)], name, "community")
        note((f"Bethe Hessian: {found} negative eigenvalue{'s' * (found != 1)}; " if found is not None else "Bethe Hessian: ")
              + f"{len(out)} communities ({name})")
        return out

    def nonBacktrackingMatrix():
        """Returns the non-backtracking (Hashimoto) matrix B and its rows'
        directed edges: each linked pair u-v (visible, direction ignored)
        gives two rows, (u, v) then (v, u), and B[(u, v), (v, w)] = 1 for
        every w other than u: a walk that never steps straight back. On a
        tree B is nilpotent; trace(B^k) counts the closed non-backtracking
        walks of length k. Up to 2000 linked pairs (B is dense).

        Example: B, pairs = nonBacktrackingMatrix()"""
        nodes, i, j, _ = _pairs(None, "nonBacktrackingMatrix")
        half = len(i) // 2
        if half > 2000:
            raise GuessError(f"nonBacktrackingMatrix works on up to 2000 linked pairs (this graph has {half})")
        a = np.ravel(np.column_stack([i[:half], j[:half]]))        # (u, v), (v, u) per pair
        b = np.ravel(np.column_stack([j[:half], i[:half]]))
        B = ((b[:, None] == a[None, :]) & (a[:, None] != b[None, :])).astype(float)
        return B, [(nodes[x], nodes[y]) for x, y in zip(a.tolist(), b.tolist())]

    def conductance(nodes, weight=None):
        """Returns the conductance of a set of nodes: the edges leaving it over
        the smaller of the two volumes (the sum of degrees on each side), as
        networkx's conductance. Low means a well-separated group. Visible nodes
        and edges; direction ignored.

        Arguments:
            nodes   the set (a list, a set of nodes, or one cluster of a
                    clustering's result)
            weight  an edge field used as the weights; default: 1 per linked
                    pair

        Example: conductance(club == "Officer")"""
        everyone, i, j, w = _pairs(weight, "conductance")
        inside = np.zeros(len(everyone), bool)
        pos = {v: x for x, v in enumerate(everyone)}
        for v in ([nodes] if isinstance(nodes, Node) else nodes):
            if v in pos:
                inside[pos[v]] = True
        deg = np.bincount(i, w, len(everyone))
        vol = min(deg[inside].sum(), deg[~inside].sum())
        if vol == 0:
            raise GuessError("conductance: the set or the rest has no edges")
        return float(w[inside[i] & ~inside[j]].sum() / vol)

    def inverseParticipationRatio(values):
        """Returns sum(v^4) / (sum(v^2))^2 of a vector: 1/n when spread evenly
        over n nodes, 1 when all on one. A large value means an eigenvector is
        localized on a few nodes (often a hub).

        Arguments:
            values  a node field or {node: value}, e.g. a vector from
                    spectrum(vectors=true)

        Example: vals, vecs = spectrum("adjacency", vectors=true)
                 inverseParticipationRatio(vecs[0])"""
        from .model import as_field
        if isinstance(values, dict):
            v = np.array([x for x in values.values() if x is not None], float)
        else:
            f = as_field(g(), values, "inverseParticipationRatio", ("node",))
            v = np.array([x for x in (f.get(n) for n in g().nodes if n.visible) if x is not None], float)
        s2 = (v ** 2).sum()
        if s2 == 0:
            raise GuessError("inverseParticipationRatio: the vector is all zeros")
        return float((v ** 4).sum() / s2 ** 2)

    def mixingCurve(start, steps=40, lazy=True, weight=None):
        """Returns how far a random walk from start is from the stationary
        distribution (degree / 2m) after 0, 1, ..., steps steps: the total
        variation distance, half the summed differences, from 1 down towards 0.
        The lazy walk stays put half the time, so it settles even on a
        bipartite graph. Visible nodes and edges; direction ignored. On a
        graph in pieces the walk never leaves start's piece, so the distance
        stays above 0.

        Arguments:
            start   the node the walk starts from
            steps   how many steps
            lazy    false: the simple walk, which can swing back and forth
                    forever on a bipartite graph
            weight  an edge field: a walker takes an edge in proportion to it

        Example: plotLine(mixingCurve(n0))"""
        nodes, i, j, w = _pairs(weight, "mixingCurve")
        if start not in nodes:
            raise GuessError("mixingCurve: start must be a visible node")
        n = len(nodes)
        deg = np.bincount(i, w, n)
        if deg[nodes.index(start)] <= 0:
            raise GuessError("mixingCurve: start has no edges")
        pi = deg / deg.sum()
        p = np.zeros(n)
        p[nodes.index(start)] = 1
        out = [0.5 * float(np.abs(p - pi).sum())]
        for _ in range(int(steps)):
            q = np.bincount(j, w * (p / np.where(deg > 0, deg, 1))[i], n)
            p = (p + q) / 2 if lazy else q
            out.append(0.5 * float(np.abs(p - pi).sum()))
        return out

    def _kernel(kernel, beta, weight, who):
        """(visible nodes, kernel matrix) from the Laplacian's eigen-decomposition."""
        k = str(kernel).lower()
        if k not in ("laplacian", "diffusion", "regularized"):
            raise GuessError('kernel is "laplacian", "diffusion" or "regularized"')
        nodes, L = _matrix("laplacian", weight, who)
        vals, vecs = np.linalg.eigh(L)
        if k == "laplacian":
            # zero eigenvalues (one per component) stay zero: the pseudo-inverse
            f = np.where(vals > 1e-9 * max(vals.max(initial=0), 1), 1 / np.where(vals > 0, vals, 1), 0)
        else:
            f = np.exp(-beta * vals) if k == "diffusion" else 1 / (1 + beta * vals)
        return nodes, (vecs * f) @ vecs.T

    def kernelMatrix(kernel="laplacian", beta=1.0, weight=None):
        """Returns a graph kernel: a similarity for every pair of nodes built
        from the Laplacian L (visible nodes; direction ignored), for
        classifyNodes or qapCorrelation. m.values is the numpy matrix (rows in
        the order of m.nodes), m.row(v) puts v's row in a node field.

        Arguments:
            kernel  "laplacian" (the pseudo-inverse L+, Kolaczyk and Csardi
                    8.34), "diffusion" (exp(-beta L), Kondor and Lafferty
                    2002) or "regularized" ((I + beta L)^-1, Smola and Kondor
                    2003)
            beta    how far similarity spreads, for "diffusion" and
                    "regularized"
            weight  an edge field used as the Laplacian's weights; default: 1
                    per linked pair

        Example: K = kernelMatrix("diffusion", beta=0.5)"""
        from .communication import NodeMatrix
        nodes, K = _kernel(kernel, beta, weight, "kernelMatrix")
        return NodeMatrix(session, nodes, K, f"{str(kernel).lower()} kernel")

    def classifyNodes(field, kernel="laplacian", C=1.0, beta=1.0, weight=None, name=None, method="svm",
                      alpha=None, k=5, fields=None):
        """Predicts a node field where it is missing (None) from the nodes
        where it is known (semi-supervised: a few known labels are enough).
        Nodes close in the graph get the same class. Every visible node gets
        the method's class, known nodes included, so the printed training
        error says how well the classes follow the network. Two classes also
        get a score in <name>_score for roc() (higher: the later class in
        sorted order). Visible nodes only; direction ignored. Nodes the method
        can't reach from a known node get None. Returns the field.

        Arguments:
            field    the node field to learn (two or more classes)
            kernel   for "svm": "laplacian", "diffusion" or "regularized" (as
                     for kernelMatrix), or a kernel matrix: kernelMatrix's
                     result or a numpy array in the order of the visible nodes
            C        for "svm": the cost of a training node on the wrong side;
                     larger fits the known nodes more closely
            beta     for "diffusion" and "regularized" kernels
            weight   an edge field used as the edge weights
            name     the node field for the predictions (default: field name
                     + "_" + method, e.g. club_svm)
            method   "svm" (a support vector machine on a graph kernel, as R's
                     kernlab ksvm with a kernel matrix; Platt's SMO; more
                     classes vote one against one; score: the decision value),
                     "diffusion" (per class, the harmonic function of Zhu,
                     Ghahramani and Lafferty 2003: the chance that a random
                     walk reaches a known node of the class first, as
                     networkx's harmonic_function), "pagerank" (a personalized
                     PageRank from the known nodes of each class), "propagation"
                     (local and global consistency, Zhou et al. 2004, as
                     networkx's local_and_global_consistency, solved exactly)
                     or "knn" (a vote of the k nearest known nodes in fields)
            alpha    "pagerank"'s damping (default 0.85) or "propagation"'s
                     share of a node's score that comes from its neighbors
                     (default 0.99)
            k        for "knn": how many neighbors vote; ties go to the class
                     first in sorted order
            fields   for "knn": the node fields giving each node's position,
                     e.g. embed()'s result; distances are Euclidean

        Example: classifyNodes(club, method="diffusion")"""
        from .model import as_field
        f = as_field(g(), field, "classifyNodes's field=", ("node",))
        method = str(method).lower()
        if method not in ("svm", "diffusion", "pagerank", "propagation", "knn"):
            raise GuessError('method is "svm", "diffusion", "pagerank", "propagation" or "knn"')
        if method != "svm":
            nodes, A = _matrix("adjacency", weight, "classifyNodes")
        elif isinstance(kernel, str):
            nodes, K = _kernel(kernel, beta, weight, "classifyNodes")
        else:
            nodes = [n for n in g().nodes if n.visible]
            K = np.asarray(getattr(kernel, "values", kernel), float)
            if K.shape != (len(nodes), len(nodes)):
                raise GuessError(f"the kernel matrix is {K.shape}, but there are {len(nodes)} visible nodes")
            if hasattr(kernel, "nodes"):
                if set(kernel.nodes) != set(nodes):
                    raise GuessError("the kernel matrix's nodes aren't the visible nodes")
                nodes = kernel.nodes
        lab = [f.get(n) for n in nodes]
        known = np.array([v is not None and v != "" for v in lab])
        classes = sorted({v for v, kn in zip(lab, known) if kn}, key=str)
        if len(classes) < 2:
            raise GuessError(f"classifyNodes needs at least two classes among the known values of {f.name}")
        tr = np.flatnonzero(known)
        n = len(nodes)
        Y = np.zeros((n, len(classes)))
        Y[tr, [classes.index(lab[i]) for i in tr]] = 1
        note = ""
        if method == "svm":
            if C <= 0:
                raise GuessError("C should be positive")
            y = [lab[i] for i in tr]
            F = np.zeros((n, len(classes)))
            nsv = set()
            for a in range(len(classes)):
                for b in range(a + 1, len(classes)):
                    sub = tr[[v in (classes[a], classes[b]) for v in y]]
                    ys = np.array([1.0 if lab[i] == classes[b] else -1.0 for i in sub])
                    alpha_, rho = smo(K[np.ix_(sub, sub)], ys, float(C))
                    sv = alpha_ > 0
                    nsv.update(sub[sv].tolist())
                    dec = K[:, sub[sv]] @ (alpha_[sv] * ys[sv]) - rho
                    F[:, b] += dec > 0
                    F[:, a] += dec <= 0
            score = dec
            note = f"; {len(nsv)} support vectors"
        elif method == "diffusion":
            from .walks import harmonic
            I, J = np.nonzero(A)
            F = np.column_stack([harmonic(n, I, J, A[I, J], {i: Y[i, c] for i in tr}) for c in range(len(classes))])
        elif method == "pagerank":
            d = 0.85 if alpha is None else float(alpha)
            deg = A.sum(axis=1)
            P = A / np.where(deg > 0, deg, 1)[:, None]
            S = Y / Y.sum(axis=0)                              # restart at the class's known nodes
            F = S.copy()
            for _ in range(10000):
                new = d * (P.T @ F + S * F[deg == 0].sum(axis=0)) + (1 - d) * S   # dangling mass restarts too
                if np.abs(new - F).max() < 1e-13:
                    break
                F = new
            F = new
        elif method == "propagation":
            a = 0.99 if alpha is None else float(alpha)
            if not 0 < a < 1:
                raise GuessError("alpha should be between 0 and 1")
            deg = A.sum(axis=1)
            s = 1 / np.sqrt(np.where(deg > 0, deg, 1))
            F = np.linalg.solve(np.eye(n) - a * s[:, None] * A * s[None, :], (1 - a) * Y)
        else:
            if not fields:
                raise GuessError('method="knn" needs fields=, the node fields of each node\'s position, e.g. fields=embed()')
            fs = [as_field(g(), x, "classifyNodes's fields=", ("node",)) for x in
                  (fields if isinstance(fields, (list, tuple)) else [fields])]
            try:
                X = np.array([[float(x.get(v)) for x in fs] for v in nodes])
            except (TypeError, ValueError):
                raise GuessError("classifyNodes: fields= should be numbers for every visible node") from None
            D = np.sqrt(((X[:, None, :] - X[None, tr, :]) ** 2).sum(axis=2))
            D[tr, np.arange(len(tr))] = np.inf                 # a known node doesn't vote for itself
            near = np.argsort(D, axis=1, kind="stable")[:, :max(1, min(int(k), len(tr) - 1))]
            F = Y[tr[near]].sum(axis=1)
        if method != "svm":
            F = np.nan_to_num(F)
            if len(classes) == 2:
                tot = F.sum(axis=1)
                score = np.where(tot > 0, F[:, 1] / np.where(tot > 0, tot, 1), np.nan)
        reached = F.max(axis=1) > 0 if method != "svm" else np.ones(n, bool)
        pred = [classes[i] if r else None for i, r in zip(F.argmax(axis=1), reached)]
        out = g().addNodeField(str(getattr(name, "name", name) or f"{f.name}_{method}"), f.type, None)
        for v in g().nodes:
            out.set(v, None)
        for v, p in zip(nodes, pred):
            out.set(v, p)
        if len(classes) == 2:
            sc = g().addNodeField(f"{out.name}_score", "DOUBLE", None)
            for v, x in zip(nodes, score.tolist()):
                sc.set(v, None if np.isnan(x) else x)
        wrong = sum(pred[i] != lab[i] for i in tr)
        lost = n - int(reached.sum())
        print(f"training error {wrong / len(tr):.4g} ({wrong} of {len(tr)} known nodes){note}; "
              + (f"{n - len(tr)} nodes predicted" + (f"; {lost} can't be reached from a known node (None)" if lost else "")
                 if n > len(tr) else "every node has a value: fitted values only"))
        return out

    def classificationScores(truth, predicted, positive=None):
        """Compares predicted classes with the true ones over the nodes that
        have both (e.g. classifyNodes' result against a held-out field):
        prints the confusion matrix (a row per true class, a column per
        predicted one) and each class's precision, recall and F1. Returns a
        dictionary: accuracy, f1 (the positive class's), macro_f1 (the mean
        of the classes' F1), micro_f1 (over all nodes; equal to the accuracy
        when each node has one class), per_class ({class: {precision, recall,
        f1, support}}), confusion ({true: {predicted: count}}) and n.

        Arguments:
            truth      the node field of true classes
            predicted  the node field of predicted classes
            positive   the class whose F1 is f1 (default with two classes:
                       the later in sorted order; otherwise f1 is None)

        Example: classificationScores(club, side_diffusion)"""
        from .model import as_field
        ft = as_field(g(), truth, "classificationScores's truth=", ("node",))
        fp = as_field(g(), predicted, "classificationScores's predicted=", ("node",))
        pairs = [(ft.get(v), fp.get(v)) for v in g().nodes]
        pairs = [(t, p) for t, p in pairs if t not in (None, "") and p not in (None, "")]
        if not pairs:
            raise GuessError("no node has a value in both fields")
        classes = sorted({x for pr in pairs for x in pr}, key=str)
        conf = {t: {p: 0 for p in classes} for t in classes}
        for t, p in pairs:
            conf[t][p] += 1
        per = {}
        for c in classes:
            tp, row, col = conf[c][c], sum(conf[c].values()), sum(conf[t][c] for t in classes)
            per[c] = {"precision": tp / col if col else 0.0, "recall": tp / row if row else 0.0,
                      "f1": 2 * tp / (row + col), "support": row}
        if positive is None and len(classes) == 2:
            positive = classes[1]
        if positive is not None and positive not in per:
            raise GuessError(f"positive={positive!r} isn't one of the classes {classes}")
        acc = sum(conf[c][c] for c in classes) / len(pairs)
        w = max(len(str(c)) for c in classes + ["true \\ predicted"]) + 2
        cw = max(9, max(len(str(c)) for c in classes) + 2)
        lines = ["true \\ predicted".ljust(w) + "".join(f"{str(c):>{cw}}" for c in classes)]
        lines += [f"{str(t):<{w}}" + "".join(f"{conf[t][p]:>{cw}}" for p in classes) for t in classes]
        lines.append("")
        lines.append(f"{'class':<{w}}{'precision':>{cw}}{'recall':>{cw}}{'F1':>{cw}}{'support':>{cw}}")
        lines += [f"{str(c):<{w}}{per[c]['precision']:>{cw}.3f}{per[c]['recall']:>{cw}.3f}{per[c]['f1']:>{cw}.3f}"
                  f"{per[c]['support']:>{cw}}" for c in classes]
        macro = sum(per[c]["f1"] for c in classes) / len(classes)
        lines.append(f"accuracy {acc:.3f} ({len(pairs)} nodes); macro F1 {macro:.3f}"
                     + (f"; F1 of {positive} {per[positive]['f1']:.3f}" if positive is not None else ""))
        print("\n".join(lines))
        return {"accuracy": acc, "f1": per[positive]["f1"] if positive is not None else None, "macro_f1": macro,
                "micro_f1": acc, "per_class": per, "confusion": conf, "n": len(pairs)}

    def plotSpectrum(matrix="laplacian"):
        """Charts the eigenvalues in order, one dot each: count the zeros of the
        Laplacian to count components; a small second eigenvalue means the
        network nearly splits in two.

        Arguments:
            matrix  "laplacian" (default), "adjacency", "normalized",
                    "randomwalk", "lazy" or "bethe", as for spectrum()"""
        vals = spectrum(matrix)
        name = {"laplacian": "Laplacian", "adjacency": "adjacency matrix", "randomwalk": "random-walk matrix",
                "lazy": "lazy random-walk matrix", "bethe": "Bethe Hessian"}.get(str(matrix).lower(), "normalized Laplacian")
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

        from .layouts import _accumulate, _repulsion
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
        k = 1.0 / math.sqrt(max(n, 1))
        steps = int(iterations)
        t0 = 0.15
        cap = math.radians(75)
        pi_ = np.array([i for i, _ in pairs], dtype=int)
        pj_ = np.array([j for _, j in pairs], dtype=int)
        m = len(pairs)
        theta = np.zeros(m)
        # each edge twice, once from each end: (node, edge, sign)
        node_of = np.concatenate([pi_, pj_])
        e_of = np.concatenate([np.arange(m), np.arange(m)])
        sg_of = np.concatenate([np.ones(m), -np.ones(m)])
        deg = np.bincount(node_of, minlength=n)
        fan = deg[node_of] >= 2
        node_of, e_of, sg_of = node_of[fan], e_of[fan], sg_of[fan]
        has_u = deg[pi_] >= 2                          # u wants an angle for this edge
        has_v = deg[pj_] >= 2
        both = has_u & has_v
        for it in range(steps):
            disp = (k * k * 0.05) * np.asarray(_repulsion(pos, 3))   # k^2/d^3 along p_i - p_j; a grid past 1,200 nodes
            if m:
                ev_ = pos[pi_] - pos[pj_]
                de = np.hypot(ev_[:, 0], ev_[:, 1])
                de[de == 0] = 1e-6
                pull = ev_ * ((de - k) / de * 0.5)[:, None]
                disp -= _accumulate(n, pi_, pj_, pull)
            if it > steps * 0.25 and m:
                # each node's ideal fan: equal angles, turned to fit its current tangents
                chord = np.arctan2(pos[pj_, 1] - pos[pi_, 1], pos[pj_, 0] - pos[pi_, 0])
                tang = (chord[e_of] + np.where(sg_of > 0, 0, math.pi) + sg_of * theta[e_of]) % (2 * math.pi)
                o = np.lexsort((sg_of, e_of, tang, node_of))
                nd_o = node_of[o]
                first = np.r_[0, np.flatnonzero(np.diff(nd_o)) + 1]
                q = np.arange(len(o)) - np.repeat(first, np.diff(np.r_[first, len(o)]))
                step = 2 * math.pi / deg[nd_o]
                offs = tang[o] - q * step
                rot = np.arctan2(np.bincount(nd_o, np.sin(offs), n), np.bincount(nd_o, np.cos(offs), n))
                want = np.empty(len(o))
                want[o] = rot[nd_o] + q * step
                wu = np.full(m, np.nan)
                wv = np.full(m, np.nan)
                fwd = sg_of > 0
                wu[e_of[fwd]] = want[fwd]
                wv[e_of[~fwd]] = want[~fwd]
                tu = np.where(has_u, (wu - chord + math.pi) % (2 * math.pi) - math.pi, theta)       # the arc u would like
                tv = np.where(has_v, -((wv - chord) % (2 * math.pi) - math.pi), theta)   # the arc v would like (chord + pi seen from v)
                theta = np.clip(theta + 0.5 * ((tu + tv) / 2 - theta), -cap, cap)
                # tangential force: turn the chord so both ends' wishes agree
                phi = np.clip((tu - tv) / 2, -0.3, 0.3)[both]
                dx = pos[pj_[both], 0] - pos[pi_[both], 0]
                dy = pos[pj_[both], 1] - pos[pi_[both], 1]
                c, s_ = np.cos(phi * 0.5), np.sin(phi * 0.5)
                r = np.stack([dx * c - dy * s_ - dx, dx * s_ + dy * c - dy], 1) * 0.45
                disp += _accumulate(n, pj_[both], pi_[both], r)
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
        for e, t in zip(edges, theta.tolist()):
            e.arc = round(math.degrees(t), 2)
        lombardiEdges(iterations=150)                  # polish the arcs for the final positions
        result = (round(before, 1), round(lombardiness(), 1))
        session._layouts.finish()                      # fit the view, as the other layouts do
        return result

    for fn in (makeFromMap, colorGraph, edgeCrossings, expandLayers, spectrum, spectralBisection, laplacianMatrix,
               spectralClusters, betheHessianClusters, nonBacktrackingMatrix, conductance,
               inverseParticipationRatio, mixingCurve, kernelMatrix, classifyNodes, classificationScores,
               plotSpectrum, lombardiness,
               lombardiEdges, straightenEdges, lombardiLayout):
        reg(fn.__name__, fn)
