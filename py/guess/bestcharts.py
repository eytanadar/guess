"""Charts for judging bestX results: plotBest (a dot plot of any bestX table against a baseline),
and for backbones backboneSweep (a measure as the backbone grows) and backboneShuffle (edges kept
from real weights against shuffled ones), after Keegan's nx-backbone gallery."""
import numpy as np

from .model import GuessError, check_time

SCHEMA = "https://vega.github.io/schema/vega-lite/v6.json"
FIXED_SIZE = ("spanning", "pathfinder", "metric", "ultrametric", "pmfg", "doubly_stochastic")
SHUFFLED = ("disparity", "marginal", "noise", "lans", "ecm", "polya", "pathfinder", "metric", "ultrametric",
            "doubly_stochastic", "pmfg")      # sizes that depend on the weights (not a set share)


def _directions():
    """Every bestX command's {measure: higher is better} dicts."""
    from . import attacks, best, bestmore, bestviews
    from .layoutquality import METRICS
    return [best.BACKBONE_MEASURES, best.CLUSTER_MEASURES, best.LINK_MEASURES, best.MODEL_MEASURES,
            bestmore.SAMPLE_MEASURES, bestmore.SEED_MEASURES, bestviews.EMBEDDING_MEASURES,
            bestviews.BUNDLING_MEASURES, bestviews.SUMMARY_MEASURES, attacks.ATTACK_MEASURES, METRICS]


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and x == x


def _graph_arrays(session, weight, what):
    from .best import _undirected, weights_differ
    gr = session.graph
    wname = None if weight is None else str(getattr(weight, "name", weight))
    weighted = weights_differ(gr, wname)
    _nodes, pairs, w, _ = _undirected(gr, wname if weighted else None)
    if len(pairs) < 3:
        raise GuessError(f"{what} needs a graph with a few edges")
    return gr, wname, weighted, len(_nodes), pairs, w


def _methods(methods, default):
    return default if methods is None else [methods] if isinstance(methods, str) else list(methods)


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    @cmd
    def plotBest(table, baseline=None, measures=None, title=None, inline=False):
        """Draw a bestX result (bestBackbone, bestSample, bestSeeds, ...) as
        a dot plot in the dock: a panel per measure, a row per method (best
        score on top), a blue dot for each method and an orange diamond for
        the baseline it should beat. Each panel says which way is better.

        Arguments:
            table     the table a bestX command returned
            baseline  a method in the table to compare every other with
                      (default: each row's own baseline when it has one, as
                      bestBackbone's same-size weight cut; else "random" or
                      "nodes" when the table has it; else none)
            measures  the measures to draw (default: the command's measures
                      in the table)
            title     the chart's title
            inline    true draws the chart in the console under the cell, not in
                      the dock

        Example: t = bestSeeds(); plotBest(t)"""
        rows = getattr(table, "value", table)
        if not (isinstance(rows, (list, tuple)) and rows and all(isinstance(r, dict) for r in rows)):
            raise GuessError("plotBest(table): table is what a bestX command returned, e.g. t = bestSeeds()")
        key = next(iter(rows[0]))
        rows = sorted((r for r in rows if "error" not in r), key=lambda r: -r.get("score", -1))
        cols = [c for c in dict.fromkeys(c for r in rows for c in r)
                if not str(c).startswith("_") and c != key and any(_num(r.get(c)) for r in rows)]
        higher = max(_directions(), key=lambda d: len(set(d) & set(cols)))
        higher = higher if set(higher) & set(cols) else {}
        if measures is None:
            measures = [c for c in cols if c in higher] or [c for c in cols if c not in ("score", "time")]
            # a measure every method ties on (karate's singletons, all 0) is an empty panel
            measures = [c for c in measures if len({r.get(c) for r in rows if _num(r.get(c))}) > 1] or measures
        measures = [measures] if isinstance(measures, str) else list(measures)
        bad = [x for x in measures if x not in cols]
        if bad or not measures:
            raise GuessError(f"plotBest: no measure {', '.join(map(str, bad))} (measures: {', '.join(map(str, cols))})")
        names = [str(r[key]) for r in rows]
        if baseline is not None and str(baseline) not in names:
            raise GuessError(f"plotBest: no row {baseline!r} (rows: {', '.join(names)})")
        if baseline is None and not any("_baseline" in r for r in rows):
            baseline = next((b for b in ("random", "nodes") if b in names), None)
        ref = rows[names.index(str(baseline))] if baseline is not None else None

        def panel(m):
            return f"{m} ({'higher' if higher[m] else 'lower'} is better)" if m in higher else str(m)
        data = []
        for r, name in zip(rows, names):
            base = None if ref is r else ref if ref is not None else r.get("_baseline")
            for m in measures:
                if _num(r.get(m)):
                    data.append({"measure": panel(m), "method": name, "value": r[m], "kind": "method"})
                if base and _num(base.get(m)):
                    data.append({"measure": panel(m), "method": name, "value": base[m],
                                 "kind": f"baseline ({baseline})" if ref is not None else "baseline"})
        y = {"field": "method", "type": "nominal", "sort": names, "title": None}
        x = {"field": "value", "type": "quantitative", "scale": {"zero": False}, "title": None}
        tip = [{"field": "method"}, {"field": "kind"}, {"field": "value"}]
        kinds = list(dict.fromkeys(d["kind"] for d in data))
        shape = {"field": "kind", "type": "nominal", "title": None,
                 "scale": {"domain": kinds, "range": ["circle" if k == "method" else "diamond" for k in kinds]}}
        # orange diamonds behind blue dots: visible on light and dark backgrounds, and the legend
        # (color and shape of one field) shows them as drawn
        color = {"field": "kind", "type": "nominal", "title": None,
                 "scale": {"domain": kinds, "range": ["#4E79A7" if k == "method" else "#F28E2B" for k in kinds]}}
        layer = [{"transform": [{"filter": "datum.kind == 'method'"}],
                  "mark": {"type": "point", "filled": True, "size": 70, "opacity": 1},
                  "encoding": {"x": x, "y": y, "shape": shape, "color": color, "tooltip": tip}},
                 {"transform": [{"filter": "datum.kind != 'method'"}],
                  "mark": {"type": "point", "filled": True, "size": 120, "opacity": 0.9},
                  "encoding": {"x": x, "y": y, "shape": shape, "color": color, "tooltip": tip}}]
        layer.reverse()                          # baselines first, under the methods' dots
        if kinds == ["method"]:
            layer = layer[1:]                    # no baseline: an empty layer only draws warnings
        spec = {"$schema": SCHEMA, "data": {"values": data},
                "facet": {"field": "measure", "type": "nominal", "title": None, "sort": [panel(m) for m in measures]},
                # one column fits the dock's width; the console has room for three
                "columns": 3 if inline else 1, "resolve": {"scale": {"x": "independent"}},
                "spec": {"width": 130, "height": max(50, 13 * len(names)), "layer": layer}}
        session.vega_out(spec, title or f"{key}s compared", bool(inline))

    @cmd
    def backboneSweep(methods=None, measure="giant", points=20, weight="weight", inline=False):
        """Chart how a backbone measure changes as each backbone grows from a
        few edges to all of them (after Keegan's "How large should the
        backbone be?"): a line per ranked method, the share of edges kept
        across, the measure up. Methods with a size of their own (spanning,
        pathfinder, metric, ultrametric, pmfg, doubly_stochastic) are single
        squares; a cross marks where the methods with p-values stop at
        alpha = 0.05. The graph isn't changed.

        Arguments:
            methods  the bestBackbone methods to draw (default: those
                     bestBackbone tries)
            measure  one of bestBackbone's measures (default "giant", the
                     share of nodes in the largest component)
            points   how many sizes each ranked method is cut at
            weight   the edge field holding the weights
            inline   true draws the chart in the console under the cell, not in the dock

        Example: backboneSweep(["disparity", "noise", "threshold"], "communities")"""
        from .best import (BACKBONE_MEASURES, PVALUE_BACKBONES, backbone_base, backbone_mask, backbone_stats,
                           default_backbones)
        if measure not in BACKBONE_MEASURES:
            raise GuessError(f"backboneSweep: no measure {measure!r} (measures: {', '.join(BACKBONE_MEASURES)})")
        if int(points) < 2:
            raise GuessError("backboneSweep: points= is at least 2")
        gr, wname, weighted, n, pairs, w = _graph_arrays(session, weight, "backboneSweep")
        base = backbone_base(n, pairs, w, weighted)
        data = []
        for meth in _methods(methods, default_backbones(gr, wname)):
            meth = str(meth)

            def add(mask, kind):
                v = backbone_stats(n, pairs, w, mask, base, only=[measure])[measure]
                if v is not None:
                    data.append({"method": meth, "keep": round(float(mask.mean()), 4), "value": v, "kind": kind})
            try:
                if meth in FIXED_SIZE:
                    add(backbone_mask(meth, n, pairs, w, 1.0), "own size")
                    continue
                for keep in np.linspace(0, 1, int(points) + 1)[1:]:
                    check_time()
                    add(backbone_mask(meth, n, pairs, w, float(keep)), "sweep")
                if meth in PVALUE_BACKBONES:
                    add(backbone_mask(meth, n, pairs, w, 1.0, alpha=0.05), "alpha 0.05")
            except GuessError as e:
                print(f"{meth}: {str(e).splitlines()[0]}")
        if not data:
            raise GuessError(f"backboneSweep: no method gave a value of {measure}")
        x = {"field": "keep", "type": "quantitative", "title": "share of edges kept", "scale": {"domain": [0, 1]}}
        y = {"field": "value", "type": "quantitative", "title": measure, "scale": {"zero": False}}
        color = {"field": "method", "type": "nominal", "title": None}
        tip = [{"field": "method"}, {"field": "kind"}, {"field": "keep"}, {"field": "value"}]

        def only(kind, mark):
            return {"transform": [{"filter": f"datum.kind == '{kind}'"}], "mark": mark,
                    "encoding": {"x": x, "y": y, "color": color, "tooltip": tip}}
        layer = [only("sweep", {"type": "line", "point": {"size": 20}}),
                 only("own size", {"type": "point", "shape": "square", "filled": True, "size": 90}),
                 only("alpha 0.05", {"type": "point", "shape": "cross", "filled": True, "size": 120})]
        session.vega_out({"$schema": SCHEMA, "data": {"values": data}, "width": 200, "height": 200, "layer": layer},
                         f"backbone {measure} by size", bool(inline))

    @cmd
    def backboneShuffle(methods=None, runs=20, alpha=0.05, seed=0, weight="weight", inline=False):
        """Chart how many edges each backbone keeps from the real weights
        against the same edges with their weights shuffled (the same
        topology, the weights' signal gone): a filled dot for the real
        weights, a hollow one for the shuffles' mean and a bar for their
        range. A method that keeps about as much from shuffled weights is
        finding noise. Methods that keep a set share (threshold,
        strongest, ...) keep the same number either way and are left out.
        The graph isn't changed.

        Arguments:
            methods  the bestBackbone methods to try (default: those
                     bestBackbone tries whose size depends on the weights)
            runs     how many shuffles
            alpha    the significance level of the methods with p-values
            seed     random seed of the shuffles
            weight   the edge field holding the weights
            inline   true draws the chart in the console under the cell, not in the dock

        Example: backboneShuffle(["disparity", "noise", "marginal"], runs=50)"""
        from .best import backbone_mask, default_backbones
        gr, wname, weighted, n, pairs, w = _graph_arrays(session, weight, "backboneShuffle")
        if not weighted:
            raise GuessError("backboneShuffle: the weights are all the same, so shuffling them changes nothing")
        which = [str(x) for x in _methods(methods, default_backbones(gr, wname))]
        left = [x for x in which if x not in SHUFFLED]
        if left and methods is not None:
            print(f"left out (they keep a set share): {', '.join(left)}")
        rng = np.random.default_rng(seed)
        data = []
        for meth in (x for x in which if x in SHUFFLED):
            try:
                real = backbone_mask(meth, n, pairs, w, 1.0, alpha=float(alpha)).mean()
                fake = []
                for _ in range(int(runs)):
                    check_time()
                    fake.append(backbone_mask(meth, n, pairs, rng.permutation(w), 1.0, alpha=float(alpha)).mean())
            except GuessError as e:
                print(f"{meth}: {str(e).splitlines()[0]}")
                continue
            data.append({"method": meth, "real": round(float(real), 4), "shuffled": round(float(np.mean(fake)), 4),
                         "low": round(float(np.min(fake)), 4), "high": round(float(np.max(fake)), 4),
                         "ratio": round(float(np.mean(fake) / real), 3) if real else None})
        if not data:
            raise GuessError("backboneShuffle: no method to compare (methods with p-values, pathfinder, metric, ...)")
        order = [d["method"] for d in sorted(data, key=lambda d: d["ratio"] if d["ratio"] is not None else 9)]
        y = {"field": "method", "type": "nominal", "sort": order, "title": None}
        tip = [{"field": f} for f in ("method", "real", "shuffled", "low", "high", "ratio")]
        layer = [{"mark": {"type": "rule", "color": "#999", "strokeWidth": 2},
                  "encoding": {"y": y, "x": {"field": "low", "type": "quantitative", "title": "share of edges kept"},
                               "x2": {"field": "high"}, "tooltip": tip}},
                 {"mark": {"type": "point", "filled": False, "size": 80, "color": "#E15759"},
                  "encoding": {"y": y, "x": {"field": "shuffled", "type": "quantitative"}, "tooltip": tip}},
                 {"mark": {"type": "point", "filled": True, "size": 80, "color": "#4E79A7"},
                  "encoding": {"y": y, "x": {"field": "real", "type": "quantitative"}, "tooltip": tip}}]
        session.vega_out({"$schema": SCHEMA, "data": {"values": data}, "width": 190,
                          "height": max(60, 22 * len(data)), "layer": layer},
                         f"edges kept: real weights (filled) vs {int(runs)} shuffles (hollow, range)", bool(inline))
        print("filled: real weights; hollow: shuffled mean (bar: range). "
              "Methods keeping as much from shuffled weights are suspect.")


__all__ = ["install"]
