"""Node overlap removal in the manner of PRISM (Gansner and Hu 2010), in numpy.

Graphviz's PRISM needs the GTS library, which the WebAssembly Graphviz GUESS runs is built
without, so its overlap="prism" quietly falls back to a slow all-pairs Voronoi pass. This is
GUESS's own: each round takes a proximity graph (each node's nearest neighbours plus the
graph's edges, where PRISM uses a Delaunay triangulation), stretches every pair whose boxes
overlap by the least factor that parts them (at most 1.5, so the drawing keeps its shape),
and solves the stress of those lengths (pairs that don't overlap keep theirs) by conjugate
gradients. Once the proximity pairs are clear, the remaining overlapping pairs, found by a
sweep, join the graph until none are left."""

import numpy as np

STRETCH = 1.5        # PRISM's cap on how far one round stretches a pair
NEIGHBOURS = 6
ROUNDS = 200


def overlapping(C, half):
    """(i, j), i < j, whose boxes (centre C, half sides `half`) overlap."""
    from .layoutquality import _interval_pairs
    lo, hi = C[:, 0] - half[:, 0], C[:, 0] + half[:, 0]
    I, J = [], []
    for a, b in _interval_pairs(lo, hi, lo, hi):
        keep = a < b
        a, b = a[keep], b[keep]
        dy = np.abs(C[a, 1] - C[b, 1]) < half[a, 1] + half[b, 1]
        dx = np.abs(C[a, 0] - C[b, 0]) < half[a, 0] + half[b, 0]
        I.append(a[dx & dy])
        J.append(b[dx & dy])
    if not I:
        return np.zeros(0, np.intp), np.zeros(0, np.intp)
    I, J = np.concatenate(I), np.concatenate(J)
    key = np.unique(I.astype(np.int64) * len(C) + J)
    return (key // len(C)).astype(np.intp), (key % len(C)).astype(np.intp)


def nearest(C, k=NEIGHBOURS):
    """(i, j) pairs, i < j: each node with its k nearest others, from a grid of cells."""
    n = len(C)
    if n < 2:
        return np.zeros(0, np.intp), np.zeros(0, np.intp)
    span = np.maximum(np.ptp(C, 0), 1e-9)
    # cells sized so a 3 x 3 block holds about 2k nodes on average; a node in a sparse spot gets
    # fewer neighbours, which is fine: it is far from everything
    h = max(float(np.sqrt(2 * k * span[0] * span[1] / (9 * n))), 1e-9)
    cell = np.floor((C - C.min(0)) / h).astype(np.int64)
    W = int(cell[:, 1].max()) + 3
    key = (cell[:, 0] + 1) * W + cell[:, 1] + 1
    o = np.argsort(key, kind="stable")
    ks = key[o]
    I, J = [], []
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            t_ = key + dx * W + dy
            lo, hi = np.searchsorted(ks, t_, "left"), np.searchsorted(ks, t_, "right")
            cnt = hi - lo
            a = np.repeat(np.arange(n), cnt)
            b = o[np.arange(cnt.sum()) - np.repeat(np.cumsum(cnt) - cnt, cnt) + np.repeat(lo, cnt)]
            keep = a != b
            I.append(a[keep])
            J.append(b[keep])
    I, J = np.concatenate(I), np.concatenate(J)
    d = np.hypot(*(C[I] - C[J]).T)
    o = np.lexsort((d, I))
    I, J = I[o], J[o]
    first = np.searchsorted(I, np.arange(n))
    rank = np.arange(len(I)) - first[I]
    I, J = I[rank < k], J[rank < k]
    a, b = np.minimum(I, J), np.maximum(I, J)
    key = np.unique(a.astype(np.int64) * n + b)
    return (key // n).astype(np.intp), (key % n).astype(np.intp)


def stress_step(C, I, J, D, iters=25, w=None):
    """One majorization step of sum w (|xi - xj| - D)^2 (default w = 1/D^2) by conjugate
    gradients on the weighted Laplacian (a faint pull to where each node is keeps it well posed)."""
    n = len(C)
    if w is None:
        w = 1.0 / np.maximum(D, 1e-9) ** 2
    diff = C[I] - C[J]
    dist = np.maximum(np.hypot(*diff.T), 1e-9)
    push = (w * D / dist)[:, None] * diff           # w d (xi - xj) / |xi - xj|
    deg = np.bincount(I, w, n) + np.bincount(J, w, n)
    eps = 1e-4 * (deg.mean() if n else 1.0)
    b = np.stack([np.bincount(I, push[:, k], n) - np.bincount(J, push[:, k], n) for k in (0, 1)], 1) + eps * C

    def L(X):
        return (deg + eps)[:, None] * X - np.stack([np.bincount(I, w * X[J, k], n) + np.bincount(J, w * X[I, k], n)
                                                     for k in (0, 1)], 1)
    X = C.copy()
    R = b - L(X)
    Z = R / (deg + eps)[:, None]                    # Jacobi-preconditioned
    Pd = Z.copy()
    rz = (R * Z).sum(0)
    for _ in range(iters):
        AP = L(Pd)
        alpha = rz / np.maximum((Pd * AP).sum(0), 1e-300)
        X += alpha * Pd
        R -= alpha * AP
        Z = R / (deg + eps)[:, None]
        new = (R * Z).sum(0)
        if new.max() < 1e-12 * max(1.0, float(rz.max())):
            break
        Pd = Z + (new / np.maximum(rz, 1e-300)) * Pd
        rz = new
    return X


def remove_overlaps(C, half, edges=None, rounds=ROUNDS):
    """Centres moved so no two boxes (half sides `half`, margin included) overlap, keeping the
    drawing's shape. `edges`: (m, 2) graph pairs kept in the proximity graph."""
    C = np.asarray(C, float).copy()
    n = len(C)
    if n < 2:
        return C
    jitter = np.random.default_rng(0)
    same = overlapping(C, np.full_like(half, 1e-9))[0]
    if len(same):                                      # coincident centres: nudge them apart
        C[same] += jitter.normal(0, 1e-3 * (half.mean() or 1.0), (len(same), 2))
    E = np.asarray(edges, np.intp).reshape(-1, 2) if edges is not None else np.zeros((0, 2), np.intp)
    phase_two = False
    for r in range(rounds):
        if r % 4 == 0:                                 # neighbours change slowly: rebuild every few rounds
            a, b = nearest(C)
        I = np.concatenate([a, np.minimum(E[:, 0], E[:, 1])])
        J = np.concatenate([b, np.maximum(E[:, 0], E[:, 1])])
        if phase_two:
            oa, ob = overlapping(C, half)
            if not len(oa):
                break
            I, J = np.concatenate([I, oa]), np.concatenate([J, ob])
        keep = I != J
        I, J = I[keep], J[keep]
        key = np.unique(I.astype(np.int64) * n + J)
        I, J = (key // n).astype(np.intp), (key % n).astype(np.intp)
        dx, dy = np.abs(C[I, 0] - C[J, 0]), np.abs(C[I, 1] - C[J, 1])
        # aim 2% past touching: solved exactly to the line, pairs end a hair inside each other
        wx, wy = 1.02 * (half[I, 0] + half[J, 0]), 1.02 * (half[I, 1] + half[J, 1])
        with np.errstate(divide="ignore"):
            t = np.minimum(np.where(dx > 0, wx / dx, np.inf), np.where(dy > 0, wy / dy, np.inf))
        t = np.maximum(t, 1.0)
        if not phase_two and not (t > 1.02 + 1e-9).any():      # no proximity pair really overlaps
            phase_two = True
            continue
        dist = np.maximum(np.hypot(dx, dy), 1e-9)
        # at most STRETCH times longer a round, but pairs nearly on top of each other would take
        # many rounds at that rate, so every pair goes at least a quarter of the way to clear
        D = np.minimum(t * dist, np.maximum(STRETCH * dist, 0.25 * np.minimum(t * dist, np.hypot(wx, wy))))
        C = stress_step(C, I, J, D)
    return C
