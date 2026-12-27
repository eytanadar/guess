"""Attacks, dismantling and cascades: how networks fall apart and how to break
or harden them (Artime et al., "Robustness and resilience of complex networks",
Nature Reviews Physics 6, 2024, and the papers it reviews).

Algorithms, reimplemented from the papers:
- collective influence (Morone and Makse, Nature 2015), adaptive;
- CoreHD (Zdeborova, Zhang and Zhou, Sci. Rep. 2016): highest degree in the
  2-core, then tree breaking at each tree's centroid;
- reinsertion (Braunstein et al., PNAS 2016): put back removed nodes, the one
  joining the smallest pieces first, while the largest piece stays at the target;
- message-passing percolation (Karrer, Newman and Zdeborova, PRL 2014) and the
  non-backtracking threshold 1/lambda_max;
- Motter-Lai overload cascades (Phys. Rev. E 2002);
- explosive percolation by the product rule (Achlioptas, D'Souza and Spencer 2009);
- robustness R and its optimization by degree-preserving swaps (Schneider et al.,
  PNAS 2011).
Direction is ignored throughout; parallel edges and self-loops don't count.
"""
import heapq
import random as _random

import numpy as np

from . import igr
from .model import INT, Field, GSet, GuessError, NODE, check_time, progress

ADAPTIVE = ("adaptive degree", "adaptive betweenness", "adaptive pagerank")
METHODS = ("degree", "betweenness", "pagerank", "random") + ADAPTIVE + ("ci", "corehd")
ATTACK_MEASURES = {"auc": False, "removed": False}


# ---- the graph as index lists ------------------------------------------------------------

def adjacency(graph):
    nodes = graph._nodes_list()
    idx = {v: i for i, v in enumerate(nodes)}
    nb = [set() for _ in nodes]
    for e in graph._edges_list():
        a, b = idx[e._n1], idx[e._n2]
        if a != b:
            nb[a].add(b)
            nb[b].add(a)
    return nodes, [sorted(s) for s in nb]


def pairs_of(adj):
    return [(a, b) for a, ns in enumerate(adj) for b in ns if a < b]


class _DSU:
    def __init__(self, n):
        self.parent = list(range(n))
        self.size = [1] * n

    def find(self, x):
        p = self.parent
        while p[x] != x:
            p[x] = p[p[x]]
            x = p[x]
        return x

    def union(self, a, b):
        a, b = self.find(a), self.find(b)
        if a == b:
            return a, 0, 0
        if self.size[a] < self.size[b]:
            a, b = b, a
        sa, sb = self.size[a], self.size[b]
        self.parent[b] = a
        self.size[a] += sb
        return a, sa, sb


def curves(n, adj, order):
    """Largest and second-largest piece after removing order[:k], for k = 0..n.
    order must list every node once."""
    d = _DSU(n)
    alive = [False] * n
    count = {}
    heap = []

    def put(s):
        count[s] = count.get(s, 0) + 1
        heapq.heappush(heap, -s)

    def drop(s):
        count[s] -= 1

    def top2():
        while heap and not count.get(-heap[0]):
            heapq.heappop(heap)
        if not heap:
            return 0, 0
        first = -heap[0]
        if count[first] >= 2:
            return first, first
        x = heapq.heappop(heap)
        while heap and (-heap[0] == first or not count.get(-heap[0])):
            heapq.heappop(heap)
        second = -heap[0] if heap else 0
        heapq.heappush(heap, x)
        return first, second

    big, sec = [0] * (n + 1), [0] * (n + 1)
    for k, v in enumerate(reversed(order), start=1):
        alive[v] = True
        put(1)
        for w in adj[v]:
            if alive[w]:
                ra, rb = d.find(v), d.find(w)
                if ra != rb:
                    sa, sb = d.size[ra], d.size[rb]
                    drop(sa)
                    drop(sb)
                    d.union(ra, rb)
                    put(sa + sb)
        big[n - k], sec[n - k] = top2()
    return big, sec


def complete(order, n):
    seen = set(order)
    return list(order) + [i for i in range(n) if i not in seen]


def largest_alive(n, adj, alive):
    """Size of the largest piece among the alive nodes, and its members."""
    seen = [False] * n
    best, members = 0, []
    for s in range(n):
        if not alive[s] or seen[s]:
            continue
        seen[s] = True
        comp, stack = [s], [s]
        while stack:
            x = stack.pop()
            for y in adj[x]:
                if alive[y] and not seen[y]:
                    seen[y] = True
                    comp.append(y)
                    stack.append(y)
        if len(comp) > best:
            best, members = len(comp), comp
    return best, members


# ---- attack orders ----------------------------------------------------------------------

def ci_scores(n, adj, alive, ell):
    """Collective influence CI_l(i) = (k_i - 1) * sum over nodes j at distance exactly l of (k_j - 1)."""
    deg = [sum(1 for y in adj[x] if alive[y]) if alive[x] else 0 for x in range(n)]
    out = [0.0] * n
    for i in range(n):
        if not alive[i] or deg[i] == 0:
            continue
        frontier, seen = [i], {i}
        for _ in range(ell):
            nxt = []
            for x in frontier:
                for y in adj[x]:
                    if alive[y] and y not in seen:
                        seen.add(y)
                        nxt.append(y)
            frontier = nxt
        out[i] = (deg[i] - 1) * sum(deg[j] - 1 for j in frontier)
    return out


def _subgraph_nx(n, adj, alive):
    from .algorithms import _nx
    nx = _nx()
    G = nx.Graph()
    G.add_nodes_from(i for i in range(n) if alive[i])
    G.add_edges_from((a, b) for a in range(n) if alive[a] for b in adj[a] if b > a and alive[b])
    return nx, G


def centrality(kind, n, adj, alive, seed=0):
    if kind == "degree":
        return [sum(1 for y in adj[x] if alive[y]) if alive[x] else -1 for x in range(n)]
    nx, G = _subgraph_nx(n, adj, alive)
    if kind == "betweenness":
        k = None if G.number_of_nodes() <= 1000 else 200         # sampled sources on big graphs
        c = igr.nx_betweenness(G, k=k, seed=seed) if G.number_of_edges() else {}
    elif kind == "pagerank":      # numpy power iteration: nx.pagerank needs scipy, missing in the browser
        deg = np.array([sum(1 for y in adj[x] if alive[y]) if alive[x] else 0 for x in range(n)], float)
        live = np.array(alive, float)
        src, dst, _rev = directed_edges(adj)
        keep = live[src] * live[dst] > 0
        src, dst = src[keep], dst[keep]
        p = live / max(1, live.sum())
        for _ in range(100):
            share = np.where(deg > 0, p / np.maximum(deg, 1), 0)
            dangling = p[(deg == 0) & (live > 0)].sum()
            new = (0.15 + 0.85 * dangling) * live / max(1, live.sum()) + 0.85 * np.bincount(dst, share[src], n)
            if np.abs(new - p).sum() < 1e-10:
                break
            p = new
        return [float(p[i]) if alive[i] else -1 for i in range(n)]
    else:
        raise GuessError(f"no centrality {kind!r}")
    return [c.get(i, 0.0) if alive[i] else -1 for i in range(n)]


def attack_order(method, n, adj, values=None, stop=1, ell=2, seed=0, batch=None):
    """The order an attack removes nodes in, until the largest piece has at most `stop`
    nodes (static orders list everything). values: a node field's values, for a field."""
    m = str(method).lower()
    if values is not None:
        key = [v if isinstance(v, (int, float)) and v == v else float("-inf") for v in values]
        return sorted(range(n), key=lambda i: (-key[i], i))
    if m == "random":
        order = list(range(n))
        _random.Random(seed).shuffle(order)
        return order
    if m in ("degree", "betweenness", "pagerank"):
        c = centrality(m, n, adj, [True] * n, seed)
        return sorted(range(n), key=lambda i: (-c[i], i))
    alive = [True] * n
    order = []
    if m == "adaptive degree":
        deg = [len(a) for a in adj]
        heap = [(-deg[i], i) for i in range(n)]
        heapq.heapify(heap)
        while heap:
            d_, v = heapq.heappop(heap)
            if not alive[v] or -d_ != deg[v]:
                continue
            alive[v] = False
            order.append(v)
            for w in adj[v]:
                if alive[w]:
                    deg[w] -= 1
                    heapq.heappush(heap, (-deg[w], w))
        return order
    if m == "corehd":
        return corehd(n, adj, stop)
    if m not in ("adaptive betweenness", "adaptive pagerank", "ci"):
        raise GuessError(f"no attack {method!r}: use {', '.join(repr(x) for x in METHODS)} or a node field")
    step = batch or max(1, n // 100 if m != "ci" else n // 200)
    while True:
        check_time()
        big, _ = largest_alive(n, adj, alive)
        if big <= stop:
            break
        c = ci_scores(n, adj, alive, ell) if m == "ci" else centrality(m.split()[1], n, adj, alive, seed)
        ranked = sorted((i for i in range(n) if alive[i]), key=lambda i: (-c[i], i))[:step]
        for v in ranked:
            alive[v] = False
            order.append(v)
    return order


def corehd(n, adj, stop):
    """CoreHD: remove the highest-degree node of the 2-core until there is none, then
    break the remaining trees at their centroids until no piece is bigger than stop."""
    alive = [True] * n
    order = []
    deg = [len(a) for a in adj]
    incore = [True] * n

    def prune(queue):
        while queue:
            x = queue.pop()
            if not incore[x] or deg[x] >= 2:
                continue
            incore[x] = False
            for y in adj[x]:
                if incore[y]:
                    deg[y] -= 1
                    if deg[y] < 2:
                        queue.append(y)
    prune([i for i in range(n) if deg[i] < 2])
    heap = [(-deg[i], i) for i in range(n) if incore[i]]
    heapq.heapify(heap)
    while heap:
        d_, v = heapq.heappop(heap)
        if not incore[v] or -d_ != deg[v]:
            continue
        incore[v] = alive[v] = False
        order.append(v)
        touched = []
        for w in adj[v]:
            if incore[w]:
                deg[w] -= 1
                touched.append(w)
        prune([w for w in touched if deg[w] < 2])
        for w in touched:
            if incore[w]:
                heapq.heappush(heap, (-deg[w], w))
    # what's left is a forest: cut the biggest tree at its centroid
    while True:
        check_time()
        big, comp = largest_alive(n, adj, alive)
        if big <= stop:
            return order
        root = comp[0]
        parent, seq, seen = {root: -1}, [root], {root}
        for x in seq:
            for y in adj[x]:
                if alive[y] and y not in seen:
                    seen.add(y)
                    parent[y] = x
                    seq.append(y)
        sub = {x: 1 for x in seq}
        for x in reversed(seq):
            if parent[x] >= 0:
                sub[parent[x]] += sub[x]
        best = min(seq, key=lambda x: (max([sub[y] for y in adj[x] if alive[y] and parent.get(y) == x] + [big - sub[x]]), x))
        alive[best] = False
        order.append(best)


def reinsert(n, adj, removed, stop):
    """Put back removed nodes, the one whose return makes the smallest piece first, as long
    as no piece grows past stop. Returns the nodes still removed, in their order."""
    out = set(removed)
    alive = [i not in out for i in range(n)]
    d = _DSU(n)
    for a in range(n):
        if alive[a]:
            for b in adj[a]:
                if b > a and alive[b]:
                    d.union(a, b)

    def cost(v):
        roots = {d.find(w) for w in adj[v] if alive[w]}
        return 1 + sum(d.size[r] for r in roots)
    heap = [(cost(v), v) for v in removed]
    heapq.heapify(heap)
    while heap:
        c, v = heapq.heappop(heap)
        now = cost(v)
        if now != c:                      # pieces grew since: try again at its new cost
            heapq.heappush(heap, (now, v))
            continue
        if now > stop:
            break                         # the cheapest would already be too big
        alive[v] = True
        out.discard(v)
        for w in adj[v]:
            if alive[w]:
                d.union(v, w)
    return [v for v in removed if v in out]


def dismantling(n, adj, order, stop):
    """How many of order's nodes are needed before the largest piece has at most stop nodes."""
    big, _ = curves(n, adj, complete(order, n))
    return next(k for k in range(n + 1) if big[k] <= stop), big


def auc(big, k, n):
    """Area under the largest-piece share against the share removed, up to k removed."""
    ys = [b / n for b in big[:k + 1]]
    return sum((ys[i] + ys[i + 1]) / 2 for i in range(k)) / n


# ---- link attacks -------------------------------------------------------------------------

def edge_curve(n, pairs, order):
    """Largest piece after removing edges order[:k] (indices into pairs), k = 0..m."""
    d = _DSU(n)
    m = len(pairs)
    big = [0] * (m + 1)
    largest = 1 if n else 0
    big[m] = largest
    for k, e in enumerate(reversed(order), start=1):
        a, b = pairs[e]
        r, sa, sb = d.union(a, b)
        if sb:
            largest = max(largest, sa + sb)
        big[m - k] = largest
    return big


def edge_order(method, n, adj, pairs, values=None, seed=0, stop=1):
    if values is not None:
        key = [v if isinstance(v, (int, float)) and v == v else float("-inf") for v in values]
        return sorted(range(len(pairs)), key=lambda i: (-key[i], i))
    m = str(method).lower()
    if m == "random":
        order = list(range(len(pairs)))
        _random.Random(seed).shuffle(order)
        return order
    from .algorithms import _nx
    nx = _nx()
    index = {p: i for i, p in enumerate(pairs)}
    present = [True] * len(pairs)

    def ebc():
        G = nx.Graph()
        G.add_nodes_from(range(n))
        G.add_edges_from(p for i, p in enumerate(pairs) if present[i])
        k = None if n <= 1000 else 200
        c = igr.nx_betweenness(G, k=k, seed=seed, edges=True)
        return {index[(min(a, b), max(a, b))]: v for (a, b), v in c.items()}
    if m == "betweenness":
        c = ebc()
        return sorted(range(len(pairs)), key=lambda i: (-c.get(i, 0), i))
    if m != "adaptive betweenness":
        raise GuessError('link attacks: order "random", "betweenness", "adaptive betweenness" or an edge field')
    order = []
    step = max(1, len(pairs) // 100)
    while any(present):
        check_time()
        c = ebc()
        top = sorted((i for i in range(len(pairs)) if present[i]), key=lambda i: (-c.get(i, 0), i))[:step]
        for i in top:
            present[i] = False
            order.append(i)
        if edge_curve(n, pairs, complete(order, len(pairs)))[len(order)] <= stop:
            break
    return complete(order, len(pairs))


# ---- percolation theory -------------------------------------------------------------------

def directed_edges(adj):
    src, dst = [], []
    for a, ns in enumerate(adj):
        for b in ns:
            src.append(a)
            dst.append(b)
    src, dst = np.array(src, np.intp), np.array(dst, np.intp)
    key = {(a, b): i for i, (a, b) in enumerate(zip(src.tolist(), dst.tolist()))}
    rev = np.array([key[(b, a)] for a, b in zip(src.tolist(), dst.tolist())], np.intp)
    return src, dst, rev


def message_passing(n, adj, phis, bond=False, iterations=300):
    """Expected largest-piece share for each occupation probability (Karrer, Newman and
    Zdeborova 2014): t[i->j] = phi (1 - prod over k in N(i)\\j of (1 - t[k->i]))."""
    src, dst, rev = directed_edges(adj)
    if not len(src):
        return [(p, (p / n if not bond else 1 / n) if n else 0.0) for p in phis]
    out = []
    t = np.full(len(src), 0.5)
    for phi in phis:
        for _ in range(iterations):
            logs = np.log(np.clip(1 - t, 1e-300, None))
            into = np.bincount(dst, logs, n)                       # node i: sum over k of log(1 - t[k->i])
            new = phi * (1 - np.exp(into[src] - logs[rev]))        # leave out the message from j itself
            if np.abs(new - t).max() < 1e-9:
                t = new
                break
            t = new
        logs = np.log(np.clip(1 - t, 1e-300, None))
        s = 1 - np.exp(np.bincount(dst, logs, n))
        out.append((float(phi), float((s if bond else phi * s).mean())))
    return out


def nonbacktracking_threshold(adj, iterations=200):
    """1 / the largest eigenvalue of the non-backtracking matrix: where a giant piece appears."""
    src, dst, rev = directed_edges(adj)
    if not len(src):
        return None
    n = len(adj)
    v = np.ones(len(src))
    lam = 0.0
    for _ in range(iterations):
        into = np.bincount(dst, v, n)
        w = into[src] - v[rev]
        norm = np.linalg.norm(w)
        if norm == 0:
            return None
        lam_new = norm / np.linalg.norm(v)
        v = w / norm
        if abs(lam_new - lam) < 1e-9:
            break
        lam = lam_new
    return 1 / lam if lam > 0 else None


def molloy_reed(adj):
    k = np.array([len(a) for a in adj], float)
    k1, k2 = k.mean(), (k ** 2).mean()
    return k1 / (k2 - k1) if k2 > k1 else None


def kcore_sweep(n, adj, order, k):
    """Share of nodes in the k-core after removing order[:r], r = 0..n."""
    present = [True] * n
    incore = [True] * n
    deg = [len(a) for a in adj]
    size = n

    def drop(queue):
        nonlocal size
        while queue:
            x = queue.pop()
            if not incore[x]:
                continue
            if present[x] and deg[x] >= k:
                continue
            incore[x] = False
            size -= 1
            for y in adj[x]:
                if incore[y]:
                    deg[y] -= 1
                    if deg[y] < k:
                        queue.append(y)
    drop([i for i in range(n) if deg[i] < k])
    out = [size / n]
    for v in order:
        present[v] = False
        drop([v])
        out.append(size / n)
    return out


def explosive(n, pairs, rng):
    """Largest piece as edges are added by the product rule: of two random candidate
    edges, add the one joining the smaller pieces (by the product of their sizes)."""
    d = _DSU(n)
    pool = list(pairs)
    rng.shuffle(pool)
    largest = 1
    out = [1 / n]
    while pool:
        if len(pool) >= 2:
            i, j = rng.randrange(len(pool)), rng.randrange(len(pool) - 1)
            j += j >= i
            prod = [d.size[d.find(pool[x][0])] * d.size[d.find(pool[x][1])] for x in (i, j)]
            pick = i if prod[0] <= prod[1] else j
        else:
            pick = 0
        a, b = pool[pick]
        pool[pick] = pool[-1]
        pool.pop()
        _r, sa, sb = d.union(a, b)
        if sb:
            largest = max(largest, sa + sb)
        out.append(largest / n)
    return out


def robustness_index(n, adj, order):
    """R = (1/n) * sum over removals of the largest piece's share (Schneider et al. 2011)."""
    big, _ = curves(n, adj, order)
    return sum(big[1:]) / (n * n)


def efficiency(n, adj, alive, rng, sources=100):
    """Global efficiency of the alive nodes: mean 1/distance over pairs (sampled sources)."""
    live = [i for i in range(n) if alive[i]]
    if len(live) < 2:
        return 0.0
    picks = live if len(live) <= sources else rng.sample(live, sources)
    total = 0.0
    for s in picks:
        dist = {s: 0}
        frontier = [s]
        while frontier:
            nxt = []
            for x in frontier:
                for y in adj[x]:
                    if alive[y] and y not in dist:
                        dist[y] = dist[x] + 1
                        nxt.append(y)
            frontier = nxt
        total += sum(1 / d for d in dist.values() if d)
    return total / (len(picks) * (n - 1))


# ---- commands -----------------------------------------------------------------------------

# what bestAttack() tries
ATTACKS = ([f"dismantle({m!r})" for m in ("degree", "adaptive degree", "betweenness", "adaptive betweenness")]
           + ["dismantle('ci', l=1)", "dismantle('ci', l=2)", "dismantle('corehd')", "dismantle('random')"])

def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def g():
        return session.graph

    def field_values(o, kind, elems):
        gr = g()
        name = o.name if isinstance(o, Field) else str(o)
        schema = gr.node_schema if kind == NODE else gr.edge_schema
        f = o if isinstance(o, Field) else schema.get(name)
        if f is None and (kind, name) in gr.lazy_fields:
            f = gr._lazy_field(kind, name)
        return None if f is None else [f.get(x) for x in elems]

    def plot(series, title, xlabel, ylabel, dashed=()):
        session.ns["plotLine"](series, title=title, xlabel=xlabel, ylabel=ylabel, dashed=list(dashed) or None)

    def mark(nodes, order, name):
        f = g().addNodeField(str(getattr(name, "name", name)), INT, None)
        for k, v in enumerate(order, 1):
            f.set(nodes[v], k)
        return f

    @cmd
    def collectiveInfluence(l=2, name="ci"):  # noqa: E741 - the paper's name
        """Stores each node's collective influence (Morone and Makse 2015): (k - 1)
        times the sum of (k - 1) over the nodes exactly l steps away, where k is
        degree. High CI marks the nodes whose removal breaks the network apart
        soonest, including ones that are not hubs but sit next to many;
        dismantle("ci") removes them one at a time, recomputing as it goes.
        Returns the field.

        Arguments:
            l     how many steps out to look (default 2)
            name  the node field to store the scores in (default ci)"""
        nodes, adj = adjacency(g())
        c = ci_scores(len(nodes), adj, [True] * len(nodes), int(l))
        f = g().addNodeField(str(getattr(name, "name", name)), "DOUBLE", 0.0)
        for v, x in zip(nodes, c):
            f.set(v, float(x))
        return f

    @cmd
    def dismantle(method="ci", target=0.1, reinsert=False, l=2, seed=0, name="attack_order", show=True):  # noqa: E741
        """Removes nodes, as an attacker would, until the largest connected piece
        holds at most `target` of the nodes, and says how many it took. The graph
        isn't changed. Stores the order of removal in a node field (1 = first;
        attack_order >> color shows it), charts the largest piece against the
        share removed, and returns {"nodes": removed nodes in order, "removed":
        how many, "share": as a share of all nodes, "auc": area under the curve
        up to the target (lower means a faster break-up; the measure in Artime
        et al. 2024), "curve": [(share removed, largest piece share)]}. Direction
        is ignored. bestAttack() compares the methods.

        Arguments:
            method    the attack, or a node field (highest first):
                      "degree", "betweenness", "pagerank": highest first, ranked
                      once; "adaptive degree", "adaptive betweenness", "adaptive
                      pagerank": ranked again as nodes go (betweenness and
                      PageRank every 1% of the nodes); "ci": collective influence
                      (Morone and Makse 2015), recomputed as nodes go; "corehd":
                      the highest degree in the 2-core until there is no core,
                      then trees cut at their centers (Zdeborova et al. 2016),
                      fast and among the best; "random": failures, for comparison
            target    stop when the largest piece holds at most this share of the
                      nodes, between 0 and 1 (default 0.1)
            reinsert  true puts back the removed nodes the attack didn't need,
                      those that join the smallest pieces first (Braunstein et
                      al. 2016); it lowers the count for every method
            l         for "ci": how many steps out to look (default 2)
            seed      random seed, for "random" and tie-breaking
            name      the node field for the order of removal (default
                      attack_order)
            show      true prints the result and draws the chart"""
        nodes, adj = adjacency(g())
        n = len(nodes)
        if n < 2:
            raise GuessError("dismantle needs at least two nodes")
        target = float(target)
        if not 0 <= target < 1:
            raise GuessError("dismantle: target= is a share of the nodes, between 0 and 1 (e.g. 0.1)")
        stop = max(1, int(target * n))
        values = None
        label = str(getattr(method, "name", method))
        if label.lower() not in METHODS:
            values = field_values(method, NODE, nodes)
            if values is None:
                raise GuessError(f"dismantle: no method {label!r} ({', '.join(repr(x) for x in METHODS)}, or a node field)")
        order = attack_order(label, n, adj, values, stop, int(l), int(seed))
        k, big = dismantling(n, adj, order, stop)
        removed = order[:k]
        if reinsert:
            removed = reinsert_(n, adj, removed, stop)
            k, big = dismantling(n, adj, removed, stop)
            removed = removed[:k]
        a = auc(big, k, n)
        mark(nodes, removed, name)
        curve = [(round(i / n, 5), round(big[i] / n, 5)) for i in range(k + 1)]
        out = {"nodes": GSet([nodes[v] for v in removed], f"{label} attack"), "removed": k,
               "share": round(k / n, 4), "auc": round(a, 5), "curve": curve}
        if show:
            session.say(f"{label}{' + reinsertion' if reinsert else ''}: removing ",
                        (f"{k} nodes", out["nodes"]),
                        f" ({k / n:.1%}) leaves no piece bigger than {target:.0%}; AUC {a:.4f}")
            plot({label: curve}, "Dismantling", "share of nodes removed", "largest piece / n")
        return out

    reinsert_ = reinsert

    @cmd
    def bestAttack(methods=None, target=0.1, reinsert=False, weights=None):
        """Runs several dismantling attacks (dismantle) and ranks them by how fast
        they break the network: auc (area under the largest-piece curve up to the
        target; lower) and removed (the share of nodes it took; lower). Each
        attack's order is kept in the field attack_1, attack_2, ...; click a
        method's name to color by it. The graph isn't changed.

        Arguments:
            methods   your own list of dismantle calls as strings, e.g.
                      paramGrid(dismantle, method=["ci", "corehd"],
                      reinsert=[false, true]) (default: degree, adaptive degree,
                      betweenness, adaptive betweenness, collective influence
                      with l=1 and 2, CoreHD and random failures)
            target    passed to each attack that doesn't set its own (default 0.1)
            reinsert  true passes reinsert=true to each attack that doesn't set it
            weights   how much each measure counts in the ranking, as in
                      bestLayout: a dict such as {"auc": 2, "removed": 1}, or one
                      measure's name to rank by it alone"""
        from .best import label_of, quiet, rank, run, table, weights_for, _with_arg
        cands = (ATTACKS if methods is None else [methods] if isinstance(methods, str) else list(methods))
        wts = weights_for("bestAttack", weights, ATTACK_MEASURES)
        rows = []
        for i, code in enumerate(cands, 1):
            label = label_of(code)
            call = code
            if isinstance(call, str):
                for arg, val in (("target", target), ("reinsert", bool(reinsert))):
                    if f"{arg}=" not in call and (arg != "reinsert" or reinsert):
                        call = _with_arg(call, f"{arg}={val!r}")
                if "name=" not in call:
                    call = _with_arg(call, f"name='attack_{i}'")
                call = _with_arg(call, "show=False") if "show=" not in call else call
            try:
                with quiet(session):
                    res, took = run(session, call)
                rows.append({"method": label, "auc": res["auc"], "removed": res["share"], "nodes": res["removed"],
                             "time": round(took, 2), "_run": {"method": f"colorize(attack_{i})"}})
            except Exception as e:  # noqa: BLE001 - one failing attack shouldn't stop the comparison
                rows.append({"method": label, "error": str(e).split("\n")[0]})
        rank(rows, wts, ATTACK_MEASURES)
        print(f"click a method's name to color by its attack order (attack_1, ...); target {float(target):.0%}")
        return table(session, rows, "method")

    @cmd
    def missingData(measure="degree", kind="nodes", shares=None, trials=100, seed=0, show=True):
        """Asks how much a measure can be trusted when some of the network is
        missing, as archaeological networks always are (Brughmans and Peeples,
        Archaeological Network Science, chapter 5; Borgatti et al. 2006): it
        removes a random share of the nodes or edges, computes the measure again,
        and compares the surviving nodes' values with the full network's by rank
        correlation (Spearman's rho: 1 = the same order, 0 = none of it). Returns
        a table (missing, mean rho and the 5th and 95th percentiles). The graph
        isn't changed.

        Arguments:
            measure  a node field (betweenness, pagerank, coreness, ...) or
                     "degree"
            kind     what goes missing: "nodes" or "edges"
            shares   the shares removed, a list (default 0.1, 0.2, ... 0.9)
            trials   how many random removals at each share (default 100)
            seed     random seed
            show     true plots the table

        Example: missingData(betweenness)"""
        import numpy as np
        from .communication import spearman
        gr = g()
        name = measure.name if isinstance(measure, Field) else str(measure)
        if kind not in ("nodes", "edges"):
            raise GuessError('missingData: kind is "nodes" or "edges"')

        def values(nodes):
            return np.array([float(getattr(v, name) or 0) for v in nodes])
        nodes = [v for v in gr._nodes_list() if v.visible]
        if len(nodes) < 4:
            raise GuessError("missingData needs a network of at least four nodes")
        base = dict(zip(nodes, values(nodes)))
        shares = [round(0.1 * i, 2) for i in range(1, 10)] if shares is None else [float(x) for x in shares]
        rng = np.random.default_rng(seed)
        rows, curves = [], {"mean": [], "5%": [], "95%": []}
        for share in shares:
            rhos = []
            for _ in range(int(trials)):
                with session.ns["scratch"]():
                    gr.remove([e for e in gr._edges_list() if not e.visible] + [v for v in gr._nodes_list() if not v.visible])
                    if kind == "nodes":
                        drop = rng.choice(len(nodes), int(round(share * len(nodes))), replace=False)
                        gr.remove([nodes[i] for i in drop.tolist()])
                    else:
                        es = gr._edges_list()
                        drop = rng.choice(len(es), int(round(share * len(es))), replace=False)
                        gr.remove([es[i] for i in drop.tolist()])
                    left = [v for v in gr._nodes_list()]
                    if len(left) >= 3:
                        r = spearman(np.array([base[v] for v in left]), values(left))
                        if r == r:
                            rhos.append(r)
            if rhos:
                q = np.percentile(rhos, [5, 95])
                rows.append({"missing": share, "rho": round(float(np.mean(rhos)), 3),
                             "low": round(float(q[0]), 3), "high": round(float(q[1]), 3), "trials": len(rhos)})
                curves["mean"].append((share, float(np.mean(rhos))))
                curves["5%"].append((share, float(q[0])))
                curves["95%"].append((share, float(q[1])))
        if show and rows:
            session.ns["plotLine"](curves, title=f"missingData: {name}", xlabel=f"share of {kind} missing",
                                   ylabel="rank correlation with the full network", dashed=["5%", "95%"],
                                   yrange=(min(0.0, min(r["low"] for r in rows)), 1))
        from .best import table
        return table(session, rows, "missing")

    @cmd
    def robustness(orders=("random", "degree"), trials=5, seed=0, show=True, target=0.5, edges=False,
                   measure="largest", second=False):
        """Asks how the network falls apart as nodes fail: for each way of removing
        nodes it gives the share of nodes still in the largest connected piece
        after removing each share of them, and plots the curves. The graph isn't
        changed. Returns {order: [(removed share, largest-piece share), ...]}
        and prints, for each order, the robustness R (the mean largest-piece
        share over all removals, Schneider et al. 2011; 0.5 at best, lower is
        more fragile) and the share removed at which the largest piece drops
        below `target`. Many real networks shrug off random failures but break
        quickly under attack.

        Arguments:
            orders   a list of ways to remove nodes (or one): "random"
                     (failures), "degree", "betweenness" or "pagerank" (attacks,
                     ranked once at the start), "adaptive" or "adaptive degree",
                     "adaptive betweenness", "adaptive pagerank" (ranked again as
                     nodes go), "ci", "corehd" (as in dismantle), or a node field
                     (highest first). With edges=true: "random", "betweenness",
                     "adaptive betweenness" (edge betweenness) or an edge field
                     (default "random" and "degree")
            trials   how many random orders "random" averages over (default 5)
            seed     random seed
            show     true prints R for each order and draws the chart
            target   the largest-piece share whose crossing is reported
                     (default 0.5, half)
            edges    true attacks links instead of nodes, against the share of
                     links removed
            measure  what is charted: "largest" (the largest piece) or
                     "efficiency" (global efficiency, mean 1/distance over pairs,
                     as a share of its starting value, at 40 points)
            second   true also charts the second-largest piece, dashed: it peaks
                     where the network breaks apart"""
        gr = g()
        nodes, adj = adjacency(gr)
        n = len(nodes)
        if n < 2:
            raise GuessError("robustness needs at least two nodes")
        if isinstance(orders, (str, Field)):
            orders = [orders]
        target = float(target)
        rng = _random.Random(seed)
        results, extra = {}, {}
        pairs = pairs_of(adj)
        es = None
        if edges:
            idx = {v: i for i, v in enumerate(nodes)}
            es = {}
            for e in gr._edges_list():
                a, b = idx[e._n1], idx[e._n2]
                if a != b:
                    es.setdefault((min(a, b), max(a, b)), e)
            if not pairs:
                raise GuessError("robustness(edges=true) needs edges")
        for o in orders:
            name = o.name if isinstance(o, Field) else str(o)
            key = "adaptive degree" if name == "adaptive" else name.lower()
            if edges:
                m = len(pairs)
                vals = None if key in ("random", "betweenness", "adaptive betweenness") else \
                    field_values(o, "edge", [es[p] for p in pairs])
                if vals is None and key not in ("random", "betweenness", "adaptive betweenness"):
                    raise GuessError(f"unknown link order {name!r}: random, betweenness, adaptive betweenness or an edge field")
                runs = [edge_curve(n, pairs, edge_order(key, n, adj, pairs, vals, seed + t))
                        for t in range(max(1, int(trials)) if key == "random" else 1)]
                pts = [(i / m, sum(r[i] for r in runs) / len(runs) / n) for i in range(m + 1)]
                results[name] = pts
                continue
            vals = None
            if key not in METHODS:
                vals = field_values(o, NODE, nodes)
                if vals is None:
                    raise GuessError(f"unknown order {name!r}: use random, degree, betweenness, adaptive, ci, "
                                     "corehd or a node field")
            reps = max(1, int(trials)) if key == "random" else 1
            runs = [complete(attack_order(key, n, adj, vals, 1, 2, seed + t), n) for t in range(reps)]
            if measure == "efficiency":
                pts_ = {}
                for order in runs:
                    for j in range(41):
                        r_ = round(j * n / 40)
                        alive = [True] * n
                        for v in order[:r_]:
                            alive[v] = False
                        pts_.setdefault(r_, []).append(efficiency(n, adj, alive, rng))
                pts = [(r_ / n, sum(v) / len(v)) for r_, v in sorted(pts_.items())]
                e0 = pts[0][1] or 1
                results[name] = [(x, y / e0) for x, y in pts]
                continue
            if measure != "largest":
                raise GuessError('measure= is "largest" or "efficiency"')
            bigs = [curves(n, adj, order) for order in runs]
            results[name] = [(i / n, sum(b[0][i] for b in bigs) / len(bigs) / n) for i in range(n + 1)]
            extra[name] = [(i / n, sum(b[1][i] for b in bigs) / len(bigs) / n) for i in range(n + 1)]
        if show:
            what = "links" if edges else "nodes"
            for k, v in results.items():
                below = next((x for x, y in v if y < target), 1.0)
                R = sum(y for _x, y in v[1:]) / max(1, len(v) - 1)
                cut = "half" if target == 0.5 else f"{target:.0%}"
                head = "efficiency" if measure == "efficiency" else "largest piece"
                print(f"{k:>12}: R = {R:.3f}; {head} below {cut} after removing {below:.0%} of {what}")
                if second and k in extra:
                    peak = max(extra[k], key=lambda p: p[1])
                    print(f"{'':>12}  the second-largest piece peaks at {peak[0]:.0%} removed: where it breaks apart")
            step = max(1, n // 200)
            series = {k: v[::step] + [v[-1]] for k, v in results.items()}
            dashed = []
            if second:
                for k, v in extra.items():
                    series[f"{k} (second)"] = v[::step] + [v[-1]]
                    dashed.append(f"{k} (second)")
            plot(series, "Robustness", f"share of {what} removed",
                 "efficiency / at the start" if measure == "efficiency" else "share in the largest piece", dashed)
        return results

    @cmd
    def overloadCascade(seeds=1, alpha=0.2, name="failed", show=True):
        """Runs a Motter-Lai cascade (2002), the model of blackouts in power grids:
        each node's load is its betweenness (how many shortest paths pass through
        it) and it can carry (1 + alpha) times its starting load. The seed nodes
        fail; loads are recomputed on what's left, and every node now over its
        capacity fails too, until none is. Returns {"failed": count, "share": of
        all nodes, "steps": , "largest": largest piece share left, "history":
        [(step, failed so far, largest share)]}. The graph isn't changed.
        Recomputing betweenness each step costs about n x m: up to a few thousand
        nodes.

        Arguments:
            seeds  the nodes that fail first, or a number to fail that many of
                   the most loaded (default 1)
            alpha  spare capacity, 0 or more (default 0.2)
            name   the node field for the step at which each node failed (0 =
                   the seeds; default failed)
            show   true prints each step and the outcome"""
        nodes, adj = adjacency(g())
        n = len(nodes)
        if n < 2:
            raise GuessError("overloadCascade needs at least two nodes")
        alpha = float(alpha)
        if alpha < 0:
            raise GuessError("overloadCascade: alpha (spare capacity) is 0 or more, e.g. 0.2")
        alive = [True] * n
        load = centrality("betweenness", n, adj, alive)
        cap = [(1 + alpha) * x for x in load]
        idx = {v: i for i, v in enumerate(nodes)}
        if isinstance(seeds, (int, float)) and not isinstance(seeds, bool):
            first = sorted(range(n), key=lambda i: (-load[i], i))[:max(1, int(seeds))]
        else:
            items = [seeds] if hasattr(seeds, "_id") else list(seeds)
            first = [idx[v] for v in items if v in idx]
            if not first:
                raise GuessError("overloadCascade: seeds are nodes, or how many of the most loaded to fail")
        when = {}
        wave, step = first, 0
        history = []
        while wave:
            check_time()
            for v in wave:
                alive[v] = False
                when[v] = step
            big, _ = largest_alive(n, adj, alive)
            history.append((step, len(when), round(big / n, 4)))
            if show:
                print(f"step {step}: {len(wave)} failed ({len(when)} in all); largest piece {big / n:.0%}")
            now = centrality("betweenness", n, adj, alive)
            wave = [i for i in range(n) if alive[i] and now[i] > cap[i] + 1e-9]
            step += 1
        f = g().addNodeField(str(getattr(name, "name", name)), INT, None)
        for v, s in when.items():
            f.set(nodes[v], s)
        out = {"failed": len(when), "share": round(len(when) / n, 4), "steps": step,
               "largest": history[-1][2], "history": history}
        if show:
            session.say((f"{len(when)} nodes failed", GSet([nodes[v] for v in when], "failed")),
                        f" ({len(when) / n:.0%}) in {step} steps; colorize({f.name}) shows when")
        return out

    @cmd
    def bootstrapPercolation(k=2, trials=10, seed=0, show=True):
        """Asks how much of the network ends up active when a random share f of the
        nodes starts active and any node with at least k active neighbors
        becomes active too, until nothing changes. Returns [(f, final active
        share)] for f from 0 to 1 in 40 steps: for k >= 2 the jump to (nearly)
        everything is sudden, a discontinuous transition (Artime et al. 2024,
        Fig. 1d). The graph isn't changed.

        Arguments:
            k       how many active neighbors make a node active (default 2)
            trials  how many random starts to average at each f (default 10)
            seed    random seed
            show    true charts the result"""
        nodes, adj = adjacency(g())
        n = len(nodes)
        if n == 0:
            raise GuessError("the graph has no nodes")
        k = int(k)
        rng = _random.Random(seed)
        out = []
        for j in range(41):
            f = j / 40
            tot = 0.0
            for _ in range(max(1, int(trials))):
                active = [False] * n
                for v in rng.sample(range(n), round(f * n)):
                    active[v] = True
                hits = [0] * n
                queue = [v for v in range(n) if active[v]]
                while queue:
                    v = queue.pop()
                    for w in adj[v]:
                        if not active[w]:
                            hits[w] += 1
                            if hits[w] >= k:
                                active[w] = True
                                queue.append(w)
                tot += sum(active) / n
            out.append((f, round(tot / max(1, int(trials)), 5)))
        if show:
            plot({f"k = {k}": out}, "Bootstrap percolation", "share active at the start", "share active at the end")
        return out

    @cmd
    def harden(swaps=1000, seed=0, show=True):
        """Rewires the network to survive attacks on its hubs better, keeping every
        node's degree (Schneider et al. 2011): it picks two edges a-b and c-d at
        random, tries a-d and c-b instead, and keeps the swap if the robustness R
        against a degree attack goes up. The result tends toward an "onion": hubs
        linked to each other, rings of lower degree around them. Returns
        {"before", "after", "accepted"}. Changes the graph's edges (undo() takes
        it back); swapped edges lose their field values. Direction is ignored.

        Arguments:
            swaps  how many swaps to try (default 1000)
            seed   random seed
            show   true prints R before and after"""
        gr = g()
        nodes, adj = adjacency(gr)
        n = len(nodes)
        edges = pairs_of(adj)
        if len(edges) < 2:
            raise GuessError("harden needs at least two edges")
        order = sorted(range(n), key=lambda i: (-len(adj[i]), i))     # swaps keep degrees: the attack order is fixed
        nb = [set(a) for a in adj]
        R0 = R = robustness_index(n, [sorted(s) for s in nb], order)
        rng = _random.Random(seed)
        accepted = 0
        for t in range(int(swaps)):
            if t % 50 == 0:
                check_time()
                progress(t, int(swaps), "swaps")
            i, j = rng.randrange(len(edges)), rng.randrange(len(edges))
            (a, b), (c, d) = edges[i], edges[j]
            if rng.random() < 0.5:
                c, d = d, c
            if len({a, b, c, d}) < 4 or d in nb[a] or b in nb[c]:
                continue
            for x, y in ((a, b), (c, d)):
                nb[x].discard(y)
                nb[y].discard(x)
            for x, y in ((a, d), (c, b)):
                nb[x].add(y)
                nb[y].add(x)
            R1 = robustness_index(n, [sorted(s) for s in nb], order)
            if R1 > R:
                R, accepted = R1, accepted + 1
                edges[i], edges[j] = (min(a, d), max(a, d)), (min(c, b), max(c, b))
            else:
                for x, y in ((a, d), (c, b)):
                    nb[x].discard(y)
                    nb[y].discard(x)
                for x, y in ((a, b), (c, d)):
                    nb[x].add(y)
                    nb[y].add(x)
        want = set(edges)
        have = {}
        idx = {v: k for k, v in enumerate(nodes)}
        for e in gr._edges_list():
            a, b = idx[e._n1], idx[e._n2]
            if a != b:
                have.setdefault((min(a, b), max(a, b)), []).append(e)
        gone = [e for p, es in have.items() if p not in want for e in es]
        gr.remove(gone)
        for p in want - set(have):
            gr.addEdge(nodes[p[0]], nodes[p[1]], False)
        if show:
            print(f"R against a degree attack: {R0:.3f} -> {R:.3f} ({accepted} of {int(swaps)} swaps kept)")
        return {"before": round(R0, 4), "after": round(R, 4), "accepted": accepted}


__all__ = ["install", "METHODS", "curves", "attack_order", "reinsert", "message_passing"]
