"""Generalized blockmodeling (Doreian, Batagelj & Ferligoj, "Generalized
Blockmodeling", Cambridge University Press 2005; Batagelj, "Notes on
blockmodeling", Social Networks 19, 1997), written from the published method.

Nodes are split into clusters so that every block (the ties from one cluster
to another) is as close as possible to an allowed ideal block type. The
criterion is the total inconsistency: the sum over blocks of the deviation of
the block from its best allowed ideal type (the book's binary deviations,
Table 7.1 / Batagelj 1997). It is minimized by the relocation algorithm (move
a node to another cluster, or swap two nodes, keep improvements) from random
starting partitions, keeping the best.
"""
import numpy as np

from .model import INT, GuessError

MAX_NODES = 1500
TYPES = {
    "nul": "null", "com": "complete", "reg": "regular", "rre": "row-regular",
    "cre": "column-regular", "rdo": "row-dominant", "cdo": "column-dominant",
    "den": "density", "dnc": "don't care",
}
PRESETS = {"structural": ["nul", "com"], "regular": ["nul", "reg"]}
SWAP_ALL = 120
PATIENCE = 3
MAX_SWEEPS = 100          # cap per descent
KICKS = 5                 # perturb-and-descend rounds per restart (iterated local search)
             # sweeps without improvement before a restart ends            # up to this many nodes every swap is tried; above, a random sample


def parse_model(model, count):
    """(count, allowed[T, k, k] bool, preset?) from a preset name or a k x k list of type lists."""
    if isinstance(model, str):
        key = model.lower()
        if key not in PRESETS and key not in TYPES:
            raise GuessError(f'blockmodel model should be "structural", "regular", a block type '
                             f'({", ".join(TYPES)}) or a count x count list of block types; got {model!r}')
        k = int(count)
        cells = [[PRESETS.get(key, [key])] * k for _ in range(k)]
    else:
        try:
            cells = [list(r) for r in model]
        except TypeError:
            raise GuessError("blockmodel model should be a list of rows, e.g. [['com','nul'],['nul','com']]")
        k = len(cells)
        if k == 0 or any(len(r) != k for r in cells):
            raise GuessError(f"blockmodel model should be square (count x count): it has {k} rows "
                             f"of lengths {[len(r) for r in cells]}")
        if count is not None and int(count) != k:
            raise GuessError(f"blockmodel count={count} doesn't match the {k} x {k} model")
        cells = [[[c] if isinstance(c, str) else list(c) for c in r] for r in cells]
    if k < 1:
        raise GuessError("blockmodel needs count >= 1")
    allowed = np.zeros((len(TYPES), k, k), bool)
    names = list(TYPES)
    for i, r in enumerate(cells):
        for j, ts in enumerate(r):
            if not ts:
                raise GuessError(f"block ({i}, {j}) of the model allows no block type")
            for t in ts:
                t = str(t).lower()
                if t not in TYPES:
                    raise GuessError(f"unknown block type {t!r} in block ({i}, {j}); "
                                     f"use one of {', '.join(TYPES)}")
                allowed[names.index(t), i, j] = True
    return k, allowed, isinstance(model, str)


class _State:
    """A partition with the counts that every block's error is computed from:
    R[u, c] = ties from u into cluster c, C[u, c] = ties into u from cluster c."""

    def __init__(self, A, labels, k, allowed, density):
        self.A, self.k, self.density = A, k, density
        self.used = [t for t, name in enumerate(TYPES) if allowed[t].any()]
        self.names = list(TYPES)
        self.penalty = np.where(allowed[self.used], 0.0, np.inf)
        self.ntypes = allowed.sum(0)
        self.need_max = any(self.names[t] in ("rdo", "cdo") for t in self.used)
        self.labels = labels.copy()
        self.M = np.eye(k)[labels]
        self.R = A @ self.M
        self.C = A.T @ self.M
        self.eye = np.eye(k)
        self.sizes = np.bincount(labels, minlength=k).astype(float)

    def move(self, v, b):
        a = self.labels[v]
        self.labels[v] = b
        self.M[v, a], self.M[v, b] = 0, 1
        self.sizes[a] -= 1
        self.sizes[b] += 1
        col, row = self.A[:, v], self.A[v, :]
        self.R[:, a] -= col
        self.R[:, b] += col
        self.C[:, a] -= row
        self.C[:, b] += row
        return a

    def errors(self):
        """Per used type, the k x k block deviations (book's Table 7.1, no self-ties)."""
        M, R, C, d = self.M, self.R, self.C, self.eye
        k, n_ = self.k, self.sizes
        nr, nc = n_[:, None], n_[None, :]
        both = M.T @ np.hstack([R, np.sign(R), np.sign(C)])      # one product for the three counts
        st = both[:, :k]
        pr = both[:, k:2 * k]                  # non-null rows of block (r, c)
        pc = both[:, 2 * k:].T                 # non-null columns of block (r, c)
        cells = nr * nc - d * nr               # diagonal blocks have no self-ties
        if self.need_max:
            mr = np.zeros((self.k, self.k))
            mc = np.zeros((self.k, self.k))
            for r in range(self.k):
                m = self.labels == r
                if m.any():
                    mr[r] = R[m].max(0)
                    mc[:, r] = C[m].max(0)
        out = []
        for t in self.used:
            name = self.names[t]
            if name == "nul":
                e = st
            elif name == "com":
                e = cells - st
            elif name == "reg":
                e = (nc - pc) * nr + (nr - pr) * pc    # empty columns, then empty rows of the used columns
            elif name == "rre":
                e = (nr - pr) * nc
            elif name == "cre":
                e = (nc - pc) * nr
            elif name == "rdo":
                e = (nc - d - mr) * nr
            elif name == "cdo":
                e = (nr - d - mc) * nc
            elif name == "den":
                e = np.maximum(0, self.density * cells - st)
            else:                               # dnc
                e = np.zeros((self.k, self.k))
            out.append(e)
        return np.array(out) + self.penalty

    def total(self):
        return float(self.errors().min(0).sum())

    def score(self):
        """(error, guide): guide sums, per block, the geometric mean of the allowed
        types' errors. It breaks ties where the error is flat (e.g. every block
        nul from a random start) by preferring blocks that get closer to some type."""
        E = self.errors()
        L = np.log1p(np.where(np.isinf(E), 0, E))
        return round(float(E.min(0).sum()), 9), float(np.exp(L.sum(0) / self.ntypes).sum())


def _better(x, y):
    return x[0] < y[0] or (x[0] == y[0] and x[1] < y[1] * (1 - 1e-9))


def _descend(s, rng, lo=1, hi=None):
    """Relocate until PATIENCE sweeps bring no improvement; returns (error, guide).
    Moves keep every cluster between lo and hi nodes."""
    n, k = len(s.labels), s.k
    cur = s.score()
    stale = sweeps = 0
    while cur[0] > 0 and stale < PATIENCE and sweeps < MAX_SWEEPS:
        sweeps += 1
        before = cur
        for v in rng.permutation(n):                  # moves; equal ones too, to cross plateaus
            a = s.labels[v]
            if s.sizes[a] <= lo:
                continue
            for b in rng.permutation(k):
                if b == a or (hi is not None and s.sizes[b] >= hi):
                    continue
                s.move(v, b)
                e = s.score()
                if not _better(cur, e):
                    cur, a = e, b
                else:
                    s.move(v, a)
        if _better(cur, before) or cur[0] == 0 or k == 1:
            stale = 0
            continue
        if n <= SWAP_ALL:                             # swaps, once moves are stuck
            pairs = [(u, v) for u in range(n) for v in range(u + 1, n)]
            pairs = [pairs[i] for i in rng.permutation(len(pairs))]
        else:
            # shortcut: samples 2n random pairs on big graphs; try them all if the error stays high
            pairs = zip(rng.integers(n, size=2 * n), rng.integers(n, size=2 * n))
        for u, v in pairs:
            a, b = s.labels[u], s.labels[v]
            if a == b:
                continue
            s.move(u, b)
            s.move(v, a)
            e = s.score()
            if _better(e, cur):
                cur = e
            else:
                s.move(v, b)
                s.move(u, a)
        stale = 0 if _better(cur, before) else stale + 1
    return cur


def fit(A, k, allowed, restarts=10, seed=0, density=0.5, lo=1, hi=None):
    """Best (error, labels, image) over restarts; A is a 0/1 matrix without self-ties.
    Each restart descends from a random partition, then KICKS times moves a few
    random nodes and descends again, keeping the result if it is no worse. Every
    cluster keeps between lo and hi (default n) nodes."""
    n = len(A)
    hi_ = n if hi is None else hi
    rng = np.random.default_rng(seed)
    best = None
    for _ in range(max(1, int(restarts))):
        if lo == 1 and hi is None:
            labels = rng.integers(k, size=n)
            labels[rng.permutation(n)[:k]] = np.arange(k)     # every cluster non-empty
        else:                                             # lo each, the rest at random where there's room
            sizes = np.full(k, lo)
            for _x in range(n - k * lo):
                sizes[rng.choice(np.flatnonzero(sizes < hi_))] += 1
            labels = np.repeat(np.arange(k), sizes)[rng.permutation(n)]
        s = _State(A, labels, k, allowed, density)
        err = _descend(s, rng, lo, hi)
        for _ in range(KICKS if k > 1 else 0):
            if err[0] == 0:
                break
            keep = s.labels.copy()
            for v in rng.choice(n, max(2, n // 20), replace=False):
                b = rng.integers(k)
                if s.sizes[s.labels[v]] > lo and s.sizes[b] < hi_:
                    s.move(v, b)
            e = _descend(s, rng, lo, hi)
            if not _better(err, e):
                err = e
            else:
                s = _State(A, keep, k, allowed, density)
        if best is None or _better(err, best[0]):
            best = (err, s.labels.copy(), s.errors().argmin(0), s.used)
            if err[0] == 0:
                break
    (err, _), labels, pick, used = best
    names = list(TYPES)
    image = [[names[used[pick[i, j]]] for j in range(k)] for i in range(k)]
    return err, labels, image


class Blockmodel:
    """A blockmodel: .error, .image (block type per block), .clusters (node lists), .sizes."""

    def __init__(self, error, image, clusters, directed, field, blocks=None):
        self.error, self.image, self.clusters, self.directed, self.field = error, image, clusters, directed, field
        self.sizes = [len(c) for c in clusters]
        self.blocks = blocks or {}                       # (row, column) -> the edges in that block

    def __guess_segment__(self):
        """Console display: the summary, then the image as a table whose clusters and
        blocks highlight their nodes and edges when pointed at."""
        from .outformats import _cell, _table
        k = len(self.image)
        head, _sep, _rest = repr(self).partition("\n\nimage")
        rows = [[_cell((str(i), self.clusters[i]))] + [_cell((t, self.blocks.get((i, j), [])))
                                                     for j, t in enumerate(r)] + [str(self.sizes[i])]
                for i, r in enumerate(self.image)]
        return {"g": [head + "\n", _table(["from \\ to"] + [str(j) for j in range(k)] + ["size"], rows,
                                            ann="image: block types (rows: from, columns: to)")]}

    def __repr__(self):
        k = len(self.image)
        err = int(self.error) if float(self.error).is_integer() else round(self.error, 2)
        lines = [f"Generalized blockmodel, {k} clusters, "
                 f"{'directed' if self.directed else 'undirected'}: error {err} "
                 f"(ties to add or remove to fit the image exactly)",
                 f"Clusters are in node field {self.field}.", "", "image (rows: from, columns: to)"]
        lines.append("      " + "".join(f"{j:>5}" for j in range(k)) + "   size")
        for i, r in enumerate(self.image):
            lines.append(f"{i:>5} " + "".join(f"{t:>5}" for t in r) + f"{self.sizes[i]:>7}")
        return "\n".join(lines)


def install(session):
    def blockmodel(count=None, model="structural", restarts=10, seed=0, name="block", density=0.5,
                   minSize=1, maxSize=None):
        """Find a generalized blockmodel (Doreian, Batagelj & Ferligoj,
        Generalized Blockmodeling, 2005; Pajek's Operations > Blockmodeling):
        split the nodes into clusters so that the ties between every pair of
        clusters (a block) fit an ideal block type as closely as possible, and
        report the error: how many ties would have to be added or removed for
        a perfect fit. Returns the result (print it, or .error, .image,
        .clusters, .sizes).

        Arguments:
            count     how many clusters (default: 3, or the size of a
                      prespecified model)
            model     "structural": every block is null (no ties) or complete
                      (all ties), i.e. structural equivalence. "regular": null
                      or regular (every node in the row cluster sends a tie
                      into the column cluster and every node there receives
                      one), i.e. regular equivalence: same kind of ties to the
                      same kinds of others (bosses each have some workers).
                      Or a prespecified model, as in Pajek's MDL files: a
                      count x count list of rows, each cell a block type or a
                      list of allowed types, e.g. [["com", "com"], ["com",
                      "nul"]] for core-periphery (cluster 0 the core)
            restarts  how many random starting partitions to try
            seed      random seed, for repeatable results
            name      the node field that gets each node's cluster: with
                      "structural"/"regular" 0 is the largest cluster; with
                      your own model, cluster i is row i of it
            density   the least density a "den" block needs (0 to 1)
            minSize   the fewest nodes a cluster may have (blockmodeling's
                      mingr)
            maxSize   the most nodes a cluster may have (maxgr; default: no
                      limit). minSize = maxSize fixes the sizes: then only
                      swaps change the partition

        Block types: "nul" null, "com" complete, "reg" regular, "rre"
        row-regular (every row has a tie), "cre" column-regular, "rdo"
        row-dominant (one row node tied to every column node), "cdo"
        column-dominant, "den" density at least density=, "dnc" don't care.
        Self-ties are ignored, so a complete diagonal block needs every tie
        except to itself.
        The error is minimized by relocation (moving a node to another cluster
        or swapping two, keeping improvements) from each random partition,
        stopping early at error 0. It is a local search: more restarts can
        find a lower error, and regular models especially have many
        near-optimal partitions. Undirected graphs count each tie once.
        Unlike blockModelClusters (structural equivalence only, by
        correlating tie profiles and clustering them: fast, but no error and
        no choice of model), this fits the model you choose and reports how
        well it fits. Time: about 0.1-2 s per restart at 400 nodes and 3
        clusters, growing with nodes squared and with count; up to 1500 nodes.
        Self-ties and edge weights are ignored (binary blockmodeling)."""
        g = session.graph
        nodes = g._nodes_list()
        n = len(nodes)
        if n > MAX_NODES:
            raise GuessError(f"blockmodel handles up to {MAX_NODES} nodes (this graph has {n})")
        k, allowed, preset = parse_model(model, 3 if count is None and isinstance(model, str) else count)
        if not 1 <= k <= n:
            raise GuessError(f"blockmodel needs 1 <= count <= the number of nodes ({n})")
        if not 0 <= float(density) <= 1:
            raise GuessError("blockmodel density= should be between 0 and 1")
        lo, hi = int(minSize), None if maxSize is None else int(maxSize)
        if lo < 1 or k * lo > n or (hi is not None and (hi < lo or k * hi < n)):
            raise GuessError(f"blockmodel can't split {n} nodes into {k} clusters of "
                             f"{lo} to {hi if hi is not None else n} nodes")
        idx = {x._id: i for i, x in enumerate(nodes)}
        A = np.zeros((n, n))
        edges = g._edges_list()
        directed = any(e._directed for e in edges)
        for e in edges:
            a, b = idx[e._n1._id], idx[e._n2._id]
            if a != b:
                A[a, b] = 1
                if not (directed and e._directed):
                    A[b, a] = 1
        err, labels, image = fit(A, k, allowed, restarts, seed, float(density), lo, hi)
        if not directed:
            err /= 2
        order = list(range(k))
        if preset:                                       # interchangeable clusters: largest first
            sizes = np.bincount(labels, minlength=k)
            order = sorted(range(k), key=lambda c: (-sizes[c], int(np.argmax(labels == c))))
            image = [[image[a][b] for b in order] for a in order]
        rank = {c: i for i, c in enumerate(order)}
        f = g.addNodeField(str(getattr(name, "name", name)), INT, -1)
        f.categorical = True          # cluster ids, not quantities
        clusters = [[] for _ in range(k)]
        for i, x in enumerate(nodes):
            c = rank[int(labels[i])]
            f.set(x, c)
            clusters[c].append(x)
        blocks = {}
        for e in edges:
            a, b = rank[int(labels[idx[e._n1._id]])], rank[int(labels[idx[e._n2._id]])]
            if e._n1 is not e._n2:
                blocks.setdefault((a, b), []).append(e)
                if not (directed and e._directed) and a != b:
                    blocks.setdefault((b, a), []).append(e)
        return Blockmodel(err, image, clusters, directed, f.name, blocks)

    session.register_command("blockmodel", blockmodel)
