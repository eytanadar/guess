"""Events on spatial (road) networks: density along the streets and clustering by network distance.

    networkDensity(events, bandwidth)   network kernel density on every edge and node
    networkK(events, distances)         the network K-function with a Monte-Carlo envelope

Each event (an x, y point) is snapped to the nearest edge. Distances are along
the network, not as the crow flies. The kernel density follows Xie and Yan,
"Kernel density estimation of traffic accidents in a network space" (2008)
(the simple kernel) and Okabe, Satoh and Sugihara, "A kernel density
estimation method for networks, its computational method and a GIS-based
tool" (2009) (the equal-split discontinuous kernel); the K-function is Okabe
and Yamada, "The K-function method on a network and its computational
implementation" (2001).
"""
import csv
import heapq
import math

import numpy as np

from .model import DOUBLE, Field, GuessError

MAX_NODES = 3000          # networkK keeps every pair of node distances (n x n)

# one-sided kernel integrals H(z) = integral of k(u) for u in 0..z (z in 0..1); k integrates to 1 over -1..1
KERNELS = {
    "quartic": (lambda u: 15 / 16 * (1 - u * u) ** 2, lambda z: 15 / 16 * (z - 2 * z ** 3 / 3 + z ** 5 / 5)),
    "epanechnikov": (lambda u: 0.75 * (1 - u * u), lambda z: 0.75 * (z - z ** 3 / 3)),
    "triangle": (lambda u: 1 - u, lambda z: z - z * z / 2),
    "uniform": (lambda u: 0.5, lambda z: 0.5 * z),
}


class Net:
    """The network as plain arrays: node coordinates, edge ends, edge lengths, incident edges."""

    def __init__(self, gr, x="x", y="y", length=None):
        self.nodes = gr._nodes_list()
        idx = {n: i for i, n in enumerate(self.nodes)}
        fx, fy = (_field(gr.node_schema, f, "node") for f in (x, y))
        xy = np.array([[_num(fx.get(n)), _num(fy.get(n))] for n in self.nodes], dtype=float)
        lf = None if length is None else _field(gr.edge_schema, length, "edge")
        self.edges, ends, lens = [], [], []
        for e in gr._edges_list():
            if e._n1 is e._n2:
                continue                       # a self-loop goes nowhere
            a, b = idx[e._n1], idx[e._n2]
            L = _num(lf.get(e)) if lf else float(np.hypot(*(xy[a] - xy[b])))
            if not L > 0:
                continue                       # no length (or no coordinates): left out
            self.edges.append(e)
            ends.append((a, b))
            lens.append(L)
        if not self.edges:
            raise GuessError("no edge has a length: give nodes x and y fields (or length=)")
        self.xy, self.ends, self.L = xy, np.array(ends), np.array(lens)
        self.inc = [[] for _ in self.nodes]    # node -> [(edge index, other end)]
        for k, (a, b) in enumerate(ends):
            self.inc[a].append((k, b))
            self.inc[b].append((k, a))
        self.total = float(self.L.sum())

    def snap(self, pts):
        """(edge index, distance from the edge's first end) of each point, by the nearest segment."""
        P = np.asarray(pts, dtype=float).reshape(-1, 2)
        A, B = self.xy[self.ends[:, 0]], self.xy[self.ends[:, 1]]
        ok = np.isfinite(A).all(1) & np.isfinite(B).all(1)
        if not ok.any():
            raise GuessError("no edge has both ends with x and y: events can't be placed")
        AB = B - A
        den = np.where((AB * AB).sum(1) > 0, (AB * AB).sum(1), 1.0)
        out_e, out_t = [], []
        for p in P:
            f = np.clip(((p - A) * AB).sum(1) / den, 0, 1)
            d = np.where(ok, np.hypot(*(A + f[:, None] * AB - p).T), np.inf)
            k = int(np.argmin(d))
            out_e.append(k)
            out_t.append(float(f[k] * self.L[k]))
        return np.array(out_e), np.array(out_t)

    def dijkstra(self, seeds, cutoff=math.inf):
        """Shortest network distance to every node from seeds {node: start distance}, up to cutoff."""
        dist = np.full(len(self.nodes), math.inf)
        heap = [(d, v) for v, d in seeds.items()]
        heapq.heapify(heap)
        while heap:
            d, v = heapq.heappop(heap)
            if d >= dist[v] or d > cutoff:
                continue
            dist[v] = d
            for k, w in self.inc[v]:
                nd = d + self.L[k]
                if nd < dist[w] and nd <= cutoff:
                    heapq.heappush(heap, (nd, w))
        return dist

    def all_pairs(self):
        n = len(self.nodes)
        if n > MAX_NODES:
            raise GuessError(f"networkK keeps every pair of node distances, so it stops at {MAX_NODES} nodes "
                             f"(this graph has {n})")
        D = np.full((n, n), math.inf)
        np.fill_diagonal(D, 0.0)
        for k, (a, b) in enumerate(self.ends):
            D[a, b] = D[b, a] = min(D[a, b], self.L[k])
        for k in range(n):                      # Floyd-Warshall, a row at a time
            np.minimum(D, D[:, k, None] + D[None, k, :], out=D)
        return D

    def point_distances(self, e, t):
        """Network distance between every pair of points (edge e[i], offset t[i])."""
        if getattr(self, "_D", None) is None:
            self._D = self.all_pairs()
        D = self._D
        u, v = self.ends[e, 0], self.ends[e, 1]
        au, av = t, self.L[e] - t
        best = np.full((len(e), len(e)), math.inf)
        for xa, da in ((u, au), (v, av)):
            for xb, db in ((u, au), (v, av)):
                np.minimum(best, da[:, None] + D[np.ix_(xa, xb)] + db[None, :], out=best)
        same = e[:, None] == e[None, :]
        return np.where(same, np.minimum(best, np.abs(t[:, None] - t[None, :])), best)

    def random_points(self, n, rng):
        e = rng.choice(len(self.L), size=n, p=self.L / self.total)
        return e, rng.random(n) * self.L[e]


def kernel_density(net, ev_e, ev_t, h, kernel="quartic", method="equal"):
    """(per-edge mean density, per-node density): events per unit length.
    method "equal" (equal-split discontinuous: the kernel's mass is split
    evenly at each junction, so it sums to one per event) or "simple"
    (the kernel of the shortest network distance, unsplit)."""
    if kernel not in KERNELS:
        raise GuessError(f"kernel should be one of {', '.join(KERNELS)}")
    if method not in ("equal", "simple"):
        raise GuessError('method should be "equal" or "simple"')
    h = float(h)
    if not h > 0:
        raise GuessError("bandwidth should be a positive network distance")
    k, H = KERNELS[kernel]

    def G(d):                    # kernel mass between distance 0 and d, one side
        return H(min(max(d, 0.0) / h, 1.0))

    mass = np.zeros(len(net.L))
    node = np.zeros(len(net.nodes))
    for ei, t in zip(ev_e, ev_t):
        a, b = net.ends[ei]
        L = net.L[ei]
        if method == "simple":
            dist = net.dijkstra({a: t, b: L - t} if a != b else {a: min(t, L - t)}, h)
            near = dist < h
            node[near] += [k(d / h) / h for d in dist[near]]
            for j in range(len(net.L)):
                parts = ([(dist[a], 0.0, t), (0.0, dist[b], L - t)] if j == ei else
                         [(dist[net.ends[j, 0]], dist[net.ends[j, 1]], net.L[j])])
                for dA, dB, ln in parts:
                    if min(dA, dB) >= h:
                        continue
                    s = min(max((dB + ln - dA) / 2, 0.0), ln)   # where going out the far end gets shorter
                    mass[j] += G(dA + s) - G(dA) + G(dB + ln - s) - G(dB)
            continue
        # equal split: walk outward from the event, halving at each junction as Okabe et al. do
        mass[ei] += G(t) + G(L - t)
        stack = [(a, ei, t, 1.0), (b, ei, L - t, 1.0)]
        while stack:
            v, came, d, w = stack.pop()
            if d >= h:
                continue
            node[v] += w * k(d / h) / h
            out = net.inc[v]
            if len(out) < 2:
                continue                       # dead end: the rest of the mass is lost here
            w2 = w / (len(out) - 1)
            skipped = False
            for j, o in out:
                if j == came and not skipped:
                    skipped = True             # don't go back the way we came (once: parallel edges differ)
                    continue
                mass[j] += w2 * (G(d + net.L[j]) - G(d))
                stack.append((o, j, d + net.L[j], w2))
    return mass / net.L, node


def k_function(net, e, t, distances, D=None):
    """Okabe and Yamada's K(t) = total length / (n (n - 1)) * pairs within t (each pair counted both ways)."""
    n = len(e)
    D = net.point_distances(e, t) if D is None else D
    np.fill_diagonal(D, math.inf)
    d = np.sort(D[np.isfinite(D)])
    return np.searchsorted(d, distances, side="right") * net.total / (n * (n - 1))


def read_events(events, ex="x", ey="y"):
    """[(x, y)] from a list of pairs, a list of dicts/rows, or a CSV/TSV file with x and y columns."""
    if isinstance(events, str):
        with open(events, encoding="utf-8-sig", errors="replace", newline="") as fh:
            sample = fh.read(4096)
            fh.seek(0)
            events = list(csv.DictReader(fh, delimiter="\t" if sample.count("\t") > sample.count(",") else ","))
    events = getattr(events, "value", events)            # a table shown with >> table
    pts = []
    for r in events:
        if isinstance(r, dict):
            keys = {str(c).lower(): c for c in r}
            cx = next((keys[c] for c in (ex, "x", "lon", "longitude") if c in keys), None)
            cy = next((keys[c] for c in (ey, "y", "lat", "latitude") if c in keys), None)
            if cx is None or cy is None:
                raise GuessError(f"events need x and y columns (found: {', '.join(map(str, r))})")
            r = (r[cx], r[cy])
        x, y = _num(r[0]), _num(r[1])
        if math.isfinite(x) and math.isfinite(y):
            pts.append((x, y))
    if not pts:
        raise GuessError("no events with usable x and y")
    return pts


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return math.nan


def _field(schema, f, what):
    if isinstance(f, Field):
        return f
    if str(f) in schema:
        return schema[str(f)]
    raise GuessError(f"no {what} field {f!r}")


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def table(rows):
        from .outformats import Formatted, to_format
        return Formatted(rows, to_format(session, "table"))

    @cmd
    def networkDensity(events, bandwidth, kernel="quartic", method="equal", x="x", y="y", length=None,
                       name="kde", count=10):
        """Estimates how densely events (crashes, crimes, shops) lie along a
        street network, measuring distance along the streets rather than as
        the crow flies (network kernel density). Each event is snapped to the
        nearest edge. Stores events per unit length in an edge field (its mean
        along the edge) and a node field of the same name (the value arriving
        at the node); returns a table of the densest edges.

        Arguments:
            events     a list of (x, y) points, rows with x and y columns, or
                       a CSV file name
            bandwidth  how far, along the network, an event's influence
                       reaches, in the same units as the positions
            kernel     "quartic", "epanechnikov", "triangle" or "uniform"
            method     "equal" (Okabe et al. 2009) splits the kernel evenly at
                       every junction, so each event adds exactly one to the
                       total (except mass lost at dead ends); "simple" (Xie
                       and Yan 2008) uses the shortest network distance
                       unsplit, which over-counts near junctions
            x          the node field holding x positions (lon for map data)
            y          the node field holding y positions (lat for map data)
            length     an edge field holding each edge's length, e.g. km (see
                       geoDistance); default: the straight line between its
                       ends
            name       the edge and node field to store the density in
            count      how many of the densest edges to return

        Example: networkDensity("crashes.csv", 300) >> table"""
        gr = session.graph
        net = Net(gr, x, y, length)
        ev_e, ev_t = net.snap(read_events(events))
        edens, ndens = kernel_density(net, ev_e, ev_t, bandwidth, kernel, method)
        nm = str(getattr(name, "name", name))
        fe, fn = gr.addEdgeField(nm, DOUBLE, 0.0), gr.addNodeField(nm, DOUBLE, 0.0)
        for e in gr._edges_list():
            fe.set(e, 0.0)
        for e, v in zip(net.edges, edens):
            fe.set(e, float(v))
        for nd, v in zip(net.nodes, ndens):
            fn.set(nd, float(v))
        print(f"{len(ev_e)} events; density integrates to {float((edens * net.L).sum()):.4g} over "
              f"{net.total:.4g} of network ({method}, {kernel}, bandwidth {float(bandwidth):g})")
        top = np.argsort(-edens, kind="stable")[:int(count)]
        return table([{"edge": net.edges[j], "events": int((ev_e == j).sum()), nm: round(float(edens[j]), 6)}
                      for j in top if edens[j] > 0])

    @cmd
    def networkK(events, distances=None, simulations=99, seed=0, x="x", y="y", length=None):
        """Asks whether events cluster along a network at each distance, by
        Okabe and Yamada's network K-function: K(t) is the network length
        times the share of event pairs within network distance t. It compares
        K with sets of the same number of points spread at random along the
        network, whose lowest and highest K make the envelope: K above it
        means clustered at that distance, below it dispersed. Up to 3000
        nodes. Returns a table of distance, K, low, high and pattern
        ("clustered", "random" or "dispersed").

        Arguments:
            events       the events, as in networkDensity
            distances    a list of distances, or a number of evenly spaced
                         steps up to half the largest distance between two
                         events (default: 10 steps)
            simulations  how many random sets of points make the envelope
            seed         random seed for the random points
            x            the node field holding x positions, as in
                         networkDensity
            y            the node field holding y positions, as in
                         networkDensity
            length       an edge field holding each edge's length, as in
                         networkDensity

        Example: networkK("crashes.csv", [100, 200, 400, 800], simulations=199) >> table"""
        gr = session.graph
        net = Net(gr, x, y, length)
        e, t = net.snap(read_events(events))
        if len(e) < 2:
            raise GuessError("networkK needs at least two events")
        D = net.point_distances(e, t)
        if distances is None or isinstance(distances, (int, float)):
            far = D[np.isfinite(D)].max()
            steps = int(distances or 10)
            distances = [far / 2 * (i + 1) / steps for i in range(steps)]
        ds = np.array([float(v) for v in distances])
        K = k_function(net, e, t, ds, D)
        rng = np.random.default_rng(seed)
        sims = np.array([k_function(net, *net.random_points(len(e), rng), ds) for _ in range(int(simulations))])
        lo, hi = sims.min(0), sims.max(0)
        return table([{"distance": round(float(d), 4), "K": round(float(k), 4), "low": round(float(a), 4),
                       "high": round(float(b), 4),
                       "pattern": "clustered" if k > b else "dispersed" if k < a else "random"}
                      for d, k, a, b in zip(ds, K, lo, hi)])
