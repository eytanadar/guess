"""Network Hypothetical Outcome Plots (Zhang, Adar & Hullman, "Visualizing
Uncertainty in Probabilistic Graphs with Network Hypothetical Outcome Plots
(NetHOPs)", IEEE TVCG 2021).

Each edge exists with a probability. netHOPs() samples N realizations (every
edge kept independently with its probability) and animates them, so
uncertainty is read as frequency: how often an edge, a path or a community
shows up.

- Layout (Sect. 3.3.1): a reference layout by stress majorization on the mean
  shortest-path distances over all realizations, each pair weighted
  1/mean^2 * 1/(1 + variance) (Eq. 2); each realization is then laid out by
  stress majorization anchored to the reference, (1 - alpha) * stress +
  alpha * sum |p_i - reference_i|^2 (Eq. 3). alpha = 1 keeps every node still,
  alpha = 0 lays each realization out on its own.
- Communities (Sect. 3.2, 3.3.2): Louvain on each realization; a co-community
  graph counts how often two nodes share a community. A node's stability is
  the most times it shared one with any other node. Raising a threshold t
  from 1 to N removes co-community edges seen fewer than t times; each new
  component's most stable node becomes an anchor with its own colour, and in
  every realization a community takes the colour of the most stable anchor in
  it (grey if none), so the same community keeps its colour across frames.

Unreachable pairs in a realization count as one more than its longest
shortest path (the paper doesn't say; this keeps the stress finite)."""
import math

import numpy as np

from . import colors
from .model import DOUBLE, EDGE, Field, GuessError

_PROB_FIELDS = ("probability", "prob", "p")
NO_COMMUNITY = "190,190,190"


def _apsp(n, src, dst):
    """All-pairs hop distances of an undirected graph (inf when unreachable),
    by a breadth-first search from every node at once."""
    A = np.zeros((n, n), dtype=np.float32)
    A[src, dst] = 1
    A[dst, src] = 1
    np.fill_diagonal(A, 0)
    D = np.full((n, n), np.inf)
    np.fill_diagonal(D, 0)
    seen = np.eye(n, dtype=bool)
    frontier = np.eye(n, dtype=np.float32)
    for k in range(1, n):
        nxt = (frontier @ A > 0) & ~seen
        if not nxt.any():
            break
        D[nxt] = k
        seen |= nxt
        frontier = nxt.astype(np.float32)
    return D


def _fill_unreachable(D):
    finite = D[np.isfinite(D)]
    big = (finite.max() if finite.size else 0) + 1
    return np.where(np.isfinite(D), D, big)


def _classical(D):
    """Classical MDS (2 dimensions): the starting point."""
    k = len(D)
    J = np.eye(k) - 1.0 / k
    B = -0.5 * J @ (D * D) @ J
    w, V = np.linalg.eigh(B)
    idx = np.argsort(w)[::-1][:2]
    return V[:, idx] * np.sqrt(np.maximum(w[idx], 1e-9))


def _smacof(D, W, X0, anchor=None, alpha=0.0, iters=100):
    """Stress majorization: minimise (1 - alpha) * sum_{i<j} W_ij (D_ij - |x_i - x_j|)^2
    + alpha * sum_i |x_i - anchor_i|^2 (Eq. 1-3 of the paper)."""
    n = len(D)
    X = X0.copy()
    if n < 2:
        return X
    W = W.copy()
    np.fill_diagonal(W, 0.0)
    a = float(alpha) if anchor is not None else 0.0
    wsum = (1 - a) * W.sum(1) + a
    wsum[wsum == 0] = 1.0
    prev = math.inf
    for _ in range(iters):
        diff = X[:, None, :] - X[None, :, :]
        dist = np.hypot(diff[..., 0], diff[..., 1])
        dist[dist < 1e-9] = 1e-9
        B = W * D / dist
        np.fill_diagonal(B, 0.0)
        # Jacobi step: where every other node says this one should be, pulled toward its anchor
        pull = a * anchor if (a and anchor is not None) else 0.0
        X = ((1 - a) * (W @ X + B.sum(1)[:, None] * X - B @ X) + pull) / wsum[:, None]
        s = float((W * (dist - D) ** 2).sum())
        if abs(prev - s) < 1e-7 * max(s, 1.0):
            break
        prev = s
    return X


def _components(adj):
    """Connected components of a boolean adjacency matrix, as lists of indices."""
    n = len(adj)
    seen = np.zeros(n, bool)
    out = []
    for s in range(n):
        if seen[s]:
            continue
        comp, stack = [], [s]
        seen[s] = True
        while stack:
            i = stack.pop()
            comp.append(i)
            for j in np.nonzero(adj[i] & ~seen)[0]:
                seen[j] = True
                stack.append(int(j))
        out.append(sorted(comp))
    return out


def match_communities(labels, palette):
    """Sect. 3.2 / 3.3.2: labels is N x n (a community id per node per
    realization). Returns (stability per node, colour per node per realization,
    the anchor nodes)."""
    N, n = labels.shape
    W = np.zeros((n, n), dtype=np.int64)
    for row in labels:
        W += row[:, None] == row[None, :]
    np.fill_diagonal(W, 0)
    stability = W.max(1) if n > 1 else np.zeros(n, dtype=np.int64)
    anchors = []                                   # in the order they got colours
    has = np.zeros(n, bool)
    for t in range(1, N + 1):
        for comp in _components(W >= t):
            if len(comp) < 2 or has[comp].any():
                continue
            best = max(comp, key=lambda i: (stability[i], -i))
            anchors.append(best)
            has[best] = True
    col = {a: palette[k % len(palette)] for k, a in enumerate(anchors)}
    rank = {a: (stability[a], -a) for a in anchors}
    frames = []
    for row in labels:
        lab_col = {}
        for c in set(row.tolist()):
            members = np.nonzero(row == c)[0]
            inside = [a for a in anchors if a in set(members.tolist())]
            lab_col[c] = col[max(inside, key=lambda a: rank[a])] if inside else NO_COMMUNITY
        frames.append([lab_col[c] for c in row.tolist()])
    return stability, frames, anchors


class NetHOPs:
    """An animation of sampled realizations of a graph whose edges are
    uncertain (see netHOPs). .play(), .pause(), .show(k) and .stop() (puts the
    graph back); .alpha (layout anchoring, 0..1) and .speed (seconds per
    realization) can be changed while it plays; .frame is the realization
    shown; .values(f) gives f(realization) for each one, where f takes a
    networkx graph, e.g. h.values(nx.density)."""

    def __init__(self, session, prob, samples, alpha, speed, seed, communities, hulls, length):
        import networkx as nx
        g = session.graph
        self._s = session
        self.nodes = g._nodes_list()
        self.edges = g._edges_list()
        n, m = len(self.nodes), len(self.edges)
        if n < 2:
            raise GuessError("netHOPs needs a graph with at least two nodes")
        idx = {nd._id: i for i, nd in enumerate(self.nodes)}
        p = np.array([_prob(prob, e) for e in self.edges], dtype=float)
        if ((p < 0) | (p > 1) | ~np.isfinite(p)).any():
            raise GuessError("edge probabilities must be between 0 and 1")
        self.p = p
        self.N = N = max(1, int(samples))
        rng = np.random.default_rng(seed)
        self.kept = rng.random((N, m)) < p              # realization x edge
        src = np.array([idx[e._n1._id] for e in self.edges], dtype=np.intp)
        dst = np.array([idx[e._n2._id] for e in self.edges], dtype=np.intp)
        loops = src == dst
        Ds = []
        for k in range(N):
            keep = self.kept[k] & ~loops
            Ds.append(_fill_unreachable(_apsp(n, src[keep], dst[keep])))
        self.D = np.array(Ds)                           # N x n x n
        mean, var = self.D.mean(0), self.D.var(0)
        with np.errstate(divide="ignore"):
            Wref = np.where(mean > 0, 1.0 / (mean * mean) / (1.0 + var), 0.0)
        self.reference = _smacof(mean, Wref, _classical(mean), iters=300)
        self.length = float(length)
        self._layouts = {}
        self.communities = bool(communities)
        self.colors = None
        if self.communities:
            labels = np.zeros((N, n), dtype=np.int64)
            for k in range(N):
                G = nx.Graph()
                G.add_nodes_from(range(n))
                keep = self.kept[k] & ~loops
                G.add_edges_from(zip(src[keep].tolist(), dst[keep].tolist()))
                for c, members in enumerate(nx.community.louvain_communities(G, seed=int(seed) + k)):
                    labels[k, list(members)] = c
            palette = colors.distinctColors(10)
            self.stability, self.colors, self.anchors = match_communities(labels, palette)
        else:
            self.stability = np.zeros(n, dtype=np.int64)
            self.anchors = []
        self._src, self._dst, self._loops = src, dst, loops
        self._alpha = min(1.0, max(0.0, float(alpha)))
        self._speed = max(0.05, float(speed))
        self.frame = 0
        self._timer = None
        self._hull_shape = hulls
        self._hulls = {}
        self._saved = ([(nd, nd.x, nd.y, nd.color) for nd in self.nodes], [(e, e.visible) for e in self.edges])
        g.addNodeField("hops_stability", DOUBLE, 0.0)
        g.addEdgeField("hops_frequency", DOUBLE, 0.0)
        for i, nd in enumerate(self.nodes):
            nd.hops_stability = float(self.stability[i]) / N
        for j, e in enumerate(self.edges):
            e.hops_frequency = float(self.kept[:, j].mean())
        self._label = None

    # ---- layout ------------------------------------------------------------------
    def _layout(self):
        """Positions of every realization at the current alpha (cached per alpha)."""
        key = round(self._alpha, 2)
        if key not in self._layouts:
            n = len(self.nodes)
            out = np.zeros((self.N, n, 2))
            for k in range(self.N):
                Dk = self.D[k]
                with np.errstate(divide="ignore"):
                    Wk = np.where(Dk > 0, 1.0 / (Dk * Dk), 0.0)
                out[k] = self.reference if key >= 1 else _smacof(Dk, Wk, self.reference, self.reference, key, iters=60)
            self._layouts[key] = out
        return self._layouts[key]

    # ---- showing a realization -------------------------------------------------------
    def show(self, k):
        """Show realization k (0-based)."""
        k = int(k) % self.N
        self.frame = k
        P = self._layout()[k] * self.length
        for i, nd in enumerate(self.nodes):
            nd.x = float(P[i, 0]) - nd.width / 2
            nd.y = float(P[i, 1]) - nd.height / 2
            if self.colors is not None:
                nd.color = self.colors[k][i]
        for j, e in enumerate(self.edges):
            e.visible = bool(self.kept[k, j])
        if self._hull_shape:
            self._update_hulls(k)
        self._update_label(P)

    def _update_hulls(self, k):
        view = self._s.view
        groups = {}
        for i, c in enumerate(self.colors[k] if self.colors else []):
            if c != NO_COMMUNITY:
                groups.setdefault(c, []).append(self.nodes[i])
        for c, h in list(self._hulls.items()):
            if c not in groups:
                view.hulls.pop(h._id, None)
                del self._hulls[c]
        for c, members in groups.items():
            h = self._hulls.get(c)
            if h is None or h._id not in view.hulls:
                h = self._s._encircle(members, self._hull_shape, f"{c},60", True, padding=8,
                                      **({"connect": True} if self._hull_shape == "blob" else {}))
                self._hulls[c] = h
            else:
                h._nodes[:] = members
        view.changed()

    def _update_label(self, P):
        view = self._s.view
        text = f"realization {self.frame + 1} / {self.N}"
        x, y = float(P[:, 0].min()), float(P[:, 1].min()) - 30
        rec = next((d for d in view.drawings if self._label is not None and d["i"] == self._label), None)
        if rec is None:
            self._label = self._s.ns["drawText"](x, y, text, size=14, anchor="start")._id
        else:
            rec.update(t=text, x=x, y=y)
            view.changed()

    # ---- playing -------------------------------------------------------------------
    def play(self):
        """Animate the realizations, one every .speed seconds."""
        self.pause()

        def tick():
            if self._timer is None:
                return
            self.show(self.frame + 1)
            self._s.flush()
        self._timer = self._s.gui.add_timer(tick, self._speed, True)

    def pause(self):
        """Stop on the realization shown."""
        if self._timer is not None:
            self._timer.stop()
            self._timer = None

    @property
    def playing(self):
        return self._timer is not None

    def stop(self):
        """Stop and put the graph back as it was (positions, colours, edges)."""
        self.pause()
        nodes, edges = self._saved
        for nd, x, y, c in nodes:
            nd.x, nd.y, nd.color = x, y, c
        for e, v in edges:
            e.visible = v
        view = self._s.view
        for h in self._hulls.values():
            view.hulls.pop(h._id, None)
        self._hulls = {}
        view.drawings = [d for d in view.drawings if d["i"] != self._label]
        self._label = None
        view.changed()

    @property
    def alpha(self):
        return self._alpha

    @alpha.setter
    def alpha(self, value):
        self._alpha = min(1.0, max(0.0, float(value)))
        self.show(self.frame)

    @property
    def speed(self):
        return self._speed

    @speed.setter
    def speed(self, value):
        self._speed = max(0.05, float(value))
        if self.playing:
            self.play()

    def values(self, f):
        """f(realization) for every realization; f takes a networkx graph with
        the graph's node names, e.g. h.values(nx.density)."""
        import networkx as nx
        names = [nd._name for nd in self.nodes]
        out = []
        for k in range(self.N):
            G = nx.Graph()
            G.add_nodes_from(names)
            keep = self.kept[k] & ~self._loops
            G.add_edges_from((names[a], names[b]) for a, b in zip(self._src[keep], self._dst[keep]))
            out.append(f(G))
        return out

    def __repr__(self):
        state = "playing" if self.playing else "paused"
        return (f"<netHOPs: {self.N} realizations of {len(self.edges)} uncertain edges, "
                f"alpha {self._alpha:g}, {self._speed:g}s each, {len(self.anchors)} communities, {state}>")


def _prob(prob, e):
    if callable(prob) and not isinstance(prob, Field):
        return float(prob(e))
    if isinstance(prob, (int, float)):
        return float(prob)
    return float(prob.get(e) if isinstance(prob, Field) else e._vals.get(prob, 0.0) or 0.0)


def _resolve(g, probability):
    """The probability source: a field (or its name), a number, or a function of an edge."""
    if probability is None:
        for name in _PROB_FIELDS:
            if name in g.edge_schema:
                return g.edge_schema[name]
        w = g.edge_schema.get("weight")
        if w is not None:
            vals = [w.get(e) for e in g._edges_list()]
            if vals and all(isinstance(v, (int, float)) and 0 <= v <= 1 for v in vals) and len(set(vals)) > 1:
                return w
        raise GuessError("netHOPs needs each edge's probability: netHOPs(probability=somefield), "
                         "or an edge field named probability, prob or p (or weights between 0 and 1)")
    if isinstance(probability, str):
        f = g.edge_schema.get(probability)
        if f is None:
            raise GuessError(f"{probability!r} is not an edge field")
        return f
    if isinstance(probability, Field) and probability.kind != EDGE:
        raise GuessError("probability= should be an edge field")
    return probability


def install(session):
    def netHOPs(probability=None, samples=100, alpha=0.5, speed=0.5, seed=0, communities=True, hulls=None, length=60):
        """netHOPs(probability) animates network hypothetical outcome plots
        (Zhang, Adar & Hullman 2021): when each edge exists only with some
        probability, it samples `samples` realizations (each edge kept
        independently with its probability) and shows them one after another,
        so you judge uncertainty by how often things appear: an edge, a path,
        an isolate, a community. probability= an edge field (or its name), a
        number, or a function of an edge; by default a field named
        probability, prob or p, or weight if it lies between 0 and 1.
        alpha= anchors the layout (0: each realization laid out on its own,
        1: nodes never move; the paper's aggregated stress layout), speed=
        seconds per realization. communities=true colours Louvain communities
        matched across realizations (the same community keeps its colour,
        grey: no stable community); hulls="hull", "blob" or "bubble" also
        draws a shape around each. Stores hops_stability (how consistently a
        node shares a community, 0..1) and hops_frequency (the share of
        realizations an edge is in). Returns the animation: .play(), .pause(),
        .show(k), .stop() (puts the graph back), .alpha, .speed, and
        .values(f) for a statistic's distribution, e.g. h.values(nx.density)."""
        g = session.graph
        prob = _resolve(g, probability)
        old = getattr(session, "_nethops", None)
        if old is not None:
            old.stop()
        h = NetHOPs(session, prob, samples, alpha, speed, seed, communities, hulls, length)
        session._nethops = h
        h.show(0)
        session.ns["center"]()
        h.play()
        return h

    session.register_command("netHOPs", netHOPs)
