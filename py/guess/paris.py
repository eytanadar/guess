"""Hierarchies on graphs: the Paris algorithm (Bonald, Charpentier, Galland &
Hollocou 2018), the quality scores of a dendrogram (Dasgupta 2016; tree
sampling divergence, Charpentier & Bonald 2019) and a size-capped cut, after
scikit-network (BSD-3). Dendrograms use igraph's convention: merge t joins
clusters a and b (0..n-1 the nodes) into cluster n + t."""
import math


def _neighbours(n, edges, weights):
    """Undirected edges as dicts of normalised weights p(i, j) = w_ij / 2W,
    and the node weights p(i) = sum_j p(i, j)."""
    total = 2.0 * sum(weights)
    nbr = [dict() for _ in range(n)]
    p = [0.0] * n
    if total <= 0:
        return nbr, p
    for (i, j), w in zip(edges, weights):
        if i != j and w > 0:
            w = w / total
            nbr[i][j] = nbr[i].get(j, 0.0) + w
            nbr[j][i] = nbr[j].get(i, 0.0) + w
            p[i] += w
            p[j] += w
    return nbr, p


def _merge(nbr, a, b, c):
    """Cluster c replaces a and b in the weight dicts (the larger dict is reused)."""
    na, nb = nbr.pop(a), nbr.pop(b)
    if len(na) < len(nb):
        na, nb = nb, na
    for k, w in nb.items():
        na[k] = na.get(k, 0.0) + w
    na.pop(a, None)
    na.pop(b, None)
    for k, w in na.items():
        nk = nbr[k]
        nk.pop(a, None)
        nk.pop(b, None)
        nk[c] = w
    nbr[c] = na


def reorder(n, merges, heights, extra=None):
    """Sort merges by height, children first, and renumber the clusters."""
    order = sorted(range(len(merges)), key=lambda t: heights[t])
    new = {}
    out = []
    for k, t in enumerate(order):
        a, b = merges[t]
        out.append((new.get(a, a), new.get(b, b)))
        new[n + t] = n + k
    return out, [heights[t] for t in order], ([extra[t] for t in order] if extra is not None else None)


def paris(n, edges, weights):
    """Paris: agglomerative clustering by the nearest-neighbour chain, with
    the distance d(a, b) = p(a)p(b)/p(a, b). Returns (merges, heights, count),
    count being the number of clusters where modularity is highest. Separate
    components stay separate (fewer than n - 1 merges)."""
    nbr, p = _neighbours(n, edges, weights)
    nbr = dict(enumerate(nbr))
    p = dict(enumerate(p))
    alive = set(range(n))
    todo, at = list(range(n)), 0          # chain starts, in creation order
    merges, heights, gain = [], [], []
    while at < len(todo):
        if todo[at] not in alive:
            at += 1
            continue
        chain = [todo[at]]
        while chain:
            a = chain.pop()
            na = nbr[a]
            if not na:                    # a whole component: done
                alive.discard(a)
                continue
            prev = chain[-1] if chain else None
            pa, b, best = p[a], None, math.inf
            for k, w in na.items():
                d = pa * p[k] / w
                if d < best or (d == best and k == prev):   # ties go to the chain: no cycles
                    b, best = k, d
            if b != prev:
                chain += [a, b]
                continue
            chain.pop()
            c = n + len(merges)
            # Paris's distance is reducible, so a parent is never below its children; max() guards rounding
            h = max(best, heights[a - n] if a >= n else 0.0, heights[b - n] if b >= n else 0.0)
            merges.append((a, b))
            heights.append(h)
            gain.append(2 * (na[b] - p[a] * p[b]))
            _merge(nbr, a, b, c)
            p[c] = p.pop(a) + p.pop(b)
            alive -= {a, b}
            alive.add(c)
            todo.append(c)
    merges, heights, gain = reorder(n, merges, heights, gain)
    q = best_q = 0.0                      # modularity relative to the singletons
    best_k = 0
    for k, dq in enumerate(gain, 1):
        q += dq
        if q > best_q + 1e-12:
            best_q, best_k = q, k
    return merges, heights, n - best_k


def scores(n, edges, weights, merges):
    """Dasgupta's cost (expected size of the smallest cluster holding both
    ends of a random edge), its score 1 - cost/n, and the normalised tree
    sampling divergence, as scikit-network computes them (uniform node
    weights for Dasgupta, degrees for the divergence)."""
    nbr, p = _neighbours(n, edges, weights)
    if not any(p):
        raise ValueError("the graph has no edges")
    size = [1] * n
    q = list(p)
    nbr = dict(enumerate(nbr))
    cost = tsd = 0.0
    for t, (a, b) in enumerate(merges):
        c = n + t
        edge = 2 * nbr[a].get(b, 0.0)
        node = 2 * q[a] * q[b] + sum(q[x] * q[x] for x in (a, b) if x < n)   # sknetwork counts i == j pairs too
        size.append(size[a] + size[b])
        q.append(q[a] + q[b])
        cost += edge * size[c]
        if edge > 0:
            tsd += edge * math.log(edge / node)
        _merge(nbr, a, b, c)
    mi = sum(w * math.log(w / (p[i] * p[j])) for i, d in enumerate(_neighbours(n, edges, weights)[0])
             for j, w in d.items())
    return {"cost": cost, "dasgupta": 1 - cost / n, "tsd": tsd / mi if mi > 0 else tsd}


def cut_balanced(n, merges, max_size):
    """Replay the merges, joining two clusters only while the result has at
    most max_size nodes (scikit-network's cut_balanced). Returns a cluster
    id per node."""
    members = {i: [i] for i in range(n)}
    for t, (a, b) in enumerate(merges):
        if a in members and b in members and len(members[a]) + len(members[b]) <= max_size:
            members[n + t] = members.pop(a) + members.pop(b)
    label = [0] * n
    for k, ms in enumerate(members.values()):
        for i in ms:
            label[i] = k
    return label
