"""More analysis: spreading, motifs, a report, the rich club, routing,
and node embeddings.

    spread([v1], model="SIR")      simulate an epidemic or a cascade
    findMotifs("fan")              NodeXL-style fans, connectors and cliques
    collapseMotifs("fan")          ... each into one meta-node
    report("report.html")          a one-page summary of the graph
    richClub()                     do the hubs link to each other?
    minCostFlow(src, dst, 10)      the cheapest way to send a flow
    travelingSalesman(stops)       a short round trip through some nodes
    embed(dims=8)                  node2vec-style coordinates for machine learning
"""
import contextlib
import html as _html
import io
import os
import random

import numpy as np

from .model import DOUBLE, INT, NODE, STRING, GSet, GuessError, Node, elements_of, progress_range, note
from .provenance import describe, sparkline


def _rich_club(deg, A):
    """networkx's rich_club_coefficient(normalized=False) of the simple undirected
    graph with edges A (index pairs) and degrees deg: {k: density among degree > k}."""
    nk = len(deg) - np.cumsum(np.bincount(deg))           # nodes with degree > k
    nk = nk[nk > 1].tolist()
    low = np.minimum(deg[A[:, 0]], deg[A[:, 1]])
    ek = (len(A) - np.cumsum(np.bincount(low, minlength=len(nk) + 1)))[:len(nk)].tolist()
    return {k: 2 * e / (c * (c - 1)) for k, (e, c) in enumerate(zip(ek, nk))}


def _store_embedding(gr, nodes, X, name, others=()):
    """Write X's columns to fields name0, name1, ...; `others` (nodes not embedded) get None."""
    k = X.shape[1]
    fields = []
    for d in range(k):
        f = gr.addNodeField(f"{name}{d}", DOUBLE, 0.0)
        for i, x in enumerate(nodes):
            f.set(x, float(X[i, d]))
        for x in others:
            f.set(x, None)
        fields.append(f)
    print(f"embedded {len(nodes)} nodes in {k} dimensions: fields {name}0 ... {name}{k - 1}")
    return fields


def _node2vec(nb, dims, walks, length, window, p, q, seed):
    """embed's node2vec on neighbour lists nb (index -> [indices]): an n x dims array."""
    n = len(nb)
    nbset = [set(x) for x in nb]
    rng = random.Random(seed)
    C = np.zeros((n, n))
    for _ in range(int(walks)):
        for s in range(n):
            walk = [s]
            while len(walk) < int(length) and nb[walk[-1]]:
                cur = walk[-1]
                if len(walk) == 1 or (p == 1 and q == 1):
                    walk.append(rng.choice(nb[cur]))
                    continue
                prev = walk[-2]
                ws = [(1 / p) if x == prev else (1.0 if x in nbset[prev] else 1 / q) for x in nb[cur]]
                walk.append(rng.choices(nb[cur], weights=ws)[0])
            for i, u in enumerate(walk):
                for v in walk[i + 1:i + 1 + int(window)]:
                    C[u, v] += 1
                    C[v, u] += 1
    total = C.sum()
    if total == 0:
        raise GuessError("the graph has no edges to walk along")
    row = C.sum(axis=1, keepdims=True)
    col = C.sum(axis=0, keepdims=True)
    with np.errstate(divide="ignore", invalid="ignore"):
        pmi = np.log(C * total / (row @ col))
    P = np.where(np.isfinite(pmi) & (pmi > 0), pmi, 0.0)      # positive PMI
    U, S, _vt = np.linalg.svd(P, hermitian=True)
    k = min(int(dims), n)
    X = U[:, :k] * np.sqrt(S[:k])
    return X


def link_embedding_scores(nbrs, seed=0, dims=8):
    """{(a, b): probability} for every unlinked pair a < b: node2vec vectors of the
    graph nbrs describes (neighbour sets, so hidden edges never reach the walks),
    pair features Hadamard, cosine and squared L2 distance, and a logistic
    regression of its edges against as many random unlinked pairs."""
    from .inference import _logit_fit
    n = len(nbrs)
    X = _node2vec([sorted(s) for s in nbrs], dims, 10, 40, 5, 1.0, 1.0, seed)
    pos = [(a, b) for a in range(n) for b in nbrs[a] if a < b]
    if len(pos) < 2 or len(pos) >= n * (n - 1) // 2:
        raise GuessError('method="embedding" needs some edges and some unlinked pairs')
    rng = random.Random(seed)
    neg = set()
    while len(neg) < len(pos):
        a, b = sorted(rng.sample(range(n), 2))
        if b not in nbrs[a]:
            neg.add((a, b))
    norm = np.linalg.norm(X, axis=1)
    U = X / np.where(norm > 0, norm, 1.0)[:, None]
    sq = norm ** 2

    def feats(A, B):
        return np.column_stack([np.ones(len(A)), X[A] * X[B], (U[A] * U[B]).sum(1), sq[A] + sq[B] - 2 * (X[A] * X[B]).sum(1)])
    P = np.array(pos + sorted(neg))
    b = _logit_fit(feats(P[:, 0], P[:, 1]), np.r_[np.ones(len(pos)), np.zeros(len(neg))])["b"]
    # every pair at once: the features are bilinear, so the logit is one n x n matrix
    k = X.shape[1]
    G = X @ X.T
    S = b[0] + (X * b[1:k + 1]) @ X.T + b[k + 1] * (U @ U.T) + b[k + 2] * (sq[:, None] + sq[None, :] - 2 * G)
    S = 1 / (1 + np.exp(-np.clip(S, -30, 30)))
    return {(a, c): float(S[a, c]) for a in range(n) for c in range(a + 1, n) if c not in nbrs[a]}


def _unit_rows(X):
    norm = np.linalg.norm(X, axis=1, keepdims=True)
    return X / np.where(norm > 0, norm, 1.0)


def _matrix_embed(gr, method, dims, seed, name, twoMode):
    """embed's matrix methods, after scikit-network's Spectral, SVD, GSVD and RandomProjection."""
    from .walks import _edges
    from .twomode import two_mode
    if twoMode is None:
        nodes, _idx, I, J, W = _edges(gr, None)
        if len(nodes) < 3:
            raise GuessError("embed needs at least three nodes")
        A = np.zeros((len(nodes), len(nodes)))
        np.add.at(A, (I, J), W)
        return _store_embedding(gr, nodes, embed_array(A, method, dims, seed), name)
    R, C, M, _f, _side = two_mode(gr, twoMode, None, None, "embed")
    Xr, Xc = _svd_embed(M, method, dims, "embed needs some links between the two sides")
    done = set(R) | set(C)
    return _store_embedding(gr, list(R) + list(C), np.vstack([Xr, Xc]), name,
                            [x for x in gr._nodes_list() if x not in done])


def embed_array(A, method, dims, seed=0):
    """embed's coordinates (one row per node) of the symmetric adjacency matrix A, with
    its defaults for node2vec."""
    from .walks import _components
    n = len(A)
    if method == "node2vec":
        return _node2vec([np.flatnonzero(r).tolist() for r in A], dims, 10, 40, 5, 1.0, 1.0, seed)
    if method in ("spectral", "random"):
        I, J = np.nonzero(A)
        if len(set(_components(n, I, J).tolist())) > 1:
            A = A + 1.0 / n          # scikit-network regularizes a disconnected graph so every node is reached
    if method == "spectral":
        d = 1 / np.sqrt(A.sum(1))
        k = max(1, min(dims, n - 2))
        _vals, V = np.linalg.eigh(d[:, None] * A * d[None, :])
        return _unit_rows(d[:, None] * V[:, ::-1][:, 1:k + 1])   # largest eigenvalues of the walk = smallest of the Laplacian
    if method == "random":
        k = min(dims, n)
        G, _r = np.linalg.qr(np.random.default_rng(seed).normal(size=(n, k)))
        X, F = G.copy(), G
        for _ in range(3):
            F = 0.5 * (A @ F)
            X += F
        return _unit_rows(X)
    return _svd_embed(A, method, dims, "embed needs some edges")[0]


def _svd_embed(M, method, dims, empty):
    """svd / gsvd: (row coordinates, column coordinates) of M."""
    if not M.size or not M.any():
        raise GuessError(empty)
    dr = dc = None
    if method == "gsvd":
        with np.errstate(divide="ignore"):
            dr, dc = (np.where(x > 0, 1 / np.sqrt(x), 0.0) for x in (M.sum(1), M.sum(0)))
        M = dr[:, None] * M * dc[None, :]
    U, S, Vt = np.linalg.svd(M, full_matrices=False)
    k = min(dims, len(S))
    Xr, Xc = U[:, :k] * S[:k], Vt[:k].T          # scikit-network's factor_singular=0: rows carry the singular values
    if method == "gsvd":
        Xr, Xc = _unit_rows(dr[:, None] * Xr), _unit_rows(dc[:, None] * Xc)
    return Xr, Xc


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def g():
        return session.graph

    def nodes_of(seq, what):
        out = [x for x in elements_of(seq) if isinstance(x, Node)] if seq is not None else []
        if seq is not None and not out:
            raise GuessError(f"{what} needs nodes")
        return out

    def neighbours(gr, follow_direction=True):
        """{node: [nodes it reaches in one step]}"""
        out = {n: [] for n in gr._nodes_list()}
        for e in gr._edges_list():
            if e._n1 is e._n2:
                continue
            out[e._n1].append(e._n2)
            if not (e._directed and follow_direction):
                out[e._n2].append(e._n1)
        return out

    # ---- spreading -------------------------------------------------------------
    @cmd
    def spread(seeds, model="SIR", beta=0.3, gamma=0.1, threshold=0.5, steps=100, seed=0, show=True,
               immune=None, weight=None, waning=0.05, sigma=0.5, duration=None, continuous=False, exposure="share",
               ranges=False):
        """Simulates something spreading from the seed nodes, one step at a
        time. Directed edges are followed in their direction, except by
        "threshold": there a -> b means a names b, so b exposes a (as
        netdiffuseR). Stores
        `infected_at` (the step a node was reached; -1 = never), `state`
        (S, E, I, R or V at the end), `infected_steps` (steps spent
        infected, e.g. for SIS prevalence by degree) and `infected_by` (the
        name of the node that first passed it on; "" for seeds and the
        threshold model), plots how many are in each state at each step, and
        returns those counts; in steps (not continuous=true) their .infected
        lists the set of infected (active) nodes at each step, which
        saveRuns writes as a time-series table. outbreaks() repeats it
        many times.

        Arguments:
            seeds      the node or nodes it starts from
            model      "SI", "SIR", "SIS", "SIRS", "SEIR", "cascade" or
                       "threshold" (see the table below)
            beta       the chance per step that an infected node infects each
                       susceptible neighbor (per unit of weight with weight=)
            gamma      the chance per step that an infected node recovers
                       (SIR, SIS, SIRS, SEIR)
            threshold  for "threshold": the fraction of a node's neighbors that
                       must be active before it becomes active, or a node
                       field holding each node's own fraction
            steps      the most steps to run (it stops early once nothing more
                       can change)
            seed       random seed: the same seed gives the same outbreak; use
                       another number (or None) for a different one
            show       false skips the summary line and the chart
            immune     nodes that can't be infected (vaccinated, say: state V)
            weight     an edge field that makes long contacts riskier: an edge
                       of weight w transmits with chance 1 - (1 - beta)**w per
                       step (default: every edge has chance beta)
            waning     for "SIRS": the chance per step that a recovered node
                       becomes susceptible again
            sigma      for "SEIR": the chance per step that an exposed node
                       becomes infectious
            duration   every infection lasts exactly this many steps instead of
                       recovering with chance gamma; SIR is then exactly bond
                       percolation with transmissibility T = 1 - (1 - beta)**k
                       for duration k (default: recover with chance gamma)
            continuous  true runs in continuous time (Gillespie's method, as
                       igraph's sir): beta, gamma, sigma and waning are rates
                       per unit of time, steps is the latest time, and
                       infected_at and infected_steps hold times. For SI, SIR,
                       SIS, SIRS and SEIR, without duration=
            exposure   for "threshold": "share" (default: threshold is a
                       fraction of neighbors) or "count" (threshold is a
                       number of active neighbors, as netdiffuseR's
                       exposure(normalized=FALSE))
            ranges     true: the edges' ranges (spells [onset, terminus), as
                       simulateTERGM(ranges=true) or makeFromSpells write them)
                       say when each contact happens: step t passes it only
                       along edges on at time t, an epidemic on a changing
                       network (EpiModel's netsim; an act rate a per step
                       is beta = 1 - (1 - p)**a for a chance p per act).
                       Edges without ranges are always on. Not for
                       "threshold" or continuous=true

        Models:
          "SI"         each step, every infected node infects each susceptible
                       neighbor with probability beta
          "SIR"        the same, and each infected node recovers (and can't be
                       infected again) with probability gamma
          "SIS"        the same, but recovered nodes can be infected again (no
                       immunity): the infection can settle at an endemic level
          "SIRS"       SIR, but immunity wanes: each recovered node becomes
                       susceptible again with probability `waning` per step
          "SEIR"       SIR with a latent stage: newly infected nodes are Exposed
                       and become infectious with probability `sigma` per step
          "cascade"    independent cascade: a newly active node gets one chance
                       (probability beta) to activate each neighbor
          "threshold"  a node becomes active when at least `threshold` of its
                       neighbors are (complex contagion: ideas, adoption);
                       on directed edges, of the nodes it points to

        Replay it with showTime(t, infected_at), or watch it pass from node to
        node:
            for n in infected_by != "":
                sendMessage(g.getNodeByName(n.infected_by), n, at=n.infected_at - 1)

        Example: spread([v1, v2], model="SIR")"""
        from . import epidemic
        gr = g()
        start = nodes_of(seeds, "spread")
        m = str(model).lower()
        if m not in epidemic.MODELS:
            raise GuessError(f"model should be {epidemic.MODEL_NAMES}")
        if exposure not in ("share", "count"):
            raise GuessError('spread: exposure should be "share" or "count"')
        if ranges and (continuous or m == "threshold"):
            raise GuessError('spread: ranges=true is for the models in steps, not "threshold" or continuous=true')
        rng = random.Random(seed)
        if isinstance(weight, str):
            weight = gr.edge_schema.get(weight) or session.ns.get(weight)
        out, inc = epidemic.contacts(gr, beta, weight, rates=continuous)
        imm = nodes_of(immune, "immune") if immune is not None else []
        if continuous:
            if duration is not None:
                raise GuessError("spread: duration= is for steps (leave out continuous=true)")
            state, when, counts = epidemic.simulate_ct(gr._nodes_list(), out, start, m, gamma, float(steps), rng,
                                                       imm, waning=waning, sigma=sigma)
        else:
            record = []
            state, when, counts = epidemic.simulate(gr._nodes_list(), out, inc, start, m, gamma,
                                                    epidemic.node_thresholds(gr, threshold), steps, rng, imm,
                                                    waning=waning, sigma=sigma, duration=duration, record=record,
                                                    count=exposure == "count",
                                                    spells=epidemic.edge_spells(gr) if ranges else None)
            counts.infected = record
        f_at = gr.addNodeField("infected_at", DOUBLE if continuous else INT, -1)
        f_st = gr.addNodeField("state", STRING, None)
        f_steps = gr.addNodeField("infected_steps", DOUBLE if continuous else INT, 0)
        for f in (f_at, f_steps) if continuous else ():
            f.type = DOUBLE                     # a field made by an earlier run in steps holds whole numbers
        f_by = gr.addNodeField("infected_by", STRING, "")
        for n in gr._nodes_list():
            f_by.set(n, counts.infected_by[n]._name if n in counts.infected_by else "")
            f_at.set(n, when[n])
            f_st.set(n, state[n])
            f_steps.set(n, counts.infected_steps.get(n, 0))
        reached = sum(1 for v in when.values() if v >= 0)
        if show:
            print(f"{model}: reached {reached} of {len(state)} nodes ({reached / max(1, len(state)):.0%}) "
                  + (f"by time {counts[-1][0]:.4g}" if continuous else f"in {counts[-1][0]} steps"))
            series = [{"name": "susceptible", "color": 0x2c7bb6, "points": [[t, s] for t, s, _i, _r in counts]},
                      {"name": "infected", "color": 0xd7191c, "points": [[t, i] for t, _s, i, _r in counts]}]
            if m == "seir":
                series.append({"name": "exposed", "color": 0xfdae61,
                               "points": [[t, e] for (t, *_x), e in zip(counts, counts.exposed)]})
            if m in ("sir", "sirs", "seir"):
                series.append({"name": "recovered", "color": 0x1a9641, "points": [[t, r] for t, _s, _i, r in counts]})
            session.chart_out({"type": "chart", "id": "chart:line:spread", "kind": "line", "title": f"Spread ({model})",
                          "xlabel": "time" if continuous else "step", "ylabel": "nodes", "items": [], "series": series,
                          "xq": "(infected_at >= 0) & (infected_at <= {x})"})
        return counts

    @cmd
    def meanFieldEpidemic(model="SIR", beta=0.3, gamma=0.1, sigma=0.5, steps=100, population=1000, infected=1,
                          show=True, exposed=0, stochastic=False, seed=0):
        """Runs the deterministic (mean-field) compartmental model of a
        well-mixed population, one step at a time: everyone meets everyone,
        so each step S*I/N times beta susceptibles are infected, gamma of the
        infected recover and sigma of the exposed become infectious. It
        ignores the network (compare spread() on one) and has no chance in
        it. Charts the compartments and returns them: {"S": [...], "I":
        [...], ...}, one number per step from step 0. stochastic=true draws
        whole people instead: each step the new infections are binomial(S,
        beta*I/N), the recoveries binomial(I, gamma) and the onsets
        binomial(E, sigma), so small outbreaks can die out (a well-mixed
        population without building a complete graph for spread()).

        Arguments:
            model       "SI", "SIS", "SIR" or "SEIR"
            beta        the transmission rate per step
            gamma       the recovery rate per step (SIS: back to S; SIR and
                        SEIR: to R)
            sigma       for "SEIR": the rate at which the exposed become
                        infectious
            steps       how many steps
            population  N, the number of people
            infected    how many are infected at the start
            show        false skips the chart
            exposed     for "SEIR": how many are exposed at the start
            stochastic  true draws binomial numbers of people each step (see
                        above); false gives the expected values
            seed        random seed for stochastic=true

        Example: c = meanFieldEpidemic("SIR", beta=0.3, gamma=0.1); max(c["I"])"""
        m = str(model).upper()
        if m not in ("SI", "SIS", "SIR", "SEIR"):
            raise GuessError('meanFieldEpidemic: model should be "SI", "SIS", "SIR" or "SEIR"')
        N, b, gm, sg = float(population), float(beta), float(gamma), float(sigma)
        if N <= 0 or not 0 <= float(infected) + float(exposed) <= N or float(exposed) < 0:
            raise GuessError("meanFieldEpidemic: population should be positive and infected + exposed between 0 "
                             "and it")
        if m != "SEIR" and exposed:
            raise GuessError('meanFieldEpidemic: exposed= is for "SEIR"')
        S, E, I, R = N - float(infected) - float(exposed), float(exposed), float(infected), 0.0
        rng = np.random.default_rng(seed) if stochastic else None
        if rng is not None:
            S, E, I, R, N = round(S), round(E), round(I), 0, round(N)
        out = {k: [] for k in m}
        for _ in range(int(steps) + 1):
            for k, v in zip("SEIR", (S, E, I, R)):
                if k in out:
                    out[k].append(v)
            if rng is not None:
                new, rec, inc = (int(rng.binomial(S, min(1.0, b * I / N))), int(rng.binomial(I, 0.0 if m == "SI"
                                 else gm)), int(rng.binomial(E, sg)))
            else:
                new, rec, inc = b * S * I / N, (0.0 if m == "SI" else gm * I), sg * E
            if m == "SEIR":
                S, E, I, R = S - new, E + new - inc, I + inc - rec, R + rec
            elif m == "SIR":
                S, I, R = S - new, I + new - rec, R + rec
            else:
                S, I = S - new + rec, I + new - rec
        if show:
            session.ns["plotLine"]({k: list(enumerate(v)) for k, v in out.items()},
                                   title=f"{'Stochastic well-mixed' if stochastic else 'Mean-field'} {m}", xlabel="step", ylabel="people")
        return out

    # ---- motifs ----------------------------------------------------------------
    def motifs(kind, minimum):
        gr = g()
        nb = neighbours(gr, follow_direction=False)
        k = str(kind).lower()
        groups = []
        if k == "fan":
            # leaves (one neighbor) hanging off the same node
            by_anchor = {}
            for n, ns in nb.items():
                uniq = set(ns)
                if len(uniq) == 1:
                    by_anchor.setdefault(next(iter(uniq)), []).append(n)
            groups = [(a, sorted(ls, key=lambda x: x._id)) for a, ls in by_anchor.items() if len(ls) >= minimum]
        elif k == "connector":
            # nodes linked to exactly the same 2 (or more) anchors and nothing else
            by_set = {}
            for n, ns in nb.items():
                uniq = frozenset(ns)
                if 2 <= len(uniq) <= 4:
                    by_set.setdefault(uniq, []).append(n)
            groups = [(sorted(a, key=lambda x: x._id), sorted(ms, key=lambda x: x._id))
                      for a, ms in by_set.items() if len(ms) >= minimum]
        elif k == "clique":
            from . import igr
            used = set()
            for c in sorted(igr.graph_cliques(gr, minimum), key=lambda c: (-len(c), sorted(n._id for n in c))):
                c = [n for n in c if n not in used]
                if len(c) >= minimum:
                    used.update(c)
                    groups.append((None, sorted(c, key=lambda x: x._id)))
        else:
            raise GuessError('kind should be "fan", "connector" or "clique"')
        return groups

    @cmd
    def findMotifs(kind="fan", smallest=3, show=True):
        """Finds NodeXL-style motifs, the small repeated shapes that clutter big
        drawings. Returns the groups (members only); collapseMotifs(kind)
        replaces each with one meta-node.

        Arguments:
            kind      "fan" (several leaves, nodes with one neighbor, on the
                      same node), "connector" (several nodes linked to exactly
                      the same 2-4 others and nothing else, e.g. people who all
                      know the same two) or "clique" (groups where everyone is
                      linked to everyone; each node in at most one, largest
                      first)
            smallest  the fewest members a motif can have
            show      false skips the summary line

        Example: findMotifs("fan")"""
        groups = motifs(kind, int(smallest))
        if show:
            session.say((f"{len(groups)} {kind} motifs", [x for _a, m in groups for x in m]),
                        f" of {smallest}+ nodes, covering {sum(len(m) for _a, m in groups)} nodes")
        return GSet([GSet(m, annotation=f"{kind} {i + 1}") for i, (_a, m) in enumerate(groups)],
                    annotation=f"{kind} motifs")

    @cmd
    def collapseMotifs(kind="fan", smallest=3):
        """Collapses every motif found by findMotifs into one meta-node (labeled
        with the kind and its size), which simplifies the drawing without
        losing anything: expand(node) or expandAll() bring the members back.
        Returns the meta-nodes.

        Arguments:
            kind      "fan", "connector" or "clique", as in findMotifs
            smallest  the fewest members a motif can have

        Example: collapseMotifs("fan")"""
        groups = motifs(kind, int(smallest))
        collapse = session.ns["collapse"]
        metas = []
        for i, (_a, members) in enumerate(groups):
            members = [m for m in members if g()._node_ids.get(m._id) is m]
            if len(members) >= int(smallest):
                meta = collapse(members, f"{kind}{i + 1}")
                meta.label = f"{kind} ({len(members)})"
                metas.append(meta)
        if metas:
            with contextlib.redirect_stdout(io.StringIO()):
                session.ns["noverlapLayout"](margin=8)      # as collapseBy: room around the new nodes
        session.say("collapsed ", (f"{len(metas)} {kind} motifs", metas), " into meta-nodes")
        return GSet(metas, annotation=f"{kind} motifs")

    # ---- report ----------------------------------------------------------------
    @cmd
    def report(filename=None, count=5):
        """Writes a one-page summary of the graph: size, density, components,
        degree distribution, path lengths, clustering, assortativity, the top
        nodes by degree, betweenness and PageRank, and the communities if any
        have been found (louvain_class, leiden_class, infomap_class). Returns
        the Markdown.

        Arguments:
            filename  a .html file saves it as a web page (offered as a
                      download in the browser), any other name as Markdown;
                      default: printed
            count     how many top nodes to list for each measure

        Example: report("summary.html")"""
        gr = g()
        ns = session.ns
        nodes, edges = gr._nodes_list(), gr._edges_list()
        n, m = len(nodes), len(edges)
        lines = ["# Network report", "", f"Source: {describe(gr.source)}", "", f"{n} nodes, {m} edges"
                 + (f" ({sum(1 for e in edges if e._directed)} directed)" if any(e._directed for e in edges) else "") + ".", ""]
        if n == 0:
            text = "\n".join(lines)
        else:
            degs = sorted(len(x._inc) for x in nodes)
            comps = ns["groupBy"](gr.node_schema["component"] if "component" in gr.node_schema
                                  else gr._lazy_field(NODE, "component"))
            rows = [("density", f"{ns['density']():.4f}"),
                    ("components", f"{len(comps)} (largest {len(comps[0])} nodes, {len(comps[0]) / n:.0%})"),
                    ("degree", f"mean {sum(degs) / n:.2f}, median {degs[n // 2]}, max {degs[-1]}"),
                    ("degree distribution", f"{sparkline(degs)} (0 to {degs[-1]})"),
                    ("isolated nodes", str(sum(1 for d in degs if d == 0)))]
            for label, fn in (("average path length", "averagePathLength"), ("diameter", "diameter"),
                              ("average clustering", "averageClustering"), ("transitivity", "transitivity"),
                              ("degree assortativity", "assortativity")):
                try:
                    v = ns[fn]()
                    rows.append((label, f"{v:.3f}" if isinstance(v, float) else str(v)))
                except Exception:  # noqa: BLE001 - some measures don't apply to every graph
                    pass
            lines += ["| measure | value |", "|---|---|"] + [f"| {a} | {b} |" for a, b in rows] + [""]
            for title, fname in (("Most connected", "degree"), ("Most between", "betweenness"), ("Highest PageRank", "pagerank")):
                f = gr.node_schema.get(fname) or gr._lazy_field(NODE, fname)
                best = sorted(nodes, key=lambda x: (-(f.get(x) or 0), x._id))[:int(count)]
                lines.append(f"**{title}:** " + ", ".join(f"{x._vals.get('label') or x._name} ({f.get(x):.3g})" for x in best))
                lines.append("")
            for cf in ("louvain_class", "leiden_class", "infomap_class"):
                if cf in gr.node_schema:
                    grps = ns["groupBy"](gr.node_schema[cf])
                    sizes = ", ".join(str(len(x)) for x in grps[:10])
                    q = ns["modularity"](gr.node_schema[cf])
                    lines += [f"**Communities ({cf}):** {len(grps)}, modularity {q:.3f}; largest: {sizes}", ""]
            text = "\n".join(lines)
        if filename is None:
            print(text)
            return text
        name = str(filename)
        inner = name[:-4] if name.lower().endswith(".zip") else name      # "summary.html.zip": a zipped page
        if inner.lower().endswith((".html", ".htm")):
            body = []
            for line in text.split("\n"):
                if line.startswith("# "):
                    body.append(f"<h1>{_html.escape(line[2:])}</h1>")
                elif line.startswith("| measure"):
                    body.append("<table>")
                elif line.startswith("|---"):
                    continue
                elif line.startswith("| "):
                    a, b = [c.strip() for c in line.strip("|").split("|")]
                    body.append(f"<tr><th>{_html.escape(a)}</th><td>{_html.escape(b)}</td></tr>")
                elif line == "" and body and body[-1].startswith("<tr>"):
                    body.append("</table>")
                elif line:
                    s = _html.escape(line)
                    if s.startswith("**"):
                        s = "<b>" + s[2:].replace("**", "</b>", 1)
                    body.append(f"<p>{s}</p>")
            out = ("<!doctype html><html><head><meta charset='utf-8'><title>Network report</title>"
                   "<style>body{font:15px/1.5 system-ui,sans-serif;max-width:46rem;margin:2rem auto;padding:0 16px}"
                   "th{text-align:left;padding-right:1.5em;font-weight:500}</style></head><body>"
                   + "\n".join(body) + "</body></html>")
        else:
            out = text + "\n"
        from .webexport import _offer_text      # a name ending in .zip gets a zip
        _offer_text(session, name, out, ".md")
        note(f"wrote {name}")
        return text

    # ---- rich club -------------------------------------------------------------
    @cmd
    def richClub(normalized=True, trials=5, seed=0, show=True):
        """Asks whether the well-connected nodes are densely linked to each
        other: for each degree k, the rich-club coefficient is the density of
        the links among nodes with degree > k. Normalized, above 1 = a rich
        club (hubs prefer each other, as in airline or scientific elites),
        below 1 = hubs avoid each other. Prints a table and returns
        {k: value}.

        Arguments:
            normalized  true divides each coefficient by the same coefficient
                        in degree-preserving random networks
            trials      how many random networks to average over
            seed        random seed for the random networks
            show        false skips the table

        Example: richClub()"""
        from .structure import rewired_arcs
        gr = g()
        nodes = gr._nodes_list()
        n = len(nodes)
        idx = {x._id: i for i, x in enumerate(nodes)}
        es = [(idx[e._n1._id], idx[e._n2._id]) for e in gr._edges_list() if e._n1 is not e._n2]
        A = np.array(es, np.int64).reshape(-1, 2)
        lo, hi = A.min(1), A.max(1)
        first = np.unique(lo * n + hi, return_index=True)[1]
        A = np.stack([lo, hi], 1)[first[np.lexsort((first, lo[first]))]]     # networkx's edge order
        if len(A) < 4:
            raise GuessError("richClub needs a few edges")
        deg = np.bincount(A.ravel(), minlength=n)
        raw = _rich_club(deg, A)
        result = dict(raw)
        if normalized:
            acc = {k: 0.0 for k in raw}
            rng = random.Random(seed)
            for t in progress_range(max(1, int(trials)), "random networks"):
                R = rewired_arcs(n, A, np.random.default_rng(rng.randint(0, 10 ** 9)), undirected=True)
                rr = _rich_club(deg, R)
                for k in acc:
                    acc[k] += rr.get(k, 0.0)
            result = {k: (raw[k] / (acc[k] / trials) if acc[k] else float("nan")) for k in raw}
        if show:
            ks = sorted(result)
            step = max(1, len(ks) // 12)
            print(f"rich-club coefficient{' (normalized: > 1 = rich club)' if normalized else ''}")
            club = [(k, [nodes[i] for i in np.flatnonzero(deg > k).tolist()]) for k in ks[::step]]
            session.say_table(["degree above", "coefficient", "nodes"],
                              [[k, f"{result[k]:.2f}", (str(len(m)), m)] for k, m in club], ann="rich club")
        return result

    # ---- routing ---------------------------------------------------------------
    @cmd
    def minCostFlow(source, target, amount, capacity="capacity", cost="weight", name="flow"):
        """Finds the cheapest way to send an amount from source to target.
        Direction is followed for directed edges; an undirected edge can carry
        flow either way. Returns the total cost (an error if the amount can't
        get through).

        Arguments:
            source    the node the flow starts at
            target    the node it goes to
            amount    how many units to send
            capacity  the edge field holding how much each edge can carry
                      (missing or empty = unlimited)
            cost      the edge field holding the cost per unit (missing = 1)
            name      the edge field to store each edge's flow in

        Example: minCostFlow(source, target, 100)"""
        from .algorithms import _nx
        nx = _nx()
        gr = g()
        a, b = nodes_of([source], "minCostFlow")[0], nodes_of([target], "minCostFlow")[0]
        D = nx.DiGraph()
        capf = gr.edge_schema.get(capacity) if capacity else None
        costf = gr.edge_schema.get(cost) if cost else None
        arc = {}
        for e in gr._edges_list():
            if e._n1 is e._n2:
                continue
            cap = capf.get(e) if capf is not None else None
            c = costf.get(e) if costf is not None else None
            c = 1 if c is None else c
            if c < 0:
                raise GuessError("costs can't be negative")
            pairs = [(e._n1._id, e._n2._id)] + ([] if e._directed else [(e._n2._id, e._n1._id)])
            for u, v in pairs:
                # parallel edges between the same two nodes: the cheapest one is used
                if (u, v) in arc and arc[(u, v)][1] <= c:
                    continue
                attrs = {"weight": int(round(c * 1000))}
                if cap is not None:
                    attrs["capacity"] = float(cap)
                D.add_edge(u, v, **attrs)
                arc[(u, v)] = (e, c)
        D.add_node(a._id, demand=-float(amount))
        D.add_node(b._id, demand=float(amount))
        try:
            flow = nx.min_cost_flow(D)
        except nx.NetworkXUnfeasible:
            raise GuessError(f"can't send {amount} from {a._name} to {b._name} within the capacities") from None
        f = gr.addEdgeField(str(getattr(name, "name", name)), DOUBLE, 0.0)
        for e in gr._edges_list():
            f.set(e, 0.0)
        total = 0.0
        for u, vs in flow.items():
            for v, x in vs.items():
                if x > 0:
                    e, c = arc[(u, v)]
                    f.set(e, (f.get(e) or 0.0) + x)
                    total += x * c
        session.say(f"sent {amount} from ", a, " to ", b, f" at total cost {total:g}")
        return total

    @cmd
    def travelingSalesman(stops=None, weight="weight", cycle=True):
        """Finds a short route that visits every stop, traveling along the
        graph's edges; a stop can be passed through more than once. It's an approximation (Christofides' algorithm on undirected graphs,
        a greedy method otherwise), fine for planning, not a proof of
        optimality. Returns the route's nodes and edges in order, starting at
        the first stop; .length holds its total length.

        Arguments:
            stops   the nodes to visit (default: all)
            weight  the edge field used as length (missing = 1)
            cycle   true returns to the start; false gives an open path

        Example: travelingSalesman(stops)"""
        from .algorithms import _nx
        nx = _nx()
        gr = g()
        S = nodes_of(stops, "travelingSalesman") if stops is not None else gr._nodes_list()
        if len(S) < 2:
            raise GuessError("travelingSalesman needs two stops or more")
        wf = gr.edge_schema.get(weight) if weight else None
        directed = any(e._directed for e in gr._edges_list())
        G = nx.DiGraph() if directed else nx.Graph()
        best = {}
        for e in gr._edges_list():
            if e._n1 is e._n2:
                continue
            w = wf.get(e) if wf is not None else None
            w = 1.0 if w is None else float(w)
            pairs = [(e._n1._id, e._n2._id)] + ([(e._n2._id, e._n1._id)] if directed and not e._directed else [])
            for u, v in pairs:
                key = (u, v) if directed else tuple(sorted((u, v)))
                if key not in best or best[key][1] > w:
                    best[key] = (e, w)
                    G.add_edge(u, v, weight=w)
        ids = [x._id for x in S]
        if not all(i in G for i in ids):
            raise GuessError("every stop needs at least one edge")
        try:
            tour = nx.approximation.traveling_salesman_problem(G, nodes=ids, cycle=bool(cycle), weight="weight")
        except (nx.NetworkXError, nx.NetworkXNoPath):
            raise GuessError("the stops aren't all connected") from None
        # start at the first stop given: an open route reads from it, a round trip begins and ends there
        first = ids[0]
        if not cycle and tour[0] != first and tour[-1] == first:
            tour = tour[::-1]
        elif cycle and tour[0] != first and first in tour:
            k = tour.index(first)
            tour = tour[k:-1] + tour[:k] + [first]
        route, length = [], 0.0
        for u, v in zip(tour, tour[1:]):
            key = (u, v) if directed else tuple(sorted((u, v)))
            e, w = best[key]
            route += [gr._node_ids[u], e]
            length += w
        route.append(gr._node_ids[tour[-1]])
        out = GSet(route, annotation=f"route of {len(set(tour))} nodes, length {length:g}")
        object.__setattr__(out, "length", length)    # on the set itself, not its members
        session.say("route through ", (f"{len(S)} stops", S), ": ", (f"{len(tour) - 1} steps", out),
                    f", length {length:g}")
        return out

    # ---- embeddings ------------------------------------------------------------
    @cmd
    def embed(dims=8, walks=10, length=40, window=5, p=1.0, q=1.0, seed=0, name="emb", method="node2vec",
              twoMode=None):
        """Gives every node coordinates such that nodes in similar network
        positions are close. The default is node2vec (Grover and Leskovec
        2016): random walks from every node, then a factorization of how often
        nodes co-occur within a few steps of each other. The other methods
        factor a matrix of the network directly, as scikit-network does, and
        are exact and quick. The coordinates are ready for
        scatterLayout(emb0, emb1), similarity searches or a classifier
        (toNetworkX(), or export the table). Fine up to a few thousand nodes.
        Directions and edge weights are ignored.

        Arguments:
            dims     how many dimensions (coordinates per node)
            walks    how many random walks start from each node (node2vec)
            length   how many nodes long each walk is (node2vec)
            window   how many steps apart two nodes can be and still count as
                     co-occurring (node2vec)
            p        return bias: below 1 the walks tend to step back to where
                     they came from (node2vec)
            q        explore bias: below 1 the walks tend to move away to new
                     nodes (node2vec)
            seed     random seed for the walks or the random projection
            name     the fields' prefix: emb gives emb0, emb1, ...
            method   "node2vec"; "spectral" (the eigenvectors of the
                     normalized Laplacian after the constant one, as a random
                     walk sees the graph; each node's vector has length 1);
                     "svd" (the singular vectors of the adjacency matrix,
                     scaled by the singular values); "gsvd" (the same after
                     dividing each row and column by the square root of its
                     degree, so hubs don't dominate; vectors of length 1); or
                     "random" (FastRP: a random projection smoothed over
                     three steps of neighbors, very fast; vectors of length 1)
            twoMode  with "svd" or "gsvd", a node field with two values saying
                     which side each node is on, e.g. kind: the matrix is the
                     two-mode one (rows one side, columns the other) and both
                     sides get coordinates in the same space, so a person sits
                     near the events they attend

        Example: embed(dims=8)"""
        if method not in ("node2vec", "spectral", "svd", "gsvd", "random"):
            raise GuessError('method should be "node2vec", "spectral", "svd", "gsvd" or "random"')
        if twoMode is not None and method not in ("svd", "gsvd"):
            raise GuessError('twoMode= goes with method="svd" or "gsvd"')
        if method != "node2vec":
            return _matrix_embed(g(), method, int(dims), seed, str(getattr(name, "name", name)), twoMode)
        gr = g()
        nodes = gr._nodes_list()
        n = len(nodes)
        if n < 3:
            raise GuessError("embed needs at least three nodes")
        idx = {x: i for i, x in enumerate(nodes)}
        nb = [[] for _ in range(n)]
        for e in gr._edges_list():
            if e._n1 is not e._n2:
                a, b = idx[e._n1], idx[e._n2]
                nb[a].append(b)
                nb[b].append(a)
        return _store_embedding(gr, nodes, _node2vec(nb, dims, walks, length, window, p, q, seed), name)

