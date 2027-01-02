"""Sparse stress (Ortmann, Klimenta and Brandes 2016, "A Sparse Stress Model"): stress
layout without all-pairs distances. Each node keeps its graph neighbours at their lengths
exactly and stands at its distance from each of k pivots, a pivot's term weighted by how
many nodes near it the pivot stands in for. Memory and work per round are O(n k + m), so it
runs where full stress (Graphviz's neato, n^2 distances) cannot. Starts from pivot MDS."""

import numpy as np

PIVOTS = 100
ROUNDS = 40
SAMPLES = 16


def _distances(n, I, J, lens, sources):
    """Graph distances (len(sources) x n, inf: unreachable) along the edges (I, J) of length lens."""
    from . import igr
    ig = igr.module()
    if ig is not None:
        H = ig.Graph(n=n, edges=list(zip(I.tolist(), J.tolist())))
        uniform = np.allclose(lens, lens[0]) if len(lens) else True
        D = np.array(H.distances(source=list(sources), weights=None if uniform else lens.tolist()), float)
        return D * (lens[0] if uniform and len(lens) else 1.0)
    from .layouts import _bfs_hops                     # no igraph: hops times the mean length
    a = np.concatenate([I, J])
    b = np.concatenate([J, I])
    o = np.lexsort((b, a))
    indptr = np.zeros(n + 1, np.intp)
    np.cumsum(np.bincount(a, minlength=n), out=indptr[1:])
    D = _bfs_hops(indptr, b[o], n, list(sources)).astype(float)
    D[D < 0] = np.inf
    return D * (float(lens.mean()) if len(lens) else 1.0)


def sparse_stress(n, I, J, lens, pivots=PIVOTS, rounds=ROUNDS, seed=0):
    """Positions (n x 2) of one connected piece with edges (I, J) of the given lengths."""
    if n == 1:
        return np.zeros((1, 2))
    lens = np.asarray(lens, float)
    k = min(n, int(pivots))
    deg = np.bincount(I, minlength=n) + np.bincount(J, minlength=n)
    piv = [int(np.argmax(deg))]
    rows = [_distances(n, I, J, lens, piv)[0]]
    mind = rows[0].copy()
    while len(piv) < k:                               # max-min pivots
        nxt = int(np.argmax(np.where(np.isfinite(mind), mind, -1)))
        if mind[nxt] <= 0:
            break
        piv.append(nxt)
        rows.append(_distances(n, I, J, lens, [nxt])[0])
        mind = np.minimum(mind, rows[-1])
    D = np.array(rows)                                # pivots x n
    P = np.array(piv)
    # start: classical MDS of the pivot distances (pivot MDS)
    C = D.T ** 2
    C = -0.5 * (C - C.mean(0) - C.mean(1)[:, None] + C.mean())
    U, S, _ = np.linalg.svd(C, full_matrices=False)
    X = U[:, :2] * S[:2]
    if np.ptp(X) == 0:
        X = np.random.default_rng(seed).normal(size=(n, 2))
    el = np.hypot(*(X[I] - X[J]).T)
    if len(el) and np.median(el) > 0:
        X *= float(np.median(lens)) / float(np.median(el))
    # each node belongs to its nearest pivot; pivot p's term for node i weighs the members of
    # p's region within d(p, i) / 2 of p (at least 1), over d^2
    own = np.argmin(D, 0)
    W = np.zeros_like(D)
    for r in range(len(P)):
        mine = np.sort(D[r, own == r])
        W[r] = np.maximum(np.searchsorted(mine, D[r] / 2, "right"), 1)
    with np.errstate(divide="ignore"):
        W = W / D ** 2
    W[~np.isfinite(W)] = 0.0
    nb = np.zeros((len(P), n), bool)
    nb[np.arange(len(P)), P] = True                    # no term to itself
    for r, p in enumerate(P):                          # nor to a neighbour (the edge term has it)
        nb[r, J[I == p]] = True
        nb[r, I[J == p]] = True
    W[nb] = 0.0
    we = 1.0 / np.maximum(lens, 1e-9) ** 2
    # the sparse model alone lets nodes with the same hops to every pivot fall together (most
    # nodes of a small-world graph), so each round adds SAMPLES random partners per node too, at
    # a distance halfway between the pivots' bounds and weighted to stand for all the others
    rng = np.random.default_rng(seed)
    s = min(SAMPLES, n - 1)
    for _ in range(int(rounds)):
        a = np.repeat(np.arange(n), s)
        b = rng.integers(0, n - 1, n * s)
        b += b >= a
        d = np.zeros(len(a))
        for lo in range(0, len(a), 1 << 16):                  # pivots x chunk at a time
            Da, Db = D[:, a[lo:lo + (1 << 16)]], D[:, b[lo:lo + (1 << 16)]]
            d[lo:lo + (1 << 16)] = ((Da + Db).min(0) + np.abs(Da - Db).max(0)) / 2
        d = np.maximum(d, lens.min() if len(lens) else 1.0)
        X = _step(X, np.concatenate([I, a]), np.concatenate([J, b]), np.concatenate([lens, d]),
                  np.concatenate([we, (n / s) / d ** 2]), P, D, W)
    return X


def _step(X, I, J, L, w, P, D, W, iters=12):
    """One majorization step of the sum over pairs (I, J) of w (|xi - xj| - L)^2 plus, as a
    dense pivots x n block, W (|xp - xi| - D)^2; Jacobi-preconditioned conjugate gradients."""
    n = len(X)
    Wn, Wp = W.sum(0), W.sum(1)
    deg = np.bincount(I, w, n) + np.bincount(J, w, n) + Wn
    deg[P] += Wp
    eps = 1e-4 * float(deg.mean())

    def lap(Y):
        out = (deg + eps)[:, None] * Y
        for c in (0, 1):
            out[:, c] -= np.bincount(I, w * Y[J, c], n) + np.bincount(J, w * Y[I, c], n)
        out -= W.T @ Y[P]
        np.add.at(out, P, -(W @ Y))
        return out
    diff = X[I] - X[J]
    push = (w * L / np.maximum(np.hypot(*diff.T), 1e-9))[:, None] * diff
    b = np.stack([np.bincount(I, push[:, c], n) - np.bincount(J, push[:, c], n) for c in (0, 1)], 1) + eps * X
    dp = X[None, :, :] - X[P][:, None, :]                                  # node minus pivot
    f = W * D / np.maximum(np.hypot(dp[..., 0], dp[..., 1]), 1e-9)
    b += np.einsum("rn,rnc->nc", f, dp)
    np.add.at(b, P, -np.einsum("rn,rnc->rc", f, dp))
    Y = X.copy()
    R = b - lap(Y)
    Z = R / (deg + eps)[:, None]
    Pd = Z.copy()
    rz = (R * Z).sum(0)
    for _ in range(iters):
        AP = lap(Pd)
        alpha = rz / np.maximum((Pd * AP).sum(0), 1e-300)
        Y += alpha * Pd
        R -= alpha * AP
        Z = R / (deg + eps)[:, None]
        new = (R * Z).sum(0)
        Pd = Z + (new / np.maximum(rz, 1e-300)) * Pd
        rz = new
    return Y
