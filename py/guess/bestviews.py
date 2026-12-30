"""Compare embeddings, edge bundlings and graph summaries: bestEmbedding, bestBundling and
bestSummary, scored and ranked like bestBackbone (best.py)."""
import contextlib
import io
import math
import time

import numpy as np

from .best import _louvain, _r, _undirected, _with_arg, quiet, rank, table, weights_for
from .model import GuessError, check_time

EMBEDDINGS = ["node2vec", "spectral", "svd", "gsvd", "random"]
EMBEDDING_MEASURES = {"auc": True, "communities": True}
BUNDLINGS = ["mingle", "fdeb", "path"]
BUNDLING_MEASURES = {"ink": True, "distortion": False}
SUMMARIES = ["structures", "snapGroups", "supergraph"]
SUMMARY_MEASURES = {"compression": True, "wrong": False, "size": False}


def menu_choices(session, cmd):
    """The dialog of a "Choose the best …" menu item for these commands, or None."""
    if cmd == "bestEmbedding":
        return {"title": "Pick the best embedding", "ok": "Compare them", "groups": [("Embeddings", EMBEDDINGS)],
                "default": EMBEDDINGS,
                "note": "Each method embeds the graph with a tenth of its edges hidden and is scored on how well "
                        "its coordinates find them again (AUC) and on how well k-means on them recovers the "
                        "Louvain communities; the best one's coordinates are kept in emb0, emb1, ..."}
    if cmd == "bestBundling":
        return {"title": "Pick the best edge bundling", "ok": "Try them", "groups": [("Bundlings", BUNDLINGS)],
                "default": BUNDLINGS,
                "note": "Each bundling is scored on how much ink it saves over straight edges and how much longer "
                        "it makes the edges; the best one is kept (undo goes back)."}
    if cmd == "bestSummary":
        return {"title": "Pick the best summary", "ok": "Compare them", "groups": [("Summaries", SUMMARIES)],
                "default": SUMMARIES,
                "note": "Each summary is scored on how much shorter it makes the network's description (in bits, "
                        "with the same code for the errors) and how many pairs it gets wrong without corrections; "
                        "the best one's node field is kept."}
    return None


def _which(methods, known, what):
    which = list(known) if methods is None else [methods] if isinstance(methods, str) else list(methods)
    bad = [x for x in which if x not in known]
    if bad or not which:
        raise GuessError(f"{what}: methods are {', '.join(known)}")
    return which


def _cosine(X, a, b):
    norm = np.linalg.norm(X, axis=1)
    U = X / np.where(norm > 0, norm, 1.0)[:, None]
    return (U[a] * U[b]).sum(1)


def _ink(paths, cell):
    """Grid cells of side `cell` the polylines pass through: a raster proxy for ink."""
    segs = np.array([(*p, *q) for path in paths for p, q in zip(path, path[1:])], float)
    cnt = np.maximum(1, np.ceil(np.hypot(segs[:, 2] - segs[:, 0], segs[:, 3] - segs[:, 1]) / (cell / 2))).astype(np.intp)
    reps = cnt + 1
    j = np.arange(reps.sum()) - np.repeat(np.cumsum(reps) - reps, reps)
    t = (j / np.repeat(cnt, reps))[:, None]
    s = np.repeat(segs, reps, axis=0)
    pts = np.floor((s[:, :2] + t * (s[:, 2:] - s[:, :2])) / cell).astype(np.int64)
    return len(np.unique(pts, axis=0))


def _group_code(lab, nb, n, m):
    """A grouping read as a summary graph: a superedge between two groups (or inside one) when
    more than half their pairs are linked. (bits with VoG's error code, pairs wrong without
    corrections, groups + superedges)."""
    from .summarize import LN, area_bits
    lab = np.unique(np.asarray(lab), return_inverse=True)[1]
    G = int(lab.max()) + 1
    size = np.bincount(lab, minlength=G).astype(np.int64)
    a = np.array([x for x in range(n) for y in nb[x] if x < y], np.intp)
    b = np.array([y for x in range(n) for y in nb[x] if x < y], np.intp)
    ga, gb = np.minimum(lab[a], lab[b]), np.maximum(lab[a], lab[b])
    cnt = np.bincount(ga.astype(np.int64) * G + gb, minlength=G * G)
    u = np.flatnonzero(cnt)
    gu, gv, e = u // G, u % G, cnt[u]
    pairs = np.where(gu == gv, size[gu] * (size[gu] - 1) // 2, size[gu] * size[gv])
    sup = 2 * e > pairs + 1                       # summarize.encode's rule: a superedge costs less than the edges
    p, p1 = int(pairs[sup].sum()), int(e[sup].sum())
    N = n * (n - 1) // 2
    model = LN(G) + (n * math.log2(G) if G > 1 else 0) + area_bits(int(sup.sum()), G * (G + 1) // 2)
    return model + area_bits(p - p1, p) + area_bits(m - p1, N - p), (p - p1) + (m - p1), G + int(sup.sum())


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    @cmd
    def bestEmbedding(methods=None, dims=8, hide=0.1, weights=None, apply=True, name="emb", seed=0):
        """Embed the graph with several methods (as embed) and rank them by
        how well the coordinates describe it. Direction and edge weights are
        ignored.

        Arguments:
            methods  the methods to try, from: node2vec, spectral, svd, gsvd,
                     random (default: all)
            dims     how many dimensions
            hide     the share of edges hidden for the link test (0 to 1)
            weights  how much each measure counts, as in bestLayout, or a
                     measure's name to rank by that alone
            apply    true keeps the winner's coordinates in the node fields
                     name0, name1, ...
            name     the fields' prefix
            seed     random seed for the hidden edges and the methods

        Measures (higher is better):
          auc          link prediction: each method embeds the graph with the
                       hidden edges removed, and the cosine of two nodes'
                       vectors scores the pair; the chance a hidden edge
                       outscores an unlinked pair
          communities  how alike k-means on the full graph's coordinates (as
                       many groups as Louvain finds) and Louvain communities
                       are (NMI)
        time (seconds, both embeddings) is reported but not scored.

        Example: bestEmbedding(["spectral", "svd"])"""
        from .extras import _store_embedding, embed_array
        from .roles import kmeans_best
        from .stattests import auc
        from .structure import compare_partitions
        which = _which(methods, EMBEDDINGS, "bestEmbedding")
        wts = weights_for("bestEmbedding", weights, EMBEDDING_MEASURES)
        if not 0 < float(hide) < 1:
            raise GuessError("bestEmbedding: hide= is a share of the edges, between 0 and 1")
        gr = session.graph
        nodes, pairs, _w, _m = _undirected(gr, None)
        n, m = len(nodes), len(pairs)
        if n < 3 or m < 5:
            raise GuessError("bestEmbedding needs a graph with a few edges")
        rng = np.random.default_rng(seed)
        hid = np.zeros(m, bool)
        hid[rng.choice(m, max(1, round(float(hide) * m)), replace=False)] = True
        free = n * (n - 1) // 2 - m
        if not free:
            raise GuessError("bestEmbedding needs some unlinked pairs")
        linked = set((pairs[:, 0] * n + pairs[:, 1]).tolist())
        neg, need = set(), min(5 * int(hid.sum()), free)
        while len(neg) < need:
            check_time()
            a, b = rng.integers(n, size=(2, 2 * need))
            neg |= {x for x in (np.minimum(a, b) * n + np.maximum(a, b)).tolist() if x // n != x % n and x not in linked}
        neg = np.array(sorted(neg)[:need])
        ta, tb = np.r_[pairs[hid, 0], neg // n], np.r_[pairs[hid, 1], neg % n]
        truth = np.r_[np.ones(hid.sum(), bool), np.zeros(need, bool)]

        def adjacency(P):
            A = np.zeros((n, n))
            A[P[:, 0], P[:, 1]] = A[P[:, 1], P[:, 0]] = 1
            return A
        A_train, A_full = adjacency(pairs[~hid]), adjacency(pairs)
        lab0 = _louvain(n, pairs)[0]
        rows, coords = [], {}
        for meth in which:
            check_time()
            t0 = time.perf_counter()
            try:
                score = _cosine(embed_array(A_train, meth, int(dims), seed), ta, tb)
                X = embed_array(A_full, meth, int(dims), seed)
            except GuessError as e:
                rows.append({"method": meth, "error": str(e)})
                continue
            took = time.perf_counter() - t0
            lab = kmeans_best(X, int(lab0.max()) + 1, seed, starts=3)
            coords[meth] = X
            xy = X[:, :2] if X.shape[1] > 1 else np.c_[X[:, 0], np.zeros(n)]
            xy = (xy - xy.min(0)) / np.where(np.ptp(xy, 0) > 0, np.ptp(xy, 0), 1) * 1000     # as scatterLayout places them
            shown = session.keep_preview({"pos": [c for v, (x, y) in zip(nodes, xy.tolist()) for c in (v._id, x, 1000 - y)]})
            nm = str(getattr(name, "name", name))
            rows.append({"method": meth, "auc": _r(auc(score, truth), 3),
                         "communities": _r(compare_partitions(lab0, lab), 3), "time": round(took, 3),
                         "_run": {"method": f"embed(dims={int(dims)}, method={meth!r}, name={nm!r}, seed={seed})\n"
                                            f"scatterLayout({nm}0, {nm}1)"},
                         "_preview": {"method": shown}})
        rank(rows, wts, EMBEDDING_MEASURES)
        best = max((r for r in rows if "score" in r), key=lambda r: r["score"], default=None)
        if apply and best is not None:
            with contextlib.redirect_stdout(io.StringIO()):
                _store_embedding(gr, nodes, coords[best["method"]], str(getattr(name, "name", name)))
            print(f"best: {best['method']} -> {name}0 ... {name}{coords[best['method']].shape[1] - 1}")
        print("point at a method's name to see its first two coordinates; click it to embed and lay out by them")
        return table(session, rows, "method")

    @cmd
    def bestBundling(methods=None, strength=0.85, weights=None, apply=True, gallery=False):
        """Bundle the edges with several methods (as bundleEdges) and keep the
        best. The whole search is one undo step.

        Arguments:
            methods   the methods to try, from: mingle, fdeb, path (default:
                      all)
            strength  0 to 1: how far each pulls toward its bundles
            weights   how much each measure counts, as in bestLayout, or a
                      measure's name to rank by that alone
            apply     false only compares: the edges stay as they were
            gallery   true opens a picture of each method's bundled edges,
                      side by side, best first; click one to bundle with it

        Measures (higher is better):
          ink         the share of ink saved over straight edges: the drawing
                      is cut into a grid (500 cells across) and the cells the
                      edges pass through are counted
          distortion  how much longer edges get: the mean ratio of each drawn
                      edge's length to its straight length (lower)
        time (seconds) is reported but not scored.

        Example: bestBundling(["mingle", "path"])"""
        from .glyphs import _c
        which = _which(methods, BUNDLINGS, "bestBundling")
        wts = weights_for("bestBundling", weights, BUNDLING_MEASURES)
        gr, view = session.graph, session.view
        es, ends = [], []
        for e in gr._edges_list():
            pa, pb = (_c(e._n1, "x"), _c(e._n1, "y")), (_c(e._n2, "x"), _c(e._n2, "y"))
            if pa != pb:
                es.append(e)
                ends.append((pa, pb))
        if len(es) < 2:
            raise GuessError("bestBundling needs a drawing with a few edges")
        xy = np.array([p for pq in ends for p in pq])
        cell = float(np.hypot(*np.ptp(xy, 0))) / 500
        straight = np.array([math.dist(pa, pb) for pa, pb in ends])
        ink0 = _ink([list(pq) for pq in ends], cell)

        def look():
            return {e: list(p) for e, p in gr.bends.items()}, getattr(view, "routing", None)

        def restore(state):
            bends, routing = state
            gr.clear_bends()
            for e, p in bends.items():
                gr.set_bends(e, p)
            view.routing = routing
        start, kept, rows = look(), {}, []
        for meth in which:
            check_time()
            restore(start)
            t0 = time.perf_counter()
            try:
                with quiet(session):
                    session.ns["bundleEdges"](method=meth, strength=strength)
            except GuessError as e:
                rows.append({"method": meth, "error": str(e)})
                continue
            took = time.perf_counter() - t0
            paths = [[pa, *gr.bends.get(e, []), pb] for e, (pa, pb) in zip(es, ends)]
            drawn = np.array([sum(math.dist(p, q) for p, q in zip(path, path[1:])) for path in paths])
            kept[meth] = look()
            shown = session.keep_preview({"bends": [[e._id, [c for p in b for c in p]] for e, b in kept[meth][0].items()]})
            rows.append({"method": meth, "ink": _r(1 - _ink(paths, cell) / ink0, 3),
                         "distortion": _r((drawn / straight).mean(), 3), "time": round(took, 3),
                         "_run": {"method": f"bundleEdges(method={meth!r}, strength={strength})"},
                         "_preview": {"method": shown}})
        rank(rows, wts, BUNDLING_MEASURES)
        best = max((r for r in rows if "score" in r), key=lambda r: r["score"], default=None)
        if gallery:
            from .clusterview import emit_tiles, method_tile
            tiles = [method_tile(gr, r["method"], f"score {r['score']}", paths=kept[r["method"]][0], edge_focus=True,
                                 code=r["_run"]["method"])
                     for r in sorted((r for r in rows if "score" in r), key=lambda r: -r["score"])]
            emit_tiles(session, "bestBundling", "Bundlings tried, best first", tiles, shared=True)
        restore(kept[best["method"]] if apply and best is not None else start)
        view.changed()
        if apply and best is not None:
            print(f"best: {best['method']} (undo goes back)")
        print("click a method's name to bundle with it")
        return table(session, rows, "method")

    @cmd
    def bestSummary(methods=None, k=10, by=None, weights=None, apply=True, seed=0, gallery=False):
        """Summarize the graph several ways and rank the summaries by how well
        they describe it. Each summary is a model of which pairs are linked:
        structures (VoG) predicts the cells of its cliques, stars, chains and
        cores; snapGroups (k-SNAP) and supergraph group the nodes, and two
        groups (or one with itself) count as linked when more than half
        their pairs are. Direction is ignored.

        Arguments:
            methods  the summaries to try, from: structures, snapGroups,
                     supergraph (default: all)
            k        how many groups snapGroups ends with
            by       a node field snapGroups starts from (without one it
                     splits only where members link differently, so it
                     may stop at one or two groups)
            weights  how much each measure counts, as in bestLayout, or a
                     measure's name to rank by that alone
            apply    true runs the winner's command, so its node field
                     (structure, snap_class or supernode) is kept
            seed     random seed for supergraph
            gallery  true opens a picture of each summary, best first, its
                     nodes colored by group (structures: by the first
                     structure each is in, gray when in none); click one to
                     run it

        Measures (higher is better):
          compression  how much shorter the network's description is with
                       the summary than as noise (1 - bits / bits as noise);
                       the summary's own bits (VoG's code for structures; the
                       group of each node and the linked group pairs for the
                       others) plus its errors, in VoG's code for all three
          wrong        pairs the summary gets wrong without corrections, as a
                       share of the edges (lower)
          size         structures, or groups plus linked group pairs (lower;
                       not scored unless weighted: a structure and a group
                       aren't the same unit)
        time (seconds) is reported but not scored.

        Example: bestSummary(k=20)"""
        from .motifcounts import _simple
        from .model import NODE, as_field
        from .summarize import Coding, ksnap, summarize, supergraph_of
        which = _which(methods, SUMMARIES, "bestSummary")
        wts = weights_for("bestSummary", weights, SUMMARY_MEASURES, {"size"})
        gr = session.graph
        nodes, nb = _simple(gr)
        n = len(nodes)
        E = {(a, b) for a in range(n) for b in nb[a] if a < b}
        m = len(E)
        if n < 3 or not m:
            raise GuessError("bestSummary needs a graph with some edges")
        noise = Coding(n, E).bits()
        start, by_name = [0] * n, None
        if by is not None:
            f = as_field(gr, by, "bestSummary", (NODE,))
            ids = {}
            start, by_name = [ids.setdefault(f.get(v), len(ids)) for v in nodes], f.name
            if int(k) < len(ids):
                raise GuessError(f"bestSummary: k={k} is fewer than the {len(ids)} groups of {f.name}")
        runs = {"structures": "structures()", "snapGroups": f"snapGroups({by_name + ', ' if by_name else ''}k={int(k)})",
                "supergraph": f"supergraph(seed={int(seed)})"}
        rows, groups = [], {}
        for meth in which:
            check_time()
            t0 = time.perf_counter()
            if meth == "structures":
                chosen, _empty, bits = summarize(nb, "greedy", None)
                X = set().union(*(r["exact"] for r in chosen))
                P = set().union(*(r["pred"] for r in chosen)) - X
                wrong, size = len(P - E) + len(E - P - X), len(chosen)
                lab = [None] * n
                for c, r in reversed(list(enumerate(chosen))):     # each node's first structure
                    for i in r["nodes"]:
                        lab[i] = c
            else:
                lab = ksnap(nb, start, int(k))[0] if meth == "snapGroups" else supergraph_of(nb, seed=int(seed)).of
                bits, wrong, size = _group_code(lab, nb, n, m)
            groups[meth] = lab
            rows.append({"method": meth, "compression": _r(1 - bits / noise, 3), "wrong": _r(wrong / m, 3),
                         "size": size, "time": round(time.perf_counter() - t0, 3), "_run": {"method": runs[meth]}})
        rank(rows, wts, SUMMARY_MEASURES, counts={"size"})
        if gallery:
            from .clusterview import method_gallery
            from .colors import distinctColors

            def paint(r):
                lab = [int(x) if x is not None else None for x in groups[r["method"]]]
                pal = distinctColors(max((x for x in lab if x is not None), default=-1) + 1)
                return {v: "200,200,200" if x is None else pal[x] for v, x in zip(nodes, lab)}, None
            method_gallery(session, gr, "Summaries, best first", rows, "method", paint)
        best = max((r for r in rows if "score" in r), key=lambda r: r["score"], default=None)
        if apply and best is not None:
            with quiet(session):
                eval(_with_arg(runs[best["method"]], "show=false"), session.ns)  # noqa: S307 - our own command
            print(f"best: {best['method']} (ran {runs[best['method']]})")
        print("click a method's name to run it")
        return table(session, rows, "method")


__all__ = ["install", "menu_choices", "EMBEDDINGS", "BUNDLINGS", "SUMMARIES"]
