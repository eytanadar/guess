"""Kronecker graphs and Multiplicative Attribute Graphs (MAG): fitting and generation.

Ported to numpy from SNAP (snap-adv/kronecker.cpp, snap-adv/mag.cpp and the
kronfit, krongen, magfit, maggen examples), BSD-3-Clause,
Copyright (c) 2007-2019 Jure Leskovec. Papers:

- J. Leskovec, D. Chakrabarti, J. Kleinberg, C. Faloutsos and Z. Ghahramani,
  "Kronecker graphs: an approach to modeling networks", JMLR 11 (2010).
  KronFit: gradient ascent on the log-likelihood, averaging the gradient over
  node-to-Kronecker-position permutations sampled by Metropolis node swaps,
  with the no-edge terms approximated by a Taylor expansion (log(1-x) ~ -x -
  x^2/2) so the sum over all non-edges costs O(1). KronGen: edges placed one
  at a time by recursive descent through the initiator.
- M. Kim and J. Leskovec, "Multiplicative Attribute Graph Model of Real-World
  Networks", Internet Mathematics 8 (2012), and "Modeling social networks
  with node attributes using the Multiplicative Attribute Graph model",
  UAI 2011 (MagFit, variational EM).

Differences from SNAP:
- kronFit proposes many node swaps at once (nodes chosen at random, swaps
  whose nodes neighbor another swap's nodes dropped) so each Metropolis
  test is exact and numpy does them together; SNAP swaps one pair at a time.
  The gradient is averaged once per batch of swaps rather than after every
  swap. Step sizes follow SNAP's GradDescent (each parameter moves between
  0.005 and a maximum step that shrinks from 0.05). An undirected graph is
  counted both ways, as in SNAP, but its log-likelihood is halved (and the
  initiator kept symmetric), so the permutation sampler runs at the right
  temperature; without that the fit comes out too extreme.
- magFit is a mean-field variational EM like MagFit but simpler: no
  mutual-information regularizer between attributes; the sum over all node
  pairs in the no-edge term is approximated by treating every node's partner
  as an average node (SNAP's "fast" E/M-steps do the same); the E-step
  updates every node's attribute probabilities in parallel (damped by half);
  the M-step sets each mu_l to the mean attribute probability and each
  Theta_l entry to the exact maximizer of the approximate bound (a
  quadratic) instead of a gradient step. Its log-likelihood is that
  variational lower bound, not the exact likelihood.
"""
import math

import numpy as np

from . import igr
from .model import INT, GuessError, scatter_position, note

MAX_FIT_NODES = 1 << 17         # padded Kronecker size kronFit / magFit accept
MAX_GEN_NODES = 1 << 17
MAX_GEN_EDGES = 2_000_000
MAX_MAG_ATTRS = 12              # makeMAG groups nodes by their 2^L attribute patterns


# ---- shared ------------------------------------------------------------------------

def _unique_pairs(n, src, dst, directed):
    """Distinct pairs, no self-loops; undirected pairs as (min, max)."""
    src, dst = np.asarray(src, np.intp), np.asarray(dst, np.intp)
    if not directed:
        src, dst = np.minimum(src, dst), np.maximum(src, dst)
    keep = src != dst
    key = np.unique(src[keep].astype(np.int64) * n + dst[keep])
    return key // n, key % n


def _fill_pairs(n, need, draw, directed, rng):
    """Draw distinct pairs until each group g has need[g] of them.
    draw(groups, rng) -> (src, dst) for one fresh candidate per entry of groups."""
    need = np.asarray(need, np.intp)
    have_keys = np.zeros(0, np.int64)
    have_grp = np.zeros(0, np.intp)
    short = need.copy()
    while short.sum() > 0:
        grp = np.repeat(np.arange(len(need)), np.where(short > 0, 2 * short + 4, 0))   # oversample; extras dropped below
        s, d = draw(grp, rng)
        if not directed:
            s, d = np.minimum(s, d), np.maximum(s, d)
        ok = s != d
        keys = np.concatenate([have_keys, (np.asarray(s, np.int64) * n + d)[ok]])
        grps = np.concatenate([have_grp, grp[ok]])
        _u, first = np.unique(keys, return_index=True)
        first.sort()                                  # kept pairs first, then fresh ones in draw order
        keys, grps = keys[first], grps[first]
        order = np.argsort(grps, kind="stable")
        keys, grps = keys[order], grps[order]
        rank = np.arange(len(grps)) - np.searchsorted(grps, grps)
        keep = rank < need[grps]
        have_keys, have_grp = keys[keep], grps[keep]
        short = need - np.bincount(have_grp, minlength=len(need))
    return have_keys // n, have_keys % n


def _stats(n, src, dst, directed):
    """Summary of a graph for comparing a model with the data."""
    from .algorithms import _nx
    nx = _nx()
    s, d = _unique_pairs(n, src, dst, False)
    deg = np.bincount(np.concatenate([s, d]), minlength=n)
    m = len(_unique_pairs(n, src, dst, directed)[0])
    G = nx.Graph()
    G.add_nodes_from(range(n))
    G.add_edges_from(zip(s.tolist(), d.tolist()))
    big = max((len(c) for c in nx.connected_components(G)), default=0)
    act = deg[deg > 0]
    return {"nodes": n, "non-isolated nodes": int(len(act)), "edges": m,
            "mean degree": round(float(deg.mean()), 3) if n else 0,
            "max degree": int(deg.max()) if n else 0,
            "degree std": round(float(deg.std()), 3) if n else 0,
            "clustering": round(igr.average_clustering(G), 4) if n <= 20000 else None,
            "largest component": big}


def _compare_rows(real, model):
    return [{"statistic": k, "graph": real[k], "model": model[k]} for k in real]


def _compare_text(rows):
    w = max(len(r["statistic"]) for r in rows) + 2
    out = [f"{'':{w}}{'graph':>12}{'model':>12}"]
    for r in rows:
        out.append(f"{r['statistic']:{w}}{str(r['graph']):>12}{str(r['model']):>12}")
    return out


def _graph_edges(graph):
    """(nodes, src, dst, directed) with undirected edges both ways when any edge is directed."""
    nodes = graph._nodes_list()
    idx = {v: i for i, v in enumerate(nodes)}
    es = [(idx[e._n1], idx[e._n2], e._directed) for e in graph._edges_list() if e._n1 is not e._n2]
    directed = any(d for _a, _b, d in es)
    src = [a for a, b, d in es] + [b for a, b, d in es if not d]
    dst = [b for a, b, d in es] + [a for a, b, d in es if not d]
    return nodes, np.array(src, np.intp), np.array(dst, np.intp), directed


def _directed_view(n, src, dst, directed):
    """Distinct directed pairs; an undirected graph counts each edge both ways (as SNAP)."""
    s, d = _unique_pairs(n, src, dst, directed)
    if not directed:
        s, d = np.concatenate([s, d]), np.concatenate([d, s])
    return s, d


# ---- Kronecker -----------------------------------------------------------------------

def _digits(N, n1, k):
    u = np.arange(N, dtype=np.intp)
    return np.stack([(u // n1 ** (k - 1 - l)) % n1 for l in range(k)], 1).astype(np.intp)


def kron_sample(theta, k, directed, rng):
    """KronGen fast placement: round(sum(theta)^k) directed edges (half as many
    undirected), each found by descending k levels choosing initiator cell
    (r, c) with probability theta[r, c] / sum(theta); repeats and self-loops
    are drawn again. Returns (N, src, dst)."""
    theta = np.asarray(theta, float)
    n1 = len(theta)
    N = n1 ** k
    S = theta.sum()
    M = int(round(S ** k)) // (1 if directed else 2)
    if M > (N * (N - 1) // (1 if directed else 2)) // 2:
        raise GuessError(f"this initiator gives about {M} edges for {N} nodes, too dense for "
                         "edge-by-edge placement; use a smaller initiator or fewer levels")
    if M > MAX_GEN_EDGES:
        raise GuessError(f"that would be {M} edges; up to {MAX_GEN_EDGES} here")
    p = (theta / S).ravel()
    scale = n1 ** np.arange(k - 1, -1, -1, dtype=np.intp)

    def draw(grp, rng):
        cells = rng.choice(n1 * n1, size=(len(grp), k), p=p)
        return (cells // n1) @ scale, (cells % n1) @ scale

    s, d = _fill_pairs(N, [M], draw, directed, rng)
    return N, s, d


class KroneckerFit:
    """A KronFit result: .initiator (list of lists), .loglik, .history (log-likelihood
    per iteration), .k (levels), .comparison (rows); print it for the summary."""

    def __init__(self, theta, k, n, edges, directed, loglik, history, comparison, seconds):
        self.theta = np.asarray(theta, float)
        self.initiator = [[round(float(x), 4) for x in row] for row in self.theta]
        self.k, self.n, self.edges, self.directed = k, n, edges, directed
        self.loglik, self.history, self.comparison, self.seconds = loglik, history, comparison, seconds

    def __repr__(self):
        n1 = len(self.theta)
        lines = [f"Kronecker fit (KronFit): {n1}x{n1} initiator, {self.k} levels = {n1 ** self.k} nodes "
                 f"(graph: {self.n} nodes, {self.edges} edges, {'directed' if self.directed else 'undirected'})",
                 "initiator:"]
        lines += ["  [" + ", ".join(f"{x:.4f}" for x in row) + "]" for row in self.theta]
        lines += [f"sum {self.theta.sum():.4f}: about {self.theta.sum() ** self.k:.0f} expected directed edges",
                  f"log-likelihood {self.loglik:.2f} ({len(self.history)} iterations, {self.seconds:.1f}s)",
                  "", "the graph against one generated from the fit (makeKronecker(fit, seed=1)):"]
        return "\n".join(lines + _compare_text(self.comparison))


def kron_fit(n, src, dst, directed, n1=2, iterations=50, samples=None, warmup=None, seed=0, init=None):
    """KronFit on graph nodes 0..n-1 (directed pairs src->dst). Returns
    (theta, k, loglik, history)."""
    rng = np.random.default_rng(seed)
    s, d = _directed_view(n, src, dst, directed)
    m = len(s)
    if m == 0:
        raise GuessError("kronFit needs a graph with edges")
    k = max(1, math.ceil(math.log(n) / math.log(n1) - 1e-9))
    N = n1 ** k
    if N > MAX_FIT_NODES:
        raise GuessError(f"kronFit handles up to {MAX_FIT_NODES} nodes after padding (this needs {N})")
    if init is None:
        init = [[0.9, 0.7], [0.5, 0.2]] if n1 == 2 else np.sort(rng.uniform(0.1, 0.9, (n1, n1)).ravel())[::-1].reshape(n1, n1)
    theta = np.array(init, float)
    if theta.shape != (n1, n1):
        raise GuessError(f"the initial initiator should be {n1} x {n1}")
    if not directed:
        theta = (theta + theta.T) / 2
    theta = np.clip(theta * m ** (1 / k) / theta.sum(), 1e-4, 0.9999)      # SNAP SetForEdges
    dig = _digits(N, n1, k)

    # start from degree order: the highest-degree node at the position with the highest expected degree
    deg = np.bincount(np.concatenate([s, d]), minlength=N)
    rs, cs = theta.sum(1), theta.sum(0)
    expdeg = np.prod(rs[dig], 1) + np.prod(cs[dig], 1)
    pos = np.empty(N, np.intp)
    pos[np.argsort(-deg, kind="stable")] = np.argsort(-expdeg, kind="stable")

    # incidence lists (edge ids per node) for the swap moves
    ends = np.concatenate([s, d])
    eids = np.concatenate([np.arange(m), np.arange(m)])
    order = np.argsort(ends, kind="stable")
    inc = eids[order]
    ptr = np.searchsorted(ends[order], np.arange(N + 1))
    B = max(1, min(n // 2, int(n / (4 * (1 + 2 * m / n)))))
    batches = int(samples) if samples is not None else 20
    warm = int(warmup) if warmup is not None else max(batches, math.ceil(10 * n / B))   # ~10 swap tries per node

    def edge_terms(logt, t, ps, pd):
        cells = dig[ps] * n1 + dig[pd]
        P = np.exp(logt.ravel()[cells].sum(1))
        return cells, P, logt.ravel()[cells].sum(1) + P + P * P / 2      # log P - (Taylor) log(1-P)

    def sweep(logt, t):
        a = rng.choice(n, B, replace=False)
        taken = np.zeros(N, bool)
        taken[a] = True
        b = rng.choice(N, min(N, 2 * B + 2), replace=False)
        b = b[~taken[b]][:len(a)]
        a = a[:len(b)]
        nb = len(a)
        owner = np.full(N, -1)
        owner[a] = owner[b] = np.arange(nb)
        nodes = np.concatenate([a, b])
        cnt = ptr[nodes + 1] - ptr[nodes]
        start = np.repeat(ptr[nodes] - np.cumsum(cnt) + cnt, cnt)
        e = inc[start + np.arange(cnt.sum())]
        prop = np.repeat(np.concatenate([np.arange(nb), np.arange(nb)]), cnt)
        os_, od = owner[s[e]], owner[d[e]]
        bad = np.zeros(nb, bool)
        bad[prop[((os_ >= 0) & (os_ != prop)) | ((od >= 0) & (od != prop))]] = True
        keep = ~bad[prop]
        e, first = np.unique(e[keep], return_index=True)
        prop = prop[keep][first]
        partner = np.full(N, -1)
        good = ~bad
        partner[a[good]], partner[b[good]] = b[good], a[good]

        def moved(x):
            q = partner[x]
            return np.where(q >= 0, pos[np.maximum(q, 0)], pos[x])

        delta = np.bincount(prop, edge_terms(logt, t, moved(s[e]), moved(d[e]))[2]
                            - edge_terms(logt, t, pos[s[e]], pos[d[e]])[2], minlength=nb)
        acc = good & (np.log(rng.random(nb)) < half * delta)
        pa, pb = pos[a[acc]], pos[b[acc]]
        pos[a[acc]], pos[b[acc]] = pb, pa

    # an undirected graph is counted both ways, so its log-likelihood is half the directed sum;
    # without the half the permutation sampler runs too cold and the fit comes out too extreme
    half = 1.0 if directed else 0.5
    lr = np.full(n1 * n1, 1e-5)
    mn, mx = 0.005, 0.05
    history = []
    for it in range(int(iterations)):
        logt = np.log(theta)
        S, S2 = theta.sum(), (theta ** 2).sum()
        for _ in range(warm):
            sweep(logt, theta)
        grad = np.zeros(n1 * n1)
        ll = 0.0
        for _ in range(batches):
            sweep(logt, theta)
            cells, P, w = edge_terms(logt, theta, pos[s], pos[d])
            ll += -S ** k - 0.5 * S2 ** k + w.sum()
            grad += (np.bincount(cells.ravel(), np.repeat(1 + P + P * P, k), minlength=n1 * n1)
                     / theta.ravel() - k * S ** (k - 1) - k * S2 ** (k - 1) * theta.ravel())
        grad = half * grad / batches
        if not directed:
            grad = (grad.reshape(n1, n1) + grad.reshape(n1, n1).T).ravel() / 2
        history.append(float(half * ll / batches))
        if it == int(iterations) - 1:
            break
        # SNAP GradDescent: per-parameter rates keep each move within [MnStep, MxStep]
        lr *= 0.95
        g = np.abs(grad)
        lo = 0.02 if it == 0 else mn
        step = np.clip(lr * g, lo, mx)
        lr = np.where(g > 0, step / np.where(g > 0, g, 1), lr)
        if it > 0 and mx > 3 * mn:
            mx *= 0.95
        theta = np.clip(theta + (np.sign(grad) * step).reshape(n1, n1), 1e-4, 0.9999)
    p = np.argsort(-np.diag(theta), kind="stable")          # relabel so the core is cell 0
    return theta[np.ix_(p, p)], k, history[-1], history


# ---- MAG --------------------------------------------------------------------------------

def mag_sample(n, mu, thetas, directed, rng, attrs=None):
    """Exact MAG sample: node attributes a[i, l] ~ Bernoulli(mu[l]) (or given),
    edge i->j with probability prod_l thetas[l][a_il][a_jl]. Nodes sharing an
    attribute pattern are grouped, the number of edges between two groups is
    binomial and the edges are drawn uniformly. Returns (attrs, src, dst)."""
    mu = np.asarray(mu, float)
    T = np.asarray(thetas, float)
    L = len(mu)
    if attrs is None:
        attrs = (rng.random((n, L)) < mu).astype(np.intp)
    code = attrs @ (1 << np.arange(L, dtype=np.intp))
    order = np.argsort(code, kind="stable")
    codes, start, size = np.unique(code[order], return_index=True, return_counts=True)
    bits = (codes[:, None] >> np.arange(L)) & 1
    logP = sum(np.log(np.clip(T[l], 1e-300, 1))[bits[:, None, l], bits[None, :, l]] for l in range(L)) \
        if L else np.zeros((len(codes), len(codes)))
    P = np.minimum(np.exp(logP), 1.0)
    C = len(codes)
    gi, gj = np.meshgrid(np.arange(C), np.arange(C), indexing="ij")
    pairs = np.outer(size, size).astype(float)
    same = gi == gj
    if directed:
        pairs[same] -= size
    else:
        pairs = np.where(gi < gj, pairs, np.where(same, size[:, None] * (size[:, None] - 1) / 2, 0))
    cnt = rng.binomial(pairs.astype(np.int64).ravel(), P.ravel())
    if cnt.sum() > MAX_GEN_EDGES:
        raise GuessError(f"that would be {cnt.sum()} edges; up to {MAX_GEN_EDGES} here")
    use = np.flatnonzero(cnt)
    gi, gj = gi.ravel()[use], gj.ravel()[use]

    def draw(grp, rng):
        a, b = gi[grp], gj[grp]
        return (order[start[a] + (rng.random(len(grp)) * size[a]).astype(np.intp)],
                order[start[b] + (rng.random(len(grp)) * size[b]).astype(np.intp)])

    pairs = pairs.astype(np.int64).ravel()[use]
    dense = cnt[use] * 2 > pairs              # rejection would crawl here: list the group's pairs instead
    s, d = _fill_pairs(n, np.where(dense, 0, cnt[use]), draw, directed, rng)
    ss, dd = [s], [d]
    for g in np.flatnonzero(dense):
        a, b = gi[g], gj[g]
        A_, B_ = order[start[a]:start[a] + size[a]], order[start[b]:start[b] + size[b]]
        if a == b:
            r, c = np.triu_indices(size[a], 1) if not directed else np.nonzero(~np.eye(size[a], dtype=bool))
        else:
            r, c = np.divmod(np.arange(size[a] * size[b]), size[b])
        pick = rng.choice(len(r), cnt[use][g], replace=False)
        ss.append(A_[r[pick]])
        dd.append(B_[c[pick]])
    return attrs, np.concatenate(ss), np.concatenate(dd)


class MAGFit:
    """A MagFit result: .mu (P(attribute l = 1)), .thetas (L 2x2 affinity
    matrices, thetas[l][a][b] for a node with value a linking to one with b),
    .phi (n x L attribute probabilities for the graph's nodes), .loglik
    (variational lower bound), .history; print it for the summary."""

    def __init__(self, mu, thetas, phi, n, edges, directed, loglik, history, comparison, seconds):
        self.mu = [round(float(x), 4) for x in mu]
        self.thetas = [[[round(float(x), 4) for x in row] for row in t] for t in thetas]
        self.phi, self.n, self.edges, self.directed = phi, n, edges, directed
        self.loglik, self.history, self.comparison, self.seconds = loglik, history, comparison, seconds

    def __repr__(self):
        lines = [f"MAG fit (variational EM): {len(self.mu)} binary attributes "
                 f"(graph: {self.n} nodes, {self.edges} edges, {'directed' if self.directed else 'undirected'})",
                 f"{'':6}{'mu':>8}   theta [[00, 01], [10, 11]]"]
        for l, (m, t) in enumerate(zip(self.mu, self.thetas)):
            lines.append(f"{'a' + str(l):6}{m:>8.4f}   [[{t[0][0]:.4f}, {t[0][1]:.4f}], [{t[1][0]:.4f}, {t[1][1]:.4f}]]")
        lines += [f"log-likelihood bound {self.loglik:.2f} ({len(self.history) - 1} iterations, {self.seconds:.1f}s)",
                  "", "the graph against one generated from the fit (makeMAG(fit, seed=1)):"]
        return "\n".join(lines + _compare_text(self.comparison))


def mag_fit(n, src, dst, directed, L=4, iterations=30, estep=3, seed=0):
    """Variational EM for the MAG model. Returns (mu, thetas, phi, loglik, history)."""
    rng = np.random.default_rng(seed)
    s, d = _directed_view(n, src, dst, directed)
    m = len(s)
    if m == 0:
        raise GuessError("magFit needs a graph with edges")
    eps = 1e-6
    phi = rng.uniform(0.2, 0.8, (n, L))
    mu = phi.mean(0)
    T = np.empty((L, 2, 2))
    for l in range(L):
        a, b, c = rng.uniform(0.7, 0.95), rng.uniform(0.3, 0.6), rng.uniform(0.05, 0.3)
        T[l] = [[a, b], [b, c]]
    q = lambda: np.stack([1 - phi, phi], 2)                      # n x L x 2
    Q = q()
    T *= (m / (n * n * np.prod(np.einsum("lx,lxy,ly->l", Q.mean(0), T, Q.mean(0))))) ** (1 / L)
    T = np.clip(T, 1e-4, 1)

    def pair(Qa, M, Qb):                                          # per edge, per l: q_a^T M_l q_b
        a, b = Qa[..., 1], Qb[..., 1]
        return (1 - a) * ((1 - b) * M[:, 0, 0] + b * M[:, 0, 1]) + a * ((1 - b) * M[:, 1, 0] + b * M[:, 1, 1])

    def out_in(Q, mbar, M):                                       # n x L: q_i^T M_l m, m^T M_l q_i
        v, w = np.einsum("lxy,ly->lx", M, mbar), np.einsum("lx,lxy->ly", mbar, M)
        p = Q[..., 1]
        return (1 - p) * v[:, 0] + p * v[:, 1], (1 - p) * w[:, 0] + p * w[:, 1]

    def all_pairs(Q, mbar, M):
        # sum over all pairs of prod_l q_i^T M_l q_j, each node's partner taken as an average node
        o, i_ = out_in(Q, mbar, M)
        return n / 2 * (np.prod(o, 1).sum() + np.prod(i_, 1).sum())

    def bound():
        Q = q()
        qs, qd = Q[s], Q[d]
        mbar = Q.mean(0)
        f, f2 = pair(qs, T, qd), pair(qs, T * T, qd)
        logs = pair(qs, np.log(T), qd).sum(1)
        EP, EP2 = np.prod(f, 1), np.prod(f2, 1)
        allP, allP2 = all_pairs(Q, mbar, T), all_pairs(Q, mbar, T * T)
        lik = (logs + EP + EP2 / 2).sum() - allP - allP2 / 2
        pc = np.clip(phi, eps, 1 - eps)
        mc = np.clip(mu, eps, 1 - eps)
        prior = (pc * np.log(mc) + (1 - pc) * np.log(1 - mc)).sum()
        ent = -(pc * np.log(pc) + (1 - pc) * np.log(1 - pc)).sum()
        return float(lik + prior + ent)

    history = [bound()]
    for _ in range(int(iterations)):
        # E-step: mean-field updates, one attribute at a time, all nodes together
        for _e in range(int(estep)):
            for l in range(L):
                Q = q()
                mbar = Q.mean(0)
                qs, qd = Q[s], Q[d]
                f, f2 = pair(qs, T, qd), pair(qs, T * T, qd)
                rest = np.prod(np.delete(f, l, 1), 1)
                rest2 = np.prod(np.delete(f2, l, 1), 1)
                lt, t, t2 = np.log(T[l]), T[l], T[l] ** 2
                ql_s, ql_d = qs[:, l], qd[:, l]
                # d/d phi of an out-edge term (node = source) and an in-edge term (node = target)
                dv = lambda M, qo: (qo @ M.T)[:, 1] - (qo @ M.T)[:, 0]      # (M q_other)[1] - [0]
                dw = lambda M, qo: (qo @ M)[:, 1] - (qo @ M)[:, 0]          # (q_other^T M)[1] - [0]
                out = dv(lt, ql_d) + rest * dv(t, ql_d) + rest2 * dv(t2, ql_d) / 2
                inn = dw(lt, ql_s) + rest * dw(t, ql_s) + rest2 * dw(t2, ql_s) / 2
                D = np.bincount(s, out, minlength=n) + np.bincount(d, inn, minlength=n)
                for M, half in ((T, 1.0), (T * T, 0.5)):
                    o, i_ = out_in(Q, mbar, M)
                    ro, ri = np.prod(np.delete(o, l, 1), 1), np.prod(np.delete(i_, l, 1), 1)
                    Ml = M[l]
                    D -= half * n * (ro * ((Ml @ mbar[l])[1] - (Ml @ mbar[l])[0])
                                     + ri * ((mbar[l] @ Ml)[1] - (mbar[l] @ Ml)[0]))
                mc = np.clip(mu[l], eps, 1 - eps)
                new = 1 / (1 + np.exp(-np.clip(math.log(mc / (1 - mc)) + D, -30, 30)))
                phi[:, l] = 0.5 * phi[:, l] + 0.5 * new
        # M-step: mu, then each Theta entry maximized exactly
        mu = np.clip(phi.mean(0), 1e-3, 1 - 1e-3)
        Q = q()
        mbar = Q.mean(0)
        qs, qd = Q[s], Q[d]
        f, f2 = pair(qs, T, qd), pair(qs, T * T, qd)
        (o, i_), (o2, i2) = out_in(Q, mbar, T), out_in(Q, mbar, T * T)
        for l in range(L):
            # the bound is c log t - K1 t - K2 t^2 / 2 in each entry t of Theta_l, so each has a closed form
            W = qs[:, l, :, None] * qd[:, l, None, :]               # arcs x 2 x 2
            c = W.sum(0)
            others = lambda F: np.prod(np.delete(F, l, 1), 1)
            aE = np.einsum("e,exy->xy", others(f), W)
            bE = np.einsum("e,exy->xy", others(f2), W)
            aA = n / 2 * (np.outer(others(o) @ Q[:, l], mbar[l]) + np.outer(mbar[l], others(i_) @ Q[:, l]))
            bA = n / 2 * (np.outer(others(o2) @ Q[:, l], mbar[l]) + np.outer(mbar[l], others(i2) @ Q[:, l]))
            K1, K2 = aA - aE, bA - bE
            root = (-K1 + np.sqrt(np.maximum(K1 * K1 + 4 * np.maximum(K2, 0) * c, 0))) / (2 * np.maximum(K2, 1e-12))
            new = np.where(K2 > 1e-12, root, np.where(K1 > 1e-12, c / np.maximum(K1, 1e-12), 1.0))
            T[l] = np.clip(new, 1e-4, 1.0)
            f[:, l], f2[:, l] = pair(qs, T, qd)[:, l], pair(qs, T * T, qd)[:, l]
            (o, i_), (o2, i2) = out_in(Q, mbar, T), out_in(Q, mbar, T * T)
        history.append(bound())
    # label each attribute so value 0 is the better-connected one
    for l in range(L):
        if T[l, 1, 1] > T[l, 0, 0]:
            T[l] = T[l, ::-1, ::-1]
            phi[:, l] = 1 - phi[:, l]
            mu[l] = 1 - mu[l]
    # match the edge count expected when attributes are drawn from mu (the mean-field
    # posterior correlates a node's attributes, which the generative model doesn't)
    mv = np.stack([1 - mu, mu], 1)
    expected = n * (n - 1) * np.prod(np.einsum("lx,lxy,ly->l", mv, T, mv))
    T = np.clip(T * (m / expected) ** (1 / L), 1e-4, 1)
    return mu, T, phi, bound(), history


# ---- commands ---------------------------------------------------------------------------

def install(session):
    def _build(n, edges_s, edges_d, directed, node_fields, label, layout):
        gr = session.graph
        gr.clear()
        nfs = {}
        for name in node_fields:
            nfs[name] = gr.addNodeField(name, INT, 0)
            nfs[name].categorical = True
        nodes = []
        for i in range(n):
            v = gr.addNode(f"nd{i}")
            v.label = f"nd{i}"
            v.x, v.y = scatter_position(v._name)
            for name, vals in node_fields.items():
                nfs[name].set(v, int(vals[i]))
            nodes.append(v)
        for a, b in zip(edges_s.tolist(), edges_d.tolist()):
            gr.addEdge(nodes[a], nodes[b], directed)
        session.scene()
        if layout and n > 0:
            session.lay_out_generated(n)
        note(f"generated {label}: {n} nodes, {len(edges_s)} edges")

    def _check_levels(n1, k):
        if k < 1 or n1 ** k > MAX_GEN_NODES:
            raise GuessError(f"makeKronecker: {n1}^{k} nodes; up to {MAX_GEN_NODES} here")

    def kronFit(size=2, iterations=50, samples=20, warmup=None, seed=0):
        """Fit a stochastic Kronecker graph to the graph (KronFit, Leskovec et
        al. 2010): a small size x size initiator matrix whose k-th Kronecker
        power gives every pair of the size^k nodes its probability of an edge
        (the graph is padded with isolated nodes up to the next power of size,
        as SNAP does). The fit climbs the log-likelihood by gradient steps,
        averaging over ways of matching the graph's nodes to the model's
        (sampled by Metropolis node swaps).
        A cell 0 near 1 with small others means a core-periphery hierarchy.
        Returns the fit (fit.initiator, fit.loglik) and shows the graph
        against one generated from it; makeKronecker(fit) generates more.
        Undirected edges count both ways. Ported from SNAP (BSD, Leskovec).

        Arguments:
            size        the initiator's size (2 or more)
            iterations  how many gradient steps
            samples     batches of node swaps averaged per step
            warmup      batches of swaps before each step (default: about 10
                        tries per node)
            seed        random seed"""
        import time
        t0 = time.time()
        n1 = int(size)
        if n1 < 2:
            raise GuessError("kronFit: size should be 2 or more")
        nodes, src, dst, directed = _graph_edges(session.graph)
        n = len(nodes)
        if n < 2:
            raise GuessError("kronFit needs at least two nodes")
        theta, k, ll, hist = kron_fit(n, src, dst, directed, n1, iterations, samples, warmup, seed)
        N, gs, gd = kron_sample(theta, k, directed, np.random.default_rng(1))
        rows = _compare_rows(_stats(n, src, dst, directed), _stats(N, gs, gd, directed))
        m = len(_unique_pairs(n, src, dst, directed)[0])
        return KroneckerFit(theta, k, n, m, directed, ll, hist, rows, time.time() - t0)

    def makeKronecker(initiator, k=None, seed=0, directed=None, isolates=True, layout=True):
        """Replace the graph with a stochastic Kronecker graph: the initiator's
        k-th Kronecker power gives each pair of nodes its edge probability.
        Edges are placed one at a time as in SNAP's KronGen: about
        sum(initiator)^k of them (half that many when undirected), each found
        by descending k levels, choosing a cell of the initiator in
        proportion to its value; repeats and self-loops are drawn again.

        Arguments:
            initiator  a square matrix of probabilities, or a kronFit(...)
                       result
            k          the Kronecker power: size^k nodes (default: a fit's k;
                       needed for a matrix)
            seed       random seed
            directed   true for directed edges (default: a fit's direction;
                       true for a matrix)
            isolates   false leaves out the nodes no edge reached (a fitted
                       graph was padded with isolated nodes up to a power of
                       the initiator's size, so this is closer to compare)
            layout     false skips laying out the new network

        Example: makeKronecker([[0.9, 0.5], [0.5, 0.1]], 8) (2^8 nodes)"""
        if isinstance(initiator, KroneckerFit):
            theta = initiator.theta
            k = initiator.k if k is None else k
            directed = initiator.directed if directed is None else directed
        else:
            try:
                theta = np.array(initiator, float)
            except (TypeError, ValueError):
                raise GuessError("makeKronecker: give a square matrix (list of lists) or a kronFit result") from None
        if theta.ndim != 2 or theta.shape[0] != theta.shape[1] or theta.shape[0] < 2:
            raise GuessError("makeKronecker: the initiator should be a square matrix, at least 2 x 2")
        if (theta < 0).any() or (theta > 1).any():
            raise GuessError("makeKronecker: initiator entries are probabilities between 0 and 1")
        if k is None:
            raise GuessError("makeKronecker(initiator, k): give the number of levels k")
        k = int(k)
        _check_levels(len(theta), k)
        directed = True if directed is None else bool(directed)
        N, s, d = kron_sample(theta, k, directed, np.random.default_rng(seed))
        if not isolates:
            used, inv = np.unique(np.concatenate([s, d]), return_inverse=True)
            N, s, d = len(used), inv[:len(s)], inv[len(s):]
        _build(N, s, d, directed, {}, "makeKronecker", layout)

    def magFit(attributes=4, iterations=20, estep=3, seed=0):
        """Fit a Multiplicative Attribute Graph model (Kim & Leskovec 2012):
        every node has hidden yes/no attributes, attribute l being 1 with
        probability mu_l, and a node
        links to another with probability the product over attributes of
        theta_l[its value][the other's value], so each attribute can make
        like link to like (large diagonal) or form a core and periphery.
        Fitted by variational EM in the spirit of SNAP's MagFit (a simpler
        mean-field version; see the manual). Returns the fit (fit.mu,
        fit.thetas, fit.loglik, a lower bound on the log-likelihood) and
        shows the graph against one generated from it; makeMAG(fit)
        generates more. Undirected edges count both ways.

        Arguments:
            attributes  how many hidden attributes
            iterations  rounds of EM
            estep       inner passes over the attributes in each E-step
            seed        random seed"""
        import time
        t0 = time.time()
        L = int(attributes)
        if not 1 <= L <= MAX_MAG_ATTRS:
            raise GuessError(f"magFit: attributes should be between 1 and {MAX_MAG_ATTRS}")
        nodes, src, dst, directed = _graph_edges(session.graph)
        n = len(nodes)
        if n < 2:
            raise GuessError("magFit needs at least two nodes")
        if n > MAX_FIT_NODES:
            raise GuessError(f"magFit handles up to {MAX_FIT_NODES} nodes")
        mu, T, phi, ll, hist = mag_fit(n, src, dst, directed, L, iterations, estep, seed)
        _a, gs, gd = mag_sample(n, mu, T, directed, np.random.default_rng(1))
        rows = _compare_rows(_stats(n, src, dst, directed), _stats(n, gs, gd, directed))
        m = len(_unique_pairs(n, src, dst, directed)[0])
        return MAGFit(mu, T, phi, n, m, directed, ll, hist, rows, time.time() - t0)

    def makeMAG(n, mu=None, thetas=None, seed=0, directed=None, layout=True):
        """Replace the graph with a Multiplicative Attribute Graph: each node
        gets binary attributes and each pair is linked with probability the
        product over attributes l of thetas[l][a][b], a and b being the two
        nodes' values. The attributes are kept as node fields mag0, mag1, ...
        (colorize(mag0)). Sampled exactly, pattern by pattern.

        Arguments:
            n         how many nodes; or a magFit(...) result, which gives mu
                      and thetas: makeMAG(fit) or makeMAG(fit, n)
            mu        for each attribute, the probability it is 1, a list
                      (with a fit as the first argument, this is n; default:
                      the fitted graph's size)
            thetas    for each attribute, a 2 x 2 matrix of link
                      probabilities by the two nodes' values
            seed      random seed
            directed  true for directed edges (default: the fit's direction,
                      else false)
            layout    false skips laying out the new network

        Example: makeMAG(500, [0.5, 0.3], [[[0.9, 0.4], [0.4, 0.1]], [[0.8, 0.2], [0.2, 0.8]]])"""
        if isinstance(n, MAGFit):
            fit, n = n, mu
            mu, thetas = fit.mu, fit.thetas
            n = fit.n if n is None else n
            directed = fit.directed if directed is None else directed
        if mu is None or thetas is None:
            raise GuessError("makeMAG(n, mu, thetas): give the attribute probabilities and affinity matrices, or a magFit result")
        try:
            mu, T = np.array(mu, float).ravel(), np.array(thetas, float)
        except (TypeError, ValueError):
            raise GuessError("makeMAG: mu is a list of probabilities, thetas a list of 2x2 matrices") from None
        if T.shape != (len(mu), 2, 2):
            raise GuessError(f"makeMAG: give one 2x2 theta per attribute ({len(mu)} of them)")
        if len(mu) > MAX_MAG_ATTRS:
            raise GuessError(f"makeMAG: up to {MAX_MAG_ATTRS} attributes")
        if (mu < 0).any() or (mu > 1).any() or (T < 0).any() or (T > 1).any():
            raise GuessError("makeMAG: mu and theta entries are probabilities between 0 and 1")
        n = int(n)
        if not 1 <= n <= MAX_GEN_NODES:
            raise GuessError(f"makeMAG: n between 1 and {MAX_GEN_NODES}")
        directed = bool(directed) if directed is not None else False
        attrs, s, d = mag_sample(n, mu, T, directed, np.random.default_rng(seed))
        _build(n, s, d, directed, {f"mag{l}": attrs[:, l] for l in range(len(mu))}, "makeMAG", layout)

    for fn in (kronFit, makeKronecker, magFit, makeMAG):
        session.register_command(fn.__name__, fn)
