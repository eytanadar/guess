"""Analyses and operations from Pajek's repertoire, written from the published
methods: brokerage roles (Gould & Fernandez 1989), the E-I index (Krackhardt &
Stern 1988), islands (Zaversnik & Batagelj 2004), Pathfinder networks
(Schvaneveldt 1990), generalized cores (Batagelj & Zaversnik 2002) and two-mode
cores, arithmetic between graphs, edge-direction transforms, a spectral layout
(Hall 1970) and partitioning of signed networks (Doreian & Mrvar 1996).
"""
import heapq
import math
from collections import defaultdict

import numpy as np

from .model import DOUBLE, INT, GSet, GuessError, Node, elements_of, note

ROLES = ("coordinator", "itinerant", "representative", "gatekeeper", "liaison")


def _val(e, name, d=None):
    """An edge's (or node's) value of a field, falling back to the field's default
    (fields made with Edge.weight = 2 hold the value as their default)."""
    sch = e._g.edge_schema if not isinstance(e, Node) else e._g.node_schema
    f = sch.get(name)
    return e._vals.get(name, f.default if f is not None else d)


def _num(v, d=1.0):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return d
    return f if math.isfinite(f) else d


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def g():
        return session.graph

    def table(rows):
        from .outformats import Formatted, to_format
        return Formatted(rows, to_format(session, "table"))

    def node_field(f, what):
        from .model import NODE, as_field
        return as_field(g(), f, what, (NODE,))

    def ranked_field(name, groups):
        """Write groups (lists of nodes, largest first) as a categorical INT field; -1 for none."""
        from .moreclusters import _ranked, _result
        ranked = _ranked(groups)
        f = g().addNodeField(str(getattr(name, "name", name)), INT, -1)
        f.categorical = True
        for n in g()._nodes_list():
            f.set(n, -1)
        for i, c in enumerate(ranked):
            for n in c:
                f.set(n, i)
        return ranked, _result

    def weight_of(e, weight):
        return _num(_val(e, str(getattr(weight, "name", weight)), 1.0)) if weight is not None else 1.0

    # ---- brokerage and E-I -----------------------------------------------------------

    @cmd
    def brokerage(field, name="brokerage"):
        """Counts, for every node, the five brokerage roles of
        Gould and Fernandez (1989): each time it is the middle of a path a -> b -> c
        with no direct tie a -> c, the groups (values of field) of a, b and c
        say which role b plays:
          coordinator     all three in the same group
          itinerant       a and c in one group, b in another (a consultant)
          representative  a and b in one group, c in another (b speaks for the group)
          gatekeeper      b and c in one group, a in another (b lets outsiders in)
          liaison         all three in different groups
        Undirected edges count both ways. Each role goes into a node field
        brokerage_coordinator, ..., with the total in brokerage_total. Returns a
        table of the nodes with any brokerage, most first.

        Arguments:
            field  the node field giving each node's group
            name   the prefix of the fields the roles are stored in"""
        f = node_field(field, "brokerage")
        gr = g()
        nodes = gr._nodes_list()
        idx = {n: i for i, n in enumerate(nodes)}
        n = len(nodes)
        A = np.zeros((n, n), bool)
        for e in gr._edges_list():
            a, b = idx[e._n1], idx[e._n2]
            if a != b:
                A[a, b] = True
                if not e._directed:
                    A[b, a] = True
        grp = [f.get(x) for x in nodes]
        codes = {v: i for i, v in enumerate(dict.fromkeys(grp))}
        c = np.array([codes[v] for v in grp])
        counts = np.zeros((n, 5), int)
        for b in range(n):
            ins, outs = np.flatnonzero(A[:, b]), np.flatnonzero(A[b])
            if not len(ins) or not len(outs):
                continue
            ok = ~A[np.ix_(ins, outs)] & (ins[:, None] != outs[None, :])
            ca, cc, cb = c[ins][:, None], c[outs][None, :], c[b]
            same_ac, same_ab, same_bc = ca == cc, ca == cb, cc == cb
            roles = [same_ab & same_bc, same_ac & ~same_ab, same_ab & ~same_bc, same_bc & ~same_ab,
                     ~same_ac & ~same_ab & ~same_bc]
            counts[b] = [int((ok & r).sum()) for r in roles]
        prefix = str(getattr(name, "name", name))
        for k, role in enumerate(ROLES):
            fr = gr.addNodeField(f"{prefix}_{role}", INT, 0)
            for i, x in enumerate(nodes):
                fr.set(x, int(counts[i, k]))
        ft = gr.addNodeField(f"{prefix}_total", INT, 0)
        for i, x in enumerate(nodes):
            ft.set(x, int(counts[i].sum()))
        rows = [{"node": nodes[i], field_name(f): grp[i], **{r: int(counts[i, k]) for k, r in enumerate(ROLES)},
                 "total": int(counts[i].sum())} for i in np.argsort(-counts.sum(1), kind="stable") if counts[i].sum()]
        print(f"brokerage by {field_name(f)}: {len(rows)} nodes broker; totals in {prefix}_total, roles in {prefix}_<role>")
        return table(rows)

    def field_name(f):
        return getattr(f, "name", str(f))

    @cmd
    def eiIndex(field):
        """Krackhardt and Stern's E-I index: (external ties - internal ties) /
        all ties, where internal ties join two nodes in the same group. -1: every tie stays inside its group; +1: every tie
        crosses groups. Returns {"overall": ..., "groups": {value: index}} (a
        group's index counts the ties of its members) and stores each node's own
        index in the node field ei.

        Arguments:
            field  the node field giving each node's group"""
        f = node_field(field, "eiIndex")
        gr = g()
        inside = outside = 0
        per = defaultdict(lambda: [0, 0])
        node = defaultdict(lambda: [0, 0])
        for e in gr._edges_list():
            a, b = e._n1, e._n2
            if a is b:
                continue
            same = f.get(a) == f.get(b)
            inside += same
            outside += not same
            for x in (a, b):
                per[f.get(x)][0 if same else 1] += 1
                node[x][0 if same else 1] += 1
        if inside + outside == 0:
            raise GuessError("eiIndex needs some edges")
        fe = gr.addNodeField("ei", DOUBLE, 0.0)
        for x in gr._nodes_list():
            i, o = node.get(x, (0, 0))
            fe.set(x, (o - i) / (o + i) if o + i else 0.0)
        out = {"overall": round((outside - inside) / (outside + inside), 4),
               "groups": {k: round((o - i) / (o + i), 4) for k, (i, o) in sorted(per.items(), key=lambda kv: str(kv[0]))}}
        print(f"E-I index by {field_name(f)}: {out['overall']} ({outside} ties across, {inside} within)")
        return out

    @cmd
    def segregationIndex(field, name="ssi"):
        """Measures how far ties stay inside groups, three ways:
          Freeman (1978)   one number for the network: 1 - (share of ties
                           across groups) / (the share expected if ties
                           ignored groups, given their sizes). 0: no
                           segregation, 1: no tie crosses, below 0: more
                           crossing than chance
          Coleman (1958)   per group: how much more of its members' ties stay
                           inside than its size alone would give (the share
                           of other nodes in the group), scaled to -1..1
          spectral         per node (Echenique and Fryer 2007): within each
                           group, a node is segregated when most of its ties
                           go to group members who are themselves
                           segregated; the leading eigenvalue of the
                           within-group tie matrix, rows divided by each
                           node's degree, shared over the component as its
                           eigenvector. Stored in a node field; 0 for
                           nodes without ties inside their group
        Directed ties count from their sender; nodes without a value are left
        out. Prints Freeman's index and returns a table per group: nodes,
        within (share of ties inside), expected, coleman and ssi (the group's
        mean spectral index).

        Arguments:
            field  the node field giving each node's group
            name   the node field for each node's spectral index"""
        f = node_field(field, "segregationIndex")
        gr = g()
        nodes = [x for x in gr._nodes_list() if f.get(x) is not None]
        n = len(nodes)
        groups = defaultdict(list)
        for x in nodes:
            groups[f.get(x)].append(x)
        if n < 2 or len(groups) < 2:
            raise GuessError("segregationIndex needs at least two groups")
        keep = set(nodes)
        ties = defaultdict(list)            # node -> the nodes its ties go to
        for e in gr._edges_list():
            a, b = e._n1, e._n2
            if a is b or a not in keep or b not in keep:
                continue
            ties[a].append(b)
            if not e._directed:
                ties[b].append(a)
        total = sum(len(v) for v in ties.values())
        if not total:
            raise GuessError("segregationIndex needs ties between nodes with a value")
        across = sum(f.get(a) != f.get(b) for a, v in ties.items() for b in v)
        expected = 1 - sum(len(m) * (len(m) - 1) for m in groups.values()) / (n * (n - 1))
        freeman = 1 - (across / total) / expected if expected > 0 else 0.0
        fs = gr.addNodeField(str(getattr(name, "name", name)), DOUBLE, 0.0)
        for x in gr._nodes_list():
            fs.set(x, 0.0)
        rows = []
        for val, members in sorted(groups.items(), key=lambda kv: -len(kv[1])):
            sent = sum(len(ties[x]) for x in members)
            inside = sum(f.get(y) == val for x in members for y in ties[x])
            s_, w = (inside / sent if sent else 0.0), (len(members) - 1) / (n - 1)
            cole = (s_ - w) / (1 - w) if s_ >= w and w < 1 else (s_ - w) / w if w > 0 else 0.0
            # spectral index: components of the within-group ties
            pos = {x: i for i, x in enumerate(members)}
            B = np.zeros((len(members), len(members)))
            for x in members:
                if ties[x]:
                    for y in ties[x]:
                        if y in pos:
                            B[pos[x], pos[y]] += 1.0 / len(ties[x])
            ssi = np.zeros(len(members))
            linked = (B + B.T) > 0
            seen = np.zeros(len(members), bool)
            for i in range(len(members)):
                if seen[i] or not linked[i].any():
                    continue
                comp, todo = [i], [i]
                seen[i] = True
                while todo:
                    j = todo.pop()
                    for t in np.flatnonzero(linked[j] & ~seen):
                        seen[t] = True
                        comp.append(t)
                        todo.append(t)
                sub = B[np.ix_(comp, comp)]
                vals, vecs = np.linalg.eig(sub)
                top = int(np.argmax(vals.real))
                lam, vec = float(vals[top].real), np.abs(vecs[:, top].real)
                if vec.sum() > 0:
                    ssi[comp] = vec * lam * len(comp) / vec.sum()
            for x in members:
                fs.set(x, round(float(ssi[pos[x]]), 4))
            rows.append({"group": val, "nodes": len(members), "within": round(s_, 4), "expected": round(w, 4),
                         "coleman": round(cole, 4), "ssi": round(float(ssi.mean()), 4)})
        print(f"segregation by {field_name(f)}: Freeman's index {freeman:.3f} "
              f"({across} of {total} tie ends cross groups; {expected * total:.0f} expected)")
        return table(rows)

    # ---- islands -----------------------------------------------------------------------

    @cmd
    def islands(weight="weight", smallest=2, largest=None, name="island"):
        """Finds the islands of a valued network (Zaversnik and Batagelj 2004), Pajek's way to find the cohesive parts of a big weighted
        network: an island is a connected group whose internal ties (a spanning
        tree of them) are all stronger than any tie leaving it. With an edge
        field they are line islands; with a node field, vertex islands (every
        member's value above that of any neighbor outside). Islands nest; this
        keeps the largest ones within the size limits, so each node is in at
        most one. Stores each node's island in a node field (0 = the largest,
        -1 = in none) and returns the islands.

        Arguments:
            weight    an edge field (line islands) or node field (vertex
                      islands)
            smallest  the fewest members an island may have
            largest   the most members an island may have (default: a third of
                      the nodes)
            name      the node field for each node's island"""
        from .model import EDGE, NODE, as_field
        gr = g()
        f = as_field(gr, weight, "islands", (EDGE, NODE))
        nodes = gr._nodes_list()
        n = len(nodes)
        idx = {x: i for i, x in enumerate(nodes)}
        lo, hi = int(smallest), int(largest) if largest is not None else max(int(smallest), n // 3)
        nb = [[] for _ in range(n)]
        if f.kind == EDGE:
            items = defaultdict(list)                        # weight -> edges
            for e in gr._edges_list():
                if e._n1 is not e._n2:
                    items[_num(f.get(e), 0.0)].append((idx[e._n1], idx[e._n2]))
        else:
            for e in gr._edges_list():
                a, b = idx[e._n1], idx[e._n2]
                if a != b:
                    nb[a].append(b)
                    nb[b].append(a)
            items = defaultdict(list)                        # value -> nodes
            for x in nodes:
                items[_num(f.get(x), 0.0)].append(idx[x])
        # build the island hierarchy: merge from the strongest down, all ties of one strength at once
        parent = list(range(n))
        members = {i: [i] for i in range(n)}
        tree = []                                            # (members, children)
        node_of: dict = {i: None for i in range(n)}          # component root -> its hierarchy node
        active = np.zeros(n, bool)

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        for w in sorted(items, reverse=True):
            touched = set()
            if f.kind == EDGE:
                for a, b in items[w]:
                    active[a] = active[b] = True
                    ra, rb = find(a), find(b)
                    touched.update((ra, rb))
                    if ra != rb:
                        parent[rb] = ra
                        members[ra] += members.pop(rb)
                        node_of[ra] = (node_of[ra], node_of.pop(rb))
            else:
                for v in items[w]:
                    active[v] = True
                    touched.add(find(v))
                    for u in nb[v]:
                        if active[u]:
                            ra, rb = find(v), find(u)
                            if ra != rb:
                                parent[rb] = ra
                                members[ra] += members.pop(rb)
                                node_of[ra] = (node_of[ra], node_of.pop(rb))
                            touched.add(ra)
            for r in {find(t) for t in touched}:
                kids = []

                def collect(x):
                    if isinstance(x, tuple):
                        for y in x:
                            collect(y)
                    elif x is not None:
                        kids.append(x)
                collect(node_of[r])
                tree.append((list(members[r]), kids))
                node_of[r] = len(tree) - 1
        roots = [node_of[r] for r in {find(i) for i in range(n) if active[i]} if node_of[r] is not None]
        found = []

        def pick(t):
            size = len(tree[t][0])
            if size <= hi:
                if size >= lo:
                    found.append(tree[t][0])
                return
            for k in tree[t][1]:
                pick(k)
        for t in roots:
            pick(t)
        groups = [[nodes[i] for i in m] for m in found]
        ranked, result = ranked_field(name, groups)
        kind = "line" if f.kind == EDGE else "vertex"
        print(f"{len(ranked)} {kind} islands of {lo} to {hi} nodes by {f.name} ({name}); "
              f"{sum(map(len, ranked))} of {n} nodes are in one")
        return result(ranked, "island")

    # ---- Pathfinder --------------------------------------------------------------------

    @cmd
    def pathfinder(weight="weight", r=math.inf, q=None, distances=False, name="in_pathfinder"):
        """Finds the Pathfinder network (PFNET(r, q), Schvaneveldt 1990), the
        backbone used to map co-citation and co-word networks: an edge is kept
        only if no path of at most q edges joins its ends more closely. Each
        edge gets a true/false field; showOnly(in_pathfinder) shows the backbone.
        Returns the kept edges. The default (r = infinity, any number of steps,
        undirected) is a spanning-tree pass; other settings search paths from
        every edge's tail (Dijkstra, or q rounds over the edges).

        Arguments:
            weight     the edge field to use
            r          how a path's length adds up: infinity = its longest
                       step, 1 = the sum, 2 = Euclidean
            q          the most steps in the paths compared (default: any
                       number)
            distances  false treats weights as similarities (stronger = closer,
                       taken as distance 1/w; 0 = no tie, never kept); true
                       treats them as distances
            name       the true/false edge field marking kept edges"""
        gr = g()
        wname = str(getattr(weight, "name", weight))
        nodes = gr._nodes_list()
        n = len(nodes)
        idx = {x: i for i, x in enumerate(nodes)}
        directed = any(e._directed for e in gr._edges_list())
        edges, skipped = [], []
        for e in gr._edges_list():
            if e._n1 is e._n2:
                continue
            w = _num(_val(e, wname, 1.0), 1.0)
            if w < 0 or (w == 0 and not distances):
                skipped.append(e)                    # no similarity: not a tie the backbone could use
                continue
            d = w if distances else 1 / w
            edges.append((e, idx[e._n1], idx[e._n2], d))
        rr = float(r)
        if rr < 1:
            raise GuessError("r should be 1 or more (math.inf for the longest step)")
        f = gr.addEdgeField(str(getattr(name, "name", name)), "BOOLEAN", False)
        for e in skipped:
            f.set(e, False)
        if math.isinf(rr) and q is None and not directed:
            # PFNET(inf, n-1) is the union of all minimum spanning trees: an edge stays
            # unless its ends are already joined by strictly shorter edges (Kruskal by groups)
            parent = list(range(n))

            def find(x):
                while parent[x] != x:
                    parent[x] = parent[parent[x]]
                    x = parent[x]
                return x
            by = defaultdict(list)
            for item in edges:
                by[item[3]].append(item)
            kept = []
            for d in sorted(by):
                for e, a, b, _d in by[d]:
                    ok = find(a) != find(b)
                    f.set(e, ok)
                    if ok:
                        kept.append(e)
                for e, a, b, _d in by[d]:
                    ra, rb = find(a), find(b)
                    if ra != rb:
                        parent[rb] = ra
            print(f"Pathfinder (r=inf, q=n-1): {len(kept)} of {len(edges)} edges kept ({f.name})")
            return GSet(kept, "Pathfinder backbone")
        closest = _pathfinder_closest(n, edges, rr, None if q is None or int(q) >= n - 1 else int(q))
        kept = []
        for (e, a, b, d), c in zip(edges, closest.tolist()):
            ok = d <= c * (1 + 1e-12)
            f.set(e, bool(ok))
            if ok:
                kept.append(e)
        print(f"Pathfinder (r={'inf' if math.isinf(rr) else f'{rr:g}'}, q={'n-1' if q is None else q}): "
              f"{len(kept)} of {len(edges)} edges kept ({f.name})" + ("; directed" if directed else ""))
        return GSet(kept, "Pathfinder backbone")

    # ---- generalized cores -------------------------------------------------------------

    @cmd
    def generalizedCore(method="degree", mode="all", weight="weight", name="gcore"):
        """Gives each node its generalized core number (Batagelj and Zaversnik
        2002): the largest t such that the node is in a group where every
        member scores at least t on the group's internal ties.
        showOnly(gcore >= t) shows the t-core. coreness is the undirected
        degree version.

        Arguments:
            method  "degree" (the usual k-core), "sum" (sum of the weights of
                    ties inside: a weighted core) or "max" (strongest tie
                    inside)
            mode    which ties count, for directed networks: "all", "in" or
                    "out"
            weight  the edge field for "sum" and "max"
            name    the node field for the core number"""
        m = str(method).lower()
        md = str(mode).lower()
        if m not in ("degree", "sum", "max") or md not in ("all", "in", "out"):
            raise GuessError('method should be "degree", "sum" or "max"; mode "all", "in" or "out"')
        gr = g()
        nodes = gr._nodes_list()
        idx = {x: i for i, x in enumerate(nodes)}
        n = len(nodes)
        nbr = [defaultdict(float) for _ in range(n)]          # ties that count for i: neighbor -> weight
        for e in gr._edges_list():
            a, b = idx[e._n1], idx[e._n2]
            if a == b:
                continue
            w = weight_of(e, weight) if m != "degree" else 1.0
            pairs = [(a, b), (b, a)] if not e._directed or md == "all" else ([(b, a)] if md == "in" else [(a, b)])
            for x, y in pairs:
                nbr[x][y] = max(nbr[x][y], w) if m == "max" else nbr[x][y] + w
        alive = np.ones(n, bool)

        def score(i):
            vals = [w for j, w in nbr[i].items() if alive[j]]
            if not vals:
                return 0.0
            return max(vals) if m == "max" else sum(vals)
        cur = [score(i) for i in range(n)]
        heap = [(cur[i], i) for i in range(n)]
        heapq.heapify(heap)
        core = np.zeros(n)
        level = -math.inf
        back = [defaultdict(float) for _ in range(n)]        # who counts i among their ties
        for i in range(n):
            for j in nbr[i]:
                back[j][i] = 1
        while heap:
            s, i = heapq.heappop(heap)
            if not alive[i] or s != cur[i]:
                continue
            level = max(level, s)
            core[i] = level
            alive[i] = False
            for j in back[i]:
                if alive[j]:
                    cur[j] = score(j)
                    heapq.heappush(heap, (cur[j], j))
        integral = m == "degree" or all(float(w).is_integer() for d in nbr for w in d.values())
        f = gr.addNodeField(str(getattr(name, "name", name)), INT if integral else DOUBLE, 0)
        for i, x in enumerate(nodes):
            f.set(x, int(core[i]) if integral else float(core[i]))
        print(f"generalized cores ({m}, {md}): highest core {core.max() if n else 0:g} ({f.name})")
        return f

    @cmd
    def twoModeCore(field, k1, k2, name="twomode_core"):
        """Finds the (k1, k2)-core of a two-mode network (Ahmed, Batagelj et al.
        2007): the largest part in which every node of the first kind has at
        least k1 neighbors and every node of the second at least k2. Ties
        within a kind are ignored. Marks members with a true/false field and
        returns them; showOnly(twomode_core) shows the core.

        Arguments:
            field  the node field giving each node's kind; the first kind is
                   its first value in sorted order
            k1     the fewest neighbors for a node of the first kind
            k2     the fewest neighbors for a node of the second kind
            name   the true/false node field marking members"""
        f = node_field(field, "twoModeCore")
        gr = g()
        kinds = sorted({f.get(x) for x in gr._nodes_list() if f.get(x) is not None}, key=str)
        if len(kinds) != 2:
            raise GuessError(f"twoModeCore needs a field with two values (has {len(kinds)})")
        need = {kinds[0]: int(k1), kinds[1]: int(k2)}
        nb = defaultdict(set)
        for e in gr._edges_list():
            a, b = e._n1, e._n2
            if f.get(a) != f.get(b) and f.get(a) in need and f.get(b) in need:
                nb[a].add(b)
                nb[b].add(a)
        alive = {x for x in gr._nodes_list() if f.get(x) in need}
        changed = True
        while changed:
            drop = {x for x in alive if len(nb[x] & alive) < need[f.get(x)]}
            alive -= drop
            changed = bool(drop)
        fm = gr.addNodeField(str(getattr(name, "name", name)), "BOOLEAN", False)
        for x in gr._nodes_list():
            fm.set(x, x in alive)
        counts = {k: sum(1 for x in alive if f.get(x) == k) for k in kinds}
        print(f"({k1}, {k2})-core: {counts[kinds[0]]} {kinds[0]}, {counts[kinds[1]]} {kinds[1]} ({fm.name})")
        return GSet(sorted(alive, key=lambda x: x._id), f"({k1}, {k2})-core")

    # ---- arithmetic between graphs -----------------------------------------------------

    @cmd
    def combineGraphs(other, how="union", name=None):
        """Combines this graph with another graph of the session into a new one,
        matching nodes by name, as Pajek's Networks menu does. Edges are
        matched with their direction (undirected ones either way). The result
        opens in a new tab; use(name) goes back.

        Arguments:
            other  the name of the other graph (a tab; see graphNames())
            how    how to combine them:
                     "union"         nodes and edges of both; weights of
                                     matching edges add up
                     "intersection"  edges in both (weight: the smaller)
                     "difference"    edges of this graph that the other lacks
                     "multiply"      the matrix product: an edge a -> c weighted
                                     by the sum over b of weight(a, b) x
                                     weight(b, c), e.g. authors x papers times
                                     papers x papers gives authors x papers
                                     cited; undirected inputs give undirected
                                     edges when the product is symmetric
            name   the new graph's name (default: "<this> <how> <other>")

        Edges keep the fields of the graph they come from (this graph's
        when both have the edge); the other graph's edge fields are added.

        Example:  combineGraphs("business", "union")"""
        ws = getattr(session, "workspaces", None)
        how = str(how).lower()
        if how not in ("union", "intersection", "difference", "multiply"):
            raise GuessError('how should be "union", "intersection", "difference" or "multiply"')
        other = str(other)
        if ws is None or other not in ws["stored"]:
            names = [n for n in (ws["stored"] if ws else {})]
            raise GuessError(f"no other graph {other!r} (graphs: {', '.join(map(repr, names)) or 'only this one'})")
        data = ws["stored"][other]
        onames = [x["name"] for x in data["nodes"]]
        oedges = [(onames[x["s"]], onames[x["t"]], x["d"], _num(x["vals"].get("weight", 1.0)))
                  for x in data["edges"] if x.get("alive", True)
                  and data["nodes"][x["s"]].get("alive", True) and data["nodes"][x["t"]].get("alive", True)]
        gr = g()
        mine = [(e._n1._name, e._n2._name, e._directed, _num(_val(e, "weight", 1.0))) for e in gr._edges_list()]

        def key(a, b, d):
            return (a, b, True) if d else (min(a, b), max(a, b), False)

        def table_of(es):
            t = {}
            for a, b, d, w in es:
                k = key(a, b, d)
                t[k] = t.get(k, 0.0) + w
            return t
        A, B = table_of(mine), table_of(oedges)
        # an edge keeps the fields of the graph it came from (this graph's when both have it)
        fields_of = {key(e._n1._name, e._n2._name, e._directed): e._vals for e in reversed(gr._edges_list())}
        odefaults = {spec["name"]: spec["default"] for spec in data.get("edgeFields", [])}
        ofields_of = {key(onames[x["s"]], onames[x["t"]], x["d"]): {**odefaults, **x["vals"]}
                      for x in reversed(data["edges"]) if x.get("alive", True)}
        if how == "union":
            out = dict(A)
            for k, w in B.items():
                out[k] = out.get(k, 0.0) + w
        elif how == "intersection":
            out = {k: min(w, B[k]) for k, w in A.items() if k in B}
        elif how == "difference":
            out = {k: w for k, w in A.items() if k not in B}
        else:
            names = sorted({x._name for x in gr._nodes_list()} | set(onames))
            ix = {nm: i for i, nm in enumerate(names)}
            M1, M2 = np.zeros((len(names),) * 2), np.zeros((len(names),) * 2)
            for (a, b, d), w in A.items():
                M1[ix[a], ix[b]] += w
                if not d:
                    M1[ix[b], ix[a]] += w
            for (a, b, d), w in B.items():
                M2[ix[a], ix[b]] += w
                if not d:
                    M2[ix[b], ix[a]] += w
            P = M1 @ M2
            np.fill_diagonal(P, 0)
            sym = np.allclose(P, P.T) and not any(d for (_a, _b, d) in A) and not any(d for (_a, _b, d) in B)
            out = {}
            ii, jj = np.nonzero(np.triu(P, 1) if sym else P)
            for i, j in zip(ii.tolist(), jj.tolist()):
                out[(names[i], names[j], not sym)] = float(P[i, j])
        from . import persist
        came_from = ws["current"]
        keep = {x._id for x in gr._nodes_list()}
        snap = persist.serialize(session, subset=keep)
        snap["edges"] = []
        extra = [nm for nm in dict.fromkeys(onames) if gr._nodes.get(nm) is None] if how in ("union", "multiply") else []
        taken = set(ws["stored"]) | {ws["current"]}
        base = str(name) if name else f"{came_from} {how} {other}"
        title, k = base, 2
        while title in taken:
            title, k = f"{base} {k}", k + 1
        session._switch_graph(title, snap)            # as subgraph() and project() do
        g2 = session.graph
        for nm in extra:
            g2.addNode(nm)
        if "weight" not in g2.edge_schema:
            g2.addEdgeField("weight", DOUBLE, 1.0)
        lacking = []
        if how != "multiply":
            for spec in data.get("edgeFields", []):
                g2.addEdgeField(spec["name"], spec["type"], spec["default"])
            lacking = [f for f in g2.edge_schema.values()
                       if not f.builtin and f.compute is None and f.name not in odefaults and f.name != "weight"]
        only_other = 0
        for k, w in out.items():
            a, b, d = k
            e = g2.addEdge(g2._nodes[a], g2._nodes[b], d)
            if how != "multiply":
                mine_vals = fields_of.get(k)
                only_other += mine_vals is None
                e._vals.update({f: v for f, v in (mine_vals if mine_vals is not None else ofields_of[k]).items()
                                if f not in ("node1", "node2", "directed")})
            e.weight = w
        if only_other and lacking:
            print(f"note: {only_other} edge{'s' * (only_other != 1)} only in {other!r} take the default of "
                  f"fields {other!r} lacks: " + ", ".join(f.name for f in lacking))
        session.scene()
        session._go_back(f"now in graph '{title}': {len(g2._nodes_list())} nodes, {len(out)} edges ({how}); ", came_from)

    @cmd
    def joinGraphs(others, how="parallel", tag="graph", name=None):
        """Joins this graph with one or more other graphs of the session into a
        new one, keeping every graph's node and edge fields (tidygraph's
        graph_join and bind_graphs). The result opens in a new tab; use(name)
        goes back. combineGraphs does set arithmetic on edges instead.

        Arguments:
            others  the name of another graph, or a list of names (see
                    graphNames())
            how     how to join them:
                      "parallel"  nodes matched by name; every edge kept, so
                                  a tie in two graphs becomes two parallel
                                  edges (multiEdges("lanes") draws them)
                      "disjoint"  nodes kept apart, the graphs side by side;
                                  a name already taken gets " (graph)" added
                      "sum"       nodes matched by name; one edge per pair,
                                  its weight the sum over the graphs
            tag     a text field naming the graph each edge ("parallel") or
                    node ("disjoint") came from; None for none
            name    the new graph's name (default: "<this> + <others>")

        Example:  joinGraphs("business", tag="relation")"""
        ws = getattr(session, "workspaces", None)
        how = str(how).lower()
        if how not in ("parallel", "disjoint", "sum"):
            raise GuessError('how should be "parallel", "disjoint" or "sum"')
        others = [str(o) for o in ([others] if isinstance(others, str) else others)]
        for o in others:
            if ws is None or o not in ws["stored"]:
                names = list(ws["stored"]) if ws else []
                raise GuessError(f"no other graph {o!r} (graphs: {', '.join(map(repr, names)) or 'only this one'})")
        from . import persist
        gr = g()
        came_from = ws["current"]
        out = persist.serialize(session, subset={x._id for x in gr._nodes_list()})
        # this graph's nodes and edges keep their places, so its bends and drawings stay valid
        parts = [(came_from, out["nodes"], out["edges"])]
        out["nodes"], out["edges"] = [], []
        for o in others:
            data = ws["stored"][o]
            for key in ("nodeFields", "edgeFields"):
                have = {f["name"] for f in out[key]}
                out[key] += [f for f in data.get(key, []) if f["name"] not in have]
            # a value a graph left at its field default is written out, as other graphs' defaults may differ
            ndef = {f["name"]: f["default"] for f in data.get("nodeFields", [])}
            edef = {f["name"]: f["default"] for f in data.get("edgeFields", [])}
            alive = [i for i, x in enumerate(data["nodes"]) if x.get("alive", True)]
            ix = {i: k for k, i in enumerate(alive)}
            parts.append((o, [{**x, "vals": {**ndef, **x["vals"]}} for x in (data["nodes"][i] for i in alive)],
                          [{**e, "s": ix[e["s"]], "t": ix[e["t"]], "vals": {**edef, **e["vals"]}}
                           for e in data["edges"] if e.get("alive", True) and e["s"] in ix and e["t"] in ix]))
        tag = None if tag is None or how == "sum" else str(getattr(tag, "name", tag))
        if tag:
            key = "edgeFields" if how == "parallel" else "nodeFields"
            out[key] = [f for f in out[key] if f["name"] != tag] + [{"name": tag, "type": "VARCHAR", "default": ""}]
        if how == "sum":
            out["bends"] = []                   # merged edges move, so bend indices would point elsewhere
            if not any(f["name"] == "weight" for f in out["edgeFields"]):
                out["edgeFields"].append({"name": "weight", "type": "DOUBLE", "default": 1.0})
        where, pairs, right = {}, {}, None       # node name -> index; edge key -> index; rightmost x so far
        for gname, nodes, edges in parts:
            xs = [x["vals"]["x"] for x in nodes if isinstance(x["vals"].get("x"), (int, float))]
            shift = 0.0
            if how == "disjoint" and xs and right is not None:
                shift = right + max(50.0, 0.1 * (max(xs) - min(xs))) - min(xs)
            local = []
            for x in nodes:
                nm = x["name"]
                if how == "disjoint" and nm in where:
                    nm = f"{nm} ({gname})"
                    while nm in where:
                        nm += "'"
                if nm in where:
                    k = where[nm]
                    for f, v in x["vals"].items():
                        out["nodes"][k]["vals"].setdefault(f, v)
                else:
                    vals = {f: v for f, v in x["vals"].items() if f != "name"}
                    if shift and "x" in vals:
                        vals["x"] += shift
                    if tag and how == "disjoint":
                        vals[tag] = gname
                    k = where[nm] = len(out["nodes"])
                    out["nodes"].append({"name": nm, "alive": True, "vals": vals})
                local.append(k)
            if xs:
                right = max(xs) + shift if right is None else max(right, max(xs) + shift)
            for e in edges:
                s, t = local[e["s"]], local[e["t"]]
                vals = {f: v for f, v in e["vals"].items() if f not in ("node1", "node2", "directed")}
                if how == "sum":
                    k = (s, t, True) if e["d"] else (min(s, t), max(s, t), False)
                    if k in pairs:
                        rec = out["edges"][pairs[k]]["vals"]
                        rec["weight"] = _num(rec.get("weight", 1.0)) + _num(vals.get("weight", 1.0))
                        continue
                    pairs[k] = len(out["edges"])
                    vals["weight"] = _num(vals.get("weight", 1.0))
                elif tag:
                    vals[tag] = gname
                out["edges"].append({"s": s, "t": t, "d": e["d"], "alive": True, "vals": vals})
        taken = set(ws["stored"]) | {came_from}
        base = str(name) if name else " + ".join([came_from] + others)
        title, k = base, 2
        while title in taken:
            title, k = f"{base} {k}", k + 1
        session._switch_graph(title, out)
        session.scene()
        session._go_back(f"now in graph '{title}': {len(out['nodes'])} nodes, {len(out['edges'])} edges ({how}); ",
                         came_from)

    # ---- edge directions ---------------------------------------------------------------

    def replace_edge(e, a, b, directed, **vals):
        gr = g()
        new = gr.addEdge(a, b, directed)
        for k, v in e._vals.items():
            if k not in ("node1", "node2", "directed"):
                new._vals[k] = v
        for k, v in vals.items():
            new._vals[k] = v
        gr._mark(new)
        return new

    @cmd
    def reverseEdges(seq=None):
        """Turns directed edges around (Pajek's Transpose). Fields are kept;
        undirected edges stay as they are. Returns the new edges; undo() turns
        them back.

        Arguments:
            seq  the edges to turn (default: every edge)"""
        gr = g()
        es = [e for e in (gr._edges_list() if seq is None else elements_of(seq)) if not isinstance(e, Node)
              and e._directed and gr._alive(e)]
        made = [replace_edge(e, e._n2, e._n1, True) for e in es]
        gr.remove(es, keep=False)
        note(f"reversed {len(made)} directed edges")
        return GSet(made, "reversed edges")

    @cmd
    def setDirected(seq, directed=True):
        """Makes edges directed, from their first node to their second, or
        undirected. Fields are kept. Returns the new edges; undo() turns them
        back. (toDirected and toUndirected change every edge, merging pairs.)

        Arguments:
            seq       the edges to change
            directed  true makes them directed; false undirected"""
        gr = g()
        want = bool(directed)
        es = [e for e in elements_of(seq) if not isinstance(e, Node) and e._directed != want and gr._alive(e)]
        made = [replace_edge(e, e._n1, e._n2, want) for e in es]
        gr.remove(es, keep=False)
        print(f"made {len(made)} edge{'' if len(made) == 1 else 's'} {'directed' if want else 'undirected'}")
        return GSet(made, "directed edges" if want else "undirected edges")

    @cmd
    def toUndirected(combine="sum", weight="weight", pairs=False):
        """Makes every directed edge undirected, merging a -> b and b -> a (and
        parallel edges) into one edge (Pajek's Arcs to Edges). Other fields
        come from the first edge. undo() goes back.

        Arguments:
            combine  the merged edge's weight from theirs: "sum", "max", "min"
                     or "mean"
            weight   the edge field to combine
            pairs    true merges each a -> b with one b -> a only (the one
                     whose fields agree most) and keeps every other edge on
                     its own, so two parallel streets stay two (osmnx's
                     to_undirected); edges already undirected stay as they
                     are

        Example: toUndirected(pairs=true)"""
        how = str(combine).lower()
        if how not in ("sum", "max", "min", "mean"):
            raise GuessError('combine should be "sum", "max", "min" or "mean"')
        gr = g()
        wname = str(getattr(weight, "name", weight))
        groups = defaultdict(list)
        for e in gr._edges_list():
            if e._directed:
                a, b = sorted((e._n1, e._n2), key=lambda x: x._id)
                groups[(a, b)].append(e)
        for e in gr._edges_list():                     # an undirected edge already there joins its pair
            if not e._directed:
                a, b = sorted((e._n1, e._n2), key=lambda x: x._id)
                if (a, b) in groups:
                    groups[(a, b)].append(e)
        items = list(groups.items())
        if pairs:
            items = [(ab, part) for ab, es in items for part in _pair_up(ab[0], es)]
        for (a, b), es in items:
            ws = [_num(_val(e, wname, 1.0)) for e in es]
            w = {"sum": sum(ws), "max": max(ws), "min": min(ws), "mean": sum(ws) / len(ws)}[how]
            replace_edge(es[0], a, b, False, **({wname: w} if wname in gr.edge_schema else {}))
            gr.remove(es, keep=False)
        merged = sum(len(es) > 1 for _ab, es in items)
        msg = f"{len(items)} undirected edges replace {sum(len(es) for _ab, es in items)} ({how} of {wname})"
        if merged and how == "sum" and wname in gr.edge_schema:
            msg += f"; {merged} pair{'s' if merged != 1 else ''} merged with their weights added (combine=\"max\" keeps the larger)"
        print(msg)

    def _pair_up(a, es):
        """The directed edges of one node pair as groups to merge: each a -> b with the
        b -> a whose fields agree with it most, the rest alone."""
        fwd = [e for e in es if e._directed and e._n1 is a]
        back = [e for e in es if e._directed and e._n1 is not a]
        out = []
        for e in fwd:
            if back:
                m = max(back, key=lambda x: sum(x._vals.get(k) == v for k, v in e._vals.items()))
                back.remove(m)
                out.append([e, m])
            else:
                out.append([e])
        return out + [[e] for e in back]

    @cmd
    def toDirected():
        """toDirected() replaces every undirected edge by two directed edges,
        one each way, with the same fields (Pajek's Edges to Arcs). undo()
        goes back."""
        gr = g()
        es = [e for e in gr._edges_list() if not e._directed]
        for e in es:
            replace_edge(e, e._n1, e._n2, True)
            if e._n1 is not e._n2:
                replace_edge(e, e._n2, e._n1, True)
        gr.remove(es, keep=False)
        print(f"{len(es)} undirected edges became {2 * len(es)} directed ones")

    @cmd
    def keepStrongest(k=3, weight="weight"):
        """Removes every edge that is not among the k strongest of at least one
        of its two nodes, Pajek's "all lines except
        k highest per vertex": a quick backbone for dense similarity networks.
        Ties at the k-th weight are kept. undo() brings the edges back.

        Arguments:
            k       how many strongest edges each node keeps
            weight  the edge field that measures strength"""
        k = int(k)
        if k < 1:
            raise GuessError("k should be 1 or more")
        gr = g()
        wname = str(getattr(weight, "name", weight))
        by = defaultdict(list)
        for e in gr._edges_list():
            for x in {e._n1, e._n2}:
                by[x].append(e)
        keep = set()
        for x, es in by.items():
            ws = sorted((_num(_val(e, wname, 1.0)) for e in es), reverse=True)
            cut = ws[min(k, len(ws)) - 1]
            keep.update(e._id for e in es if _num(_val(e, wname, 1.0)) >= cut)
        drop = [e for e in gr._edges_list() if e._id not in keep]
        gr.remove(drop)
        print(f"kept {len(gr._edges_list())} edges (each among the {k} strongest of a node by {wname}); "
              f"removed {len(drop)}")

    # ---- spectral layout ---------------------------------------------------------------

    @cmd
    def spectralLayout():
        """spectralLayout() places the nodes by the eigenvectors of the
        normalized Laplacian with the smallest non-zero eigenvalues (Hall 1970;
        Pajek's Layout/EigenValues): connected nodes land close and clusters
        separate, with no randomness. Each component is laid out on its own,
        then they are packed (binPackLayout). Components up to 1,500 nodes get
        exact eigenvectors; bigger ones Koren's power iteration (2003), which
        works from the edges alone."""
        from .layouts import _binpack_positions
        lay = session._layouts
        s = lay.snap()
        n = s.n
        keep = s.src != s.dst
        a = np.concatenate([s.src[keep], s.dst[keep]])
        b = np.concatenate([s.dst[keep], s.src[keep]])
        pair = np.unique(a.astype(np.int64) * n + b)            # one entry per ordered pair, as in the 0/1 matrix
        a, b = (pair // n).astype(np.intp), (pair % n).astype(np.intp)
        comp = _spectral_components(n, a, b)
        P = s.pos.copy()
        spacing = max(float(np.median(s.size)) * 4, 30.0) if n else 30.0
        order = np.argsort(comp, kind="stable")
        bounds = np.flatnonzero(np.diff(comp[order])) + 1
        for c in np.split(order, bounds) if n else []:
            if len(c) < 3:
                P[c] = s.pos[c[0]] + np.arange(len(c))[:, None] * spacing
                continue
            if len(c) <= 1500:
                M = np.zeros((len(c), len(c)))
                loc = np.full(n, -1, np.intp)
                loc[c] = np.arange(len(c))
                inside = loc[a] >= 0
                M[loc[a[inside]], loc[b[inside]]] = 1
                d = M.sum(1)
                inv = 1 / np.sqrt(d)
                L = np.eye(len(c)) - inv[:, None] * M * inv[None, :]
                _vals, vecs = np.linalg.eigh(L)
                X = vecs[:, 1:3] * inv[:, None]            # back to the random-walk eigenvectors
            else:
                X = _koren(c, a, b, n)
            X = X - X.mean(0)
            span = np.abs(X).max() or 1.0
            P[c] = X / span * spacing * math.sqrt(len(c)) - s.size[c] / 2
        s.write(P)
        s2 = lay.snap()
        lay.apply(s2, _binpack_positions(s2, True))

    # ---- signed partitioning -----------------------------------------------------------

    @cmd
    def signedClusters(count=2, sign="sign", alpha=0.5, restarts=50, seed=0, name="signed_class"):
        """Divides a signed network into groups as balanced as possible (Doreian
        and Mrvar 1996): it minimizes alpha x (negative ties inside groups) +
        (1 - alpha) x (positive ties between groups), weighted by |sign|, by
        moving nodes between groups from several random starts (single moves,
        then Kernighan-Lin passes). 0 error: a perfectly balanced
        (count-clusterable) network; each tie counts once (R's blockmodeling and
        signnet report twice the error). structuralBalance() is
        the two-camp test. Stores each node's group and returns the groups; the
        error is printed and kept as .error.

        Arguments:
            count     how many groups
            sign      the edge field holding each tie's sign: positive for
                      friendly ties, negative for hostile ones
            alpha     0..1: the weight of negative ties inside groups against
                      positive ties between them
            restarts  how many random starts to try (default 50)
            seed      random seed, for repeatable results
            name      the node field for each node's group"""
        k = int(count)
        a = float(alpha)
        if k < 1 or not 0 <= a <= 1:
            raise GuessError("count should be 1 or more and alpha between 0 and 1")
        gr = g()
        sname = str(getattr(sign, "name", sign))
        if sname not in gr.edge_schema:
            raise GuessError(f"no edge field {sname!r} (positive for friendly ties, negative for hostile ones)")
        nodes = gr._nodes_list()
        n = len(nodes)
        idx = {x: i for i, x in enumerate(nodes)}
        Pm, Nm = np.zeros((n, n)), np.zeros((n, n))
        for e in gr._edges_list():
            i, j = idx[e._n1], idx[e._n2]
            if i == j:
                continue
            v = _num(_val(e, sname), 0.0)
            M = Pm if v > 0 else Nm
            M[i, j] += abs(v)
            M[j, i] += abs(v)                         # direction doesn't matter for balance
        rng = np.random.default_rng(seed)

        def error(lab):
            same = lab[:, None] == lab[None, :]
            return (a * Nm[same].sum() + (1 - a) * Pm[~same].sum()) / 2
        best, best_err = None, math.inf
        rows = np.arange(n)
        for _ in range(max(1, int(restarts))):
            lab = rng.integers(k, size=n)
            H = np.eye(k)[lab]
            SP, SN = Pm @ H, Nm @ H                   # ties of each node into each group

            def move(v, t):
                c = lab[v]
                SP[:, c] -= Pm[:, v]
                SN[:, c] -= Nm[:, v]
                SP[:, t] += Pm[:, v]
                SN[:, t] += Nm[:, v]
                lab[v] = t
            improved = True
            while improved:
                improved = False
                for v in rng.permutation(n):
                    c = lab[v]
                    gain = a * (SN[v] - SN[v, c]) + (1 - a) * (SP[v, c] - SP[v])
                    t = int(np.argmin(gain))
                    if gain[t] < -1e-12:
                        move(v, t)
                        improved = True
                if improved or k < 2:
                    continue
                # a Kernighan-Lin pass: make the best move of each still-unmoved node in turn, even
                # uphill, then keep the best prefix; it climbs out of the optima single moves stop at
                locked, done, total, best_total, keep = np.zeros(n, bool), [], 0.0, -1e-12, 0
                for _step in range(n):
                    here = (rows, lab)
                    G = a * (SN - SN[here][:, None]) + (1 - a) * (SP[here][:, None] - SP)
                    G[here] = np.inf
                    G[locked] = np.inf
                    v, t = divmod(int(np.argmin(G)), k)
                    if not np.isfinite(G[v, t]):
                        break
                    total += G[v, t]
                    done.append((v, lab[v]))
                    move(v, t)
                    locked[v] = True
                    if total < best_total:
                        best_total, keep = total, len(done)
                for v, c in reversed(done[keep:]):
                    move(v, c)
                improved = keep > 0
            err = error(lab)
            if err < best_err - 1e-12:
                best, best_err = lab.copy(), float(err)
        groups = [[nodes[i] for i in np.flatnonzero(best == c)] for c in range(k)]
        ranked, result = ranked_field(name, [grp for grp in groups if grp])
        out = result(ranked, "group")
        object.__setattr__(out, "error", best_err)      # an attribute of the result, not a node field
        empty = k - len(ranked)
        print(f"{len(ranked)} groups ({name}); error {best_err:g} "
              f"(alpha {a:g}: negative ties inside + positive ties between)"
              + (f"; {empty} of the {k} groups came out empty: the best split needs fewer" if empty else ""))
        return out


def _spectral_components(n, a, b):
    """Component label per node from the (symmetric) edge arrays: min-label propagation."""
    lab = np.arange(n)
    while len(a):
        new = lab.copy()
        np.minimum.at(new, a, lab[b])
        new = new[new]                                  # jump: follow labels to their own labels
        if (new == lab).all():
            break
        lab = new
    return lab


def _koren(c, a, b, n, dims=2, tol=1e-11, max_steps=50000):
    """The random-walk eigenvectors 2..dims+1 of one component (Koren, "On spectral graph
    drawing", 2003): power iteration on (I + D^-1 A) / 2, D-orthogonal to the earlier ones."""
    loc = np.full(n, -1, np.intp)
    loc[c] = np.arange(len(c))
    inside = loc[a] >= 0
    ea, eb = loc[a[inside]], loc[b[inside]]
    k = len(c)
    deg = np.bincount(ea, minlength=k).astype(float)
    rng = np.random.default_rng(0)
    U = [np.ones(k) / math.sqrt(k)]
    for _ in range(dims):
        u = rng.standard_normal(k)
        u /= np.linalg.norm(u)
        for _step in range(max_steps):
            prev = u
            for w in U:                                 # D-orthogonalize against the earlier vectors
                u = u - (u @ (deg * w)) / (w @ (deg * w)) * w
            u = 0.5 * (u + np.bincount(ea, u[eb], minlength=k) / deg)
            u /= np.linalg.norm(u) or 1.0
            if abs(u @ prev) > 1 - tol:
                break
        U.append(u)
    return np.stack(U[1:], 1)


def _pathfinder_closest(n, edges, rr, q):
    """For each (edge, a, b, length): how closely a path of at most q steps (any number when q is
    None) joins a to b, a path's length being its steps' r-norm (r = inf: its longest step).
    Only the rows of edge tails are searched, a block of sources at a time: Dijkstra on w^r in
    igraph for finite r and any number of steps, else rounds of relaxation over the edges."""
    tails = np.array([x[1] for x in edges], np.intp)
    heads = np.array([x[2] for x in edges], np.intp)
    lens = np.array([x[3] for x in edges], float)
    back = np.array([not x[0]._directed for x in edges], bool)
    src = np.concatenate([tails, heads[back]])                 # arcs: undirected edges both ways
    dst = np.concatenate([heads, tails[back]])
    inf_r = math.isinf(rr)
    w = np.concatenate([lens, lens[back]])
    if not inf_r:
        w = w ** rr
    out = np.full(len(edges), np.inf)
    if not len(edges):
        return out
    sources = np.unique(tails)
    from . import igr
    ig = igr.module()
    if not inf_r and q is None and ig is not None:
        H = ig.Graph(n=n, edges=list(zip(src.tolist(), dst.tolist())), directed=True)
        wl = w.tolist()
        for lo in range(0, len(sources), 256):
            S = sources[lo:lo + 256]
            rows = np.array(H.distances(source=S.tolist(), weights=wl, mode="out"), float)
            k = np.searchsorted(S, tails)
            mine = (k < len(S)) & (S[np.minimum(k, len(S) - 1)] == tails)
            out[mine] = rows[k[mine], heads[mine]]
        return out ** (1 / rr)
    o = np.argsort(dst, kind="stable")                         # arcs by head, for per-head minima
    src_o, w_o = src[o], w[o]
    uh, first = np.unique(dst[o], return_index=True)
    block = max(1, 4_000_000 // max(len(src), n))
    rounds = q if q is not None else n - 1
    for lo in range(0, len(sources), block):
        S = sources[lo:lo + block]
        P = np.full((len(S), n), np.inf)
        P[np.arange(len(S)), S] = 0.0
        for _ in range(rounds):
            cand = np.maximum(P[:, src_o], w_o) if inf_r else P[:, src_o] + w_o
            best = np.minimum.reduceat(cand, first, axis=1)
            new = P.copy()
            new[:, uh] = np.minimum(P[:, uh], best)
            if np.array_equal(new, P):
                break
            P = new
        k = np.searchsorted(S, tails)
        mine = (k < len(S)) & (S[np.minimum(k, len(S) - 1)] == tails)
        out[mine] = P[k[mine], heads[mine]]
    return out if inf_r else out ** (1 / rr)
