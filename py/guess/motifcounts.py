"""Counting small patterns, after the survey of Yin et al., "Motif counting in complex
networks" (ACM Computing Surveys 59, 2027):

    cliqueCensus(maxSize)     how many cliques of each size (kClist: Danisch, Balalau &
                              Sozio 2018, over a degeneracy order)
    typedMotifs(field)        triangles and open paths by the types of their nodes (typed
                              motifs, Rossi et al. 2019), against shuffled types

Direction is ignored, and so are self-loops and repeated edges. Butterflies and
bitriangles of two-mode networks are in twomode.py.
"""
import numpy as np

from .model import INT, NODE, Field, GuessError


def _simple(graph):
    nodes = graph._nodes_list()
    idx = {v: i for i, v in enumerate(nodes)}
    nb = [set() for _ in nodes]
    for e in graph._edges_list():
        a, b = idx[e._n1], idx[e._n2]
        if a != b:
            nb[a].add(b)
            nb[b].add(a)
    return nodes, nb


def degeneracy_order(nb):
    """Nodes in degeneracy order (repeatedly the one of least remaining degree; Matula & Beck)."""
    n = len(nb)
    deg = [len(x) for x in nb]
    buckets = [set() for _ in range(max(deg, default=0) + 1)]
    for v, d in enumerate(deg):
        buckets[d].add(v)
    done, order, d = [False] * n, [], 0
    for _ in range(n):
        d = max(0, d - 1)
        while not buckets[d]:
            d += 1
        v = buckets[d].pop()
        done[v] = True
        order.append(v)
        for u in nb[v]:
            if not done[u]:
                buckets[deg[u]].discard(u)
                deg[u] -= 1
                buckets[deg[u]].add(u)
    return order


def clique_counts(nb, max_size=None, limit=50_000_000):
    """({size: number of cliques}, {size: per-node array}) for sizes 1.., each clique found
    once by growing it only toward later nodes of a degeneracy order (kClist)."""
    n = len(nb)
    rank = [0] * n
    for i, v in enumerate(degeneracy_order(nb)):
        rank[v] = i
    out = [{u for u in nb[v] if rank[u] > rank[v]} for v in range(n)]
    counts, per = {}, {}
    steps = 0
    clique = []

    def grow(cand):
        nonlocal steps
        k = len(clique) + 1
        for u in cand:
            steps += 1
            if steps > limit:
                raise GuessError(f"cliqueCensus: more than {limit:,} cliques; try a smaller maxSize")
            clique.append(u)
            counts[k] = counts.get(k, 0) + 1
            arr = per.setdefault(k, np.zeros(n, np.int64))
            for w in clique:
                arr[w] += 1
            if max_size is None or k < max_size:
                grow(cand & out[u])
            clique.pop()
    grow(set(range(n)))
    return counts, per


def wedges_and_triangles(nb):
    """Open paths a - c - b (center c, a < b) as arrays, and triangles as rows (x < y < z)."""
    from .twomode import _wedges
    n = len(nb)
    c, a, b = _wedges(nb, range(n))
    keys = np.array(sorted(x * n + y for x in range(n) for y in nb[x] if y > x), np.int64)
    k = a * n + b
    pos = np.searchsorted(keys, k)
    closed = (pos < len(keys)) & (keys[np.minimum(pos, max(len(keys) - 1, 0))] == k) if len(keys) else np.zeros(len(k), bool)
    tri = closed & (c < a)                        # a triangle once, from its lowest node
    T = np.stack([c[tri], a[tri], b[tri]], 1)
    return (c[~closed], a[~closed], b[~closed]), T


def install(session):
    def g():
        return session.graph

    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    @cmd
    def cliqueCensus(maxSize=None, perNode=False, limit=50_000_000):
        """Counts the cliques of every size from 3 up (groups where everyone is
        linked to everyone; a triangle is a 3-clique), every clique, not just the
        largest ones, which largestCliques() gives. Each clique is found once,
        grown only toward later nodes of a degeneracy order (kClist, Danisch et
        al. 2018): quick on sparse graphs, but dense ones can have very many
        cliques. Direction is ignored. Returns {size: count}.

        Arguments:
            maxSize  the largest clique size to count, e.g. 5 (default: no limit)
            perNode  true also stores in each node how many cliques of each size
                     it is in, in fields cliques3, cliques4, ...
            limit    stop with an error after this many cliques (default 50
                     million)"""
        if maxSize is not None and int(maxSize) < 3:
            raise GuessError("cliqueCensus: maxSize should be at least 3")
        nodes, nb = _simple(g())
        counts, per = clique_counts(nb, None if maxSize is None else int(maxSize), int(limit))
        sizes = [k for k in sorted(counts) if k >= 3]
        if perNode:
            for k in sizes:
                f = g().addNodeField(f"cliques{k}", INT, 0)
                for v, c in zip(nodes, per[k].tolist()):
                    f.set(v, int(c))
        session.say_table(["size", "cliques", "nodes in them"],
                          [[k, counts[k], (str(int((per[k] > 0).sum())), [nodes[i] for i in np.flatnonzero(per[k])])]
                           for k in sizes], ann="clique census" + (" (per node: cliques3, ...)" if perNode else ""))
        return {k: counts[k] for k in sizes}

    @cmd
    def typedMotifs(field, trials=20, seed=0, panel=False, side="right", show=True):
        """Counts triangles and open paths (two links sharing a node, the third pair
        unlinked) by the values of a node field on their nodes (typed motifs,
        Rossi et al. 2019): how many triangles have all three nodes in one
        department, how many paths run A-B-A (B in the middle) or A-A-B, and so
        on. Nodes without a value are left out. The table lists the 40 most
        unusual (all are returned), the panel 30. Direction is ignored. Returns a
        row per pattern: {"motif", "types", "count", "random", "sd", "z"}, most
        unusual first.

        Arguments:
            field   the node field of types
            trials  how many times to compare each count with the field's values
                    shuffled among the nodes, keeping the network as it is: z =
                    (count - shuffled mean) / shuffled sd (sd taken as at least 1,
                    so a mix shuffling almost never makes needs more than a few
                    cases to stand out), so a large z marks a mix of types far
                    commoner than the types alone would give (homophily at the
                    level of triangles and paths); 0 just counts (default 20)
            seed    random seed for the shuffles
            panel   true draws the patterns in a gallery beside the network,
                    nodes colored by type; clicking one selects the nodes in that
                    pattern
            side    where the gallery goes: "right", or "bottom" for a row under
                    the network
            show    true prints the table

        Example: typedMotifs(dept)"""
        f = field if isinstance(field, Field) else g().node_schema.get(str(getattr(field, "name", field)))
        if f is None or f.kind != NODE:
            raise GuessError("typedMotifs needs a node field, e.g. typedMotifs(dept)")
        trials = int(trials)
        if trials < 0 or trials == 1:
            raise GuessError("typedMotifs: trials should be 0 (no comparison) or at least 2")
        nodes, nb = _simple(g())
        vals = [f.get(v) for v in nodes]
        freq = {}
        for x in vals:
            if x is not None:
                freq[x] = freq.get(x, 0) + 1
        types = sorted(freq, key=lambda x: (-freq[x], str(x)))
        K = len(types)
        if K == 0:
            raise GuessError(f"typedMotifs: no node has a value of {f.name}")
        if K > 100:
            raise GuessError(f"typedMotifs: {f.name} has {K} values, too many kinds of pattern to compare; "
                             "group them into fewer classes first")
        code = {x: i for i, x in enumerate(types)}
        L = np.array([code.get(x, -1) for x in vals], np.int64)
        (pc, pa, pb), T = wedges_and_triangles(nb)
        # leave out patterns touching a node without a value
        keep = (L[pc] >= 0) & (L[pa] >= 0) & (L[pb] >= 0)
        pc, pa, pb = pc[keep], pa[keep], pb[keep]
        T = T[(L[T] >= 0).all(1)] if len(T) else T.reshape(0, 3)

        def keys_of(lab):
            # triangle: its sorted types; path: (end, center, end) with the ends sorted
            tri = np.sort(lab[T], 1) if len(T) else np.zeros((0, 3), np.int64)
            ends = np.sort(np.stack([lab[pa], lab[pb]], 1), 1) if len(pa) else np.zeros((0, 2), np.int64)
            tk = (tri[:, 0] * K + tri[:, 1]) * K + tri[:, 2]
            pk = K ** 3 + (ends[:, 0] * K + lab[pc]) * K + ends[:, 1]
            return tk, pk

        tk, pk = keys_of(L)
        allk = np.concatenate([tk, pk])
        obs = dict(zip(*[x.tolist() for x in np.unique(allk, return_counts=True)]))
        runs = []
        if trials:
            rng = np.random.default_rng(seed)
            has = np.flatnonzero(L >= 0)
            for _ in range(trials):
                lab = L.copy()
                lab[has] = rng.permutation(L[has])
                a, b = keys_of(lab)
                runs.append(dict(zip(*[x.tolist() for x in np.unique(np.concatenate([a, b]), return_counts=True)])))
        keys = sorted(set(obs) | {k for r in runs for k in r})

        def describe(k):
            if k < K ** 3:
                t = (k // (K * K), (k // K) % K, k % K)
                return "triangle", [types[i] for i in t]
            k -= K ** 3
            t = (k // (K * K), (k // K) % K, k % K)
            return "path", [types[i] for i in t]       # end, center, end
        rows = []
        for k in keys:
            motif, ts = describe(k)
            row = {"motif": motif, "types": ts, "count": obs.get(k, 0), "random": None, "sd": None, "z": None}
            if runs:
                xs = np.array([r.get(k, 0) for r in runs], float)
                row["random"], row["sd"] = float(xs.mean()), float(xs.std())
                # the spread counts as at least 1: a mix that shuffling almost never makes would
                # otherwise get a huge z from a handful of cases
                row["z"] = (row["count"] - row["random"]) / max(row["sd"], 1.0)
            rows.append((k, row))
        if runs:
            rows.sort(key=lambda kr: (kr[1]["z"] is None, -abs(kr[1]["z"] or 0), -kr[1]["count"]))
        else:
            rows.sort(key=lambda kr: -kr[1]["count"])

        # the nodes in each pattern, for pointing and clicking
        node_sets = {}
        if show or panel:
            for key_arr, cols in ((tk, [T[:, 0], T[:, 1], T[:, 2]] if len(T) else []), (pk, [pc, pa, pb])):
                if not len(key_arr):
                    continue
                order = np.argsort(key_arr, kind="stable")
                ks, starts = np.unique(key_arr[order], return_index=True)
                bounds = list(starts[1:]) + [len(order)]
                for kk, s0, s1 in zip(ks.tolist(), starts.tolist(), bounds):
                    sel = order[s0:s1]
                    node_sets[kk] = np.unique(np.concatenate([c[sel] for c in cols]))

        def label(row):
            ts = [str(x) for x in row["types"]]
            return " · ".join(ts) if row["motif"] == "triangle" else "–".join(ts)

        if show:
            head = ["motif", "types", "count"] + (["random", "z"] if runs else [])
            table = []
            for k, row in rows[:40]:
                ids = node_sets.get(k)
                cell = (str(row["count"]), [nodes[i] for i in ids]) if ids is not None and row["count"] else row["count"]
                extra = []
                if runs:
                    extra = [f"{row['random']:,.1f}", "" if row["z"] is None else f"{row['z']:+.1f}"]
                table.append([row["motif"], label(row), cell] + extra)
            session.say_table(head, table, ann=f"triangles and paths by {f.name}"
                              + (f", against {trials} shuffles of {f.name}" if runs else "")
                              + (" (a path's middle type is its center)" if any(r["motif"] == "path" for _k, r in rows) else "")
                              + (f"; the {40} most unusual of {len(rows)} shown, all returned" if len(rows) > 40 else ""))
        if panel:
            from .clusterview import emit_tiles
            from .colors import distinctColors
            pal = [int("%02x%02x%02x" % tuple(int(x) for x in c.split(",")[:3]), 16) for c in distinctColors(K)]
            tiles = []
            for k, row in rows[:30]:
                ids = [code[x] for x in row["types"]]
                if row["motif"] == "triangle":
                    pts, edges = [(0.0, -1.0), (0.87, 0.5), (-0.87, 0.5)], [0, 1, 1, 2, 0, 2]
                else:                                   # end, center, end: the center on top
                    pts, edges = [(-0.87, 0.5), (0.0, -1.0), (0.87, 0.5)], [0, 1, 1, 2]
                z = row["z"]
                tiles.append({"label": label(row),
                              "caption": f"{row['count']:,}" + ("" if z is None else f"  z {z:+.1f}"),
                              "tip": [f"{row['count']:,} {row['motif']}s {label(row)}"]
                              + ([f"shuffled: {row['random']:,.1f} ± {row['sd']:,.1f}" + ("" if z is None else f", z {z:+.1f}")]
                                 if runs else []),
                              "nodes": [c for (x, y), t in zip(pts, ids) for c in (x, y, 1.0, pal[t])],
                              "edges": edges, "directed": False,
                              "ids": [["n", nodes[i]._id] for i in node_sets.get(k, [])]})
            emit_tiles(session, f"typed:{f.name}", f"triangles and paths by {f.name}", tiles, side=side)
        return [row for _k, row in rows]

    session.choices.setdefault("typedMotifs.side", ["right", "bottom"])
