"""statnet plan step 1: more ERGM terms. Each change statistic is checked against the
statistic computed from its definition (brute force) on small random networks, and
statistics and MPLEs against statnet (ergm 4.12)."""
import itertools
import math

import networkx as nx
import numpy as np
import pytest

from guess.ergm import Problem, mple, parse
from tests.test_small_batch import _s, ev


class _F:
    def __init__(self, vals):
        self.vals = vals

    def get(self, n):
        return self.vals[n]


class _G:
    def __init__(self, fields):
        self.node_schema = {k: _F(dict(enumerate(v))) for k, v in fields.items()}


def _random(rng, n, p, directed):
    A = (rng.random((n, n)) < p).astype(float)
    np.fill_diagonal(A, 0)
    if not directed:
        A = np.triu(A, 1)
        A = A + A.T
    return A


# ---- statistics from their definitions ---------------------------------------------

def _partners(A, a, b, kind):
    n = len(A)
    test = {"OTP": lambda k: A[a, k] and A[k, b], "ITP": lambda k: A[b, k] and A[k, a],
            "OSP": lambda k: A[a, k] and A[b, k], "ISP": lambda k: A[k, a] and A[k, b]}[kind]
    return sum(1 for k in range(n) if k not in (a, b) and test(k))


def _dyads(n, directed):
    return itertools.permutations(range(n), 2) if directed else itertools.combinations(range(n), 2)


def _sp_stat(A, directed, items, kind, f, cache):
    key = kind if directed else "OTP"
    if key not in cache:
        cache[key] = {(a, b): _partners(A, a, b, key) for a, b in _dyads(len(A), directed)}
    out = 0.0
    for (a, b), s in cache[key].items():
        y = A[a, b]
        if items == "esp" and not y or items == "nsp" and y:
            continue
        out += f(s)
    return out


def _gw(a):
    return lambda s: math.exp(a) * (1 - (1 - math.exp(-a)) ** s)


def _triads(A, directed):
    if directed:
        G = nx.DiGraph()
        G.add_nodes_from(range(len(A)))
        G.add_edges_from(zip(*np.nonzero(A)))
        return nx.triadic_census(G)
    out = {str(k): 0 for k in range(4)}
    for t in itertools.combinations(range(len(A)), 3):
        out[str(int(sum(A[a, b] for a, b in itertools.combinations(t, 2))))] += 1
    return out


def _cycles(A, k, directed):
    count = 0
    for cyc in itertools.permutations(range(len(A)), k):
        if cyc[0] != min(cyc):
            continue
        if all(A[cyc[m], cyc[(m + 1) % k]] for m in range(k)):
            count += 1
    return count if directed else count // 2


def _two_paths(A, closed):
    n = len(A)
    return sum(1 for i, j, k in itertools.permutations(range(n), 3) if A[i, j] and A[j, k]
               and (closed is None or bool(A[i, k]) == closed))


def _stats(A, directed, x, c, X, mode1):
    """name -> statistic, from the definitions, for the terms of _FORMULA."""
    n = len(A)
    out, deg, ind, outd, sp = {}, A.sum(1), A.sum(0), A.sum(1), {}
    ties = list(zip(*np.nonzero(A if directed else np.triu(A))))
    lv = sorted(set(c))
    if directed:
        for r, col in [(r, col) for col in lv for r in lv][1:]:
            out[f"mix.c.{r}.{col}"] = sum(1 for i, j in ties if c[i] == r and c[j] == col)
        for lev in lv[1:]:
            out[f"nodeifactor.c.{lev}"] = sum(1 for i, j in ties if c[j] == lev)
            out[f"nodeofactor.c.{lev}"] = sum(1 for i, j in ties if c[i] == lev)
        U = np.triu(X, 1)
        out["dyadcov.X.mutual"] = sum(U[i, j] for i, j in _dyads(n, False) if A[i, j] and A[j, i])
        out["dyadcov.X.utri"] = sum(U[i, j] for i, j in _dyads(n, False) if A[j, i] and not A[i, j])
        out["dyadcov.X.ltri"] = sum(U[i, j] for i, j in _dyads(n, False) if A[i, j] and not A[j, i])
        out["asymmetric"] = sum(1 for i, j in _dyads(n, False) if A[i, j] != A[j, i])
        out["density"] = len(ties) / (n * (n - 1))
        for k in (0, 1, 2):
            out[f"idegree{k}"] = int((ind == k).sum())
        out["odegree1"] = int((outd == 1).sum())
        out["ideg1to3"] = int(((ind >= 1) & (ind < 3)).sum())
        out["odeg2+"] = int((outd >= 2).sum())
        for kind in ("OTP", "ITP", "OSP", "ISP"):
            for k in (0, 1, 2):
                for items in ("esp", "dsp", "nsp"):
                    out[f"{items}.{kind}{k}"] = _sp_stat(A, True, items, kind, lambda s, k=k: float(s == k), sp)
            for items in ("esp", "dsp", "nsp"):
                out[f"gw{items}.{kind}.fixed.0.7"] = _sp_stat(A, True, items, kind, _gw(0.7), sp)
        out["transitive"], out["intransitive"], out["m2star"] = (_two_paths(A, True), _two_paths(A, False),
                                                                 _two_paths(A, None))
        for k in (2, 3, 4):
            out[f"cycle{k}"] = _cycles(A, k, True)
        tc = _triads(A, True)
        for t in tc:
            if t != "003":
                out[f"triadcensus.{t}"] = tc[t]
        out["balance"] = tc["102"] + tc["300"]
        return out
    if mode1 is not None:
        b1 = [i for i in range(n) if mode1[i]]
        b2 = [i for i in range(n) if not mode1[i]]
        side = lambda i, j: (i, j) if mode1[i] else (j, i)       # noqa: E731
        # each mode's own values, as statnet (the first is the baseline)
        for lev in sorted({c[i] for i in b1})[1:]:
            out[f"b1factor.c.{lev}"] = sum(1 for i, j in ties if c[side(i, j)[0]] == lev)
        for lev in sorted({c[i] for i in b2})[1:]:
            out[f"b2factor.c.{lev}"] = sum(1 for i, j in ties if c[side(i, j)[1]] == lev)
        out["b1cov.x"] = sum(x[side(i, j)[0]] for i, j in ties)
        out["b2cov.x"] = sum(x[side(i, j)[1]] for i, j in ties)
        out["b1star2"] = sum(math.comb(int(deg[i]), 2) for i in b1)
        for k in (2, 3):
            out[f"b2star{k}"] = sum(math.comb(int(deg[i]), k) for i in b2)
        out["gwb1deg.fixed.0.7"] = sum(_gw(0.7)(deg[i]) for i in b1)
        out["gwb2deg.fixed.0.4"] = sum(_gw(0.4)(deg[i]) for i in b2)
        out["density"] = len(ties) / (len(b1) * len(b2))
        return out
    for r, col in [(r, col) for col in lv for r in lv if r <= col][1:]:
        out[f"mix.c.{r}.{col}"] = sum(1 for i, j in ties if {c[i], c[j]} == {r, col})
    diffs = sorted({abs(x[i] - x[j]) for i, j in _dyads(n, False)} - {0})
    for d in diffs:
        out[f"absdiff.x.{d:g}"] = sum(1 for i, j in ties if abs(x[i] - x[j]) == d)
    out["dyadcov.X"] = sum(X[i, j] for i, j in ties)
    out["density"] = len(ties) / (n * (n - 1) / 2)
    out["deg1to3"] = int(((deg >= 1) & (deg < 3)).sum())
    out["deg2+"] = int((deg >= 2).sum())
    out["concurrent"] = int((deg >= 2).sum())
    for k in (0, 1, 2):
        for items in ("esp", "dsp", "nsp"):
            out[f"{items}{k}"] = _sp_stat(A, False, items, None, lambda s, k=k: float(s == k), sp)
    for items in ("esp", "dsp", "nsp"):
        out[f"gw{items}.fixed.0.7"] = _sp_stat(A, False, items, None, _gw(0.7), sp)
    for k in (3, 4, 5):
        out[f"cycle{k}"] = _cycles(A, k, False)
    tc = _triads(A, False)
    for t in "123":
        out[f"triadcensus.{t}"] = tc[t]
    out["balance"] = tc["1"] + tc["3"]
    return out


_SP = " + ".join(f"{t}([0, 1, 2], type={k!r}) + gw{t}(0.7, type={k!r})" for k in ("OTP", "ITP", "OSP", "ISP")
                 for t in ("esp", "dsp", "nsp"))
_FORMULA = {
    "directed": "nodemix(c) + nodeifactor(c) + nodeofactor(c) + dyadcov(X) + asymmetric + density + idegree([0, 1, 2])"
                " + odegree(1) + idegrange(1, 3) + odegrange(2) + " + _SP + " + transitive + intransitive + m2star"
                " + cycle([2, 3, 4]) + triadcensus + balance",
    "undirected": "nodemix(c) + absdiffcat(x) + dyadcov(X) + density + degrange(1, to=3) + degrange(2) + concurrent"
                  " + esp([0, 1, 2]) + dsp([0, 1, 2]) + nsp([0, 1, 2]) + gwesp(0.7) + gwdsp(0.7) + gwnsp(0.7)"
                  " + cycle([3, 4, 5]) + triadcensus + balance",
    "bipartite": "b1factor(c) + b2factor(c) + b1cov(x) + b2cov(x) + b1star(2) + b2star([2, 3]) + gwb1degree(0.7)"
                 " + gwb2degree(0.4) + density",
}


@pytest.mark.parametrize("which", ["directed", "undirected", "bipartite"])
def test_change_statistics_are_exact(which):
    """For every dyad, the MPLE change (all) and the simulation change (one) equal the
    statistic with the tie minus the statistic without it."""
    directed = which == "directed"
    rng = np.random.default_rng({"directed": 5, "undirected": 6, "bipartite": 7}[which])
    for _ in range(6):
        n = int(rng.integers(5, 9))
        A = _random(rng, n, rng.uniform(0.25, 0.55), directed)
        mode1 = None
        if which == "bipartite":
            mode1 = np.arange(n) < 3
            A = A * (mode1[:, None] != mode1[None, :])
        x = rng.integers(0, 4, n).astype(float).tolist()
        c = rng.integers(0, 3, n).tolist()
        if mode1 is not None:
            c[0], c[3] = (c[1] + 1) % 3, (c[4] + 1) % 3     # two values in each mode
        X = rng.integers(0, 3, (n, n)).astype(float)
        terms = parse(_FORMULA[which], _G({"x": x, "c": c}), list(range(n)), directed,
                      relation=lambda name, attr: X, mode1=mode1)
        names = [nm for t in terms for nm in t.names]
        free = np.ones_like(A, bool) if mode1 is None else mode1[:, None] != mode1[None, :]
        p = Problem(A, free, terms, directed)

        def stat(B):
            s = _stats(B, directed, x, c, X, mode1)
            return np.array([s[nm] for nm in names], float)
        assert p.stats() == pytest.approx(stat(A) - stat(np.zeros_like(A)), abs=1e-9)
        D = p.change_all(A)
        for i, j in zip(*np.nonzero(p.free)):
            B = A.copy()
            B[i, j] = 0
            if not directed:
                B[j, i] = 0
            C = B.copy()
            C[i, j] = 1
            if not directed:
                C[j, i] = 1
            want = stat(C) - stat(B)
            assert D[i, j] == pytest.approx(want, abs=1e-9), \
                [(nm, g, w) for nm, g, w in zip(names, D[i, j], want) if abs(g - w) > 1e-9]
            assert p.change_one(B, i, j) == pytest.approx(want, abs=1e-9), (i, j)


def _statnet_networks():
    """The networks of the statnet comparison: test_ergm_terms' random directed network,
    its symmetrized version, and a random 12 x 18 two-mode network."""
    rng = np.random.default_rng(3)
    n = 40
    A = (rng.random((n, n)) < 0.08).astype(float)
    np.fill_diagonal(A, 0)
    A[(rng.random((n, n)) < 0.5) & (A.T == 1)] = 1
    np.fill_diagonal(A, 0)
    C = rng.integers(0, 3, (n, n)).astype(float)
    B = (np.random.default_rng(11).random((12, 18)) < 0.2).astype(float)
    Bn = np.zeros((30, 30))
    Bn[:12, 12:] = B
    return A, C, Bn + Bn.T


# statnet (ergm 4.12): summary(formula) and coef(ergm(formula, estimate="MPLE")) on the same
# networks; c = node index %% 4 (two-mode: %% 3), x = index %% 5 (two-mode: index * 7 %% 5);
# R's levels=I(c(...)) for GUESS's levels=[...]
STATNET = [
    ("directed", "edges + nodemix(c)", {
        "edges": (184, -1.386294), "mix.c.1.0": (13, -0.514664), "mix.c.2.0": (10, -0.810930),
        "mix.c.3.0": (15, -0.348307), "mix.c.0.1": (12, -0.606136), "mix.c.1.1": (11, -0.585258),
        "mix.c.2.1": (14, -0.428996), "mix.c.3.1": (11, -0.704447), "mix.c.0.2": (8, -1.056053),
        "mix.c.1.2": (13, -0.514664), "mix.c.2.2": (8, -0.940983), "mix.c.3.2": (6, -1.365241),
        "mix.c.0.3": (12, -0.606136), "mix.c.1.3": (7, -1.200395), "mix.c.2.3": (7, -1.200395),
        "mix.c.3.3": (19, 0.068053)}),
    ("directed", "edges + nodeifactor(c) + nodeofactor(c) + absdiffcat(x) + dyadcov(C) + asymmetric", {
        "edges": (184, -0.719179), "nodeifactor.c.1": (48, -0.181120), "nodeifactor.c.2": (35, -0.572949),
        "nodeifactor.c.3": (45, -0.451615), "nodeofactor.c.1": (44, -0.047285), "nodeofactor.c.2": (39, 0.058518),
        "nodeofactor.c.3": (51, 0.284693), "absdiff.x.1": (57, -0.206524), "absdiff.x.2": (44, -0.157870),
        "absdiff.x.3": (27, -0.309560), "absdiff.x.4": (15, -0.150827), "dyadcov.C.mutual": (52, -0.225652),
        "dyadcov.C.utri": (20, -0.545692), "dyadcov.C.ltri": (31, -0.261191), "asymmetric": (66, -1.557286)}),
    ("directed", 'edges + mutual + idegree(1) + odegree(2) + idegrange(3) + odegrange(1, 3) + esp(1, type="ITP")'
                 ' + dsp(2, type="OSP") + nsp(1, type="ISP") + gwesp(0.5, type="OSP") + gwdsp(0.3, type="ITP")'
                 ' + gwnsp(0.4, type="ISP")', {
        "edges": (184, -2.720452), "mutual": (59, 3.531534), "idegree1": (1, -0.825767), "odegree2": (8, 0.567892),
        "ideg3+": (33, -1.055584), "odeg1to3": (9, 1.575941), "esp.ITP1": (68, 0.118894),
        "dsp.OSP2": (118, 0.023314), "nsp.ISP1": (476, 0.096760), "gwesp.OSP.fixed.0.5": (91.33384117, -0.106167),
        "gwdsp.ITP.fixed.0.3": (710.19706630, 0.056692), "gwnsp.ISP.fixed.0.4": (633.77174554, -0.100829)}),
    ("directed", "edges + transitive + intransitive + cycle([3, 4]) + balance", {
        "edges": (184, -3.380896), "transitive": (106, 0.128001), "intransitive": (716, 0.138623),
        "cycle3": (36, -0.017576), "cycle4": (87, -0.132050), "balance": (1591, 0.109538)}),
    ("directed", "triadcensus", {
        "triadcensus.012": (1806, -0.046137), "triadcensus.102": (1588, -0.061212),
        "triadcensus.021D": (37, -0.352067), "triadcensus.021U": (33, -0.687300),
        "triadcensus.021C": (82, -0.248711), "triadcensus.111D": (149, -0.160862),
        "triadcensus.111U": (170, -0.039147), "triadcensus.030T": (4, -0.677810), "triadcensus.030C": (2, -0.017646),
        "triadcensus.201": (135, -0.188523), "triadcensus.120D": (9, 0.614245), "triadcensus.120U": (2, -1.201081),
        "triadcensus.120C": (11, 0.121628), "triadcensus.210": (17, -0.055262), "triadcensus.300": (3, -0.504377)}),
    ("directed", "density + m2star", {"density": (0.1179487179, -3070.667446), "m2star": (822, -0.004873)}),
    ("directed", "edges + nodefactor(c, levels=[1, 3]) + nodematch(c, diff=true, levels=[1, 2])"
                 " + nodemix(x, levels=[0, 1, 2])", {
        "edges": (184, -2.002937), "nodefactor.c.1": (92, -0.034618), "nodefactor.c.3": (96, 0.043030),
        "nodematch.c.1": (11, 0.116544), "nodematch.c.2": (8, -0.309956), "mix.x.1.0": (8, 0.062264),
        "mix.x.2.0": (6, -0.260702), "mix.x.0.1": (10, 0.321970), "mix.x.1.1": (10, 0.478113),
        "mix.x.2.1": (3, -1.004565), "mix.x.0.2": (5, -0.460214), "mix.x.1.2": (9, 0.198162),
        "mix.x.2.2": (7, 0.058044)}),
    ("undirected", "edges + nodemix(c)", {
        "edges": (125, -1.252763), "mix.c.0.1": (15, -0.481838), "mix.c.1.1": (9, -0.133531),
        "mix.c.0.2": (14, -0.562527), "mix.c.1.2": (18, -0.263585), "mix.c.2.2": (6, -0.619039),
        "mix.c.0.3": (19, -0.197247), "mix.c.1.3": (12, -0.739667), "mix.c.2.3": (9, -1.060872),
        "mix.c.3.3": (13, 0.351976)}),
    ("undirected", "edges + absdiffcat(x) + dyadcov(C) + degrange(1, 3) + esp(1) + dsp(2) + gwdsp(0.5) + gwnsp(0.3)", {
        "edges": (125, -1.813099), "absdiff.x.1": (39, -0.290220), "absdiff.x.2": (31, -0.216850),
        "absdiff.x.3": (19, -0.296373), "absdiff.x.4": (9, -0.441792), "dyadcov.C": (103, -0.278892),
        "deg1to3": (1, -0.642567), "esp1": (44, -0.131485), "dsp2": (156, 0.096134),
        "gwdsp.fixed.0.5": (582.9679374, 0.159732), "gwnsp.fixed.0.3": (452.5137373, -0.165384)}),
    ("undirected", "edges + cycle([4, 5]) + balance", {
        "edges": (125, 0.393416), "cycle4": (156, 0.085790), "cycle5": (640, -0.064746),
        "balance": (3442, -0.038440)}),
    ("undirected", "triadcensus", {
        "triadcensus.1": (3394, -0.029706), "triadcensus.2": (606, -0.133733), "triadcensus.3": (48, 0.046956)}),
    ("bipartite", "edges + b1factor(c) + b2factor(c) + b1cov(x) + b2cov(x)", {
        "edges": (54, -0.546974), "b1factor.c.1": (15, -0.667407), "b1factor.c.2": (16, -0.530637),
        "b2factor.c.1": (17, -0.271661), "b2factor.c.2": (17, -0.238748), "b1cov.x": (104, 0.107490),
        "b2cov.x": (107, -0.098674)}),
    ("bipartite", "edges + b1star(2) + b2star(2) + gwb1degree(0.5) + gwb2degree(0.8) + b1factor(c, levels=[0, 2])", {
        "edges": (54, 1.646749), "b1star2": (117, -0.080410), "b2star2": (68, -0.704199),
        "gwb1deg.fixed.0.5": (18.55981085, -0.622743), "gwb2deg.fixed.0.8": (31.11105516, -3.005734),
        "b1factor.c.0": (23, 0.696305), "b1factor.c.2": (16, 0.140649)}),
    ("bipartite", "density", {"density": (0.25, -237.300254)}),
]


@pytest.mark.parametrize("which, formula, want", STATNET, ids=[f for _w, f, _x in STATNET])
def test_statistics_and_mple_match_statnet(which, formula, want):
    A, C, Bn = _statnet_networks()
    if which == "bipartite":
        A, n, mode1 = Bn, 30, np.arange(30) < 12
        fields = {"c": [i % 3 for i in range(n)], "x": [float(i * 7 % 5) for i in range(n)]}
    else:
        n, mode1 = 40, None
        fields = {"c": [i % 4 for i in range(n)], "x": [float(i % 5) for i in range(n)]}
        if which == "undirected":
            A = np.maximum(A, A.T)
    directed = which == "directed"
    terms = parse(formula, _G(fields), list(range(n)), directed, relation=lambda name, attr: C, mode1=mode1)
    assert [nm for t in terms for nm in t.names] == list(want)
    free = np.ones_like(A, bool) if mode1 is None else mode1[:, None] != mode1[None, :]
    p = Problem(A, free, terms, directed)
    assert p.stats() == pytest.approx([s for s, _c in want.values()], abs=1e-6)
    assert mple([p])[0] == pytest.approx([c for _s, c in want.values()], abs=2e-5, rel=1e-5)


def test_two_mode_ergm_and_term_options():
    s = _s()
    assert s.run("makeSample('davis')"), s.rec.of("error")
    f = ev(s, 'ergm("edges + b1star(2) + gwb2degree(0.5) + b1cov(bipartite)", bipartite=bipartite, '
              'estimate="MPLE")')
    assert list(f.coef) == ["edges", "b1star2", "gwb2deg.fixed.0.5", "b1cov.bipartite"]
    p = f.parts[0][1]
    assert p.free.sum() == 18 * 14 and p.stats()[3] == 0     # only woman-event pairs; women have bipartite 0
    for bad, says in [("b1factor(bipartite)", "bipartite=field"), ("esp(1, type='XYZ')", "OTP, ITP, OSP, ISP"),
                      ("nodefactor(bipartite, levels=[7])", "no node has the value 7"),
                      ("degrange(1, 2, to=3)", "from and (optionally) to"), ("cycle(2)", "3 or more")]:
        assert not s.run(f"ergm({bad!r})")
        assert says in s.rec.of("error")[-1]["text"], (bad, s.rec.of("error")[-1]["text"])
    # levels=-1 drops the first value (statnet's default for nodefactor); true keeps all
    one = ev(s, 'ergm("nodefactor(bipartite, levels=-1)", estimate="MPLE")')
    assert list(one.coef) == ["nodefactor.bipartite.1"]
    both = ev(s, 'ergm("nodefactor(bipartite, levels=true)", estimate="MPLE")')
    assert list(both.coef) == ["nodefactor.bipartite.0", "nodefactor.bipartite.1"]
