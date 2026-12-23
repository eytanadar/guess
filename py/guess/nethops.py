"""Network Hypothetical Outcome Plots (Zhang, Adar & Hullman, "Visualizing
Uncertainty in Probabilistic Graphs with Network Hypothetical Outcome Plots
(NetHOPs)", IEEE TVCG 2021), following the authors' R code (NetHOPs/report/
scripts: helper-nodeColoring.R, helper-dynamicLayout.R) and the layout it
calls, graphlayouts::layout_as_dynamic (R/layout_dynamic.R, src/stress.cpp,
R/utils.R adjust_dist).

Each edge exists with a probability. netHOPs() samples N realizations (every
edge kept independently with its probability) and animates them, so
uncertainty is read as frequency: how often an edge, a path or a community
shows up.

Layout (layout_as_dynamic):
- Shortest-path distances per realization; an unreachable pair takes, in
  realization order, the previous realization's (already filled) distance
  interpolated toward the next realization where it is reachable, plus one;
  the next one plus one at the first realization; sqrt(n) if never reachable.
- Reference layout: stress majorization on the mean distances, weights
  1/mean^2 + 1/(1 + variance), from classical MDS of the union graph with a
  little jitter.
- Each realization: plain stress majorization (weights 1/d^2) starting from
  the previous realization's layout (the reference for the first), then
  blended with the reference: (1 - alpha) * layout + alpha * reference.
  Stress majorization runs up to 500 sweeps and stops once stress improves by
  less than 1e-4 of itself. (The paper's Eq. 2-3 describe the weights as a
  product and the anchoring inside the stress; the code does the above.)
- Each realization's coordinates are then scaled to the same box, each axis
  on its own (normalize_layoutCoordinate, igraph::norm_coords).

Communities (helper-nodeColoring.R):
- A community per node per realization (the study used igraph's
  cluster_optimal, exact modularity; here Louvain, which scales).
- Co-community counts: for each linked pair, the realizations in which the
  edge is present and both ends share a community.
- A node's isolate threshold: the first threshold t at which, keeping only
  pairs counted at least t times, it has no partner left.
- For t = 1, 2, ...: in each component of two or more nodes, the node with
  the highest isolate threshold (lowest index on ties) gets the next color
  of Tableau's Classic 10 unless it has one; stop once every node is alone.
- In each realization, the anchors (most stable first) color their whole
  community; communities with no anchor take the unused colors, the
  community with the most stable member first."""
import math

import numpy as np

from . import igr
from .model import DOUBLE, EDGE, Field, GuessError
from .stresslayouts import apsp as _apsp, classical as _classical, stress_major

_PROB_FIELDS = ("probability", "prob", "p")
# Tableau "Classic 10" (get_tableauColor), then the R code's backup list for more
TABLEAU10 = ["#1F77B4", "#FF7F0E", "#2CA02C", "#D62728", "#9467BD", "#8C564B", "#E377C2", "#7F7F7F", "#BCBD22", "#17BECF"]
BACKUP = ["#4E79A7", "#F28E2B", "#59A14F", "#B6992D", "#499894", "#E15759", "#79706E", "#D37295", "#B07AA1", "#9D7660",
          "#A0CBE8", "#FFBE7D", "#8CD17D", "#F1CE63", "#86BCB6", "#FF9D9A", "#BAB0AC", "#FABFD2", "#D4A6C8", "#D7B5A6"]
TABLEAU10 = [f"{int(h[1:3], 16)},{int(h[3:5], 16)},{int(h[5:7], 16)}" for h in TABLEAU10]   # as "r,g,b"
BACKUP = [f"{int(h[1:3], 16)},{int(h[3:5], 16)},{int(h[5:7], 16)}" for h in BACKUP]
NO_COMMUNITY = "190,190,190"      # only when every color is taken
MAX_CELLS = 30_000_000            # realizations x nodes^2 kept in memory


def adjust_dist(D):
    """graphlayouts' adjust_dist on an N x n x n array: fills unreachable (inf)
    entries in realization order, in place, so a filled value is what the
    next realization sees as its previous one."""
    D = np.array(D, dtype=float)
    N, n = D.shape[0], D.shape[1]
    # the next realization where each pair is reachable (from the original values)
    nxt_v = np.full((N, n, n), np.inf)
    nxt_i = np.zeros((N, n, n))
    cur_v, cur_i = np.full((n, n), np.inf), np.zeros((n, n))
    for k in range(N - 1, -1, -1):
        nxt_v[k], nxt_i[k] = cur_v, cur_i
        fin = np.isfinite(D[k])
        cur_v = np.where(fin, D[k], cur_v)
        cur_i = np.where(fin, k, cur_i)
    for k in range(N):
        bad = ~np.isfinite(D[k])
        if not bad.any():
            continue
        nv, ni = nxt_v[k], nxt_i[k]
        has_next = np.isfinite(nv)
        if k == 0:
            val = np.where(has_next, nv + 1, math.sqrt(n))
        else:
            last = D[k - 1]                       # already filled: always finite
            with np.errstate(divide="ignore", invalid="ignore"):
                beta = (k - (k - 1)) / (ni - (k - 1))
                val = np.where(has_next, (1 - beta) * last + beta * nv + 1, last + 1)
        D[k][bad] = val[bad]
    return D


def norm_coords(X, lo=-0.5, hi=0.5):
    """igraph::norm_coords: each axis scaled to [lo, hi] on its own."""
    out = np.array(X, dtype=float)
    for c in range(2):
        a, b = out[:, c].min(), out[:, c].max()
        out[:, c] = (lo + hi) / 2 if b - a < 1e-12 else lo + (out[:, c] - a) * (hi - lo) / (b - a)
    return out


def _components(adj):
    """Connected components of a boolean adjacency matrix, as sorted index lists."""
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


def isolate_thresholds(W, N):
    """compute_isolateThreshold: the first t (1..N) at which a node, keeping only
    pairs counted at least t times, has no partner (N + 1 if it never does)."""
    best = W.max(1) if len(W) > 1 else np.zeros(len(W), dtype=np.int64)
    return np.minimum(best + 1, N + 1)


def match_communities(labels, linked, palette=None):
    """helper-nodeColoring.R. labels: N x n community ids; linked: N x n x n,
    whether a pair is joined by an edge in each realization. Returns (isolate
    threshold per node, color per node per realization, anchor nodes in rank
    order)."""
    palette = list(palette or TABLEAU10 + BACKUP)
    N, n = labels.shape
    W = np.zeros((n, n), dtype=np.int64)            # create_coCommunityEdgelist
    for row, L in zip(labels, linked):
        W += (row[:, None] == row[None, :]) & L
    np.fill_diagonal(W, 0)
    T = isolate_thresholds(W, N)
    colour = {}                                      # assign_nodeColors
    vault = list(palette)
    for t in range(1, int(T.max()) + 1):
        comps = _components(W >= t)
        if len(comps) == n:
            break
        reps = []
        for comp in comps:
            if len(comp) > 1:
                rep = max(comp, key=lambda i: (T[i], -i))
                reps.append((T[rep], rep))
        for _score, rep in sorted(reps, key=lambda r: -r[0]):      # stable: most stable first
            if rep not in colour and vault:
                colour[rep] = vault.pop(0)
    anchors = sorted(colour, key=lambda i: (-T[i], i))
    unused = [c for c in palette if c not in colour.values()]
    frames = []
    for row in labels:                               # assign_colorToSingleNetwork
        node_col = [None] * n
        comms = {}
        for i, c in enumerate(row.tolist()):
            comms.setdefault(c, []).append(i)
        for a in anchors:
            if node_col[a] is None:
                for i in comms[row[a]]:
                    node_col[i] = colour[a]
        free = list(unused)
        rest = [m for m in comms.values() if node_col[m[0]] is None]
        for m in sorted(rest, key=lambda m: -max(T[i] for i in m)):
            c = free.pop(0) if free else NO_COMMUNITY
            for i in m:
                node_col[i] = c
        frames.append(node_col)
    return T, frames, anchors


class NetHOPs:
    """An animation of sampled realizations of a graph whose edges are
    uncertain (see netHOPs). .play(), .pause(), .show(k) and .stop() (puts the
    graph back); .alpha (layout anchoring, 0..1), .speed (seconds per
    realization) and .tween (0..1, the share of it spent changing) can be
    changed while it plays; .frame is the realization
    shown; .values(f) gives f(realization) for each one, where f takes a
    networkx graph, e.g. h.values(nx.density)."""

    def __init__(self, session, prob, samples, alpha, speed, seed, communities, hulls, length, tween=0.4):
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
        if N * n * n > MAX_CELLS:
            raise GuessError(f"netHOPs keeps every realization's distances: {N} realizations of {n} nodes is "
                             f"too many; use fewer samples= (at most {MAX_CELLS // (n * n)})")
        rng = np.random.default_rng(seed)
        self.kept = rng.random((N, m)) < p              # realization x edge
        src = np.array([idx[e._n1._id] for e in self.edges], dtype=np.intp)
        dst = np.array([idx[e._n2._id] for e in self.edges], dtype=np.intp)
        loops = src == dst
        self.D = adjust_dist([_apsp(n, src[self.kept[k] & ~loops], dst[self.kept[k] & ~loops]) for k in range(N)])
        mean, var = self.D.mean(0), self.D.var(0)
        with np.errstate(divide="ignore"):
            Wref = np.where(mean > 0, 1.0 / (mean * mean), 0.0) + 1.0 / (1.0 + var)
        np.fill_diagonal(Wref, 0.0)
        union = _apsp(n, src[(p > 0) & ~loops], dst[(p > 0) & ~loops])
        finite = union[np.isfinite(union)]
        union[~np.isfinite(union)] = (finite.max() if finite.size else 0) + 1
        start = _classical(union) + rng.uniform(-0.1, 0.1, (n, 2))
        self.reference = stress_major(start, Wref, mean)
        # the box every realization is scaled into: about the reference's own size
        self.length = float(length) * max(2.0, float(mean.max()))
        self._layouts = {}
        self.communities = bool(communities)
        self.colors = None
        if self.communities:
            labels = np.zeros((N, n), dtype=np.int64)
            linked = np.zeros((N, n, n), dtype=bool)
            for k in range(N):
                keep = self.kept[k] & ~loops
                linked[k, src[keep], dst[keep]] = True
                linked[k, dst[keep], src[keep]] = True
                G = nx.Graph()
                G.add_nodes_from(range(n))
                keep = self.kept[k] & ~loops
                G.add_edges_from(zip(src[keep].tolist(), dst[keep].tolist()))
                for c, members in enumerate(igr.louvain(G, seed=int(seed) + k)):
                    labels[k, list(members)] = c
            self.threshold, self.colors, self.anchors = match_communities(labels, linked)
        else:
            self.threshold = np.ones(n, dtype=np.int64)
            self.anchors = []
        self._src, self._dst, self._loops = src, dst, loops
        self._alpha = min(1.0, max(0.0, float(alpha)))
        self._speed = max(0.05, float(speed))
        self._tween = min(1.0, max(0.0, float(tween)))
        self.frame = 0
        self._timer = None
        self._hull_shape = hulls
        self._hulls = {}
        self._saved = ([(nd, nd.x, nd.y, nd.color) for nd in self.nodes], [(e, e.visible) for e in self.edges])
        g.addNodeField("hops_stability", DOUBLE, 0.0)
        g.addEdgeField("hops_frequency", DOUBLE, 0.0)
        for i, nd in enumerate(self.nodes):
            nd.hops_stability = (float(self.threshold[i]) - 1) / N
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
            prev = self.reference
            for k in range(self.N):
                Dk = self.D[k]
                with np.errstate(divide="ignore"):
                    Wk = np.where(Dk > 0, 1.0 / (Dk * Dk), 0.0)
                # layout_as_dynamic: a plain stress layout from the previous one, blended with the reference
                X = self.reference if key >= 1 else stress_major(prev, Wk, Dk)
                prev = (1 - key) * X + key * self.reference
                out[k] = norm_coords(prev)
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
        groups = {c: m for c, m in groups.items() if len(m) > 1}     # no shape around a lone node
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
            self._stage()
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
        """Stop and put the graph back as it was (positions, colors, edges)."""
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

    def _stage(self):
        """Animate the change just made (not in the R prototype, which jumps): edges
        that vanish fade out in the first third, nodes glide, new edges fade in
        in the last third, over `tween` of the frame's time."""
        if self._tween > 0:
            self._s.pending_morph = {"duration": self._tween * self._speed * 1000,
                                     "nodeAppearAfter": 2 / 3, "nodeDisappearBy": 1 / 3,
                                     "edgeAppearAfter": 2 / 3, "edgeDisappearBy": 1 / 3,
                                     "colorStep": True}         # community colors switch, never blend

    @property
    def tween(self):
        return self._tween

    @tween.setter
    def tween(self, value):
        self._tween = min(1.0, max(0.0, float(value)))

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
    if not isinstance(probability, (Field, int, float)) and not callable(probability):
        raise GuessError(f"probability= should be an edge field, a number or a function of an edge, not {probability!r}")
    return probability


def install(session):
    def netHOPs(probability=None, samples=100, alpha=0.5, speed=0.5, seed=0, communities=True, hulls=None, length=60,
                tween=0.4):
        """Animates network hypothetical outcome plots (Zhang, Adar & Hullman
        2021): when each edge exists only with some probability, it samples
        realizations (each edge kept independently with its probability) and
        shows them one after another, so you judge uncertainty by how often
        things appear: an edge, a path, an isolate, a community. Stores
        hops_stability (0..1: how many realizations a node stays linked to and
        in a community with its most constant partner) and hops_frequency (the
        share of realizations an edge is in). Follows the authors' R code and
        graphlayouts' layout_as_dynamic. Returns the animation: .play(),
        .pause(), .show(k), .stop() (puts the graph back), .alpha, .speed, and
        .values(f) for a statistic's distribution, e.g. h.values(nx.density).

        Arguments:
            probability  each edge's probability: an edge field (or its name), a
                         number, or a function of an edge (default: a field named
                         probability, prob or p, or weight if it lies between 0
                         and 1)
            samples      how many realizations to draw (default 100)
            alpha        anchors the layout: each realization's stress layout is
                         blended with a reference layout of the average
                         distances, (1 - alpha) * own + alpha * reference (0: each
                         on its own, 1: nodes never move; default 0.5)
            speed        seconds per realization (default 0.5)
            seed         seed for the sampling (default 0)
            communities  true (default) colors Louvain communities matched across
                         realizations, so the same community keeps its color
                         (Tableau 10)
            hulls        "hull", "blob" or "bubble" also draws that shape around
                         each community (default: none)
            length       scale of the layout: pixels per unit of average distance
                         (default 60)
            tween        the share of each realization's time spent changing to it
                         (default 0.4): vanishing edges fade out, nodes glide, new
                         edges fade in, so it's clearer what changed; 0 jumps, as
                         the authors' prototype did"""
        g = session.graph
        prob = _resolve(g, probability)
        old = getattr(session, "_nethops", None)
        if old is not None:
            old.stop()
        h = NetHOPs(session, prob, samples, alpha, speed, seed, communities, hulls, length, tween)
        session._nethops = h
        h.show(0)
        session.ns["center"]()
        h.play()
        return h

    session.register_command("netHOPs", netHOPs)
