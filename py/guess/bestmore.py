"""More "best" commands: bestSample (which sampling method keeps the graph's shape) and bestSeeds (which way
of picking seed nodes spreads furthest). They follow the pattern of best.py."""
import contextlib
import random
import time

import numpy as np

from . import igr
from .model import INT, GuessError, check_time

SAMPLE_METHODS = ["forestfire", "randomwalk", "metropolis", "nodes", "edges", "induced", "snowball", "ego", "star",
                  "traceroute"]
SAMPLE_MEASURES = {"degree": True, "clustering": True, "hops": True, "components": True}
SEED_METHODS = ["influenceMax", "degree", "pagerank", "coreness", "ci", "betweenness", "random"]
SEED_MEASURES = {"spread": True}


def _ks(a, b):
    """1 - the Kolmogorov-Smirnov distance between two samples (1 = the same distribution)."""
    if not len(a) or not len(b):
        return 0.0 if len(a) or len(b) else 1.0
    from .best import _ks as ks
    return 1 - ks(np.asarray(a, float), np.asarray(b, float))


def shape(ig, k, pairs, rng):
    """The distributions a sample should keep (Leskovec & Faloutsos 2006): degrees, local clustering, hop
    counts from up to 50 sources, and the share of the nodes in each node's component (so a
    small sample can match)."""
    G = ig.Graph(n=k, edges=pairs.tolist())
    d = np.array(G.distances(source=rng.choice(k, min(k, 50), replace=False).tolist()), float) if k else np.zeros(0)
    sizes = np.array(G.connected_components().sizes(), float)
    return {"degree": G.degree(), "clustering": G.transitivity_local_undirected(mode="zero"),
            "hops": d[np.isfinite(d) & (d > 0)], "components": np.repeat(sizes / max(k, 1), sizes.astype(int))}


@contextlib.contextmanager
def _inclusion_kept(gr):
    """sampleGraph(tab=false) stores the field inclusion in the graph; put it back as it was."""
    kinds = [(gr.node_schema, gr._nodes_list()), (gr.edge_schema, gr._edges_list())]
    before = [("inclusion" in sch, {e: e._vals["inclusion"] for e in els if "inclusion" in e._vals})
              for sch, els in kinds]
    journal, gr.journal = gr.journal, None
    try:
        yield
    finally:
        gr.journal = journal
        for (sch, els), (had, vals) in zip(kinds, before):
            for e in els:
                e._vals.pop("inclusion", None)
            for e, v in vals.items():
                e._vals["inclusion"] = v
            if not had and "inclusion" in sch:
                gr._emit("on_field_removed", sch.pop("inclusion"))


def menu_choices(session, cmd):
    """The "Choose the best …" dialog for this module's commands, or None."""
    if cmd == "bestSample":
        return {"title": "Pick the best sampling method", "ok": "Compare them", "groups": [("Methods", SAMPLE_METHODS)],
                "default": SAMPLE_METHODS,
                "note": "Each method draws three samples of 15% of the nodes; they are scored on how closely the "
                        "samples keep the whole graph's degrees, clustering, path lengths and component sizes. "
                        "The graph isn't changed; click a method's name to highlight one of its samples."}
    if cmd == "bestSeeds":
        return {"title": "Pick the best seed nodes", "ok": "Compare them", "groups": [("Methods", SEED_METHODS)],
                "default": SEED_METHODS,
                "note": "Each method picks 5 seed nodes; they are ranked by how far a cascade (each link passing it "
                        "on with chance 0.1) is expected to spread from them. Each method's seeds are kept in the "
                        "field seeds_<method>; click its name to highlight them."}
    return None


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    @cmd
    def bestSample(methods=None, n=0.15, samples=3, seed=0, weights=None, gallery=False):
        """Draws samples of the graph with several sampleGraph methods and ranks
        them by how well a sample keeps the whole graph's shape (Leskovec &
        Faloutsos 2006): each measure is 1 minus the Kolmogorov-Smirnov distance
        between the sample's distribution and the whole graph's, averaged over
        the samples. Direction is ignored. The graph isn't changed; click a
        method's name to highlight one of its samples over the faded graph.

        Arguments:
            methods  the sampleGraph methods to try (default: all of them)
            n        how many nodes each sample has, or a share of the nodes
                     (below 1; default 0.15)
            samples  how many samples each method draws (default 3)
            seed     random seed of the first sample (the next ones add 1)
            weights  how much each measure counts, as in bestLayout, or a
                     measure's name to rank by that alone
            gallery  true opens a picture of each method's first sample, best
                     first: its nodes and edges in color, the rest gray; click
                     one to highlight it

        Measures (higher is better):
          degree      how alike the degree distributions are
          clustering  how alike the local clustering coefficients are
          hops        how alike the shortest path lengths are (from up to 50
                      sources each)
          components  how alike the component sizes are, as shares of the
                      nodes (each node counts its own component)

        Example: bestSample(["forestfire", "nodes", "randomwalk"])"""
        from .best import _undirected, label_of, quiet, rank, table, weights_for
        ig = igr.need("bestSample")
        gr = session.graph
        which = SAMPLE_METHODS if methods is None else [methods] if isinstance(methods, str) else list(methods)
        wts = weights_for("bestSample", weights, SAMPLE_MEASURES)
        nodes, pairs, _, _ = _undirected(gr, None)
        N = len(nodes)
        if N < 4 or not len(pairs):
            raise GuessError("bestSample needs a graph with a few linked nodes")
        size = int(round(float(n) * N)) if float(n) < 1 else int(n)
        if not 2 <= size <= N:
            raise GuessError(f"bestSample: n should be a share of the nodes or a number from 2 to {N}")
        idx = {v: i for i, v in enumerate(nodes)}
        rng = np.random.default_rng(seed)
        whole = shape(ig, N, pairs, rng)
        rows, firsts = [], {}
        for meth in which:
            label = label_of(meth)
            t0 = time.perf_counter()
            try:
                if label not in SAMPLE_METHODS:
                    raise GuessError(f"no sampling method {label!r} (methods: {', '.join(SAMPLE_METHODS)})")
                got = {m: [] for m in SAMPLE_MEASURES}
                for k in range(int(samples)):
                    check_time()
                    with quiet(session), _inclusion_kept(gr):
                        vs, es = session.ns["sampleGraph"](size, label, seed=int(seed) + k, tab=False)
                    firsts.setdefault(label, (vs, es))
                    local = {idx[v]: i for i, v in enumerate(vs)}
                    sp = {(min(a, b), max(a, b)) for e in es
                          if (a := local[idx[e._n1]]) != (b := local[idx[e._n2]])}
                    part = shape(ig, len(local), np.array(sorted(sp), np.intp).reshape(-1, 2), rng)
                    for m in SAMPLE_MEASURES:
                        got[m].append(_ks(whole[m], part[m]))
                vs, es = firsts[label]
                shown = session.keep_preview({"items": [["n", v._id] for v in vs] + [["e", e._id] for e in es]})
                rows.append({"method": label, **{m: round(float(np.mean(v)), 3) for m, v in got.items()},
                             "time": round(time.perf_counter() - t0, 2),
                             # highlighted in place: a new tab would turn this table's links off
                             "_run": {"method": f"vs, es = sampleGraph({size}, {label!r}, seed={int(seed)}, tab=false)\n"
                                                "highlightOnly(list(vs) + list(es))"},
                             "_preview": {"method": shown}})
            except GuessError as e:
                rows.append({"method": label, "error": str(e).split("\n")[0]})
        rank(rows, wts, SAMPLE_MEASURES)
        if gallery:
            from .clusterview import method_gallery

            def paint(r):
                vs, es = firsts[r["method"]]
                kept = set(vs)
                return {v: "200,200,200" for v in gr._nodes_list() if v not in kept}, {e: e.color for e in es}
            method_gallery(session, gr, "Samples, best first", rows, "method", paint)
        print(f"samples of {size} of {N} nodes; click a method's name to highlight one of its samples")
        return table(session, rows, "method")

    @cmd
    def bestSeeds(k=5, methods=None, model="cascade", beta=0.1, weight=None, samples=10000, seed=0, gallery=False):
        """Picks k seed nodes several ways and ranks them by how far something
        spreading from them is expected to reach: influenceMax's greedy picks
        against simple rules (the k nodes with the highest degree, PageRank,
        coreness, collective influence or betweenness, and k random nodes).
        Reach is estimated, as in influenceMax, from reverse-reachable sets
        (Borgs et al. 2014) drawn afresh, the same ones for every method.
        Each method's seeds are kept in the node field seeds_<method> (1 for
        its first pick, 2 for the next; 0 for the rest); hovering a method's
        name previews them over the faded graph, clicking keeps that.

        Arguments:
            k        how many seed nodes each method picks (default 5)
            methods  the methods to try (default: all of them): influenceMax,
                     degree, pagerank, coreness (k-core number, ties broken by
                     degree), ci (collective influence, radius 2), betweenness,
                     random. The rules ignore direction; the spread follows it
            model    "cascade" or "linear", as in influenceMax
            beta     the chance of passing it along an edge, for "cascade"
                     (default 0.1)
            weight   an edge field of contact weights, as in influenceMax
            samples  how many reverse-reachable sets estimate reach (default
                     10000)
            seed     random seed
            gallery  true opens a picture of each method's seeds, best first:
                     the seeds in red, the other nodes from gray to orange by
                     how likely they are to be reached; click one to
                     highlight its seeds

        Measures (higher is better):
          spread  the expected number of nodes reached, seeds included

        Example: bestSeeds(10, model="linear")"""
        from .attacks import adjacency, centrality, ci_scores, pairs_of
        from .best import label_of, quiet, rank, table, weights_for
        from .epidemic import rr_sampler
        gr = session.graph
        k = int(k)
        if model not in ("cascade", "linear"):
            raise GuessError('bestSeeds: model should be "cascade" or "linear"')
        nodes, adj = adjacency(gr)
        n = len(nodes)
        if not 0 < k <= n:
            raise GuessError(f"bestSeeds: k should be between 1 and the number of nodes ({n})")
        wf = None
        if weight is not None:
            wf = gr.edge_schema.get(str(getattr(weight, "name", weight)))
            if wf is None:
                raise GuessError(f"there's no edge field '{weight}'")
        which = SEED_METHODS if methods is None else [methods] if isinstance(methods, str) else list(methods)
        wts = weights_for("bestSeeds", None, SEED_MEASURES)
        alive = [True] * n
        deg = np.array([len(a) for a in adj], float)

        def picks(meth):
            if meth == "influenceMax":
                with quiet(session):
                    got = session.ns["influenceMax"](k, model=model, beta=beta, weight=wf, samples=samples, seed=seed,
                                                     name="seeds_influenceMax")
                where = {v: i for i, v in enumerate(nodes)}
                return [where[v] for v in got]
            if meth == "random":
                return random.Random(int(seed)).sample(range(n), k)
            if meth == "coreness":
                core = np.array(igr.need("bestSeeds").Graph(n=n, edges=pairs_of(adj)).coreness(), float)
                return np.lexsort((-deg, -core))[:k].tolist()
            if meth == "ci":
                score = np.array(ci_scores(n, adj, alive, 2), float)
            elif meth in ("degree", "pagerank", "betweenness"):
                score = np.array(centrality(meth, n, adj, alive, seed), float)
            else:
                raise GuessError(f"no seed method {meth!r} (methods: {', '.join(SEED_METHODS)})")
            return np.argsort(-score, kind="stable")[:k].tolist()

        rr = rr_sampler(gr, nodes, model, beta, wf, random.Random(int(seed) + 1))
        owner, member, roots = [], [], []
        for t in range(int(samples)):
            if t % 1000 == 0:
                check_time()
            s = rr()
            owner.extend([t] * len(s))
            member.extend(s)
            roots.append(rr.root)
        owner, member = np.array(owner, np.intp), np.array(member, np.intp)
        drawn = np.maximum(np.bincount(roots, minlength=n), 1)
        rows, reach = [], {}
        for meth in which:
            label = label_of(meth)
            t0 = time.perf_counter()
            try:
                chosen = picks(label)
            except GuessError as e:
                rows.append({"method": label, "error": str(e).split("\n")[0]})
                continue
            took = time.perf_counter() - t0
            f = gr.addNodeField(f"seeds_{label}", INT, 0)
            if label != "influenceMax":
                for v in nodes:
                    f.set(v, 0)
                for r, i in enumerate(chosen):
                    f.set(nodes[i], r + 1)
            seeded = np.zeros(n, bool)
            seeded[chosen] = True
            hit = np.zeros(int(samples), bool)
            hit[owner[seeded[member]]] = True
            reach[label] = (chosen, np.bincount(roots, hit, n) / drawn)   # each node's chance of being reached
            rows.append({"method": label, "spread": round(n * float(hit.mean()), 1),
                         "share": round(float(hit.mean()), 3), "time": round(took, 2),
                         "_run": {"method": f"highlightOnly(seeds_{label} > 0)"}})
        rank(rows, wts, SEED_MEASURES)
        if gallery:
            from .clusterview import method_gallery, mix

            def paint(r):
                chosen, p = reach[r["method"]]
                col = {v: mix(x) for v, x in zip(nodes, p.tolist())}
                col.update({nodes[i]: "215,48,39" for i in chosen})
                return col, None
            method_gallery(session, gr, "Seeds, best first", rows, "method", paint)
        print(f"{k} seeds each ({model}{f', beta {beta}' if model == 'cascade' else ''}); "
              "click a method's name to highlight its seeds")
        return table(session, rows, "method")


__all__ = ["install", "menu_choices"]
