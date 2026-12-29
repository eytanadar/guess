"""The compiled ERGM sampler (guess/ergmkernel.py over guess/kernel/ergm_kernel.c) against
GUESS's Python sampler, the reference: every C change statistic equals Term.one(); the
kernel's chains have the model as their stationary distribution (exact enumeration); kernel
and Python chains and fits agree on the Florentine marriages; dispatch, time limits,
interrupts and the density guard. Skipped without a C compiler."""
import itertools
import time
from pathlib import Path

import numpy as np
import pytest

from guess import ergm as E
from guess import ergmkernel as K
from guess.model import GuessError
from tests.test_ergm_speed2 import _terms
from tests.test_ergmgp import _s, run, val


@pytest.fixture(scope="module", autouse=True)
def kernel(tmp_path_factory):
    old = K.CACHE_DIR, K._BACKEND[0]
    K.CACHE_DIR, K._BACKEND[0] = tmp_path_factory.mktemp("kernel"), None
    if K.backend() is None:
        pytest.skip("no C compiler")
    yield
    K.CACHE_DIR, K._BACKEND[0] = old


def _net(n, density, directed, rng):
    A = (rng.random((n, n)) < density).astype(float)
    np.fill_diagonal(A, 0)
    if not directed:
        A = np.triu(A, 1)
        A = A + A.T
    return A


def _all_terms(n, directed, rng):
    """One of every term with a C version (_terms covers the structural ones)."""
    ts = [t for t in _terms(directed) if getattr(t, "mask", None) is None]
    codes = rng.integers(0, 3, n)
    ts += [E.Asymmetric(["asym"]), E.Dyadic(["cov1", "cov2"], rng.random((n, n, 2))),
           E.Dyadic(["match"], (codes[:, None] == codes[None, :])[..., None] * 1.0),
           E.Stacked([E.Degree([f"deg1.{c}"], [(1, 2)], "both", (codes == c) * 1.0) for c in range(3)]),
           E.Curved("gwesp", E.SharedPartners(["esp#1", "esp#2"], "esp", E._sp_counts([1, 2])), 0.5),
           E.KStar(["b1star2"], [2], "in" if directed else "both", (np.arange(n) < n // 2) * 1.0),
           E.Summed(["sum1", "sum2"], [E.Triangle(["t"]), E.Dyadic(["c"], rng.random((n, n, 1))),
                                      E.KStar(["k2"], [2], "in" if directed else "both")],
                    np.array([[1.0, 2.0, -1.0], [0.5, 0.0, 1.0]])),
           E.Summed(["nested"], [E.Summed(["in1", "in2"], [E.Triangle(["t2"]), E.Edges(["e2"])],
                                          np.array([[1.0, 3.0], [-1.0, 0.5]])), E.Triangle(["t3"])],
                    np.array([[1.0, -2.0, 0.5]]))]
    if directed:
        ts.append(E.DyadCov(["dc.mutual", "dc.utri", "dc.ltri"], rng.random((n, n))))
    else:                                                # two-mode terms (any graph: one() is defined there too)
        mem, off = np.arange(n) < n // 2, ~np.eye(n, dtype=bool)
        P = [np.outer(m, m) & off for m in (mem, ~mem)]
        S = [((codes[:, None] == codes[None, :]) & p) * 1.0 for p in P]
        ts += [E.PairSP(["gwb1nsp"], E._sp_gw(0.5), P[0] * 1.0), E.PairSP(["gwb2nsp"], E._sp_gw(0.3), P[1] * 1.0),
               E.BNodeMatch(["b1nodematch"], S[0], mem, 0.5), E.BNodeMatch(["b2nodematch"], S[1], ~mem, 1.0)]
    half = [np.arange(n // 2), np.arange(n // 2, n)]
    parts = [[E.Edges(["edges"]), E.Triangle(["triangle"]),
              E.Summed(["m"], [E.Dyadic(["m0"], (codes[idx][:, None] == codes[idx][None, :])[..., None] * 1.0),
                               E.Triangle(["t"])], np.array([[1.0, 2.0]]))] for idx in half]
    ts.append(E.PerNetwork([f"N({c})~{s}" for s in ("edges", "triangle", "m") for c in ("1", "x")], parts,
                           np.array([[1.0, 2.0], [1.0, -0.5]]), half, n))
    return ts


@pytest.mark.parametrize("directed", [False, True])
@pytest.mark.parametrize("n", [12, 70])                  # 70: rows of two 64-bit words
def test_change_statistics_equal_one(directed, n):
    rng = np.random.default_rng(1)
    for density in (0.1, 0.35):
        A = _net(n, density, directed, rng)
        for t in _all_terms(n, directed, rng):
            B = A
            if isinstance(t, E.PerNetwork):                 # no ties between its networks
                side = np.arange(n) < n // 2
                B = A * (side[:, None] == side[None, :])
            p = E.Problem(B, np.ones((n, n), bool), [t], directed)
            assert K.unsupported(p, np.zeros(p.k)) is None, t.names
            for _ in range(25):
                i, j = (int(x) for x in rng.choice(n // 2 if isinstance(t, E.PerNetwork) else n, 2, replace=False))
                if not directed and i > j:
                    i, j = j, i
                B0 = B.copy()
                B0[i, j] = 0
                if not directed:
                    B0[j, i] = 0
                assert np.allclose(K.change(p, B, i, j), t.one(B0, i, j, directed)), (t.names, i, j)


def _exact(p, theta):
    dyads = list(zip(*np.nonzero(p.free)))
    n, s0 = len(p.y), p.stats()
    stats, w = [], []
    for bits in itertools.product((0, 1), repeat=len(dyads)):
        y = p.y.copy()
        for (i, j), b in zip(dyads, bits):
            y[i, j] = b
            if not p.directed:
                y[j, i] = b
        s = p.stats(y) - s0
        stats.append(s)
        w.append(np.exp(theta @ s))
    w = np.array(w) / sum(w)
    return w @ np.array(stats)


def _families(directed, n):
    codes = np.array([0, 0, 1, 1, 0][:n])
    yield "dyad", [E.Edges(["edges"]), E.Dyadic(["match"], (codes[:, None] == codes[None, :])[..., None] * 1.0),
                   E.Dyadic(["cov"], np.random.default_rng(2).random((n, n, 1)))], [-0.4, 0.5, 0.6]
    if directed:
        yield "mutual", [E.Edges(["edges"]), E.Mutual(["mutual"]), E.Asymmetric(["asym"]),
                         E.DyadCov(["dc.m", "dc.u", "dc.l"], np.random.default_rng(2).random((n, n)))], \
            [-0.3, 0.8, 0.2, 0.4, -0.3, 0.5]
        yield "degree", [E.Edges(["edges"]), E.KStar(["i2"], [2], "in"), E.GWDegree(["gwo"], 0.5, "out"),
                         E.Degree(["id1"], [(1, 2)], "in")], [-0.5, 0.3, 0.4, 0.3]
        yield "triad", [E.Edges(["edges"]), E.TTriple(["tt"]), E.CTriple(["ct"]), E.TwoPaths(["intr"], False),
                        E.GWESP(["gwesp"], 0.5, "ITP"), E.SharedPartners(["dsp1"], "dsp", E._sp_counts([1]), "OSP"),
                        E.ClosedTies(["cyc"], True)], [-0.5, 0.2, 0.3, -0.1, 0.3, 0.2, 0.2]
    else:
        yield "degree", [E.Edges(["edges"]), E.KStar(["k2"], [2], "both"), E.GWDegree(["gwd"], 0.5, "both"),
                         E.Degree(["d1"], [(1, 2)])], [-0.5, 0.2, 0.4, 0.3]
        yield "triad", [E.Edges(["edges"]), E.Triangle(["triangle"]), E.GWESP(["gwesp"], 0.5),
                        E.SharedPartners(["nsp1"], "nsp", E._sp_counts([1])), E.ClosedTies(["tt"], False)], \
            [-0.4, 0.3, 0.3, 0.2, 0.2]


@pytest.mark.parametrize("directed", [False, True])
def test_kernel_chains_match_exact_distribution(directed):
    """Every network on 5 nodes (4 directed), weighted by exp(theta . s), for each term family;
    the triad family also with some dyads fixed (the free-dyad mask)."""
    n = 4 if directed else 5
    rng = np.random.default_rng(5)
    for name, terms, theta in _families(directed, n):
        y = _net(n, 0.4, directed, rng)
        free = np.ones((n, n), bool)
        if name == "triad":
            free[0, 1] = free[1, 0] = free[2, 3] = free[3, 2] = False
        p = E.Problem(y, free, terms, directed)
        theta = np.array(theta)
        exact = _exact(p, theta)
        with E.use_engine("kernel"):
            _, _, rows = E.simulate(p, theta, 400_000, np.random.default_rng(3), every=10)
        rows = np.array(rows)
        means = np.array([b.mean(0) for b in np.array_split(rows, 40)])
        se = means.std(0, ddof=1) / np.sqrt(40) + 1e-9
        z = (rows.mean(0) - exact) / se
        assert np.all(np.abs(z) < 4.5), (name, z)


MODELS = ["edges + gwesp(0.5)", "edges + nodecov(wealth) + gwdegree(0.8) + gwesp(0.3, fixed=false)",
          "edges + kstar(2) + triangle + degree(1)", "edges + Sum(gwesp(0.5) + nodecov(wealth), 'mix')"]


@pytest.mark.parametrize("model", MODELS)
def test_kernel_and_python_sample_the_same_means(model):
    s = _s()
    run(s, f"f = ergm({model!r}, engine='kernel')")
    f = val(s, "f")
    p, e = f.parts[0][1], f.eta
    rng = np.random.default_rng(0)

    def chains(engine, count, samples):
        with E.use_engine(engine):
            return np.array([E.sample_stats([p], e, samples, 50, 2000, rng).mean(0) for _ in range(count)])
    C, P = chains("kernel", 40, 500), chains("python", 8, 400)
    se = np.hypot(C.std(0, ddof=1) / np.sqrt(40), P.std(0, ddof=1) / np.sqrt(8)) + 1e-9   # some counts never move
    z = (C.mean(0) - P.mean(0)) / se
    assert np.all(np.abs(z) < 4), (model, z)


def test_fits_agree_within_mc_error():
    s = _s()
    run(s, "k = ergm('edges + gwesp(0.5)')\np = ergm('edges + gwesp(0.5)', engine='python')")
    k, p = val(s, "k"), val(s, "p")
    assert (k.engine, p.engine) == ("kernel", "python")
    assert "compiled sampler" in repr(k) and "Python sampler" in repr(p)
    for nm in k.names:
        assert abs(k.coef[nm] - p.coef[nm]) < 0.3 * p.se[nm], nm


def test_dispatch():
    s = _s()
    run(s, "a = ergm('edges + triangle + triadcensus')\nb = ergm('edges + nodecov(wealth)')")
    assert val(s, "a").engine == "python"          # triadcensus has no C version: the whole chain is Python
    assert val(s, "b").engine is None              # MPLE: no MCMC
    assert not s.run("ergm('edges + triangle + triadcensus', engine='kernel')")
    err = s.rec.of("error")[-1]["text"]
    assert 'engine="kernel"' in err and "triadcensus" in err
    assert not s.run("ergm('edges + triangle', engine='fast')")
    run(s, "ergmGOF(ergm('edges + gwesp(0.5)'), samples=10, engine='python')")
    run(s, "simulateERGM('edges + triangle', coef=[-2, 0.2], engine='kernel')")


def test_time_limit_interrupt_and_guard(monkeypatch):
    s = _s()
    run(s, "f = ergm('edges + gwesp(0.5)')")
    f = val(s, "f")
    p, b = f.parts[0][1], K.backend()
    t0 = time.monotonic()
    with pytest.raises(GuessError, match="timeout"), E.deadline(0.05):
        E.simulate(p, f.eta, 10 ** 9, np.random.default_rng(1))
    assert time.monotonic() - t0 < 2
    calls = []

    def stop():
        calls.append(1)
        if len(calls) == 3:
            raise KeyboardInterrupt
    monkeypatch.setattr(E, "check_time", stop)
    with pytest.raises(KeyboardInterrupt):
        E.simulate(p, f.eta, 10 * K.CHUNK, np.random.default_rng(1))
    assert b.mark() == b.static[2]                 # the chain's memory went back
    monkeypatch.undo()
    with pytest.raises(GuessError, match="degenerate"):
        E.sample_stats([p], np.array([5.0, 0.0]), 100, 50, 2000, np.random.default_rng(1), guard=True)


def _design(p, engine):
    with E.use_engine(engine):
        X, y, w = p.mple_design()
    rows, inv = np.unique(np.column_stack([X, y]), axis=0, return_inverse=True)
    return rows, np.bincount(inv.ravel(), weights=w)


@pytest.mark.parametrize("directed", [False, True])
def test_mple_design_from_kernel(directed):
    """The kernel's distinct MPLE rows and counts are Python's, on a sparse 300-node graph with
    every C term (and missing dyads), and the MPLE fits agree."""
    rng = np.random.default_rng(4)
    n = 300
    A = _net(n, 0.01, directed, rng)
    terms = [t for t in _all_terms(n, directed, rng) if not isinstance(t, (E.PerNetwork, E.Stacked))]
    # also the ones the parser never builds: undirected mutual and asymmetric, directed "both" degrees
    terms += [E.KStar(["k2b"], [2], "both"), E.Degree(["d1b"], [(1, 2)], "both")] if directed else \
        [E.Mutual(["m"]), E.Asymmetric(["a"])]
    miss = rng.random((n, n)) < 0.01
    p = E.Problem(A * ~(miss | miss.T), np.ones((n, n), bool), terms, directed, missing=miss | miss.T)
    (R, c), (Rp, cp) = _design(p, "kernel"), _design(p, "python")
    assert R.shape == Rp.shape and np.allclose(R, Rp, rtol=1e-12, atol=1e-12) and np.array_equal(c, cp)
    q = E.Problem(A, np.ones((n, n), bool), [E.Edges(["edges"]), E.GWESP(["gwesp"], 0.5)], directed)
    with E.use_engine("python"):
        ref = E.mple([q])
    assert np.allclose(E.mple([q])[0], ref[0], rtol=1e-12, atol=0)


def test_mple_fit_identical_on_florentine():
    s = _s()
    run(s, "k = ergm('edges + gwesp(0.5) + nodecov(wealth)', estimate='MPLE')\n"
           "p = ergm('edges + gwesp(0.5) + nodecov(wealth)', estimate='MPLE', engine='python')")
    k, p = val(s, "k"), val(s, "p")
    for nm in k.names:
        assert k.coef[nm] == pytest.approx(p.coef[nm], rel=1e-12) and k.se[nm] == pytest.approx(p.se[nm], rel=1e-10)


def _reachable(p):
    """The networks p's proposal reaches from p.y (bd: toggles within the bounds), by search."""
    n, directed = len(p.y), p.directed
    dyads = [tuple(int(v) for v in d) for d in zip(*np.nonzero(p.free))]

    def net(bits):
        y = p.y.copy()
        for (i, j), b in zip(dyads, bits):
            y[i, j] = b
            if not directed:
                y[j, i] = b
        return y

    def ok(y):
        if p.bounds is None:
            return True
        lo_o, hi_o, lo_i, hi_i = p.bounds
        o, i = y.sum(1), y.sum(0)
        return np.all((lo_o <= o) & (o <= hi_o)) and (not directed or np.all((lo_i <= i) & (i <= hi_i)))

    def key(a, b):
        return (a, b) if directed or a < b else (b, a)

    def moves(bits):
        on = [d for d, b in zip(dyads, bits) if b]
        off = [d for d, b in zip(dyads, bits) if not b]
        if p.proposal == "tnt":
            return [[d] for d in dyads]
        if p.proposal == "edges":
            return [[x, y] for x in on for y in off]
        out = []
        for a, b in on:
            for c, d in on:
                for c2, d2 in ((c, d), (d, c)) if not directed else ((c, d),):
                    n1, n2 = key(a, d2), key(c2, b)
                    if len({a, b, c2, d2}) == 4 and n1 in dyads and n2 in dyads and not bits[dyads.index(n1)] \
                            and not bits[dyads.index(n2)]:
                        out.append([(a, b), (c, d), n1, n2])
        return out
    start = tuple(int(p.y[d]) for d in dyads)
    seen, todo = {start}, [start]
    while todo:
        bits = todo.pop()
        for mv in moves(bits):
            nb = list(bits)
            for d in mv:
                nb[dyads.index(d)] ^= 1
            nb = tuple(nb)
            if nb not in seen and ok(net(nb)):
                seen.add(nb)
                todo.append(nb)
    return [net(b) for b in seen]


@pytest.mark.parametrize("directed", [False, True])
def test_constrained_chains_match_exact_distribution(directed):
    """edges and degree-preserving swaps and bd bounds (on tie / no-tie and on swaps): the
    kernel's chain has exp(theta . s) over the networks the proposal reaches as its distribution."""
    n = 5
    rng = np.random.default_rng(6)
    y = _net(n, 0.45, directed, rng)
    if directed:
        y[3, 4] = y[4, 3] = 0                          # keep the directed state space small
    terms = [E.Edges(["edges"]), E.Triangle(["triangle"]), E.Dyadic(["cov"], rng.random((n, n, 1))),
             E.KStar(["k2"], [2], "out" if directed else "both")]
    if directed:
        terms.append(E.Mutual(["mutual"]))
    theta = np.array([-0.3, 0.4, 0.8, -0.2, 0.5][:len(terms)])
    o = y.sum(1)
    bd = (np.maximum(o - 1, 0), o + 1, np.zeros(n), np.full(n, np.inf) if not directed else y.sum(0) + 1)
    free = np.ones((n, n), bool)
    if directed:
        free[0, 1] = free[1, 2] = False                # some dyads fixed: the free-dyad mask under swaps
    for proposal, bounds in (("tnt", bd), ("edges", None), ("degrees", None), ("edges", bd)):
        p = E.Problem(y, free, terms, directed, proposal, bounds)
        nets = _reachable(p)
        s0 = p.stats()
        S = np.array([p.stats(x) - s0 for x in nets])
        w = np.exp(S @ theta)
        exact = w @ S / w.sum()
        with E.use_engine("kernel"):
            _, _, rows = E.simulate(p, theta, 400_000, np.random.default_rng(3), every=10)
        rows = np.array(rows)
        means = np.array([b.mean(0) for b in np.array_split(rows, 40)])
        se = means.std(0, ddof=1) / np.sqrt(40) + 1e-9
        z = (rows.mean(0) - exact) / se
        assert len(nets) > 1 and np.all(np.abs(z) < 4.5), (proposal, len(nets), z)


# ---- phase 3: valued (count) and rank models -------------------------------------------

def _vt(name, directed, n, *args, **kw):
    return E._vterm(name, list(args), lambda f, num: np.arange(n) % 3 * 1.0 if num else [str(x % 2) for x in range(n)],
                    list(range(n)), directed, kw)


def _valued_terms(directed, n):
    specs = [("sum",), ("sum", {"pow": 0.5}), ("sum", {"pow": 2}), ("nonzero",), ("atleast", 2), ("atmost", 1),
             ("greaterthan", 1), ("equalto", 2, {"tolerance": 0.5}), ("ininterval", 1, 3, {"open": [False, True]}),
             ("CMP",), ("transitiveweights",), ("transitiveweights", "geomean", "sum", "geomean"),
             ("nodematch", "a", {"form": "nonzero"}), ("nodecov", "a")]
    specs += ([("mutual", {"form": f}) for f in ("min", "nabsdiff", "product", "geometric")]
              + [("cyclicalweights",), ("cyclicalweights", "geomean", "sum", "min"), ("nodeocovar",),
                 ("nodeicovar", {"center": True, "transform": "sqrt"})] if directed else
              [("nodecovar",), ("nodecovar", {"center": True, "transform": "sqrt"})])
    out = [_vt(s[0], directed, n, *[a for a in s[1:] if not isinstance(a, dict)],
               **next((a for a in s[1:] if isinstance(a, dict)), {})) for s in specs]
    at2 = _vt("atleast", directed, n, 2)
    for kind, test in ((("nonzero",), None), (at2.kind, lambda y: at2.f(np.asarray(y, float)) != 0)):
        out.append([E.VBinary(["B~edges"], E.Edges(["edges"]), test, kind),
                    E.VBinary(["B~tri"], E.Triangle(["triangle"]), test, kind),
                    E.VBinary(["B~esp1", "B~esp2"], E.SharedPartners(["e1", "e2"], "esp", E._sp_counts([1, 2])),
                              test, kind)])
    return out


def _counts(n, directed, rng, lam=1.0):
    Y = rng.poisson(lam, (n, n)) * (rng.random((n, n)) < 0.6) * 1.0
    np.fill_diagonal(Y, 0)
    return Y if directed else np.triu(Y, 1) + np.triu(Y, 1).T


@pytest.mark.parametrize("directed", [False, True])
def test_valued_change_statistics_equal_python(directed):
    rng = np.random.default_rng(7)
    n = 70                                                    # B()'s binary rows: two 64-bit words
    Y = _counts(n, directed, rng)
    for t in _valued_terms(directed, n):
        ts = t if isinstance(t, list) else [t]
        p = E.ValuedProblem(Y, np.ones((n, n), bool), ts, directed, E.read_reference("Poisson"))
        assert K.unsupported(p, np.zeros(p.k)) is None, ts[0].names
        for _ in range(25):
            i, j = sorted(int(x) for x in rng.choice(n, 2, replace=False))
            if directed and rng.random() < 0.5:
                i, j = j, i
            v = float(rng.integers(0, 5))
            assert np.allclose(K.change(p, Y, i, j, v), p.change_value(Y.copy(), i, j, v), rtol=1e-12, atol=1e-12), \
                (ts[0].names, i, j, v)


def _ranks(n, rng):
    return np.array([np.insert(rng.permutation(n - 1) + 1.0, i, 0) for i in range(n)])


def _rank_terms(n, rng):
    from guess import ergmrank as R
    return [R.Deference(["d"])] + [R.Nonconformity(["nc"], to, None) for to in ("all", "local1", "local2", "localAND")] \
        + [R.Nonconformity(["t1", "t2"], "thresholds", [n - 2, n // 2]), R.Nonconformity(["g"], "geometric", 0.6),
           R.Inconsistency(["inc"], _ranks(n, rng), rng.random((n, n, n))), R.Covariate(["cov"], rng.random((n, n)))]


def test_rank_change_statistics_equal_python():
    from guess import ergmrank as R
    rng = np.random.default_rng(8)
    n = 12
    Y = _ranks(n, rng)
    for t in _rank_terms(n, rng):
        p = E.ValuedProblem(Y, np.ones((n, n), bool), [t], True, E.read_reference("CompleteOrder"))
        assert K.unsupported(p, np.zeros(p.k)) is None
        for _ in range(40):
            i = int(rng.integers(n))
            j, k = (int(x) for x in rng.choice([a for a in range(n) if a != i], 2, replace=False))
            o = R.Order(Y.copy())
            before = np.atleast_1d(t.part(o, i))
            o.Y[i, j], o.Y[i, k] = o.Y[i, k], o.Y[i, j]
            o.set_row(i)
            assert np.allclose(K.change(p, Y, i, j, k), np.atleast_1d(t.part(o, i)) - before, atol=1e-10), t.names


def _exact_valued(p, theta, values):
    dyads = list(zip(*np.nonzero(p.free)))
    s0, S, L = p.stats(), [], []
    for vals in itertools.product(values, repeat=len(dyads)):
        y = p.y.copy()
        for (i, j), v in zip(dyads, vals):
            y[i, j] = v
            if not p.directed:
                y[j, i] = v
        S.append(p.stats(y) - s0)
        L.append(sum(p.reference.logh(v) for v in vals) + theta @ S[-1])
    w = np.exp(np.array(L) - max(L))
    return w @ np.array(S) / w.sum()


def _z_exact(p, theta, exact, steps=400_000):
    with E.use_engine("kernel"):
        _, _, rows = E.simulate(p, theta, steps, np.random.default_rng(3), every=10)
    rows = np.array(rows)
    se = np.array([b.mean(0) for b in np.array_split(rows, 40)]).std(0, ddof=1) / np.sqrt(40) + 1e-9
    return (rows.mean(0) - exact) / se


def test_valued_chains_match_exact_distribution():
    """Every valued network on 3 nodes (Binomial(2), DiscUnif(-1, 1)); Poisson and Geometric
    with the support capped where the remaining mass is negligible; a fixed dyad."""
    n = 3
    nz = lambda y: np.asarray(y) != 0                       # noqa: E731
    cases = [
        (False, "Binomial(2)", (0, 1, 2), [_vt("sum", False, n), _vt("transitiveweights", False, n, "geomean", "sum", "min"),
                                           _vt("nodecovar", False, n, center=True), _vt("atleast", False, n, 2),
                                           E.VBinary(["B~tri"], E.Triangle(["t"]), nz, ("nonzero",))], [-0.3, 0.4, 0.3, 0.5, 0.6]),
        (True, "Binomial(2)", (0, 1, 2), [_vt("sum", True, n), _vt("mutual", True, n, form="min"),
                                          _vt("cyclicalweights", True, n), _vt("nodeicovar", True, n, transform="sqrt"),
                                          E.VBinary(["B~m"], E.Mutual(["m"]), nz, ("nonzero",))], [-0.5, 0.6, -0.4, 0.3, 0.4]),
        (True, "DiscUnif(-1, 1)", (-1, 0, 1), [_vt("sum", True, n), _vt("nonzero", True, n), _vt("mutual", True, n, form="product")],
         [0.3, -0.4, 0.5]),
        (False, "Poisson", range(14), [_vt("sum", False, n), _vt("CMP", False, n), _vt("nonzero", False, n),
                                        _vt("transitiveweights", False, n)], [-0.4, 0.5, -0.3, 0.2]),
        (False, "Geometric", range(40), [_vt("sum", False, n), _vt("sum", False, n, pow=0.5)], [-0.6, -0.3]),
    ]
    for directed, ref, values, terms, theta in cases:
        y = np.zeros((n, n))
        free = np.ones((n, n), bool)
        if directed:
            y[0, 1], free[0, 1] = 1, False
        p = E.ValuedProblem(y, free, terms, directed, E.read_reference(ref))
        assert K.unsupported(p, np.zeros(p.k)) is None
        theta = np.array(theta)
        z = _z_exact(p, theta, _exact_valued(p, theta, values))
        assert np.all(np.abs(z) < 4.5), (ref, z)


def test_rank_chains_match_exact_distribution():
    """Every complete order of 4 egos over their 3 alters, with one ego's order fixed in part."""
    from guess import ergmrank as R
    n, rng = 4, np.random.default_rng(9)
    perms = [np.array(q, float) for q in itertools.permutations([1, 2, 3])]
    terms = _rank_terms(n, rng)
    for part, theta in ((terms[:5], [-0.4, 0.1, 0.2, -0.2, 0.15]), (terms[5:], [0.2, -0.3, 0.4, 0.3, -0.5])):
        free = ~np.eye(n, dtype=bool)
        free[0, 1] = False                                    # ego 0 swaps only alters 2 and 3
        p = E.ValuedProblem(_ranks(n, rng), free, part, True, E.read_reference("CompleteOrder"))
        s0, S = p.stats(), []
        for rows in itertools.product(perms, repeat=n):
            y = np.array([np.insert(r, i, 0) for i, r in enumerate(rows)])
            if y[0, 1] == p.y[0, 1]:
                S.append(p.stats(y) - s0)
        S, theta = np.array(S), np.array(theta)
        w = np.exp(S @ theta - (S @ theta).max())
        z = _z_exact(p, theta, w @ S / w.sum())
        assert np.all(np.abs(z) < 4.5), z


def test_valued_and_rank_fits_agree_with_python():
    """Kernel and Python sampled means agree, and the rank fits within MC error."""
    s = _s()
    rng = np.random.default_rng(10)
    n = 12
    Y = _counts(n, True, rng, 0.8)
    p = E.ValuedProblem(Y, np.ones((n, n), bool), [_vt("sum", True, n), _vt("nonzero", True, n),
                        _vt("mutual", True, n, form="min"), _vt("transitiveweights", True, n),
                        E.VBinary(["B~ttriple"], E.TTriple(["t"]), None)], True, E.read_reference("Poisson"))
    theta = np.array([-0.2, -1.0, 0.3, 0.1, 0.05])

    def chains(engine, count):
        with E.use_engine(engine):
            return np.array([E.sample_stats([p], theta, 200, 30, 3000, rng).mean(0) for _ in range(count)])
    C, P = chains("kernel", 30), chains("python", 8)
    z = (C.mean(0) - P.mean(0)) / np.hypot(C.std(0, ddof=1) / np.sqrt(30), P.std(0, ddof=1) / np.sqrt(8))
    assert np.all(np.abs(z) < 4), z
    run(s, f"makeFromGDF({str(Path(__file__).parents[2] / 'cookbooks/data/newcomb.gdf')!r})"
        + "\nEdge.pref = 0\nfor e in g.edges:\n    e.pref = 17 - e.rank0")
    model = 'rank.deference + rank.nonconformity("localAND"), response=pref, reference="CompleteOrder"'
    run(s, f"k = ergm({model}, seed=1)\np = ergm({model}, seed=1, engine='python')")
    k, py = val(s, "k"), val(s, "p")
    assert (k.engine, py.engine) == ("kernel", "python")
    for nm in k.names:
        assert abs(k.coef[nm] - py.coef[nm]) < 0.5 * py.se[nm], nm


def test_valued_dispatch():
    rng = np.random.default_rng(11)
    n = 6
    Y = _counts(n, True, rng)
    from guess import ergmrank as R
    mixed = E.ValuedProblem(_ranks(n, rng), np.ones((n, n), bool), [R.Deference(["d"]), _vt("sum", True, n)], True,
                            E.read_reference("CompleteOrder"))
    two_tests = E.ValuedProblem(Y, np.ones((n, n), bool), [E.VBinary(["a"], E.Edges(["e"]), None),
                                                          E.VBinary(["b"], E.Edges(["e"]), None, ("atleast", 2))],
                                True, E.read_reference("Poisson"))
    user = E.ValuedProblem(Y, np.ones((n, n), bool), [E.VDyadic(["f"], lambda y: y ** 3)], True,
                           E.read_reference("Poisson"))
    for p in (mixed, two_tests, user):
        assert K.unsupported(p, np.zeros(p.k))
        with E.use_engine("auto"):
            E.simulate(p, np.zeros(p.k), 100, rng)
        assert E.engine_used() == "python"
        with pytest.raises(GuessError, match="engine"), E.use_engine("kernel"):
            E.simulate(p, np.zeros(p.k), 100, rng)
