"""Try alternatives and rank them by measures: the shared scoring used by
bestLayout, and bestClusters, bestLinks, bestModel and bestBackbone."""
import contextlib
import inspect
import io
import math
import re
import time

import numpy as np

from . import igr
from .model import DEADLINE, DOUBLE, GuessError, TimeLimitReached
from .structure import compare_partitions


# ---- shared --------------------------------------------------------------------------

def weights_for(what, weights, higher, unscored=()):
    """weights= as given (a dict of adjustments, or one measure's name) -> {measure: weight}."""
    if isinstance(weights, str):
        w = {m: 0 for m in higher} | {weights: 1}
    else:
        w = {m: int(m not in unscored) for m in higher} | dict(weights or {})
    bad = set(w) - set(higher)
    if bad:
        raise GuessError(f"{what}: no measure {', '.join(sorted(bad))} (measures: {', '.join(higher)})")
    return w


def rank(rows, weights, higher, counts=()):
    """Give each row a 0-1 'score' (1 = best on every weighted measure), min-max across
    the rows. higher[m] is True when more is better; counts are compared on a log scale.
    A row without a measure others have counts as worst on it; a measure fewer than
    two rows have isn't scored."""
    ok = [r for r in rows if "error" not in r]
    weights = {m: w for m, w in weights.items()
               if w and sum(r.get(m) is not None for r in ok) >= min(2, len(ok))}
    total = sum(weights.values()) or 1
    for r in ok:
        bad = 0.0
        for m, w in weights.items():
            f = math.log1p if m in counts else float      # counts: 50 vs 500 matters more than 50000 vs 50450
            vals = [f(x[m]) for x in ok if x.get(m) is not None]
            lo, hi = min(vals), max(vals)
            if r.get(m) is None:
                bad += w
            elif hi > lo:
                frac = (f(r[m]) - lo) / (hi - lo)
                bad += w * (1 - frac if higher[m] else frac)
        r["score"] = round(1 - bad / total, 3)


@contextlib.contextmanager
def quiet(session):
    """Candidates run without animating or printing their own notes (they'd bury the table)."""
    session.tick = lambda force=False: None
    session.tick_due = lambda: False
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            yield
    finally:
        del session.tick, session.tick_due


@contextlib.contextmanager
def scratch(session):
    """Let a generator fill the graph without touching it: the graph gets empty nodes
    and edges (built-in fields kept, no undo journal, nothing sent to the display), and
    everything comes back afterward. Yields the graph to read."""
    gr, view = session.graph, session.view
    saved = dict(gr.__dict__)
    looks = (getattr(view, "drag", None), getattr(view, "guides", None))
    blank = {}
    for k, v in saved.items():
        if k in ("node_schema", "edge_schema"):
            blank[k] = {name: f for name, f in v.items() if f.builtin}
        elif k == "lazy_fields":
            blank[k] = dict(v)
        elif isinstance(v, (dict, set, list)):
            blank[k] = type(v)()
        else:
            blank[k] = v
    blank["journal"] = None
    blank["_version"] = saved["_version"] + 1_000_000   # computed-field caches never mistake it for the real graph
    own_emit = "emit" in session.__dict__
    emit = session.emit
    session.emit = lambda msg: None
    gr.__dict__.clear()
    gr.__dict__.update(blank)
    try:
        yield gr
    finally:
        gr.__dict__.clear()
        gr.__dict__.update(saved)
        if own_emit:
            session.emit = emit
        else:
            del session.emit
        view.drag, view.guides = looks


def sample_code(session, code, k):
    """A generator call for sample k: seed=k unless it gives one, and no layout."""
    params = _command(session, code)
    if "seed" in params and "seed=" not in code:
        code = _with_arg(code, f"seed={k}")
    if "layout" in params and "layout=" not in code:
        code = _with_arg(code, "layout=false")
    return code


def run(session, code, each=None):
    """Run one candidate (console code or a callable); returns (result, seconds).
    each= caps it in seconds (only code that checks the time limit notices)."""
    outer, mine = DEADLINE[0], None
    if each:
        mine = (time.monotonic() + float(each), float(each))
        if outer is None or mine[0] < outer[0]:
            DEADLINE[0] = mine
    t0 = time.perf_counter()
    try:
        if isinstance(code, str):
            out = eval(code if "(" in code else code + "()", session.ns)  # noqa: S307 - the user's own console code
        else:
            out = code()
    except TimeLimitReached as err:
        if mine is not None and getattr(err, "limit", None) is mine:
            raise GuessError(f"stopped after {float(each):g} s (each=)") from None
        raise
    finally:
        DEADLINE[0] = outer
    return out, time.perf_counter() - t0


def label_of(code):
    return code if isinstance(code, str) else getattr(code, "__name__", repr(code))


def call_params(session, code):
    """{parameter: value} of console code that is one call, e.g. bigAngleLayout(cosine=1, sine=3);
    positional arguments get their parameter's name. {} for anything else."""
    import ast
    try:
        call = ast.parse(code.strip(), mode="eval").body
    except (SyntaxError, AttributeError, ValueError):
        return {}
    if not isinstance(call, ast.Call):
        return {}

    def value(node):
        try:
            return ast.literal_eval(node)
        except (ValueError, SyntaxError, TypeError):
            return ast.unparse(node)
    names = [p for p in _command(session, ast.unparse(call.func)) if p not in ("self",)]
    out = {(names[i] if i < len(names) else f"arg{i + 1}"): value(a) for i, a in enumerate(call.args)}
    out.update({k.arg: value(k.value) for k in call.keywords if k.arg})
    return out


def param_columns(session, rows, key):
    """Rows whose key is a call get a column for each parameter that differs between
    them (so a grid search can be sorted or charted by its settings)."""
    params = [call_params(session, r[key]) if isinstance(r.get(key), str) and "error" not in r else {} for r in rows]
    names = list(dict.fromkeys(k for p in params for k in p))
    # a column for a setting with more than one value (rows without it, such as built-in models, stay blank)
    vary = [k for k in names if len({repr(p[k]) for p in params if k in p}) > 1]
    out = []
    for r, p in zip(rows, params):
        cols = {(k if k not in r else f"{k}="): p.get(k) for k in vary}
        head = {key: r[key], **({"score": r["score"]} if "score" in r else {})}
        out.append({**head, **cols, **r})
    return out


def paramGrid(command, **params):
    """Console code for a call with every combination of the parameters' values."""
    import itertools
    name = command if isinstance(command, str) else getattr(command, "__name__", None)
    if not name:
        raise GuessError("paramGrid(command, name=[values], ...): command is a command, e.g. paramGrid(bigAngleLayout, sine=[0, 1, 3])")

    def lit(v):
        if hasattr(v, "name") and not isinstance(v, (str, int, float, bool)):    # a field: its name
            return str(v.name)
        return repr(v)
    vals = [list(v) if isinstance(v, (list, tuple, range)) else [v] for v in params.values()]
    out = []
    for combo in itertools.product(*vals):
        code = name
        for k, v in zip(params, combo):
            code = _with_arg(code, f"{k}={lit(v)}")
        out.append(code if code.endswith(")") else code + "()")
    return out


def table(session, rows, key):
    """Best first, with key, score and any varying parameters as the first columns."""
    rows.sort(key=lambda r: -r.get("score", -1))
    rows = param_columns(session, rows, key)
    from .outformats import Formatted, to_format
    return Formatted(rows, to_format(session, "table"))


def _r(x, d=4):
    return None if x is None else round(float(x), d)


def _ranks(x):
    return np.argsort(np.argsort(x, kind="stable"), kind="stable").astype(float)


def _spearman(a, b):
    a, b = _ranks(np.asarray(a, float)), _ranks(np.asarray(b, float))
    if a.std() == 0 or b.std() == 0:
        return 1.0 if a.std() == b.std() else 0.0
    return float(np.corrcoef(a, b)[0, 1])


def _undirected(graph, weight="weight"):
    """(nodes, pairs as an (m, 2) index array a < b, summed weights, edges per pair):
    direction ignored, self-loops dropped, parallel edges merged."""
    nodes = graph._nodes_list()
    idx = {v: i for i, v in enumerate(nodes)}
    acc, members = {}, {}
    for e in graph._edges_list():
        a, b = idx[e._n1], idx[e._n2]
        if a == b:
            continue
        k = (min(a, b), max(a, b))
        w = 1.0
        if weight is not None:
            try:
                w = float(e._vals.get(weight, 1.0))
            except (TypeError, ValueError):
                w = 1.0
            w = w if math.isfinite(w) and w > 0 else 0.0
        acc[k] = acc.get(k, 0.0) + w
        members.setdefault(k, []).append(e)
    keys = sorted(acc)
    pairs = np.array(keys, np.intp).reshape(-1, 2)
    return nodes, pairs, np.array([acc[k] for k in keys], float), [members[k] for k in keys]


def _louvain(n, pairs, w=None, seed=0):
    from .algorithms import _nx
    nx = _nx()
    G = nx.Graph()
    G.add_nodes_from(range(n))
    G.add_weighted_edges_from((int(a), int(b), float(x)) for (a, b), x in
                              zip(pairs, np.ones(len(pairs)) if w is None else w))
    comms = igr.louvain(G, weight="weight", seed=seed) if len(pairs) else [{i} for i in range(n)]
    lab = np.zeros(n, np.intp)
    for c, members in enumerate(comms):
        lab[list(members)] = c
    q = nx.community.modularity(G, comms, weight="weight") if len(pairs) else 0.0
    return lab, float(q)


# ---- partitions ----------------------------------------------------------------------

def partition_stats(n, pairs, w, lab):
    """modularity, conductance (mean over clusters, by size), coverage, singletons."""
    W = w.sum()
    a, b = pairs[:, 0], pairs[:, 1]
    k = np.bincount(lab, minlength=lab.max() + 1)
    vol = np.bincount(lab[a], w, len(k)) + np.bincount(lab[b], w, len(k))
    same = lab[a] == lab[b]
    inside = np.bincount(lab[a][same], w[same], len(k))
    q = float((inside / W - (vol / (2 * W)) ** 2).sum())
    den = np.minimum(vol, 2 * W - vol)
    # a cluster holding all the edges has no outside: it found nothing, so it counts as worst (1)
    cond = np.where(den > 0, (vol - 2 * inside) / np.where(den > 0, den, 1), np.where(vol > 0, 1.0, 0.0))
    return {"modularity": q, "conductance": float((cond * k).sum() / n),
            "coverage": float(inside.sum() / W), "singletons": float(k[k == 1].sum() / n)}


def labels_of(result, nodes):
    """A clustering command's result (a set of sets of nodes) as one label per node;
    nodes in no cluster are their own."""
    idx = {v: i for i, v in enumerate(nodes)}
    lab = np.full(len(nodes), -1, np.intp)
    groups = list(result) if hasattr(result, "__iter__") and not isinstance(result, (str, bytes)) else []
    c = 0
    for grp in groups:
        if not hasattr(grp, "__iter__") or isinstance(grp, (str, bytes)):
            raise GuessError("didn't return clusters (a set of sets of nodes)")
        hit = False
        for v in grp:
            i = idx.get(v)
            if i is not None and lab[i] < 0:
                lab[i], hit = c, True
        c += hit
    if not c:
        raise GuessError("didn't return clusters (a set of sets of nodes)")
    free = lab < 0
    lab[free] = c + np.arange(free.sum())
    return np.unique(lab, return_inverse=True)[1]


def _with_arg(code, arg):
    """Console code for a call with one more keyword argument."""
    code = code.strip()
    if not code.endswith(")"):
        return f"{code}({arg})"
    head = code[:-1].rstrip()
    return f"{head}{'' if head.endswith('(') else ', '}{arg})"


def _command(session, code):
    fn = session.ns.get(code.split("(")[0].strip()) if isinstance(code, str) else code
    try:
        return inspect.signature(fn).parameters if fn is not None else {}
    except (TypeError, ValueError):
        return {}


def _field_name(session, code):
    """The node field a clustering command stored its result in: name= if given, else its default."""
    if isinstance(code, str):
        m = re.search(r"\bname\s*=\s*['\"]([^'\"]+)['\"]", code)
        if m:
            return m.group(1)
    p = _command(session, code).get("name")
    return p.default if p is not None and isinstance(p.default, str) else None


CLUSTER_MEASURES = {"modularity": True, "conductance": False, "coverage": True, "singletons": False,
                    "stability": True, "agreement": True, "truth": True}
# every clustering bestClusters can compare (a partition, no arguments needed), for the menu's dialog
CLUSTER_FAMILIES = [
    ("Modularity", ["louvainClusters()", "leidenClusters()", "fastGreedyClusters()", "eigenvectorClusters()",
                    "spinglassClusters()", "optimalClusters()"]),
    ("Flow and spreading", ["infomapClusters()", "walktrapClusters()", "mclClusters()", "labelPropagationClusters()",
                            "chineseWhispersClusters()", "voronoiClusters()"]),
    ("Other", ["hierarchicalClusters()", "strengthClusters()", "motifClusters()", "mcodeClusters()",
               "sbmClusters()"]),
]


def weights_differ(gr, wname="weight"):
    """Every graph has a weight field: do its values differ?"""
    return wname is not None and wname in gr.edge_schema and len({e._vals.get(wname) for e in gr._edges_list()}) > 1


def default_backbones(gr, wname="weight"):
    """What bestBackbone() tries: every backbone but marginal (for counts only), and threshold only when the
    weights differ."""
    return [x for x in BACKBONES if (weights_differ(gr, wname) or x != "threshold") and x != "marginal"]


def menu_choices(session, cmd):
    """The dialog of a "Choose the best …" menu item for cmd: its title, note, the candidates in groups, and
    the command's own defaults (ticked; choosing exactly those runs cmd() plainly)."""
    from .attacks import ATTACKS
    from .layoutquality import DEFAULT_LAYOUTS, LAYOUT_FAMILIES
    from .measures import METHODS
    if cmd == "bestLayout":
        return {"title": "Pick the best layout", "ok": "Try them", "groups": LAYOUT_FAMILIES, "default": DEFAULT_LAYOUTS,
                "note": "Each layout you tick runs from the current positions, is scored on crossings, overlaps, "
                        "stress, edge lengths and angles, and the best one is kept (undo goes back). Slow layouts "
                        "make this slow on big graphs."}
    if cmd == "bestClusters":
        return {"title": "Pick the best clustering", "ok": "Compare them", "groups": CLUSTER_FAMILIES,
                "default": DEFAULT_CLUSTERS,
                "note": "Each method you tick runs with several seeds; its communities are scored on modularity, "
                        "conductance, coverage, singletons and how stable they are across seeds, and the best is "
                        "kept in best_class. sbmClusters is slow; optimalClusters only works up to about 150 "
                        "nodes; spinglassClusters needs a connected graph."}
    if cmd == "bestBackbone":
        return {"title": "Pick the best backbone", "ok": "Compare them", "groups": [("Backbones", list(BACKBONES))],
                "default": default_backbones(session.graph),
                "note": "Each method keeps a fifth of the edges; they are scored on how much of the weight, the nodes, "
                        "the giant component, node strengths and communities the backbone keeps, and the best one's "
                        "edges are shown (showAll() brings the rest back). threshold only makes sense when edge "
                        "weights differ."}
    if cmd == "bestModel":
        return {"title": "Which model fits best", "ok": "Compare them", "groups": [("Models", list(MODELS))],
                "default": list(MODELS),
                "note": "Each model is fitted to the graph and draws a few graphs like it; they are compared with "
                        "this one on degrees, clustering, path lengths, assortativity, the giant component and "
                        "modularity."}
    if cmd == "bestLinks":
        return {"title": "Pick the best link predictor", "ok": "Compare them", "groups": [("Predictors", list(METHODS))],
                "default": list(METHODS),
                "note": "A tenth of the edges is hidden, three times over, and each predictor tries to find them "
                        "again; they are ranked on AUC and precision. The graph isn't changed."}
    if cmd == "bestAttack":
        return {"title": "Pick the most damaging attack", "ok": "Compare them", "groups": [("Attacks", ATTACKS)],
                "default": ATTACKS,
                "note": "Each attack removes nodes in its own order; they are ranked by how fast the largest piece "
                        "shrinks and how many nodes it takes. The graph isn't changed."}
    raise GuessError(f"no menu dialog for {cmd}")


DEFAULT_CLUSTERS = ["louvainClusters()", "leidenClusters()", "infomapClusters()", "walktrapClusters()",
                    "fastGreedyClusters()", "labelPropagationClusters()", "eigenvectorClusters()"]


# ---- links ---------------------------------------------------------------------------

LINK_MEASURES = {"auc": True, "precision": True}


# ---- models --------------------------------------------------------------------------

MODEL_MEASURES = {"degree": False, "clustering": False, "paths": False, "assortativity": False,
                  "giant": False, "modularity": False, "aic": False}
MODELS = ["random", "same degrees", "blocks", "degree blocks", "scale-free", "small-world"]
MAX_MODEL_NODES = 2000


def graph_stats(n, pairs, rng):
    """Statistics a model should reproduce."""
    from .algorithms import _nx
    nx = _nx()
    G = nx.Graph()
    G.add_nodes_from(range(n))
    G.add_edges_from(map(tuple, pairs.tolist()))
    deg = np.bincount(pairs.ravel(), minlength=n)
    srcs = rng.choice(n, min(n, 50), replace=False)
    total = count = 0
    for s in srcs:
        d = nx.single_source_shortest_path_length(G, int(s))
        total += sum(d.values())
        count += len(d) - 1
    try:
        with np.errstate(invalid="ignore", divide="ignore"):    # all degrees equal: undefined, counted as 0
            assort = nx.degree_assortativity_coefficient(G) if len(pairs) else 0.0
    except (ValueError, ZeroDivisionError):
        assort = 0.0
    giant = max((len(c) for c in nx.connected_components(G)), default=0)
    return {"deg": deg, "clustering": igr.average_clustering(G), "paths": total / count if count else 0.0,
            "assortativity": 0.0 if not math.isfinite(assort) else assort,
            "giant": giant / n if n else 0.0, "modularity": _louvain(n, pairs)[1]}


def _ks(a, b):
    v = np.union1d(a, b)
    fa = np.searchsorted(np.sort(a), v, side="right") / len(a)
    fb = np.searchsorted(np.sort(b), v, side="right") / len(b)
    return float(np.abs(fa - fb).max())


def gaps(obs, sims):
    """How far a model's samples are from the graph, per statistic (0 = matches)."""
    mean = lambda k: float(np.mean([s[k] for s in sims]))  # noqa: E731
    return {"degree": float(np.mean([_ks(obs["deg"], s["deg"]) for s in sims])),
            "clustering": abs(mean("clustering") - obs["clustering"]),
            "paths": abs(mean("paths") - obs["paths"]) / obs["paths"] if obs["paths"] else 0.0,
            "assortativity": abs(mean("assortativity") - obs["assortativity"]),
            "giant": abs(mean("giant") - obs["giant"]),
            "modularity": abs(mean("modularity") - obs["modularity"])}


def sample_p(P, rng):
    """Edges of a graph whose pairs i < j are joined independently with probability P[i, j]."""
    iu = np.triu_indices(len(P), 1)
    hit = rng.random(len(iu[0])) < P[iu]
    return np.column_stack([iu[0][hit], iu[1][hit]])


def loglik(P, A):
    iu = np.triu_indices(len(P), 1)
    p, a = np.clip(P[iu], 1e-12, 1 - 1e-12), A[iu]
    return float((a * np.log(p) + (1 - a) * np.log1p(-p)).sum())


def fit_models(n, pairs, which):
    """{model: (sampler(rng) -> pairs, parameters, P or None, console code or None)}."""
    from .algorithms import _nx
    nx = _nx()
    m = len(pairs)
    deg = np.bincount(pairs.ravel(), minlength=n).astype(float)
    out = {}
    lab = None
    for name in which:
        if name == "random":
            p = m / (n * (n - 1) / 2)
            P = np.full((n, n), p)
            out[name] = (lambda rng, P=P: sample_p(P, rng), 1, P, f"makeSimpleRandom({n}, {m})")
        elif name == "same degrees":
            P = np.minimum(1.0, np.outer(deg, deg) / (2 * m))
            out[name] = (lambda rng, P=P: sample_p(P, rng), n, P,
                         f"makeExpectedDegree({[int(d) for d in deg]})")
        elif name in ("blocks", "degree blocks"):
            if lab is None:
                lab = _louvain(n, pairs)[0]
            B = lab.max() + 1
            E = np.zeros((B, B))
            np.add.at(E, (lab[pairs[:, 0]], lab[pairs[:, 1]]), 1)
            E = E + E.T                                   # diagonal: twice the edges inside
            size = np.bincount(lab, minlength=B).astype(float)
            k = B * (B + 1) // 2
            if name == "blocks":
                pairs_rs = np.outer(size, size)
                pairs_rs[np.diag_indices(B)] = size * (size - 1)        # E's diagonal counts twice too
                M = np.where(pairs_rs > 0, E / np.where(pairs_rs > 0, pairs_rs, 1), 0.0)
                P = M[lab][:, lab]
                code = f"makeBlockModel({[int(s) for s in size]}, {np.round(M, 5).tolist()})"
            else:
                kk = np.outer(*(2 * [np.bincount(lab, deg, B)]))
                M = np.where(kk > 0, E / np.where(kk > 0, kk, 1), 0.0)
                P = np.minimum(1.0, np.outer(deg, deg) * M[lab][:, lab])
                k += n - B                                # each node's share of its block's degree
                code = None
            out[name] = (lambda rng, P=P: sample_p(P, rng), k, P, code)
        elif name == "scale-free":
            per = max(1, min(n - 1, round(m / n)))

            def ba(rng, per=per):
                G = nx.barabasi_albert_graph(n, per, seed=int(rng.integers(1 << 30)))
                return np.array(list(G.edges()), np.intp).reshape(-1, 2)
            out[name] = (ba, 1, None, f"makeBarabasiAlbertRandom({per}, {per}, {n - per})")
        elif name == "small-world":
            k = max(2, min(n - 1 - (n - 1) % 2, 2 * round(m / n)))
            target = igr.average_clustering(nx.Graph(list(map(tuple, pairs.tolist()))))
            best = min((0.0, 0.01, 0.03, 0.1, 0.3, 1.0), key=lambda p: abs(
                igr.average_clustering(nx.watts_strogatz_graph(n, k, p, seed=0)) - target))

            def ws(rng, k=k, p=best):
                G = nx.watts_strogatz_graph(n, k, p, seed=int(rng.integers(1 << 30)))
                return np.array(list(G.edges()), np.intp).reshape(-1, 2)
            out[name] = (ws, 2, None, f"makeWattsStrogatz({n}, {k}, {best})")
        else:
            raise GuessError(f"bestModel: no model {name!r} (models: {', '.join(repr(x) for x in MODELS)})")
    return out


# ---- backbones -----------------------------------------------------------------------

BACKBONE_MEASURES = {"edges": False, "weight": True, "nodes": True, "giant": True,
                     "strength": True, "communities": True}
BACKBONES = ["disparity", "noise", "marginal", "threshold", "strongest", "quadrilateral", "spanning", "pathfinder"]
PVALUE_BACKBONES = ("disparity", "marginal")


def binomial_upper(k, n, p):
    """P(X >= k) for X ~ Binomial(n, p), elementwise: the regularized incomplete
    beta I_p(k, n - k + 1), by its continued fraction (DLMF 8.17.22) with
    Lentz's method, run on every element at once."""
    k, n, p = (np.asarray(v, float) for v in np.broadcast_arrays(k, n, p))
    out = np.where(k <= 0, 1.0, 0.0)
    ok = (k > 0) & (k <= n) & (p > 0)
    out[ok & (p >= 1)] = 1.0
    ok &= p < 1
    a, b, x = k[ok], n[ok] - k[ok] + 1, p[ok]
    flip = x >= (a + 1) / (a + b + 2)            # the fraction converges fast only below the mean
    a, b, x = np.where(flip, b, a), np.where(flip, a, b), np.where(flip, 1 - x, x)
    lg = np.vectorize(math.lgamma, otypes=[float])
    front = np.exp(lg(a + b) - lg(a) - lg(b) + a * np.log(x) + b * np.log1p(-x)) / a
    tiny = 1e-300
    c = np.ones_like(x)
    d = 1 - (a + b) * x / (a + 1)
    d = 1 / np.where(np.abs(d) < tiny, tiny, d)
    h = d.copy()
    live = np.ones(len(x), bool)
    for m in range(1, 100000):
        i = np.flatnonzero(live)
        if not len(i):
            break
        ai, bi, xi = a[i], b[i], x[i]
        for num in (m * (bi - m) * xi / ((ai + 2 * m - 1) * (ai + 2 * m)),
                    -(ai + m) * (ai + bi + m) * xi / ((ai + 2 * m) * (ai + 2 * m + 1))):
            di = 1 + num * d[i]
            di = 1 / np.where(np.abs(di) < tiny, tiny, di)
            ci = 1 + num / c[i]
            ci = np.where(np.abs(ci) < tiny, tiny, ci)
            d[i], c[i] = di, ci
            h[i] *= di * ci
        live[i] = np.abs(d[i] * c[i] - 1) > 1e-12
    val = np.clip(front * h, 0, 1)
    out[ok] = np.where(flip, 1 - val, val)
    return out


def backbone_pvalues(method, n, pairs, w):
    """Each pair's p-value under the method's null model (small: the edge stands out)."""
    a, b = pairs[:, 0], pairs[:, 1]
    s = np.bincount(a, w, n) + np.bincount(b, w, n)
    if method == "disparity":                  # Serrano et al. 2009: the p-value at the edge's stronger end
        k = np.bincount(pairs.ravel(), minlength=n)

        def alpha(x):
            p = w / np.maximum(s[x], 1e-300)
            return np.where(k[x] > 1, (1 - p) ** (k[x] - 1), 1.0)
        return np.minimum(alpha(a), alpha(b))
    # Dianati 2016: weights are counts of T = sum w independent draws, each landing on the pair
    # with probability s_i s_j / 2T^2; the p-value is the chance of w or more
    wi = np.rint(w)
    T = wi.sum()
    return binomial_upper(wi, T, np.minimum(s[a] * s[b] / (2 * T * T), 1.0))


def backbone_mask(method, n, pairs, w, keep, alpha=None):
    """Which of the pairs a backbone keeps. Ranked methods keep the top `keep` share;
    with alpha, disparity and marginal keep the edges significant at that level."""
    from .stresslayouts import backbone as quad, union_of_max_spanning_trees
    m = len(pairs)
    a, b = pairs[:, 0], pairs[:, 1]
    s = np.bincount(a, w, n) + np.bincount(b, w, n)
    k = np.bincount(pairs.ravel(), minlength=n)
    if method == "quadrilateral":
        return quad(n, pairs, keep)
    if method == "pathfinder":                 # PFNET(r=inf, q=n-1): the union of maximum spanning trees
        return union_of_max_spanning_trees(n, pairs, w)
    if method == "spanning":
        order = np.lexsort((np.arange(m), -w))
        parent = list(range(n))

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        mask = np.zeros(m, bool)
        for e in order:
            ra, rb = find(a[e]), find(b[e])
            if ra != rb:
                parent[rb] = ra
                mask[e] = True
        return mask
    if method == "threshold":
        score = w.copy()
    elif method in PVALUE_BACKBONES:
        pv = backbone_pvalues(method, n, pairs, w)
        if alpha is not None:                  # Serrano keeps p < alpha, Dianati p <= alpha
            return pv < alpha if method == "disparity" else pv <= alpha
        score = -pv
    elif method == "noise":                    # after Coscia & Neffke 2017: (w - expected) / sd, binomial null
        T = s.sum() / 2
        p = s[a] * s[b] / (4 * T * T)
        score = (w - T * p) / np.sqrt(np.maximum(T * p * (1 - p), 1e-12))
    elif method == "strongest":                # its best rank among either end's edges (as keepStrongest)
        best = np.full(m, m, float)
        for side in (a, b):
            order = np.lexsort((-w, side))
            pos = np.empty(m, float)
            starts = np.searchsorted(side[order], side[order])
            pos[order] = np.arange(m) - starts
            best = np.minimum(best, pos)
        score = -best + w / (w.max() + 1) * 0.5   # ties by weight
    else:
        raise GuessError(f"bestBackbone: no method {method!r} (methods: {', '.join(BACKBONES)})")
    count = max(1, min(m, math.ceil(keep * m)))
    mask = np.zeros(m, bool)
    mask[np.lexsort((np.arange(m), -score))[:count]] = True
    return mask


# ---- commands ------------------------------------------------------------------------

def state_gallery_names(gr, states=None):
    """The states a gallery shows: those named that still exist, else every saved one."""
    saved = [str(k) for k in gr.states if not str(k).startswith("slide:")]
    if states is None:
        return saved
    want = [str(states)] if isinstance(states, (str, int, float)) else [str(x) for x in states]
    return [x for x in want if x in saved]


def _captions(names, captions):
    caps = captions or {}
    if isinstance(caps, (list, tuple)):
        caps = dict(zip(names, caps))
    return {str(k): v for k, v in caps.items()}


def state_gallery_tiles(gr, states=None, captions=None, changes=True):
    """stateGallery's tiles: a frame per state, each knowing its state (for Load, Rename and
    Delete in the gallery). Kept on the states: a state never changes once saved."""
    from .clusterview import state_tile
    names = state_gallery_names(gr, states)
    caps = _captions(names, captions)
    keys = {str(k): k for k in gr.states}
    snaps = [gr.states[keys[x]] for x in names]
    tiles = []
    for i, (x, sn) in enumerate(zip(names, snaps)):
        prev = snaps[i - 1] if changes and i else None
        memo = sn.__dict__.setdefault("_gallery", {})
        k = (x, str(caps.get(x, "")), id(prev))
        if k not in memo:
            memo.clear()
            memo[k] = dict(state_tile(sn, keys[x], str(caps.get(x, "")), prev, edge_colors=True), state=x)
        tiles.append(memo[k])
    return tiles


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def g():
        return session.graph

    @cmd
    def paramGrid(command, **params):
        """List the calls for every combination of parameter values, as console
        code: paramGrid(bigAngleLayout, cosine=[0, 1, 3], sine=[0, 1]) gives
        ["bigAngleLayout(cosine=0, sine=0)", "bigAngleLayout(cosine=0, sine=1)",
        ...], ready for bestLayout, bestClusters or a for loop. Each keyword
        is a parameter: a list of values to try, or a single value kept fixed
        (iterations=500). Join grids with +. The best* tables get a column
        for each parameter that varies.

        Arguments:
            command  the command to call, or code with arguments already:
                     paramGrid("forceAtlas2Layout(linLog=true)", scaling=[1, 2, 5])

        Example: bestLayout(paramGrid(bigAngleLayout, cosine=[0, 1, 3], sine=[0, 1, 3]))"""
        return globals()["paramGrid"](command, **params)

    @cmd
    def stateGallery(states=None, captions=None, title="Saved states", side="bottom", columns=None, images=False,
                     pictures=False, changes=True):
        """Show the saved states as a film strip: a small drawing of each, as
        saved (positions, colors), in one long row under the graph. Pointing at
        a node in a frame picks out the same node in every frame and in the
        graph, so you can follow it through time; clicking a frame morphs to
        that state.

        Arguments:
            states    the names of the states to show (default: all saved
                      states, in the order saved)
            captions  a line under each frame: a list, or {state: text}
            title     the gallery's title
            side      "bottom" (one long row under the graph) or "right" (a
                      grid down the right)
            columns   frames per row in the grid (columns=1: one per row;
                      default: fitted to the space)
            images    true draws the frames as pictures (lighter for big
                      graphs, but nodes in them can't be pointed at)
            pictures  true opens the older gallery of full-size pictures
                      drawn by the display itself (what bestLayout(gallery=true)
                      shows)
            changes   true marks in each frame what is new since the frame
                      before (ringed in green) and leaves faint red ghosts
                      where nodes left; the caption counts them (+5 −2 nodes)"""
        import sys
        from .clusterview import emit_tiles
        gr = g()
        if states is not None:
            names = [str(states)] if isinstance(states, (str, int, float)) else [str(x) for x in states]
            missing = [x for x in names if x not in {str(k) for k in gr.states}]
            if missing:
                raise GuessError(f"stateGallery: no saved state {', '.join(repr(x) for x in missing)} (saveState(name) saves one)")
        if pictures:
            names = state_gallery_names(gr, states)
            if not names:
                raise GuessError("stateGallery: no saved states yet (saveState(name), or bestLayout())")
            caps = _captions(names, captions)
            session.emit({"type": "gallery", "title": str(title),
                          "items": [{"state": x, "caption": str(caps.get(x, ""))} for x in names]})
            return
        # the page redraws it as states are saved, renamed or deleted (session.panel_data("stateGallery"))
        session.state_gallery = dict(states=states, captions=captions, changes=changes)
        emit_tiles(session, "states", str(title), state_gallery_tiles(gr, **session.state_gallery),
                   columns=columns, images=images, side=side, shared=True)
        if sys.platform != "emscripten":
            print(f"{len(gr.states)} states: the gallery shows in the GUESS app")

    @cmd
    def bestClusters(methods=None, weights=None, apply=True, truth=None, seeds=3, each=None, name="best_class",
                     consensus=False, weight=None):
        """Run several community-detection methods and rank their partitions,
        returning a table best first (score 1 = best on every measure, 0 =
        worst). Each method keeps its own field (louvain_class, ...); click a
        method's name in the table to color by it.

        Arguments:
            methods    the methods to try, as commands:
                       ["louvainClusters(resolution=2)", "sbmClusters(count=4)"]
                       (default: louvainClusters, leidenClusters,
                       infomapClusters, walktrapClusters, fastGreedyClusters,
                       labelPropagationClusters and eigenvectorClusters)
            weights    how much each measure counts, as in bestLayout:
                       {"modularity": 2, "agreement": 0}, or a measure's name
                       to rank by that alone (default: balanced as below)
            apply      true copies the winner into the field name
            truth      a node field of known groups; scores the truth measure
                       (and only it, unless you give weights)
            seeds      runs per method for stability (1 skips it)
            each       stop a method after this many seconds (only methods
                       that report progress notice it; default: no limit)
            name       the node field the winner is copied into
            consensus  true also ranks a "consensus" row: the methods'
                       partitions combined as consensusClusters(fields=...)
                       does (each method counts once), stored in
                       consensus_class. Its stability comes from combining
                       each seed's reruns. It sits in the middle of the
                       methods, so it tends to win on agreement;
                       weights={"agreement": 0} drops that edge
            weight     an edge field of tie strengths, passed to the methods
                       that take weight= and used by the measures (default:
                       unweighted, every edge 1)

        Measures (undirected; weighted with weight=):
          modularity   edges inside clusters beyond chance (higher)
          conductance  share of each cluster's edges that leave it, mean over
                       nodes (lower)
          coverage     share of the edge weight inside clusters (higher; not
                       scored unless weighted: one big cluster covers everything)
          singletons   share of nodes alone in a cluster (lower)
          stability    how alike runs with other seeds are (NMI; higher);
                       a method without a seed= option counts as 1
          agreement    how alike it is to the other methods (mean NMI; higher)
          truth        NMI with known groups, with truth=field (higher)
        Modularity favors methods that maximize modularity, so the default
        balances it against conductance, singletons, stability and agreement."""
        cands = DEFAULT_CLUSTERS if methods is None else [methods] if isinstance(methods, str) else list(methods)
        if not cands:
            raise GuessError("bestClusters needs at least one method")
        gr = g()
        from . import igr
        wname = igr.weight_name(gr, weight, "bestClusters")
        nodes, pairs, w, _ = _undirected(gr, wname)
        if not len(pairs) or not w.sum():
            raise GuessError("bestClusters needs a graph with edges")
        n = len(nodes)
        truth_lab = None
        if truth is not None:
            f = gr.node_schema.get(str(getattr(truth, "name", truth)))
            if f is None:
                raise GuessError(f"bestClusters: truth= should be a node field, got {truth!r}")
            truth_lab = np.unique(np.array([str(f.get(v)) for v in nodes]), return_inverse=True)[1]
        if weights is None and truth is not None:
            weights = "truth"
        wts = weights_for("bestClusters", weights, CLUSTER_MEASURES, {"coverage"})
        seeds = max(1, int(seeds))
        rows, labs, again = [], {}, {}
        with quiet(session):
            for code in cands:
                label = label_of(code)
                try:
                    if wname and isinstance(code, str) and "weight=" not in code and "weight" in _command(session, code):
                        code = _with_arg(code, f"weight={wname!r}")
                    has_seed = "seed" in _command(session, code) and not (isinstance(code, str) and "seed=" in code)
                    reruns = []
                    for k in range(1, seeds if has_seed and isinstance(code, str) else 1):
                        reruns.append(labels_of(run(session, _with_arg(code, f"seed={k}"), each)[0], nodes))
                    res, took = run(session, code, each)              # last, so its field holds this run
                    lab = labels_of(res, nodes)
                    again[label] = reruns
                    row = {"method": label, "clusters": int(lab.max() + 1),
                           "largest": _r(np.bincount(lab).max() / n, 3),
                           **{k: _r(v) for k, v in partition_stats(n, pairs, w, lab).items()}}
                    if seeds > 1:
                        row["stability"] = _r(np.mean([compare_partitions(lab, x) for x in reruns]) if reruns else 1.0)
                    if truth_lab is not None:
                        row["truth"] = _r(compare_partitions(lab, truth_lab))
                    row["time"] = round(took, 2)
                    fname = _field_name(session, code)
                    if fname in gr.node_schema:
                        row["_run"] = {"method": f"colorize({fname})"}
                    labs[label] = lab
                    rows.append(row)
                except GuessError as e:
                    rows.append({"method": label, "error": str(e).split("\n")[0]})
                except Exception as e:  # noqa: BLE001 - one failing method shouldn't stop the search
                    rows.append({"method": label, "error": f"{type(e).__name__}: {str(e).splitlines()[0] if str(e) else ''}"})
        found = dict(labs)        # the methods' own partitions; agreement is measured against these
        if consensus and len(found) > 1:
            rows.append(_consensus_row(found, again, seeds, truth_lab, n, pairs, w, gr, nodes, labs))
        for r in rows:
            if r["method"] in labs and len(found) > 1:
                r["agreement"] = _r(np.mean([compare_partitions(labs[r["method"]], v)
                                             for k, v in found.items() if k != r["method"]]))
        rank(rows, wts, CLUSTER_MEASURES)
        best = max((r for r in rows if "score" in r), key=lambda r: r["score"], default=None)
        if best is None:
            raise GuessError("bestClusters: every method failed:\n" + "\n".join(f"  {r['method']}: {r['error']}" for r in rows))
        if apply:
            from .model import INT
            f = gr.addNodeField(str(getattr(name, "name", name)), INT, -1)
            f.categorical = True
            for v, c in zip(nodes, labs[best["method"]]):
                f.set(v, int(c))
            print(f"best: {best['method']} ({best['clusters']} clusters) -> {f.name}; {f.name} >> color shows it")
        if any("_run" in r for r in rows):
            print("click a method's name to color by its clusters")
        out = table(session, rows, "method")
        if apply:
            out.stands_for = f          # bestClusters() >> color: the winner's field
        return out

    def _consensus_row(methods, again, seeds, truth_lab, n, pairs, w, gr, nodes, labs):
        from .clustercompare import consensus_of
        from .model import INT
        t0 = time.time()
        try:
            lab = consensus_of(list(methods.values()))[0]
            row = {"method": "consensus", "clusters": int(lab.max() + 1),
                   "largest": _r(np.bincount(lab).max() / n, 3),
                   **{k: _r(v) for k, v in partition_stats(n, pairs, w, lab).items()}}
            if seeds > 1:      # combine the k-th rerun of every method (methods without a seed repeat their one run)
                alt = [consensus_of([again[m][k] if len(again[m]) > k else v for m, v in methods.items()])[0]
                       for k in range(seeds - 1)]
                row["stability"] = _r(np.mean([compare_partitions(lab, x) for x in alt]))
            if truth_lab is not None:
                row["truth"] = _r(compare_partitions(lab, truth_lab))
            row["time"] = round(time.time() - t0, 2)
        except GuessError as e:
            return {"method": "consensus", "error": str(e).split("\n")[0]}
        f = gr.addNodeField("consensus_class", INT, -1)
        f.categorical = True
        for v, c in zip(nodes, lab):
            f.set(v, int(c))
        row["_run"] = {"method": "colorize(consensus_class)"}
        labs["consensus"] = lab
        return row

    @cmd
    def bestLinks(methods=None, hide=0.1, folds=3, weights=None, count=20, add=False, seed=0):
        """Compare link-prediction methods: for each of several rounds it hides
        a share of the edges, scores the unlinked pairs from what's left with
        every method, and measures how well the hidden edges come out on top,
        as evaluateLinks does. Returns a table, best first; it then lists the
        winner's top predictions (predictLinks). Click a method's name to list
        its predictions. The graph isn't changed unless add=true.

        Arguments:
            methods  a list of predictLinks methods (default: "adamic_adar",
                     "jaccard", "common", "resource"; "pa" also works)
            hide     the share of edges hidden in each round (0 to 1)
            folds    how many rounds to run
            weights  how much each measure counts, as in bestLayout, or a
                     measure's name to rank by that alone
            count    how many of the winner's predictions to list
            add      true adds the winner's listed predictions as edges
            seed     random seed for which edges are hidden (round i uses
                     seed + i)

        Measures:
          auc        how often a hidden edge outscores a pair that was never
                     linked (0.5 is chance; higher)
          precision  of the top-scored pairs, as many as were hidden, the
                     share that are hidden edges (higher)
        Both are means over the folds (aucSpread and precisionSpread give
        their standard deviation)."""
        from .measures import METHODS, holdout
        ms = list(METHODS) if methods is None else [methods] if isinstance(methods, str) else list(methods)
        ms = [str(m).lower() for m in ms]
        bad = [m for m in ms if m not in METHODS + ("pa",)]
        if bad or not ms:
            raise GuessError(f"bestLinks: methods are {', '.join(repr(m) for m in METHODS + ('pa',))}")
        wts = weights_for("bestLinks", weights, LINK_MEASURES)
        folds = max(1, int(folds))
        per = {m: {"auc": [], "precision": [], "time": 0.0} for m in ms}
        for f in range(folds):
            res = holdout(g(), ms, hide, int(seed) + f)[0]
            for m, r in res.items():
                per[m]["auc"].append(r["auc"])
                per[m]["precision"].append(r["precision"])
                per[m]["time"] += r["time"]
        rows = []
        for m, v in per.items():
            aucs = [x for x in v["auc"] if x is not None]
            rows.append({"method": m, "auc": _r(np.mean(aucs)) if aucs else None,
                         "precision": _r(np.mean(v["precision"])),
                         **({"aucSpread": _r(np.std(aucs)), "precisionSpread": _r(np.std(v["precision"]))} if folds > 1 else {}),
                         "time": round(v["time"] / folds, 3),
                         "_run": {"method": f"predictLinks({count}, method={m!r})"}})
        rank(rows, wts, LINK_MEASURES)
        out = table(session, rows, "method")
        best = max(rows, key=lambda r: r["score"])
        print(f"best: {best['method']} (AUC {best['auc']}, precision {best['precision']}); its top {int(count)}:")
        session.ns["predictLinks"](int(count), method=best["method"], add=bool(add))
        return out

    @cmd
    def bestModel(models=None, samples=5, weights=None, seed=0, each=None):
        """Fit several random-graph models to the graph, draw sample graphs
        from each and rank the models by how well their graphs match this one
        (direction ignored; up to 2000 nodes). Returns a table, best first;
        click a model's name to draw one of its graphs in a new tab (the
        degree-corrected model has no generator).

        Arguments:
            models   the models to try: names from the list below, and/or
                     generator calls (see below) (default: all built-in models)
            samples  graphs drawn from each model (or runs of each call)
            weights  how much each measure counts, as in bestLayout, or a
                     measure's name to rank by that alone
            seed     random seed for the sampled graphs
            each     stop one generator call after this many seconds
                     (default: no limit)

        Models:
          random         every pair joined with the same probability (Erdos-Renyi)
          same degrees   expected degrees as in the graph (Chung-Lu)
          blocks         stochastic block model, blocks from Louvain
          degree blocks  degree-corrected block model (Karrer & Newman 2011)
          scale-free     preferential attachment (Barabasi-Albert)
          small-world    a rewired ring (Watts-Strogatz), rewiring chosen to
                         match the clustering
        Measures, each a gap between the models' graphs and this one (0 =
        matches; lower is better):
          degree         degree distributions (Kolmogorov-Smirnov distance)
          clustering     mean clustering coefficient
          paths          mean shortest-path length (relative)
          assortativity  degree assortativity
          giant          share of nodes in the largest component
          modularity     the best (Louvain) modularity
          aic            Akaike information criterion, for the models with a
                         likelihood (not scored unless weighted; then the
                         models without one rank last on it)
        The block models' blocks are found, not counted as parameters, which
        flatters their aic.
        models can also hold generator calls, to fit a model's parameters
        by trying them: bestModel(paramGrid(makeWattsStrogatz, n=34, k=[2, 4, 6],
        p=[0.01, 0.1, 0.3])) runs each call `samples` times (with seed=0,
        1, ... when it takes a seed, and without a layout) on a scratch graph,
        so yours isn't touched, and ranks them with the built-in models
        you list; the table has a column per parameter that varies. This is a
        search by simulation, not a likelihood fit."""
        which = MODELS if models is None else [models] if isinstance(models, str) else list(models)
        built_in = [x for x in which if x in MODELS]
        calls = [x for x in which if x not in MODELS]
        bad = [x for x in calls if isinstance(x, str) and "(" not in x and not callable(session.ns.get(x))]
        if bad:
            raise GuessError(f"bestModel: no model {bad[0]!r} (models: {', '.join(repr(x) for x in MODELS)}, "
                             "or generator calls such as 'makeWattsStrogatz(34, 4, 0.1)')")
        wts = weights_for("bestModel", weights, MODEL_MEASURES, {"aic"})
        nodes, pairs, _w, _ = _undirected(g(), None)
        n = len(nodes)
        if n < 4 or not len(pairs):
            raise GuessError("bestModel needs a graph with at least 4 nodes and some edges")
        if built_in and n > MAX_MODEL_NODES:
            raise GuessError(f"bestModel's built-in models handle up to {MAX_MODEL_NODES} nodes (this graph has {n}); "
                             "generator calls work on bigger graphs")
        from .model import check_time
        rng = np.random.default_rng(seed)
        obs = graph_stats(n, pairs, rng)
        rows = []
        for call in calls:
            label = label_of(call)
            t0 = time.perf_counter()
            sims = []
            try:
                for k in range(max(1, int(samples))):
                    check_time()
                    code = sample_code(session, call, int(seed) + k) if isinstance(call, str) else call
                    with quiet(session), scratch(session) as gr:
                        run(session, code, each)
                        ns_, ps_, _w2, _ = _undirected(gr, None)
                    if len(ns_) < 2:
                        raise GuessError("made fewer than 2 nodes")
                    sims.append(graph_stats(len(ns_), ps_, rng))
            except (GuessError, TypeError, ValueError, NameError) as e:
                rows.append({"model": label, "error": str(e).split("\n")[0]})
                continue
            rows.append({"model": label, **{m: _r(v) for m, v in gaps(obs, sims).items()}, "aic": None,
                         "nodes": int(np.mean([len(s["deg"]) for s in sims])),
                         "time": round(time.perf_counter() - t0, 2),
                         **({"_run": {"model": f"newGraph({label!r})\n{label}"}} if isinstance(call, str) else {})})
        A = np.zeros((n, n)) if built_in else None
        if A is not None:
            A[pairs[:, 0], pairs[:, 1]] = 1
        for name, (sampler, k, P, code) in fit_models(n, pairs, built_in).items():
            t0 = time.perf_counter()
            sims = []
            for _ in range(max(1, int(samples))):
                check_time()
                sims.append(graph_stats(n, sampler(rng), rng))
            row = {"model": name, **{m: _r(v) for m, v in gaps(obs, sims).items()},
                   "aic": None if P is None else round(float(2 * k - 2 * loglik(P, A)), 1),
                   "parameters": int(k), "time": round(time.perf_counter() - t0, 2)}
            if code is not None:
                row["_run"] = {"model": f"newGraph({name + ' model'!r})\n{code}"}
            rows.append(row)
        rank(rows, wts, MODEL_MEASURES)
        print("click a model's name to draw one of its graphs in a new tab")
        return table(session, rows, "model")

    @cmd
    def bestBackbone(methods=None, keep=0.2, weight="weight", weights=None, apply=True, name="backbone", alpha=None):
        """Extract several backbones (the edges that matter most) and rank them
        by what they preserve. Direction is ignored and parallel edges are
        added up. Each backbone is kept as the edge field backbone_<method>
        (click a method's name to show only it).

        Arguments:
            methods  the methods to try, from the list below (default: all
                     that suit the graph)
            keep     the share of edges the ranked methods keep (0 to 1), so
                     they're compared at the same size
            weight   the edge field holding the weights
            weights  how much each measure counts, as in bestLayout, or a
                     measure's name to rank by that alone
            apply    true copies the winner into the edge field name and shows
                     only its edges (showAll() brings the rest back)
            name     the edge field the winner is copied into
            alpha    a significance level: disparity and marginal then keep
                     every edge whose p-value is below it (marginal: at most
                     it) instead of a share, and store the p-values in the
                     edge fields pvalue_disparity and pvalue_marginal

        Methods:
          disparity      edges carrying an unusual share of a node's strength
                         (Serrano et al. 2009): p = (1 - w/s)^(k - 1) at the
                         end where it is smallest
          noise          weight beyond what the ends' strengths predict, in
                         standard deviations (after Coscia & Neffke 2017)
          marginal       the marginal likelihood filter (Dianati 2016), for
                         weights that count something: p = the chance of w or
                         more of the T = total weight draws landing on the
                         pair, each with probability s_i s_j / 2T^2 (weights
                         rounded to whole numbers; tried only when named)
          threshold      the heaviest edges
          strongest      each edge's best rank among either end's edges
                         (as keepStrongest)
          quadrilateral  edges embedded in many 4-cycles (Nocaj et al. 2015;
                         ignores weights; as backboneLayout)
          spanning       a maximum spanning tree (its own size)
          pathfinder     PFNET(r=inf), the union of maximum spanning trees
                         (its own size, as pathfinder)
        Measures (higher is better):
          edges        share of edges kept (lower: a backbone should be small)
          weight       share of the total weight kept
          nodes        share of linked nodes still linked
          giant        share of nodes in the largest component
          strength     how well node strengths keep their order (Spearman)
          communities  how alike Louvain communities are before and after (NMI)
        When the edges' weights are all the same, threshold is left out and
        weight isn't scored."""
        from .model import BOOL as BOOLEAN
        gr = g()
        wname = None if weight is None else str(getattr(weight, "name", weight))
        weighted = weights_differ(gr, wname)
        which = (default_backbones(gr, wname) if methods is None
                 else [methods] if isinstance(methods, str) else list(methods))
        keep = float(keep)
        if not 0 < keep <= 1:
            raise GuessError("bestBackbone: keep= is a share of the edges, between 0 and 1")
        if alpha is not None and not 0 <= float(alpha) <= 1:
            raise GuessError("bestBackbone: alpha= is a significance level, between 0 and 1")
        wts = weights_for("bestBackbone", weights, BACKBONE_MEASURES, set() if weighted else {"weight"})
        nodes, pairs, w, members = _undirected(gr, wname if weighted else None)
        n, m = len(nodes), len(pairs)
        if m < 3:
            raise GuessError("bestBackbone needs a graph with a few edges")
        s0 = np.bincount(pairs[:, 0], w, n) + np.bincount(pairs[:, 1], w, n)
        linked = s0 > 0
        comm0 = _louvain(n, pairs, w)[0]
        rows, masks = [], {}
        from .model import check_time
        for meth in which:
            check_time()
            t0 = time.perf_counter()
            try:
                mask = backbone_mask(str(meth), n, pairs, w, keep, None if alpha is None else float(alpha))
            except GuessError as e:
                rows.append({"method": str(meth), "error": str(e)})
                continue
            if alpha is not None and str(meth) in PVALUE_BACKBONES:
                pf = gr.addEdgeField(f"pvalue_{meth}", DOUBLE, None)
                for pv, es in zip(backbone_pvalues(str(meth), n, pairs, w).tolist(), members):
                    for e in es:
                        pf.set(e, pv)
            P, W = pairs[mask], w[mask]
            s = np.bincount(P[:, 0], W, n) + np.bincount(P[:, 1], W, n)
            deg = np.bincount(P.ravel(), minlength=n)
            parent = np.arange(n)

            def find(x):
                while parent[x] != x:
                    parent[x] = parent[parent[x]]
                    x = parent[x]
                return x
            for a, b in P:
                ra, rb = find(a), find(b)
                if ra != rb:
                    parent[rb] = ra
            roots = np.array([find(i) for i in range(n)])
            comm = _louvain(n, P, W)[0]
            f = gr.addEdgeField(f"{name}_{meth}", BOOLEAN, False)
            for keepit, es in zip(mask, members):
                for e in es:
                    f.set(e, bool(keepit))
            masks[str(meth)] = mask
            rows.append({"method": str(meth), "edges": _r(mask.mean(), 3), "weight": _r(W.sum() / w.sum(), 3),
                         "nodes": _r((deg[linked] > 0).mean(), 3),
                         "giant": _r(np.bincount(roots[linked]).max() / linked.sum(), 3),
                         "strength": _r(_spearman(s0[linked], s[linked]), 3),
                         "communities": _r(compare_partitions(comm0[linked], comm[linked]), 3),
                         "time": round(time.perf_counter() - t0, 3),
                         "_run": {"method": f"showOnly({f.name} == true)"}})
        rank(rows, wts, BACKBONE_MEASURES)
        best = max((r for r in rows if "score" in r), key=lambda r: r["score"], default=None)
        if apply and best is not None:
            f = gr.addEdgeField(str(getattr(name, "name", name)), BOOLEAN, False)
            for keepit, es in zip(masks[best["method"]], members):
                for e in es:
                    f.set(e, bool(keepit))
            with contextlib.redirect_stdout(io.StringIO()):
                session.ns["showOnly"]([e for keepit, es in zip(masks[best["method"]], members) if keepit for e in es])
            print(f"best: {best['method']} ({int(masks[best['method']].sum())} of {m} links) -> {f.name}; "
                  "showAll() brings the rest back")
        print("click a method's name to show only its backbone")
        return table(session, rows, "method")


__all__ = ["install", "rank", "weights_for", "quiet", "run", "table"]
