"""Graph summaries (docs/archive/SUMMARIZATION_PLAN.md), written from the papers.

    structures(k=10)      VoG (Koutra, Kang, Vreeken and Faloutsos 2014): the graph as a
                          short list of cliques, stars, chains and bipartite cores,
                          kept when they shorten its description (MDL)
    snapGroups(dept, k)   k-SNAP (Tian, Hankins and Patel 2008): split attribute groups until
                          members of a group link to the same other groups
    supergraph()          MDL supernodes, superedges and corrections (Navlakha, Rastogi and
                          Shrivastava 2008), lossless or lossy
"""
import math
from collections import deque

from .model import INT, NODE, GSet, GuessError, as_field

LOG2_C0 = math.log2(2.865064)          # Rissanen's universal code for integers


def LN(n):
    """Bits to encode a positive integer (Rissanen 1983)."""
    n = int(n)
    if n < 1:
        return 0.0
    bits, x = LOG2_C0, math.log2(n)
    while x > 0:
        bits += x
        x = math.log2(x) if x > 1 else 0
    return bits


def lchoose(n, k):
    """log2 of n choose k."""
    if k < 0 or k > n:
        return 0.0
    return (math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)) / math.log(2)


def area_bits(ones, cells):
    """Bits for which of `cells` 0/1 cells are 1, given their count: the count, then each
    cell at its optimal (empirical) code length."""
    if cells <= 0:
        return 0.0
    bits = math.log2(cells + 1)
    for c in (ones, cells - ones):
        if 0 < c < cells:
            bits -= c * math.log2(c / cells)
    return bits


# ---- fitting each structure to a candidate set of nodes --------------------------

def _edges_in(S, nb):
    return {(a, b) for a in S for b in nb[a] & S if a < b}


def _pairs(xs, ys=None):
    if ys is None:
        xs = sorted(xs)
        return {(xs[i], xs[j]) for i in range(len(xs)) for j in range(i + 1, len(xs))}
    return {(min(a, b), max(a, b)) for a in xs for b in ys if a != b}


def _bfs(S, nb, start):
    dist, q = {start: 0}, deque([start])
    while q:
        u = q.popleft()
        for v in nb[u] & S:
            if v not in dist:
                dist[v] = dist[u] + 1
                q.append(v)
    return dist


def _two_sides(S, nb):
    """Split S in two, most edges across: BFS parity, then moves while one helps."""
    side = {}
    for s in sorted(S):
        if s in side:
            continue
        for v, d in _bfs(S, nb, s).items():
            side[v] = d % 2
    for _ in range(10):
        moved = False
        for v in sorted(S):
            same = sum(1 for w in nb[v] & S if side[w] == side[v])
            if same > len(nb[v] & S) - same:
                side[v] = 1 - side[v]
                moved = True
        if not moved:
            break
    A = {v for v in S if side[v] == 0}
    return A, S - A


def _chain_order(S, nb):
    """A linear order of S along its longest stretch: from one end of a (pseudo)diameter,
    by distance from it, ties by distance from the other end."""
    a = max(_bfs(S, nb, min(S)).items(), key=lambda kv: (kv[1], -kv[0]))[0]
    da = _bfs(S, nb, a)
    b = max(da.items(), key=lambda kv: (kv[1], -kv[0]))[0]
    db = _bfs(S, nb, b)
    far = max(da.values()) + 1
    return sorted(S, key=lambda v: (da.get(v, far), -db.get(v, 0), v))


def noise_bits(ones, cells, q):
    """Bits for `ones` edges among `cells` cells left to the network's error code, whose
    density is q: what a candidate costs when no structure explains it."""
    if not 0 < q < 1:
        return 0.0
    return -ones * math.log2(q) - (cells - ones) * math.log2(1 - q)


def label(S, nb, n, q):
    """The structure that describes the nodes S (and their edges) in the fewest bits:
    (type, cost, null cost, parts, predicted cells, exact cells). Full types predict cells
    as edges, errors paid on top; near types spell out their area exactly."""
    S = set(S)
    s = len(S)
    E = _edges_in(S, nb)
    area = s * (s - 1) // 2
    null = noise_bits(len(E), area, q)
    out = []

    def err(pred, exact=frozenset()):
        # missing edges where the structure predicts them; edges it leaves unexplained stay
        # in the network's error code (density q), as in the whole-network total
        hit = len(E & pred)
        miss = len(pred) - hit
        rest = area - len(pred) - len(exact)
        extra = len(E) - hit - len(E & exact)
        return area_bits(miss, len(pred)) + noise_bits(extra, rest, q)

    allp = _pairs(S)
    base = LN(s) + lchoose(n, s)
    out.append(("clique", base + err(allp), {"nodes": sorted(S)}, allp, frozenset()))
    out.append(("near clique", base + area_bits(len(E), area), {"nodes": sorted(S)}, frozenset(), frozenset(allp)))
    hub = max(S, key=lambda v: (len(nb[v] & S), -v))
    spokes = S - {hub}
    pred = _pairs([hub], spokes)
    out.append(("star", LN(s - 1) + math.log2(n) + lchoose(n - 1, s - 1) + err(pred),
                {"hub": hub, "spokes": sorted(spokes)}, pred, frozenset()))
    A, B = _two_sides(S, nb)
    if A and B:
        cross = _pairs(A, B)
        bb = LN(len(A)) + LN(len(B)) + lchoose(n, len(A)) + lchoose(n - len(A), len(B))
        out.append(("bipartite core", bb + err(cross), {"left": sorted(A), "right": sorted(B)}, cross, frozenset()))
        on = sum(1 for c in cross if c in E)
        out.append(("near bipartite core", bb + area_bits(on, len(cross)) + err(frozenset(), frozenset(cross)),
                    {"left": sorted(A), "right": sorted(B)}, frozenset(), frozenset(cross)))
    order = _chain_order(S, nb)
    pred = {(min(x, y), max(x, y)) for x, y in zip(order, order[1:])}
    out.append(("chain", LN(s - 1) + sum(math.log2(n - i) for i in range(s)) + err(pred),
                {"order": order}, pred, frozenset()))
    kind, cost, parts, pred, exact = min(out, key=lambda r: r[1])
    return kind, cost, null, parts, frozenset(pred), frozenset(exact)


# ---- candidates: SlashBurn ----------------------------------------------------------

def candidates(nb, hubs=None, smallest=3, communities=()):
    """Candidate node sets (Kang and Faloutsos's SlashBurn, as VoG): repeatedly remove the
    top hubs of the giant piece; each hub's neighborhood is a candidate, and so is every
    piece that falls off the giant one."""
    n = len(nb)
    k = max(1, int(0.005 * n)) if hubs is None else max(1, int(hubs))
    left = {v for v in range(n) if nb[v]}
    out, seen = [], set()

    def add(S):
        f = frozenset(S)
        if len(f) >= smallest and f not in seen:
            seen.add(f)
            out.append(f)
    while len(left) >= smallest:
        top = sorted(left, key=lambda v: (-len(nb[v] & left), v))[:k]
        for h in top:
            near = nb[h] & left
            add({h} | near)
            # the hub's side of a bipartite core: nodes sharing two or more of its neighbors
            twins = {u for x in near for u in nb[x] & left if u != h}
            twins = {u for u in twins if len(nb[u] & near) >= 2}
            if twins:
                add({h} | twins | {x for x in near if len(nb[x] & twins) >= 1})
        left -= set(top)
        pieces, todo = [], set(left)
        while todo:
            s = min(todo)
            piece = set(_bfs(left, nb, s))
            todo -= piece
            pieces.append(piece)
        if not pieces:
            break
        pieces.sort(key=lambda p: (-len(p), min(p)))
        for p in pieces[1:]:
            add(p)
        left = pieces[0]
    if communities:
        for c in communities:
            add(c)
    return out


# ---- the summary: greedy selection by total description length ---------------------

class Coding:
    """The bits of a model (chosen structures) plus its errors over the whole graph:
    cells predicted as edges but missing, and edges no structure explains."""

    def __init__(self, n, E):
        self.n, self.E = n, E
        self.N = n * (n - 1) // 2
        self.P, self.X = set(), set()        # cells predicted as edges; cells spelled out exactly
        self.model = 0.0
        self.p = self.p1 = self.x = self.x1 = 0   # predicted cells / edges among them; exact cells / edges

    def bits(self, model=None, p=None, p1=None, x=None, x1=None):
        model, p, p1 = (self.model if model is None else model), (self.p if p is None else p), (self.p1 if p1 is None else p1)
        x, x1 = (self.x if x is None else x), (self.x1 if x1 is None else x1)
        rest = self.N - p - x
        return model + area_bits(p - p1, p) + area_bits(len(self.E) - p1 - x1, rest)

    def trial(self, cost, pred, exact):
        E = self.E
        ex = exact - self.X                  # newly spelled out; some may have been predicted
        was_p = ex & self.P
        pr = pred - self.P - self.X - exact  # newly predicted
        p = self.p - len(was_p) + len(pr)
        p1 = self.p1 - len(was_p & E) + len(pr & E)
        x, x1 = self.x + len(ex), self.x1 + len(ex & E)
        return self.bits(self.model + cost, p, p1, x, x1), (cost, p, p1, x, x1, ex, was_p, pr)

    def take(self, delta):
        cost, self.p, self.p1, self.x, self.x1, ex, was_p, pr = delta
        self.model += cost
        self.X |= ex
        self.P -= was_p
        self.P |= pr


def summarize(nb, method="greedy", k=None, hubs=None):
    """VoG: (structures in order, bits of the graph as noise, bits with the summary).
    Each structure: dict(type, nodes, parts, gain)."""
    n = len(nb)
    E = {(a, b) for a in range(n) for b in nb[a] if a < b}
    rows = []
    q = len(E) / (n * (n - 1) / 2) if n > 1 else 0.0
    comms = []
    if n >= 3:
        import networkx as nx
        from . import igr
        G = nx.Graph()
        G.add_nodes_from(range(n))
        G.add_edges_from(E)
        comms = [set(c) for c in igr.louvain(G, weight=None, seed=0)]
    for S in candidates(nb, hubs, communities=comms):
        kind, cost, null, parts, pred, exact = label(S, nb, n, q)
        while 3 < len(S) <= 60:
            # trim: drop the member with the fewest ties inside while that saves more
            weakest = min(S, key=lambda v: (len(nb[v] & S), v))
            T = S - {weakest}
            trial = label(T, nb, n, q)
            if trial[2] - trial[1] <= null - cost:
                break
            S, (kind, cost, null, parts, pred, exact) = T, trial
        if null - cost > 0:
            rows.append({"type": kind, "nodes": sorted(S), "parts": parts, "gain": null - cost,
                         "cost": cost, "pred": pred, "exact": exact})
    rows.sort(key=lambda r: (-r["gain"], r["nodes"]))
    code = Coding(n, E)
    empty = code.bits()
    if method == "top":
        chosen = rows[:k] if k else rows
        for r in chosen:
            code.take(code.trial(r["cost"], r["pred"], r["exact"])[1])
        return chosen, empty, code.bits()
    chosen, now = [], empty
    for r in rows:
        after, delta = code.trial(r["cost"], r["pred"], r["exact"])
        if after < now:
            code.take(delta)
            now = after
            chosen.append(r)
            if k and len(chosen) >= k:
                break
    return chosen, empty, now


# ---- k-SNAP --------------------------------------------------------------------------

def ksnap(nb, start, k):
    """Top-down k-SNAP: from the groups `start` (a group id per node), repeatedly split the
    group whose members disagree most about linking to some other group (participation
    ratio p near 1/2: delta = |G| min(p, 1 - p)) into those with a tie there and those
    without, until k groups or every group agrees. Returns (group per node, [delta after
    each split])."""
    group = list(start)
    n = len(nb)

    def delta_of(group):
        members = {}
        for v in range(n):
            members.setdefault(group[v], []).append(v)
        best, total = None, 0.0
        for g, vs in members.items():
            hits = {}
            for v in vs:
                for t in {group[w] for w in nb[v]}:
                    hits[t] = hits.get(t, 0) + 1
            for t, h in hits.items():
                d = min(h, len(vs) - h)
                total += d
                if d and (best is None or (d, -g, -t) > (best[0], -best[1], -best[2])):
                    best = (d, g, t)
        return best, total, members

    best, total, members = delta_of(group)
    trace = [total]
    while len(members) < k and best is not None:
        _d, g, t = best
        new = max(members) + 1
        for v in members[g]:
            if not any(group[w] == t for w in nb[v]):
                group[v] = new
        best, total, members = delta_of(group)
        trace.append(total)
    return group, trace


# ---- MDL supergraph (Navlakha et al. 2008, randomized greedy) ----------------------------

def _pair_cost(e, pairs):
    """Bits-free MDL cost of the edges between two supernodes: a superedge plus the missing
    pairs as removals, or each edge as an addition."""
    return min(pairs - e + 1, e) if e else 0


class Super:
    def __init__(self, nb):
        n = len(nb)
        self.members = {v: [v] for v in range(n)}
        self.of = list(range(n))
        self.cnt = {v: {w: 1 for w in nb[v]} for v in range(n)}   # supernode -> {supernode: edges}

    def pairs(self, a, b):
        sa = len(self.members[a])
        return sa * (sa - 1) // 2 if a == b else sa * len(self.members[b])

    def cost(self, a):
        return sum(_pair_cost(e // 2 if t == a else e, self.pairs(a, t)) for t, e in self.cnt[a].items())

    def merged(self, a, b):
        """Edge counts of a+b (inner edges counted twice, as in cnt) and its cost."""
        ca, cb = self.cnt[a], self.cnt[b]
        c = {}
        for src in (ca, cb):
            for t, e in src.items():
                t = a if t in (a, b) else t
                c[t] = c.get(t, 0) + e
        size = len(self.members[a]) + len(self.members[b])
        cost = 0
        for t, e in c.items():
            pairs = size * (size - 1) // 2 if t == a else size * len(self.members[t])
            cost += _pair_cost(e // 2 if t == a else e, pairs)
        return c, cost

    def merge(self, a, b):
        c, _ = self.merged(a, b)
        for t in self.cnt[b]:
            if t not in (a, b):
                del self.cnt[t][b]
        for t, e in c.items():
            if t != a:
                self.cnt[t][a] = e
        self.cnt[a] = c
        del self.cnt[b]
        for v in self.members[b]:
            self.of[v] = a
        self.members[a] += self.members.pop(b)


def supergraph_of(nb, seed=0, candidates=200):
    """Randomized greedy merging (Navlakha et al.): take a random unfinished supernode, merge
    it with the supernode two hops away that saves the largest share of their cost, or mark
    it finished when none saves. Returns the Super state."""
    import random
    rng = random.Random(seed)
    S = Super(nb)
    todo = sorted(S.members)
    where = {a: i for i, a in enumerate(todo)}

    def drop(a):
        i = where.pop(a)
        last = todo.pop()
        if i < len(todo):
            todo[i] = last
            where[last] = i
    while todo:
        a = todo[rng.randrange(len(todo))]
        near = {u for t in S.cnt[a] for u in S.cnt[t] if u != a}
        if len(near) > candidates:
            # shortcut: hubs see most of the graph two hops out; sample, as SWeG/SSumM do
            near = rng.sample(sorted(near), candidates)
        ca, best, pick = S.cost(a), 0.0, None
        for b in sorted(near):
            cab = ca + S.cost(b)
            if cab:
                saving = (cab - S.merged(a, b)[1]) / cab
                if saving > best + 1e-12:
                    best, pick = saving, b
        if pick is None:
            drop(a)
            continue
        if pick in where:
            drop(pick)
        S.merge(a, pick)
    return S


def encode(S, nb):
    """Superedges and corrections: (superedges [(a, b)], additions [(u, v)], removals [(u, v)])."""
    sup, add, rem = [], [], []
    for a in sorted(S.cnt):
        for t, e in sorted(S.cnt[a].items()):
            if t < a:
                continue
            e = e // 2 if t == a else e
            pairs = S.pairs(a, t)
            A = S.members[a]
            cells = ([(A[i], A[j]) for i in range(len(A)) for j in range(i + 1, len(A))] if t == a
                     else [(u, v) for u in A for v in S.members[t]])
            if pairs - e + 1 < e:
                sup.append((a, t))
                rem += [(u, v) for u, v in cells if v not in nb[u]]
            else:
                add += [(u, v) for u, v in cells if v in nb[u]]
    return sup, add, rem


def rebuild(S, sup, add, rem):
    """The edge set the summary describes (lossless when add/rem are the full corrections)."""
    edges = set()
    for a, t in sup:
        A = S.members[a]
        if a == t:
            edges |= {frozenset((A[i], A[j])) for i in range(len(A)) for j in range(i + 1, len(A))}
        else:
            edges |= {frozenset((u, v)) for u in A for v in S.members[t]}
    edges -= {frozenset(c) for c in rem}
    return edges | {frozenset(c) for c in add}


# ---- the commands --------------------------------------------------------------------

def _tile_points(r):
    """A canonical drawing for each kind of structure, in [-1, 1]^2, with at most 24 nodes:
    (node ids shown, points)."""
    kind, parts = r["type"], r["parts"]
    if kind == "star":
        spokes = parts["spokes"][:23]
        pts = [(0.0, 0.0)] + [(math.cos(2 * math.pi * i / len(spokes)), math.sin(2 * math.pi * i / len(spokes)))
                              for i in range(len(spokes))]
        return [parts["hub"]] + spokes, pts
    if kind.endswith("bipartite core"):
        L, R = parts["left"][:12], parts["right"][:12]
        col = lambda xs, x: [(x, -1 + 2 * (i + 0.5) / len(xs)) for i in range(len(xs))]
        return L + R, col(L, -0.7) + col(R, 0.7)
    if kind == "chain":
        order = parts["order"][:24]
        m = len(order)
        return order, [(-1 + 2 * i / max(m - 1, 1), 0.25 if i % 2 else -0.25) for i in range(m)]
    ids = parts["nodes"][:24]
    return ids, [(math.cos(2 * math.pi * i / len(ids) - math.pi / 2), math.sin(2 * math.pi * i / len(ids) - math.pi / 2))
                 for i in range(len(ids))]


COLORS = {"clique": 0xd95f02, "near clique": 0xe6ab02, "star": 0x1b9e77, "chain": 0x7570b3,
          "bipartite core": 0xe7298a, "near bipartite core": 0x66a61e}


def install(session):
    g = lambda: session.graph

    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    @cmd
    def structures(k=10, method="greedy", panel=False, collapse=False, side="right", name="structure", show=True):
        """Summarizes the network as a short list of familiar
        shapes (VoG, Koutra et al. 2014): cliques and near cliques, stars,
        chains, and bipartite cores (full or near). Candidates come from
        repeatedly removing the biggest hubs (SlashBurn): each hub's
        neighborhood, and the pieces that break off. Each is labeled with the
        shape that describes it in the fewest bits, and a shape is kept only
        if it makes the description of the whole network (shapes plus their
        missing and extra edges) shorter: minimum description length.
        Returns the shapes as rows (type, nodes, size, bits saved, and the
        parts: hub and spokes, left and right sides of a core, or a chain's
        order), largest saving first. Direction is ignored.

        Arguments:
            k         how many shapes to return (0: all of them)
            method    "greedy" keeps a shape if the description gets shorter;
                      "top" keeps the k best by their own saving instead
            panel     true draws the shapes in a gallery (click one to select
                      it)
            collapse  true folds each shape into one node
            side      where the gallery goes: "right", or "bottom" (a row
                      under the graph)
            name      the node field that gets each node's first shape number
                      (-1 for none)
            show      false skips the printed summary and table

        Example: structures(k=5, panel=true)"""
        from .motifcounts import _simple
        if method not in ("greedy", "top"):
            raise GuessError('method= is "greedy" (keep a shape if the description gets shorter) or "top" (the k best)')
        gr = g()
        nodes, nb = _simple(gr)
        if sum(map(len, nb)) == 0:
            raise GuessError("structures needs some edges")
        chosen, empty, now = summarize(nb, method, None)
        if not chosen:
            print("no structure makes the description shorter: small or dense networks often have none "
                  "(naming a structure's members costs more than its edges save)")
            return []
        rows = chosen[:int(k)] if k else chosen
        f = gr.node_schema.get(str(name)) or gr.addNodeField(str(name), INT, -1)
        for v in nodes:
            f.set(v, -1)
        for i, r in enumerate(rows):
            for x in r["nodes"]:
                if f.get(nodes[x]) == -1:
                    f.set(nodes[x], i)
        out = []
        for r in rows:
            members = [nodes[x] for x in r["nodes"]]
            gs = GSet(members, f"{r['type']} of {len(members)}")
            row = {"type": r["type"], "nodes": gs, "size": len(members), "bits": round(r["gain"], 1)}
            for key, ids in r["parts"].items():      # hub/spokes, left/right (the core's two sides) or order
                if key == "nodes":
                    continue
                row[key] = nodes[ids] if key == "hub" else [nodes[x] for x in ids]
            out.append(row)
        if show:
            covered = set().union(*(set(r["pred"]) | set(r["exact"]) for r in chosen)) if chosen else set()
            m = sum(map(len, nb)) // 2
            inside = sum(1 for a, b in covered if b in nb[a])
            print(f"{len(chosen)} structure{'s' if len(chosen) != 1 else ''}; {len(rows)} shown. The network takes {empty:,.0f} bits as noise "
                  f"and {now:,.0f} with them ({1 - now / empty:.0%} shorter); they cover {inside / m:.0%} of the edges.")
            counts = {}
            for r in chosen:
                counts[r["type"]] = counts.get(r["type"], 0) + 1
            print("  " + ", ".join(f"{c} {t}{'s' if c > 1 else ''}" for t, c in sorted(counts.items(), key=lambda kv: -kv[1])))
            session.emit({"type": "out", "gid": session.graph_gen, "segs": [{"tbl": {
                "cols": ["#", "type", "size", "bits saved"],
                "rows": [[i, r["type"], r["size"], r["bits"]] for i, r in enumerate(out)]},
                "a": f"{len(out)} structures"}]})
        if panel and rows:
            from .clusterview import emit_tiles
            tiles = []
            for i, r in enumerate(rows[:40]):
                ids, pts = _tile_points(r)
                pos = {x: j for j, x in enumerate(ids)}
                col = COLORS.get(r["type"], 0x888888)
                edges = [c for x in ids for y in nb[x] if y in pos and x < y for c in (pos[x], pos[y])]
                more = len(r["nodes"]) - len(ids)
                tiles.append({"label": f"{i}  {r['type']}", "caption": f"{len(r['nodes'])} nodes  {r['gain']:,.0f} bits",
                              "tip": [f"{r['type']} of {len(r['nodes'])} nodes" + (f" ({more} not drawn)" if more > 0 else ""),
                                      f"saves {r['gain']:,.1f} bits"],
                              "nodes": [c for (x, y) in pts for c in (x, y, 1.0, col)], "edges": edges, "directed": False,
                              "ids": [["n", nodes[x]._id] for x in r["nodes"]]})
            emit_tiles(session, "structures", "structures (VoG)", tiles, side=side)
        if collapse:
            used = set()
            for i, r in enumerate(rows):
                if used & set(r["nodes"]):
                    continue                       # a node can be in one meta-node only
                used |= set(r["nodes"])
                session.ns["collapse"](GSet([nodes[x] for x in r["nodes"]]), f"{r['type']} {i}")
        return out

    @cmd
    def snapGroups(by=None, k=10, name="snap_class", show=True):
        """Groups nodes by a field and then by how they connect (k-SNAP, Tian et
        al. 2008): it starts from the groups of `by` and repeatedly splits the
        group whose members disagree most about linking to some other group,
        into those with a tie there and those without, until there are k
        groups or every member of a group links to the same groups. Returns
        the field; collapseBy(snap_class) then draws the summary. Direction
        is ignored.

        Arguments:
            by    a node field or a list of them to start from (default: one
                  group of every node)
            k     the most groups to end with (at least as many as `by` gives)
            name  the node field that gets each node's group number
            show  false skips printing each group with its values and the
                  groups it links to

        Example: snapGroups(dept, 10)"""
        from .motifcounts import _simple
        gr = g()
        nodes, nb = _simple(gr)
        fields = [] if by is None else [as_field(gr, f, "snapGroups", (NODE,)) for f in (by if isinstance(by, (list, tuple)) else [by])]
        keys = [tuple(f.get(v) for f in fields) for v in nodes]
        ids = {key: i for i, key in enumerate(sorted(set(keys), key=lambda t: tuple(str(x) for x in t)))}
        start = [ids[key] for key in keys]
        if int(k) < len(ids):
            raise GuessError(f"k={k} is fewer than the {len(ids)} groups of {', '.join(f.name for f in fields)}; "
                             f"k-SNAP only splits groups (try k={len(ids)} or more)")
        group, trace = ksnap(nb, start, int(k))
        order = {gid: i for i, gid in enumerate(sorted(set(group), key=lambda gid: (min(i for i, x in enumerate(group) if x == gid))))}
        f = gr.node_schema.get(str(name)) or gr.addNodeField(str(name), INT, 0)
        for v, gid in zip(nodes, group):
            f.set(v, order[gid])
        if show:
            members = {}
            for i, gid in enumerate(group):
                members.setdefault(order[gid], []).append(i)
            rows = []
            for c, vs in sorted(members.items()):
                links = {}
                for v in vs:
                    for t in {order[group[w]] for w in nb[v]}:
                        links[t] = links.get(t, 0) + 1
                vals = sorted({keys[v] for v in vs}, key=str)
                rows.append([c, len(vs), "; ".join(", ".join(map(str, t)) for t in vals[:3]) + (" …" if len(vals) > 3 else ""),
                             " ".join(f"{t}({h / len(vs):.0%})" for t, h in sorted(links.items()))])
            stop = "every group links alike" if trace[-1] == 0 else f"{trace[-1]:,.0f} memberships still disagree"
            print(f"{len(members)} groups from {len(ids)} after {len(trace) - 1} splits; {stop}.")
            session.emit({"type": "out", "gid": session.graph_gen, "segs": [{"tbl": {
                "cols": [name, "size", "values", "links to (share of members)"], "rows": rows}, "a": f"{len(rows)} groups"}]})
        return f

    @cmd
    def supergraph(lossless=True, name="supernode", collapse=False, seed=0, show=True):
        """Compresses the network into supernodes (groups of nodes), superedges
        (every pair across two supernodes, or inside one, is linked) and
        corrections (edges to add or remove), merging nodes two steps apart
        while the total shrinks (minimum description length; Navlakha et al.
        2008). With the corrections it rebuilds the network exactly. Returns a
        dict: supernodes (sets of two or more nodes), superedges (pairs of
        supernode numbers), add and remove (pairs of nodes). Direction is
        ignored.

        Arguments:
            lossless  false drops the corrections and reports how many pairs
                      the summary gets wrong
            name      the node field that gets each node's supernode number
            collapse  true folds supernodes of two or more nodes into
                      meta-nodes (as collapseBy(supernode, smallest=2))
            seed      random seed for the order nodes are merged in
            show      false skips printing the sizes

        Example: supergraph()"""
        from .motifcounts import _simple
        gr = g()
        nodes, nb = _simple(gr)
        m = sum(map(len, nb)) // 2
        if not m:
            raise GuessError("supergraph needs some edges")
        S = supergraph_of(nb, seed=int(seed))
        sup, add, rem = encode(S, nb)
        num = {a: i for i, a in enumerate(sorted(S.members, key=lambda a: (-len(S.members[a]), a)))}
        f = gr.node_schema.get(str(name)) or gr.addNodeField(str(name), INT, 0)
        for v in range(len(nodes)):
            f.set(nodes[v], num[S.of[v]])
        wrong = 0
        if not lossless:
            E = {frozenset((a, b)) for a in range(len(nb)) for b in nb[a] if a < b}
            wrong = len(rebuild(S, sup, [], []) ^ E)
        big = sum(1 for a in S.members if len(S.members[a]) > 1)
        if show:
            size = len(sup) + (len(add) + len(rem) if lossless else 0)
            print(f"{len(S.members):,} supernode{'s' if len(S.members) != 1 else ''} ({big:,} of two or more nodes) "
                  f"and {len(sup):,} superedge{'s' if len(sup) != 1 else ''}"
                  + (f", with {len(add):,} edges to add and {len(rem):,} to remove: {size:,} items for {m:,} edges "
                     f"({1 - size / m:.0%} smaller)" if lossless else
                     f": {size:,} items for {m:,} edges ({1 - size / m:.0%} smaller); without the corrections "
                     f"{wrong:,} pairs are wrong ({wrong / m:.0%} of the edge count)"))
        if collapse:
            session.ns["collapseBy"](f, smallest=2)
        pair = lambda c: (nodes[c[0]], nodes[c[1]])
        return {"supernodes": [GSet([nodes[v] for v in S.members[a]], f"supernode {num[a]}")
                               for a in sorted(num, key=num.get) if len(S.members[a]) > 1],
                "superedges": sorted((min(num[a], num[t]), max(num[a], num[t])) for a, t in sup),
                "add": [pair(c) for c in add] if lossless else [], "remove": [pair(c) for c in rem] if lossless else [],
                "wrong": wrong}

    session.choices.setdefault("structures.method", ["greedy", "top"])
    session.choices.setdefault("structures.side", ["right", "bottom"])
