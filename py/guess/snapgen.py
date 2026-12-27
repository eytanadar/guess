"""Growing, sampling and inferring networks, ported from SNAP.

    makeForestFire(n)            the forest fire model (Leskovec, Kleinberg &
                                 Faloutsos, "Graphs over time", KDD 2005)
    sampleGraph(n, method)       a sample of the current graph in a new tab
                                 (Leskovec & Faloutsos, "Sampling from large
                                 graphs", KDD 2006)
    inferNetwork(times, model)   who infects whom, from infection times:
                                 NetInf (Gomez-Rodriguez, Leskovec & Krause,
                                 "Inferring networks of diffusion and influence",
                                 KDD 2010) and NetRate (Gomez-Rodriguez, Balduzzi
                                 & Schoelkopf, "Uncovering the temporal dynamics
                                 of diffusion networks", ICML 2011)

Ported from SNAP (snap-core/ff.cpp, snap-core/subgraph.h,
snap-adv/cascnetinf.cpp, snap-adv/cascdynetinf.cpp), BSD-3-Clause,
Copyright (c) 2007-2019 Jure Leskovec.
"""
import csv
import heapq
import math
import os
import random

import numpy as np

from . import igr, persist
from .model import DOUBLE, EDGE, INT, Field, GuessError, Node, as_field, scatter_position, note

EPS = 1e-64           # SNAP's probability of an infection with no known parent


def forest_fire(n, forward, backward, rnd):
    """SNAP's TForestFire::BurnGeoFire growth: [(new, old), ...] edges, node k arriving at step k."""
    out, inn, edges = [[] for _ in range(n)], [[] for _ in range(n)], []

    def geo(p):                       # links to burn: 0, 1, 2, ... with mean p / (1 - p)
        k = 0
        while rnd.random() < p:
            k += 1
        return k

    for new in range(1, n):
        amb = rnd.randrange(new)
        burned, burning = {amb}, [amb]
        while burning:
            nxt = []
            for v in burning:
                for nbrs, p in ((out[v], forward), (inn[v], backward)):
                    k = geo(p) if p > 0 else 0
                    alive = [u for u in nbrs if u not in burned]
                    if k and alive:
                        rnd.shuffle(alive)
                        for u in alive[:k]:
                            burned.add(u)
                            nxt.append(u)
            burning = nxt
        for u in sorted(burned):
            edges.append((new, u))
            out[new].append(u)
            inn[u].append(new)
    return edges


# ---- inference ------------------------------------------------------------------
DELAYS = ("exponential", "powerlaw", "rayleigh")


def _log_density(dt, delay, alpha):
    """log of the transmission likelihood after a delay dt (SNAP's TCascade::TransProb)."""
    if delay == "exponential":
        return np.log(alpha) - alpha * dt
    if delay == "powerlaw":
        return np.log(alpha - 1) - alpha * np.log(np.maximum(dt, 1e-12))
    return np.log(alpha * np.maximum(dt, 1e-300)) - 0.5 * alpha * dt ** 2


def _hazard_survival(dt, delay):
    """NetRate's per-unit-rate hazard H and cumulative hazard Psi (rate a: hazard a*H, survival exp(-a*Psi))."""
    if delay == "exponential":
        return np.ones_like(dt), dt
    if delay == "powerlaw":                      # delta = 1 time unit
        d = np.maximum(dt, 1.0)
        return 1.0 / d, np.log(d)
    return dt, 0.5 * dt ** 2


def cascade_pairs(cascades, N):
    """Every (earlier, later) pair inside each cascade, as arrays: cascade, source, target,
    delay and the target's infection slot (one slot per (cascade, node) infection)."""
    C, S, D, DT, SL = [], [], [], [], []
    slot = 0
    for c, (nodes, times) in enumerate(cascades):
        later = times[:, None] < times[None, :]
        a, b = np.nonzero(later)
        C.append(np.full(len(a), c))
        S.append(nodes[a])
        D.append(nodes[b])
        DT.append(times[b] - times[a])
        SL.append(slot + b)
        slot += len(nodes)
    cat = (lambda xs, t: np.concatenate(xs).astype(t) if xs else np.zeros(0, t))
    return cat(C, int), cat(S, int), cat(D, int), cat(DT, float), cat(SL, int), slot


def netinf(cascades, N, k, delay, alpha):
    """Greedy NetInf with lazy (CELF) evaluation: [(src, dst, marginal gain), ...] in order chosen."""
    _C, S, D, DT, SL, slots = cascade_pairs(cascades, N)
    if not len(S):
        return []
    LP = _log_density(DT, delay, alpha)
    key = S.astype(np.int64) * N + D
    order = np.argsort(key, kind="stable")
    key, LP, SL = key[order], LP[order], SL[order]
    uniq, starts = np.unique(key, return_index=True)
    ends = np.append(starts[1:], len(key))
    cur = np.full(slots, math.log(EPS))         # each infection's best parent so far (log-likelihood)
    gains = np.add.reduceat(np.maximum(0.0, LP - cur[SL]), starts)
    heap = [(-g, e) for e, g in enumerate(gains)]
    heapq.heapify(heap)
    chosen = []
    while heap and len(chosen) < k:
        _g, e = heapq.heappop(heap)
        s, t = starts[e], ends[e]
        g = float(np.maximum(0.0, LP[s:t] - cur[SL[s:t]]).sum())
        if heap and g < -heap[0][0]:             # stale: put back with its true gain (submodular)
            heapq.heappush(heap, (-g, e))
            continue
        if g <= 0:
            break
        np.maximum.at(cur, SL[s:t], LP[s:t])
        chosen.append((int(uniq[e] // N), int(uniq[e] % N), g))
    return chosen


def netrate(cascades, N, delay, horizon, iters=2000, tol=1e-7):
    """NetRate: each node's incoming rates maximize its convex log-likelihood (survival of
    the nodes that didn't infect it, hazard of those that might have). Solved per node
    by the EM / minorise-maximize fixed point a <- a * H'(1 / Ha) / Psi, which keeps rates
    non-negative and climbs to the same optimum as SNAP's projected gradient.
    Returns {(src, dst): rate}."""
    ends = [(t[-1] if horizon is None else t[0] + horizon) for _n, t in cascades]
    surv = []                                      # per cascade: Psi(T_c - t_j) for its nodes
    total = np.zeros(N)
    for (nodes, times), T in zip(cascades, ends):
        _h, psi = _hazard_survival(np.maximum(T - times, 0.0), delay)
        surv.append(psi)
        np.add.at(total, nodes, psi)
    where = [[] for _ in range(N)]                 # node -> [(cascade, position)]
    for c, (nodes, _t) in enumerate(cascades):
        for p, v in enumerate(nodes):
            where[v].append((c, p))
    rates = {}
    for i in range(N):
        if not where[i]:
            continue
        L = total.copy()
        rows = []
        for c, p in where[i]:
            nodes, times = cascades[c]
            L[nodes] -= surv[c]                    # j's survival only counts where i stayed uninfected
            before = times < times[p]
            if before.any():
                h, psi = _hazard_survival(times[p] - times[before], delay)
                np.add.at(L, nodes[before], psi)
                rows.append((nodes[before], h))
        if not rows:
            continue
        cand = np.unique(np.concatenate([r[0] for r in rows]))
        col = {v: k for k, v in enumerate(cand)}
        H = np.zeros((len(rows), len(cand)))
        for r, (js, h) in enumerate(rows):
            np.add.at(H[r], [col[j] for j in js], h)
        Lc = np.maximum(L[cand], 1e-12)
        a = np.full(len(cand), 1.0 / max(Lc.mean(), 1e-12))
        for _ in range(iters):
            new = a * (H.T @ (1.0 / (H @ a))) / Lc
            done = np.abs(new - a).max() <= tol * max(new.max(), 1e-12)
            a = new
            if done:
                break
        for j, r in zip(cand, a):
            rates[(int(j), i)] = float(r)
    return rates


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def fresh_name(base):
        ws = session.workspaces
        taken = set(ws["stored"]) | {ws["current"]}
        name, k = base, 2
        while name in taken:
            name, k = f"{base} {k}", k + 1
        return name

    # ---- forest fire -------------------------------------------------------------
    @cmd
    def makeForestFire(n, forward=0.37, backward=0.32, seed=0, directed=True, layout=True):
        """Grows a network by the forest fire model (Leskovec, Kleinberg & Faloutsos
        2005; ported from SNAP): each new node picks a random existing node as its
        ambassador and links to it, then "burns" outwards: from every node reached
        it follows a random number of that node's out-links (geometric, mean
        forward / (1 - forward)) and in-links (mean backward / (1 - backward)) to
        nodes not yet reached, and links to every node the fire reaches. Like real
        networks it gets heavy-tailed degrees, communities and densification
        (edges grow faster than nodes, so the mean degree rises) with a shrinking
        diameter. The field `born` gives every node's and edge's arrival step, so
        revealUpTo(step) replays the growth.

        Arguments:
            n         how many nodes
            forward   forward burning probability (0.37 is the paper's value;
                      higher values give much denser graphs)
            backward  backward burning probability (0.32 is the paper's value)
            seed      random seed (the same seed gives the same graph)
            directed  true: edges point from the new node to the old one; false:
                      undirected
            layout    true lays the new graph out (frLayout up to 3000 nodes)"""
        n, forward, backward = int(n), float(forward), float(backward)
        if n < 2:
            raise GuessError("makeForestFire: n should be at least 2")
        if not (0 <= forward < 1 and 0 <= backward < 1):
            raise GuessError("makeForestFire: forward and backward are probabilities below 1")
        edges = forest_fire(n, forward, backward, random.Random(seed))
        gr = session.graph
        gr.clear()
        nb = gr.addNodeField("born", INT, 0)
        eb = gr.addEdgeField("born", INT, 0)
        nodes = []
        for i in range(n):
            v = gr.addNode(f"nd{i}")
            v.label = f"nd{i}"
            v.x, v.y = scatter_position(v._name)
            nb.set(v, i)
            nodes.append(v)
        for a, b in edges:
            eb.set(gr.addEdge(nodes[a], nodes[b], bool(directed)), a)
        session.scene()
        if layout and n > 0:
            session.lay_out_generated(n)
        note(f"generated makeForestFire: {n} nodes, {len(edges)} edges")

    # ---- sampling ----------------------------------------------------------------
    def stats(nodes, edges):
        import networkx as nx
        G = nx.Graph()
        G.add_nodes_from(nodes)
        G.add_edges_from((a, b) for a, b in edges if a != b)
        n = G.number_of_nodes()
        return {"nodes": n, "edges": len(edges), "mean degree": round(2 * len(edges) / n, 3) if n else 0,
                "clustering": round(igr.average_clustering(G), 4) if n else 0,
                "components": nx.number_connected_components(G)}

    @cmd
    def sampleGraph(n, method="forestfire", seed=0, name=None, seeds=None):
        """Opens a sample of the current graph in a new tab (keeping fields,
        positions and look; use() goes back) and shows how it compares with the
        whole: nodes, edges, mean degree, clustering and components. Methods
        (Leskovec & Faloutsos 2006):
          "forestfire"  burn outwards from a random node, following a geometric
                        number of each reached node's links (mean 2.3, ignoring
                        direction), restarting elsewhere when the fire dies; the
                        sample keeps the edges among the burned nodes. Best at
                        keeping degree and clustering shapes
          "randomwalk"  walk from a random node, flying back to it with
                        probability 0.15 a step (jumping to a new start if
                        stuck); edges among the visited nodes
          "nodes"       n nodes chosen at random and the edges among them
                        (sparser than the original)
          "edges"       random edges and their ends, until about n nodes
                        (keeps only the chosen edges; favors hubs)
        and the schemes of survey and measurement studies (Crane 2018, ch. 3):
          "snowball"    from `seeds` random people, ask each for their contacts,
                        then ask those, wave by wave, until about n nodes; the
                        last wave isn't asked, so ties among its members are
                        missing
          "ego"         random egos, each with their contacts and the ties among
                        those (the ego networks a survey collects)
          "traceroute"  shortest paths from `seeds` random sources to random
                        targets (as traceroute maps the Internet), keeping only
                        the edges on the paths; it makes even a random graph's
                        degrees look heavy-tailed

        Arguments:
            n       about how many nodes to sample
            method  one of the methods above
            seed    random seed (the same seed gives the same sample)
            name    name of the new tab (default: the graph's name + " sample")
            seeds   number of starting points for "snowball" and "traceroute"
                    (default: 1 and 3)

        Example: sampleGraph(100)"""
        gr = session.graph
        nodes = gr._nodes_list()
        n = int(n)
        if not 0 < n <= len(nodes):
            raise GuessError(f"sampleGraph: n should be between 1 and the number of nodes ({len(nodes)})")
        methods = ("forestfire", "randomwalk", "nodes", "edges", "snowball", "ego", "traceroute")
        if method not in methods:
            raise GuessError(f"sampleGraph: method should be one of {', '.join(map(repr, methods))}")
        rnd = random.Random(seed)
        all_edges = [e for e in gr._edges_list()]
        nbrs = {v._id: [] for v in nodes}
        via = {v._id: {} for v in nodes}         # neighbor -> an edge id joining them
        for e in all_edges:
            if e._n1 is not e._n2:
                nbrs[e._n1._id].append(e._n2._id)
                nbrs[e._n2._id].append(e._n1._id)
                via[e._n1._id].setdefault(e._n2._id, e._id)
                via[e._n2._id].setdefault(e._n1._id, e._id)
        ids = [v._id for v in nodes]
        eids = None
        if method == "nodes":
            picked = set(rnd.sample(ids, n))
        elif method == "edges":
            picked, eids = set(), set()
            order = all_edges[:]
            rnd.shuffle(order)
            for e in order:
                if len(picked) >= n:
                    break
                picked.update((e._n1._id, e._n2._id))
                eids.add(e._id)
            rest = [i for i in ids if i not in picked]   # too few edges: fill up with isolated nodes
            picked.update(rnd.sample(rest, max(0, n - len(picked))))
        elif method == "forestfire":
            picked = set()
            while len(picked) < n:
                start = rnd.choice([i for i in ids if i not in picked])
                picked.add(start)
                burning = [start]
                while burning and len(picked) < n:
                    nxt = []
                    for v in burning:
                        k = 0
                        while rnd.random() < 0.7:           # p_f = 0.7: mean 2.3 links
                            k += 1
                        alive = [u for u in set(nbrs[v]) if u not in picked]
                        rnd.shuffle(alive)
                        for u in alive[:k]:
                            if len(picked) >= n:
                                break
                            picked.add(u)
                            nxt.append(u)
                    burning = nxt
        elif method == "snowball":
            picked, asked = set(), set()
            while len(picked) < n:
                wave = rnd.sample([i for i in ids if i not in picked], min(int(seeds or 1), n - len(picked)))
                picked.update(wave)
                while wave and len(picked) < n:
                    asked.update(wave)
                    nxt = sorted({u for v in wave for u in nbrs[v]} - picked)
                    rnd.shuffle(nxt)
                    nxt = nxt[:n - len(picked)]          # the last wave is cut at random
                    picked.update(nxt)
                    wave = nxt
            eids = {e._id for e in all_edges if e._n1._id in picked and e._n2._id in picked
                    and (e._n1._id in asked or e._n2._id in asked)}
        elif method == "ego":
            picked, eids = set(), set()
            egos = ids[:]
            rnd.shuffle(egos)
            for ego in egos:
                if len(picked) >= n:
                    break
                net = {ego, *nbrs[ego]}
                picked |= net
                eids.update(e._id for e in all_edges if e._n1._id in net and e._n2._id in net)
        elif method == "traceroute":
            from collections import deque
            picked, eids = set(), set()
            sources = rnd.sample(ids, min(int(seeds or 3), len(ids)))
            for _ in range(50 * n):
                if len(picked) >= n:
                    break
                s, t = rnd.choice(sources), rnd.choice(ids)
                prev, q = {s: None}, deque([s])
                while q and t not in prev:             # BFS: one shortest path, as a route table gives
                    v = q.popleft()
                    for u in nbrs[v]:
                        if u not in prev:
                            prev[u] = v
                            q.append(u)
                if t not in prev:
                    continue
                picked.add(t)
                while prev[t] is not None:
                    eids.add(via[prev[t]][t])
                    t = prev[t]
                    picked.add(t)
        else:
            picked = set()
            while len(picked) < n:
                start = rnd.choice([i for i in ids if i not in picked])
                v, idle = start, 0
                picked.add(v)
                while len(picked) < n and idle < 100 * n:
                    if rnd.random() < 0.15 or not nbrs[v]:
                        v = start
                    if nbrs[v]:
                        v = rnd.choice(nbrs[v])
                    idle = idle + 1 if v in picked else 0
                    picked.add(v)
        if eids is None:
            kept = [(e._n1._id, e._n2._id) for e in all_edges if e._n1._id in picked and e._n2._id in picked]
        else:
            kept = [(e._n1._id, e._n2._id) for e in all_edges if e._id in eids]
        before = stats(ids, [(e._n1._id, e._n2._id) for e in all_edges])
        after = stats(picked, kept)
        came = session.workspaces["current"]
        data = persist.serialize(session, subset=picked, edge_subset=eids)
        session._switch_graph(fresh_name(str(name) if name else f"{came} sample"), data)
        session._go_back(f"now in graph '{session.workspaces['current']}' ({method} sample of '{came}'); ", came)
        from .outformats import Formatted, to_format
        rows = [{"measure": k, "original": before[k], "sample": after[k]} for k in before]
        return Formatted(rows, to_format(session, "table"))

    @cmd
    def densification(time, steps=20, show=True):
        """Asks whether a growing network gets denser: as it grows, edges e(t) ~
        nodes(t)^a (Leskovec, Kleinberg & Faloutsos 2005). The network at time t
        is the edges up to t and the nodes they touch; repeated ties between the
        same two nodes count once. a = 1: mean degree stays the same as it grows
        (sparse, as most models assume); a > 1: it densifies (1.1-1.7 in citation,
        patent and collaboration networks); a = 2: a fixed share of all pairs
        (dense, as graphon models imply). Returns {"a", "points"}.

        Arguments:
            time   edge field (a number or date) saying when each edge appeared
            steps  at how many times to measure the network
            show   true draws the log-log line with its fit

        Example: densification(year)"""
        import numpy as np
        f = as_field(session.graph, time, "densification's time", (EDGE,))
        timed = sorted(((f.get(e), e) for e in session.graph._edges_list() if f.get(e) not in (None, "")),
                       key=lambda p: p[0])
        if len(timed) < 3:
            raise GuessError(f"densification: too few edges with a {f.name}")
        times = sorted({tv for tv, _e in timed})
        marks = [times[round(i * (len(times) - 1) / max(1, int(steps) - 1))] for i in range(int(steps))]
        points, seen, pairs, k = [], set(), set(), 0
        for m in sorted(set(marks)):
            while k < len(timed) and timed[k][0] <= m:
                e = timed[k][1]
                seen.update((e._n1._id, e._n2._id))
                pairs.add(frozenset((e._n1._id, e._n2._id)))   # a repeated tie is no new edge
                k += 1
            points.append((len(seen), len(pairs)))
        x, y = np.log([p[0] for p in points]), np.log([p[1] for p in points])
        if len(set(x.tolist())) < 2:
            raise GuessError("densification: the network doesn't grow over these times")
        a, c = np.polyfit(x, y, 1)
        a = round(float(a), 3)
        print(f"edges grow as nodes^{a} ({'densifying' if a > 1.05 else 'constant mean degree' if a > 0.95 else 'sparsifying'};"
              f" {points[0][0]} -> {points[-1][0]} nodes, {points[0][1]} -> {points[-1][1]} edges)")
        if show:
            fit = [(nn, float(np.exp(c)) * nn ** a) for nn, _ in points]
            session.ns["plotLine"]({"network": points, f"fit: nodes^{a}": fit}, title="Densification",
                                   xlabel="nodes", ylabel="edges", log=True, dots=True, dashed=[f"fit: nodes^{a}"])
        return {"a": a, "points": points}

    # ---- network inference ---------------------------------------------------------
    def node_key(x):
        return x._name if isinstance(x, Node) else str(x)

    def field_cascade(f):
        gr = session.graph
        if isinstance(f, str):
            if f not in gr.node_schema:
                raise GuessError(f"inferNetwork: there's no node field '{f}'")
            f = gr.node_schema[f]
        out = {}
        for v in gr._nodes_list():
            t = f.get(v)
            if t is not None and t != "" and float(t) >= 0:
                out[v._name] = float(t)
        return out

    def read_cascades(time):
        """Cascades as [{node name: time}, ...] from any of inferNetwork's input forms."""
        if isinstance(time, Field) or (isinstance(time, str) and time in session.graph.node_schema):
            return [field_cascade(time)]
        if isinstance(time, str):
            if not os.path.isfile(time):
                raise GuessError(f"inferNetwork: {time!r} is neither a node field nor a file")
            with open(time, newline="") as fh:
                rows = [r for r in csv.reader(fh) if r and any(x.strip() for x in r)]
            try:
                float(rows[0][-1])
            except (ValueError, IndexError):
                rows = rows[1:]                   # a header
            if rows and len(rows[0]) not in (2, 3):
                raise GuessError("inferNetwork: the CSV should have columns cascade,node,time (or node,time)")
            time = [tuple(r) if len(r) == 3 else ("1",) + tuple(r) for r in rows]
        if isinstance(time, dict):
            time = [time]
        events, out = {}, []
        for item in time:
            if isinstance(item, Field) or (isinstance(item, str) and item in session.graph.node_schema):
                out.append(field_cascade(item))
            elif isinstance(item, dict):
                out.append({node_key(k): float(t) for k, t in item.items() if t is not None})
            elif isinstance(item, (tuple, list)) and len(item) == 3:
                c, v, t = item
                d = events.setdefault(c, {})
                k = node_key(v)
                d[k] = min(float(t), d.get(k, math.inf))
            else:
                raise GuessError("inferNetwork: give a node field, a list of fields, a list of {node: time} "
                                 "dicts, a list of (cascade, node, time) events, or a CSV file")
        return out + list(events.values())

    @cmd
    def inferNetwork(time, model="netinf", edges=None, alpha=1.0, delay="exponential",
                     horizon=None, name="inferred"):
        """Guesses who infected whom (or who copied whom) from nothing but when each
        node was infected, in many cascades (outbreaks, rumors, adoptions,
        citations of one idea). It opens a new tab with the current graph's nodes
        (and any new names in the data) and the inferred directed edges, from
        likely infector to infected, with `weight` (see model) and `rank` (1 =
        strongest). Cascades can be:
          a node field             one cascade: infected_at from spread()
                                   (missing or negative = never infected)
          [field1, field2, ...]    one cascade per field
          [{v1: 0, v7: 2.5}, ...]  one dict of node (or name) -> time per cascade
          [(c, node, time), ...]   events; c names the cascade
          "events.csv"             rows cascade,node,time (or node,time: one cascade)
        A node can be in many cascades; only the earliest time in each counts.
        Only infections strictly later than the infector count. If the graph you
        came from has edges, says how many inferred edges it contains (precision)
        and how many of its edges were found (recall). A few hundred nodes and
        cascades take seconds.

        Arguments:
            time     the cascades, in any of the forms above
            model    "netinf": NetInf (Gomez-Rodriguez, Leskovec & Krause 2010)
                     greedily adds the edges that best explain every cascade as a
                     tree, each infection blamed on its likeliest earlier infector;
                     weight = the edge's gain in log-likelihood when it was added.
                     "netrate": NetRate (Gomez-Rodriguez, Balduzzi & Schoelkopf
                     2011) finds a transmission rate for every pair, the convex
                     maximum likelihood that also uses who was NOT infected; weight
                     = the rate (expected transmissions per unit of time)
            edges    how many edges to keep (default: as many as nodes seen in the
                     cascades)
            alpha    the delay's parameter: for "exponential" the rate (1 / the
                     mean delay), for "powerlaw" the exponent (above 1), for
                     "rayleigh" its rate; used by netinf only
            delay    how long transmission takes: "exponential", "powerlaw" or
                     "rayleigh"
            horizon  for netrate, the observation window: a cascade is watched
                     until its first infection + horizon (default: until its last
                     infection); give it when you know it, it helps
            name     name of the new tab

        Example: inferNetwork(infected_at)"""
        model = str(model).lower()
        if model not in ("netinf", "netrate"):
            raise GuessError('inferNetwork: model should be "netinf" or "netrate"')
        if delay not in DELAYS:
            raise GuessError(f"inferNetwork: delay should be one of {', '.join(map(repr, DELAYS))}")
        alpha = float(alpha)
        if alpha <= 0 or (delay == "powerlaw" and alpha <= 1):
            raise GuessError("inferNetwork: alpha should be above 0 (above 1 for a power law)")
        raw = [c for c in read_cascades(time) if len(c) >= 1]
        if not raw:
            raise GuessError("inferNetwork: no infections in the data")
        gr = session.graph
        names = [v._name for v in gr._nodes_list()]
        known = set(names)
        names += sorted({k for c in raw for k in c if k not in known})
        index = {k: i for i, k in enumerate(names)}
        cascades = []
        for c in raw:
            items = sorted(c.items(), key=lambda kv: kv[1])
            cascades.append((np.array([index[k] for k, _t in items], dtype=int),
                             np.array([t for _k, t in items], dtype=float)))
        N = len(names)
        seen = len({k for c in raw for k in c})
        if model == "netinf":
            found = netinf(cascades, N, seen if edges is None else int(edges), delay, alpha)
        else:
            rates = netrate(cascades, N, delay, None if horizon is None else float(horizon))
            found = sorted(((s, d, r) for (s, d), r in rates.items() if r > 0), key=lambda x: -x[2])
            found = found[:seen if edges is None else int(edges)]
        truth = {}                                   # (from, to) -> edge id, both ways when undirected
        for e in gr._edges_list():
            truth[(e._n1._name, e._n2._name)] = e._id
            if not e._directed:
                truth[(e._n2._name, e._n1._name)] = e._id
        true_count = len(set(truth.values()))
        came = session.workspaces["current"]
        data = persist.serialize(session, subset={v._id for v in gr._nodes_list()})
        data["edges"] = []
        session._switch_graph(fresh_name(str(name)), data)
        g = session.graph
        for k in names[len(known):]:
            v = g.addNode(k)
            v.x, v.y = scatter_position(k)
        fw = g.addEdgeField("weight", DOUBLE, 0.0) if "weight" not in g.edge_schema else g.edge_schema["weight"]
        fr = g.addEdgeField("rank", INT, 0)
        hits, matched = 0, set()
        for r, (s, d, w) in enumerate(found, 1):
            e = g.addEdge(g.getNodeByName(names[s]), g.getNodeByName(names[d]), True)
            fw.set(e, float(w))
            fr.set(e, r)
            if (names[s], names[d]) in truth:
                hits += 1
                matched.add(truth[(names[s], names[d])])
        session.scene()
        session._go_back(f"{model}: {len(found)} edges inferred from {len(cascades)} cascades of {seen} nodes; "
                         f"now in graph '{session.workspaces['current']}'; ", came)
        if true_count and found:
            print(f"compared with '{came}': {hits} of the {len(found)} inferred edges are there "
                  f"(precision {hits / len(found):.2f}), {len(matched)} of its {true_count} edges found "
                  f"(recall {len(matched) / true_count:.2f})")
        return g.edges
