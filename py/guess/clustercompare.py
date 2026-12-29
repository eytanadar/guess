"""Comparing community detections, and the checks the community-detection
literature asks for (Fortunato & Hric 2016, "Community detection in networks:
a user guide").

    compareClusters([louvain_class, infomap_class, sbm_class])
                                 a matrix of every pair (NMI, AMI, VI, z-Rand, ...)
                                 and a map placing similar results close together
    compareClusters(bigclam_classes, cpm_classes, method="omega")
                                 overlapping communities: "onmi" or "omega"
    matchClusters(louvain_class, dept)
                                 each community's best match in the other
                                 (Jaccard), or the full cross table
    clusterAgreement([...])      per node: how consistently it keeps the same
                                 company across results -> agreement
    consensusClusters()          consensus clustering (Lancichinetti & Fortunato
                                 2012) of many Louvain runs or of given results
    edgeBoostClusters()          consensus over runs with likely missing ties
                                 added (EdgeBoost, Burgess, Adar & Cafarella 2016)
    clusterSignificance()        is the modularity more than in random graphs
                                 with the same degrees?
    resolutionSweep()            communities across Louvain resolutions, with how
                                 stable each one is
"""
import math

import numpy as np

from . import igr
from .model import INT, NODE, GSet, GuessError, as_field, progress_range, note

MAX_DENSE = 5000          # nodes: consensusClusters and the omega index hold an n x n matrix


# ---- reading results from fields -----------------------------------------------------

def labels_of_field(graph, f, nodes):
    """One integer label per node; a node with no value (None, "" or -1) is a group
    of its own, as an unclustered node is."""
    codes, out = {}, []
    for i, x in enumerate(nodes):
        v = f.get(x)
        if v is None or v == "" or v == -1:
            out.append(("alone", i))
        else:
            out.append(v)
    for v in out:
        codes.setdefault(v, len(codes))
    return np.array([codes[v] for v in out], np.intp)


def is_cover(f):
    return f.type not in (INT,) and f.name.endswith("_classes")


def cover_matrix(graph, f, nodes):
    """Membership of each node in each community (n x c booleans), from an
    overlapping field ("0;2", "" for none) or a partition field (-1 for none)."""
    cols = {}
    rows = []
    for x in nodes:
        v = f.get(x)
        parts = str(v).split(";") if isinstance(v, str) else ([] if v is None else [v])
        rows.append([cols.setdefault(p, len(cols)) for p in (str(p).strip() for p in parts)
                     if p not in ("", "-1", "None")])
    H = np.zeros((len(nodes), max(1, len(cols))), bool)
    for i, cs in enumerate(rows):
        H[i, cs] = True
    return H[:, H.any(0)] if H.any() else H[:, :0]


# ---- overlapping communities ---------------------------------------------------------

def _h(w, n):
    w = np.asarray(w, float)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(w > 0, -w * np.log2(w / n), 0.0)


def _cond_entropy(X, Y, n):
    """H(X|Y) summed over X's communities, each by its best-explaining community in Y,
    with Lancichinetti, Fortunato & Kertesz's (2009) rule that a match must carry
    information (else the community's own entropy counts)."""
    sx, sy = X.sum(0).astype(float), Y.sum(0).astype(float)
    d = (X.T.astype(float) @ Y.astype(float))               # both
    b, c = sx[:, None] - d, sy[None, :] - d                 # only in x, only in y
    a = n - b - c - d                                       # in neither
    own = _h(sx, n) + _h(n - sx, n)
    if not Y.shape[1]:
        return own.sum(), own.sum()
    cond = _h(a, n) + _h(b, n) + _h(c, n) + _h(d, n) - _h(b + d, n) - _h(a + c, n)
    ok = _h(a, n) + _h(d, n) >= _h(b, n) + _h(c, n)
    cond = np.where(ok, cond, own[:, None])
    return float(np.minimum(cond.min(1), own).sum()), float(own.sum())


def onmi(X, Y):
    """Overlapping NMI, with McDaid, Greene & Hurley's (2011) max normalization:
    1 = the same communities, 0 = unrelated."""
    n = X.shape[0]
    if not X.shape[1] and not Y.shape[1]:
        return 1.0
    hxy, hx = _cond_entropy(X, Y, n)
    hyx, hy = _cond_entropy(Y, X, n)
    if max(hx, hy) == 0:
        return 1.0
    return float(0.5 * (hx - hxy + hy - hyx) / max(hx, hy))


def omega(X, Y):
    """Omega index (Collins & Dent 1988): the adjusted Rand index for overlapping
    communities. Pairs of nodes agree when they share the same number of
    communities in both; 1 = identical, 0 = chance."""
    n = X.shape[0]
    if n > MAX_DENSE:
        # shortcut: all pairs in memory, fine to a few thousand nodes; sample pairs if bigger graphs need it
        raise GuessError(f"omega compares every pair of nodes; this graph has {n} (at most {MAX_DENSE})")
    iu = np.triu_indices(n, 1)
    tx = (X.astype(np.int32) @ X.T.astype(np.int32))[iu]
    ty = (Y.astype(np.int32) @ Y.T.astype(np.int32))[iu]
    M = len(tx)
    if not M:
        return 1.0
    obs = float((tx == ty).mean())
    top = max(tx.max(initial=0), ty.max(initial=0)) + 1
    exp = float((np.bincount(tx, minlength=top) / M * np.bincount(ty, minlength=top) / M).sum())
    return 1.0 if exp == 1 else (obs - exp) / (1 - exp)


# ---- many partitions -----------------------------------------------------------------

def agreement(labels):
    """Per node, over every pair of results (r, s): of the nodes grouped with it in r,
    the share also grouped with it in s; 1 = always the same company. Computed from
    cross tables, without an n x n matrix."""
    labels = [np.asarray(lab) for lab in labels]
    n = len(labels[0])
    tot = np.zeros(n)
    sq = np.zeros(n)
    for a in labels:
        tot += np.bincount(a)[a] - 1
        for b in labels:
            m = {}
            for key in zip(a.tolist(), b.tolist()):
                m[key] = m.get(key, 0) + 1
            sq += np.array([m[k] for k in zip(a.tolist(), b.tolist())]) - 1
    R = len(labels)
    # sum_j D_ij^2 / sum_j D_ij with D_ij the share of results grouping i and j together
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(tot > 0, (sq / R) / tot, 1.0)


def coclassification(labels):
    """D[i, j]: the share of the results that put i and j in the same group."""
    n = len(labels[0])
    if n > MAX_DENSE:
        # shortcut: dense matrix; for bigger graphs restrict D to edges (Tandon et al.'s fast consensus)
        raise GuessError(f"consensus clustering holds an n x n matrix; this graph has {n} nodes (at most {MAX_DENSE})")
    D = np.zeros((n, n), np.float32)
    for lab in labels:
        H = np.zeros((n, int(lab.max()) + 1), np.float32)
        H[np.arange(n), lab] = 1
        D += H @ H.T
    return D / len(labels)


def louvain_at(n, pairs, w, s, gamma=1.0):
    """Louvain labels at resolution gamma (the fast built-in one at 1)."""
    if gamma == 1.0:
        from .best import _louvain
        return _louvain(n, pairs, w, s)[0]
    from .algorithms import _nx
    nx = _nx()
    G = nx.Graph()
    G.add_nodes_from(range(n))
    G.add_weighted_edges_from((int(a), int(b), float(x)) for (a, b), x in zip(pairs, w))
    lab = np.zeros(n, np.intp)
    for c, mem in enumerate(igr.louvain(G, weight="weight", resolution=gamma, seed=s)):
        lab[list(mem)] = c
    return lab


def consensus_of(labels, threshold=0.5, runs=10, seed=0, gamma=1.0):
    """Lancichinetti & Fortunato's consensus of several partitions: (labels, rounds)."""
    n = len(labels[0])
    rounds = 0
    while True:
        D = coclassification(labels)
        np.fill_diagonal(D, 0)
        if np.all((D == 0) | (D == 1)) or rounds >= 20:
            break
        rounds += 1
        W = np.where(D >= float(threshold), D, 0)
        for i in np.flatnonzero(W.sum(1) == 0):      # don't strand a node: keep its strongest tie
            j = int(np.argmax(D[i]))
            if D[i, j] > 0:
                W[i, j] = W[j, i] = D[i, j]
        iu = np.triu_indices(n, 1)
        keep = W[iu] > 0
        cp = np.stack([iu[0][keep], iu[1][keep]], 1)
        labels = [louvain_at(n, cp, W[iu][keep], seed + k, gamma) for k in range(runs)]
    return np.unique(labels[0], return_inverse=True)[1], rounds


EDGEBOOST_LINKS = ["common", "jaccard", "adamic_adar", "local_path"]
EDGEBOOST_METHODS = ["louvain", "leiden", "infomap", "walktrap", "labelpropagation"]


def link_candidates(n, pairs, link="common"):
    """Unlinked pairs (i < j) with a positive link-prediction score, and the scores."""
    A = np.zeros((n, n))
    if len(pairs):
        A[pairs[:, 0], pairs[:, 1]] = A[pairs[:, 1], pairs[:, 0]] = 1
    deg = A.sum(1)
    if link == "adamic_adar":
        S = (A / np.log(np.maximum(deg, 2))) @ A
    else:
        S = A @ A
        if link == "local_path":
            S = S + 0.1 * S @ A                       # Lü, Jin & Zhou's local path index, epsilon 0.1
    iu = np.triu_indices(n, 1)
    keep = (S[iu] > 0) & (A[iu] == 0)
    a, b = iu[0][keep], iu[1][keep]
    sc = S[a, b]
    if link == "jaccard":
        sc = sc / (deg[a] + deg[b] - sc)
    return np.stack([a, b], 1), sc


def components_of(M):
    """Connected-component labels of a dense boolean adjacency matrix."""
    n = len(M)
    lab = np.full(n, -1)
    c = 0
    for s in range(n):
        if lab[s] >= 0:
            continue
        lab[s], todo = c, [s]
        while todo:
            nb = np.flatnonzero(M[todo].any(0) & (lab < 0))
            lab[nb] = c
            todo = list(nb)
        c += 1
    return lab


def stability(lab, C, N):
    """Burgess, Adar & Cafarella's score of a partition of the co-occurrence counts C over
    N runs: each group's mean within-pair co-occurrence share, weighted by its size."""
    n, score = len(lab), 0.0
    for c in np.unique(lab):
        m = np.flatnonzero(lab == c)
        if len(m) > 1:
            inner = (C[np.ix_(m, m)].sum() - C[m, m].sum()) / 2
            score += len(m) / n * inner / N / (len(m) * (len(m) - 1) / 2)
    return score


def edgeboost_partition(C, N, threshold=None):
    """(labels, threshold) from co-occurrence counts: pairs together in at least `threshold`
    runs form core groups (the best-scoring count from 2 to N-1 when None); groups of
    one or two nodes are dissolved and their nodes join the core group they co-occur
    with most."""
    if threshold is None:
        best, lab, threshold = -np.inf, np.zeros(len(C), int), 2
        for t in range(2, N):
            cand = components_of(C >= t)
            if cand.max() == 0:
                continue
            sc = stability(cand, C, N)
            if sc > best:
                best, lab, threshold = sc, cand, t
    else:
        lab = components_of(C >= threshold)
    sizes = np.bincount(lab)
    core = np.flatnonzero(sizes > 2)
    if not len(core):
        return lab, threshold
    near = np.stack([C[lab == c].mean(0) for c in core])        # mean co-occurrence with each core group
    out = np.where(np.isin(lab, core), lab, core[np.argmax(near, 0)])
    return np.unique(out, return_inverse=True)[1], threshold


def classical_mds(dist):
    """2-D positions whose distances approximate a distance matrix (Torgerson)."""
    k = len(dist)
    J = np.eye(k) - 1 / k
    B = -0.5 * J @ (np.asarray(dist, float) ** 2) @ J
    w, V = np.linalg.eigh(B)
    top = np.argsort(-w)[:2]
    return V[:, top] * np.sqrt(np.maximum(w[top], 0))


# ---- commands -------------------------------------------------------------------------

def install(session):
    from .algorithms import store_partition
    from .best import _undirected, partition_stats
    from .outformats import Formatted, to_format

    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def g():
        return session.graph

    def node_field(f, who):
        return as_field(g(), f, who, (NODE,))

    def fields_of(fields, who, least=2):
        fs = [node_field(f, who) for f in (fields if isinstance(fields, (list, tuple, GSet)) else [fields])]
        if len(fs) < least:
            raise GuessError(f"{who} needs at least {least} fields, e.g. {who}([louvain_class, infomap_class])")
        return fs

    def table(rows):
        return Formatted(rows, to_format(session, "table"))

    @cmd
    def matchClusters(field1, field2, contingency=False):
        """Pairs each community of the first result with its best match in the
        second: the group sharing the most members by Jaccard (shared / either),
        the share of the community it holds, and how many groups of the second
        it is spread over (1 = kept whole). Low Jaccard marks communities the
        two results disagree on; a community over many pieces was split. Works
        with a field of known groups (dept) too.

        Arguments:
            field1       the first node field of groups
            field2       the second node field of groups
            contingency  true gives the cross table instead: a row per group of
                         the first, a column per group of the second, counting
                         nodes in both

        Example: matchClusters(louvain_class, infomap_class)"""
        f1, f2 = node_field(field1, "matchClusters"), node_field(field2, "matchClusters")
        nodes = g()._nodes_list()
        a, b = [f1.get(x) for x in nodes], [f2.get(x) for x in nodes]
        keep = [i for i in range(len(nodes)) if a[i] not in (None, "", -1) and b[i] not in (None, "", -1)]
        if not keep:
            raise GuessError("no node has a group in both fields")
        cross = {}
        for i in keep:
            cross.setdefault(a[i], {}).setdefault(b[i], 0)
            cross[a[i]][b[i]] += 1
        size_b = {}
        for i in keep:
            size_b[b[i]] = size_b.get(b[i], 0) + 1
        order_a = sorted(cross, key=lambda k: (-sum(cross[k].values()), str(k)))
        if contingency:
            order_b = sorted(size_b, key=lambda k: (-size_b[k], str(k)))
            return table([{f1.name: k, **{f"{f2.name} {c}": cross[k].get(c, 0) for c in order_b}}
                          for k in order_a])
        rows = []
        for k in order_a:
            size = sum(cross[k].values())
            jac = {c: v / (size + size_b[c] - v) for c, v in cross[k].items()}
            best = max(jac, key=lambda c: (jac[c], -size_b[c]))
            rows.append({f1.name: k, "size": size, f"best {f2.name}": best,
                         "jaccard": round(jac[best], 3), "share": round(cross[k][best] / size, 3),
                         "pieces": len(cross[k])})
        return table(rows)

    @cmd
    def clusterAgreement(fields, name="agreement"):
        """Gives every node an agreement (0-1): across each pair of results, the
        share of the nodes grouped with it in one that are grouped with it in
        the other too. 1 = the results agree where it belongs; low values are
        boundary nodes the methods dispute (agreement >> color shows them).
        Returns the mean.

        Arguments:
            fields  a list of node fields of groups (community results)
            name    node field to store the agreement in (default "agreement")

        Example: clusterAgreement([louvain_class, leiden_class, infomap_class])"""
        fs = fields_of(fields, "clusterAgreement")
        nodes = g()._nodes_list()
        if not nodes:
            raise GuessError("the graph is empty")
        ag = agreement([labels_of_field(g(), f, nodes) for f in fs])
        fa = g().addNodeField(str(getattr(name, "name", name)), "DOUBLE", 1.0)
        for x, v in zip(nodes, ag):
            fa.set(x, round(float(v), 4))
        low = int((ag < 0.5).sum())
        print(f"agreement over {len(fs)} results: mean {ag.mean():.3f}; {low} nodes below 0.5 ({fa.name})")
        return round(float(ag.mean()), 4)

    @cmd
    def consensusClusters(fields=None, runs=10, threshold=0.5, resolution=1.0, seed=0, name="consensus_class",
                          weight=None):
        """Combines many community detections into one (Lancichinetti & Fortunato
        2012): it counts for every pair of nodes the share of results that group
        them together, keeps the pairs at or above a threshold as a weighted
        network and clusters that, repeating until every run agrees. The result
        is steadier than any single run. Also stores agreement (as
        clusterAgreement, for the starting results). Returns the communities.

        Arguments:
            fields      community results you already have, e.g.
                        [louvain_class, infomap_class] (each method then counts
                        once; nodes the methods split are settled by Louvain on
                        the shared network). Default: run Louvain `runs` times
                        with different seeds
            runs        how many Louvain runs per round (default 10)
            threshold   the share of runs a pair must be grouped together in to
                        be kept, above 0 up to 1 (default 0.5)
            resolution  Louvain's resolution, as in louvainClusters (default 1)
            seed        seed for the first run; later runs add 1, 2, ...
                        (default 0)
            name        node field to store the community in (default
                        "consensus_class")
            weight      an edge field of tie strengths for the Louvain runs
                        and modularity (default: unweighted, every edge 1)"""
        gr = g()
        wname = igr.weight_name(gr, weight, "consensusClusters")
        nodes, pairs, w, _ = _undirected(gr, wname)
        n = len(nodes)
        if n < 2:
            raise GuessError("consensusClusters needs a graph with nodes")
        if not 0 < float(threshold) <= 1:
            raise GuessError("threshold should be between 0 and 1, e.g. 0.5")
        runs, gamma = max(2, int(runs)), float(resolution)

        if fields is not None:
            labels = [labels_of_field(gr, f, nodes) for f in fields_of(fields, "consensusClusters")]
        else:
            if not len(pairs):
                raise GuessError("consensusClusters needs a graph with edges")
            labels = [louvain_at(n, pairs, w, seed + k, gamma) for k in range(runs)]
        ag = agreement(labels)
        lab, rounds = consensus_of(labels, threshold, runs, seed, gamma)
        members = [[nodes[i] for i in np.flatnonzero(lab == c)] for c in np.unique(lab)]
        out = store_partition(gr, members, name, "community")
        fa = gr.addNodeField("agreement", "DOUBLE", 1.0)
        for x, v in zip(nodes, ag):
            fa.set(x, round(float(v), 4))
        q = partition_stats(n, pairs, w, lab)["modularity"] if len(pairs) else 0.0
        note(f"consensus of {len(labels)} results after {rounds} rounds: {len(members)} communities, "
              f"modularity {q:.4f} ({igr.weight_note(wname)}; {getattr(name, 'name', name)}); "
              f"mean agreement of the inputs {ag.mean():.3f}")
        return out

    def cluster_once(n, pairs, w, method, seed):
        if method == "louvain":
            return louvain_at(n, pairs, w, seed)
        ig = igr.module()
        G = ig.Graph(n=n, edges=pairs.tolist())
        with igr._Seeded(seed):
            if method == "leiden":
                cl = G.community_leiden(objective_function="modularity", weights=list(w), n_iterations=-1)
            elif method == "infomap":
                cl = G.community_infomap(edge_weights=list(w))
            elif method == "walktrap":
                cl = G.community_walktrap(weights=list(w)).as_clustering()
            else:
                cl = G.community_label_propagation(weights=list(w))
        return np.asarray(cl.membership)

    @cmd
    def edgeBoostClusters(method="louvain", link="common", runs=50, share=None, threshold=None, seed=0,
                          name="edgeboost_class", weight=None):
        """Finds communities that survive missing ties (EdgeBoost: Burgess, Adar &
        Cafarella 2016). It adds a random batch of likely-but-absent ties to the
        network, scored by link prediction, clusters it, and repeats. Nodes
        grouped together in many runs form the communities; nodes in no steady
        group of three or more join the group they share most runs with. Helps
        most on sparse or partly observed networks. Returns the communities.

        Arguments:
            method     the clustering: "louvain" (default), "leiden", "infomap",
                       "walktrap" or "labelpropagation"
            link       the link prediction score: "common" neighbours (default),
                       "jaccard", "adamic_adar" or "local_path"
            runs       how many runs (default 50, at least 3)
            share      add ties equal to this share of the edges each run (e.g.
                       0.1 for 10%; default: a random number each run)
            threshold  the share of runs a pair must be grouped together in
                       (e.g. 0.8; default: the cutoff that best separates steady
                       groups)
            seed       seed for the random choices (default 0)
            name       node field to store the community in (default
                       "edgeboost_class")
            weight     an edge field of tie strengths for the clustering
                       (default: unweighted, every edge 1)

        Example: edgeBoostClusters(method="infomap", link="jaccard")"""
        gr = g()
        wname = igr.weight_name(gr, weight, "edgeBoostClusters")
        nodes, pairs, w, _ = _undirected(gr, wname)
        n, runs = len(nodes), max(3, int(runs))
        if not len(pairs):
            raise GuessError("edgeBoostClusters needs a graph with edges")
        if n > MAX_DENSE:
            raise GuessError(f"edgeBoostClusters holds an n x n matrix; this graph has {n} nodes (at most {MAX_DENSE})")
        link, method = str(link).lower(), str(method).lower()
        if link not in EDGEBOOST_LINKS:
            raise GuessError(f"link should be one of {', '.join(EDGEBOOST_LINKS)}")
        if method not in EDGEBOOST_METHODS:
            raise GuessError(f"method should be one of {', '.join(EDGEBOOST_METHODS)}")
        if method != "louvain":
            igr.need("edgeBoostClusters")
        cand, sc = link_candidates(n, pairs, link)
        most = min(len(cand), len(pairs))
        rng = np.random.default_rng(seed)
        fill = float(np.mean(w))                       # imputed ties weigh as much as an average tie
        C, added = np.zeros((n, n), np.float32), 0
        for r in range(runs):
            k = 0 if most == 0 else (min(most, int(len(pairs) * float(share))) if share is not None
                                     else int(rng.integers(1, most + 1)))
            pick = rng.choice(len(cand), k, replace=False, p=sc / sc.sum()) if k else np.array([], int)
            added += k
            lab = cluster_once(n, np.concatenate([pairs, cand[pick]]), np.concatenate([w, np.full(k, fill)]),
                               method, None if seed is None else seed + r)
            H = np.zeros((n, int(lab.max()) + 1), np.float32)
            H[np.arange(n), lab] = 1
            C += H @ H.T
        t = None if threshold is None else max(1, round(float(threshold) * runs))
        lab, t = edgeboost_partition(C, runs, t)
        members = [[nodes[i] for i in np.flatnonzero(lab == c)] for c in np.unique(lab)]
        out = store_partition(gr, members, name, "community")
        q = partition_stats(n, pairs, w, lab)["modularity"]
        print(f"EdgeBoost ({method}, {link}): {runs} runs adding {added / runs:.0f} ties on average; "
              f"pairs together in {t}+ runs form {len(members)} communities, modularity {q:.4f} "
              f"({igr.weight_note(wname)}; {getattr(name, 'name', name)})")
        return out

    @cmd
    def clusterSignificance(samples=20, resolution=1.0, seed=0):
        """Asks whether the communities are more than chance: modularity is high
        even in random networks (Guimera et al. 2004), so it compares the
        modularity Louvain finds here with what it finds in random networks with
        the same degrees (edge-end swaps). Reports both, the z-score and an
        empirical p-value (the null isn't normal, so trust p over z). Edge
        weights and direction are ignored.

        Arguments:
            samples     how many random networks (default 20)
            resolution  Louvain's resolution, as in louvainClusters (default 1)
            seed        seed for Louvain and the random networks (default 0)"""
        from .algorithms import _nx
        nx = _nx()
        gr = g()
        nodes, pairs, _w, _ = _undirected(gr, weight=None)
        n, m = len(nodes), len(pairs)
        if m < 3:
            raise GuessError("clusterSignificance needs a graph with edges")

        def q_of(pp, s):
            lab = louvain_at(n, pp, np.ones(len(pp)), s, float(resolution))
            return partition_stats(n, pp, np.ones(len(pp)), lab)["modularity"]

        q = q_of(pairs, seed)
        null = []
        for k in progress_range(max(2, int(samples)), "random networks"):
            from .structure import rewired_arcs
            R = rewired_arcs(n, np.asarray(pairs, np.int64).reshape(-1, 2), np.random.default_rng(seed + 1 + k), undirected=True)
            pp = np.sort(R, axis=1).astype(np.intp)                 # each edge (low, high), edges in order
            pp = pp[np.lexsort((pp[:, 1], pp[:, 0]))]
            null.append(q_of(pp, seed + 1 + k))
        null = np.array(null)
        sd = float(null.std(ddof=1))
        z = float((q - null.mean()) / sd) if sd > 0 else math.inf
        p = (1 + int((null >= q).sum())) / (len(null) + 1)
        print(f"modularity {q:.4f}; random networks with the same degrees {null.mean():.4f} +/- {sd:.4f} "
              f"(z = {z:.1f}, p = {p:.3g} from {len(null)} samples)")
        return {"modularity": round(q, 4), "random": round(float(null.mean()), 4), "sd": round(sd, 4),
                "z": round(z, 2) if math.isfinite(z) else z, "p": round(p, 4)}

    @cmd
    def resolutionSweep(resolutions=None, runs=5, seed=0, chart=True, weight=None):
        """Runs Louvain at a range of resolutions to show communities at every
        scale, past modularity's resolution limit: for each, the number of
        communities, the modularity (at resolution 1), the stability (mean NMI
        between runs with different seeds; 1 = every run agrees) and the change
        from the previous resolution (1 - NMI; 0 = the same communities).
        Resolutions where stability is high and the change small are robust
        scales; louvainClusters(resolution=r) then keeps one.

        Arguments:
            resolutions  a list of resolutions to try (default: 9 from 0.25 to 4,
                         evenly spaced on a log scale)
            runs         Louvain runs at each resolution (default 5)
            seed         seed for the first run; later runs add 1, 2, ...
                         (default 0)
            chart        true (default) also plots stability and communities
                         against resolution
            weight       an edge field of tie strengths (default: unweighted,
                         every edge 1)"""
        from .structure import compare_partitions
        gr = g()
        nodes, pairs, w, _ = _undirected(gr, igr.weight_name(gr, weight, "resolutionSweep"))
        n = len(nodes)
        if not len(pairs):
            raise GuessError("resolutionSweep needs a graph with edges")
        rs = [float(r) for r in (2.0 ** np.linspace(-2, 2, 9) if resolutions is None else resolutions)]
        if not rs or min(rs) <= 0:
            raise GuessError("resolutions should be positive numbers, e.g. [0.5, 1, 2]")
        rows, prev = [], None
        for r in sorted(rs):
            labs = [louvain_at(n, pairs, w, seed + k, r) for k in range(max(1, int(runs)))]
            qs = [partition_stats(n, pairs, w, lab)["modularity"] for lab in labs]
            best = labs[int(np.argmax(qs))]
            stab = [compare_partitions(labs[i], labs[j]) for i in range(len(labs)) for j in range(i + 1, len(labs))]
            rows.append({"resolution": round(r, 4), "communities": int(best.max()) + 1,
                         "modularity": round(max(qs), 4),
                         "stability": round(float(np.mean(stab)), 4) if stab else 1.0,
                         "change": None if prev is None else round(1 - compare_partitions(prev, best), 4)})
            prev = best
        if chart and len(rows) > 1:
            session.ns["plotLine"]({"stability": [(x["resolution"], x["stability"]) for x in rows],
                                    "communities / max": [(x["resolution"], x["communities"] / max(y["communities"] for y in rows))
                                                          for x in rows]},
                                   title="Communities across resolutions", xlabel="resolution")
        return table(rows)


__all__ = ["install", "onmi", "omega", "agreement", "coclassification", "cover_matrix", "labels_of_field",
           "is_cover", "classical_mds"]
