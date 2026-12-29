"""Graph tests: yes/no questions about the whole graph.

    isSimple(); isConnected(); isAcyclic(); isTree()
    nodeConnectivity(); edgeConnectivity(); isIsomorphic("other graph"); wlColors()
    isBiconnected(); isTriconnected(); isPlanar(); isOuterplanar()
    graphTests()                       all of them in one table

Every node and edge counts, hidden or not, and (except in isSimple and
isAcyclic) direction is ignored. Plain Python, except isIsomorphic and the
connectivity counts (igraph, or networkx without it).
"""
from collections import defaultdict, deque

from .model import INT, GSet, GuessError, Node


def _simple(gr):
    """Node list and undirected simple adjacency (sets of indices; loops and
    parallel edges dropped)."""
    nodes = gr._nodes_list()
    idx = {n: i for i, n in enumerate(nodes)}
    adj = [set() for _ in nodes]
    for e in gr._edges_list():
        a, b = idx[e._n1], idx[e._n2]
        if a != b:
            adj[a].add(b)
            adj[b].add(a)
    return nodes, adj


def _components(adj, skip=-1):
    """Number of connected components (ignoring vertex skip)."""
    seen = [False] * len(adj)
    if 0 <= skip:
        seen[skip] = True
    k = 0
    for s in range(len(adj)):
        if seen[s]:
            continue
        k += 1
        seen[s] = True
        q = [s]
        while q:
            for w in adj[q.pop()]:
                if not seen[w]:
                    seen[w] = True
                    q.append(w)
    return k


def _cut_vertices(adj, skip=-1):
    """Articulation points (Hopcroft-Tarjan lowpoints, iterative), ignoring vertex skip."""
    n = len(adj)
    disc, low, cut = [-1] * n, [0] * n, set()
    t = 0
    for root in range(n):
        if root == skip or disc[root] >= 0:
            continue
        disc[root] = low[root] = t
        t += 1
        children = 0
        stack = [(root, -1, iter(adj[root]))]
        while stack:
            v, parent, it = stack[-1]
            for w in it:
                if w == skip:
                    continue
                if disc[w] < 0:
                    disc[w] = low[w] = t
                    t += 1
                    stack.append((w, v, iter(adj[w])))
                    break
                if w != parent:
                    low[v] = min(low[v], disc[w])
            else:
                stack.pop()
                if parent >= 0:
                    low[parent] = min(low[parent], low[v])
                    if parent == root:
                        children += 1
                    elif low[v] >= disc[parent]:
                        cut.add(parent)
        if children > 1:
            cut.add(root)
    return cut


def _biconnected(adj, skip=-1):
    n = len(adj) - (skip >= 0)
    return n >= 2 and _components(adj, skip) == 1 and not _cut_vertices(adj, skip)


def _triconnected(adj):
    # shortcut: removes each vertex and retests biconnectivity, O(n*(n+m));
    # use SPQR trees (Hopcroft-Tarjan) if big graphs need it. igraph's C code
    # does each test when it is loaded (4x); its vertex_connectivity is far slower.
    n = len(adj)
    if n < 4 or min(len(a) for a in adj) < 3 or not _biconnected(adj):
        return False
    from . import igr
    if igr.module() is not None:
        H = igr.module().Graph(n=n, edges=[(v, w) for v in range(n) for w in adj[v] if v < w])
        for v in range(n):
            K = H.copy()
            K.delete_vertices(v)
            if not K.is_connected() or K.articulation_points():
                return False
        return True
    return all(_biconnected(adj, v) for v in range(n))


# ---- Left-Right planarity test ----------------------------------------------
# Ported from NetworkX (networkx/algorithms/planarity.py, iterative LRPlanarity,
# BSD license), after Brandes, "The Left-Right Planarity Test" (2009). Only the
# test is kept; the embedding phase is dropped.

class _Interval:
    __slots__ = ("low", "high")

    def __init__(self, low=None, high=None):
        self.low, self.high = low, high

    def empty(self):
        return self.low is None and self.high is None

    def copy(self):
        return _Interval(self.low, self.high)

    def conflicting(self, b, lowpt):
        return not self.empty() and lowpt[self.high] > lowpt[b]


class _Pair:
    __slots__ = ("left", "right")

    def __init__(self, left=None, right=None):
        self.left = left or _Interval()
        self.right = right or _Interval()

    def swap(self):
        self.left, self.right = self.right, self.left

    def lowest(self, lowpt):
        if self.left.empty():
            return lowpt[self.right.low]
        if self.right.empty():
            return lowpt[self.left.low]
        return min(lowpt[self.left.low], lowpt[self.right.low])


def _planar(adj):
    """LR planarity test on a simple undirected graph given as adjacency sets."""
    n = len(adj)
    m = sum(len(a) for a in adj) // 2
    if n > 2 and m > 3 * n - 6:
        return False
    height = [None] * n
    parent_edge = [None] * n
    lowpt, lowpt2, nesting = {}, {}, {}
    out = [[] for _ in range(n)]          # the DFS orientation
    oriented = set()
    roots = []
    adjs = [list(a) for a in adj]

    # orientation: DFS, lowpoints and nesting depths
    for root in range(n):
        if height[root] is not None:
            continue
        height[root] = 0
        roots.append(root)
        ind = defaultdict(int)
        skip_init = set()
        stack = [root]
        while stack:
            v = stack.pop()
            e = parent_edge[v]
            for w in adjs[v][ind[v]:]:
                vw = (v, w)
                if vw not in skip_init:
                    if vw in oriented or (w, v) in oriented:
                        ind[v] += 1
                        continue
                    oriented.add(vw)
                    out[v].append(w)
                    lowpt[vw] = lowpt2[vw] = height[v]
                    if height[w] is None:          # tree edge
                        parent_edge[w] = vw
                        height[w] = height[v] + 1
                        stack += [v, w]
                        skip_init.add(vw)
                        break
                    lowpt[vw] = height[w]          # back edge
                nesting[vw] = 2 * lowpt[vw] + (lowpt2[vw] < height[v])
                if e is not None:
                    if lowpt[vw] < lowpt[e]:
                        lowpt2[e] = min(lowpt[e], lowpt2[vw])
                        lowpt[e] = lowpt[vw]
                    elif lowpt[vw] > lowpt[e]:
                        lowpt2[e] = min(lowpt2[e], lowpt[vw])
                    else:
                        lowpt2[e] = min(lowpt2[e], lowpt2[vw])
                ind[v] += 1

    ordered = [sorted(out[v], key=lambda w, v=v: nesting[(v, w)]) for v in range(n)]
    ref = defaultdict(lambda: None)
    S, stack_bottom, lowpt_edge = [], {}, {}

    def top():
        return S[-1] if S else None

    def add_constraints(ei, e):
        P = _Pair()
        while True:                        # merge return edges of ei into P.right
            Q = S.pop()
            if not Q.left.empty():
                Q.swap()
            if not Q.left.empty():
                return False
            if lowpt[Q.right.low] > lowpt[e]:
                if P.right.empty():
                    P.right = Q.right.copy()
                else:
                    ref[P.right.low] = Q.right.high
                P.right.low = Q.right.low
            else:
                ref[Q.right.low] = lowpt_edge[e]
            if top() is stack_bottom[ei]:
                break
        # merge conflicting return edges of earlier siblings into P.left
        while S and (S[-1].left.conflicting(ei, lowpt) or S[-1].right.conflicting(ei, lowpt)):
            Q = S.pop()
            if Q.right.conflicting(ei, lowpt):
                Q.swap()
            if Q.right.conflicting(ei, lowpt):
                return False
            ref[P.right.low] = Q.right.high
            if Q.right.low is not None:
                P.right.low = Q.right.low
            if P.left.empty():
                P.left = Q.left.copy()
            else:
                ref[P.left.low] = Q.left.high
            P.left.low = Q.left.low
        if not (P.left.empty() and P.right.empty()):
            S.append(P)
        return True

    def remove_back_edges(e):
        u = e[0]
        while S and S[-1].lowest(lowpt) == height[u]:
            S.pop()
        if S:
            P = S.pop()
            while P.left.high is not None and P.left.high[1] == u:
                P.left.high = ref[P.left.high]
            if P.left.high is None and P.left.low is not None:
                ref[P.left.low] = P.right.low
                P.left.low = None
            while P.right.high is not None and P.right.high[1] == u:
                P.right.high = ref[P.right.high]
            if P.right.high is None and P.right.low is not None:
                ref[P.right.low] = P.left.low
                P.right.low = None
            S.append(P)
        if lowpt[e] < height[u]:           # e has a return edge
            hl, hr = S[-1].left.high, S[-1].right.high
            ref[e] = hl if hl is not None and (hr is None or lowpt[hl] > lowpt[hr]) else hr

    # testing
    for root in roots:
        ind = defaultdict(int)
        skip_init = set()
        stack = [root]
        while stack:
            v = stack.pop()
            e = parent_edge[v]
            skip_final = False
            for w in ordered[v][ind[v]:]:
                ei = (v, w)
                if ei not in skip_init:
                    stack_bottom[ei] = top()
                    if ei == parent_edge[w]:       # tree edge
                        stack += [v, w]
                        skip_init.add(ei)
                        skip_final = True
                        break
                    lowpt_edge[ei] = ei            # back edge
                    S.append(_Pair(right=_Interval(ei, ei)))
                if lowpt[ei] < height[v]:
                    if w == ordered[v][0]:
                        lowpt_edge[e] = lowpt_edge[ei]
                    elif not add_constraints(ei, e):
                        return False
                ind[v] += 1
            if not skip_final and e is not None:
                remove_back_edges(e)
    return True


def _outerplanar(adj):
    n = len(adj)
    if n >= 2 and sum(len(a) for a in adj) // 2 > 2 * n - 3:
        return False
    # outerplanar iff planar once an extra vertex is joined to every node
    return _planar([a | {n} for a in adj] + [set(range(n))])


def _loops_and_parallels(gr):
    """Self-loops, and edges that repeat an earlier edge's pair (an undirected
    edge repeats either direction; a->b and b->a are not parallel)."""
    loops, para, seen = [], [], set()
    for e in gr._edges_list():
        a, b = e._n1, e._n2
        if a is b:
            loops.append(e)
            continue
        keys = [(a, b)] if e._directed else [(a, b), (b, a)]
        if any(k in seen for k in keys) or (e._directed and frozenset((a, b)) in seen):
            para.append(e)
        seen.update(keys)
        if not e._directed:
            seen.add(frozenset((a, b)))
    return loops, para


def _directed_cycle_free(gr):
    """Kahn's algorithm over the directed edges only."""
    indeg, succ = defaultdict(int), defaultdict(list)
    for e in gr._edges_list():
        if e._directed:
            succ[e._n1].append(e._n2)
            indeg[e._n2] += 1
    q = deque(n for n in gr._nodes_list() if not indeg[n])
    done = 0
    while q:
        v = q.popleft()
        done += 1
        for w in succ[v]:
            indeg[w] -= 1
            if not indeg[w]:
                q.append(w)
    return done == len(gr._nodes)


def _add(G, a, b, directed):
    """Edge a-b into a simple networkx graph (an undirected one in a digraph goes both ways)."""
    if a == b:
        return
    G.add_edge(a, b)
    if G.is_directed() and not directed:
        G.add_edge(b, a)


def _connectivity(gr, kind):
    """Node or edge connectivity, by igraph when it is loaded, else networkx."""
    from . import igr
    if len(gr._nodes) < 2:
        return 0
    if igr.module() is not None:
        G = igr.IG(gr, directed=None).G
        return int(G.vertex_connectivity(checks=True) if kind == "node" else G.edge_connectivity())
    from .algorithms import to_networkx
    import networkx as nx
    G = to_networkx(gr)
    G.remove_edges_from(list(nx.selfloop_edges(G)))
    return int(nx.node_connectivity(G) if kind == "node" else nx.edge_connectivity(G))


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def g():
        return session.graph

    @cmd
    def isSimple():
        """isSimple() is True when the graph has no self-loops and no parallel
        edges (two edges joining the same pair; a -> b with b -> a is fine)."""
        loops, para = _loops_and_parallels(g())
        return not loops and not para

    @cmd
    def isConnected(mode="weak"):
        """isConnected() is True when every node can reach every other, ignoring
        direction (weakly connected). An empty graph is not connected.

        Arguments:
            mode  "weak" (default) ignores direction; "strong" follows it:
                  every node reaches every other along directed edges
                  (undirected edges go both ways), as R's
                  is_connected(g, mode="strong")"""
        if str(mode).lower() == "strong":
            from .analysis import _components as comps
            gr = g()
            return bool(gr._nodes) and set(comps(gr, strong=True)[0].values()) == {0}
        if str(mode).lower() != "weak":
            raise GuessError('isConnected: mode is "weak" or "strong"')
        nodes, adj = _simple(g())
        return bool(nodes) and _components(adj) == 1

    @cmd
    def nodeConnectivity(source=None, target=None):
        """The fewest nodes whose removal disconnects the graph (R's
        vertex_connectivity; 0 if it is already disconnected, n - 1 for a
        complete graph). Follows edge direction when there is any. With two
        nodes: the most paths from source to target that share no node
        but the ends (R's vertex_disjoint_paths; a direct edge counts as one
        path). maxFlow counts edge-disjoint paths instead.

        Arguments:
            source  a node: count paths from it (give target too)
            target  the node the paths end at

        Example: nodeConnectivity(v1, v9)"""
        if source is None and target is None:
            return _connectivity(g(), "node")
        import networkx as nx
        from .algorithms import to_networkx
        ends = []
        for x in (source, target):
            x = g()._nodes.get(x) if isinstance(x, str) else x
            if not isinstance(x, Node) or g()._nodes.get(x._name) is not x:
                raise GuessError("nodeConnectivity needs two nodes of this graph, e.g. nodeConnectivity(v1, v9)")
            ends.append(x)
        if ends[0] is ends[1]:
            raise GuessError("nodeConnectivity: source and target should be different nodes")
        G = to_networkx(g())
        G.remove_edges_from(list(nx.selfloop_edges(G)))
        return int(nx.node_connectivity(G, ends[0], ends[1]))

    @cmd
    def edgeConnectivity():
        """The fewest edges whose removal disconnects the graph (R's
        edge_connectivity; 0 if it is already disconnected; parallel edges
        count once). Follows edge direction when there is any."""
        return _connectivity(g(), "edge")

    @cmd
    def isIsomorphic(other):
        """isIsomorphic("g2") is True when this graph and another of this
        session have the same shape: the nodes of one can be renamed to give
        exactly the edges of the other (R's isomorphic). Fields, self-loops
        and repeated edges are ignored; direction counts.

        Arguments:
            other  the other graph's name (see graphNames())"""
        import networkx as nx
        from . import igr
        ws = getattr(session, "workspaces", None)
        other = str(other)
        if ws is None or other not in ws["stored"]:
            names = list(ws["stored"]) if ws else []
            raise GuessError(f"no other graph {other!r} (graphs: {', '.join(map(repr, names)) or 'only this one'})")
        data = ws["stored"][other]
        A = nx.Graph() if not any(e._directed for e in g()._edges_list()) else nx.DiGraph()
        A.add_nodes_from(n._id for n in g()._nodes_list())
        for e in g()._edges_list():
            _add(A, e._n1._id, e._n2._id, e._directed)
        alive = [i for i, x in enumerate(data["nodes"]) if x.get("alive", True)]
        es = [x for x in data["edges"] if x.get("alive", True) and data["nodes"][x["s"]].get("alive", True)
              and data["nodes"][x["t"]].get("alive", True)]
        B = nx.DiGraph() if any(x["d"] for x in es) else nx.Graph()
        B.add_nodes_from(alive)
        for x in es:
            _add(B, x["s"], x["t"], x["d"])
        if A.is_directed() != B.is_directed() or A.number_of_nodes() != B.number_of_nodes() \
                or A.number_of_edges() != B.number_of_edges():
            return False
        if igr.module() is None:
            return nx.is_isomorphic(A, B)
        return igr._from_nx(A)[1].isomorphic(igr._from_nx(B)[1])

    @cmd
    def wlColors(iterations=3, name="wl_class"):
        """Colors the nodes by Weisfeiler-Lehman refinement: every node
        starts with its degree as its color, then, each round, takes a new
        color for its color together with its neighbors' colors. Two nodes
        get different colors when their neighborhoods up to `iterations`
        steps out differ, so nodes with the same color play the same part as
        far as that test can tell (networkx's
        weisfeiler_lehman_subgraph_hashes, as classes). Two graphs whose
        color counts differ can't be isomorphic. Direction is ignored.
        Returns the field (color 0 is the most common).

        Arguments:
            iterations  how many rounds of refinement
            name        node field the colors are stored in

        Example: wlColors()"""
        nodes, adj = _simple(g())
        col = [len(a) for a in adj]
        for _ in range(int(iterations)):
            sig = [(col[i], tuple(sorted(col[j] for j in adj[i]))) for i in range(len(nodes))]
            ids = {s: k for k, s in enumerate(sorted(set(sig)))}
            col = [ids[s] for s in sig]
        count = defaultdict(int)
        for c in col:
            count[c] += 1
        rank = {c: k for k, c in enumerate(sorted(count, key=lambda c: (-count[c], c)))}
        f = g().addNodeField(str(getattr(name, "name", name)), INT, 0)
        f.categorical = True
        for n, c in zip(nodes, col):
            f.set(n, rank[c])
        print(f"{f.name}: {len(count)} colors after {int(iterations)} rounds")
        return f

    @cmd
    def isAcyclic():
        """isAcyclic() is True when there is no cycle. With directed edges it
        follows only the directed edges (no directed cycle: a DAG; undirected
        edges are ignored, as in feedbackEdges()); with only undirected edges it
        means a forest (no cycle, self-loop or parallel edge)."""
        gr = g()
        if any(e._directed for e in gr._edges_list()):
            return _directed_cycle_free(gr)
        nodes, adj = _simple(gr)
        return len(gr._edges) == len(nodes) - _components(adj)

    @cmd
    def isTree():
        """isTree() is True when the graph, ignoring direction, is connected with
        one edge fewer than nodes (so no cycles)."""
        gr = g()
        return isConnected() and len(gr._edges) == len(gr._nodes) - 1

    @cmd
    def isBiconnected():
        """isBiconnected() is True when the graph is connected and stays connected
        after removing any one node (no cutNodes(); direction ignored). A single
        edge counts; a lone node does not."""
        return _biconnected(_simple(g())[1])

    @cmd
    def isTriconnected():
        """isTriconnected() is True when the graph has at least 4 nodes and stays
        connected after removing any two (direction ignored): K4 is, a cycle is
        not. Tries removing each node in turn, so time grows with nodes times
        edges; fine for thousands of nodes."""
        return _triconnected(_simple(g())[1])

    @cmd
    def isPlanar():
        """isPlanar() is True when the graph can be drawn in the plane with no
        edges crossing (direction, self-loops and parallel edges ignored). Uses
        the Left-Right planarity test; K5 and K3,3 are not planar."""
        return _planar(_simple(g())[1])

    @cmd
    def isOuterplanar():
        """isOuterplanar() is True when the graph can be drawn with no crossings
        and every node on the outer face, e.g. with all nodes on a circle and
        edges inside it: a cycle is, K4 is not."""
        return _outerplanar(_simple(g())[1])

    @cmd
    def graphTests():
        """graphTests() prints every test (simple, connected, acyclic, tree,
        biconnected, triconnected, planar, outerplanar) as one yes/no table, with
        the counts behind them; point at a count to see those nodes or edges."""
        gr = g()
        nodes, adj = _simple(gr)
        loops, para = _loops_and_parallels(gr)
        ncomp = _components(adj)
        cuts = _cut_vertices(adj)
        cut_nodes = GSet(sorted((nodes[i] for i in cuts), key=lambda n: n._id), "cut nodes")
        yn = {True: "yes", False: "no"}
        directed = any(e._directed for e in gr._edges_list())
        bic = len(nodes) >= 2 and ncomp == 1 and not cuts
        # shortcut: triconnectivity is O(n*m); skipped on big graphs, run isTriconnected() to force it
        tri = "skipped (large graph)" if len(nodes) * len(gr._edges) > 5e7 else yn[_triconnected(adj)]
        rows = [
            ["simple", yn[not loops and not para],
             (f"{len(loops)} self-loops, {len(para)} parallel edges", loops + para)],
            ["connected", yn[bool(nodes) and ncomp == 1], f"{ncomp} components"],
            ["acyclic", yn[isAcyclic()], "yes means a DAG (no directed cycle)" if directed else "yes means a forest"],
            ["tree", yn[isTree()], f"{len(gr._nodes)} nodes, {len(gr._edges)} edges"],
            ["biconnected", yn[bic], (f"{len(cuts)} cut nodes", cut_nodes)],
            ["triconnected", tri, ""],
            ["planar", yn[_planar(adj)], ""],
            ["outerplanar", yn[_outerplanar(adj)], ""],
        ]
        session.say_table(["test", "result", "detail"], rows, ann="graph tests")
