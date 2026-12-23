"""Communities that optimize significance or surprise instead of modularity.
Both compare each community's density with the whole graph's and have no
resolution limit: small dense groups stay apart in large networks (a ring of
cliques comes out as its cliques).

    significanceClusters()   Traag, Krings & Van Dooren 2013: how unlikely the
                             communities' densities are in a random graph of
                             the same density
    surpriseClusters()       asymptotical surprise (Traag, Aldecoa & Delvenne
                             2015), with Aldecoa & Marin's (2011) exact surprise
                             of the result

Both use Louvain's moves (local moving, then communities as nodes), with
Leiden's option of moving a node out on its own, on the unweighted graph;
written from the papers.
"""
import math
import random

import numpy as np

from .model import GuessError, as_field


def kl(q, p):
    """D(q || p) for Bernoulli variables (0 log 0 = 0)."""
    if q == p:
        return 0.0
    out = 0.0
    if q > 0:
        out += q * math.log(q / p) if p > 0 else math.inf
    if q < 1:
        out += (1 - q) * math.log((1 - q) / (1 - p)) if p < 1 else math.inf
    return out


def pairs(n):
    return n * (n - 1) / 2


def significance(sizes, inner, p):
    """Traag et al.'s S = sum over communities of C(n_c, 2) D(p_c || p). Both qualities
    approximate -log of the chance of at least this many edges inside, so a part
    sparser than expected (p_c < p) scores 0, not the divergence below p."""
    return sum(pairs(n) * kl(m / pairs(n), p) for n, m in zip(sizes, inner) if n > 1 and m / pairs(n) > p)


def asymptotic_surprise(M_in, m_in, M, m):
    """m D(q || <q>) when q > <q>, else 0: q = share of edges inside communities,
    <q> = share of pairs inside."""
    return m * kl(m_in / m, M_in / M) if m and m_in / m > M_in / M else 0.0


def exact_surprise(M_in, m_in, M, m):
    """Aldecoa & Marin's -log10 P(at least m_in of m edges fall in the M_in of M pairs
    inside communities), P hypergeometric."""
    M, M_in, m, m_in = int(M), int(M_in), int(m), int(m_in)
    hi = min(m, M_in)
    if m_in > hi:
        return math.inf
    i = np.arange(m_in, hi + 1, dtype=float)
    lg = np.vectorize(math.lgamma)
    lc = lambda a, b: lg(a + 1) - lg(b + 1) - lg(a - b + 1)        # noqa: E731
    terms = lc(M_in, i) + lc(M - M_in, m - i) - lc(M, m)
    top = terms.max()
    return float(-(top + math.log(np.exp(terms - top).sum())) / math.log(10))


def louvain_pass(n, pairs_ab, quality, seed=0, start=None):
    """Louvain moves for a quality that depends on each community's node count and
    internal edge count: 'significance' (a sum over communities) or 'surprise'
    (a function of the totals), starting from the partition `start` (singletons
    when None). Returns community labels 0..k-1."""
    m = len(pairs_ab)
    M = pairs(n)
    p = m / M
    rng = random.Random(seed)
    # current level: node weights (original nodes), internal edges, neighbours with edge counts
    size = [1] * n
    self_m = [0] * n
    nbr = [dict() for _ in range(n)]
    for a, b in pairs_ab:
        nbr[a][b] = nbr[a].get(b, 0) + 1
        nbr[b][a] = nbr[b].get(a, 0) + 1
    member = list(range(n))                       # original node -> current-level node
    while True:
        k = len(size)
        comm = list(range(k)) if start is None else [int(x) for x in start]
        cn, cm = [0] * k, [0] * k
        for v in range(k):
            cn[comm[v]] += size[v]
            cm[comm[v]] += self_m[v] + sum(w for u, w in nbr[v].items() if comm[u] == comm[v]) / 2
        start = None                              # only the first level starts from it
        M_in, m_in = sum(pairs(x) for x in cn), sum(cm)

        def gain(c, nv, kc, sv):                  # quality change of putting v (removed) into c
            if quality == "significance":
                return significance([cn[c] + nv], [cm[c] + kc + sv], p) - significance([cn[c]], [cm[c]], p)
            return asymptotic_surprise(M_in - pairs(cn[c]) + pairs(cn[c] + nv), m_in + kc + sv, M, m)

        empty = {c for c in range(k) if not cn[c]}  # community ids with no nodes: v can start a new one
        moved_any, moved = False, True
        while moved:
            moved = False
            order = list(range(k))
            rng.shuffle(order)
            for v in order:
                a, nv, sv = comm[v], size[v], self_m[v]
                links = {}
                for u, w in nbr[v].items():
                    links[comm[u]] = links.get(comm[u], 0) + w
                ka = links.get(a, 0)
                M_in += pairs(cn[a] - nv) - pairs(cn[a])
                m_in -= ka + sv
                cn[a] -= nv
                cm[a] -= ka + sv
                if not cn[a]:
                    empty.add(a)
                best, bg = a, gain(a, nv, ka, sv)       # staying (alone, if a is now empty)
                cands = [(c, kc) for c, kc in links.items() if c != a]
                if cn[a] and empty:
                    cands.append((next(iter(empty)), 0))  # alone, as Leiden allows
                for c, kc in cands:
                    gg = gain(c, nv, kc, sv)
                    if gg > bg + 1e-12:
                        best, bg = c, gg
                empty.discard(best)
                kb = links.get(best, 0)
                M_in += pairs(cn[best] + nv) - pairs(cn[best])
                m_in += kb + sv
                cn[best] += nv
                cm[best] += kb + sv
                comm[v] = best
                if best != a:
                    moved = moved_any = True
        if not moved_any and len(set(comm)) == k:
            break
        ids = {c: i for i, c in enumerate(sorted(set(comm)))}
        member = [ids[comm[x]] for x in member]
        new = [dict() for _ in ids]
        nsize, nself = [0] * len(ids), [0] * len(ids)
        for v in range(k):
            cv = ids[comm[v]]
            nsize[cv] += size[v]
            nself[cv] += self_m[v]
            for u, w in nbr[v].items():
                cu = ids[comm[u]]
                if cu == cv:
                    nself[cv] += w / 2                # each inside edge seen from both ends
                else:
                    new[cv][cu] = new[cv].get(cu, 0) + w
        size, self_m, nbr = nsize, [int(round(s)) for s in nself], new
    return np.unique(member, return_inverse=True)[1]


def score(lab, pairs_ab, n, quality):
    """The quality of a partition (labels 0..k-1) of n nodes with edges pairs_ab."""
    lab = np.asarray(lab)
    sizes = np.bincount(lab)
    la, lb = lab[pairs_ab[:, 0]], lab[pairs_ab[:, 1]]
    inner = np.bincount(la[la == lb], minlength=len(sizes))
    if quality == "significance":
        return significance(sizes, inner, len(pairs_ab) / pairs(n))
    return asymptotic_surprise(sum(pairs(x) for x in sizes), inner.sum(), pairs(n), len(pairs_ab))


def improve(n, pairs_ab, quality, lab, seed):
    """Louvain passes from the partition lab, repeated while the quality rises (as
    leidenalg iterates): (labels, quality)."""
    lab = np.unique(lab, return_inverse=True)[1]
    q = score(lab, pairs_ab, n, quality)
    while True:
        seed += 1
        lab2 = louvain_pass(n, pairs_ab, quality, seed, start=lab)
        q2 = score(lab2, pairs_ab, n, quality)
        if q2 <= q + 1e-9:
            return lab, q
        lab, q = lab2, q2


def optimize(n, pairs_ab, quality, seed=0, runs=3, starts=()):
    """The best of `runs` seeded Louvain runs from single nodes and of refining each
    partition in `starts` (such as modularity's), each improved until it stops rising.
    shortcut: Louvain moves in Python (about 20 s for 5,000 nodes); Leiden's
    refinement step would reach better surprise optima on big sparse graphs."""
    best, best_q = None, -math.inf
    tries = [louvain_pass(n, pairs_ab, quality, seed + 7919 * r) for r in range(max(0, int(runs)))]
    for k, lab in enumerate([*starts, *tries]):
        lab, q = improve(n, pairs_ab, quality, lab, seed + 104729 * (k + 1))
        if q > best_q:
            best, best_q = lab, q
    return best


def install(session):
    from .algorithms import store_partition
    from .best import _undirected, partition_stats

    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def run(quality, seed, runs, initial, name, who):
        from .best import _louvain
        from .clustercompare import labels_of_field
        gr = session.graph
        nodes, pr, w, _ = _undirected(gr, weight=None)
        n, m = len(nodes), len(pr)
        if n < 3 or not m:
            raise GuessError(f"{who} needs a graph with at least 3 nodes and some edges")
        if m == pairs(n):
            raise GuessError(f"{who}: every pair of nodes is linked, so there is nothing to compare densities with")
        pr = np.asarray(pr)
        starts = [np.asarray(_louvain(n, pr, np.ones(m), seed)[0])]          # modularity's answer, refined
        if initial is not None:
            starts.append(labels_of_field(gr, as_field(gr, initial), nodes))
        lab = optimize(n, pr, quality, seed, runs, starts)
        members = [[nodes[i] for i in np.flatnonzero(lab == c)] for c in np.unique(lab)]
        out = store_partition(gr, members, name, "community")
        sizes = np.bincount(lab)
        la, lb = lab[np.asarray(pr)[:, 0]], lab[np.asarray(pr)[:, 1]]
        inner = np.bincount(la[la == lb], minlength=len(sizes))
        q = partition_stats(n, pr, np.ones(m), lab)["modularity"]
        return out, sizes, inner, n, m, q

    @cmd
    def significanceClusters(runs=3, initial=None, seed=0, name="significance_class"):
        """Finds communities that maximize significance (Traag, Krings & Van Dooren
        2013): for each community, how unlikely its density is in a random graph
        as dense as the whole one, summed. Unlike modularity it has no resolution
        limit, so small dense groups are kept apart in big networks, and it tends
        to find more, smaller communities. Edge weights are ignored. It refines
        modularity's answer and some runs from single nodes, and keeps the best.

        Arguments:
            runs     how many runs from single nodes
            initial  node field holding a partition to refine too, e.g.
                     leiden_class (default: none)
            seed     random seed
            name     node field to store each node's community in

        Example: significanceClusters(initial=louvain_class)"""
        out, sizes, inner, n, m, q = run("significance", seed, runs, initial, name, "significanceClusters")
        s = significance(sizes, inner, m / pairs(n))
        print(f"significance {s:.2f}: {len(sizes)} communities, modularity {q:.4f} "
              f"({getattr(name, 'name', name)})")
        return out

    @cmd
    def surpriseClusters(runs=3, initial=None, seed=0, name="surprise_class"):
        """Finds communities that maximize asymptotical surprise (Traag, Aldecoa &
        Delvenne 2015): how much larger the share of edges inside communities is
        than the share of node pairs inside them. It also prints the exact
        surprise of the result (Aldecoa & Marin 2011: -log10 of the chance that
        random edges put at least as many inside). Like significance it has no
        resolution limit. Edge weights are ignored.

        Arguments:
            runs     how many runs from single nodes (it also refines
                     modularity's answer and keeps the best)
            initial  node field holding a partition to refine too, e.g.
                     leiden_class (default: none)
            seed     random seed
            name     node field to store each node's community in

        Example: surpriseClusters(runs=10)"""
        out, sizes, inner, n, m, q = run("surprise", seed, runs, initial, name, "surpriseClusters")
        M_in, m_in = float(sum(pairs(s) for s in sizes)), int(inner.sum())
        a = asymptotic_surprise(M_in, m_in, pairs(n), m)
        e = exact_surprise(M_in, m_in, pairs(n), m)
        print(f"surprise {e:.1f} (exact, -log10 P), asymptotical {a:.2f}: {len(sizes)} communities, "
              f"{m_in} of {m} edges inside, modularity {q:.4f} ({getattr(name, 'name', name)})")
        return out
