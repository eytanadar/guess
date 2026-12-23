"""Motif-based spectral clustering and the network community profile, ported
from SNAP (BSD-3, Copyright (c) 2007-2019 Jure Leskovec): MotifCluster
(snap-adv/motifcluster.h, examples/motifcluster) and the NCP plot
(snap-adv/ncp.h, examples/ncpplot).

- Benson, Gleich and Leskovec, "Higher-order organization of complex
  networks", Science 2016: the motif adjacency matrix (W_ij = motif instances
  containing both i and j) and a Fiedler-vector sweep for low motif
  conductance. Motif names M1..M13 and bifan follow the paper / SNAP.
- Leskovec, Lang, Dasgupta and Mahoney, "Community structure in large
  networks: natural cluster sizes and the absence of large well-defined
  clusters", Internet Mathematics 2009: the network community profile (best
  conductance per set size, from many local personalized-PageRank sweeps).
The PageRank push and sweep are snapcommunity.approx_ppr / sweep.
"""
import itertools
import random

import numpy as np

from .model import INT, GSet, GuessError
from .snapcommunity import _simple, approx_ppr, sweep

MAX_NODES = 5000          # dense eigendecomposition of the motif adjacency (n^2 memory, n^3 time)

# directed 3-node motifs as arc sets on nodes 0, 1, 2 (Benson et al. 2016, Fig. 1; SNAP's MotifType)
_ARCS = {
    "M1": [(0, 1), (1, 2), (2, 0)],
    "M2": [(0, 1), (1, 0), (1, 2), (2, 0)],
    "M3": [(0, 1), (1, 0), (1, 2), (2, 1), (2, 0)],
    "M4": [(0, 1), (1, 0), (1, 2), (2, 1), (2, 0), (0, 2)],
    "M5": [(0, 1), (1, 2), (0, 2)],
    "M6": [(0, 1), (1, 0), (2, 0), (2, 1)],
    "M7": [(0, 1), (1, 0), (0, 2), (1, 2)],
    "M8": [(0, 1), (0, 2)],
    "M9": [(0, 1), (2, 0)],
    "M10": [(1, 0), (2, 0)],
    "M11": [(0, 1), (1, 0), (0, 2)],
    "M12": [(0, 1), (1, 0), (2, 0)],
    "M13": [(0, 1), (1, 0), (0, 2), (2, 0)],
}
# each motif's arc set under every relabeling of its nodes
_FORMS = {m: {frozenset((p[a], p[b]) for a, b in arcs) for p in itertools.permutations(range(3))}
          for m, arcs in _ARCS.items()}
MOTIFS = ["edge", "triangle"] + list(_ARCS) + ["bifan"]


def _arcs(graph):
    """Nodes, index, out-neighbor sets and undirected neighbor sets (undirected edges go both ways)."""
    nodes = graph._nodes_list()
    idx = {n._id: i for i, n in enumerate(nodes)}
    out = [set() for _ in nodes]
    for e in graph._edges_list():
        a, b = idx[e._n1._id], idx[e._n2._id]
        if a != b:
            out[a].add(b)
            if not e._directed:
                out[b].add(a)
    nb = [set(s) for s in out]
    for a, s in enumerate(out):
        for b in s:
            nb[b].add(a)
    return nodes, out, nb


def motif_instances(graph, motif):
    """(nodes, list of node-index tuples, one per motif instance)."""
    if motif == "edge":
        nodes, idx, adj = _simple(graph)
        return nodes, [(a, b) for a, s in enumerate(adj) for b in s if a < b]
    nodes, out, nb = _arcs(graph)
    inst = []
    if motif == "triangle":
        for a, s in enumerate(nb):
            for b in s:
                if b > a:
                    inst.extend((a, b, c) for c in s & nb[b] if c > b)
    elif motif == "bifan":
        # u->w, u->x, v->w, v->x, all one-way, no u-v or w-x link (SNAP's BifanMotifAdjacency)
        uni = [{b for b in s if a not in out[b]} for a, s in enumerate(out)]
        sources = {}
        for u, s in enumerate(uni):
            for w, x in itertools.combinations(sorted(s), 2):
                if x not in nb[w]:
                    sources.setdefault((w, x), []).append(u)
        for (w, x), us in sources.items():
            inst.extend((u, v, w, x) for u, v in itertools.combinations(us, 2) if v not in nb[u])
    else:
        forms = _FORMS[motif]
        closed = int(motif[1:]) <= 7        # M1..M7 are triangles, M8..M13 open wedges
        seen = set()
        for c, s in enumerate(nb):
            for a, b in itertools.combinations(sorted(s), 2):
                if (b in nb[a]) != closed:
                    continue
                t = tuple(sorted((a, b, c)))
                if closed:          # a triangle is reached from each of its corners
                    if t in seen:
                        continue
                    seen.add(t)
                arcs = frozenset((i, j) for i in range(3) for j in range(3) if t[j] in out[t[i]])
                if arcs in forms:
                    inst.append(t)
    return nodes, inst


def motif_adjacency(n, inst):
    """W[i, j] = number of instances containing both i and j."""
    W = np.zeros((n, n))
    for t in inst:
        for a, b in itertools.combinations(t, 2):
            W[a, b] += 1
            W[b, a] += 1
    return W


def _components(W, members):
    """Connected pieces of W restricted to members (index arrays), largest first."""
    left, pieces = set(members.tolist()), []
    while left:
        stack = [left.pop()]
        piece = list(stack)
        while stack:
            u = stack.pop()
            for v in np.flatnonzero(W[u, members]):
                v = int(members[v])
                if v in left:
                    left.remove(v)
                    stack.append(v)
                    piece.append(v)
        pieces.append(np.array(sorted(piece)))
    return sorted(pieces, key=len, reverse=True)


def fiedler_split(W, members):
    """Split members in two: by connected pieces if W is disconnected on them,
    else the Fiedler-vector prefix of lowest conductance (Benson et al.)."""
    pieces = _components(W, members)
    if len(pieces) > 1:
        return pieces[0], np.concatenate(pieces[1:])
    S = W[np.ix_(members, members)]
    d = S.sum(1)
    inv = 1 / np.sqrt(d)
    _, vecs = np.linalg.eigh(np.eye(len(d)) - inv[:, None] * S * inv[None, :])
    order = np.argsort(vecs[:, 1] * inv, kind="stable")
    P = S[np.ix_(order, order)]
    vol = np.cumsum(d[order])
    cut = vol - 2 * np.cumsum(np.tril(P, -1).sum(1))
    cond = cut[:-1] / np.minimum(vol[:-1], vol[-1] - vol[:-1])
    k = int(np.argmin(cond)) + 1
    return members[np.sort(order[:k])], members[np.sort(order[k:])]


def motif_clusters(W, count):
    """Recursive bisection: split the cluster with the largest motif volume until
    there are count (or no cluster can be split). Nodes in no motif are left out."""
    d = W.sum(1)
    clusters = [np.flatnonzero(d > 0)]
    while len(clusters) < count:
        splittable = [i for i, c in enumerate(clusters) if len(c) > 1]
        if not splittable:
            break
        i = max(splittable, key=lambda j: d[clusters[j]].sum())
        big = clusters.pop(i)                   # by position: list.remove would compare arrays elementwise
        clusters.extend(fiedler_split(W, big))
    return clusters


def conductance(W, members):
    d = W.sum(1)
    inside = np.zeros(len(d), bool)
    inside[members] = True
    vol = d[inside].sum()
    den = min(vol, d.sum() - vol)
    return float(W[np.ix_(inside, ~inside)].sum() / den) if den > 0 else 0.0


def _giant(adj):
    """The largest connected piece's node indices."""
    seen, best = set(), set()
    for r in range(len(adj)):
        if r in seen:
            continue
        piece, stack = {r}, [r]
        while stack:
            for v in adj[stack.pop()]:
                if v not in piece:
                    piece.add(v)
                    stack.append(v)
        seen |= piece
        best = max(best, piece, key=len)
    return best


def ncp(adj, seeds, alphas, max_size, rng):
    """{size: (best conductance, members)} over PPR sweeps from random seed nodes."""
    total = sum(sum(nb.values()) for nb in adj)
    # shortcut: one eps (push work <= total/alpha per seed); vary eps too, as SNAP's ncpplot, if large graphs need it
    eps = 1.0 / total
    live = [u for u, nb in enumerate(adj) if nb]
    degs = [sum(nb.values()) for nb in adj]
    best = {}
    for s in rng.sample(live, min(seeds, len(live))):
        for alpha in alphas:
            p, deg = approx_ppr(adj, [s], alpha, eps, degs)
            order, prof, _ = sweep(adj, deg, p)
            for size, c in prof:
                if size > max_size:
                    break
                if size not in best or c < best[size][0]:
                    best[size] = (c, order[:size])
    return best


def install(session):
    from .moreclusters import _ranked, _result

    def g():
        return session.graph

    def motifClusters(motif="triangle", count=2, name="motif_class"):
        """Split the network where it cuts the fewest
        motifs rather than the fewest edges (Benson, Gleich & Leskovec,
        Science 2016). Each pair of nodes is weighted by the number of motif
        instances containing both; the Fiedler vector of that weighted graph's
        normalized Laplacian orders the nodes, and the prefix of lowest motif
        conductance (motifs cut / motifs touching the smaller side) is one
        cluster. Nodes in no instance get -1; if the motifs fall into separate
        pieces those are split first (conductance 0). Writes a categorical
        node field (0 = the largest cluster), prints each cluster's size and
        motif conductance and returns the clusters. Up to 5000 nodes in
        motifs (a dense eigendecomposition).

        Arguments:
            motif  "edge" (ordinary spectral clustering), "triangle"
                   (direction ignored), or the directed three-node motifs
                   "M1".."M13" of the paper (M1 the cycle a->b->c->a, M4 the
                   all-reciprocal triangle, M5 the feed-forward loop a->b,
                   b->c, a->c; M8..M13 are open wedges) and "bifan" (a->c,
                   a->d, b->c, b->d). Arrows must match exactly (an
                   undirected edge counts as reciprocal)
            count  how many clusters: above 2 bisects again, each time the
                   cluster with the most motif volume (recursive bisection,
                   not k-means)
            name   name of the node field for the cluster numbers

        Example: motifClusters("triangle")"""
        motif = str(motif)
        key = {m.lower(): m for m in MOTIFS}.get(motif.lower())
        if key is None:
            raise GuessError(f"motif should be one of {', '.join(MOTIFS)}")
        k = int(count)
        if k < 2:
            raise GuessError("count should be 2 or more")
        gr = g()
        nodes, inst = motif_instances(gr, key)
        if not inst:
            raise GuessError(f"the graph has no {key} motif")
        W = motif_adjacency(len(nodes), inst)
        used = int((W.sum(1) > 0).sum())
        if used > MAX_NODES:
            # shortcut: dense eigh only; a Lanczos solver would lift this if bigger graphs need it
            raise GuessError(f"motifClusters handles up to {MAX_NODES} nodes in motifs (this graph has {used})")
        parts = motif_clusters(W, k)
        ranked = _ranked([[nodes[i] for i in c] for c in parts])
        f = gr.addNodeField(str(getattr(name, "name", name)), INT, -1)
        f.categorical = True
        for x in nodes:
            f.set(x, -1)
        pos = {x._id: i for i, x in enumerate(nodes)}
        rows = []
        for r, members in enumerate(ranked):
            for x in members:
                f.set(x, r)
            rows.append([r, (f"{len(members)} nodes", members),
                         round(conductance(W, [pos[x._id] for x in members]), 4)])
        session.say_table(["cluster", "size", "motif conductance"], rows,
                          f"{len(inst)} {key} instances on {used} nodes ({name})")
        if used < len(nodes):
            print(f"  {len(nodes) - used} nodes are in no {key} motif ({name} = -1)")
        return _result(ranked, "cluster")

    def ncpPlot(seeds=50, alpha=(0.1, 0.01, 0.002), maxSize=None, seed=0):
        """Draw the network community profile (Leskovec, Lang,
        Dasgupta & Mahoney 2009): for every group size k, the lowest
        conductance (edges leaving / edges touching the group; low = well
        separated) of any group of k nodes found, on log-log axes. Groups come
        from personalized PageRank sweeps (as localCommunity) started at
        random nodes, so it is an estimate from above. Reading it: a curve that falls with size
        means ever larger, ever better communities (as in a grid or a
        well-clustered network, minimum near the cluster size); a dip at small
        sizes followed by a rise, typical of large social and information
        networks, means there are small well-separated communities (tens to
        a hundred nodes) but no large ones -- big groups are no better
        separated than random ones. The minimum is marked. Only the largest
        connected piece is used (Leskovec et al. do the same). Prints the best
        groups at the five lowest-conductance sizes (linked) and returns rows
        of size, conductance and, for those five, the nodes. Direction is
        ignored.

        Arguments:
            seeds    how many random nodes to start sweeps from
            alpha    the jump-back chance for the sweeps, one value or a list
                     (each between 0 and 1; smaller reaches further)
            maxSize  the largest group size to plot (default: half the nodes)
            seed     random seed for picking the start nodes"""
        gr = g()
        nodes, idx, adj = _simple(gr)
        if not any(adj):
            raise GuessError("ncpPlot needs a graph with edges")
        giant = _giant(adj)          # other pieces would all score conductance 0
        adj = [nb if i in giant else {} for i, nb in enumerate(adj)]
        alphas = [float(a) for a in (alpha if isinstance(alpha, (list, tuple)) else [alpha])]
        if not all(0 < a < 1 for a in alphas):
            raise GuessError("alpha should be between 0 and 1 (or a list of such values)")
        cap = int(maxSize) if maxSize is not None else max(2, len(giant) // 2)
        best = ncp(adj, int(seeds), alphas, cap, random.Random(seed))
        if not best:
            raise GuessError("no groups found; try more seeds")
        sizes = sorted(best)
        top = sorted(sizes, key=lambda k: (best[k][0], k))[:5]
        kmin = top[0]
        pos = [(k, best[k][0]) for k in sizes if best[k][0] > 0]
        if pos:
            pts = {"best conductance": pos}
            if best[kmin][0] > 0:
                pts["minimum"] = [(kmin, best[kmin][0])]
            session.ns["plotLine"](pts, title="Network community profile", xlabel="group size (nodes)",
                                   ylabel="conductance", log=True, highlight=["minimum"])
        sets = {k: GSet([nodes[i] for i in sorted(best[k][1])], f"best group of {k}") for k in top}
        session.say_table(["size", "conductance", "nodes"],
                          [[k, round(best[k][0], 4), (f"{k} nodes", sets[k])] for k in top],
                          f"lowest conductance at {kmin} nodes ({best[kmin][0]:.3g})")
        return [{"size": k, "conductance": round(best[k][0], 6), "nodes": sets.get(k)} for k in sizes]

    for fn in (motifClusters, ncpPlot):
        session.register_command(fn.__name__, fn)
