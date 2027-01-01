"""BIGANGLE (Huang, Eades, Hong and Lin, "Improving multiple aesthetics produces
better graph drawings", JVLC 24, 2013): a spring embedder (Hooke springs, inverse
square repulsion) with two extra forces.

- cosine force: for two crossing edges (a,b) and (c,d) at angle t, a and b are
  pushed along (c,d), and c and d along (a,b), with magnitude k_cos * cos(t), so
  crossings open toward 90 degrees.
- sine force: for neighboring edges (a,b), (a,c) at a node of degree k, b and c
  are pushed around a with magnitude k_sin * sin((360/k - t) / 2), so each node's
  edges spread evenly.

The paper gives no constants; ours are scaled by the natural edge length."""
import math

import numpy as np

from .layouts import _accumulate, _jitter_coincident, _Layouts, _repulsion

CROSS_EVERY = 5   # recompute crossings every few steps on bigger graphs
CROSS_SAMPLE = 2_000_000   # most edge pairs tested at once; past it a random sample, its forces scaled up


def _crossings(P, a, b, rng=None, limit=CROSS_SAMPLE):
    """(i, j, scale): index pairs of edges that cross (edges sharing a node excluded). A sweep
    along x proposes the pairs whose x ranges overlap; with more than `limit` of them (a tangled
    start: nearly every pair), a random `limit` are tested and scale says how many each stands for."""
    m = len(a)
    if m < 2:
        return np.zeros(0, np.intp), np.zeros(0, np.intp), 1.0
    x0, x1 = np.minimum(P[a, 0], P[b, 0]), np.maximum(P[a, 0], P[b, 0])
    y0, y1 = np.minimum(P[a, 1], P[b, 1]), np.maximum(P[a, 1], P[b, 1])
    o = np.argsort(x0, kind="stable")
    hi = np.searchsorted(x0[o], x1[o], "right")         # sorted edges k > r with x0 <= this x1 overlap in x
    cnt = np.maximum(hi - np.arange(m) - 1, 0)
    ends = np.cumsum(cnt)
    total, scale = int(ends[-1]), 1.0
    if total > limit:
        idx = (rng or np.random.default_rng(0)).integers(0, total, limit)
        scale = total / limit
    else:
        idx = np.arange(total)
    r = np.searchsorted(ends, idx, "right")            # the r-th sorted edge with its (idx - start)-th partner
    k = idx - (ends[r] - cnt[r]) + r + 1
    I, J = o[r], o[k]
    keep = (y0[I] <= y1[J]) & (y0[J] <= y1[I])
    keep &= (a[I] != a[J]) & (a[I] != b[J]) & (b[I] != a[J]) & (b[I] != b[J])
    I, J = I[keep], J[keep]
    p, q, r_, s = P[a[I]], P[b[I]], P[a[J]], P[b[J]]

    def orient(u, v, w):
        return np.sign((v[:, 0] - u[:, 0]) * (w[:, 1] - u[:, 1]) - (v[:, 1] - u[:, 1]) * (w[:, 0] - u[:, 0]))
    hit = (orient(p, q, r_) * orient(p, q, s) < 0) & (orient(r_, s, p) * orient(r_, s, q) < 0)
    return I[hit], J[hit], scale


def _unit(v):
    ln = np.hypot(v[:, 0], v[:, 1])
    ln[ln == 0] = 1e-9
    return v / ln[:, None]


def bigangle_gen(snap, rng, length, iterations, cosine, sine):
    n = snap.n
    if n == 0:
        return
    mov = ~snap.fixed
    half = snap.size / 2
    C = _jitter_coincident(snap.pos + half, rng, 1.0, mov)
    keep = snap.src != snap.dst
    pairs = {(min(x, y), max(x, y)) for x, y in zip(snap.src[keep].tolist(), snap.dst[keep].tolist())}
    E = np.array(sorted(pairs), np.intp).reshape(-1, 2)
    a, b = E[:, 0], E[:, 1]
    # each node's neighbors (both ends of every edge), for nodes with two or more
    hub = np.concatenate([a, b])
    nbr = np.concatenate([b, a])
    deg = np.bincount(hub, minlength=n)
    fan = deg[hub] >= 2
    hub, nbr = hub[fan], nbr[fan]
    l = float(length)
    ks, kr = 1.0, 0.5 * l ** 3          # two nodes on one edge settle a little past l
    kcos, ksin = cosine * l / 2, sine * l / 2
    temp0 = l / 2
    ci = cj = np.zeros(0, np.intp)
    cscale = 1.0
    for it in range(iterations):
        F = kr * np.asarray(_repulsion(C, 3))                  # (p_i - p_j)/d^3: unit direction / d^2
        d = C[b] - C[a]
        ln = np.hypot(d[:, 0], d[:, 1])
        ln[ln == 0] = 1e-9
        F += _accumulate(n, a, b, d / ln[:, None] * (ks * (ln - l))[:, None])
        if kcos and len(E) > 1:
            if it % (1 if len(E) <= 300 else CROSS_EVERY) == 0:
                ci, cj, cscale = _crossings(C, a, b, rng)
            if len(ci):
                u, w = _unit(C[b[ci]] - C[a[ci]]), _unit(C[b[cj]] - C[a[cj]])
                cos = (u * w).sum(1)[:, None]
                f1, f2 = kcos * cscale * cos * w, kcos * cscale * cos * u   # acute: a toward d, b toward c (and vice versa)
                F += _accumulate(n, a[ci], b[ci], f1) + _accumulate(n, a[cj], b[cj], f2)
        if ksin and len(hub):
            rel = C[nbr] - C[hub]
            ang = np.arctan2(rel[:, 1], rel[:, 0])
            o = np.lexsort((ang, hub))                     # each node's edges, counter-clockwise
            h, nb, ang = hub[o], nbr[o], ang[o]
            start = np.r_[0, np.flatnonzero(np.diff(h)) + 1]
            last = np.r_[start[1:], len(h)] - 1
            nx = np.arange(len(h)) + 1                     # the next edge round the node (the last wraps to the first)
            nx[last] = start
            gap = (ang[nx] - ang) % (2 * math.pi)
            mag = ksin * np.sin((2 * math.pi / deg[h] - gap) / 2)
            ang2 = ang[nx]
            # the first of the pair turns clockwise, the next counter-clockwise (apart when the gap is small)
            F[:, 0] += np.bincount(nb, mag * np.sin(ang), n) - np.bincount(nb[nx], mag * np.sin(ang2), n)
            F[:, 1] += np.bincount(nb, -mag * np.cos(ang), n) + np.bincount(nb[nx], mag * np.cos(ang2), n)
        temp = temp0 * (1 - it / iterations) + 0.5
        dl = np.hypot(F[:, 0], F[:, 1])
        big = dl > temp
        F[big] *= (temp / dl[big])[:, None]
        F[~mov] = 0
        C = C + F
        yield C - half


def install(session):
    lay = getattr(session, "_layouts", None) or _Layouts(session)

    def bigAngleLayout(length=80, iterations=300, cosine=1.0, sine=1.0, seed=0):
        """Runs BIGANGLE (Huang, Eades, Hong and Lin, 2013) from the current
        positions: a spring layout with two more forces, one that opens edge
        crossings toward right angles and one that spreads each node's edges
        evenly around it. In the authors' study it gave fewer crossings, wider
        crossing angles and more even edges than the plain spring layout, and
        people read its drawings faster and more accurately. It suits small
        graphs (the paper drew 10-50 nodes); crossings are checked between
        every pair of edges.

        Arguments:
            length      natural edge length (above 0)
            iterations  how many steps to run (1 or more)
            cosine      strength of the force that opens crossings toward
                        right angles (0 turns it off)
            sine        strength of the force that spreads each node's edges
                        evenly around it (0 turns it off; both 0 is the plain
                        spring layout)
            seed        random seed for nudging apart nodes that sit on the
                        same spot"""
        if length <= 0 or iterations < 1:
            raise ValueError("bigAngleLayout needs length > 0 and iterations >= 1")
        s = lay.snap()
        lay.run(s, bigangle_gen(s, np.random.default_rng(seed), length, int(iterations), float(cosine), float(sine)))

    session.register_command("bigAngleLayout", bigAngleLayout)
