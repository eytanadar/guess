"""RolX: soft, explainable structural roles, in numpy.

Ported in spirit from SNAP's snap-adv/rolx.cpp (BSD-3, Copyright (c) 2007-2019
Jure Leskovec), after
- ReFeX: Henderson, Gallagher, Li, Akoglu, Eliassi-Rad, Tong and Faloutsos,
  "It's who you know: graph mining using recursive structural features", KDD 2011;
- RolX: Henderson, Gallagher, Eliassi-Rad, Tong, Basu, Akoglu, Koutra,
  Faloutsos and Li, "RolX: structural role extraction & mining in large
  graphs", KDD 2012.

Every node gets ReFeX features: local ones (degree, in/out degree when
directed, weighted degree), egonet ones (edges inside its ego network, edges
leaving it) and, recursively, the sum and mean of its neighbors' features.
After each round the features are log-binned (bottom half of the nodes bin 0,
half of the rest bin 1, ...) and a new feature is dropped when its bins are
within the round's tolerance of an earlier feature's (SNAP's pruning). The
node x feature matrix (raw counts, as SNAP) is then factored by non-negative
matrix factorization (KL multiplicative updates, as SNAP) into node x role
memberships and role x feature loadings; the number of roles minimizes a
description length (bits to store the factors + reconstruction error).
"""
import numpy as np

from .model import DOUBLE, INT, GuessError

MAX_ROLES = 8
NMF_ITERS = 300


def _features(graph, iterations):
    """(names, n x f raw ReFeX features, clustering coefficient per node)."""
    from .moreclusters import _weight
    nodes = graph._nodes_list()
    n = len(nodes)
    idx = {x: i for i, x in enumerate(nodes)}
    directed = False
    indeg, outdeg, wdeg = np.zeros(n), np.zeros(n), np.zeros(n)
    nbrs = [set() for _ in range(n)]
    for e in graph._edges_list():
        a, b = idx[e._n1], idx[e._n2]
        if a == b:
            continue
        w = _weight(e)
        wdeg[a] += w
        wdeg[b] += w
        if e._directed:
            directed = True
            outdeg[a] += 1
            indeg[b] += 1
        nbrs[a].add(b)
        nbrs[b].add(a)
    deg = np.array([len(s) for s in nbrs], float)
    # edges among each node's neighbors (triangles through it)
    tri = np.array([sum(len(nbrs[v] & s) for v in s) / 2 for s in nbrs], float)
    inside = deg + tri
    leaving = np.array([sum(deg[v] for v in s) for s in nbrs]) + deg - 2 * inside
    names = ["degree"] + (["in-degree", "out-degree"] if directed else []) + \
        ["weighted degree", "ego-network edges", "edges leaving the ego network"]
    cols = [deg] + ([indeg, outdeg] if directed else []) + [wdeg, inside, leaving]
    X = np.stack(cols, 1)
    keep = _prune(_bins(X), 0, 0)           # drop duplicates (weighted degree when unweighted)
    X, names = X[:, keep], [names[i] for i in keep]

    src = np.array([a for a, s in enumerate(nbrs) for _ in s], np.intp)
    dst = np.array([b for s in nbrs for b in s], np.intp)
    last, last_names = X, names
    for it in range(int(iterations)):
        S = np.zeros_like(last)
        if len(src):
            np.add.at(S, src, last[dst])
        M = S / np.where(deg > 0, deg, 1)[:, None]
        new = np.stack([c for j in range(last.shape[1]) for c in (S[:, j], M[:, j])], 1)
        new_names = [f"neighbors' {how} {nm if it == 0 else '(' + nm + ')'}" for nm in last_names for how in ("total", "mean")]
        allX = np.hstack([X, new])
        keep = [j - X.shape[1] for j in _prune(_bins(allX), it, X.shape[1])]
        if not keep:
            break
        last, last_names = new[:, keep], [new_names[j] for j in keep]
        X, names = np.hstack([X, last]), names + last_names
    clust = np.where(deg > 1, tri / np.where(deg > 1, deg * (deg - 1) / 2, 1), 0.0)
    return names, X, clust


def _bins(X):
    """Vertical log binning (ReFeX): the lowest half of the nodes get 0, half the
    rest 1, ...; equal values share a bin (SNAP splits ties arbitrarily)."""
    n = len(X)
    B = np.zeros(X.shape)
    for j in range(X.shape[1]):
        below = np.searchsorted(np.sort(X[:, j]), X[:, j], "left") / n   # fraction strictly lower
        B[:, j] = np.floor(-np.log2(1 - below + 1e-12) + 1e-9)
    return B


def _prune(B, tolerance, first_new):
    """Indices of features >= first_new kept: features whose bins all differ by
    <= tolerance are linked, and each connected group keeps its first member."""
    f = B.shape[1]
    parent = list(range(f))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(f):
        for j in range(i + 1, f):
            if np.abs(B[:, i] - B[:, j]).max(initial=0) <= tolerance:
                ri, rj = root(i), root(j)
                parent[max(ri, rj)] = min(ri, rj)
    return [j for j in range(first_new, f) if root(j) == j]


def _nmf(V, r, rng, iters=NMF_ITERS):
    """KL non-negative factorization V ~ W H (Lee & Seung updates, as SNAP)."""
    n, f = V.shape
    W, H = rng.random((n, r)) + 0.1, rng.random((r, f)) + 0.1
    for _ in range(iters):
        W *= (V / (W @ H + 1e-12)) @ H.T / (H.sum(1) + 1e-12)
        H *= W.T @ (V / (W @ H + 1e-12)) / (W.sum(0)[:, None] + 1e-12)
    return W, H


def _description_length(V, W, H):
    """Bits for the factors (each value quantized to b bits, the best b in
    1..8) + KL reconstruction error in bits, as RolX's MDL criterion.
    shortcut: uniform quantization instead of the paper's Lloyd-Max; fine for picking r."""
    best = np.inf
    for b in range(1, 9):
        q = lambda M: np.round(M / (M.max() or 1) * (2 ** b - 1)) / (2 ** b - 1) * (M.max() or 1)
        R = q(W) @ q(H) + 1e-12
        err = np.where(V > 0, V * np.log(np.where(V > 0, V, 1) / R), 0) - V + R
        best = min(best, b * W.shape[1] * sum(V.shape) + err.sum() / np.log(2))
    return best


def _describe(X, names, clust, main, k):
    """Per role: (label, explanation), comparing its members' mean of each feature
    with the graph's mean; simpler features (fewer rounds of recursion) first."""
    allX = np.hstack([X, clust[:, None]])
    alln = names + ["clustering"]
    depth = [nm.count("neighbours'") for nm in alln]
    avg = allX.mean(0)
    out = []
    for r in range(k):
        ratio = (allX[main == r].mean(0) + 1e-9) / (avg + 1e-9) if (main == r).any() else np.ones(len(alln))
        order = sorted(range(len(alln)), key=lambda j: (depth[j], -abs(np.log(ratio[j]))))
        # readable first: own counts and one level of neighbors; deeper ones only if nothing simpler stands out
        plain = [j for j in order if depth[j] <= 1]
        high = [alln[j] for j in plain if ratio[j] >= 1.5][:3] or [alln[j] for j in order if ratio[j] >= 1.5][:2]
        low = [alln[j] for j in plain if ratio[j] <= 1 / 1.5][:3] or [alln[j] for j in order if ratio[j] <= 1 / 1.5][:2]
        d, c = ratio[0], ratio[-1]
        lv = ratio[alln.index("edges leaving the ego network")] if "edges leaving the ego network" in alln else 1
        # rough tags only where the numbers are unambiguous; otherwise the features speak
        label = ("hub" if d >= 2.5 and c <= 1 else
                 "clique member" if c >= 1.5 and d >= 0.8 else
                 "peripheral" if d <= 0.6 else
                 "bridge" if lv >= 1.5 and c <= 0.67 else "")
        parts = ([f"high {', '.join(high)}"] if high else []) + ([f"low {', '.join(low)}"] if low else [])
        out.append((label, "; ".join(parts) or "close to average"))
    return out


class Roles:
    """RolX roles: .groups (node sets, largest first), .memberships (node -> list of
    per-role shares summing to 1), .explain (one line per role), .features."""

    def __init__(self, groups, labels, explain, memberships, features, field):
        self.groups, self.labels, self.explain = groups, labels, explain
        self.memberships, self.features, self.field = memberships, features, field
        self.sizes = [len(g) for g in groups]

    def __len__(self):
        return len(self.groups)

    def __getitem__(self, i):
        return self.groups[i]

    def __iter__(self):
        return iter(self.groups)

    def _head(self):
        k = len(self.groups)
        return (f"RolX: {k} roles from {len(self.features)} features; main role in {self.field}, "
                f"memberships in {self.field}0 ... {self.field}{k - 1}")

    def __guess_segment__(self):
        from .outformats import _cell, _table
        rows = [[_cell((str(i), list(g))), str(len(g)), self.labels[i], self.explain[i]]
                for i, g in enumerate(self.groups)]
        return {"g": [self._head() + "\n", _table(["role", "size", "label", "features (vs average)"], rows)]}

    def __repr__(self):
        lines = [self._head()] + [f"{i:>4} {len(g):>6}  {self.labels[i] or '-':<14} {self.explain[i]}"
                                  for i, g in enumerate(self.groups)]
        return "\n".join(lines)


def rolx(graph, count=None, iterations=3, seed=0):
    """(nodes, memberships n x r summing to 1 per row, feature names, X, clustering)."""
    nodes = graph._nodes_list()
    if len(nodes) < 3:
        raise GuessError("rolxRoles needs at least three nodes")
    names, X, clust = _features(graph, iterations)
    V = X                   # raw counts, as SNAP: KL error is then a Poisson likelihood in bits
    if count is None:
        tries = [(r, *_nmf(V, r, np.random.default_rng(seed)))
                 for r in range(2, min(MAX_ROLES, len(nodes) - 1, V.shape[1] + 1) + 1)]
        r, W, H = min(tries, key=lambda t: _description_length(V, t[1], t[2]))
    else:
        r = int(count)
        if not 2 <= r <= len(nodes):
            raise GuessError("rolxRoles needs 2 <= count <= the number of nodes")
        W, H = _nmf(V, r, np.random.default_rng(seed))
    # roles' scale lives in H; move it into W so rows compare, then normalize
    W = W * H.sum(1)
    tot = W.sum(1, keepdims=True)
    memb = np.where(tot > 0, W / np.where(tot > 0, tot, 1), 1.0 / r)
    return nodes, memb, names, X, clust


def install(session):
    def rolxRoles(count=None, iterations=3, seed=0, name="rolx"):
        """Finds structural roles that explain themselves (RolX, Henderson et al.
        2012, as in SNAP): every node is described by ReFeX features (degree,
        edges inside and leaving its ego network, and the totals and means of its
        neighbors' features, recursively, dropping near-duplicates), and those
        are split by non-negative matrix factorization into roles. Each node
        belongs to every role in some share: its main role is in a field (0 =
        the largest role) and its shares in <name>0, <name>1, ... (0..1, summing
        to 1), so pieChart([rolx0, rolx1, rolx2]) draws them. Each role is
        explained by the features where its members are well above or below the
        graph's average, with a tag (hub, clique member, peripheral, bridge) when
        clear. Returns the roles, largest first (.explain, .memberships,
        .features); colorize(rolx). Unlike roleClusters (GraphWave, hard
        clusters), roles are soft and described. Direction counts only for
        in/out degree.

        Arguments:
            count       how many roles (default: picked from 2 to 8 by minimum
                        description length)
            iterations  how many rounds of recursive neighbor features (default 3)
            seed        random seed for the factorization
            name        the node field for the main role, and the prefix of the
                        share fields (default rolx)"""
        from .model import GSet
        gr = session.graph
        nodes, memb, names, X, clust = rolx(gr, count, iterations, seed)
        k = memb.shape[1]
        order = np.argsort(-np.bincount(memb.argmax(1), minlength=k), kind="stable")   # largest role first
        memb = memb[:, order]
        described = _describe(X, names, clust, memb.argmax(1), k)
        fname = str(getattr(name, "name", name))
        f = gr.addNodeField(fname, INT, -1)
        f.categorical = True
        shares = [gr.addNodeField(f"{fname}{r}", DOUBLE, 0.0) for r in range(k)]
        groups = []
        for r in range(k):
            members = sorted((nodes[i] for i in np.flatnonzero(memb.argmax(1) == r)), key=lambda x: x._id)
            groups.append(GSet(members, f"role {r}"))
        for i, x in enumerate(nodes):
            f.set(x, int(memb[i].argmax()))
            for r in range(k):
                shares[r].set(x, round(float(memb[i, r]), 4))
        res = Roles(groups, [d[0] for d in described], [d[1] for d in described],
                    {x: [float(v) for v in memb[i]] for i, x in enumerate(nodes)}, names, fname)
        return res

    session.register_command("rolxRoles", rolxRoles)
