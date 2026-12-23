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


def _crossings(P, a, b):
    """Index pairs (i, j) of edges that cross (edges sharing a node excluded)."""
    m = len(a)
    if m < 2:
        return np.zeros(0, np.intp), np.zeros(0, np.intp)
    I, J = np.triu_indices(m, 1)
    keep = (a[I] != a[J]) & (a[I] != b[J]) & (b[I] != a[J]) & (b[I] != b[J])
    I, J = I[keep], J[keep]
    p, q, r, s = P[a[I]], P[b[I]], P[a[J]], P[b[J]]

    def orient(u, v, w):
        return np.sign((v[:, 0] - u[:, 0]) * (w[:, 1] - u[:, 1]) - (v[:, 1] - u[:, 1]) * (w[:, 0] - u[:, 0]))
    hit = (orient(p, q, r) * orient(p, q, s) < 0) & (orient(r, s, p) * orient(r, s, q) < 0)
    return I[hit], J[hit]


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
    adj = [[] for _ in range(n)]
    for x, y in pairs:
        adj[x].append(y)
        adj[y].append(x)
    hubs = [(v, np.array(nb)) for v, nb in enumerate(adj) if len(nb) >= 2]
    l = float(length)
    ks, kr = 1.0, 0.5 * l ** 3          # two nodes on one edge settle a little past l
    kcos, ksin = cosine * l / 2, sine * l / 2
    temp0 = l / 2
    ci = cj = np.zeros(0, np.intp)
    for it in range(iterations):
        F = kr * np.asarray(_repulsion(C, 3))                  # (p_i - p_j)/d^3: unit direction / d^2
        d = C[b] - C[a]
        ln = np.hypot(d[:, 0], d[:, 1])
        ln[ln == 0] = 1e-9
        F += _accumulate(n, a, b, d / ln[:, None] * (ks * (ln - l))[:, None])
        if kcos and len(E) > 1:
            if it % (1 if len(E) <= 300 else CROSS_EVERY) == 0:
                ci, cj = _crossings(C, a, b)
            if len(ci):
                u, w = _unit(C[b[ci]] - C[a[ci]]), _unit(C[b[cj]] - C[a[cj]])
                cos = (u * w).sum(1)[:, None]
                f1, f2 = kcos * cos * w, kcos * cos * u   # acute: a toward d, b toward c (and vice versa)
                F += _accumulate(n, a[ci], b[ci], f1) + _accumulate(n, a[cj], b[cj], f2)
        if ksin:
            for v, nb in hubs:
                rel = C[nb] - C[v]
                ang = np.arctan2(rel[:, 1], rel[:, 0])
                o = np.argsort(ang)
                nb, ang = nb[o], ang[o]
                gap = (np.roll(ang, -1) - ang) % (2 * math.pi)   # from each edge to the next, counter-clockwise
                mag = ksin * np.sin((2 * math.pi / len(nb) - gap) / 2)
                nxt = np.roll(nb, -1)
                ang2 = np.roll(ang, -1)
                # the first of the pair turns clockwise, the next counter-clockwise (apart when the gap is small)
                np.add.at(F, nb, mag[:, None] * np.stack([np.sin(ang), -np.cos(ang)], 1))
                np.add.at(F, nxt, mag[:, None] * np.stack([-np.sin(ang2), np.cos(ang2)], 1))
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
