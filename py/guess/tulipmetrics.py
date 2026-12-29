"""Node and edge measures found in Tulip, written from the published methods:
Strahler numbers (Horton 1945, Strahler 1952; Auber 2002), second order
centrality (Kermarrec, Le Merrer, Sericola and Tredan 2011), DAG levels, the
edge strength of Auber, Chiricota, Jourdan and Melancon (2003) with the
clustering it gives, and convolution clustering of a numeric field (Melancon and
Sallaberry 2008).
"""
import math
from collections import deque

import numpy as np

from .algorithms import store_partition
from .model import DOUBLE, INT, NODE, GuessError, as_field, note
from .netops import _num
from .walks import MAX_DENSE, _components, _edges

MAX_THRESHOLDS = 200


def _neighbours(gr):
    """Node list, index and undirected neighbor sets (no self-loops, no duplicates)."""
    nodes = gr._nodes_list()
    idx = {n: i for i, n in enumerate(nodes)}
    adj = [set() for _ in nodes]
    for e in gr._edges_list():
        a, b = idx[e._n1], idx[e._n2]
        if a != b:
            adj[a].add(b)
            adj[b].add(a)
    return nodes, idx, adj


def _topological(gr):
    """(nodes, successor lists, topological order) when every edge is directed and
    there is no cycle (self-loops count as cycles); None otherwise."""
    nodes = gr._nodes_list()
    idx = {n: i for i, n in enumerate(nodes)}
    succ = [[] for _ in nodes]
    indeg = [0] * len(nodes)
    for e in gr._edges_list():
        if not e._directed:
            return None
        a, b = idx[e._n1], idx[e._n2]
        succ[a].append(b)
        indeg[b] += 1
    order = [i for i, d in enumerate(indeg) if d == 0]
    for i in order:                     # the list grows as nodes are freed (Kahn)
        for j in succ[i]:
            indeg[j] -= 1
            if indeg[j] == 0:
                order.append(j)
    return (nodes, succ, order) if len(order) == len(nodes) else None


def _horton(vals):
    """Horton-Strahler order of a node from its children's: 1 for a leaf, the
    largest child's when it is unique, one more when two children share it."""
    if not vals:
        return 1
    top = max(vals)
    return top + 1 if vals.count(top) > 1 else top


def _bfs(adj, start):
    """BFS from start: parent dict in visiting order."""
    parent = {start: None}
    q = deque([start])
    while q:
        x = q.popleft()
        for y in adj[x]:
            if y not in parent:
                parent[y] = x
                q.append(y)
    return parent


def _centre(adj, start):
    """The middle of a longest BFS path (double sweep): the center of a tree,
    a near-central node otherwise."""
    far = list(_bfs(adj, start))[-1]
    parent = _bfs(adj, far)
    path = [list(parent)[-1]]
    while parent[path[-1]] is not None:
        path.append(parent[path[-1]])
    return path[len(path) // 2]


def edge_strengths(adj, pairs):
    """Auber et al. (2003) strength of each undirected pair (u, v): with W the
    common neighbors and Mu, Mv the other neighbors of u and of v,
    |W| / (|Mu| + |Mv| + |W|)  (3-cycles through the edge)
    + the edge densities between Mu and Mv, Mu and W, Mv and W, and within W
    (4-cycles through the edge)."""
    def links(A, B):
        return sum(len(adj[x] & B) for x in A)

    def dens(k, size):
        return k / size if size else 0.0
    out = []
    for u, v in pairs:
        W = adj[u] & adj[v]
        Mu, Mv = adj[u] - W - {v}, adj[v] - W - {u}
        g3 = dens(len(W), len(Mu) + len(Mv) + len(W))
        g4 = (dens(links(Mu, Mv), len(Mu) * len(Mv)) + dens(links(Mu, W), len(Mu) * len(W))
              + dens(links(Mv, W), len(Mv) * len(W)) + dens(links(W, W) / 2, len(W) * (len(W) - 1) / 2))
        out.append(g3 + g4)
    return np.array(out, dtype=float)


def _modularity(lab, a, b, deg, m):
    D = np.bincount(lab, deg)
    return float((lab[a] == lab[b]).sum() / m - (D @ D) / (4 * m * m))


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def g():
        return session.graph

    def fname(name):
        return str(getattr(name, "name", name))

    @cmd
    def strahler(root=None, name="strahler_number"):
        """Give each node its Strahler number, how branched the part of
        the graph hanging below it is (Horton 1945, Strahler 1952): a leaf is 1, a
        node takes its largest child's number, plus one when two children share
        that largest number. Big numbers mark the trunk, small ones twigs, so it
        is a good size or color for exploring big trees (Auber 2002). On a
        directed acyclic graph the children are a node's successors. Any other
        graph is read as a tree: a breadth-first spanning tree of each connected
        part; edges outside that tree are ignored. Returns the field.

        Arguments:
            root  the node to root the spanning tree at (default: the middle
                  of each part's longest shortest path, the center for a
                  tree); not used on a directed acyclic graph
            name  name of the node field to write"""
        gr = g()
        f = gr.addNodeField(fname(name), INT, None)
        dag = _topological(gr) if gr._edges_list() else None
        if dag:
            nodes, succ, order = dag
            val = [0] * len(nodes)
            for i in reversed(order):
                val[i] = _horton([val[j] for j in set(succ[i])])
            print(f"{f.name}: Strahler numbers along the edge directions (the graph is a DAG)")
        else:
            nodes, idx, adj = _neighbours(gr)
            if isinstance(root, str):
                root = gr._nodes.get(root, root)
            if root is not None and root not in idx:
                raise GuessError(f"strahler: root should be a node, got {root!r}")
            val = [0] * len(nodes)
            seen = set()
            for start in ([idx[root]] if root is not None else []) + list(range(len(nodes))):
                if start in seen:
                    continue
                r = start if root is not None and start == idx[root] else _centre(adj, start)
                parent = _bfs(adj, r)
                seen.update(parent)
                kids = {x: [] for x in parent}
                for x, p in parent.items():
                    if p is not None:
                        kids[p].append(x)
                for x in reversed(list(parent)):    # children before parents
                    val[x] = _horton([val[c] for c in kids[x]])
            print(f"{f.name}: Strahler numbers on a breadth-first spanning tree of each part")
        for n, v in zip(nodes, val):
            f.set(n, v)
        return f

    @cmd
    def dagLevel(name="dag_level"):
        """Give each node of a directed acyclic graph its level: 0 for a
        source (no incoming edges), otherwise one more than the highest level
        among the nodes with an edge into it, i.e. the length of the longest path
        reaching it. Useful as a layer for hierarchical drawings. Raises an
        error when an edge is undirected or the graph has a cycle. Returns
        the field.

        Arguments:
            name  name of the node field to write"""
        gr = g()
        dag = _topological(gr)
        if dag is None:
            if any(not e._directed for e in gr._edges_list()):
                raise GuessError("dagLevel needs every edge to be directed")
            raise GuessError("dagLevel: the graph has a cycle, so it isn't a DAG")
        nodes, succ, order = dag
        lev = [0] * len(nodes)
        for i in order:
            for j in succ[i]:
                lev[j] = max(lev[j], lev[i] + 1)
        f = gr.addNodeField(fname(name), INT, None)
        for n, v in zip(nodes, lev):
            f.set(n, v)
        return f

    @cmd
    def secondOrderCentrality(weight="weight", name="second_order"):
        """Rate nodes by how regularly a random walker
        comes back to them (Kermarrec, Le Merrer, Sericola and Tredan 2011): each
        node gets self-loops weighing (largest degree - its degree) so the walk
        visits every node equally often in the long run, and the score is the
        standard deviation of the time between visits. LOWER means MORE central:
        a walker returns to a central node at steady intervals, to a peripheral
        one in bursts. Computed exactly from the walk's fundamental matrix,
        separately for each connected part (scores compare only within a part;
        a lone node gets 0), up to MAX_DENSE nodes per part. Directions are
        ignored. Returns the field.

        Arguments:
            weight  name of the edge field holding edge weights
            name    name of the node field to write"""
        nodes, idx, I, J, W = _edges(g(), weight)
        comp = _components(len(nodes), I, J)
        big = np.bincount(comp).max() if len(nodes) else 0
        if big > MAX_DENSE:
            raise GuessError(f"secondOrderCentrality handles up to {MAX_DENSE} connected nodes "
                             f"(the largest part has {big}); try it on a subgraph")
        out = np.zeros(len(nodes))
        for c in np.unique(comp):
            members = np.flatnonzero(comp == c)
            n = len(members)
            if n == 1:
                continue
            pos = np.full(len(nodes), -1)
            pos[members] = np.arange(n)
            keep = pos[I] >= 0
            A = np.zeros((n, n))
            np.add.at(A, (pos[I[keep]], pos[J[keep]]), W[keep])
            deg = A.sum(1)
            P = (A + np.diag(deg.max() - deg)) / deg.max()      # doubly stochastic: uniform stationary walk
            Z = np.linalg.inv(np.eye(n) - P + 1.0 / n)          # fundamental matrix
            # mean first passage k -> j is n (Z_jj - Z_kj); the return time to j is n
            S = n * (n * Z.diagonal() - Z.sum(0)) + n
            out[members] = np.sqrt(np.maximum(2 * S - n * (n + 1), 0))
        f = g().addNodeField(fname(name), DOUBLE, None)
        for nd, v in zip(nodes, out.tolist()):
            f.set(nd, round(v, 6))
        print(f"{f.name}: lower = more central")
        return f

    def pairs_and_strengths():
        nodes, idx, adj = _neighbours(g())
        pairs = sorted({(min(a, b), max(a, b)) for a in range(len(nodes)) for b in adj[a]})
        return nodes, idx, adj, pairs, edge_strengths(adj, pairs)

    @cmd
    def edgeStrength(name="edge_strength"):
        """Measure how embedded each edge is in its neighborhood
        (Auber, Chiricota, Jourdan and Melancon 2003): it counts the triangles
        and squares through the edge, relative to how many there could be. Edges
        inside dense groups score high; a bridge between groups scores 0, so
        hiding or cutting weak edges reveals the groups (see strengthClusters).
        Directions are ignored. Returns the field.

        Arguments:
            name  name of the edge field to write"""
        nodes, idx, adj, pairs, s = pairs_and_strengths()
        at = dict(zip(pairs, s.tolist()))
        f = g().addEdgeField(fname(name), DOUBLE, None)
        for e in g()._edges_list():
            a, b = idx[e._n1], idx[e._n2]
            f.set(e, None if a == b else round(at[(min(a, b), max(a, b))], 6))
        return f

    @cmd
    def strengthClusters(name="strength_class"):
        """Find groups by cutting weak edges (Auber, Chiricota,
        Jourdan and Melancon 2003): edges are ranked by edgeStrength, every edge
        weaker than a threshold is dropped, and the connected parts that remain
        are the clusters. The threshold is the one giving the highest
        modularity (the paper uses the MQ measure; modularity is the usual
        score elsewhere in GUESS). Stores the cluster number (0 = largest) and
        returns the clusters.

        Arguments:
            name  name of the node field to write"""
        nodes, idx, adj, pairs, s = pairs_and_strengths()
        n = len(nodes)
        if not n:
            raise GuessError("the graph is empty")
        best = (0.0, np.arange(n), math.inf)
        if pairs:
            a, b = np.array(pairs).T
            m = len(pairs)
            deg = np.bincount(np.concatenate([a, b]), minlength=n).astype(float)
            best = (_modularity(best[1], a, b, deg, m), best[1], math.inf)
            order = np.argsort(-s, kind="stable")
            # a checkpoint after each run of equal strengths
            ends = np.flatnonzero(np.r_[s[order][1:] != s[order][:-1], True]) + 1
            # shortcut: tries at most MAX_THRESHOLDS cuts; scan every one if a finer optimum matters
            if len(ends) > MAX_THRESHOLDS:
                ends = ends[np.linspace(0, len(ends) - 1, MAX_THRESHOLDS).round().astype(int)]
            parent = list(range(n))

            def find(x):
                while parent[x] != x:
                    parent[x] = parent[parent[x]]
                    x = parent[x]
                return x
            done = 0
            for end in ends:
                for k in order[done:end].tolist():
                    ra, rb = find(int(a[k])), find(int(b[k]))
                    if ra != rb:
                        parent[ra] = rb
                done = end
                lab = np.array([find(x) for x in range(n)])
                q = _modularity(lab, a, b, deg, m)
                if q > best[0] + 1e-12:
                    best = (q, lab, float(s[order[end - 1]]))
        q, lab, t = best
        groups = {}
        for i, c in enumerate(lab.tolist()):
            groups.setdefault(c, []).append(nodes[i])
        out = store_partition(g(), groups.values(), name, "cluster")
        cut = "no edge cut" if t == math.inf else f"edges with strength below {t:.4g} cut"
        note(f"modularity {q:.4f}: {len(out)} clusters in {fname(name)} ({cut})")
        return out

    @cmd
    def convolutionClusters(field, width=None, name="convolution_class"):
        """Split nodes into classes by the values of a numeric node field
        (Melancon and Sallaberry 2008): the values are histogrammed, the
        histogram is smoothed with a Gaussian, and it is cut at the valleys (local minima) of the
        smoothed curve; nodes between two cuts share a class. Try
        plotHistogram(field) to see the valleys. Nodes without a number get -1.
        Stores the class (0 = largest) and returns the classes.

        Arguments:
            field  the numeric node field to split by
            width  the Gaussian's standard deviation (default: Silverman's
                   rule of thumb); smaller gives more classes
            name   name of the node field to write

        Example: convolutionClusters(pagerank)"""
        f = as_field(g(), field, "convolutionClusters", (NODE,))
        nodes, x = [], []
        for nd in g()._nodes_list():
            v = _num(f.get(nd), None)
            if v is not None:
                nodes.append(nd)
                x.append(v)
        if not x:
            raise GuessError(f"no node has a number in {f.name}")
        x = np.array(x)
        lo, hi = float(x.min()), float(x.max())
        if width is None:
            sd = x.std()
            iqr = np.subtract(*np.percentile(x, [75, 25]))
            width = 0.9 * (min(sd, iqr / 1.34) or sd) * len(x) ** -0.2
        width = float(width)
        cuts = []
        if hi > lo and width > 0:
            bins = 512
            hist, edges = np.histogram(x, bins, (lo, hi))
            sigma = width / (edges[1] - edges[0])
            r = int(min(math.ceil(3 * sigma), 4 * bins))
            kern = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
            sm = np.convolve(hist, kern)[r:r + bins]
            sm = np.round(sm / sm.max(), 9)          # float noise would make false valleys
            d = np.sign(np.diff(sm))
            nz = np.flatnonzero(d)
            for p, q in zip(nz[:-1], nz[1:]):
                if d[p] < 0 < d[q]:                  # a valley floor spans bins p+1 .. q
                    cuts.append(float((edges[p + 1] + edges[q + 1]) / 2))
        cls = np.searchsorted(cuts, x)
        groups = {}
        for nd, c in zip(nodes, cls.tolist()):
            groups.setdefault(c, []).append(nd)
        out = store_partition(g(), groups.values(), name, "class")
        at = ", ".join(f"{c:.4g}" for c in cuts) or "nowhere"
        note(f"{len(out)} classes in {fname(name)}: {f.name} cut at {at} (width {width:.4g})")
        return out
