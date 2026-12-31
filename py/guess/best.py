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
    """What bestBackbone() tries: every backbone but those tried only when named (marginal, ecm and polya
    are for counts, ultrametric repeats pathfinder, the others are slow on big graphs); threshold and lans
    only when the weights differ, local_degree and lspar only when they don't."""
    weighted = weights_differ(gr, wname)
    return [x for x in BACKBONES if x not in NAMED_ONLY_BACKBONES
            and x not in (UNWEIGHTED_BACKBONES if weighted else WEIGHTED_BACKBONES)]


def menu_choices(session, cmd):
    """The dialog of a "Choose the best …" menu item for cmd: its title, note, the candidates in groups, and
    the command's own defaults (ticked; choosing exactly those runs cmd() plainly)."""
    from .attacks import ATTACKS
    from .layoutquality import LAYOUT_FAMILIES, default_layouts
    from .measures import METHODS
    if cmd == "bestLayout":
        return {"title": "Pick the best layout", "ok": "Try them", "groups": LAYOUT_FAMILIES,
                "default": default_layouts(session.graph),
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
                        "edges are highlighted over the faded graph (showAll() ends that). threshold and lans only make sense "
                        "when edge weights differ."}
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
    from . import bestmore
    c = bestmore.menu_choices(session, cmd)
    if c is None:
        from . import bestviews
        c = bestviews.menu_choices(session, cmd)
    if c is None:
        raise GuessError(f"no menu dialog for {cmd}")
    return c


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
                     "strength": True, "communities": True, "reachability": True, "components": True,
                     "entropy": True, "weight_ks": True, "degree_ks": True, "transitivity": True}
BACKBONES = ["disparity", "noise", "marginal", "lans", "ecm", "polya", "threshold", "strongest", "quadrilateral",
             "local_degree", "lspar", "spanning", "pathfinder", "metric", "ultrametric", "doubly_stochastic", "pmfg"]
PVALUE_BACKBONES = ("disparity", "marginal", "noise", "lans", "ecm", "polya")
NAMED_ONLY_BACKBONES = ("marginal", "ecm", "polya", "metric", "ultrametric", "doubly_stochastic", "pmfg")
WEIGHTED_BACKBONES = ("threshold", "lans")          # tried by default only when the weights differ
UNWEIGHTED_BACKBONES = ("local_degree", "lspar")    # tried by default only when they don't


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


def noise_z(n, pairs, w):
    """The noise-corrected backbone (Coscia & Neffke 2017): each edge's lift over what its ends' strengths
    predict, mapped to (-1, 1), in standard deviations of its Bayesian (beta-binomial) posterior. Each
    undirected edge counts both ways: N_ij = w, N_i. = s_i, N.j = s_j, N.. = the sum of all strengths."""
    a, b = pairs[:, 0], pairs[:, 1]
    s = np.bincount(a, w, n) + np.bincount(b, w, n)
    N, ni, nj = s.sum(), s[a], s[b]
    kappa = N / (ni * nj)
    lift = (kappa * w - 1) / (kappa * w + 1)
    mean = ni * nj / (N * N)
    var = ni * nj * (N - ni) * (N - nj) / (N ** 4 * (N - 1))
    var = np.maximum(var, 1e-300)
    a0 = mean ** 2 / var * (1 - mean) - mean
    b0 = mean / var * (1 - mean ** 2) - (1 - mean)
    p = (a0 + w) / (a0 + w + N - w + b0)
    var_n = p * (1 - p) * N
    d = 1 / (ni * nj) - N * (ni + nj) / (ni * nj) ** 2
    sd = np.sqrt(var_n * (2 * (kappa + w * d) / (kappa * w + 1) ** 2) ** 2)
    return lift / np.maximum(sd, 1e-300)


def doubly_stochastic(n, pairs, w, tol=1e-9, rounds=10000):
    """Sinkhorn-Knopp on the symmetric weight matrix: r_i w_ij c_j, with every row and column summing to 1
    (Slater 2009). Fails when no such scaling exists, as for a star."""
    a, b = pairs[:, 0], pairs[:, 1]
    on = (np.bincount(a, w, n) + np.bincount(b, w, n)) > 0

    def times(v):                              # the weight matrix times v
        return np.bincount(a, w * v[b], n) + np.bincount(b, w * v[a], n)
    r = c = on.astype(float)
    with np.errstate(all="ignore"):            # no scaling: r and c run off to 0 and infinity
        for _ in range(rounds):
            r = np.where(on, 1 / np.where(on, times(c), 1), 0)
            c = np.where(on, 1 / np.where(on, times(r), 1), 0)
            err = np.abs(r * times(c) - 1)[on].max()
            if not np.isfinite(err):
                break
            if err < tol:
                return w * np.sqrt(r[a] * c[b] * r[b] * c[a])   # the symmetric scaling x_i w x_j, x = sqrt(rc)
    raise GuessError("doubly_stochastic: the weights can't be scaled so every node's sum is 1 "
                     "(this happens with stars and other lopsided graphs)")


def lans_pvalues(n, pairs, w):
    """LANS (Foti, Hughes & Rockmore 2011): at each end, the share of that node's edges strictly heavier;
    the smaller end wins, and a leaf's only edge counts 0 there (as netbone)."""
    m = len(pairs)
    ends = np.concatenate([pairs[:, 0], pairs[:, 1]]).astype(np.int64)
    rank_w = np.unique(w, return_inverse=True)[1].astype(np.int64)
    R = int(rank_w.max()) + 1 if m else 1
    key = ends * R + np.concatenate([rank_w, rank_w])
    K = np.sort(key)
    at_most = np.searchsorted(K, key, "right") - np.searchsorted(K, ends * R, "left")
    k = np.bincount(ends, minlength=n)[ends]
    p = np.where(k > 1, 1 - at_most / np.maximum(k, 1), 0.0)
    return np.minimum(p[:m], p[m:])


def ecm_pvalues(n, pairs, w, tol=1e-8, rounds=200):
    """The enhanced configuration model filter (Gemmetto, Cardillo & Garlaschelli 2017): the maximum-entropy
    model keeping every node's degree and strength on average, fitted by Newton's method with a line search
    (after netbone, MIT); an edge's p-value is the model's chance of a weight at least as large."""
    wi = np.maximum(np.rint(w), 1)
    used = np.unique(pairs)
    if len(used) > 1500:
        raise GuessError("ecm fits a dense model: up to 1500 linked nodes")
    pos = np.full(n, -1)
    pos[used] = np.arange(len(used))
    a, b = pos[pairs[:, 0]], pos[pairs[:, 1]]
    c = len(used)
    deg = np.bincount(a, minlength=c) + np.bincount(b, minlength=c).astype(float)
    st = np.bincount(a, wi, c) + np.bincount(b, wi, c)
    off = ~np.eye(c, dtype=bool)

    def logit(pa, pb):                         # log(p / (1 - p)), p = x_i x_j y_i y_j / (1 - y_i y_j + x_i x_j y_i y_j)
        return -pa - pb - np.log(-np.expm1(-pb))

    def evaluate(al, be):
        pa = al[:, None] + al[None, :]
        pb = np.where(off, be[:, None] + be[None, :], 1.0)
        lg = logit(pa, pb)
        sp = np.logaddexp(0.0, lg)
        p = np.where(off, np.exp(lg - sp), 0.0)
        q, oq = np.exp(-pb), -np.expm1(-pb)
        mean = p / oq
        value = float(al @ deg + be @ st + np.where(off, sp, 0.0).sum() / 2)
        grad = np.concatenate([deg - p.sum(1), st - mean.sum(1)])
        return value, grad, (p * (1 - p), mean * (1 - p), p * (1 + q) / oq ** 2 - mean ** 2)

    def feasible(be):
        return len(be) < 2 or np.partition(be, 1)[:2].sum() > 0

    al = -np.log(deg / math.sqrt(deg.sum()))
    be = -np.log(np.sqrt(np.clip(1 - deg / st, 0.1, 0.9)))
    scale = 1 + np.concatenate([deg, st])
    from .model import check_time
    value, grad, terms = evaluate(al, be)
    for _ in range(rounds):
        if np.max(np.abs(grad) / scale) <= tol:
            break
        check_time()
        H = np.block([[np.diag(x.sum(1)) + x for x in terms[:2]], [np.diag(terms[1].sum(1)) + terms[1],
                                                                    np.diag(terms[2].sum(1)) + terms[2]]])
        try:
            step = np.linalg.solve(H + 1e-12 * max(1.0, H.diagonal().max()) * np.eye(2 * c), -grad)
        except np.linalg.LinAlgError:
            step = -grad
        slope = float(grad @ step)
        if not slope < 0:
            step, slope = -grad, -float(grad @ grad)
        size = 1.0
        for _ in range(60):                    # backtracking (Armijo) line search
            ta, tb = al + size * step[:c], be + size * step[c:]
            if feasible(tb):
                trial = evaluate(ta, tb)
                if trial[0] <= value + 1e-4 * size * slope:
                    break
            size /= 2
        else:
            break
        al, be = ta, tb
        value, grad, terms = trial
    pa, pb = al[a] + al[b], be[a] + be[b]
    logp = -np.logaddexp(0.0, -logit(pa, pb))
    return np.minimum(np.exp(logp - (wi - 1) * pb), 1.0)


_lgamma = np.frompyfunc(math.lgamma, 1, 1)


def _betaln(x, y):
    return np.asarray(_lgamma(x) + _lgamma(y) - _lgamma(np.add(x, y)), float)


def polya_pvalues(n, pairs, w, a=None):
    """The Polya filter (Marcaccioli & Livan 2019): at each end of degree k and strength s, an edge's
    weight is beta-binomial(s, 1/a, (k-1)/a), the urn that reinforces a link each time it is drawn; the
    smaller end's upper tail wins. a defaults to its maximum-likelihood value (weights rounded to counts)."""
    wi = np.maximum(np.rint(w), 1)
    ends = np.concatenate([pairs[:, 0], pairs[:, 1]])
    k = np.bincount(ends, minlength=n)
    s = np.rint(np.bincount(ends, np.concatenate([wi, wi]), n))
    rows = np.stack([np.concatenate([wi, wi]), k[ends], s[ends]], 1)
    rows = rows[rows[:, 1] > 1]
    if not len(rows):
        return np.ones(len(pairs)), math.nan
    terms, counts = np.unique(rows, axis=0, return_counts=True)
    tw, tk, ts = terms.T

    def loglik(x):
        if x < 1e-4:
            return float(counts @ (tw * np.log(1 / tk) + (ts - tw) * np.log1p(-1 / tk)))
        return float(counts @ (_betaln(1 / x + tw, (tk - 1) / x + ts - tw) - _betaln(1 / x, (tk - 1) / x)))
    if a is None:
        grid = np.logspace(-4, 4, 81)
        i = int(np.argmax([loglik(x) for x in grid]))
        lo, hi = math.log(grid[max(i - 1, 0)]), math.log(grid[min(i + 1, 80)])
        for _ in range(60):                    # golden-section search in log a
            m1, m2 = hi - (hi - lo) * 0.618034, lo + (hi - lo) * 0.618034
            if loglik(math.exp(m1)) < loglik(math.exp(m2)):
                lo = m1
            else:
                hi = m2
        a = math.exp((lo + hi) / 2)
    a = float(a)
    p = np.ones(2 * len(pairs))
    tw2, tk2, ts2 = np.concatenate([wi, wi]), k[ends], s[ends]
    from .model import check_time
    for kk, ss in {(int(x), int(y)) for x, y in zip(tk2, ts2) if x > 1}:
        check_time()
        sel = (tk2 == kk) & (ts2 == ss)
        lo_w = int(tw2[sel].min())
        x = np.arange(lo_w, ss + 1, dtype=float)
        logc = np.asarray(_lgamma(ss + 1) - _lgamma(x + 1) - _lgamma(ss - x + 1), float)
        if a < 1e-4:
            logpmf = logc + x * math.log(1 / kk) + (ss - x) * math.log1p(-1 / kk)
        else:
            logpmf = logc + _betaln(1 / a + x, (kk - 1) / a + ss - x) - float(_betaln(1 / a, (kk - 1) / a))
        tail = np.logaddexp.accumulate(logpmf[::-1])[::-1]
        p[sel] = np.minimum(np.exp(tail[(tw2[sel] - lo_w).astype(int)]), 1.0)
    m = len(pairs)
    return np.minimum(p[:m], p[m:]), a


def _roots(n, pairs):
    """Each node's component, as one of its nodes (union-find: no igraph, which the page loads late)."""
    parent = np.arange(n)

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for x, y in pairs.tolist():
        rx, ry = find(x), find(y)
        if rx != ry:
            parent[ry] = rx
    return np.array([find(i) for i in range(n)], np.intp)


def _reach(n, pairs, nodes):
    """Among the given nodes: the share of pairs joined by a path, and the number of components."""
    sizes = np.unique(_roots(n, pairs)[np.flatnonzero(nodes)], return_counts=True)[1]
    L = int(nodes.sum())
    return (float((sizes * (sizes - 1)).sum()) / (L * (L - 1)) if L > 1 else 0.0), len(sizes)


def _transitivity(n, pairs):
    if not len(pairs):
        return 0.0
    ig = igr.module()
    if ig is not None:
        t = ig.Graph(n, pairs.tolist()).transitivity_undirected()
    else:                                      # in the page before igraph has loaded
        from .algorithms import _nx
        nx = _nx()
        G = nx.Graph()
        G.add_nodes_from(range(n))
        G.add_edges_from(map(tuple, pairs.tolist()))
        t = nx.transitivity(G)
    return 0.0 if t != t else t


def _entropy(w):
    """Shannon entropy (bits) of the weight values' distribution."""
    if not len(w):
        return 0.0
    p = np.unique(w, return_counts=True)[1] / len(w)
    return float(-(p * np.log2(p)).sum())


def _ks(x, y):
    """Two-sample Kolmogorov-Smirnov distance (the largest gap between the two ECDFs)."""
    if not len(x) or not len(y):
        return 1.0
    x, y = np.sort(x), np.sort(y)
    v = np.concatenate([x, y])
    return float(np.abs(np.searchsorted(x, v, "right") / len(x) - np.searchsorted(y, v, "right") / len(y)).max())


def _closeness(a, b):
    """How close two positive values are: min(a/b, b/a), 1 when equal."""
    return min(a, b) / max(a, b) if max(a, b) > 0 else 1.0


def benjamini_hochberg(p):
    """Benjamini-Hochberg adjusted p-values (false discovery rate)."""
    m = len(p)
    if not m:
        return p
    order = np.argsort(p, kind="stable")
    adj = p[order] * m / np.arange(1, m + 1)
    adj = np.minimum.accumulate(adj[::-1])[::-1]
    out = np.empty(m)
    out[order] = np.minimum(adj, 1.0)
    return out


def strictly_better(ends, score):
    """For each (node, score) entry, how many entries of the same node score strictly higher."""
    k = len(ends)
    order = np.lexsort((-np.asarray(score, float), ends))
    se, ss = ends[order], np.asarray(score, float)[order]
    new = np.ones(k, bool)
    new[1:] = (se[1:] != se[:-1]) | (ss[1:] != ss[:-1])
    first = np.maximum.accumulate(np.where(new, np.arange(k), 0))      # where each run of ties starts
    out = np.empty(k)
    out[order] = first - np.searchsorted(se, se)
    return out


def end_rank_score(n, pairs, at_a, at_b, floor=False):
    """For the local sparsifiers: each edge's rank among all its end's edges (best first, by at_a at its
    first end and at_b at its second; tied edges share a rank), as log(rank - 1) / log(degree), the
    smallest of the two ends. An edge stays at exponent e exactly when this is below e (each node keeps
    its top ceil(degree^e) edges); with floor, log(rank) / log(degree) at most e (top floor(degree^e))."""
    m = len(pairs)
    ends = np.concatenate([pairs[:, 0], pairs[:, 1]])
    better = strictly_better(ends, np.concatenate([at_a, at_b]))
    d = np.bincount(ends, minlength=n)[ends]
    with np.errstate(divide="ignore", invalid="ignore"):
        if floor:
            val = np.where(d > 1, np.log(better + 1) / np.log(np.maximum(d, 2)), 0.0)
        else:
            val = np.where((better > 0) & (d > 1), np.log(np.maximum(better, 1)) / np.log(np.maximum(d, 2)), -np.inf)
    return np.minimum(val[:m], val[m:])


def edge_jaccard(n, pairs):
    """The Jaccard similarity of each edge's ends' neighborhoods."""
    nb = [set() for _ in range(n)]
    for x, y in pairs.tolist():
        nb[x].add(y)
        nb[y].add(x)
    out = np.empty(len(pairs))
    for e, (x, y) in enumerate(pairs.tolist()):
        small, big = (nb[x], nb[y]) if len(nb[x]) < len(nb[y]) else (nb[y], nb[x])
        common = sum(1 for z in small if z in big)
        out[e] = common / (len(nb[x]) + len(nb[y]) - common)
    return out


def backbone_pvalues(method, n, pairs, w):
    """Each pair's p-value under the method's null model (small: the edge stands out)."""
    a, b = pairs[:, 0], pairs[:, 1]
    s = np.bincount(a, w, n) + np.bincount(b, w, n)
    if method == "lans":
        return lans_pvalues(n, pairs, w)
    if method == "ecm":
        return ecm_pvalues(n, pairs, w)
    if method == "polya":
        return polya_pvalues(n, pairs, w)[0]
    if method == "noise":                      # the paper's footnote 2: N.. unit draws, each landing on (i, j)
        N = s.sum()                            # with chance s_i s_j / N..^2 (its delta rule keeps most edges)
        return binomial_upper(np.rint(w), N, s[a] * s[b] / (N * N))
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


def backbone_mask(method, n, pairs, w, keep, alpha=None, fdr=False):
    """Which of the pairs a backbone keeps. Ranked methods keep the top `keep` share;
    with alpha, disparity and marginal keep the edges significant at that level."""
    from .stresslayouts import backbone as quad, union_of_max_spanning_trees
    m = len(pairs)
    a, b = pairs[:, 0], pairs[:, 1]
    s = np.bincount(a, w, n) + np.bincount(b, w, n)
    k = np.bincount(pairs.ravel(), minlength=n)
    if method == "quadrilateral":
        return quad(n, pairs, keep)
    if method in ("pathfinder", "ultrametric"):   # PFNET(r=inf, q=n-1): the union of maximum spanning trees
        return union_of_max_spanning_trees(n, pairs, w)
    if method == "metric":                     # Simas et al. 2021: no indirect path is shorter, distance 1/w
        if not (w > 0).all():
            raise GuessError("metric: every weight must be above 0 (distance is 1/weight)")
        src = np.unique(a)
        ig = igr.module()
        if ig is not None:
            # shortcut: a row of distances per source node, fine to a few thousand nodes; Dijkstra per edge beyond
            D = np.array(ig.Graph(n, pairs.tolist()).distances(source=src.tolist(), weights=(1 / w).tolist()))
            row = np.searchsorted(src, a)
            return 1 / w <= D[row, b] * (1 + 1e-9)
        from .algorithms import _nx                # in the page before igraph has loaded
        nx = _nx()
        G = nx.Graph()
        G.add_nodes_from(range(n))
        G.add_weighted_edges_from((x, y, 1 / v) for (x, y), v in zip(pairs.tolist(), w.tolist()))
        dist = {s: nx.single_source_dijkstra_path_length(G, s) for s in src.tolist()}
        return np.array([1 / v <= dist[x].get(y, np.inf) * (1 + 1e-9) for x, y, v in zip(a.tolist(), b.tolist(), w.tolist())])
    if method == "doubly_stochastic":          # Slater 2009: the highest cut at which each component holds together
        score = doubly_stochastic(n, pairs, w)
        parent = list(range(n))

        def root(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        joined = []
        for e in np.lexsort((np.arange(m), -score)):
            ra, rb = root(a[e]), root(b[e])
            if ra != rb:
                parent[rb] = ra
                joined.append(e)
        cut = {}                               # a component's cut: the score of the edge that joined it last
        for e in joined:
            r = root(a[e])
            cut[r] = min(cut.get(r, np.inf), score[e])
        lo = np.array([cut.get(root(x), np.inf) for x in a])
        return score >= lo - 1e-8              # ties (to Sinkhorn's precision) join together
    if method == "pmfg":                       # Tumminello et al. 2005: heaviest first, while still planar
        from .graphtests import _planar
        from .model import check_time
        adj = [set() for _ in range(n)]
        mask = np.zeros(m, bool)
        most = 3 * (len(np.unique(pairs)) - 2)
        for e in np.lexsort((np.arange(m), -w)):
            check_time()
            x, y = int(a[e]), int(b[e])
            adj[x].add(y)
            adj[y].add(x)
            if _planar(adj):
                mask[e] = True
                most -= 1
                if most <= 0:
                    break
            else:
                adj[x].discard(y)
                adj[y].discard(x)
        return mask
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
        if fdr:
            pv = benjamini_hochberg(pv)
        if alpha is not None:                  # Serrano and Coscia keep p < alpha, Dianati p <= alpha
            return pv <= alpha if method == "marginal" else pv < alpha
        score = noise_z(n, pairs, w) if method == "noise" else -pv   # z: p-values tie at 0 for strong edges
    elif method == "local_degree":             # Hamann et al. 2016: each node keeps its links to its best-linked neighbors
        k = np.bincount(pairs.ravel(), minlength=n).astype(float)
        score = -end_rank_score(n, pairs, k[b], k[a], floor=True)
    elif method == "lspar":                    # Satuluri et al. 2011: each node keeps its most similar neighbors (Jaccard)
        jac = edge_jaccard(n, pairs)
        score = -end_rank_score(n, pairs, jac, jac)
    elif method == "strongest":                # its best rank among either end's edges (as keepStrongest)
        better = strictly_better(np.concatenate([a, b]), np.concatenate([w, w]))
        score = -np.minimum(better[:m], better[m:]) + w / (w.max() + 1) * 0.5   # ties by weight
    else:
        raise GuessError(f"bestBackbone: no method {method!r} (methods: {', '.join(BACKBONES)})")
    count = max(1, min(m, math.ceil(keep * m)))
    mask = np.zeros(m, bool)
    mask[np.lexsort((np.arange(m), -score))[:count]] = True
    return mask


def weight_cut(w, count):
    """The `count` heaviest pairs (ties by order): a threshold backbone of a given size."""
    mask = np.zeros(len(w), bool)
    mask[np.lexsort((np.arange(len(w)), -w))[:count]] = True
    return mask


def backbone_base(n, pairs, w, weighted):
    """The whole graph's side of the backbone measures, computed once."""
    s0 = np.bincount(pairs[:, 0], w, n) + np.bincount(pairs[:, 1], w, n)
    linked = s0 > 0
    reach0, comps0 = _reach(n, pairs, linked)
    return dict(weighted=weighted, s0=s0, linked=linked, comm0=_louvain(n, pairs, w)[0],
                deg0=np.bincount(pairs.ravel(), minlength=n), reach0=reach0, comps0=comps0,
                trans0=_transitivity(n, pairs), ent0=_entropy(w))


def backbone_stats(n, pairs, w, mask, base, only=None):
    """BACKBONE_MEASURES of the pairs a mask keeps (only: just these measures)."""
    b = base
    linked, weighted = b["linked"], b["weighted"]
    P, W = pairs[mask], w[mask]
    s = np.bincount(P[:, 0], W, n) + np.bincount(P[:, 1], W, n)
    deg = np.bincount(P.ravel(), minlength=n)

    def giant():
        roots = _roots(n, P)
        return np.bincount(roots[linked]).max() / linked.sum()
    get = {"edges": lambda: mask.mean(), "weight": lambda: W.sum() / w.sum(),
           "nodes": lambda: (deg[linked] > 0).mean(), "giant": giant,
           "strength": lambda: _spearman(b["s0"][linked], s[linked]),
           "communities": lambda: compare_partitions(b["comm0"][linked], _louvain(n, P, W)[0][linked]),
           "reachability": lambda: _reach(n, P, linked)[0] / b["reach0"] if b["reach0"] else None,
           "components": lambda: b["comps0"] / _reach(n, P, linked)[1],
           "entropy": lambda: _closeness(_entropy(W), b["ent0"]) if weighted and b["ent0"] else None,
           "weight_ks": lambda: 1 - _ks(w, W) if weighted else None,
           "degree_ks": lambda: 1 - _ks(b["deg0"][linked], deg[linked]),
           "transitivity": lambda: _closeness(_transitivity(n, P), b["trans0"]) if b["trans0"] else None}
    return {k: _r(get[k](), 3) for k in (only or BACKBONE_MEASURES)}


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
                     consensus=False, weight=None, gallery=False):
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
            gallery    true opens a picture of each method's clusters, side
                       by side, best first: nodes in its cluster colors, each
                       cluster outlined by its convex hull ("ellipses" draws
                       ellipses 2 standard deviations out instead); click
                       one to color the graph by it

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
        if gallery:
            _cluster_gallery(gr, nodes, rows, labs, "ellipse" if gallery == "ellipses" else "hull")
        out = table(session, rows, "method")
        if apply:
            out.stands_for = f          # bestClusters() >> color: the winner's field
        return out

    def _cluster_gallery(gr, nodes, rows, labs, shape):
        from .clusterview import emit_tiles, method_tile, outline
        from .colors import distinctColors
        xy = np.array([(v.x + v.width / 2, v.y + v.height / 2) for v in nodes])
        pad = float(np.hypot(*np.ptp(xy, 0))) * 0.02 or 1.0
        tiles = []
        for r in sorted((r for r in rows if "score" in r), key=lambda r: -r["score"]):
            lab = labs[r["method"]]
            pal = distinctColors(int(lab.max()) + 1)
            hulls = [(outline(xy[lab == c], pad, shape), pal[c]) for c in range(len(pal)) if (lab == c).sum() > 1]
            tiles.append(method_tile(gr, r["method"], f"score {r['score']}, {r['clusters']} clusters",
                                     ncolor={v: pal[c] for v, c in zip(nodes, lab)}, hulls=hulls,
                                     code=r.get("_run", {}).get("method")))
        emit_tiles(session, "bestClusters", "Clusterings tried, best first", tiles, shared=True)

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
    def bestBackbone(methods=None, keep=0.2, weight="weight", weights=None, apply=True, name="backbone", alpha=None,
                     fdr=False, gallery=False):
        """Extract several backbones (the edges that matter most) and rank them
        by what they preserve. Direction is ignored and parallel edges are
        added up. Each backbone is kept as the edge field backbone_<method>
        (click a method's name to highlight it over the faded graph).

        Arguments:
            methods  the methods to try, from the list below (default: all
                     that suit the graph)
            keep     the share of edges the ranked methods keep (0 to 1), so
                     they're compared at the same size
            weight   the edge field holding the weights
            weights  how much each measure counts, as in bestLayout, or a
                     measure's name to rank by that alone
            apply    true copies the winner into the edge field name and
                     highlights its edges over the faded graph (showAll()
                     ends that)
            name     the edge field the winner is copied into
            alpha    a significance level: the filters with p-values
                     (disparity, noise, marginal, lans, ecm, polya) then keep
                     every edge whose p-value is below it (marginal: at most
                     it) instead of a share, and store the p-values in the
                     edge fields pvalue_<method>
            fdr      true adjusts those p-values for testing every edge at
                     once (Benjamini-Hochberg false discovery rate) before
                     alpha is applied and before they are stored
            gallery  true opens a picture of each backbone, best first, its
                     edges dark over the light gray graph; click one to
                     highlight it

        Methods:
          disparity      edges carrying an unusual share of a node's strength
                         (Serrano et al. 2009): p = (1 - w/s)^(k - 1) at the
                         end where it is smallest
          noise          the noise-corrected backbone (Coscia & Neffke
                         2017): weight beyond what the ends' strengths
                         predict, in standard deviations of its Bayesian
                         estimate; with alpha, the paper's binomial p-value
                         (weights rounded to whole numbers)
          marginal       the marginal likelihood filter (Dianati 2016), for
                         weights that count something: p = the chance of w or
                         more of the T = total weight draws landing on the
                         pair, each with probability s_i s_j / 2T^2 (weights
                         rounded to whole numbers; tried only when named)
          lans           each edge against its own ends' weights, no model
                         assumed (Foti et al. 2011): p = the share of an
                         end's edges that are heavier; keeps every node
          threshold      the heaviest edges
          strongest      each edge's best rank among either end's edges
                         (as keepStrongest)
          quadrilateral  edges embedded in many 4-cycles (Nocaj et al. 2015;
                         ignores weights; as backboneLayout)
          local_degree   each node keeps its links to its best-linked
                         neighbors (Hamann et al. 2016; ignores weights)
          lspar          each node keeps its links to the neighbors it shares
                         most neighbors with (L-Spar, Satuluri et al. 2011;
                         ignores weights)
          spanning       a maximum spanning tree (its own size)
          pathfinder     PFNET(r=inf), the union of maximum spanning trees
                         (its own size, as pathfinder)
        threshold and lans are tried only when the weights differ,
        local_degree and lspar only when they don't. Tried only when named:
          ecm            the enhanced configuration model filter (Gemmetto
                         et al. 2017): the chance of the weight under a
                         model keeping every node's degree and strength
                         (counts; up to 1500 nodes)
          polya          the Polya urn filter (Marcaccioli & Livan 2019),
                         with its reinforcement fitted by maximum
                         likelihood (counts)
          metric         the metric backbone (Simas et al. 2021): edges no
                         indirect path beats, distance = 1/weight (its own
                         size; as pathfinder(r=1))
          ultrametric    the ultrametric backbone, the same edges as
                         pathfinder under its other name
          doubly_stochastic  weights scaled so every node's sum is 1, then
                         the strongest until each component holds together
                         (Slater 2009); fails when no scaling exists, as
                         when two leaves hang off one node
          pmfg           the planar maximally filtered graph (Tumminello et
                         al. 2005): heaviest edges first, each kept if the
                         graph stays planar (3(n - 2) edges; slow past a few
                         thousand edges)
        Measures (higher is better):
          edges        share of edges kept (lower: a backbone should be small)
          weight       share of the total weight kept
          nodes        share of linked nodes still linked
          giant        share of nodes in the largest component
          strength     how well node strengths keep their order (Spearman)
          communities  how alike Louvain communities are before and after (NMI)
          reachability share of node pairs still joined by a path, over the
                       share before
          components   components before over components after (isolated
                       nodes count)
          entropy      how close the weight values' Shannon entropy stays
                       (the smaller over the larger)
          weight_ks    1 - the Kolmogorov-Smirnov distance between the
                       weights before and after
          degree_ks    the same for the degrees
          transitivity how close transitivity stays (smaller over larger)
        The last six follow Yassin et al.'s comparisons of backbone methods
        (2023, 2025). When the edges' weights are all the same, weight,
        entropy and weight_ks aren't scored. With weights, each method's
        row also keeps the measures of a weight cut keeping as many edges
        (what it should beat), which plotBest draws as its baseline;
        backboneSweep and backboneShuffle chart the methods further."""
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
        nodes, pairs, w, members = _undirected(gr, wname if weighted else None)
        n, m = len(nodes), len(pairs)
        if m < 3:
            raise GuessError("bestBackbone needs a graph with a few edges")
        base = backbone_base(n, pairs, w, weighted)
        unscored = ({"weight", "entropy", "weight_ks"} if not weighted else set()) | ({"transitivity"} if not base["trans0"] else set())
        wts = weights_for("bestBackbone", weights, BACKBONE_MEASURES, unscored)
        rows, masks = [], {}
        from .model import check_time
        for meth in which:
            check_time()
            t0 = time.perf_counter()
            try:
                mask = backbone_mask(str(meth), n, pairs, w, keep, None if alpha is None else float(alpha), bool(fdr))
            except GuessError as e:
                rows.append({"method": str(meth), "error": str(e)})
                continue
            if alpha is not None and str(meth) in PVALUE_BACKBONES:
                pf = gr.addEdgeField(f"pvalue_{meth}", DOUBLE, None)
                pvs = backbone_pvalues(str(meth), n, pairs, w)
                for pv, es in zip((benjamini_hochberg(pvs) if fdr else pvs).tolist(), members):
                    for e in es:
                        pf.set(e, pv)
            f = gr.addEdgeField(f"{name}_{meth}", BOOLEAN, False)
            for keepit, es in zip(mask, members):
                for e in es:
                    f.set(e, bool(keepit))
            masks[str(meth)] = mask
            row = {"method": str(meth), **backbone_stats(n, pairs, w, mask, base)}
            if weighted and str(meth) != "threshold":   # a weight cut of the same size: what the method should beat
                row["_baseline"] = backbone_stats(n, pairs, w, weight_cut(w, int(mask.sum())), base)
            rows.append({**row,
                         "time": round(time.perf_counter() - t0, 3),
                         "_run": {"method": f"highlightOnly({f.name} == true)"}})
        rank(rows, wts, BACKBONE_MEASURES)
        if gallery:
            from .clusterview import method_gallery
            def paint(r):                   # the backbone in orange; nodes it leaves out and its other edges gray
                kept = [e for keepit, es in zip(masks[r["method"]], members) if keepit for e in es]
                touched = {nd for e in kept for nd in (e._n1, e._n2)}
                return {nd: "110,110,110" for nd in gr.nodes if nd not in touched}, {e: "230,85,13" for e in kept}
            method_gallery(session, gr, "Backbones, best first", rows, "method", paint, edge_focus=True)
        best = max((r for r in rows if "score" in r), key=lambda r: r["score"], default=None)
        if apply and best is not None:
            f = gr.addEdgeField(str(getattr(name, "name", name)), BOOLEAN, False)
            for keepit, es in zip(masks[best["method"]], members):
                for e in es:
                    f.set(e, bool(keepit))
            with contextlib.redirect_stdout(io.StringIO()):
                session.ns["highlightOnly"]([e for keepit, es in zip(masks[best["method"]], members) if keepit for e in es])
            print(f"best: {best['method']} ({int(masks[best['method']].sum())} of {m} links) -> {f.name}, highlighted; "
                  "showAll() ends the highlight")
        print("click a method's name to highlight its backbone")
        return table(session, rows, "method")


__all__ = ["install", "rank", "weights_for", "quiet", "run", "table"]
