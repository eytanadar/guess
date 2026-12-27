"""Overlapping communities with membership strengths, ported to numpy from
SNAP (BSD-3, Copyright (c) 2007-2019 Jure Leskovec; snap-adv/agmfast,
agmattr, agmdirected and examples/bigclam, cesna, coda).

    bigclamClusters()      BigCLAM: Yang & Leskovec, "Overlapping community
                           detection at scale: a nonnegative matrix
                           factorization approach", WSDM 2013
    cesnaClusters(fields)  CESNA: Yang, McAuley & Leskovec, "Community
                           detection in networks with node attributes",
                           ICDM 2013
    codaClusters()         CoDA: Yang, McAuley & Leskovec, "Detecting cohesive
                           and 2-mode communities in directed and undirected
                           networks", WSDM 2014

Every node u gets a nonnegative strength F[u, c] for each community c, and two
nodes link with probability 1 - exp(-eps - F_u . F_v) (CoDA: sender strengths
F_u against receiver strengths H_v). The strengths are fitted by projected
gradient ascent with a backtracking line search per node (SNAP's step rule:
alpha 0.05, beta 0.3, ten tries, gradients clipped at +-10), starting from
the "locally minimal" neighborhoods of SNAP (Gleich & Seshadhri KDD 2012).
Unlike SNAP, which updates one node at a time, every node's step is taken
at once against the others' current strengths (vectorized over the edge
list); for undirected models the joint move is then halved until the whole
likelihood improves, so the fit only ever gets better. CoDA alternates the
sender and receiver strengths, whose rows are independent, as SNAP does.
Fits stop when the likelihood improves by less than 1e-4 of itself (SNAP's
rule), at most 1000 sweeps.

The number of communities, when not given, is SNAP's held-out cross
validation: 10% of the edges and a sample of non-edges are hidden, the model
is fitted for counts from 5 to min(100, nodes/5) (ten values spaced
geometrically) and the count whose hidden pairs are best predicted wins
(three folds; BIC when there are 50 edges or fewer). Differences from
SNAP: the hidden non-edges are a sample (10 per hidden edge, at most 10% of
all non-edges) weighted to stand for 10% of them, and the trial fits run to
a relative change of 1e-3 rather than 0.05 (all-at-once sweeps gain less per
sweep). It refits 33 models, so it is ~30x slower than giving count.
"""
import math
import time

import numpy as np

from .model import BOOL, DOUBLE, INT, NODE, GSet, GuessError, as_field

ALPHA, BETA, TRIES = 0.05, 0.3, 10       # SNAP's backtracking line search
CLIP = 10.0                              # SNAP clips each gradient entry to +-10
MAX_SWEEPS = 1000                        # SNAP: 1000 * nodes single-node updates
MIN_SIZE = 3                             # SNAP drops smaller communities
LASSO = 1.0                              # CESNA's L1 weight on the attribute model
FOLDS, HO_FRAC = 3, 0.1                  # SNAP's cross-validation
CV_THRES = 1e-3                          # SNAP fits held-out models to 0.05; one-at-a-time sweeps get further per check


# ---- fitting --------------------------------------------------------------------------

def _rsum(ptr, vals):
    """Row sums of per-arc values (arcs sorted by row; ptr: CSR row pointers)."""
    out = np.zeros((len(ptr) - 1,) + vals.shape[1:])
    full = ptr[:-1] < ptr[1:]
    if full.any():
        out[full] = np.add.reduceat(vals, ptr[:-1][full], axis=0)
    return out


def _side(n, rows, nbrs, hrows, hnbrs):
    """Arcs (row -> neighbor) sorted by row, plus the hidden pairs per row."""
    o, h = np.lexsort((nbrs, rows)), np.lexsort((hnbrs, hrows))
    rows, nbrs, hrows, hnbrs = rows[o], nbrs[o], hrows[h], hnbrs[h]
    at = np.arange(n + 1)
    return rows, nbrs, np.searchsorted(rows, at), np.searchsorted(hrows, at), hnbrs


def _logsig(z):
    return -np.logaddexp(0.0, -z)


class _Attrs:
    """CESNA's attribute model: P(x_uk = 1) = sigmoid(F_u . W_k + b_k)."""

    def __init__(self, X, mask, k):
        self.X, self.M = X, mask
        self.W = np.zeros((X.shape[1], k + 1))

    def _z(self, Z, W=None):
        W = self.W if W is None else W
        return Z @ W[:, :-1].T + W[:, -1]

    def _ll(self, z, M):
        return M * (self.X * _logsig(z) + (1 - self.X) * _logsig(-z))

    def rows(self, Z):
        return self._ll(self._z(Z), self.M).sum(1)

    def grad(self, Z):
        return ((self.X - 1 / (1 + np.exp(-self._z(Z)))) * self.M) @ self.W[:, :-1]

    def held_out(self, F):
        return self._ll(self._z(F), 1 - self.M).sum()

    def fit_w(self, F):
        """One line-searched gradient step per attribute (all at once)."""
        Z1 = np.hstack([F, np.ones((len(F), 1))])

        def obj(W, which=None):
            return self._ll(self._z(F, W), self.M).sum(0) - LASSO * np.abs(W[:, :-1]).sum(1)

        G = ((self.X - 1 / (1 + np.exp(-self._z(F)))) * self.M).T @ Z1
        G[:, :-1] -= LASSO * np.sign(self.W[:, :-1])
        gg = (G * G).sum(1)
        self.W = _line_search(self.W, G, gg >= 1e-4, obj, -10.0, 10.0)


def _line_search(X, G, active, obj, lo, hi):
    """SNAP's backtracking (Armijo) step for every active row of X at once."""
    l0, gg = obj(X), (G * G).sum(1)
    t = np.ones(len(X))
    done = ~active
    for _ in range(TRIES):
        todo = ~done
        if not todo.any():
            break
        Z = X.copy()
        Z[todo] = np.clip(X[todo] + t[todo, None] * G[todo], lo, hi)
        ok = todo & (obj(Z, todo) >= l0 + ALPHA * t * gg)
        done |= ok
        t[todo & ~ok] *= BETA
    t[~done] = 0.0
    step = active & (t > 0)
    out = X.copy()
    out[step] = np.clip(X[step] + t[step, None] * G[step], lo, hi)
    return out


def _ascend(X, Y, side, eps, maxval, restrict, attr=None, alpha=0.0):
    """Update every row of X (Y fixed); returns (new X, objective at old X).
    Row objective: sum over arcs log(1 - exp(-eps - X_u.Y_v)) - X_u . B_u,
    B_u = the Y strengths of every node u has no (visible) arc to."""
    rows, nbrs, ptr, hptr, hnbrs = side
    n = len(X)
    Yn = Y[nbrs]
    B = Y.sum(0) - Y - _rsum(ptr, Yn)
    if len(hnbrs):
        B -= _rsum(hptr, Y[hnbrs])
    if restrict:          # SNAP: only communities a neighbor belongs to
        allowed = _rsum(ptr, (Yn > 0).astype(float)) > 0
        X = np.where(allowed, X, 0.0)
    wg = 1.0 - alpha if attr is not None else 1.0

    def obj(Z, which=None):
        r, Yv = (rows, Yn) if which is None else (rows[which[rows]], Yn[which[rows]])
        d = eps + np.einsum("ij,ij->i", Z[r], Yv)
        out = wg * (np.bincount(r, np.log(-np.expm1(-d)), n) - (Z * B).sum(1))
        return out + alpha * attr.rows(Z) if attr is not None else out

    d = eps + np.einsum("ij,ij->i", X[rows], Yn)
    with np.errstate(over="ignore"):          # expm1 -> inf for very strong ties: that term is 0, as it should be
        G = wg * (_rsum(ptr, Yn / np.expm1(d)[:, None]) - B)
    if attr is not None:
        G += alpha * attr.grad(X)
    if restrict:
        G = np.where(allowed, G, 0.0)
    G[(X <= 0) & (G < 0)] = 0.0                     # projected: can't go below 0
    G[np.abs(G) < 1e-4] = 0.0
    G = np.clip(G, -CLIP, CLIP)
    return _line_search(X, G, (G * G).sum(1) >= 1e-4, obj, 0.0, maxval)


def _graph_ll(X, Y, side, eps):
    """Sum of the rows' link objectives (undirected: every pair twice)."""
    rows, nbrs, ptr, hptr, hnbrs = side
    Yn = Y[nbrs]
    d = eps + np.einsum("ij,ij->i", X[rows], Yn)
    B = Y.sum(0) - Y - _rsum(ptr, Yn)
    if len(hnbrs):
        B -= _rsum(hptr, Y[hnbrs])
    return np.log(-np.expm1(-d)).sum() - (X * B).sum()


class _Net:
    """The graph as index arrays: unique edges (u < v unless directed)."""

    def __init__(self, nodes, edges, directed):
        self.nodes, self.n, self.directed = nodes, len(nodes), directed
        idx = {x: i for i, x in enumerate(nodes)}
        pairs = set()
        for e in edges:
            a, b = idx[e._n1], idx[e._n2]
            if a == b:
                continue
            if directed:
                pairs.add((a, b))
                if not e._directed:
                    pairs.add((b, a))
            else:
                pairs.add((min(a, b), max(a, b)))
        self.E = np.array(sorted(pairs), dtype=np.intp).reshape(-1, 2)
        und = np.unique(np.sort(self.E, 1), axis=0)
        both = np.concatenate([und, und[:, ::-1]])
        o = np.lexsort((both[:, 1], both[:, 0]))
        self.ptr = np.searchsorted(both[o, 0], np.arange(self.n + 1))
        self.adj = both[o, 1]                          # undirected neighbor lists (CSR)
        self.deg = np.diff(self.ptr)
        self.outdeg = np.bincount(self.E[:, 0], minlength=self.n)
        self.indeg = np.bincount(self.E[:, 1], minlength=self.n)
        self.und = und

    def nbrs(self, u):
        return self.adj[self.ptr[u]:self.ptr[u + 1]]

    def eps(self):
        """PNoCom = 1/N as in SNAP, as the term added to every dot product."""
        return -math.log1p(-1.0 / max(self.n, 2))

    def conductance(self):
        """Conductance of each node's closed neighborhood (degree < 5: 1)."""
        n, deg = self.n, self.deg
        m2 = 2 * len(self.und)
        a, b = self.und[:, 0], self.und[:, 1]
        sets = [set(self.nbrs(u).tolist()) for u in range(n)]
        common = np.array([len(sets[x] & sets[y]) for x, y in zip(a.tolist(), b.tolist())], float)
        tri = (np.bincount(a, common, n) + np.bincount(b, common, n)) / 2
        vol = deg + _rsum(self.ptr, deg[self.adj].astype(float))
        cut = vol - 2 * (deg + tri)
        phi = np.where(vol == m2, 1.0,
                       np.where(2 * vol > m2, cut / np.maximum(m2 - vol, 1),
                                np.where(vol == 0, 0.0, cut / np.maximum(vol, 1))))
        return np.where(deg < 5, 1.0, phi)

    def init(self, k, rng, phi):
        """SNAP's NeighborComInit: seed communities from nodes whose
        neighborhood is locally best (lowest conductance), each with its
        neighbors; communities left empty get 10 random nodes."""
        F = np.zeros((self.n, k))
        H = np.zeros((self.n, k)) if self.directed else None
        invalid = np.zeros(self.n, bool)
        c = 0
        for u in np.lexsort((np.arange(self.n), phi)):
            if c >= k:
                break
            if invalid[u]:
                continue
            members = np.append(self.nbrs(u), u)
            if self.directed:
                F[members[self.outdeg[members] > 0], c] = 1.0
                H[members[self.indeg[members] > 0], c] = 1.0
            else:
                F[members, c] = 1.0
            invalid[self.nbrs(u)] = True
            c += 1
        for M in (F, H) if self.directed else (F,):
            for c in np.flatnonzero(M.sum(0) == 0):
                M[rng.integers(self.n, size=10), c] = rng.random(10)
        return F, H

    def holdout(self, rng):
        """Hide 10% of the edges and a weighted sample of non-edges."""
        n, E = self.n, self.E
        h = int(round(HO_FRAC * len(E)))
        ho_e = E[rng.permutation(len(E))[:h]]
        pairs = n * (n - 1) // (1 if self.directed else 2)
        free = pairs - len(E)
        m = int(min(HO_FRAC * free, 10 * max(h, 1)))
        codes = set((E[:, 0].astype(np.int64) * n + E[:, 1]).tolist())
        got = set()
        while len(got) < m:
            a, b = rng.integers(n, size=2 * m), rng.integers(n, size=2 * m)
            if not self.directed:
                a, b = np.minimum(a, b), np.maximum(a, b)
            for x in (a * n + b)[a != b].tolist():
                if x not in codes:
                    got.add(x)
                    if len(got) >= m:
                        break
        ne = np.array(sorted(got), dtype=np.int64)
        ne = np.stack([ne // n, ne % n], 1).reshape(-1, 2)
        return ho_e, ne, (HO_FRAC * free / m if m else 0.0)

    def sides(self, ho=None):
        """Arc arrays for the rows of F (and of H when directed)."""
        n, E = self.n, self.E
        hid = np.zeros((0, 2), np.intp)
        if ho is not None:
            ho_e, ne, _ = ho
            hid = np.concatenate([ho_e, ne])
            keep = ~np.isin(E[:, 0].astype(np.int64) * n + E[:, 1], ho_e[:, 0].astype(np.int64) * n + ho_e[:, 1])
            E = E[keep]
        if self.directed:
            return (_side(n, E[:, 0], E[:, 1], hid[:, 0], hid[:, 1]),
                    _side(n, E[:, 1], E[:, 0], hid[:, 1], hid[:, 0]))
        E2, H2 = np.concatenate([E, E[:, ::-1]]), np.concatenate([hid, hid[:, ::-1]])
        return _side(n, E2[:, 0], E2[:, 1], H2[:, 0], H2[:, 1]), None


def _fit(net, k, rng, phi, ho=None, attr=None, alpha=0.0, maxval=1000.0, restrict=True, thres=1e-4):
    F, H = net.init(k, rng, phi)
    sf, sh = net.sides(ho)
    eps = net.eps()
    wg = 1.0 - alpha if attr is not None else 1.0

    def total(F):
        return wg * _graph_ll(F, F, sf, eps) / 2 + (alpha * attr.rows(F).sum() if attr is not None else 0.0)

    L = _graph_ll(F, H, sf, eps) if net.directed else total(F)
    for sweep in range(MAX_SWEEPS):
        prev = L
        if net.directed:          # rows of F are independent given H (and vice versa): exact
            F = _ascend(F, H, sf, eps, maxval, restrict)
            H = _ascend(H, F, sh, eps, maxval, restrict)
            L = _graph_ll(F, H, sf, eps)
        else:
            # every row steps at once, so steps can collide: damp the joint move until the
            # whole likelihood improves (SNAP updates one node at a time instead)
            D, tau = _ascend(F, F, sf, eps, maxval, restrict, attr, alpha) - F, 1.0
            for _ in range(20):
                Lt = total(F + tau * D)
                if Lt >= prev:
                    F, L = F + tau * D, Lt
                    break
                tau *= 0.5
            if attr is not None:
                attr.fit_w(F)
                L = total(F)
        if L - prev <= thres * abs(prev):
            break
    return F, (F if H is None else H), L, sweep + 1


def _held_out(net, F, H, ho):
    ho_e, ne, w = ho
    d = net.eps() + np.einsum("ij,ij->i", F[ho_e[:, 0]], H[ho_e[:, 1]])
    dn = net.eps() + np.einsum("ij,ij->i", F[ne[:, 0]], H[ne[:, 1]])
    return np.log(-np.expm1(-d)).sum() - w * dn.sum()


def _counts(n):
    hi = max(2, min(100, n // 5))
    lo = min(5, hi)
    gap = math.exp(math.log(hi / lo) / 10)
    ks = [lo]
    while len(ks) < 10 and ks[-1] < hi:
        ks.append(max(ks[-1] + 1, int(ks[-1] * gap)))
    if ks[-1] < hi:
        ks.append(hi)
    return [k for k in ks if k <= hi]


def choose_count(net, rng, phi, attrs=None, alpha=0.0, maxval=1000.0, restrict=True):
    """SNAP's FindComsByCV: the count whose fit best predicts hidden pairs."""
    ks = _counts(net.n)
    scores = np.zeros(len(ks))
    if len(net.E) <= 50:                  # too few edges to hide: BIC as SNAP
        for i, k in enumerate(ks):
            at = None if attrs is None else _Attrs(attrs, np.ones_like(attrs), k)
            _, _, L, _ = _fit(net, k, rng, phi, None, at, alpha, maxval, restrict)
            scores[i] = 2 * L - net.n * k * 2 * math.log(net.n)
    else:
        for _ in range(FOLDS):
            ho = net.holdout(rng)
            mask = None if attrs is None else (rng.random(attrs.shape) >= HO_FRAC).astype(float)
            for i, k in enumerate(ks):
                at = None if attrs is None else _Attrs(attrs, mask, k)
                F, H, _, _ = _fit(net, k, rng, phi, ho, at, alpha, maxval, restrict, thres=CV_THRES)
                s = _held_out(net, F, H, ho)
                scores[i] += s if at is None else (1 - alpha) * s + alpha * at.held_out(F)
    best = ks[int(np.argmax(scores))]
    print("number of communities by " + ("BIC" if len(net.E) <= 50 else "held-out likelihood") + ": "
          + ", ".join(f"{k}{'*' if k == best else ''} ({s:.1f})" for k, s in zip(ks, scores)))
    return best


def threshold(net):
    """delta = sqrt(-log(1 - eps)), eps = the graph's edge density (paper)."""
    pairs = net.n * (net.n - 1) / (1 if net.directed else 2)
    e = min(len(net.E) / pairs, 1 - 1e-12) if pairs else 0.0
    return math.sqrt(-math.log1p(-e))


# ---- node attributes for CESNA -----------------------------------------------------

def attribute_matrix(graph, fields, nodes):
    """Binary node attributes: text/categorical fields one-hot ("dept=sales"),
    boolean fields as is, numeric fields 1 above the median ("age>31")."""
    cols, names = [], []
    for f in fields:
        vals = [f.get(x) for x in nodes]
        if f.type == BOOL:
            cols.append([1.0 if v else 0.0 for v in vals])
            names.append(f.name)
        elif f.type in (INT, DOUBLE) and not getattr(f, "categorical", False):
            num = np.array([float(v) if v is not None else np.nan for v in vals])
            if np.isnan(num).all():
                continue
            med = float(np.nanmedian(num))
            col, op = np.nan_to_num(num > med).astype(float), ">"
            if col.min() == col.max():          # e.g. a 0/1 field whose median is 1
                col, op = np.nan_to_num(num >= med).astype(float), ">="
            cols.append(col.tolist())
            names.append(f"{f.name}{op}{med:g}")
        else:
            levels = sorted({v for v in vals if v not in (None, "")}, key=str)
            if len(levels) > 100:
                raise GuessError(f"{f.name} has {len(levels)} values; cesnaClusters one-hot encodes "
                                 "text fields and allows up to 100")
            for lev in levels:
                cols.append([1.0 if v == lev else 0.0 for v in vals])
                names.append(f"{f.name}={lev}")
    if not cols:
        raise GuessError("cesnaClusters needs node fields with values (e.g. dept)")
    return np.array(cols, float).T, names


# ---- commands -------------------------------------------------------------------------

def install(session):

    def prepare(directed):
        g = session.graph
        nodes = g._nodes_list()
        net = _Net(nodes, g._edges_list(), directed)
        if len(net.E) == 0 or net.n < 3:
            raise GuessError("needs a graph with edges (and at least three nodes)")
        return g, net

    def count_of(count):
        if count is None:
            return None
        k = int(count)
        if k < 1:
            raise GuessError("count should be 1 or more (or None to choose it)")
        return k

    def store(g, net, name, groups, strengths):
        """<name>_classes ("0;2"), <name>_count and one strength field per
        community; groups ranked largest first."""
        name = str(getattr(name, "name", name))
        lists = [[] for _ in range(net.n)]
        for i, members in enumerate(groups):
            for u in members:
                lists[u].append(i)
        fl = g.addNodeField(f"{name}_classes", "VARCHAR", "")
        fc = g.addNodeField(f"{name}_count", INT, 0)
        for u, x in enumerate(net.nodes):
            fl.set(x, ";".join(map(str, lists[u])))
            fc.set(x, len(lists[u]))
        for suffix, M in strengths:
            for i in range(M.shape[1]):
                f = g.addNodeField(f"{name}{suffix}{i}", DOUBLE, 0.0)
                for u, x in enumerate(net.nodes):
                    f.set(x, round(float(M[u, i]), 6))
        return sum(1 for ks in lists if len(ks) > 1)

    def extract(net, score, cut, *mats):
        """Communities with at least MIN_SIZE members above cut, largest first;
        members ordered by strength. Returns (order of columns, member lists)."""
        out = []
        for c in range(score.shape[1]):
            members = np.flatnonzero(np.any([M[:, c] > cut for M in mats], 0))
            if len(members) >= MIN_SIZE:
                out.append((c, members[np.argsort(-score[members, c], kind="stable")]))
        out.sort(key=lambda cm: (-len(cm[1]), -score[:, cm[0]].sum(), cm[0]))
        return [c for c, _ in out], [m for _, m in out]

    def cut_of(net, minStrength):
        return threshold(net) if minStrength is None else float(minStrength)

    def result(net, groups, labels, what):
        return GSet((GSet([net.nodes[u] for u in m], lab) for m, lab in zip(groups, labels)),
                    f"{len(groups)} {what}")

    def bigclamClusters(count=None, seed=0, name="bigclam", minStrength=None):
        """Finds overlapping communities with BigCLAM (Yang & Leskovec 2013,
        ported from SNAP): every node gets a strength of membership in every
        community, and two nodes are likelier to be linked the more
        communities they share strongly (P = 1 - exp(-sum of products of
        strengths)). Stores bigclam_classes ("0;2"), bigclam_count and the raw
        strengths bigclam0, bigclam1, ... (0 = none); returns the
        communities, largest first (members strongest first).
        showOverlaps(bigclam_classes) draws them; resize(bigclam0) shows one
        community's core. Direction and weights are ignored.

        Arguments:
            count        how many communities to fit (default: chosen by hiding
                         some edges and keeping the count that predicts them
                         best, which is slower)
            seed         random seed (None varies the result)
            name         prefix for the stored fields
            minStrength  strength a node needs to count as a member (default:
                         sqrt(-log(1 - density)))"""
        t0 = time.time()
        g, net = prepare(False)
        rng = np.random.default_rng(seed)
        phi = net.conductance()
        k = count_of(count) or choose_count(net, rng, phi)
        F, _, _, sweeps = _fit(net, k, rng, phi)
        cut = cut_of(net, minStrength)
        cols, groups = extract(net, F, cut, F)
        shared = store(g, net, name, groups, [("", F[:, cols])])
        print(f"BigCLAM: {len(groups)} communities of {k} fitted, {shared} nodes in more than one "
              f"(strength > {cut:.3g}; {name}_classes, {name}0...) [{sweeps} sweeps, {time.time() - t0:.1f}s]")
        return result(net, groups, [f"community {i}" for i in range(len(groups))], "overlapping communities")

    def cesnaClusters(fields, count=None, alpha=0.5, seed=0, name="cesna", minStrength=None):
        """Finds overlapping communities from the links and from node
        attributes together, with CESNA (Yang, McAuley & Leskovec 2013,
        ported from SNAP): like bigclamClusters, but each community also
        predicts attributes (a logistic model per attribute), so nodes that
        share attributes are drawn together and each community is described
        by the attributes it raises. Stores cesna_classes, cesna_count and
        strengths cesna0, cesna1, ...; prints and labels each community with
        its most characteristic attributes.

        Arguments:
            fields       a node field or a list of them, e.g. [dept, jobfun];
                         text fields become one yes/no attribute per value
                         (dept=sales), true/false fields stay as they are,
                         numbers become "above the median"
            count        how many communities to fit (default: chosen by
                         cross-validation, which is slower)
            alpha        weight of the attributes against the links, from 0
                         (links only) up to but not including 1
            seed         random seed (None varies the result)
            name         prefix for the stored fields
            minStrength  strength a node needs to count as a member (default:
                         sqrt(-log(1 - density)))"""
        t0 = time.time()
        if not 0.0 <= float(alpha) < 1.0:
            raise GuessError("alpha should be between 0 (links only) and 1 (exclusive)")
        alpha = float(alpha)
        g, net = prepare(False)
        fs = [as_field(g, f, "cesnaClusters", (NODE,))
              for f in (fields if isinstance(fields, (list, tuple, GSet)) else [fields])]
        X, names = attribute_matrix(g, fs, net.nodes)
        rng = np.random.default_rng(seed)
        phi = net.conductance()
        k = count_of(count) or choose_count(net, rng, phi, X, alpha, 10.0, False)
        attr = _Attrs(X, np.ones_like(X), k)
        F, _, _, sweeps = _fit(net, k, rng, phi, None, attr, alpha, maxval=10.0, restrict=False)
        cut = cut_of(net, minStrength)
        cols, groups = extract(net, F, cut, F)
        shared = store(g, net, name, groups, [("", F[:, cols])])
        labels = []
        print(f"CESNA: {len(groups)} communities of {k} fitted, {shared} nodes in more than one "
              f"(strength > {cut:.3g}; {name}_classes, {name}0...) [{sweeps} sweeps, {time.time() - t0:.1f}s]")
        for i, c in enumerate(cols):
            w = attr.W[:, c]
            top = [j for j in np.argsort(-w, kind="stable")[:3] if w[j] > 0.01]
            desc = ", ".join(f"{names[j]} ({w[j]:.2f})" for j in top) or "no attribute"
            labels.append(f"community {i}" + (f": {', '.join(names[j] for j in top)}" if top else ""))
            print(f"  community {i} ({len(groups[i])} nodes): {desc}")
        return result(net, groups, labels, "overlapping communities")

    def codaClusters(count=None, seed=0, name="coda", minStrength=None):
        """Finds communities in a directed network with CoDA (Yang, McAuley &
        Leskovec 2014, ported from SNAP): each node gets a sending and a
        receiving strength for every community, and u -> v is likelier the
        more u sends to communities v receives in. A community can be
        cohesive (its senders are its receivers: a group that talks among
        itself) or 2-mode (senders differ from receivers: fans and stars,
        buyers and sellers). Stores coda_classes (communities a node sends or
        receives in), coda_count, and strengths coda_out0, coda_in0, ...;
        prints each community's kind, senders and receivers; returns the
        communities, largest first. Undirected edges count both ways.

        Arguments:
            count        how many communities to fit (default: chosen by
                         cross-validation, which is slower)
            seed         random seed (None varies the result)
            name         prefix for the stored fields
            minStrength  strength a node needs to count as a sender or
                         receiver (default: sqrt(-log(1 - density)))"""
        t0 = time.time()
        g, net = prepare(True)
        rng = np.random.default_rng(seed)
        phi = net.conductance()
        k = count_of(count) or choose_count(net, rng, phi)
        F, H, _, sweeps = _fit(net, k, rng, phi)
        cut = cut_of(net, minStrength)
        cols, groups = extract(net, F + H, cut, F, H)
        shared = store(g, net, name, groups, [("_out", F[:, cols]), ("_in", H[:, cols])])
        print(f"CoDA: {len(groups)} communities of {k} fitted, {shared} nodes in more than one "
              f"(strength > {cut:.3g}; {name}_classes, {name}_out0, {name}_in0...) "
              f"[{sweeps} sweeps, {time.time() - t0:.1f}s]")
        labels = []
        for i, c in enumerate(cols):
            snd, rcv = set(np.flatnonzero(F[:, c] > cut)), set(np.flatnonzero(H[:, c] > cut))
            jac = len(snd & rcv) / max(len(snd | rcv), 1)
            kind = "cohesive" if jac > 0.2 else "2-mode"         # SNAP's Thres2Mode
            labels.append(f"community {i} ({kind}: {len(snd)} senders, {len(rcv)} receivers)")

            def few(s, M):
                top = sorted(s, key=lambda u: -M[u, c])
                return ", ".join(net.nodes[u]._name for u in top[:8]) + (" ..." if len(top) > 8 else "")
            print(f"  community {i} {kind}: senders {few(snd, F) or '-'}; receivers {few(rcv, H) or '-'}")
        return result(net, groups, labels, "communities")

    for fn in (bigclamClusters, cesnaClusters, codaClusters):
        session.register_command(fn.__name__, fn)


__all__ = ["install", "choose_count", "threshold", "attribute_matrix"]
