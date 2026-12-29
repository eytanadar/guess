"""Local communities, motif census and key players, ported from SNAP
(BSD-3, Copyright (c) 2007-2019 Jure Leskovec): TLocClust (ncp.cpp),
MAPPR (localmotifcluster.h) and MaxCPGreedyBetter (centr.h).

- Andersen, Chung and Lang, "Local graph partitioning using PageRank
  vectors", FOCS 2006 (approximate personalized PageRank, conductance sweep).
- Leskovec, Lang, Dasgupta and Mahoney, "Community structure in large
  networks", Internet Mathematics 2009 (the network community profile).
- Yin, Benson, Leskovec and Gleich, "Local higher-order graph clustering",
  KDD 2017 (MAPPR: triangle-weighted PageRank and motif conductance).
- Milo et al., "Network motifs: simple building blocks of complex networks",
  Science 2002; Wernicke, "Efficient detection of network motifs", 2006 (ESU).
- Borgatti, "Identifying sets of key players in a social network",
  Computational and Mathematical Organization Theory 2006.
"""
import heapq
import math
import random
from collections import defaultdict

import numpy as np

from .model import GSet, GuessError, Node, elements_of, progress_range

# undirected igraph isoclass ids -> names (Graph.Isoclass(k, i))
MOTIF_NAMES = {3: {2: "open triad (path)", 3: "triangle"},
               4: {4: "star", 6: "path", 7: "tailed triangle (paw)", 8: "cycle (square)", 9: "diamond", 10: "clique"}}
LINK_LIMIT = 200_000      # enumerate motif instances (to link counts to nodes) only up to this many
CLOSENESS_MAX = 5000      # keyPlayers(goal="closeness") keeps an n x n distance matrix


def _simple(graph):
    """Nodes, and undirected neighbor weights (parallel edges merged, loops dropped)."""
    nodes = graph._nodes_list()
    idx = {n._id: i for i, n in enumerate(nodes)}
    adj = [dict() for _ in nodes]
    for e in graph._edges_list():
        a, b = idx[e._n1._id], idx[e._n2._id]
        if a != b:
            adj[a][b] = adj[b][a] = 1.0
    return nodes, idx, adj


def _triangle_weights(adj):
    """Each edge weighted by the triangles it is in; edges in none are dropped."""
    out = [dict() for _ in adj]
    for a, nb in enumerate(adj):
        for b in nb:
            if a < b:
                t = len(nb.keys() & adj[b].keys())
                if t:
                    out[a][b] = out[b][a] = float(t)
    return out


def approx_ppr(adj, seeds, alpha, eps, deg=None):
    """Andersen-Chung-Lang push for the lazy walk (as SNAP's TLocClust):
    p approximates personalized PageRank from the seeds with residual r[u] < eps*d(u).
    deg: the weighted degrees, when calling many times on one graph."""
    deg = [sum(nb.values()) for nb in adj] if deg is None else deg
    p, r = defaultdict(float), defaultdict(float)
    for s in seeds:
        r[s] += 1.0 / len(seeds)
    queue = list(seeds)
    while queue:
        u = queue.pop()
        ru = r[u]
        if ru < eps * deg[u]:
            continue
        p[u] += alpha * ru
        r[u] = (1 - alpha) * ru / 2
        share = (1 - alpha) * ru / (2 * deg[u])
        for v, w in adj[u].items():
            before = r[v]
            r[v] = before + share * w
            if before < eps * deg[v] <= r[v]:
                queue.append(v)
        if r[u] >= eps * deg[u]:
            queue.append(u)
    return p, deg


def sweep(adj, deg, p):
    """Order nodes by p/d and return (order, [(size, conductance)], best prefix length)."""
    total = sum(deg)
    order = sorted(p, key=lambda u: (-p[u] / deg[u], u))
    inside, vol, cut, prof = set(), 0.0, 0.0, []
    for u in order:
        vol += deg[u]
        cut += deg[u] - 2 * sum(w for v, w in adj[u].items() if v in inside)
        inside.add(u)
        den = min(vol, total - vol)
        if den <= 0:
            break
        prof.append((len(inside), cut / den))
    if not prof:
        return order, prof, len(order)
    best = min(range(len(prof)), key=lambda i: (prof[i][1], i))
    return order, prof, prof[best][0]


def esu(nbrs, k):
    """Every connected k-node subset once (Wernicke's ESU); nbrs: list of sets."""
    def extend(sub, ext, v):
        if len(sub) == k:
            yield sub
            return
        ext = set(ext)
        near = set().union(*(nbrs[x] for x in sub)) | set(sub)
        while ext:
            w = ext.pop()
            yield from extend(sub + [w], ext | {u for u in nbrs[w] if u > v and u not in near}, v)
    for v in range(len(nbrs)):
        yield from extend([v], {u for u in nbrs[v] if u > v}, v)


def _articulation_pieces(n, adj, gone):
    """For each live node v: the sizes of the pieces its component splits into
    if v is removed (Tarjan low-link), and each component's size."""
    disc, low, sub = [-1] * n, [0] * n, [1] * n
    comp_of, comp_size, pieces = [-1] * n, [], [None] * n
    t = 0
    for root in range(n):
        if gone[root] or disc[root] >= 0:
            continue
        cid = len(comp_size)
        disc[root] = low[root] = t
        t += 1
        comp_of[root] = cid
        pieces[root] = []
        stack = [(root, -1, iter(adj[root]))]
        while stack:
            v, parent, it = stack[-1]
            for w in it:
                if gone[w]:
                    continue
                if disc[w] < 0:
                    disc[w] = low[w] = t
                    t += 1
                    comp_of[w] = cid
                    pieces[w] = []
                    stack.append((w, v, iter(adj[w])))
                    break
                if w != parent:
                    low[v] = min(low[v], disc[w])
            else:
                stack.pop()
                if parent >= 0:
                    low[parent] = min(low[parent], low[v])
                    sub[parent] += sub[v]
                    if low[v] >= disc[parent]:
                        pieces[parent].append(sub[v])     # v's subtree breaks off without parent
        comp_size.append(sub[root])
    return comp_of, comp_size, pieces


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def g():
        return session.graph

    def seed_nodes(seeds):
        gr = g()
        items = [seeds] if isinstance(seeds, (Node, str)) else (list(seeds) if isinstance(seeds, (list, tuple, set, frozenset)) else [seeds])
        out = []
        for x in items:
            if isinstance(x, str) and x in gr._nodes:
                out.append(gr._nodes[x])
            elif isinstance(x, str):
                raise GuessError(f"no node named {x!r}")
            else:
                out.extend(y for y in elements_of(x) if isinstance(y, Node))
        if not out:
            raise GuessError("localCommunity needs one or more seed nodes, e.g. localCommunity(v1)")
        return out

    def mark(name, members):
        f = g().addNodeField(str(getattr(name, "name", name)), "BOOLEAN", False)
        for n in g()._nodes_list():
            f.set(n, False)
        for n in members:
            f.set(n, True)
        return f

    @cmd
    def localCommunity(seeds, alpha=0.15, motif=None, name="local"):
        """Find the best-separated group of nodes around one or more seed
        nodes: a random walk that keeps
        jumping back to the seeds (approximate personalized PageRank,
        Andersen, Chung & Lang 2006) ranks the nearby nodes, then the group
        is grown one node at a time in that order and the size with the lowest
        conductance (edges leaving the group / edges touching it; low = well
        separated) is kept, as in Leskovec et al.'s network community
        profile (2009). Marks the members in a node field, charts conductance
        against group size, and returns the members. Direction is ignored.
        Seeds in different parts of the network give one combined group.

        Arguments:
            seeds  a node, a list or a set of nodes to grow the group from
            alpha  the chance of jumping back to the seeds at each step:
                   larger keeps the community smaller and tighter
            motif  "triangle" weights each edge by the triangles it is in and
                   minimizes triangle conductance instead (MAPPR, Yin,
                   Benson, Leskovec & Gleich 2017), so the group cuts as few
                   triangles as possible; the seeds must then be in a
                   triangle (default: plain edges)
            name   name of the node field marking the members

        Example: localCommunity(v1)"""
        if motif not in (None, "edge", "triangle"):
            raise GuessError('motif should be None or "triangle"')
        alpha = float(alpha)
        if not 0 < alpha < 1:
            raise GuessError("alpha should be between 0 and 1 (0.15 is usual)")
        gr = g()
        nodes, idx, adj = _simple(gr)
        if motif == "triangle":
            adj = _triangle_weights(adj)
        start = sorted({idx[n._id] for n in seed_nodes(seeds)})
        walk = [s for s in start if adj[s]]
        if not walk:
            raise GuessError("the seeds are in no triangle" if motif == "triangle" else "the seeds have no edges")
        total = sum(sum(nb.values()) for nb in adj)
        eps = max(1e-7, 1.0 / (10 * total))     # small enough to reach the whole of a small graph
        p, deg = approx_ppr(adj, walk, alpha, eps)
        order, prof, size = sweep(adj, deg, p)
        members_i = set(order[:size]) | set(start)
        members = [nodes[i] for i in sorted(members_i)]
        mark(name, members)
        cond = dict(prof).get(size)
        ids = {n._id for n in members}
        leaving = [e for e in gr._edges_list() if (e._n1._id in ids) != (e._n2._id in ids)]
        what = "triangle conductance" if motif == "triangle" else "conductance"
        session.say((f"{len(members)} nodes", members),
                    f", {what} {cond:.3f}" if cond is not None else "",
                    ", ", (f"{len(leaving)} edges leave it", leaving))
        if len(start) > len(walk):
            print(f"  ({len(start) - len(walk)} seeds with no {'triangles' if motif == 'triangle' else 'edges'} were added as they are)")
        if prof:
            session.ns["plotLine"]({what: prof}, title="Local community sweep", xlabel="group size",
                                   ylabel=what, logX=len(prof) > 50)
        return GSet(members, f"local community of {', '.join(nodes[s]._name for s in start[:3])}"
                             f"{'…' if len(start) > 3 else ''}")

    def census(size, trials, seed, directed, what):
        """Counts of every connected size-node pattern (igraph isoclasses), and
        the counts in `trials` degree-keeping rewirings."""
        from .igr import IG, need
        ig = need(what)
        size = int(size)
        I = IG(g(), directed=directed)
        if size not in ((3, 4) if I.directed else (3, 4, 5, 6)):
            raise GuessError(f"{what} counts patterns of 3 to 6 nodes (directed: 3 or 4)")
        if len(I.nodes) < size:
            raise GuessError(f"{what}(size={size}) needs at least {size} nodes")
        counts = I.G.motifs_randesu(size=size)
        rand = []
        rng = random.Random(seed)
        ig.set_random_number_generator(rng)
        try:
            for _ in progress_range(max(0, int(trials)), "random networks"):
                H = I.G.copy()
                if H.ecount() >= 2:
                    H.rewire(n=10 * H.ecount())
                rand.append(H.motifs_randesu(size=size))
        finally:
            ig.set_random_number_generator(random)
        classes = [c for c, x in enumerate(counts) if not (isinstance(x, float) and math.isnan(x))]
        rows = []
        for c in classes:
            vals = [r[c] for r in rand]
            mean = float(np.mean(vals)) if vals else None
            sd = float(np.std(vals)) if vals else None
            rows.append({"motif": c, "name": "" if I.directed else MOTIF_NAMES.get(size, {}).get(c, ""),
                         "count": int(counts[c]), "random": mean, "sd": sd,
                         "z": (counts[c] - mean) / sd if sd else None})
        return I, ig, size, rows

    @cmd
    def motifCensus(size=3, trials=20, seed=0, directed=None):
        """Count every connected pattern of a few nodes in the network, as
        induced subgraphs, and compare each count with randomized copies that
        keep every node's degree (edge swaps): z = (count - random mean) /
        random sd. A large positive z marks a motif, a pattern far more common
        than chance (Milo et al. 2002). Counting by igraph's RAND-ESU. Motif
        ids are igraph's isomorphism classes; undirected patterns are named
        (open triad, triangle; for 4 nodes star, path, tailed triangle (paw), cycle,
        diamond, clique). showMotifs() draws every pattern with its count.
        Pointing at a count shows the nodes taking part in that pattern when
        there are at most 200,000 patterns. Returns a row per pattern.

        Arguments:
            size      nodes per pattern: 3 or 4 (up to 6 in undirected
                      networks)
            trials    how many randomized copies to compare with
            seed      random seed for the randomized copies
            directed  true or false counts directed or undirected patterns
                      (default: follows the graph)"""
        I, _ig, size, rows = census(size, trials, seed, directed, "motifCensus")
        # which nodes take part in each class (only if enumerating them is cheap)
        part = None
        if sum(r["count"] for r in rows) <= LINK_LIMIT:
            nbrs = [set() for _ in I.nodes]
            for a, b in I.G.get_edgelist():
                nbrs[a].add(b)
                nbrs[b].add(a)
            part = defaultdict(set)
            for sub in esu(nbrs, size):
                part[I.G.isoclass(sub)].update(sub)
        for r in rows:
            who = [I.nodes[i] for i in sorted(part.get(r["motif"], ()))] if part is not None else []
            r["_links"] = {"count": who} if who else {}
        shown = [r for r in rows if r["count"] or (r["random"] or 0) > 0]
        fmt = lambda x, f: "—" if x is None else format(x, f)
        session.say_table(["motif", "name", "count", "random", "sd", "z"],
                          [[r["motif"], r["name"], (str(r["count"]), r["_links"]["count"]) if r["_links"] else r["count"],
                            fmt(r["random"], ".1f"), fmt(r["sd"], ".1f"), fmt(r["z"], ".2f")] for r in shown],
                          ann=f"{'directed' if I.directed else 'undirected'} {size}-node motifs vs "
                              f"{int(trials)} rewirings")
        if part is None:
            print("  (too many patterns to link counts to their nodes)")
        if I.directed:
            print("  motif ids are igraph isoclasses: showMotifs() draws them")
        return rows

    @cmd
    def showMotifs(size=3, trials=0, seed=0, directed=None, name=None, panel=False, side="right"):
        """Draw every connected pattern of a few nodes as a small graph in a
        grid, in a new tab, each labeled with how often it occurs in the
        network as an induced subgraph (igraph's RAND-ESU), and its name when
        it has one. With trials, the patterns are colored by z-score: red far
        more common than chance, blue far rarer. Patterns are in igraph's
        isomorphism-class order, so grids of different networks line up. The
        nodes of each pattern carry `motif` (its id), `count` and `z`. use()
        goes back. Returns the rows, as motifCensus does, each with the
        drawn pattern in "pattern": showMotifs(4) >> table lists them, and
        pointing at a row highlights its pattern (clicking shows it).

        Arguments:
            size      nodes per pattern: 3 to 6 undirected, 3 or 4 directed
            trials    how many degree-keeping rewirings to compute z-scores
                      against (as motifCensus does); 0 skips them
            seed      random seed for the rewirings
            directed  true or false draws directed or undirected patterns
                      (default: follows the graph)
            name      name of the new tab (default: "<size>-node motifs of
                      <graph>")
            panel     true shows the patterns in a gallery panel beside the
                      network, which stays as it is, instead of a new tab
            side      for the panel: "right" or "bottom" (in a row under the
                      network)

        Example: showMotifs(4, trials=20)"""
        I, ig, size, rows = census(size, trials, seed, directed, "showMotifs")
        if panel:
            from .clusterview import emit_tiles, z_color as tint
            tiles = []
            for row in rows:
                P = ig.Graph.Isoclass(size, row["motif"], directed=I.directed)
                pts = [(math.cos(-math.pi / 2 + 2 * math.pi * i / size), math.sin(-math.pi / 2 + 2 * math.pi * i / size))
                       for i in range(size)]
                tiles.append({"label": row["name"] or f"motif {row['motif']}",
                              "caption": f"{row['count']:,}" + (f"  z {row['z']:.1f}" if row["z"] is not None else ""),
                              "nodes": [c for x, y in pts for c in (x, y, 1.0, tint(row["z"]))],
                              "edges": [c for a, b in P.get_edgelist() for c in (a, b)],
                              "directed": bool(I.directed), "ids": []})
            emit_tiles(session, "motifs", f"{size}-node motifs ({len(rows)} patterns)", tiles, side=side)
            return rows
        came = session.workspaces["current"]
        session.ns["newGraph"](str(name) if name else f"{size}-node motifs of {came}")
        gr = session.graph
        gr.addNodeField("motif", "INTEGER", None)
        gr.addNodeField("count", "INTEGER", None)
        gr.addNodeField("z", "DOUBLE", None)
        cols = max(1, min(len(rows), round(math.sqrt(len(rows) * 1.6))))
        cell, r0 = 150.0, 36.0
        draw = session.ns["drawText"]
        for k, row in enumerate(rows):
            cx, cy = (k % cols) * cell, (k // cols) * (cell + 20)
            P = ig.Graph.Isoclass(size, row["motif"], directed=I.directed)
            nodes = []
            for i in range(size):
                a = -math.pi / 2 + 2 * math.pi * i / size
                n = gr.addNode(f"m{row['motif']}.{i}")
                n.x, n.y = cx + r0 * math.cos(a) - 5, cy + r0 * math.sin(a) - 5
                n.width = n.height = 10.0
                n.motif, n.count, n.z = row["motif"], row["count"], row["z"]
                n.labelvisible = False
                nodes.append(n)
            drawn = [gr.addEdge(nodes[a], nodes[b], I.directed) for a, b in P.get_edgelist()]
            row["pattern"] = GSet(nodes + drawn, f"motif {row['motif']}")   # hover a table row: highlight it
            label = f"{row['count']:,}" + (f"  z {row['z']:.1f}" if row["z"] is not None else "")
            draw(cx, cy + r0 + 24, label, size=13)
            if row["name"]:
                draw(cx, cy + r0 + 40, row["name"], size=10)
        if trials:
            session.ns["colorize"](session.graph.node_schema["z"], "blue", "220,220,220", "red")
        session.ns["center"]()
        session._go_back(f"now in graph '{session.workspaces['current']}' ({len(rows)} patterns of {came}); ", came)
        return rows

    @cmd
    def keyPlayers(k, goal="reach", name="key", beta=None):
        """Pick a set of nodes that together matter most
        (Borgatti's key player problem, 2006), greedily one at a time as SNAP's
        MaxCPGreedyBetter does: each pick is the node that improves the set's
        score most. Marks the set in a node field and returns its nodes in
        the order chosen. Direction is ignored. reach and fragment handle tens of thousands of nodes (fragment
        recomputes the cut points for each pick: about k x a second per
        100,000 edges); closeness and intercentrality need a full n x n
        table and stop at 5,000 nodes.

        Arguments:
            k     how many nodes to pick
            goal  "reach": reach the most nodes in one step (the set plus its
                  neighbors: group degree, e.g. who to tell so news spreads).
                  "fragment": break the network apart the most when the set
                  is removed, scored by the share of the remaining node pairs
                  that can no longer reach each other (Borgatti's F; 1 = all
                  cut off). "closeness": be close to everyone, scored by the
                  average of 1/distance from the set to each other node (0 if
                  unreachable); also reports the average distance.
                  "intercentrality": remove the most total Bonacich
                  centrality (Ballester, Calvo-Armengol & Zenou 2006, the key
                  player in crime or peer-effect games): with M = (I - beta A)^-1
                  and b = M 1, node i's intercentrality is b_i^2 / M_ii, how
                  much sum(b) drops without it; each pick is removed before the
                  next is scored
            name  name of the node field marking the set
            beta  for "intercentrality": how fast influence decays with path
                  length, below 1/lambda1 (lambda1 the largest eigenvalue of
                  the adjacency matrix; default 0.5/lambda1)

        Example: keyPlayers(5)"""
        goal = str(goal).lower()
        if goal not in ("reach", "fragment", "closeness", "intercentrality"):
            raise GuessError('goal should be "reach", "fragment", "closeness" or "intercentrality"')
        nodes, idx, adjw = _simple(g())
        adj = [list(nb) for nb in adjw]
        n = len(nodes)
        k = int(k)
        if not 1 <= k < n:
            raise GuessError(f"k should be between 1 and {n - 1}")
        deg = [len(a) for a in adj]
        chosen = []
        if goal == "reach":
            covered = [False] * n
            # lazy greedy: a node's gain only shrinks as the set grows (submodular)
            heap = [(-(d + 1), i, i) for i, d in enumerate(deg)]
            heapq.heapify(heap)
            while len(chosen) < k:
                negg, _, v = heapq.heappop(heap)
                gain = (not covered[v]) + sum(not covered[w] for w in adj[v])
                if heap and gain < -heap[0][0]:
                    heapq.heappush(heap, (-gain, v, v))
                    continue
                chosen.append(v)
                covered[v] = True
                for w in adj[v]:
                    covered[w] = True
            reached = [nodes[i] for i in range(n) if covered[i]]
            session.say(f"group reaches ", (f"{len(reached)} of {n} nodes", reached),
                        f" ({len(reached) / n:.0%}) within one step")
        elif goal == "fragment":
            gone = [False] * n
            for _ in range(k):
                comp_of, comp_size, pieces = _articulation_pieces(n, adj, gone)
                pairs = sum(s * (s - 1) for s in comp_size)

                def after(v):
                    s = comp_size[comp_of[v]]
                    ps = pieces[v]
                    rest = s - 1 - sum(ps)
                    return pairs - s * (s - 1) + sum(x * (x - 1) for x in ps) + rest * (rest - 1)
                v = min((i for i in range(n) if not gone[i]), key=lambda i: (after(i), -deg[i], i))
                chosen.append(v)
                gone[v] = True
            comp_of, comp_size, _ = _articulation_pieces(n, adj, gone)
            left = n - k
            F = 1 - sum(s * (s - 1) for s in comp_size) / (left * (left - 1)) if left > 1 else 1.0
            big = max(range(len(comp_size)), key=lambda c: comp_size[c]) if comp_size else None
            largest = [nodes[i] for i in range(n) if not gone[i] and comp_of[i] == big]
            session.say(f"fragmentation {F:.3f}: removing them leaves {len(comp_size)} pieces; the ",
                        (f"largest has {len(largest)} nodes", largest), f" ({len(largest) / n:.0%} of all)")
        elif goal == "intercentrality":
            if n > CLOSENESS_MAX:
                raise GuessError(f'keyPlayers(goal="intercentrality") handles up to {CLOSENESS_MAX} nodes (this graph has {n})')
            A = np.zeros((n, n))
            for i, a in enumerate(adj):
                A[i, a] = 1.0
            lam = float(np.linalg.eigvalsh(A)[-1])
            b_ = 0.5 / lam if beta is None and lam > 0 else float(beta or 0)
            if lam > 0 and b_ * lam >= 1:
                raise GuessError(f"beta should be below 1/lambda1 = {1 / lam:.4g}")
            left = list(range(n))
            total0 = None
            for _ in range(k):
                sub = A[np.ix_(left, left)]
                M = np.linalg.inv(np.eye(len(left)) - b_ * sub)
                bon = M.sum(1)
                total0 = bon.sum() if total0 is None else total0
                v = left[int(np.argmax(bon ** 2 / np.diag(M)))]
                chosen.append(v)
                left.remove(v)
            rest = np.linalg.inv(np.eye(len(left)) - b_ * A[np.ix_(left, left)]).sum() if left else 0.0
            session.say(f"total Bonacich centrality (beta {b_:.4g}) {total0:.4g} -> {rest:.4g} without them "
                        f"({1 - rest / total0:.0%} less)")
        else:
            from .igr import IG, need
            need("keyPlayers(goal=\"closeness\")")
            if n > CLOSENESS_MAX:
                # shortcut: full n x n distance table; sample or use BFS-on-demand for bigger graphs
                raise GuessError(f'keyPlayers(goal="closeness") handles up to {CLOSENESS_MAX} nodes (this graph has {n})')
            I = IG(g(), directed=False)
            D = np.array(I.G.distances(), dtype=float)
            with np.errstate(divide="ignore"):
                H = np.where(np.isfinite(D) & (D > 0), 1.0 / D, 0.0)
            best = np.zeros(n)
            for _ in range(k):
                score = np.maximum(H, best).sum(1) - best      # a node joining stops counting itself
                score[chosen] = -1
                v = int(np.argmax(score))
                chosen.append(v)
                best = np.maximum(best, H[v])
                best[chosen] = 0
                H[:, v] = 0
            others = [i for i in range(n) if i not in set(chosen)]
            dist = D[chosen][:, others].min(0) if others else np.array([])
            ok = np.isfinite(dist)
            session.say(f"group closeness {best.sum() / max(1, len(others)):.3f}; ",
                        (f"{int(ok.sum())} of {len(others)} other nodes", [nodes[i] for i, y in zip(others, ok) if y]),
                        f" reachable, average distance {dist[ok].mean() if ok.any() else float('nan'):.2f}")
        out = [nodes[i] for i in chosen]
        mark(name, out)
        return GSet(out, f"{k} key players ({goal})")

    return localCommunity, motifCensus, keyPlayers
