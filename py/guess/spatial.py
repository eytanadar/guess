"""Spatial networks from where nodes are: proximity graphs (who is near whom) and
spatial interaction models (how much flows between places), as used in
archaeology and geography (Brughmans and Peeples, Archaeological Network
Science, 2023, chapters 7 and 8).

    proximityGraph("gabriel")                 relative, gabriel, beta, delaunay, knn, distance, mst
    interactionModel("retail")                gravity, retail (Rihll and Wilson 1987), radiation
"""
import math

import numpy as np

from .geo import LAT_NAMES, LON_NAMES, find_coord
from .model import Field, GuessError

R_EARTH = 6371.0088
METHODS = ("relative", "gabriel", "beta", "delaunay", "knn", "distance", "mst")
MODELS = ("gravity", "retail", "radiation")


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def g():
        return session.graph

    def _field(gr, f, names=()):
        if f is None:
            return find_coord(gr.node_schema, names)
        name = f.name if isinstance(f, Field) else str(f)
        if name not in gr.node_schema:
            raise GuessError(f"no node field {name}")
        return gr.node_schema[name]

    def points(lat=None, lon=None, x=None, y=None):
        """The visible nodes with coordinates, as (nodes, n x 2 array, unit): kilometres from
        latitude/longitude (a local flat projection), else the x= and y= fields (projected
        coordinates such as UTM, in their units), else the drawing's positions."""
        gr = g()
        nodes = [v for v in gr._nodes_list() if v.visible]
        if x is not None or y is not None:
            fx, fy = _field(gr, x), _field(gr, y)
            if fx is None or fy is None:
                raise GuessError("give both x= and y= (fields of projected coordinates)")
            get, unit = (lambda v: (fx.get(v), fy.get(v))), "units"
        else:
            fla, flo = _field(gr, lat, LAT_NAMES), _field(gr, lon, LON_NAMES)
            if fla is not None and flo is not None:
                lat0 = math.radians(np.nanmean([_num(fla.get(v)) for v in nodes] or [0.0]))

                def get(v):
                    a, o = _num(fla.get(v)), _num(flo.get(v))
                    return (R_EARTH * math.radians(o) * math.cos(lat0), R_EARTH * math.radians(a))
                unit = "km"
            else:
                get, unit = (lambda v: (v.x + v.width / 2, -(v.y + v.height / 2))), "px"
        keep, P = [], []
        for v in nodes:
            p = get(v)
            p = (_num(p[0]), _num(p[1]))
            if not (math.isnan(p[0]) or math.isnan(p[1])):
                keep.append(v)
                P.append(p)
        if len(keep) < 2:
            raise GuessError("need at least two nodes with coordinates")
        return keep, np.array(P, float), unit

    def distances(P):
        d = P[:, None, :] - P[None, :, :]
        return np.sqrt((d ** 2).sum(-1))

    @cmd
    def proximityGraph(method="gabriel", k=3, distance=None, beta=1.5, lat=None, lon=None, x=None, y=None,
                       name="length"):
        """Replaces the edges with a proximity graph of the nodes' locations: who
        is near whom, the usual null model for spatial interaction (Brughmans and
        Peeples, Archaeological Network Science, section 7.6). Locations come
        from latitude/longitude fields (as geoLayout finds them; distances in
        km), or x= and y= fields of projected coordinates (UTM eastings and
        northings, in their units), or the drawing. Hidden nodes are left out.
        Undo brings the old edges back. Returns the number of edges.

        Arguments:
            method    from sparsest to densest:
                      "mst": minimum spanning tree, the shortest edges that
                      connect everything; "relative": relative neighborhood
                      graph, i and j are linked unless some k is nearer to both
                      of them than they are to each other (Toussaint 1980);
                      "beta": beta skeleton, an empty region between i and j,
                      the bigger beta the sparser (Kirkpatrick and Radke 1985);
                      "gabriel": i and j are linked when the circle with them at
                      the ends of its diameter holds no other node (Gabriel and
                      Sokal 1969); "delaunay": the Delaunay triangulation,
                      neighbors across the edges of their Voronoi (Thiessen)
                      cells; "knn": each node to its k nearest, a link either way;
                      "distance": every pair within `distance` of each other
            k         for "knn": how many nearest neighbors (default 3)
            distance  for "distance": the largest distance linked, in km for
                      latitude/longitude, else in the coordinates' units
            beta      for "beta": 1 or more (1 is the Gabriel graph, 2 the
                      relative neighborhood graph; default 1.5)
            lat       the latitude field (default: found as geoLayout does)
            lon       the longitude field (default: found as geoLayout does)
            x         a field of projected x coordinates (eastings)
            y         a field of projected y coordinates (northings)
            name      the edge field for each edge's length (default length)

        Example: proximityGraph("gabriel")"""
        m = str(method).lower()
        if m not in METHODS:
            raise GuessError(f"proximityGraph: method should be one of {', '.join(METHODS)}")
        nodes, P, unit = points(lat, lon, x, y)
        n = len(nodes)
        if n > 3000 and m in ("relative", "gabriel", "beta"):
            # shortcut: these check every third node for every pair (n^3), fine for hundreds of sites
            raise GuessError(f"proximityGraph({m!r}) is meant for up to 3000 nodes")
        D = distances(P)
        if m == "mst":
            pairs = _mst(D)
        elif m == "knn":
            kk = max(1, min(int(k), n - 1))
            order = np.argsort(D + np.diag(np.full(n, np.inf)), axis=1)[:, :kk]
            pairs = {(min(i, j), max(i, j)) for i in range(n) for j in order[i].tolist()}
        elif m == "distance":
            if distance is None:
                raise GuessError(f'proximityGraph("distance") needs distance= (in {unit})')
            ii, jj = np.nonzero(np.triu(D <= float(distance), 1))
            pairs = set(zip(ii.tolist(), jj.tolist()))
        elif m == "delaunay":
            pairs = _delaunay(P)
        else:
            b = {"gabriel": 1.0, "relative": 2.0}.get(m, float(beta))
            if b < 1:
                raise GuessError("proximityGraph: beta should be at least 1 (1 = Gabriel, 2 = relative neighborhood)")
            pairs = _skeleton(P, D, b)
        gr = g()
        gr.remove([e for e in gr._edges_list()])
        f = gr.addEdgeField(str(name), "DOUBLE", None)
        for i, j in sorted(pairs):
            e = gr.addEdge(nodes[i], nodes[j])
            f.set(e, round(float(D[i, j]), 4))
        session.scene()
        print(f"{len(pairs)} edges ({m}; lengths in {unit}, field {name})")
        return len(pairs)

    @cmd
    def interactionModel(model="retail", size=None, alpha=1.05, beta=0.1, gamma=None, edges="largest",
                         lat=None, lon=None, x=None, y=None, iterations=10000):
        """Estimates how much flows between places from where they are (and, for
        some models, how big they are), as in Brughmans and Peeples,
        Archaeological Network Science, chapter 8. Distances d come from the
        nodes' locations, as in proximityGraph (km from latitude/longitude, or x=
        and y= fields). Stores each node's total inflow in `inflow` (and, for
        retail, its final attractiveness in `W` and `terminal` true or false),
        and replaces the edges with flows (field `flow`). Returns the flows as a
        matrix (m.row(v), m.show()).

        Arguments:
            model       "gravity": T_ij = v_i v_j f(d_ij), with v the size and
                        deterrence f(d) = exp(-beta d), or 1 / (1 + beta d)^gamma
                        when gamma is given; "retail": Rihll and Wilson (1987),
                        every place sends out the same flow, shared among
                        destinations by attractiveness W^alpha exp(-beta d); W
                        then grows where more arrives (dW = 0.01 (inflow - W))
                        until it settles. Places that take in more than their own
                        largest outflow are "terminals", the centers the model
                        finds without being told any sizes; "radiation": Simini
                        et al. (2012), T_ij = m_i n_j / ((m_i + s_ij) (m_i + n_j
                        + s_ij)), s_ij the size of everything nearer to i than j
                        is
            size        a node field of sizes (populations), for "gravity" and
                        "radiation" (default: every node 1)
            alpha       for "retail": returns to scale (above 1, big places pull
                        more than their share; default 1.05)
            beta        how fast flow falls off with distance (per km for
                        latitude/longitude; default 0.1)
            gamma       for "gravity": use the power deterrence with this
                        exponent (default: the exponential one)
            edges       which flows become edges: "largest" draws each place's
                        largest flow to another place; a number such as 0.1
                        keeps that share of the strongest flows
            lat         the latitude field (default: found as geoLayout does)
            lon         the longitude field (default: found as geoLayout does)
            x           a field of projected x coordinates
            y           a field of projected y coordinates
            iterations  for "retail": the most rounds of growing W (default 10000;
                        it stops sooner once W settles)

        Example: interactionModel("retail")"""
        mname = str(model).lower()
        if mname not in MODELS:
            raise GuessError(f"interactionModel: model should be one of {', '.join(MODELS)}")
        nodes, P, unit = points(lat, lon, x, y)
        n = len(nodes)
        D = distances(P)
        gr = g()
        fs = _field(gr, size) if size is not None else None
        v = np.array([_num(fs.get(nd)) if fs is not None else 1.0 for nd in nodes], float)
        v[np.isnan(v)] = 0.0
        det = (1.0 / (1.0 + float(beta) * D) ** float(gamma)) if gamma is not None else np.exp(-float(beta) * D)
        W = None
        if mname == "gravity":
            T = np.outer(v, v) * det
            np.fill_diagonal(T, 0.0)
        elif mname == "radiation":
            T = np.zeros((n, n))
            for i in range(n):
                for j in range(n):
                    if i == j:
                        continue
                    s = v[(D[i] <= D[i, j])].sum() - v[i] - v[j]
                    den = (v[i] + s) * (v[i] + v[j] + s)
                    T[i, j] = v[i] * v[i] * v[j] / den if den > 0 else 0.0
        else:
            O, W, a = np.ones(n), np.ones(n), float(alpha)
            for _ in range(int(iterations)):
                A = det * (W ** a)[None, :]
                T = O[:, None] * A / A.sum(1, keepdims=True)
                W2 = W + 0.01 * (T.sum(0) - W)
                done = float(((W2 - W) ** 2).sum()) < 1e-5
                W = W2
                if done:
                    break
            A = det * (W ** a)[None, :]
            T = O[:, None] * A / A.sum(1, keepdims=True)
        inflow = T.sum(0) - (np.diag(T) if mname == "retail" else 0)
        fin = gr.addNodeField("inflow", "DOUBLE", None)
        for nd, val in zip(nodes, inflow.tolist()):
            fin.set(nd, round(val, 6))
        if W is not None:
            fw, ft = gr.addNodeField("W", "DOUBLE", None), gr.addNodeField("terminal", "BOOLEAN", False)
            for i, nd in enumerate(nodes):
                fw.set(nd, round(float(W[i]), 6))
                ft.set(nd, bool(inflow[i] > T[i].max()))
        off = T.copy()
        np.fill_diagonal(off, 0.0)
        if edges == "largest":
            pairs = [(i, int(off[i].argmax())) for i in range(n) if off[i].max() > 0]
        else:
            share = float(edges)
            if not 0 < share <= 1:
                raise GuessError('interactionModel: edges= is "largest" or a share of the flows, between 0 and 1')
            ii, jj = np.nonzero(off > 0)
            order = np.argsort(-off[ii, jj])[:max(1, int(round(share * len(ii))))]
            pairs = [(int(ii[t]), int(jj[t])) for t in order]
        gr.remove([e for e in gr._edges_list()])
        ff = gr.addEdgeField("flow", "DOUBLE", None)
        for i, j in pairs:
            e = gr.addEdge(nodes[i], nodes[j], directed=True)
            ff.set(e, float(off[i, j]))
        session.scene()
        msg = f"{mname} model: {len(pairs)} flows drawn; inflow in field inflow"
        if W is not None:
            msg += f"; {int(sum(1 for nd in nodes if nd.terminal))} terminal places (field terminal), W in field W"
        print(msg)
        from .communication import NodeMatrix
        return NodeMatrix(session, nodes, T, f"{mname} flows")


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return float("nan")


def _mst(D):
    """Prim's algorithm on the complete graph: the pairs of a minimum spanning tree."""
    n = len(D)
    inside = np.zeros(n, bool)
    inside[0] = True
    best, parent = D[0].copy(), np.zeros(n, int)
    pairs = set()
    for _ in range(n - 1):
        cand = np.where(inside, np.inf, best)
        j = int(cand.argmin())
        pairs.add((min(j, int(parent[j])), max(j, int(parent[j]))))
        inside[j] = True
        closer = D[j] < best
        best = np.where(closer, D[j], best)
        parent = np.where(closer, j, parent)
    return pairs


def _skeleton(P, D, beta):
    """Lune-based beta skeleton (beta >= 1): i, j are linked when no other point lies in the
    intersection of the two circles of radius beta d/2 centered on the line through them."""
    n = len(P)
    pairs = set()
    for i in range(n - 1):
        js = np.arange(i + 1, n)
        dij = D[i, js]
        r = beta * dij / 2
        c1 = (1 - beta / 2) * P[i] + (beta / 2) * P[js]            # one center per pair, (m, 2)
        c2 = (beta / 2) * P[i] + (1 - beta / 2) * P[js]
        d1 = np.sqrt(((P[None, :, :] - c1[:, None, :]) ** 2).sum(-1))   # (m, n): every point to each center
        d2 = np.sqrt(((P[None, :, :] - c2[:, None, :]) ** 2).sum(-1))
        inside = (d1 < r[:, None] - 1e-12) & (d2 < r[:, None] - 1e-12)
        inside[:, i] = False
        inside[np.arange(len(js)), js] = False
        for t in np.flatnonzero(~inside.any(1)).tolist():
            pairs.add((i, int(js[t])))
    return pairs


def _delaunay(P):
    """Bowyer-Watson: the edges of the Delaunay triangulation (no scipy in the browser)."""
    pts = [tuple(p) for p in (P - P.mean(0)).tolist()]
    n = len(pts)
    span = max(np.ptp(P, 0).max(), 1e-9)
    big = 1e5 * span           # far enough that no hull edge sees the helper corners
    pts += [(-big, -big), (big, -big), (0.0, big)]
    tris = [(n, n + 1, n + 2)]

    def circ(t):
        (ax, ay), (bx, by), (cx, cy) = pts[t[0]], pts[t[1]], pts[t[2]]
        d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
        if abs(d) < 1e-18:
            return (0.0, 0.0, math.inf)
        ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
        uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
        return (ux, uy, (ax - ux) ** 2 + (ay - uy) ** 2)
    cache = {tris[0]: circ(tris[0])}
    for p in range(n):
        px, py = pts[p]
        bad = [t for t in tris if (px - cache[t][0]) ** 2 + (py - cache[t][1]) ** 2 < cache[t][2]]
        count = {}
        for t in bad:
            for e in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                k = (min(e), max(e))
                count[k] = count.get(k, 0) + 1
        bad_set = set(bad)
        tris = [t for t in tris if t not in bad_set]
        for (a, b), c in count.items():
            if c == 1:
                t = (a, b, p)
                cache[t] = circ(t)
                tris.append(t)
    pairs = set()
    for t in tris:
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            if a < n and b < n:
                pairs.add((min(a, b), max(a, b)))
    return pairs
