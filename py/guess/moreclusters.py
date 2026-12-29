"""More clustering: the community-detection plugins Gephi users reach for,
plus overlapping communities and a way to see them.

    chineseWhispersClusters()      fast label spreading (Biemann 2006)     -> cw_class
    mclClusters(inflation=2)       Markov clustering (van Dongen 2000)     -> mcl_class
    dbscanClusters((x, y))         density clusters of positions or fields  -> dbscan_class
    kmeansClusters(fields, k)      k-means on numeric node fields          -> kmeans_class
    mcodeClusters()                dense protein-complex style regions      -> mcode_class
                                   (Bader & Hogue 2003)
    kCentersClusters(k)            k clusters around PageRank centers       -> kcenter_class
                                   (scikit-network's KCenters)

Overlapping communities (a node can be in several):

    cliquePercolationClusters(k=3) k-clique percolation (Palla et al. 2005) -> cpm_classes
    linkCommunities()              communities of edges (Ahn et al. 2010)  -> link_classes,
                                                                             edge link_class
    slpaClusters()                 speaker-listener label propagation      -> slpa_classes
                                   (Xie et al. 2011)

    nonBacktrackingClusters()      spectral clustering that works in sparse -> nb_class
                                   networks and counts the groups
                                   (Krzakala et al. 2013)
    showOverlaps(communities)      a color per community; nodes in several
                                   drawn as pies with a slice per community

Single-membership commands store the community of each node in an INT field
(0 = largest, -1 = none). Overlapping ones store a text field listing the
communities ("0;3", "" for none) and an INT field counting them
(cpm_count, link_count).
"""
import itertools
import math
import random
from collections import Counter, defaultdict

import numpy as np

from . import igr
from . import colors
from .algorithms import _nx, to_networkx
from .model import EDGE, INT, NODE, Field, GSet, GuessError, Node, as_field, note

MCL_MAX = 3000          # nodes in one connected piece (dense matrices)
MAX_LEGEND = 20


def _plural(word):
    return word[:-1] + "ies" if word.endswith("y") and word[-2:-1] not in "aeiou" else word + "s"


def _ranked(groups):
    """Groups (iterables of nodes), largest first, ties by smallest node id."""
    return sorted((sorted(c, key=lambda n: n._id) for c in groups if c),
                  key=lambda c: (-len(c), c[0]._id))


def _clique_percolation(ig, cliques, k, most=20_000_000):
    """Clique percolation over the maximal cliques of k+ nodes (vertex ids):
    unions of cliques chained by k-1 shared nodes, as networkx's
    k_clique_communities. Cliques sharing a (k-1)-subset are joined in igraph."""
    if not cliques:
        return []
    sizes = Counter(len(c) for c in cliques)
    if sum(math.comb(s, k - 1) * m for s, m in sizes.items()) * (k - 1) <= most:
        subs, owners = [], []
        for s in sizes:
            ids = np.array([i for i, c in enumerate(cliques) if len(c) == s], np.int64)
            C = np.sort(np.array([cliques[i] for i in ids.tolist()], np.int64).reshape(-1, s), axis=1)
            cols = np.array(list(itertools.combinations(range(s), k - 1)), np.int64)
            subs.append(C[:, cols].reshape(-1, k - 1))
            owners.append(np.repeat(ids, len(cols)))
        S, own = np.concatenate(subs), np.concatenate(owners)
        order = np.lexsort(S.T[::-1])
        S, own = S[order], own[order]
        same = (S[1:] == S[:-1]).all(1)
        edges = np.stack([own[:-1][same], own[1:][same]], 1).tolist()
    else:           # big cliques with mid-sized k: too many subsets; compare cliques sharing a node, as networkx does
        sets, member = [set(c) for c in cliques], defaultdict(list)
        for i, c in enumerate(cliques):
            for v in c:
                member[v].append(i)
        edges = [(i, j) for i, c in enumerate(sets) for j in {j for v in c for j in member[v] if j > i}
                 if len(c & sets[j]) >= k - 1]
    groups = defaultdict(set)
    for i, comp in enumerate(ig.Graph(n=len(cliques), edges=edges).connected_components().membership):
        groups[comp].update(cliques[i])
    return list(groups.values())


def _result(groups, label, annotation=None):
    return GSet((GSet(c, f"{label} {i}") for i, c in enumerate(groups)),
                annotation or f"{len(groups)} {_plural(label)}")


def _weight(e, field="weight"):
    v = e._vals.get(field, 1.0)
    try:
        v = float(v)
    except (TypeError, ValueError):
        return 1.0
    return v if math.isfinite(v) and v > 0 else 0.0


def _adjacency(g, weighted=True):
    """{node: {neighbor: weight}} ignoring direction and self loops. weighted
    is True (the `weight` field), False/None (every edge 1) or a field name."""
    wf = "weight" if weighted is True else (str(getattr(weighted, "name", weighted)) if weighted else None)
    adj = {n: {} for n in g._nodes_list()}
    for e in g._edges_list():
        a, b = e._n1, e._n2
        if a is b:
            continue
        w = _weight(e, wf) if wf else 1.0
        adj[a][b] = adj[a].get(b, 0.0) + w
        adj[b][a] = adj[b].get(a, 0.0) + w
    return adj


def _pieces(adj):
    """Connected pieces of an adjacency dict."""
    seen, out = set(), []
    for s in adj:
        if s in seen:
            continue
        comp, stack = [], [s]
        seen.add(s)
        while stack:
            v = stack.pop()
            comp.append(v)
            for u in adj[v]:
                if u not in seen:
                    seen.add(u)
                    stack.append(u)
        out.append(comp)
    return out


# --------------------------------------------------------------------------
# algorithms (pure functions on adjacency dicts / arrays)
# --------------------------------------------------------------------------

def chinese_whispers(adj, iterations=20, seed=0):
    rng = random.Random(seed)
    nodes = list(adj)
    label = {n: i for i, n in enumerate(nodes)}
    for _ in range(max(1, int(iterations))):
        rng.shuffle(nodes)
        changed = False
        for v in nodes:
            if not adj[v]:
                continue
            score = defaultdict(float)
            for u, w in adj[v].items():
                score[label[u]] += w
            best = max(score.values())
            choices = sorted(k for k, s in score.items() if s == best)
            new = choices[0] if len(choices) == 1 else rng.choice(choices)
            if new != label[v]:
                label[v] = new
                changed = True
        if not changed:
            break
    groups = defaultdict(list)
    for v, k in label.items():
        groups[k].append(v)
    return list(groups.values())


def mcl(adj, inflation=2.0, expansion=2, loops=True, iterations=100):
    """Markov clustering on each connected piece; returns lists of nodes."""
    out = []
    for comp in _pieces(adj):
        if len(comp) == 1:
            out.append(comp)
            continue
        if len(comp) > MCL_MAX:
            raise GuessError(f"mclClusters works on pieces of up to {MCL_MAX} nodes (this one has {len(comp)}); "
                             "try chineseWhispersClusters() or leidenClusters() on large graphs")
        idx = {v: i for i, v in enumerate(comp)}
        k = len(comp)
        M = np.zeros((k, k))
        for v in comp:
            for u, w in adj[v].items():
                M[idx[u], idx[v]] = w
        if loops:
            # a self loop as heavy as the node's heaviest edge (the usual choice)
            M[np.arange(k), np.arange(k)] = np.maximum(M.max(axis=0), 1e-12)
        M /= np.maximum(M.sum(axis=0), 1e-300)
        for _ in range(max(1, int(iterations))):
            prev = M
            M = np.linalg.matrix_power(M, int(expansion))
            M = np.power(M, float(inflation))
            M[M < 1e-9] = 0.0
            M /= np.maximum(M.sum(axis=0), 1e-300)
            if np.abs(M - prev).max() < 1e-8:
                break
        # attractors are rows with mass; each column (node) joins the first attractor holding it
        assigned = {}
        for r in range(k):
            if M[r].max() <= 1e-6:
                continue
            for c in np.nonzero(M[r] > 1e-6)[0]:
                assigned.setdefault(int(c), r)
        groups = defaultdict(list)
        for c in range(k):
            groups[assigned.get(c, ("alone", c))].append(comp[c])
        out.extend(groups.values())
    return out


def _kdist(X, k, chunk=512):
    """Distance from each point to its k-th nearest other point."""
    n = len(X)
    out = np.empty(n)
    sq = (X * X).sum(axis=1)
    kk = min(k, n - 1)
    for a in range(0, n, chunk):
        b = min(n, a + chunk)
        d2 = sq[a:b, None] + sq[None, :] - 2 * X[a:b] @ X.T
        np.maximum(d2, 0, out=d2)
        d2[np.arange(b - a), np.arange(a, b)] = np.inf      # not itself
        out[a:b] = np.sqrt(np.partition(d2, kk - 1, axis=1)[:, kk - 1])
    return out


def knee_eps(X, k):
    """eps from the k-distance curve: the point furthest from the line joining
    its ends (the "knee"), as in Ester et al.'s sorted k-dist graph."""
    d = np.sort(_kdist(X, k))
    n = len(d)
    if n < 3 or d[-1] == d[0]:
        return float(d[-1]) or 1.0
    x = np.arange(n) / (n - 1)
    y = (d - d[0]) / (d[-1] - d[0])
    return float(d[int(np.argmax(x - y))]) or float(d[-1])


def dbscan(X, eps, min_pts, chunk=512):
    """Labels (-1 = noise) for the rows of X."""
    n = len(X)
    sq = (X * X).sum(axis=1)
    eps2 = eps * eps
    nbrs = []
    for a in range(0, n, chunk):
        b = min(n, a + chunk)
        d2 = sq[a:b, None] + sq[None, :] - 2 * X[a:b] @ X.T
        for i in range(b - a):
            nbrs.append(np.nonzero(d2[i] <= eps2 + 1e-12)[0])
    core = np.array([len(x) >= min_pts for x in nbrs])     # the point itself counts
    labels = np.full(n, -1)
    c = 0
    for i in range(n):
        if labels[i] != -1 or not core[i]:
            continue
        labels[i] = c
        stack = [i]
        while stack:
            p = stack.pop()
            if not core[p]:
                continue
            for q in nbrs[p]:
                if labels[q] == -1:
                    labels[q] = c
                    if core[q]:
                        stack.append(q)
        c += 1
    return labels


def _core_numbers(nodes, adj):
    """k-core number of each node of the subgraph on `nodes` (Batagelj-Zaversnik)."""
    nodes = set(nodes)
    deg = {v: sum(1 for u in adj[v] if u in nodes) for v in nodes}
    core = {}
    remaining = set(nodes)
    k = 0
    while remaining:
        k = max(k, min(deg[v] for v in remaining))
        layer = [v for v in remaining if deg[v] <= k]
        while layer:
            v = layer.pop()
            if v not in remaining:
                continue
            remaining.discard(v)
            core[v] = k
            for u in adj[v]:
                if u in remaining:
                    deg[u] -= 1
                    if deg[u] <= k:
                        layer.append(u)
    return core


def _density(nodes, adj):
    nodes = set(nodes)
    n = len(nodes)
    if n < 2:
        return 0.0
    m = sum(1 for v in nodes for u in adj[v] if u in nodes) / 2
    return m / (n * (n - 1) / 2)


def mcode(adj, degree_cutoff=2, score_cutoff=0.2, haircut=True, fluff=False, fluff_density=0.1,
          kcore=2, max_depth=100):
    """MCODE complexes as [(score, nodes)], best first, and the vertex weights."""
    weight = {}
    for v, nb in adj.items():
        if len(nb) < degree_cutoff:
            weight[v] = 0.0
            continue
        hood = [v, *nb]
        core = _core_numbers(hood, adj)
        k = max(core.values())
        top = [x for x in hood if core[x] >= k]
        weight[v] = k * _density(top, adj)
    seen = set()
    complexes = []
    for seed in sorted(adj, key=lambda v: (-weight[v], v._id)):
        if seed in seen or weight[seed] <= 0:
            continue
        cut = (1 - score_cutoff) * weight[seed]
        members = {seed}
        frontier = [(seed, 0)]
        while frontier:
            v, depth = frontier.pop()
            if depth >= max_depth:
                continue
            for u in adj[v]:
                if u not in members and u not in seen and weight[u] > cut:
                    members.add(u)
                    frontier.append((u, depth + 1))
        seen |= members
        core = _core_numbers(members, adj)
        if not core or max(core.values()) < kcore:
            continue
        if haircut:
            members = {v for v in members if core[v] >= kcore}
        if fluff:
            extra = set()
            for v in members:
                for u in adj[v]:
                    if u not in members and _density([u, *adj[u]], adj) > fluff_density:
                        extra.add(u)
            members |= extra
        if len(members) < 3:
            continue
        complexes.append((_density(members, adj) * len(members), members))
    complexes.sort(key=lambda c: (-c[0], -len(c[1])))
    return complexes, weight


def link_communities(g, threshold=None):
    """Ahn, Bagrow & Lehmann (2010): edges clustered by the similarity of their
    endpoints' neighborhoods; returns ({edge: community}, best threshold, D)."""
    edges = [e for e in g._edges_list() if e._n1 is not e._n2]
    # one edge per pair of nodes (parallel edges share their pair's community)
    pair_edges = defaultdict(list)
    for e in edges:
        a, b = sorted((e._n1, e._n2), key=lambda n: n._id)
        pair_edges[(a, b)].append(e)
    pairs = list(pair_edges)
    if not pairs:
        return {}, None, 0.0
    M = len(pairs)
    nbr = defaultdict(set)
    for a, b in pairs:
        nbr[a].add(b)
        nbr[b].add(a)
    incl = {v: s | {v} for v, s in nbr.items()}
    eidx = {p: i for i, p in enumerate(pairs)}
    # similarity of edges (i, k) and (j, k) depends on i and j only
    sims = []                                      # (similarity, edge index, edge index)
    for k, ns in nbr.items():
        ns = sorted(ns, key=lambda n: n._id)
        for x in range(len(ns)):
            i = ns[x]
            ei = eidx[tuple(sorted((i, k), key=lambda n: n._id))]
            for y in range(x + 1, len(ns)):
                j = ns[y]
                a, b = incl[i], incl[j]
                s = len(a & b) / len(a | b)
                ej = eidx[tuple(sorted((j, k), key=lambda n: n._id))]
                sims.append((s, ei, ej))
    sims.sort(key=lambda t: -t[0])
    parent = list(range(M))
    nodes_of = [{pairs[i][0], pairs[i][1]} for i in range(M)]
    m_of = [1] * M

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def term(m, n):
        return 0.0 if n <= 2 else m * (m - (n - 1)) / ((n - 2) * (n - 1))

    total = 0.0                                   # sum of terms; D = 2 / M * total
    best_D, best_cut, best_merges = 0.0, None, 0
    merges = []                                   # (root kept, root absorbed)
    k = 0
    while k < len(sims):
        level = sims[k][0]
        if threshold is not None and level < threshold:
            break
        while k < len(sims) and sims[k][0] == level:
            _, x, y = sims[k]
            k += 1
            rx, ry = find(x), find(y)
            if rx == ry:
                continue
            total -= term(m_of[rx], len(nodes_of[rx])) + term(m_of[ry], len(nodes_of[ry]))
            if len(nodes_of[rx]) < len(nodes_of[ry]):
                rx, ry = ry, rx
            parent[ry] = rx
            nodes_of[rx] |= nodes_of[ry]
            m_of[rx] += m_of[ry]
            nodes_of[ry] = set()
            total += term(m_of[rx], len(nodes_of[rx]))
            merges.append((rx, ry))
        D = 2.0 / M * total
        if threshold is None and D > best_D + 1e-12:
            best_D, best_cut, best_merges = D, level, len(merges)
    if threshold is not None:
        best_cut, best_merges = threshold, len(merges)
        best_D = 2.0 / M * total
    # replay the chosen merges
    parent = list(range(M))
    for rx, ry in merges[:best_merges]:
        parent[ry] = rx
    groups = defaultdict(list)
    for i in range(M):
        groups[find(i)].append(i)
    out = {}
    for c, members in enumerate(groups.values()):
        for i in members:
            for e in pair_edges[pairs[i]]:
                out[e] = c
    return out, best_cut, best_D


# --------------------------------------------------------------------------
# commands
# --------------------------------------------------------------------------

# ---- non-backtracking spectral clustering and SLPA ----------------------------------

NB_MAX = 2000           # nodes: the non-backtracking matrix is 2n x 2n, dense


def nonbacktracking(adj, count=None, seed=0):
    """Krzakala et al. (2013): the real eigenvalues of the non-backtracking matrix
    above the square root of the leading one count the groups, and their
    eigenvectors place the nodes (Ihara-Bass form [[0, D - I], [-I, A]], 2n x 2n).
    Returns (groups of nodes, number of informative eigenvalues)."""
    from .roles import _kmeans
    nodes = list(adj)
    n = len(nodes)
    if n > NB_MAX:
        # shortcut: dense eigen-decomposition; a sparse eigensolver would lift the limit
        raise GuessError(f"nonBacktrackingClusters works on up to {NB_MAX} nodes (this graph has {n})")
    idx = {v: i for i, v in enumerate(nodes)}
    A = np.zeros((n, n))
    for v, ns in adj.items():
        for u in ns:
            A[idx[v], idx[u]] = 1
    D = np.diag(A.sum(1))
    B = np.block([[np.zeros((n, n)), D - np.eye(n)], [-np.eye(n), A]])
    w, V = np.linalg.eig(B)
    lead = float(np.max(w.real))
    real = np.flatnonzero((np.abs(w.imag) < 1e-8) & (w.real > math.sqrt(max(lead, 0)) + 1e-9))
    real = real[np.argsort(-w.real[real])]
    found = max(1, len(real))
    k = found if count is None else max(1, min(int(count), n))
    if k == 1:
        return [nodes], found
    cols = np.argsort(-w.real)[:k] if len(real) < k else real[:k]
    X = V[:n, cols].real                                    # the (D - I)-weighted node half: steadier k-means
    X = X / np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-12)
    lab = _kmeans(X, k, seed)
    return [[nodes[i] for i in np.flatnonzero(lab == c)] for c in range(k)], found


def slpa(adj, iterations=20, threshold=0.1, seed=0):
    """Speaker-listener label propagation (Xie, Szymanski & Liu 2011): every node
    remembers the labels it has heard; each round every node hears one label from
    each neighbor (drawn by how often that neighbor has heard it) and remembers the
    most common. Labels making up at least `threshold` of a node's memory are its
    communities. Returns ({label: nodes}, {node: memory counts})."""
    rng = random.Random(seed)
    nodes = list(adj)
    memory = {v: [i] for i, v in enumerate(nodes)}
    for _ in range(int(iterations)):
        order = nodes[:]
        rng.shuffle(order)
        for v in order:
            heard = Counter(rng.choice(memory[u]) for u in adj[v])
            if heard:
                top = max(heard.values())
                memory[v].append(rng.choice(sorted(lab for lab, c in heard.items() if c == top)))
    comms, counts = defaultdict(set), {}
    for v in nodes:
        c = Counter(memory[v])
        counts[v] = c
        for lab, k in c.items():
            if k / len(memory[v]) >= threshold:
                comms[lab].add(v)
    sets = sorted((frozenset(m) for m in comms.values() if len(m) > 1), key=len, reverse=True)
    kept = []
    for m in sets:                                           # drop communities inside bigger ones
        if m not in kept and not any(m < other for other in kept):
            kept.append(m)
    return kept, counts


def _ppr(n, I, J, W, seeds, damping=0.85):
    """Personalized PageRank from the seed indices (uniform restart on them), on
    symmetric edge arrays; mass at nodes without edges restarts too."""
    deg = np.bincount(I, W, n)
    s = np.zeros(n)
    s[list(seeds)] = 1.0 / len(seeds)
    x = s.copy()
    for _ in range(200):
        share = np.where(deg > 0, x / np.where(deg > 0, deg, 1), 0.0)
        new = damping * np.bincount(J, W * share[I], n)
        new += (1 - new.sum()) * s
        done = np.abs(new - x).sum() < 1e-12
        x = new
        if done:
            break
    return x


def k_centers(n, I, J, W, k, restarts, rng):
    """scikit-network's KCenters: centers spread out by personalized PageRank
    (k-means++ style, far = low score), each node joins the center whose
    PageRank ranks it highest, each cluster's center moves to the member its
    own PageRank ranks highest, until the centers settle; the restart with
    the highest modularity wins. Returns (labels, -1 = reaches no center; centers)."""
    two_m = W.sum()
    best = None
    for _ in range(int(restarts)):
        centers = [int(rng.integers(n))]
        while len(centers) < k:
            sc = _ppr(n, I, J, W, centers)
            sc[centers] = np.inf
            zero = np.flatnonzero(sc == 0)
            if len(zero):
                centers.append(int(rng.choice(zero)))
            else:
                p = 1 / sc
                centers.append(int(rng.choice(n, p=p / p.sum())))
        for _it in range(20):
            S = np.stack([_ppr(n, I, J, W, [c]) for c in centers], 1)
            lab = np.where(S.max(1) > 0, S.argmax(1), -1)
            lab[centers] = np.arange(k)
            new = []
            for c in range(k):
                members = np.flatnonzero(lab == c)
                new.append(int(members[np.argmax(_ppr(n, I, J, W, members)[members])]))
            if new == centers:
                break
            centers = new
        same = lab[I] == lab[J]
        deg = np.bincount(I, W, n)
        q = (W[same & (lab[I] >= 0)].sum() / two_m - sum((deg[lab == c].sum() / two_m) ** 2 for c in range(k))
             if two_m else 0.0)
        if best is None or q > best[0]:
            best = (q, lab, centers)
    return best[1], best[2]


def install(session):
    view = session.view

    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def store(field, groups, label):
        """Rank groups, write `field` (0 = largest, -1 = none), return the GSet."""
        g = session.graph
        ranked = _ranked(groups)
        f = g.addNodeField(str(getattr(field, "name", field)), INT, -1)
        f.categorical = True          # group ids, not quantities
        which = {}
        for i, c in enumerate(ranked):
            for n in c:
                which[n] = i
        for n in g._nodes_list():
            f.set(n, which.get(n, -1))
        return ranked

    def store_overlapping(prefix, ranked):
        g = session.graph
        lists = defaultdict(list)
        for i, c in enumerate(ranked):
            for n in c:
                lists[n].append(i)
        fl = g.addNodeField(f"{prefix}_classes", "VARCHAR", "")
        fc = g.addNodeField(f"{prefix}_count", INT, 0)
        for n in g._nodes_list():
            ks = lists.get(n, [])
            fl.set(n, ";".join(map(str, ks)))
            fc.set(n, len(ks))
        return sum(1 for ks in lists.values() if len(ks) > 1)

    # ---- single membership ---------------------------------------------------------

    @cmd
    def chineseWhispersClusters(iterations=20, weight=None, seed=0, name="cw_class"):
        """Finds communities by Chinese Whispers (Biemann 2006): every node starts
        in its own class and repeatedly takes the class with the most (weighted)
        ties among its neighbors. Fast and parameter-free; the number of
        communities isn't chosen in advance. Returns the communities.

        Arguments:
            iterations  how many rounds of updates (default 20)
            weight      an edge field of tie strengths (default: unweighted,
                        every tie counts 1)
            seed        seed for the update order (default 0; None varies the
                        result)
            name        node field to store the community in, 0 = largest
                        (default "cw_class")"""
        g = session.graph
        wname = igr.weight_name(g, weight, "chineseWhispersClusters")
        groups = chinese_whispers(_adjacency(g, wname), iterations, seed)
        ranked = store(name, groups, "community")
        note(f"Chinese Whispers ({igr.weight_note(wname)}): {len(ranked)} communities ({name})")
        return _result(ranked, "community")

    @cmd
    def kCentersClusters(k, restarts=5, weight=None, seed=0, name="kcenter_class"):
        """Splits the network into k clusters around k central nodes
        (scikit-network's KCenters): the centers are spread out, each node
        joins the center whose personalized PageRank ranks it highest, and
        each cluster's center moves to the member its own PageRank ranks
        highest, until the centers settle. Of several random starts, the one
        with the highest modularity is kept. Directions are ignored. Nodes
        that can't reach a center get -1. Prints the centers and returns the
        clusters.

        Arguments:
            k         how many clusters
            restarts  how many random starts to try
            weight    an edge field of tie strengths (default: unweighted,
                      every tie counts 1)
            seed      random seed for the starting centers
            name      node field to store the cluster in, 0 = largest

        Example: kCentersClusters(3)"""
        from .walks import _edges
        wname = igr.weight_name(session.graph, weight, "kCentersClusters")
        nodes, _idx, I, J, W = _edges(session.graph, wname)
        k = int(k)
        if not 2 <= k <= len(nodes):
            raise GuessError(f"k should be between 2 and the number of nodes ({len(nodes)})")
        lab, centers = k_centers(len(nodes), I, J, W, k, restarts, np.random.default_rng(seed))
        ranked = store(name, [[x for x, c in zip(nodes, lab) if c == i] for i in range(k)], "cluster")
        note(f"k-centers ({igr.weight_note(wname)}): {len(ranked)} clusters ({name}) around " + ", ".join(str(nodes[c].name) for c in centers))
        return _result(ranked, "cluster")

    @cmd
    def mclClusters(inflation=2.0, expansion=2, loops=True, iterations=100, name="mcl_class", weight=None):
        """Finds clusters by the Markov Cluster algorithm (MCL, van Dongen 2000):
        random walks are expanded and then "inflated" until flow stays inside
        clusters. Works on connected pieces of up to 3000
        nodes. Returns the clusters.

        Arguments:
            inflation   the granularity, more than 1 (1.2 to 5, default 2): higher
                        gives more, smaller clusters
            expansion   how many steps each random walk is expanded by, 2 or more
                        (default 2)
            loops       true (default; recommended) adds self loops
            iterations  the most rounds to run before stopping (default 100)
            name        node field to store the cluster in (default "mcl_class")
            weight      an edge field of tie strengths (default: unweighted,
                        every edge 1)"""
        if float(inflation) <= 1:
            raise GuessError("inflation should be more than 1 (try 1.5 to 4)")
        if int(expansion) < 2:
            raise GuessError("expansion should be 2 or more")
        g = session.graph
        wname = igr.weight_name(g, weight, "mclClusters")
        groups = mcl(_adjacency(g, wname), float(inflation), int(expansion), bool(loops), int(iterations))
        ranked = store(name, groups, "cluster")
        note(f"MCL (inflation {float(inflation):g}, {igr.weight_note(wname)}): {len(ranked)} clusters ({name})")
        return _result(ranked, "cluster")

    @cmd
    def dbscanClusters(fields=("x", "y"), eps=None, minPts=4, name="dbscan_class"):
        """Groups nodes that lie close together on screen with DBSCAN (Ester et
        al. 1996): a cluster is a dense region (at least minPts nodes within eps
        of each other), and nodes in sparse areas are noise (class -1). Returns
        the clusters.

        Arguments:
            fields  numeric node fields to measure distance in (default: the
                    positions, x and y). Fields aren't rescaled, so give them
                    comparable ranges
            eps     the neighborhood radius (default: picked from the knee of the
                    sorted k-distance curve, and printed)
            minPts  how many nodes make a dense region (default 4)
            name    node field to store the cluster in (default "dbscan_class")

        Example: dbscanClusters((degree, pagerank))"""
        g = session.graph
        fs = [as_field(g, f, "dbscanClusters", (NODE,)) for f in
              (fields if isinstance(fields, (list, tuple)) else [fields])]
        if not fs:
            raise GuessError("dbscanClusters needs at least one numeric node field")
        minPts = int(minPts)
        if minPts < 1:
            raise GuessError("minPts should be at least 1")
        rows, nodes = [], []
        for n in g._nodes_list():
            vals = []
            for f in fs:
                v = f.get(n)
                try:
                    v = float(v)
                except (TypeError, ValueError):
                    v = float("nan")
                vals.append(v)
            if all(math.isfinite(v) for v in vals):
                rows.append(vals)
                nodes.append(n)
        if not nodes:
            raise GuessError(f"no node has numeric values for {', '.join(f.name for f in fs)}")
        X = np.array(rows, float)
        if eps is None:
            eps = knee_eps(X, minPts) if len(X) > 1 else 1.0
            print(f"dbscanClusters: eps = {eps:.4g} (from the k-distance curve)")
        elif float(eps) <= 0:
            raise GuessError("eps should be a positive distance")
        labels = dbscan(X, float(eps), minPts)
        groups = defaultdict(list)
        for n, lab in zip(nodes, labels):
            if lab >= 0:
                groups[int(lab)].append(n)
        ranked = store(name, groups.values(), "cluster")
        noise = len(g._nodes_list()) - sum(map(len, ranked))
        note(f"DBSCAN: {len(ranked)} clusters, {noise} noise nodes ({name}; -1 = noise)")
        return _result(ranked, "cluster", f"{len(ranked)} clusters, {noise} noise")

    @cmd
    def kmeansClusters(fields, count, seed=0, name="kmeans_class"):
        """Splits the nodes into count groups by k-means on numeric node
        fields (Lloyd's algorithm from k-means++ starts, the best of 10): each
        node joins the group whose mean is nearest, so groups are compact
        balls. Fields aren't rescaled, so give them comparable ranges. Nodes
        without a number in every field get -1. clusterQuality helps choose
        count. Returns the groups.

        Arguments:
            fields  numeric node fields (coordinates, embed() vectors,
                    triadPositions() counts, ...)
            count   how many groups
            seed    random seed for the starts
            name    node field to store the group in (default "kmeans_class")

        Example: kmeansClusters([x, y], 5)"""
        from .cohesion import field_table
        from .roles import kmeans_best
        nodes, X, _f = field_table(session.graph, fields, "kmeansClusters")
        count = int(count)
        if not 1 <= count <= len(nodes):
            raise GuessError(f"kmeansClusters: count should be between 1 and {len(nodes)} (the nodes with values)")
        lab = kmeans_best(X, count, seed)
        groups = defaultdict(list)
        for v, c in zip(nodes, lab.tolist()):
            groups[c].append(v)
        ranked = store(name, groups.values(), "cluster")
        within = sum(((X[lab == c] - X[lab == c].mean(0)) ** 2).sum() for c in set(lab.tolist()))
        print(f"k-means: {len(ranked)} clusters ({name}), within-cluster sum of squares {within:.4g}")
        return _result(ranked, "cluster", f"{len(ranked)} clusters")

    @cmd
    def mcodeClusters(degreeCutoff=2, scoreCutoff=0.2, haircut=True, fluff=False, fluffDensity=0.1,
                      kCore=2, maxDepth=100, name="mcode_class"):
        """Finds densely connected regions with MCODE (Bader & Hogue 2003), made
        for protein complexes in interaction networks. Each node is weighted by
        the density of the highest k-core of its neighborhood; complexes grow
        from the heaviest seeds. Defaults are the paper's. Also stores
        mcode_score (the node weight); returns the complexes, best first, and
        prints their scores (density x size).

        Arguments:
            degreeCutoff  nodes with fewer neighbors than this are not scored
                          (default 2)
            scoreCutoff   complexes grow through neighbors weighing at least
                          (1 - scoreCutoff) of the seed's (default 0.2)
            haircut       true (default) trims each complex to its kCore-core
            fluff         true adds dense neighbors to each complex (default
                          false)
            fluffDensity  how dense a neighbor's neighborhood must be for fluff
                          (default 0.1)
            kCore         complexes without a k-core of at least this k are
                          dropped (default 2)
            maxDepth      how many steps from the seed a complex may grow
                          (default 100)
            name          node field for the complex, 0 = best scoring, -1 = in
                          none (default "mcode_class")"""
        g = session.graph
        adj = _adjacency(g, weighted=False)
        complexes, weight = mcode(adj, int(degreeCutoff), float(scoreCutoff), bool(haircut), bool(fluff),
                                  float(fluffDensity), int(kCore), int(maxDepth))
        f = g.addNodeField(str(getattr(name, "name", name)), INT, -1)
        f.categorical = True          # group ids, not quantities
        fw = g.addNodeField("mcode_score", "DOUBLE", 0.0)
        which = {}
        for i, (_, members) in enumerate(complexes):
            for n in members:
                which.setdefault(n, i)
        for n in g._nodes_list():
            f.set(n, which.get(n, -1))
            fw.set(n, round(weight.get(n, 0.0), 6))
        out = GSet((GSet(sorted(m, key=lambda n: n._id), f"complex {i} (score {sc:.2f})")
                    for i, (sc, m) in enumerate(complexes)), f"{len(complexes)} complexes")
        top = ", ".join(f"{sc:.2f}" for sc, _ in complexes[:5])
        note(f"MCODE: {len(complexes)} complexes ({name})" + (f"; best scores {top}" if complexes else ""))
        return out

    # ---- overlapping -----------------------------------------------------------------

    @cmd
    def nonBacktrackingClusters(count=None, seed=0, name="nb_class"):
        """Finds communities by spectral clustering with the non-backtracking
        matrix (Krzakala et al. 2013): unlike the adjacency or Laplacian, it
        keeps working in sparse networks right down to the limit where
        communities can be detected at all, and the number of its real
        eigenvalues outside the bulk says how many groups there are. Direction
        and weights are ignored. Up to 2000 nodes. Returns the communities.

        Arguments:
            count  how many communities (default: as many as the spectrum shows)
            seed   seed for the clustering (default 0)
            name   node field to store the community in, 0 = largest (default
                   "nb_class")"""
        g = session.graph
        adj = _adjacency(g, False)
        if not adj:
            raise GuessError("the graph is empty")
        groups, found = nonbacktracking(adj, count, seed)
        ranked = store(name, groups, "community")
        note(f"non-backtracking spectrum: {found} informative eigenvalue{'s' * (found != 1)}; "
              f"{len(ranked)} communities ({name})")
        return _result(ranked, "community")

    @cmd
    def slpaClusters(iterations=20, threshold=0.1, seed=0, name="slpa"):
        """Finds overlapping communities by SLPA, speaker-listener label
        propagation (Xie, Szymanski & Liu 2011): label propagation in which
        every node remembers every label it has heard, so a node between groups
        keeps several. Stores <name>_classes ("0;2"), <name>_count and
        <name>_class (each node's main community, for comparing with
        partitions). showOverlaps(slpa_classes) draws them. Direction and
        weights are ignored. Returns the communities.

        Arguments:
            iterations  how many rounds of label propagation (default 20)
            threshold   the share of a node's memory a label needs for the node
                        to belong to it (0-0.5, default 0.1); higher gives fewer
                        overlaps (0.5 or more: none)
            seed        seed for the propagation (default 0; None varies the
                        result)
            name        prefix for the fields (default "slpa")"""
        if not 0 < float(threshold) <= 1:
            raise GuessError("threshold should be between 0 and 1 (try 0.05 to 0.5)")
        g = session.graph
        adj = _adjacency(g, False)
        comms, counts = slpa(adj, int(iterations), float(threshold), seed)
        ranked = _ranked(comms)
        prefix = str(getattr(name, "name", name))
        shared = store_overlapping(prefix, ranked)
        where = {}
        for i, c in enumerate(ranked):
            for v in c:
                where.setdefault(v, []).append(i)
        main = []
        for i, c in enumerate(ranked):
            main.append([v for v in c if max(where[v], key=lambda j: (counts[v][_label_of(ranked[j], counts)], -j)) == i])
        store(f"{prefix}_class", main, "community")
        note(f"SLPA: {len(ranked)} communities, {shared} nodes in more than one ({prefix}_classes, {prefix}_class)")
        return _result(ranked, "community")

    def _label_of(community, counts):
        """The label most heard across a community: its SLPA label."""
        total = Counter()
        for v in community:
            total.update(counts[v])
        return total.most_common(1)[0][0]

    @cmd
    def cliquePercolationClusters(k=3):
        """Finds overlapping communities by clique percolation (Palla et al. 2005):
        a community is a chain of k-cliques that share k-1 nodes, so a node can
        be in several (and many nodes are in none). Stores cpm_classes (e.g.
        "0;2"; "" for none) and cpm_count; returns the communities, largest
        first. showOverlaps(...) draws them.

        Arguments:
            k  clique size, 2 or more (default 3)"""
        k = int(k)
        if k < 2:
            raise GuessError("k should be 2 or more (3 is usual)")
        g = session.graph
        if igr.module():
            ig, H, nodes, _e, _w = igr.from_graph(g, directed=False)
            H.simplify()
            ranked = _ranked([nodes[i] for i in c] for c in _clique_percolation(ig, H.maximal_cliques(min=k), k))
        else:
            nx = _nx()
            G = to_networkx(g, directed=False)
            G.remove_edges_from(list(nx.selfloop_edges(G)))
            ranked = _ranked(nx.community.k_clique_communities(G, k))
        shared = store_overlapping("cpm", ranked)
        note(f"clique percolation (k={k}): {len(ranked)} communities, {shared} nodes in more than one (cpm_classes)")
        return _result(ranked, "community", f"{len(ranked)} overlapping communities")

    @cmd
    def linkCommunities(threshold=None, smallest=2):
        """Finds overlapping communities by clustering edges (Ahn, Bagrow &
        Lehmann 2010): two edges sharing a node are similar when their other
        ends have similar neighborhoods; edges are merged by single linkage and
        the dendrogram is cut. Each edge gets link_class; a node belongs to the
        communities of its edges (link_classes "0;3", link_count). Returns node
        communities, largest first.

        Arguments:
            threshold  the similarity (0-1) to cut the dendrogram at (default:
                       where partition density is highest)
            smallest   communities of fewer edges than this are dropped
                       (link_class -1; default 2)"""
        g = session.graph
        ec, cut, D = link_communities(g, None if threshold is None else float(threshold))
        by = defaultdict(list)
        for e, c in ec.items():
            by[c].append(e)
        kept = sorted((es for es in by.values() if len(es) >= int(smallest)),
                      key=lambda es: (-len(es), min(e._id for e in es)))
        fe = g.addEdgeField("link_class", INT, -1)
        eclass = {}
        for i, es in enumerate(kept):
            for e in es:
                eclass[e] = i
        for e in g._edges_list():
            fe.set(e, eclass.get(e, -1))
        node_groups = [sorted({n for e in es for n in (e._n1, e._n2)}, key=lambda n: n._id) for es in kept]
        shared = store_overlapping("link", node_groups)
        cut_s = "" if cut is None else f" at similarity {cut:.3g}"
        print(f"link communities: {len(kept)} communities{cut_s} (partition density {D:.3f}); "
              f"{shared} nodes in more than one (link_classes, edge link_class)")
        return _result(node_groups, "community", f"{len(kept)} overlapping communities")

    @cmd
    def egoSplitClusters(resolution=1.0, smallest=2, seed=0, weight=None):
        """Finds overlapping communities by ego-splitting (Epasto, Lattanzi and
        Paes Leme, KDD 2017): each node is split into one copy per group of its
        neighbors that know each other (family, work, school), each edge joins
        the right copies, Louvain clusters the copies, and a node belongs to
        every community one of its copies lands in. Unlike clique percolation,
        every connected node gets at least one community. Stores ego_classes
        ("0;2") and ego_count; returns the communities, largest first.
        showOverlaps(ego_classes) draws them. Direction is ignored.

        Arguments:
            resolution  Louvain's resolution, as for louvainClusters (default 1;
                        higher gives smaller communities)
            smallest    communities of fewer nodes than this are dropped
                        (default 2)
            seed        seed for Louvain (default 0)
            weight      an edge field of tie strengths for Louvain (default:
                        unweighted, every edge 1)"""
        from .analysis import _weighted_nx
        nx = _nx()
        wname = igr.weight_name(session.graph, weight, "egoSplitClusters")
        G = _weighted_nx(session.graph, False, wname)
        G.remove_edges_from(list(nx.selfloop_edges(G)))
        persona = {}                                     # (node, neighbor) -> the node's copy facing it
        owner = []
        for v in G:
            for comp in nx.connected_components(G.subgraph(G[v])):
                for u in comp:
                    persona[v, u] = len(owner)
                owner.append(v)
        P = nx.Graph()
        P.add_nodes_from(range(len(owner)))
        for a, b, w in G.edges(data="weight", default=1.0):
            P.add_edge(persona[a, b], persona[b, a], weight=w if wname else 1.0)
        P.remove_nodes_from([p for p in list(P) if P.degree(p) == 0])
        groups = defaultdict(set)
        for c in igr.louvain(P, weight="weight", resolution=float(resolution), seed=seed):
            members = {owner[p] for p in c}
            if len(members) >= int(smallest):
                groups[len(groups)] = members
        ranked = _ranked(groups.values())
        shared = store_overlapping("ego", ranked)
        note(f"ego-splitting ({igr.weight_note(wname)}): {len(ranked)} communities, {shared} nodes in more than one (ego_classes)")
        return _result(ranked, "community", f"{len(ranked)} overlapping communities")

    # ---- display ---------------------------------------------------------------------

    def memberships(communities):
        """[(label, [nodes])] from a GSet of sets or a field like cpm_classes."""
        g = session.graph
        if isinstance(communities, (Field, str)):
            f = as_field(g, communities, "showOverlaps", (NODE,))
            groups = defaultdict(list)
            for n in g._nodes_list():
                v = f.get(n)
                if v is None or v == "":
                    continue
                parts = str(v).split(";") if isinstance(v, str) else [v]
                for p in parts:
                    p = p.strip()
                    if p in ("", "-1"):
                        continue
                    groups[p].append(n)
            keys = sorted(groups, key=lambda p: (int(p) if p.lstrip("-").isdigit() else math.inf, p))
            return [(f"{f.name.removesuffix('_classes').removesuffix('_class')} {p}", groups[p]) for p in keys]
        out = []
        for i, c in enumerate(communities):
            if isinstance(c, Node):
                raise GuessError("showOverlaps needs communities (a set of sets, e.g. the result of "
                                 "cliquePercolationClusters()) or a field such as cpm_classes")
            nodes = [n for n in (c if hasattr(c, "__iter__") else []) if isinstance(n, Node)]
            if nodes:
                out.append((getattr(c, "annotation", None) or f"community {i}", nodes))
        return out

    @cmd
    def showOverlaps(communities, hulls=False, unassigned="lightgray", palette=None):
        """Shows overlapping communities: each gets its own color, a node in one
        takes that color, a node in several is drawn as a pie with a slice per
        community. removePies() goes back to plain nodes.

        Arguments:
            communities  the result of cliquePercolationClusters() or
                         linkCommunities(), any set of sets, or a field listing
                         them (cpm_classes, link_classes, or a class field)
            hulls        true also shades each community
            unassigned   color for nodes in no community (default "lightgray")
            palette      a color scale or a list of colors for the communities
                         (default: distinct colors)"""
        g = session.graph
        groups = memberships(communities)
        if not groups:
            raise GuessError("no communities to show")
        if palette is None:
            cols = colors.distinctColors(len(groups))
        elif isinstance(palette, (list, tuple)):
            cols = [colors.normalize(c) for c in palette]
            cols = [cols[i % len(cols)] for i in range(len(groups))]
        else:
            from . import scales
            cols = scales.get(palette).colors(len(groups))
        member_of = defaultdict(list)
        for k, (_, nodes) in enumerate(groups):
            for n in nodes:
                member_of[n].append(k)
        for n in g._nodes_list():
            ks = member_of.get(n)
            n.color = cols[ks[0]] if ks else unassigned
        view.pie = {"mode": "members", "labels": [lab for lab, _ in groups], "colors": cols,
                    "members": {n._name: ks for n, ks in member_of.items() if len(ks) > 1}}
        if hulls:
            make = getattr(session, "_encircle", None)
            for (_, nodes), c in zip(groups, cols):
                if len(nodes) >= 3 and make is not None:
                    make(GSet(nodes), "hull", f"{c},70", True)
        _pie_legend()
        overlap = sum(1 for ks in member_of.values() if len(ks) > 1)
        print(f"{len(groups)} communities; {overlap} nodes in several (pies), "
              f"{len(g._nodes_list()) - len(member_of)} in none")

    def _pie_legend():
        from .visuals import Legend
        g = session.graph
        for n in g._nodes_list():
            g._mark(n)
        old = getattr(view, "pie_legend", None)
        if old is not None:
            view.legends.pop(old, None)
        view.pie_legend = None
        if view.pie:
            lg = Legend(view, view.next_id())
            labels, cols = view.pie["labels"], view.pie["colors"]
            for label, c in list(zip(labels, cols))[:MAX_LEGEND]:
                lg.add(c, label)
            if len(labels) > MAX_LEGEND:
                lg.add("200,200,200", f"… {len(labels) - MAX_LEGEND} more")
            view.legends[lg._id] = lg
            view.pie_legend = lg._id
        view.changed()


__all__ = ["install", "chinese_whispers", "mcl", "dbscan", "knee_eps", "mcode", "link_communities"]
