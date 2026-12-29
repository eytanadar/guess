"""Exponential random graph models (ERGMs) and separable temporal ERGMs, written
from the published methods (not from statnet's GPL code):

- change statistics and pseudo-likelihood (MPLE): Strauss and Ikeda (1990);
- geometrically weighted terms gwesp / gwdegree: Hunter (2007), Snijders,
  Pattison, Robins and Handcock (2006);
- MCMC maximum likelihood: Geyer and Thompson (1992), Hunter and Handcock
  (2006), with steps kept where the sample supports them (effective sample
  size, in the spirit of Hummel, Hunter and Handcock 2012);
- the tie / no-tie (TNT) Metropolis-Hastings sampler: Morris, Handcock and
  Hunter (2008);
- goodness of fit on degrees, edgewise shared partners and geodesic distances:
  Hunter, Goodreau and Handcock (2008);
- separable temporal ERGMs (formation and persistence, conditional MLE; EGMME
  from one network): Krivitsky and Handcock (2014);
- continuous-time ERGM generating processes (LERGM, CRSAOM, CI, DS, CTERGM,
  continuum STERGMs): Butts (2023), rates as ergmgp's documentation gives them;
- curved terms with the decay estimated, and the log-likelihood by path sampling
  from the dyad-independent model: Hunter and Handcock (2006);
- stepping when the MLE doesn't converge from the MPLE: Hummel, Hunter and
  Handcock (2012); contrastive divergence starts: Hinton (2002), Hummel (2011);
- missing ties, two samplers (unconstrained and conditional on the observed ties):
  Handcock and Gile (2010);
- valued ERGMs for counts (reference measures, valued terms and sampler):
  Krivitsky (2012);
- degree-preserving swaps (alternating rectangles): Rao, Jana and Bandyopadhyay (1996);
  constraints, offsets and their names follow statnet's documentation.

A model is a formula, as in R: ergm(edges + nodematch(dept) + gwesp(0.5)) or the
string "edges + nodematch(dept) + gwesp(0.5)"; both are read into formula.Formula.
Term names and labels follow statnet's so results can be compared.
"""
import ast
import math
import time
from collections import defaultdict
from contextlib import contextmanager

import numpy as np

from . import runtime
import re

from .formula import FILTER_OPS, TERGM_OPS, Expr, Formula, Ref, as_formula, takes_formula, term_wrappers, unknown
from .formula import Term as FTerm
from .inference import is_named_matrix, is_plain_matrix
from .model import GuessError, progress, progress_range, progress_span, note
from .model import check_time as session_time
from .statrows import HINT, Row

MAX_NODES = 3000
DEADLINE = [None]          # (time.monotonic() to stop at, seconds): ergm(timeout=)
ENGINE = ["auto"]          # ergm(engine=): "auto" (the compiled kernel when it can), "python" or "kernel"
ENGINES_RUN = set()        # which samplers ran since use_engine() began: the fit reports it


def check_time():
    """The session's time limit (setTimeLimit), then ergm(timeout=)'s."""
    session_time()
    d = DEADLINE[0]
    if d is not None and time.monotonic() > d[0]:
        raise GuessError(f"the fit ran past timeout={d[1]:g} seconds without converging: the model may be "
                         "near-degenerate or the network large; try gwesp instead of triangle, fewer terms, "
                         "smaller samples=, or a longer timeout= (None: no limit)")


@contextmanager
def deadline(timeout):
    if timeout is not None and (isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or timeout <= 0):
        raise GuessError("timeout should be a number of seconds (or None: no limit)")
    DEADLINE[0] = None if timeout is None else (time.monotonic() + timeout, timeout)
    try:
        yield
    finally:
        DEADLINE[0] = None


@contextmanager
def use_engine(name):
    if name not in ("auto", "python", "kernel"):
        raise GuessError('engine should be "auto", "python" or "kernel"')
    old = ENGINE[0]
    ENGINE[0] = name
    ENGINES_RUN.clear()
    try:
        yield
    finally:
        ENGINE[0] = old


def engine_used():
    """"kernel", "python", both joined by +, or None (no MCMC ran)."""
    return "+".join(sorted(ENGINES_RUN)) or None


def engine_arg(fn):
    """Runs fn under use_engine(its engine= argument)."""
    import functools
    import inspect
    sig = inspect.signature(fn)

    @functools.wraps(fn)
    def run(*args, **kw):
        with use_engine(sig.bind(*args, **kw).arguments.get("engine", "auto")):
            return fn(*args, **kw)
    return run


def _python_sampler(why):
    if ENGINE[0] == "kernel":
        raise GuessError(f'engine="kernel": {why}; engine="auto" uses Python\'s sampler for it')
    ENGINES_RUN.add("python")


# ---- terms -------------------------------------------------------------------------
# Each term gives, for every dyad, the change in its statistic(s) when that dyad's
# tie is added to the network without it ("all", for MPLE), and the same for one
# dyad of the current network ("one", for simulation). Observed statistics are the
# sum of the changes as the network's ties are added one by one.

def _comb_table(n, k):
    return np.array([math.comb(d, k) for d in range(n + 2)], float)


class Term:
    dependent = True          # the change depends on the rest of the network
    offset = False            # offset(term): the coefficient is fixed, not estimated

    def __init__(self, names):
        self.names = names

    @property
    def coef_names(self):
        return self.names

    def eta(self, p):
        """The statistics' weights (canonical parameters) from the term's coefficients."""
        return p

    def empty(self, n):
        """The statistics of the empty network on n nodes (observed statistics are changes from it)."""
        base = getattr(self, "base", None)
        return base.empty(n) if base is not None else np.zeros(len(self.names))

    def jac(self, p):
        return np.eye(len(p))

    def all(self, A, directed):
        raise NotImplementedError

    def one(self, A, i, j, directed):
        raise NotImplementedError

    def fast(self, G):
        """A function (i, j) -> the change (a list) read from G's bit rows (Bits), or None:
        the sampler then calls one()."""
        return None


class Bits:
    """The network as Python-int bit rows, kept by the sampler as it toggles: out[a] has
    bit b for a->b, inn[b] bit a (undirected: the same list). Popcounts of ANDs give
    degrees and shared partners far faster than numpy calls on one dyad."""

    def __init__(self, A, directed):
        n = len(A)
        self.n, self.directed = n, directed
        self.out = [int.from_bytes(np.packbits(r, bitorder="little").tobytes(), "little") for r in A > 0]
        self.inn = ([int.from_bytes(np.packbits(r, bitorder="little").tobytes(), "little") for r in A.T > 0]
                    if directed else self.out)

    def flip(self, i, j):
        self.out[i] ^= 1 << j
        if self.directed:
            self.inn[j] ^= 1 << i
        else:
            self.out[j] ^= 1 << i


def _bits_of(x):
    """The set bits of x, low to high."""
    while x:
        low = x & -x
        yield low.bit_length() - 1
        x ^= low


class Edges(Term):
    dependent = False

    def all(self, A, directed):
        return np.ones(A.shape + (1,))

    def one(self, A, i, j, directed):
        return np.ones(1)

    def fast(self, G):
        one = [1.0]
        return lambda i, j: one


class Mutual(Term):
    def all(self, A, directed):                       # undirected: A.T would be the dyad's own tie
        return (A.T if directed else np.zeros_like(A))[..., None]

    def one(self, A, i, j, directed):
        return np.array([A[j, i]])

    def fast(self, G):
        out = G.out
        return lambda i, j: [float(out[j] >> i & 1)]


class Triangle(Term):
    def all(self, A, directed):
        S = A @ A
        if directed:                                # ttriple + ctriple, as statnet's triangle
            S = A @ A.T + A.T @ A + S + S.T
        return S[..., None]

    def one(self, A, i, j, directed):
        if directed:
            return np.array([A[i] @ A[j] + A[:, i] @ A[:, j] + A[i] @ A[:, j] + A[j] @ A[:, i]])
        return np.array([A[i] @ A[j]])

    def fast(self, G):
        o, n_ = G.out, G.inn
        if G.directed:
            return lambda i, j: [float((o[i] & o[j]).bit_count() + (n_[i] & n_[j]).bit_count()
                                       + (o[i] & n_[j]).bit_count() + (o[j] & n_[i]).bit_count())]
        return lambda i, j: [float((o[i] & o[j]).bit_count())]


class TTriple(Term):
    def all(self, A, directed):
        return (A @ A.T + A.T @ A + A @ A)[..., None]

    def one(self, A, i, j, directed):
        return np.array([A[i] @ A[j] + A[:, i] @ A[:, j] + A[i] @ A[:, j]])

    def fast(self, G):
        o, n_ = G.out, G.inn
        return lambda i, j: [float((o[i] & o[j]).bit_count() + (n_[i] & n_[j]).bit_count()
                                   + (o[i] & n_[j]).bit_count())]


class CTriple(Term):
    def all(self, A, directed):
        return (A @ A).T[..., None]

    def one(self, A, i, j, directed):
        return np.array([A[j] @ A[:, i]])

    def fast(self, G):
        o, n_ = G.out, G.inn
        return lambda i, j: [float((o[j] & n_[i]).bit_count())]


class NodeTerm(Term):
    """A sum over nodes of a function of their degree: f(d) gives the change when a node
    of degree d gains a tie (a vector, one entry per statistic). which: both (undirected),
    in, out; mask (optional) keeps only some nodes (a bipartite network's first or second mode)."""

    def __init__(self, names, which, mask=None):
        super().__init__(names)
        self.which, self.mask = which, mask

    def f(self, d):
        raise NotImplementedError

    def _side(self, d, w):
        out = self.f(d)
        return out if w is None else out * w[..., None]

    def all(self, A, directed):
        w = self.mask
        if self.which == "in":
            return self._side(A.sum(0)[None, :] - A, None if w is None else w[None, :])
        d = A.sum(1)
        out = self._side(d[:, None] - A, None if w is None else w[:, None])
        if self.which == "out":
            return out
        # j's side, as one(): its out-row, which holds i->j only undirected
        return out + self._side(d[None, :] - (0 if directed else A), None if w is None else w[None, :])

    def one(self, A, i, j, directed):
        w = self.mask
        if self.which == "in":
            return self._side(np.array(A[:, j].sum()), None if w is None else w[j])
        out = self._side(np.array(A[i].sum()), None if w is None else w[i])
        if self.which == "out":
            return out
        return out + self._side(np.array(A[j].sum()), None if w is None else w[j])

    def fast(self, G):
        T = self.f(np.arange(G.n + 1)).tolist()                 # T[d]: the change at degree d
        w = None if self.mask is None else np.asarray(self.mask, float).tolist()
        o, n_ = G.out, G.inn

        def side(v, d):
            return T[d] if w is None else [x * w[v] for x in T[d]]
        if self.which == "in":
            return lambda i, j: side(j, n_[j].bit_count())
        if self.which == "out":
            return lambda i, j: side(i, o[i].bit_count())
        return lambda i, j: [a + b for a, b in zip(side(i, o[i].bit_count()), side(j, o[j].bit_count()))]


class KStar(NodeTerm):
    """kstar(k) (undirected), istar(k) / ostar(k) (directed: by in- or out-degree),
    b1star(k) / b2star(k) (one mode of a bipartite network)."""

    def __init__(self, names, ks, which, mask=None):
        super().__init__(names, which, mask)
        self.ks = ks if isinstance(ks, list) else [ks]

    def f(self, d):
        d = np.asarray(d, int)
        return np.stack([_comb_table(int(d.max(initial=0)), k - 1)[d] for k in self.ks], -1)


class GWDegree(NodeTerm):
    """Geometrically weighted degree, fixed decay; which: both (undirected), in, out.
    A node of degree d adds e^a (1 - r^d), r = 1 - e^-a, so a new tie adds r^d."""

    def __init__(self, names, decay, which, mask=None):
        super().__init__(names, which, mask)
        self.r = 1 - math.exp(-decay)

    def f(self, d):
        return (self.r ** np.asarray(d, float))[..., None]


class Degree(NodeTerm):
    """Nodes whose degree is in [lo, hi), one statistic per (lo, hi): degree(k),
    isolates, degrange, concurrent, idegree, odegree, idegrange, odegrange."""

    def __init__(self, names, ranges, which="both", mask=None):
        super().__init__(names, which, mask)
        self.ranges = ranges

    def f(self, d):
        d = np.asarray(d, float)[..., None]
        lo = np.array([r[0] for r in self.ranges], float)
        hi = np.array([r[1] for r in self.ranges], float)
        return ((lo <= d + 1) & (d + 1 < hi)).astype(float) - ((lo <= d) & (d < hi))

    def empty(self, n):
        count = n if self.mask is None else float(np.sum(self.mask))
        return np.array([count * (lo <= 0 < hi) for lo, hi in self.ranges], float)


def _matmul_last(X, Y):
    """X @ Y where one of them has a trailing statistic axis (n x n x m)."""
    if X.ndim == 3:                      # matmul per statistic (BLAS), not einsum
        return np.moveaxis(np.moveaxis(X, -1, 0) @ Y, 0, -1)
    return np.moveaxis(X @ np.moveaxis(Y, -1, 0), 0, -1)


class SharedPartners(Term):
    """Statistics over dyads (a, b) of a function of their shared partners S_ab:
    esp (ties), dsp (all dyads) or nsp (dyads without a tie). f(s) gives the
    statistics (one per entry of the last axis). Directed partner types (Butts 2008),
    for an ordered pair (i, j), a partner k with: OTP i->k->j, ITP j->k->i,
    OSP i->k and j->k, ISP k->i and k->j; directed dyads are ordered pairs."""

    def __init__(self, names, items, f, kind="OTP"):
        super().__init__(names)
        self.items, self.f, self.kind = items, f, kind

    def _w(self, y):
        return {"esp": y, "dsp": np.ones_like(y), "nsp": 1 - y}[self.items]

    @property
    def _self(self):                     # the dyad i, j itself joins (esp) or leaves (nsp) the items
        return {"esp": 1, "dsp": 0, "nsp": -1}[self.items]

    def _S(self, A, directed):
        kind = self.kind if directed else "OTP"
        return {"OTP": A @ A, "ITP": (A @ A).T, "OSP": A @ A.T, "ISP": A.T @ A}[kind]

    def _spread(self, A, G, directed):
        """Sum of G over the dyads that gain a partner when the tie i->j is added."""
        if not directed:                 # {i, b}, b a neighbour of j; {j, b}, b a neighbour of i
            return _matmul_last(G, A) + _matmul_last(A, G)
        if self.kind == "OTP":           # (i, b) with j->b; (a, j) with a->i
            return _matmul_last(G, A.T) + _matmul_last(A.T, G)
        if self.kind == "ITP":           # (a, i) with j->a; (j, b) with b->i
            return (_matmul_last(A, G) + _matmul_last(G, A)).transpose(1, 0, 2)
        H = G + G.transpose(1, 0, 2)
        if self.kind == "OSP":           # (i, b) and (b, i) with b->j
            return _matmul_last(H, A)
        return _matmul_last(A, H)        # ISP: (j, b) and (b, j) with i->b

    def all(self, A, directed):
        S = self._S(A, directed)
        F = self.f(S)
        out = self._self * F
        n = len(A)

        def gain(S):                     # what one more partner of each dyad adds
            G = self._w(A)[..., None] * (self.f(S + 1) - self.f(S))
            G[np.arange(n), np.arange(n)] = 0
            return G
        # with the tie i->j there, the dyads it gives a partner already count it: one fewer without it
        return out + np.where(A[..., None] > 0, self._spread(A, gain(S - 1), directed),
                              self._spread(A, gain(S), directed))

    def _pairs(self, A, i, j, directed):
        """The dyads (a, b) that gain a partner when i->j is added, and their partners now."""
        if not directed:
            b1, b2 = np.flatnonzero(A[j]), np.flatnonzero(A[i])
            b1, b2 = b1[b1 != i], b2[b2 != j]
            a = np.concatenate([np.full(len(b1), i), np.full(len(b2), j)])
            b = np.concatenate([b1, b2])
            return a, b, (A[a] * A[b]).sum(1)
        kind = self.kind
        if kind in ("OTP", "ITP"):
            x, y = (np.flatnonzero(A[j]), np.flatnonzero(A[:, i]))
            x, y = x[x != i], y[y != j]
            if kind == "OTP":            # (i, x) and (y, j)
                a = np.concatenate([np.full(len(x), i), y])
                b = np.concatenate([x, np.full(len(y), j)])
            else:                        # (x, i) and (j, y)
                a = np.concatenate([x, np.full(len(y), j)])
                b = np.concatenate([np.full(len(x), i), y])
            s = (A[a] * A[:, b].T).sum(1) if kind == "OTP" else (A[b] * A[:, a].T).sum(1)
            return a, b, s
        x = np.flatnonzero(A[:, j]) if kind == "OSP" else np.flatnonzero(A[i])
        x = x[x != (i if kind == "OSP" else j)]
        c = i if kind == "OSP" else j
        a = np.concatenate([np.full(len(x), c), x])
        b = np.concatenate([x, np.full(len(x), c)])
        s = (A[a] * A[b]).sum(1) if kind == "OSP" else (A[:, a] * A[:, b]).sum(0)
        return a, b, s

    def one(self, A, i, j, directed):
        s_ij = self._pair_s(A, i, j, directed)
        out = self._self * self.f(np.array(s_ij, float))
        a, b, s = self._pairs(A, i, j, directed)
        if len(a):
            out = out + (self._w(A[a, b])[:, None] * (self.f(s + 1.0) - self.f(s.astype(float)))).sum(0)
        return out

    def _pair_s(self, A, i, j, directed):
        kind = self.kind if directed else "OTP"
        return {"OTP": A[i] @ A[:, j], "ITP": A[j] @ A[:, i], "OSP": A[i] @ A[j], "ISP": A[:, i] @ A[:, j]}[kind]

    def fast(self, G):
        """one() from bit rows: the dyads that gain a partner are those of _pairs, as
        (c, b) or (b, c) for b in a candidate set, kept to ties (esp) or non-ties (nsp)."""
        F = np.atleast_2d(np.asarray(self.f(np.arange(G.n + 2, dtype=float)), float).T).T
        dF, F = (F[1:] - F[:-1]).tolist(), F.tolist()
        o, n_ = G.out, G.inn
        kind = self.kind if G.directed else "OTP"
        own, items, m = self._self, self.items, len(F[0])
        sp = {"OTP": lambda a, b: (o[a] & n_[b]).bit_count(), "ITP": lambda a, b: (o[b] & n_[a]).bit_count(),
              "OSP": lambda a, b: (o[a] & o[b]).bit_count(), "ISP": lambda a, b: (n_[a] & n_[b]).bit_count()}[kind]

        def groups(i, j):                    # (candidates, c, pairs are (c, b) rather than (b, c))
            if kind == "OTP":
                return (o[j] & ~(1 << i), i, True), (n_[i] & ~(1 << j), j, False)
            if kind == "ITP":
                return (o[j] & ~(1 << i), i, False), (n_[i] & ~(1 << j), j, True)
            x = n_[j] & ~(1 << i) if kind == "OSP" else o[i] & ~(1 << j)
            c = i if kind == "OSP" else j
            return (x, c, True), (x, c, False)

        def ch(i, j):
            s = []
            for cand, c, first in groups(i, j):
                if items != "dsp":           # the dyad (c, b) or (b, c) must be tied (esp) or not (nsp)
                    tied = o[c] if first else n_[c]
                    cand = cand & (tied if items == "esp" else ~tied)
                s += [sp(c, b) if first else sp(b, c) for b in _bits_of(cand)]
            base = F[sp(i, j)]
            if m == 1:
                return [own * base[0] + sum(dF[x][0] for x in s)]
            out = [own * v for v in base]
            for x in s:
                out = [a + b for a, b in zip(out, dF[x])]
            return out
        return ch


def _sp_counts(ks):
    ks = np.asarray(ks, float)
    return lambda s: (np.asarray(s)[..., None] == ks).astype(float)


def _sp_gw(a):
    r = 1 - math.exp(-a)
    return lambda s: (math.exp(a) * (1 - r ** s))[..., None]


def GWESP(names, decay, kind="OTP"):
    """Geometrically weighted edgewise shared partners, fixed decay (directed: OTP by default)."""
    return SharedPartners(names, "esp", _sp_gw(decay), kind)


class TwoPaths(Term):
    """Directed two-paths i->j->k with i != k: all (m2star), closed by i->k (transitive)
    or not (intransitive). statnet's transitive and intransitive count these two-paths
    (checked against ergm 4.12), though its help describes them as triad types."""

    def __init__(self, names, closed=None):
        super().__init__(names)
        self.closed = closed

    def all(self, A, directed):
        m2 = A.sum(1)[None, :] + A.sum(0)[:, None] - 2 * A.T
        tt = TTriple.all(self, A, directed)[..., 0]
        return (m2 if self.closed is None else tt if self.closed else m2 - tt)[..., None]

    def one(self, A, i, j, directed):
        m2 = A[j].sum() + A[:, i].sum() - 2 * A[j, i]
        tt = TTriple.one(self, A, i, j, directed)[0]
        return np.array([m2 if self.closed is None else tt if self.closed else m2 - tt], float)

    def fast(self, G):
        o, n_, tt = G.out, G.inn, TTriple.fast(self, G)

        def ch(i, j):
            m2 = o[j].bit_count() + n_[i].bit_count() - 2 * (o[j] >> i & 1)
            t = tt(i, j)[0] if self.closed is not None else 0
            return [float(m2 if self.closed is None else t if self.closed else m2 - t)]
        return ch


class ClosedTies(Term):
    """transitiveties: ties i->j with a two-path i->k->j; cyclicalties: ties i->j with a
    two-path j->k->i (undirected: ties in a triangle, both). Adding i->j counts it (if it
    closes such a path) and every tie it newly closes: i->b and a->j (transitive) or j->b
    and a->i (cyclical), each only if no other two-path closed it."""

    def __init__(self, names, cyclical):
        super().__init__(names)
        self.cyclical = cyclical

    def all(self, A, directed):
        cyc = self.cyclical and directed
        P = A @ A
        own = (P.T if cyc else P) > 0
        out = own.astype(float)
        for k, off in ((0, 1 - A), (1, A)):            # two-paths now, less the one through i->j if it's there
            if cyc:                                   # ties j->b closed by b->i->j; ties b->i by i->j->b
                W = (P == k) * A.T
                c = A.T @ W + W @ A.T
            else:                                     # ties i->b closed by i->j->b; ties a->j by a->i->j
                W = (P == k) * A
                c = W @ A.T + A.T @ W
            out += off * c
        return out[..., None]

    def one(self, A, i, j, directed):
        a = A[i, j]                                   # the two-paths through i->j itself, if it's there
        r, c = A[i] @ A, A @ A[:, j]                  # two-paths from i, and into j
        if self.cyclical and directed:                # b with j->b->i: ties j->b (b->i->j), b->i (i->j->b)
            m = (A[j] * A[:, i]) > 0
            return np.array([float(A[j] @ A[:, i] > 0) + np.count_nonzero(m & (c == a))
                             + np.count_nonzero(m & (r == a))])
        return np.array([float(r[j] > 0) + np.count_nonzero((A[i] * A[j] > 0) & (r == a))
                         + np.count_nonzero((A[:, i] * A[:, j] > 0) & (c == a))])

    def fast(self, G):                                # ties with a two-path: esp with f(s) = [s > 0]
        kind = "ITP" if self.cyclical and G.directed else "OTP"
        return SharedPartners(self.names, "esp", lambda s: (np.asarray(s) > 0)[..., None] * 1.0, kind).fast(G)


def _triad_type(code):
    """The triad type (0..15, in the order of TRIAD_TYPES) of three nodes 0, 1, 2 whose
    arcs are the bits of code: 0->1, 1->0, 0->2, 2->0, 1->2, 2->1 (Holland & Leinhardt)."""
    arcs = [(0, 1), (1, 0), (0, 2), (2, 0), (1, 2), (2, 1)]
    E = {arcs[b] for b in range(6) if code >> b & 1}
    m = sum((a, b) in E and (b, a) in E for a, b in [(0, 1), (0, 2), (1, 2)])
    asym = sum(((a, b) in E) != ((b, a) in E) for a, b in [(0, 1), (0, 2), (1, 2)])
    out = [sum((v, u) in E for u in range(3) if u != v) for v in range(3)]
    inn = [sum((u, v) in E for u in range(3) if u != v) for v in range(3)]
    plain = {(0, 0): "003", (0, 1): "012", (1, 0): "102", (2, 0): "201", (2, 1): "210", (3, 0): "300"}
    if (m, asym) in plain:
        t = plain[(m, asym)]
    elif (m, asym) == (0, 2):
        t = "021D" if 2 in out else "021U" if 2 in inn else "021C"
    elif (m, asym) == (1, 1):            # the asymmetric arc points into the mutual pair: D
        t = "111D" if max(inn) == 2 and max(out) == 1 else "111U"
    elif (m, asym) == (0, 3):
        t = "030T" if 2 in out else "030C"
    else:                                # (1, 2): the third node sends both (D), receives both (U)
        lone = next(v for v in range(3) if out[v] + inn[v] == 2)
        t = "120D" if out[lone] == 2 else "120U" if inn[lone] == 2 else "120C"
    return TRIAD_TYPES.index(t)


TRIAD_TYPES = ["003", "012", "102", "021D", "021U", "021C", "111D", "111U", "030T", "030C", "201", "120D", "120U",
               "120C", "210", "300"]
_TRIAD = np.array([_triad_type(c) for c in range(64)])


class Triads(Term):
    """Weighted counts of triad types: W[t] gives the statistics of one triad of type t
    (directed: the 16 types; undirected: 0 to 3 ties). The change of a tie i->j is the
    sum over third nodes k of W[type after] - W[type before]."""

    def __init__(self, names, W):
        super().__init__(names)
        self.W = np.asarray(W, float)

    def _codes(self, A, i, js, directed):
        """For the dyads (i, j) of js, the triad codes with each k (rows: j, columns: k), tie i->j off."""
        if not directed:
            return (A[i][None, :] + A[js]).astype(int)     # ties i-k and j-k
        return (A[js, i][:, None] * 2 + A[i][None, :] * 4 + A[:, i][None, :] * 8 + A[js] * 16
                + A[:, js].T * 32).astype(int)

    def _change(self, A, i, js, directed):
        c = self._codes(A, i, js, directed)
        before, after = (c, c + 1) if not directed else (_TRIAD[c], _TRIAD[c + 1])
        D = self.W[after] - self.W[before]                # rows j, columns k, statistics
        D[:, i] = 0
        D[np.arange(len(js)), js] = 0
        return D.sum(1)

    def all(self, A, directed):
        n = len(A)
        out = np.zeros((n, n, self.W.shape[1]))
        for i in range(n):
            check_time()
            out[i] = self._change(A, i, np.arange(n), directed)   # the codes leave out i->j itself
            out[i, i] = 0
        return out

    def one(self, A, i, j, directed):
        return self._change(A, i, np.array([j]), directed)[0]


class Cycles(Term):
    """cycle(k): simple cycles of length k. A new tie i->j closes one for each simple
    path of length k - 1 from j back to i (undirected: from i to j)."""

    def __init__(self, names, ks):
        super().__init__(names)
        self.ks = ks

    def _paths(self, nbrs, s, n):
        """counts[L][t]: simple paths of length L from s to t, for L up to the longest k - 1."""
        top = max(self.ks) - 1
        counts = np.zeros((top + 1, n))
        on = [False] * n
        on[s] = True

        def walk(v, depth):
            counts[depth, v] += 1
            if depth == top:
                return
            for w in nbrs[v]:
                if not on[w]:
                    on[w] = True
                    walk(w, depth + 1)
                    on[w] = False
        walk(s, 0)
        return counts[[k - 1 for k in self.ks]]

    def all(self, A, directed):
        n = len(A)
        nbrs = [np.flatnonzero(A[v]).tolist() for v in range(n)]
        out = np.zeros((n, n, len(self.ks)))
        for s in range(n):
            check_time()
            P = self._paths(nbrs, s, n)        # paths from s; a path from j to i never uses i->j itself
            if directed:
                out[:, s] = P.T                # tie i->s: paths from s to i
            else:
                out[s] = P.T
        return out

    def one(self, A, i, j, directed):
        n = len(A)
        nbrs = [np.flatnonzero(A[v]).tolist() for v in range(n)]
        return self._paths(nbrs, j, n)[:, i]


class DyadCov(Term):
    """dyadcov(x) on a directed network: x (upper triangle) summed over mutual dyads,
    and over dyads with only the tie from the higher-numbered node (utri) or only the
    tie from the lower-numbered one (ltri), as statnet's numbers have it."""

    def __init__(self, names, X):
        super().__init__(names)
        self.U = np.triu(X, 1) + np.triu(X, 1).T

    def all(self, A, directed):
        R = A.T
        up = np.triu(np.ones_like(A), 1)
        low = up.T
        return np.stack([self.U * R, self.U * ((1 - R) * low - R * up), self.U * ((1 - R) * up - R * low)], -1)

    def one(self, A, i, j, directed):
        u, r = self.U[i, j], A[j, i]
        if r:
            return np.array([u, -u if i < j else 0, -u if i > j else 0])
        return np.array([0, u if i > j else 0, u if i < j else 0])


class Reciprocated(Term):
    """mutual(by=field): each node of a mutual dyad counted under its value (Z: n x k
    indicators, one statistic per value), as statnet's."""

    def __init__(self, names, Z):
        super().__init__(names)
        self.W = Z[:, None, :] + Z[None, :, :]

    def all(self, A, directed):
        return A.T[..., None] * self.W

    def one(self, A, i, j, directed):
        return A[j, i] * self.W[i, j]


class BNodeMatch(Term):
    """b1nodematch / b2nodematch(field, beta=) on a two-mode network (Bomiriya et al. 2014):
    half the sum, over every node k of the other mode and each neighbour i of k, of the
    number of k's other neighbours with i's value, raised to beta (beta=1: the two-paths
    between nodes of the same value). S: same value and both in the mode, no diagonal."""

    def __init__(self, names, S, member, beta):
        super().__init__(names)
        self.S, self.member, self.beta = S, member, beta

    def _f(self, c):
        b = self.beta
        return 0.5 * (c ** b + c * (c ** b - np.maximum(c - 1, 0) ** b))

    def all(self, A, directed):
        D = self._f(self.S @ A) * (self.member[:, None] & ~self.member[None, :])     # (member, other) dyads
        return (D + D.T)[..., None]

    def one(self, A, i, j, directed):
        m, c = (i, j) if self.member[i] else (j, i)
        if not self.member[m] or self.member[c]:
            return np.zeros(1)
        return np.array([self._f(float(self.S[m] @ A[:, c]))])

    def fast(self, G):
        same = [int.from_bytes(np.packbits(r > 0, bitorder="little").tobytes(), "little") for r in self.S]
        mem, out, f = self.member.tolist(), G.out, self._f

        def change(i, j):
            m, c = (i, j) if mem[i] else (j, i)
            return [f(float((same[m] & out[c]).bit_count()))] if mem[m] and not mem[c] else [0.0]
        return change


class PairSP(SharedPartners):
    """Shared partners counted over some pairs only (P: n x n, 0/1): gwb1nsp / gwb2nsp, a
    two-mode network's pairs within one mode."""

    def __init__(self, names, f, P):
        super().__init__(names, "dsp", f)
        self.P = P

    def _w(self, y):
        return self.P

    def one(self, A, i, j, directed):
        a, b, s = self._pairs(A, i, j, directed)
        if not len(a):
            return np.zeros(len(self.names))
        return (self.P[a, b][:, None] * (self.f(s + 1.0) - self.f(s.astype(float)))).sum(0)

    fast = Term.fast


class Asymmetric(Term):
    """Dyads with exactly one of i->j, j->i."""

    def all(self, A, directed):
        return (1 - 2 * (A.T if directed else np.zeros_like(A)))[..., None]

    def one(self, A, i, j, directed):
        return np.array([1 - 2 * A[j, i]])


class Dyadic(Term):
    """Terms that depend only on the two nodes' fields (dyad-independent)."""
    dependent = False

    def __init__(self, names, matrix):
        super().__init__(names)
        self.M = matrix                       # n x n x k

    def all(self, A, directed):
        return self.M

    def one(self, A, i, j, directed):
        return self.M[i, j]


class Stacked(Term):
    """Several terms as one (degree(k, by=field): one Degree per value)."""

    def __init__(self, parts):
        super().__init__([nm for t in parts for nm in t.names])
        self.parts = parts
        self.dependent = any(t.dependent for t in parts)

    def all(self, A, directed):
        return np.concatenate([t.all(A, directed) for t in self.parts], -1)

    def one(self, A, i, j, directed):
        return np.concatenate([np.atleast_1d(t.one(A, i, j, directed)) for t in self.parts], -1)

    def fast(self, G):
        fs = [t.fast(G) for t in self.parts]
        if None in fs:
            return None
        return lambda i, j: [x for f in fs for x in f(i, j)]

    def empty(self, n):
        return np.concatenate([t.empty(n) for t in self.parts])


class UserTerm(Term):
    """A term from registerTerm: stat(A, *args, **kw) gives the statistic(s) of adjacency
    matrix A; change(A, i, j, *args, **kw), if given, the change when the tie i->j (and
    j->i, undirected) is added to A, which lacks it; otherwise that change is found by
    working out stat with and without the tie."""

    def __init__(self, names, stat, change, args, kw, n):
        super().__init__(names)
        self.stat, self.change, self.args, self.kw = stat, change, args, kw
        self.base_stats = self._call(stat, np.zeros((n, n)))

    def _call(self, fn, A, *ij):
        try:
            v = fn(A, *ij, *self.args, **self.kw)
        except GuessError:
            raise
        except Exception as e:
            raise GuessError(f"{self.names[0]}: {getattr(fn, '__name__', 'the function')} failed: "
                             f"{type(e).__name__}: {e}") from None
        out = np.atleast_1d(np.asarray(v, float)).ravel()
        if hasattr(self, "base_stats") and len(out) != len(self.base_stats):
            raise GuessError(f"{self.names[0]} gave {len(out)} numbers, not {len(self.base_stats)}")
        return out

    def empty(self, n):
        return self.base_stats

    def all(self, A, directed):
        # shortcut: n^2 calls of one(); vectorize (or let registerTerm take an all=) if big graphs need it
        n = len(A)
        out = np.zeros((n, n, len(self.names)))
        for i in range(n):
            check_time()
            for j in range(n) if directed else range(i + 1, n):
                if i != j:
                    out[i, j] = self.one(A, i, j, directed)
                    if not directed:
                        out[j, i] = out[i, j]
        return out

    def one(self, A, i, j, directed):
        old = A[i, j], A[j, i]
        try:
            A[i, j] = 0
            if not directed:
                A[j, i] = 0
            if self.change is not None:
                return self._call(self.change, A, i, j)
            before = self._call(self.stat, A)
            A[i, j] = 1
            if not directed:
                A[j, i] = 1
            return self._call(self.stat, A) - before
        finally:
            A[i, j], A[j, i] = old


USER_TERMS = {}       # name -> (stat, change); registerTerm fills it


class Curved(Term):
    """A curved term with its decay estimated (Hunter & Handcock 2006): the statistics
    are counts c_k, k = 1..K (edgewise shared partners, or nodes of degree k), and the
    coefficients (theta, decay) weight them theta e^decay (1 - (1 - e^-decay)^k), the
    geometric weights of gwesp and gwdegree."""

    def __init__(self, label, base, decay):
        super().__init__(base.names)
        self.base, self.decay = base, decay
        self.dependent = base.dependent
        self.label = label
        self.k = np.arange(1, len(base.names) + 1, dtype=float)

    @property
    def coef_names(self):
        return [self.label, self.label + ".decay"]

    def all(self, A, directed):
        return self.base.all(A, directed)

    def one(self, A, i, j, directed):
        return self.base.one(A, i, j, directed)

    def fast(self, G):
        return self.base.fast(G)

    def _w(self, d):
        d = min(d, 30.0)
        r = 1 - math.exp(-d)
        return math.exp(d) * (1 - r ** self.k), r

    def eta(self, p):
        return p[0] * self._w(p[1])[0]

    def jac(self, p):
        w, r = self._w(p[1])
        dw = w - self.k * r ** (self.k - 1)              # d/d decay of e^d (1 - r^k), r = 1 - e^-d
        return np.stack([w, p[0] * dw if np.isfinite(p[0]) else 0 * dw], 1)


class Op(Term):
    """A tergm operator on a term for a transition y0 -> y1, y1 the network that varies
    (Krivitsky & Handcock 2014; tergm 4's operators): Form counts the term on y0 | y1,
    Persist on y0 & y1, Diss minus Persist, Cross on y1, Change on y0 xor y1. With y0
    None the problem's network already is the one counted (the separable fits, where
    Form varies the dyads y0 lacks and Persist those it has), so only Diss's sign applies."""

    def __init__(self, kind, base, y0=None):
        super().__init__([f"{kind}~{nm}" for nm in base.names])
        self.kind, self.base, self.y0 = kind, base, y0
        self.dependent, self.offset = base.dependent, base.offset
        self.sign = -1.0 if kind == "Diss" else 1.0

    def _net(self, A):
        """The network the term counts, and the weight (per dyad, or one number) by which a
        tie added to y1 moves its statistics: 0 where it doesn't change that network."""
        y0, k = self.y0, self.kind
        if y0 is None or k == "Cross":
            return A, self.sign
        if k == "Form":
            return np.maximum(y0, A), 1.0 - y0
        if k == "Change":                       # adding a tie y0 has takes one away from the changes
            return np.abs(A - y0), 1.0 - 2 * y0
        return np.minimum(y0, A), self.sign * y0

    def all(self, A, directed):
        N, w = self._net(A)
        return self.base.all(N, directed) * (w[..., None] if np.ndim(w) else w)

    # shortcut: the counted network is rebuilt for every toggle (n^2); keep it updated if big networks are slow
    def one(self, A, i, j, directed):
        if self.y0 is None or self.kind == "Cross":
            out = self.base.one(A, i, j, directed)
            return -out if self.kind == "Diss" else out
        N, w = self._net(A)
        if not w[i, j]:
            return np.zeros(len(self.names))
        if self.kind == "Change":               # N has y0's tie at i, j: count from without it
            N[i, j] = 0
            if not directed:
                N[j, i] = 0
        return w[i, j] * self.base.one(N, i, j, directed)


def op_term(kind, t, y0=None):
    """t under a tergm operator; a curved term keeps its decay outside the operator."""
    if isinstance(t, Curved):
        return Curved(f"{kind}~{t.label}", Op(kind, t.base, y0), t.decay)
    return Op(kind, t, y0)


def op_kind(t):
    return (t.base if isinstance(t, Curved) else t).kind


def tergm_ops(formula, plain=None):
    """[(operator, its formula)] of a tergm formula, Form(...) + Persist(...); with plain,
    a term outside the operators is counted on y1 under that name (monitor=)."""
    out = []
    for t in as_formula(formula):
        if t.name in TERGM_OPS and len(t.args) == 1 and not t.kw:
            out.append((t.name, as_formula(t.args[0])))
        elif plain is not None:
            out.append((plain, Formula([t])))
        else:
            raise GuessError(f"a tergm formula joins operators, e.g. Form(edges + mutual) + Persist(edges) "
                             f"(also Diss, Cross, Change); {t!r} isn't one")
    return out


SEPARABLE = ("Form", "Persist", "Diss")


# ---- ERGM generating processes (Butts 2023) ---------------------------------------------
# Continuous-time Markov chains that toggle one dyad at a time and have a known ERGM as
# their equilibrium; the rates follow ergmgp's documentation (Butts 2023, Table 1).

EGP_PROCESSES = ("LERGM", "CRSAOM", "CI", "DS", "CTERGM")


def egp_log_rates(process, D, on, e_, q, form=None, diss=None):
    """The log hazard of toggling each dyad. D: the change statistics of adding each dyad's
    tie (dyads x k), on: which dyads are tied, e_ the statistics' weights, q the network's
    potential. form (a mask of the statistics): a continuum STERGM, Form's statistics for
    absent ties and the rest for present ones; diss: a CDCSTERGM's log dissolution rate
    (formation gains it too, so the equilibrium is the formula's ERGM)."""
    if form is not None:
        return np.where(on, -_lin(D[:, ~form], e_[~form]), _lin(D[:, form], e_[form]))
    d = _lin(D, e_)                                   # a -inf statistic forbids the toggles that change it
    d = np.where(on, -d, d)                           # q(b) - q(a): the potential the toggle gains
    if diss is not None:
        return np.where(on, diss, d + diss)
    if process == "LERGM":
        return -np.logaddexp(0, -d)
    if process == "CRSAOM":
        return q + d
    if process == "CI":
        return np.minimum(d, 0)
    if process == "DS":
        return np.full(d.shape, -q - math.log(len(d)))
    return d                                          # CTERGM


def egp_run(rates, terms, A, s, e_, directed, rng, until, by_time, marks, record=False, free=None):
    """One trajectory from network A (statistics s): the next toggle comes after an
    exponential wait at the total rate, picked in proportion to its rate (Gillespie).
    rates(D, on, q) gives the log hazards; until: the end time (by_time) or event count;
    marks: checkpoint times or counts, ascending. Returns ([(time, events, network,
    statistics)] at each mark, [(time, i, j)] toggles if record, end time, whether it stopped
    because no dyad could toggle (every rate 0)). free: the
    dyads that may toggle (a two-mode network's), default all."""
    A, s = A.copy(), np.array(s, float)
    n = len(A)
    ii, jj = np.nonzero((~np.eye(n, dtype=bool) if directed else np.triu(np.ones((n, n), bool), 1))
                        & (True if free is None else free))
    dep = any(t.dependent for t in terms)

    def change():
        return np.concatenate([t.all(A, directed) for t in terms], -1)[ii, jj]
    # shortcut: dependent terms recompute all change statistics per toggle; update locally if big runs are slow
    D = change()
    t, k, m, out, log = 0.0, 0, 0, [], []
    while True:
        if k % 2000 == 0:
            check_time()
        L = rates(D, A[ii, jj] > 0, float(_lin(s[None, :], e_)[0]))
        top = L.max() if len(L) else -np.inf
        if top == np.inf:                             # a tie a -inf term forbids goes at once
            w, W = (L == np.inf).astype(float), 1.0
            nt = t
        else:
            w = np.exp(L - top) if np.isfinite(top) else np.zeros(len(L))
            W = w.sum()
            nt = t + rng.exponential() * math.exp(-top - math.log(W)) if W > 0 else math.inf
        while m < len(marks) and (marks[m] < nt if by_time else marks[m] <= k):
            out.append((float(marks[m]) if by_time else t, k, A.copy(), s.copy()))
            m += 1
        if (nt > until if by_time else k >= until) or not math.isfinite(nt):
            stuck = not math.isfinite(nt)
            break
        d = min(int(np.searchsorted(np.cumsum(w), rng.random() * W, side="right")), len(w) - 1)
        i, j = int(ii[d]), int(jj[d])
        on = A[i, j] > 0
        A[i, j] = 0.0 if on else 1.0
        if not directed:
            A[j, i] = A[i, j]
        s += -D[d] if on else D[d]
        t, k = nt, k + 1
        if record:
            log.append((t, i, j))
        if dep:
            D = change()
    return out, log, (float(until) if by_time else t), stuck


# ---- ergm's operator terms (ergm 4; Krivitsky, Hunter, Morris & Klumb 2023) ------------
# Each counts its inner term on another network made from A: F on the ties a dyad-level
# filter passes, Symmetrize on an undirected version of a directed A, S on an induced (or
# bipartite) subgraph. A toggle changes that network at most at one dyad, so the change is
# the inner term's change there (0 where the toggle doesn't reach it).

def _wrapped(t, prefix, make):
    """make(t) with its statistics' names prefixed; a curved term keeps its decay outside."""
    if isinstance(t, Curved):
        return Curved(prefix + t.label, make(t.base), t.decay)
    return make(t)


class Filtered(Term):
    """F(term, filter): the term on the ties of the dyads where mask is 1."""

    def __init__(self, prefix, base, mask):
        super().__init__([prefix + nm for nm in base.names])
        self.base, self.M, self.dependent = base, mask.astype(float), base.dependent

    def all(self, A, directed):
        return self.base.all(A * self.M, directed) * self.M[..., None]

    # shortcut: the filtered network is rebuilt for every toggle (n^2); keep it updated if big networks are slow
    def one(self, A, i, j, directed):
        if not self.M[i, j]:
            return np.zeros(len(self.names))
        return self.base.one(A * self.M if self.dependent else A, i, j, directed)


SYMMETRIZE = ("weak", "strong", "upper", "lower")


class Symmetrized(Term):
    """Symmetrize(term, rule): the undirected term on i--j for i->j or j->i (weak), both
    (strong), i->j with i < j (upper) or with i > j (lower)."""

    def __init__(self, prefix, base, rule):
        super().__init__([prefix + nm for nm in base.names])
        self.base, self.rule, self.dependent = base, rule, base.dependent

    def _sym(self, A):
        r = self.rule
        if r in ("weak", "strong"):
            return (np.maximum if r == "weak" else np.minimum)(A, A.T)
        U = np.triu(A, 1) if r == "upper" else np.tril(A, -1)
        return U + U.T

    def _reaches(self, A, i, j):
        """Whether i->j alone decides the undirected tie i--j."""
        r = self.rule
        return (A[j, i] == 0 if r == "weak" else A[j, i] == 1 if r == "strong" else (i < j) == (r == "upper"))

    def all(self, A, directed):
        n = len(A)
        w = {"weak": 1 - A.T, "strong": A.T, "upper": np.triu(np.ones((n, n)), 1),
             "lower": np.tril(np.ones((n, n)), -1)}[self.rule]
        return self.base.all(self._sym(A), False) * w[..., None]

    def one(self, A, i, j, directed):
        if not self._reaches(A, i, j):
            return np.zeros(len(self.names))
        return self.base.one(self._sym(A) if self.dependent else A, i, j, False)


class Sub(Term):
    """S(term, nodes) / S(term, tails, heads): the term on the subgraph induced by idx, or
    on the bipartite network of ties from the first nt nodes of idx to the rest."""

    def __init__(self, prefix, base, idx, nt, n):
        super().__init__([prefix + nm for nm in base.names])
        self.base, self.idx, self.nt, self.dependent = base, idx, nt, base.dependent
        self.pos = np.full(n, -1)
        self.pos[idx] = np.arange(len(idx))

    def empty(self, n):
        return self.base.empty(len(self.idx))

    def _sub(self, A):
        if self.nt is None:
            return A[np.ix_(self.idx, self.idx)]
        T, H, nt = self.idx[:self.nt], self.idx[self.nt:], self.nt
        B = np.zeros((len(self.idx),) * 2)
        B[:nt, nt:] = A[np.ix_(T, H)]
        B[nt:, :nt] = B[:nt, nt:].T
        return B

    def all(self, A, directed):
        C = self.base.all(self._sub(A), directed and self.nt is None)
        out = np.zeros(A.shape + (C.shape[-1],))
        if self.nt is None:
            out[np.ix_(self.idx, self.idx)] = C
            return out
        T, H, nt = self.idx[:self.nt], self.idx[self.nt:], self.nt
        out[np.ix_(T, H)] = C[:nt, nt:]
        if not directed:
            out[np.ix_(H, T)] = C[nt:, :nt]
        return out

    def one(self, A, i, j, directed):
        a, b, nt = self.pos[i], self.pos[j], self.nt
        if nt is not None and not directed and b < nt <= a:
            a, b = b, a
        if a < 0 or b < 0 or (nt is not None and not a < nt <= b):     # outside, or not a tail--head tie
            return np.zeros(len(self.names))
        return self.base.one(self._sub(A), a, b, directed and self.nt is None)


class Summed(Term):
    """Sum(formulas, label, weights=): W @ the terms' statistics, a statistic per row of W."""

    def __init__(self, names, bases, W):
        super().__init__(names)
        self.bases, self.W = bases, W
        self.dependent = any(b.dependent for b in bases)

    def all(self, A, directed):
        return np.concatenate([b.all(A, directed) for b in self.bases], -1) @ self.W.T

    def one(self, A, i, j, directed):
        return np.concatenate([b.one(A, i, j, directed) for b in self.bases]) @ self.W.T

    def empty(self, n):
        return self.W @ np.concatenate([b.empty(n) for b in self.bases])


class Produced(Term):
    """Prod(formulas, label, powers=): prod_k s_k^W[r, k] of the terms' statistics s (at least 0),
    a statistic per row of W. Not additive over ties, so a change needs the network's own
    statistics: kept from the last call and moved by the few dyads changed since."""

    def __init__(self, names, bases, W):
        super().__init__(names)
        self.bases, self.W = bases, W
        self.dependent = True
        self._A = self._s = None

    def _p(self, s):
        with np.errstate(divide="ignore", invalid="ignore"):
            return np.prod(np.power(s[..., None, :], self.W), -1)

    def _one(self, A, i, j, directed):
        return np.concatenate([b.one(A, i, j, directed) for b in self.bases])

    def _stats(self, A, directed):
        """The bases' absolute statistics of A."""
        n = len(A)
        if self._A is None or self._A.shape != A.shape or np.count_nonzero(self._A != A) > 40:
            L, s = np.zeros_like(A, float), np.concatenate([b.empty(n) for b in self.bases])
        else:
            L, s = self._A.copy(), self._s.copy()
        diff = L != A
        ii, jj = np.nonzero(diff if directed else np.triu(diff | diff.T, 1))
        for i, j in zip(ii.tolist(), jj.tolist()):
            on = A[i, j] != 0
            L[i, j] = 0
            if not directed:
                L[j, i] = 0
            d = self._one(L, i, j, directed)
            s = s + d if on else s - d
            if on:
                L[i, j] = 1
                if not directed:
                    L[j, i] = 1
        self._A, self._s = L, s
        return s

    def all(self, A, directed):
        D = np.concatenate([b.all(A, directed) for b in self.bases], -1)
        s0 = self._stats(A, directed) - (A != 0)[..., None] * D           # each dyad's tie taken out
        return self._p(s0 + D) - self._p(s0)

    def one(self, A, i, j, directed):
        s = self._stats(A, directed)
        return self._p(s + self._one(A, i, j, directed)) - self._p(s)

    def empty(self, n):
        return self._p(np.concatenate([b.empty(n) for b in self.bases]))


OPERATORS = ("F", "S", "Symmetrize", "Sum", "Prod", ":")


def _operator_terms(t, graph, nodes, directed, values, relation, mode1):
    n, name = len(nodes), t.name
    Z = np.zeros((n, n))

    def inner(f, nodes_=nodes, directed_=directed, values_=values, relation_=relation, mode1_=mode1):
        return parse(f, graph, nodes_, directed_, values_, relation_, mode1_)

    def independent(terms, what):
        for x in terms:
            if x.dependent or isinstance(x, Curved):
                raise GuessError(f"{what} takes dyad-independent terms (nodematch, nodefactor, absdiff, edgecov, ...), "
                                 f"not {x.names[0]}")
        return np.concatenate([x.all(Z, directed) for x in terms], -1), [nm for x in terms for nm in x.names]

    if name == ":":
        (Ma, na), (Mb, nb) = (independent(inner(x), "an interaction a:b") for x in t.args)
        M = (Ma[..., None, :] * Mb[..., :, None]).reshape(n, n, -1)        # a's statistics vary fastest, as R
        return [Dyadic([f"{x}:{y}" for y in nb for x in na], M)]
    if name == "F":
        if len(t.args) != 2 or t.kw:
            raise GuessError("F takes terms and a filter, e.g. F(edges + mutual, absdiff(grade) < 1) "
                             "or F(triangle, not nodematch(group))")
        filt = t.args[1]
        ft = filt.args[0] if isinstance(filt, FTerm) and filt.name in FILTER_OPS else filt
        V, nm = independent(inner(ft), "F's filter")
        if V.shape[-1] != 1:
            raise GuessError(f"F's filter should have one statistic; {ft!r} has {len(nm)} ({', '.join(nm)})")
        V = V[..., 0]
        if filt is ft:                          # statnet: a filter without a comparison is term != 0
            mask = V != 0
        elif filt.name == "not":
            mask = V == 0
        else:
            x = filt.args[1]
            if not isinstance(x, (int, float)) or isinstance(x, bool):
                raise GuessError(f"F's filter compares with a number, not {x!r}")
            mask = {"==": V == x, "!=": V != x, "<": V < x, ">": V > x, "<=": V <= x, ">=": V >= x}[filt.name]
        return [_wrapped(b, f"F({filt!r})~", lambda b: Filtered(f"F({filt!r})~", b, mask)) for b in inner(t.args[0])]
    if name == "Symmetrize":
        rule = str(t.args[1]) if len(t.args) == 2 else "weak"
        if len(t.args) not in (1, 2) or t.kw or rule not in SYMMETRIZE:
            raise GuessError(f'Symmetrize takes terms and a rule, e.g. Symmetrize(edges, "strong"); rules: '
                             f'{", ".join(SYMMETRIZE)}')
        if not directed:
            raise GuessError("Symmetrize is for directed networks")
        p = f"Symmetrize({rule})~"
        return [_wrapped(b, p, lambda b: Symmetrized(p, b, rule)) for b in inner(t.args[0], directed_=False)]
    if name == "S":
        if len(t.args) not in (2, 3) or t.kw:
            raise GuessError('S takes terms and the nodes, e.g. S(edges + mutual, group == "Turks"), or the tails '
                             'and heads of a bipartite subgraph, S(cycle(4), group != "Turks", group == "Turks")')
        if mode1 is not None:
            raise GuessError("S isn't for two-mode networks")       # shortcut: one-mode only; add if asked
        sets = []
        for e in t.args[1:]:
            if not isinstance(e, Ref):
                raise GuessError(f'S: say which nodes with a field or an expression, e.g. group == "Turks", not {e!r}')
            sets.append(np.array([bool(x) for x in _node_values(values, Expr(e), False, n)]))
        tails, heads = sets[0], sets[-1]
        if (tails == heads).all():
            idx, nt = np.flatnonzero(tails), None
        elif not (tails & heads).any():
            idx, nt = np.concatenate([np.flatnonzero(tails), np.flatnonzero(heads)]), int(tails.sum())
        else:
            raise GuessError("S: the tails and the heads should be the same nodes or share none")
        sub_nodes = [nodes[k] for k in idx]

        def sub_values(nm, numeric):
            v = values(nm, numeric)
            return v[idx] if isinstance(v, np.ndarray) else [v[k] for k in idx]

        def sub_relation(x, attr):
            return np.asarray(relation(x, attr), float)[np.ix_(idx, idx)]
        m1 = None if nt is None else np.arange(len(idx)) < nt
        p = f"S({', '.join(map(repr, t.args[1:]))})~"
        terms = inner(t.args[0], sub_nodes, directed and nt is None, sub_values,
                      sub_relation if relation is not None else None, m1)
        return [_wrapped(b, p, lambda b: Sub(p, b, idx, nt, n)) for b in terms]
    return _combined(t, inner)


def _combined(t, inner):
    """Sum and Prod: formulas (one, or a list whose statistics combine elementwise) mapped by
    weights= (Sum) or powers= (Prod), as statnet's left-hand sides of the formulas."""
    prod = t.name == "Prod"
    kw, op = ("powers", "*") if prod else ("weights", "+")
    if len(t.args) not in (1, 2) or set(t.kw) - {kw}:
        raise GuessError(f'{t.name} takes terms and a label, e.g. {t.name}(edges + mutual, "EM"), '
                         f'{t.name}([edges + mutual, triangle + asymmetric], "x"), {kw}=[1, 2]')
    many = isinstance(t.args[0], list)
    forms = t.args[0] if many else [t.args[0]]
    groups = [inner(as_formula(f)) for f in forms]
    if any(isinstance(b, Curved) for bs in groups for b in bs):
        raise GuessError(f"{t.name}: give the curved terms a decay, e.g. gwesp(0.5)")
    sizes = [sum(len(b.names) for b in bs) for bs in groups]
    names = [nm for bs in groups for b in bs for nm in b.names]
    w = t.kw.get(kw)

    def matrix(x, k, what):
        """x as a matrix on k statistics: None the identity, a number times it, a list its
        diagonal (one per statistic), a list of lists itself."""
        if x is None or (isinstance(x, (int, float)) and not isinstance(x, bool)):
            return np.eye(k) * (1 if x is None else x)
        M = np.asarray(x, float)
        if M.ndim == 1 and len(M) == k:
            return np.diag(M)
        if M.ndim == 2 and M.shape[1] == k:
            return M
        raise GuessError(f"{t.name}: {what} {x!r} doesn't fit {k} statistics (a number, {k} numbers, "
                         f"or rows of {k})")
    if many:
        ws = [None] * len(forms) if w is None else w
        if not isinstance(ws, list) or len(ws) != len(forms):
            raise GuessError(f"{t.name}: with {len(forms)} formulas, {kw}= has one entry per formula")
        Ms = [matrix(x, k, kw) for x, k in zip(ws, sizes)]
        if len({M.shape[0] for M in Ms}) != 1:
            raise GuessError(f"{t.name}: the formulas give different numbers of statistics "
                             f"({', '.join(str(M.shape[0]) for M in Ms)})")
        W = np.hstack(Ms)
    else:
        k = sizes[0]
        preset = {"sum": 1, "prod": 1, "mean": 1 / k, "geomean": 1 / k}
        if isinstance(w, str):
            if w not in (("prod", "geomean") if prod else ("sum", "mean")):
                raise GuessError(f'{t.name}: {kw}= as a word is ' + ('"prod" or "geomean"' if prod else '"sum" or "mean"'))
            W = np.full((1, k), preset[w])
        elif w is None or (isinstance(w, list) and not any(isinstance(x, list) for x in w)):
            # one formula: one statistic (statnet's "sum" ~ / "prod" ~ formula); a list weighs each term
            W = np.ones((1, k)) if w is None else np.asarray(w, float)[None, :]
            if W.shape[1] != k:
                raise GuessError(f"{t.name}: {k} statistics but {W.shape[1]} {kw}")
        else:
            W = matrix(w, k, kw)
    label = t.args[1] if len(t.args) == 2 else None
    m = len(W)
    if isinstance(label, list):
        if len(label) != m:
            raise GuessError(f"{t.name}: {m} statistics but {len(label)} labels")
        labels = [str(x) for x in label]
    elif label is not None:
        labels = [str(label)] if m == 1 else [f"{label}{r + 1}" for r in range(m)]
    else:
        labels = [op.join(nm for nm, x in zip(names, row) if x) for row in W]
    return [(Produced if prod else Summed)([f"{t.name}~{x}" for x in labels], [b for bs in groups for b in bs], W)]


# ---- several networks and layers (ergm.multi) -------------------------------------------
# Both are one block-diagonal network, as ergm.multi represents them: networks= a node
# field naming each node's network (ties only within one), layers= an edge field whose
# values are the layers, layer k's copy of node i at row k*n + i (Krivitsky, Koehly &
# Marcum 2020; Krivitsky, Coletti & Hens 2023).

MULTI_TERMS = ("L", "CMBL", "mutualL", "twostarL", "N")


class Multi:
    """A model's layers (names; n nodes in each) or networks ([(name, node indices)])."""

    def __init__(self, field, layers=None, n=None, nets=None):
        self.field, self.layers, self.n, self.nets = field, layers, n, nets
        self.cuts = [slice(k * n, (k + 1) * n) for k in range(len(layers or ()))]

    def blocks(self, A):
        return [A[c, c] for c in self.cuts]


_LOGIC_OPS = {ast.BitOr: "|", ast.BitAnd: "&", ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/",
              ast.FloorDiv: "/", ast.Mod: "%%"}


def _layer_logic(x, multi):
    """One Layer Logic specification (ergm.multi's documentation): (label, f, k) with f(Y)
    the logical layer from the observed layers Y, and k the layer when it is one observed
    layer as is (else None). Layers are named by value (or "1", "2" in order); |, &, !
    (also ~ and not), xor, t(layer), arithmetic and comparisons combine them."""
    names = [str(v) for v in multi.layers]
    try:
        tree = ast.parse(x, mode="eval").body if isinstance(x, Ref) else ast.Constant(str(x))   # "1": a layer
    except SyntaxError:
        raise GuessError(f"can't read the layer {x!r}") from None

    def layer(nm):
        if nm in names:
            return names.index(nm)
        if nm.isdigit() and 1 <= int(nm) <= len(names):
            return int(nm) - 1
        raise GuessError(f"no layer {nm!r} (layers: {', '.join(names)})")

    def lab(t, parent=None):
        if isinstance(t, ast.Name):
            return t.id
        if isinstance(t, ast.Constant):
            return str(t.value)
        if isinstance(t, ast.UnaryOp):
            return ("-" if isinstance(t.op, ast.USub) else "!") + lab(t.operand, t)
        if isinstance(t, ast.Call):
            return f"{t.func.id}({','.join(lab(a) for a in t.args)})"
        if isinstance(t, ast.BinOp):
            s = f"{lab(t.left, t)}{_LOGIC_OPS[type(t.op)]}{lab(t.right, t)}"
        else:
            s = f"{lab(t.left, t)}{_CMP[type(t.ops[0])]}{lab(t.comparators[0], t)}"
        same = isinstance(parent, ast.BinOp) and isinstance(t, ast.BinOp) and type(parent.op) is type(t.op)
        return s if parent is None or same or isinstance(parent, ast.Call) else f"({s})"

    def ev(t, Y):
        if isinstance(t, ast.Name):
            return Y[layer(t.id)]
        if isinstance(t, ast.Constant):
            return Y[layer(t.value)] if isinstance(t.value, str) else t.value
        if isinstance(t, ast.UnaryOp):
            v = ev(t.operand, Y)
            return -v if isinstance(t.op, ast.USub) else (v == 0) * 1.0
        if isinstance(t, ast.BinOp) and type(t.op) in _LOGIC_OPS:
            a, b = ev(t.left, Y), ev(t.right, Y)
            op = type(t.op)
            if op in (ast.BitOr, ast.BitAnd):
                return ((a != 0) | (b != 0) if op is ast.BitOr else (a != 0) & (b != 0)) * 1.0
            return {ast.Add: np.add, ast.Sub: np.subtract, ast.Mult: np.multiply, ast.Div: np.floor_divide,
                    ast.FloorDiv: np.floor_divide, ast.Mod: np.mod}[op](a, b)     # integers, as ergm.multi
        if isinstance(t, ast.Compare) and len(t.ops) == 1 and type(t.ops[0]) in _CMP:
            a, b = ev(t.left, Y), ev(t.comparators[0], Y)
            return {"==": np.equal, "!=": np.not_equal, "<": np.less, ">": np.greater, "<=": np.less_equal,
                    ">=": np.greater_equal}[_CMP[type(t.ops[0])]](a, b) * 1.0
        if isinstance(t, ast.Call) and isinstance(t.func, ast.Name) and not t.keywords:
            fn, a = t.func.id, t.args
            if fn == "t" and len(a) == 1 and isinstance(a[0], (ast.Name, ast.Constant)):
                return ev(a[0], Y).T
            if fn == "xor" and len(a) == 2:
                return ((ev(a[0], Y) != 0) ^ (ev(a[1], Y) != 0)) * 1.0
            if fn in ("abs", "sign", "round") and len(a) >= 1:
                return {"abs": np.abs, "sign": np.sign, "round": lambda v: v}[fn](ev(a[0], Y))
        raise GuessError(f"can't read the layer {x!r}: layers combine with |, &, !, xor(a, b), t(a), "
                         "arithmetic and comparisons")

    def f(Y):
        Z = np.asarray(ev(tree, Y) != 0, float)
        if Z.ndim != 2:
            raise GuessError(f"{x!r} isn't a layer")
        np.fill_diagonal(Z, 0)
        return Z
    plain = layer(tree.id if isinstance(tree, ast.Name) else str(tree.value)) \
        if isinstance(tree, ast.Name) or (isinstance(tree, ast.Constant) and isinstance(tree.value, str)) else None
    f(multi.blocks(np.zeros((multi.n * len(names),) * 2)))           # unknown layers and syntax fail now
    return lab(tree), (f if plain is None else lambda Y: Y[plain]), plain


def _layer_specs(x, multi, least=1):
    """A layer or a list of them (c(a, b), [a, b]); None is every layer (statnet's ~.)."""
    if x is None or (x == "." and not isinstance(x, Ref)):
        return ".", [(str(v), None, k) for k, v in enumerate(multi.layers)]
    if isinstance(x, Expr) and re.match(r"^(c|list)\(.*\)$", x):
        x = [Expr(ast.unparse(a)) for a in ast.parse(x, mode="eval").body.args]
    if isinstance(x, list):
        specs = [_layer_logic(v, multi) for v in x]
        if len(specs) < least:
            raise GuessError(f"give {least} layers or more")
        return "(" + ",".join(s[0] for s in specs) + ")", specs
    s = _layer_logic(x, multi)
    return s[0], [s]


def _seq_change(base, Z0, Z1, directed):
    """base's change from logical layer Z0 to Z1, a tie at a time."""
    W, out = Z0.copy(), 0.0
    for a, b in np.argwhere(Z1 != Z0 if directed else np.triu(Z1 != Z0, 1)).tolist():
        on = Z1[a, b] > 0
        if not on:
            W[a, b] = 0
            if not directed:
                W[b, a] = 0
        ch = base.one(W, a, b, directed)
        out = out + ch if on else out - ch
        if on:
            W[a, b] = 1
            if not directed:
                W[b, a] = 1
    return out


class LayerTerm(Term):
    """A term of a multilayer network: L(terms, Ls) counts base on each logical layer of
    specs and sums them. A cross-layer term gives local(Z, i, j) instead: the part of its
    statistic that the dyad i, j of the logical layers Z touches (0 on empty layers)."""

    def __init__(self, names, multi, specs, base=None, local=None):
        super().__init__(names)
        self.multi, self.specs, self.base, self.local = multi, specs, base, local
        self.dependent = local is not None or base.dependent or any(k is None for _l, _f, k in specs)

    def empty(self, n):
        if self.base is None:
            return np.zeros(len(self.names))
        return len(self.specs) * self.base.empty(self.multi.n)

    def _toggled(self, A, I, J, directed, fn):
        """fn(the logical layers) without and with the tie I, J (A lacks it)."""
        before = fn(self.multi.blocks(A))
        A[I, J] = 1
        if not directed:
            A[J, I] = 1
        after = fn(self.multi.blocks(A))
        A[I, J] = 0
        if not directed:
            A[J, I] = 0
        return before, after

    def one(self, A, I, J, directed):
        n = self.multi.n
        l, i, j = I // n, I % n, J % n
        if self.local is not None:
            v0, v1 = self._toggled(A, I, J, directed,
                                   lambda Y: self.local([f(Y) for _lab, f, _k in self.specs], i, j))
            return np.atleast_1d(v1 - v0)
        out = np.zeros(len(self.names))
        Y = self.multi.blocks(A)
        free = not self.base.dependent            # then only the logical ties of i and j matter: their 2 x 2 block
        ix = ([[i], [j]], [i, j])
        Z0, Z1 = (self._toggled(A, I, J, directed, lambda Y_: [None if k is not None else f([y[ix] for y in Y_])
                                                              if free else f(Y_) for _l, f, k in self.specs])
                  if self.dependent else ([None] * len(self.specs),) * 2)
        for (_lab, f, k), z0, z1 in zip(self.specs, Z0, Z1):
            if k is not None:
                if k == l:
                    out = out + self.base.one(Y[l], i, j, directed)
            elif free:
                for a, b in np.argwhere(z1 != z0 if directed else np.triu(z1 != z0, 1)).tolist():
                    out = out + (z1[a, b] - z0[a, b]) * self.base.one(Y[l], (i, j)[a], (i, j)[b], directed)
            else:
                out = out + _seq_change(self.base, z0, z1, directed)
        return out

    def all(self, A, directed):
        n, out = self.multi.n, np.zeros(A.shape + (len(self.names),))
        if self.base is not None and all(k is not None for _l, _f, k in self.specs):
            for l, Y in enumerate(self.multi.blocks(A)):
                for _lab, _f, k in self.specs:
                    if k == l:
                        out[l * n:(l + 1) * n, l * n:(l + 1) * n] += self.base.all(Y, directed)
            return out
        # shortcut: a toggle at a time (layers x n^2 calls); give cross-layer terms their own all() if fits are slow
        B = A.copy()
        for l in range(len(self.multi.layers)):
            for i, j in zip(*np.nonzero(_pairs(n, directed))):
                I, J = l * n + i, l * n + j
                had = B[I, J]
                B[I, J] = 0
                if not directed:
                    B[J, I] = 0
                out[I, J] = self.one(B, I, J, directed)
                if not directed:
                    out[J, I] = out[I, J]
                B[I, J] = had
                if not directed:
                    B[J, I] = had
        return out


def _cmb(Z, i, j, directed):
    """CMBL's statistic on the dyads of i and j: log(E!(R-E)!/R!), E of the R layers tied."""
    R = len(Z)
    out = 0.0
    for a, b in ((i, j), (j, i)) if directed else ((i, j),):
        e = int(sum(z[a, b] for z in Z))
        out += math.lgamma(e + 1) + math.lgamma(R - e + 1) - math.lgamma(R + 1)
    return out


def _layer_terms(t, graph, nodes, directed, values, relation, mode1, multi):
    name = t.name
    if multi is None or multi.layers is None:
        raise GuessError(f"{name} is a multilayer term: ergm(..., layers=field) names the edge field whose values "
                         "are the layers")
    if name == "L":
        if not 1 <= len(t.args) <= 2 or set(t.kw) - {"Ls"} or (len(t.args) == 2 and "Ls" in t.kw):
            raise GuessError("L takes terms and layers, e.g. L(edges, friends), L(mutual, advice & friends), "
                             "L(edges, [advice, friends]) (summed), or L(edges) for every layer")
        label, specs = _layer_specs(t.args[1] if len(t.args) == 2 else t.kw.get("Ls") or None, multi)
        p = "" if t.kw.get("Ls") == "" else f"L({label})~"          # Ls="": a plain term, summed over layers
        return [_wrapped(b, p, lambda b: LayerTerm([p + nm for nm in b.names], multi, specs, base=b))
                for b in parse(t.args[0], graph, nodes, directed, values, relation, mode1)]
    if name == "CMBL":
        if len(t.args) > 1 or set(t.kw) - {"Ls"}:
            raise GuessError("CMBL takes the layers, e.g. CMBL([advice, friends]), or none for every layer")
        x = t.args[0] if t.args else t.kw.get("Ls")
        x = None if x == "." and not isinstance(x, Ref) else x
        _label, specs = _layer_specs(x, multi, 2)
        specs = [(lb, f or (lambda Y, k=k: Y[k]), k) for lb, f, k in specs]
        label = "~." if x is None else "list(" + ",".join("~" + s[0] for s in specs) + ")"
        return [LayerTerm([f"CMBL({label})"], multi, specs, local=lambda Z, i, j: _cmb(Z, i, j, directed))]
    x = t.args[0] if t.args else t.kw.get("Ls")
    if x is None:
        raise GuessError(f"{name} takes two layers, e.g. {name}([advice, friends])")
    _label, specs = _layer_specs(x, multi, 2)
    if len(specs) != 2:
        raise GuessError(f"{name} takes two layers, e.g. {name}([advice, friends])")
    a, b = specs[0][0], specs[1][0]
    if name == "mutualL":
        if not directed:
            raise GuessError("mutualL is for directed networks")
        if len(t.args) > 1 or set(t.kw) - {"Ls"}:
            # shortcut: no same=, diff=, by=, keep=; add them if asked
            raise GuessError("mutualL takes two layers, e.g. mutualL([advice, friends])")
        return [LayerTerm([f"L({a},{b})~mutual"], multi, specs,
                          local=lambda Z, i, j: Z[0][i, j] * Z[1][j, i] + Z[0][j, i] * Z[1][i, j])]
    typ = t.args[1] if len(t.args) > 1 else t.kw.get("type")
    distinct = t.kw.get("distinct", t.args[2] if len(t.args) > 2 else True)
    if len(t.args) > 3 or set(t.kw) - {"Ls", "type", "distinct"} or distinct not in (True, False):
        raise GuessError('twostarL takes two layers, a type and distinct=, e.g. twostarL([advice, friends], "out")')
    if directed and typ not in ("out", "in", "path"):
        raise GuessError('twostarL: type should be "out", "in" or "path" on directed networks')
    if not directed:
        typ = "out"
    d = 1.0 if distinct else 0.0

    def local(Z, i, j):
        # the two-stars centred on i and j (the only ones the dyad's ties are in)
        Z1, Z2 = Z
        if typ == "out":
            return sum(Z1[r].sum() * Z2[r].sum() - d * Z1[r] @ Z2[r] for r in (i, j))
        if typ == "in":
            return sum(Z1[:, r].sum() * Z2[:, r].sum() - d * Z1[:, r] @ Z2[:, r] for r in (i, j))
        return sum(Z1[:, r].sum() * Z2[r].sum() for r in (i, j)) - d * (Z1[j, i] * Z2[i, j] + Z1[i, j] * Z2[j, i])
    arrow = {"out": "<>", "in": "><", "path": ">>"}[typ] if directed else "--"
    return [LayerTerm([f"twostarL({a}{arrow}{b}{',distinct' if distinct else ''})"], multi, specs, local=local)]


class PerNetwork(Term):
    """N(terms, lm): each network's statistics times its row X[k] of network covariates
    (an lm-style model matrix), every statistic with every covariate, summed over networks.
    parts[k]: the terms on network k, whose nodes are nets[k]."""

    def __init__(self, names, parts, X, nets, n):
        super().__init__(names)
        self.parts, self.X, self.nets = parts, X, nets
        self.dependent = any(s.dependent for ts in parts for s in ts)
        self.net_of, self.pos = np.zeros(n, int), np.zeros(n, int)
        for k, idx in enumerate(nets):
            self.net_of[idx], self.pos[idx] = k, np.arange(len(idx))
        # a network whose nodes are in a row is a view of A, not a copy
        self.cut = [slice(idx[0], idx[-1] + 1) if len(idx) and idx[-1] - idx[0] + 1 == len(idx) else np.ix_(idx, idx)
                    for idx in nets]

    def _c(self, k, fn):
        return np.concatenate([fn(s) for s in self.parts[k]], -1)

    def empty(self, n):
        return sum(np.outer(self._c(k, lambda s: s.empty(len(idx))), self.X[k]).ravel()
                   for k, idx in enumerate(self.nets))

    def all(self, A, directed):
        out = np.zeros(A.shape + (len(self.names),))
        for k, idx in enumerate(self.nets):
            C = self._c(k, lambda s: s.all(A[self.cut[k], self.cut[k]] if isinstance(self.cut[k], slice)
                                           else A[self.cut[k]], directed))
            out[np.ix_(idx, idx)] = (C[..., :, None] * self.X[k]).reshape(C.shape[:2] + (-1,))
        return out

    def one(self, A, i, j, directed):
        k, c = self.net_of[i], self.cut[self.net_of[i]]
        B = A[c, c] if isinstance(c, slice) else A[c]
        a, b = self.pos[i], self.pos[j]
        return np.outer(self._c(k, lambda s: s.one(B, a, b, directed)), self.X[k]).ravel()


def _net_terms(f, k, graph, nodes, directed, values, relation, multi):
    """Terms of formula f on network k (its own nodes), as statnet evaluates them on that network."""
    idx = multi.nets[k][1]

    def sub_values(nm, numeric):
        v = values(nm, numeric)
        if isinstance(v, np.ndarray):
            return v[idx]
        out = _NetValues(v[i] for i in idx)
        out.levels = _levels(v)            # factor levels come from every network, as R's levels=I(all)
        return out

    def sub_relation(x, attr):
        return np.asarray(relation(x, attr), float)[np.ix_(idx, idx)]
    terms = parse(f, graph, [nodes[i] for i in idx], directed, sub_values,
                  sub_relation if relation is not None else None)
    if any(isinstance(b, Curved) for b in terms):
        # shortcut: N's curved terms need p x q decays; give the decay (gwesp(0.5)) until asked
        raise GuessError("N: give the curved terms a decay, e.g. gwesp(0.5)")
    return terms


def _lm(lm, multi, values):
    """N's lm=: (column labels, the networks' rows) of an R-style model matrix over network
    variables: n (the network's size) and node fields with one value in each network."""
    K = len(multi.nets)
    if lm is None or lm == 1:
        return ["1"], np.ones((K, 1))
    pieces, stack = [], [ast.parse(str(lm), mode="eval").body]
    while stack:                                          # split a + b + c, left to right
        t = stack.pop()
        if isinstance(t, ast.BinOp) and isinstance(t.op, ast.Add):
            stack += [t.right, t.left]
        elif isinstance(t, ast.BinOp) and isinstance(t.op, ast.Sub) and \
                isinstance(t.right, ast.Constant) and t.right.value == 1:
            stack.append(t.left)
            pieces.append(ast.Constant(0))
        else:
            pieces.append(t)
    consts = [p.value if isinstance(p, ast.Constant) else -p.operand.value for p in pieces
              if isinstance(p, ast.Constant) or (isinstance(p, ast.UnaryOp) and isinstance(p.operand, ast.Constant))]
    intercept = 0 not in consts and -1 not in consts
    labels, cols = (["1"], [np.ones(K)]) if intercept else ([], [])
    full = not intercept                                  # R: without an intercept the first factor keeps every level

    def column(p, k):
        idx = multi.nets[k][1]
        env = {}
        for nm in {x.id for x in ast.walk(p) if isinstance(x, ast.Name)} - {"I", "factor", *_MATH}:
            if nm == "n":
                env[nm] = len(idx)
                continue
            v = values(nm, False)
            vals = {v[i] for i in idx}
            if len(vals) != 1:
                raise GuessError(f"N: {nm} isn't one value for every node of network {multi.nets[k][0]}; network "
                                 "covariates are n or node fields with one value per network")
            env[nm] = vals.pop()
        try:
            return eval(compile(ast.Expression(p), "<lm>", "eval"),
                        {"__builtins__": {}, **_MATH, "I": lambda v: v, "factor": lambda v: ("factor", v)}, env)
        except Exception as e:
            raise GuessError(f"N: can't work out {ast.unparse(p)} for network {multi.nets[k][0]} ({e})") from None
    for p in pieces:
        if isinstance(p, ast.Constant) or (isinstance(p, ast.UnaryOp) and isinstance(p.operand, ast.Constant)):
            continue
        vals = [column(p, k) for k in range(K)]
        lab = ast.unparse(p)
        if all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in vals):
            labels.append(lab)
            cols.append(np.array(vals, float))
            continue
        vals = [v[1] if isinstance(v, tuple) else v for v in vals]
        levels = sorted(set(vals), key=lambda v: (str(type(v)), v))
        for lev in levels if full else levels[1:]:
            labels.append(lab + ("TRUE" if lev is True else "FALSE" if lev is False else _lab(lev)))
            cols.append(np.array([v == lev for v in vals], float))
        full = False
    if not cols:
        raise GuessError("N: lm= leaves no covariates")
    return labels, np.stack(cols, 1)


def _n_terms(t, graph, nodes, directed, values, relation, mode1, multi):
    if multi is None or multi.nets is None:
        raise GuessError("N is for several networks: ergm(..., networks=field) names the node field saying which "
                         "network each node is in")
    if mode1 is not None:
        raise GuessError("N isn't for two-mode networks")     # shortcut: one-mode only; add if asked
    if not 1 <= len(t.args) <= 2 or set(t.kw) - {"lm"} or (len(t.args) == 2 and "lm" in t.kw):
        raise GuessError("N takes terms and network covariates, e.g. N(edges + mutual), N(edges, ~log(n)), "
                         "N(edges, ~I(n <= 20) + region)")
    labels, X = _lm(t.args[1] if len(t.args) == 2 else t.kw.get("lm"), multi, values)
    parts = [_net_terms(t.args[0], k, graph, nodes, directed, values, relation, multi) for k in range(len(multi.nets))]
    stat = [[nm for s in ts for nm in s.names] for ts in parts]
    if any(s != stat[0] for s in stat):
        raise GuessError("N: the terms give different statistics in different networks (e.g. a value one "
                         "network lacks): pick them with levels=")
    return [PerNetwork([f"N({c})~{nm}" for nm in stat[0] for c in labels], parts, X, [i for _k, i in multi.nets],
                       len(nodes))]


# ---- valued terms (Krivitsky 2012) ----------------------------------------------------
# A valued model's term gives its statistic of a valued network Y (stat) and the change
# when dyad i, j takes the value v (change; Y still holds the old value). Undirected Y is
# symmetric and its statistics count each pair once.

def _pairs(n, directed):
    return ~np.eye(n, dtype=bool) if directed else np.triu(np.ones((n, n), bool), 1)


class VDyadic(Term):
    """The sum over dyads of M[i, j] f(y_ij): sum, nonzero, atleast and the other value
    tests, CMP, and the form= versions of the dyad-independent terms (M from the binary
    term; None for 1)."""
    dependent = False

    def __init__(self, names, f, M=None, kind=None):     # kind: f for the compiled sampler, e.g. ("atleast", 2)
        super().__init__(names)
        self.f, self.M, self.kind = f, M, kind

    def stat(self, Y, directed):
        m = _pairs(len(Y), directed)
        fy = self.f(Y[m])
        return np.array([fy.sum()]) if self.M is None else fy @ self.M[m]

    def change(self, Y, i, j, v, directed):
        a, b = self.f(np.array([Y[i, j], v], float))
        return (b - a) * (np.ones(1) if self.M is None else self.M[i, j])

    def chain(self, Y, th, directed):
        return _DyadicChain(self, Y, th, directed) if np.all(np.isfinite(th)) else _VChain(self, th, directed)


_MUTUAL = {"min": np.minimum, "nabsdiff": lambda a, b: -np.abs(a - b), "product": np.multiply,
           "geometric": lambda a, b: np.sqrt(a * b)}


class VMutual(Term):
    """The sum over pairs i < j of m(y_ij, y_ji)."""

    def __init__(self, names, form):
        super().__init__(names)
        self.m, self.form = _MUTUAL[form], form

    def stat(self, Y, directed):
        m = np.triu(np.ones(Y.shape, bool), 1)
        return np.array([self.m(Y[m], Y.T[m]).sum()])

    def change(self, Y, i, j, v, directed):
        return np.array([self.m(v, Y[j, i]) - self.m(Y[i, j], Y[j, i])])


_TWOPATH = {"min": np.minimum, "geomean": lambda a, b: np.sqrt(a * b)}


class VTransitive(Term):
    """transitiveweights and cyclicalweights: the sum over dyads of
    affect(y_ij, combine over k of twopath(y_ik, y_kj)) (cyclical: twopath(y_jk, y_ki)).
    Values are taken to be at least 0, so k = i or j adds nothing to max or sum."""

    def __init__(self, names, twopath, combine, affect, cyclical):
        super().__init__(names)
        self.tp, self.aff = _TWOPATH[twopath], _TWOPATH[affect]
        self.comb, self.cyc = combine, cyclical

    def _total(self, Y, I, J):
        P = self.tp(Y[J, :], Y[:, I].T) if self.cyc else self.tp(Y[I, :], Y[:, J].T)
        c = P.max(1) if self.comb == "max" else P.sum(1)
        return float(self.aff(Y[I, J], c).sum())

    def stat(self, Y, directed):
        return np.array([self._total(Y, *np.nonzero(_pairs(len(Y), directed)))])

    def change(self, Y, i, j, v, directed):
        # only dyads with an end at i or j can change
        hit = np.zeros(Y.shape, bool)
        hit[[i, j], :] = hit[:, [i, j]] = True
        I, J = np.nonzero(hit & _pairs(len(Y), directed))
        old = Y[i, j]
        before = self._total(Y, I, J)
        Y[i, j] = v
        if not directed:
            Y[j, i] = v
        after = self._total(Y, I, J)
        Y[i, j] = old
        if not directed:
            Y[j, i] = old
        return np.array([after - before])

    def chain(self, Y, th, directed):
        return _TransChain(self, Y, th, directed) if np.all(np.isfinite(th)) else _VChain(self, th, directed)


class VCovar(Term):
    """nodecovar (undirected), nodeocovar, nodeicovar: for each node, the products of its
    pairs of tie values, summed and divided by n - 2; transform="sqrt" takes square roots
    first, center=true subtracts their mean over all dyads (the statistic then isn't local)."""

    def __init__(self, names, which, center, sqrt):
        super().__init__(names)
        self.which, self.center, self.sqrt = which, center, sqrt

    def stat(self, Y, directed):
        n = len(Y)
        off = ~np.eye(n, dtype=bool)
        T = np.sqrt(Y) if self.sqrt else Y
        if self.center:
            T = np.where(off, T - T[off].mean(), 0.0)
        if self.which == "in":
            T = T.T
        tot = float((T.sum(1) ** 2 - (T ** 2).sum(1)).sum())   # ordered pairs of a node's ties
        return np.array([tot / (1 if directed else 2) / max(n - 2, 1)])

    def change(self, Y, i, j, v, directed):
        c = _CovarChain(self, Y, np.ones(1), directed)
        return np.array([c.score(Y, i, j, Y[i, j], v)])

    def chain(self, Y, th, directed):
        return _CovarChain(self, Y, th, directed) if np.all(np.isfinite(th)) else _VChain(self, th, directed)


# The valued sampler scores a proposal with one chain per term: score(Y, i, j, old, new)
# gives theta . change for dyad i, j going from old to new (Y still holds old); accept()
# follows an accepted move; moved(Y) is the statistics' change since the chain began.

class _VChain:
    """Any valued term: its own change, dotted with theta."""

    def __init__(self, t, th, directed):
        self.t, self.dot, self.directed = t, _scorer(th), directed
        self.acc = np.zeros(len(t.names))

    def score(self, Y, i, j, old, new):
        self.ch = self.t.change(Y, i, j, new, self.directed)
        return self.dot(self.ch)

    def accept(self, i, j, old, new):
        self.acc += self.ch

    def moved(self, Y):
        return self.acc.copy()


class _DyadicChain:
    """VDyadic: theta . M[i, j] (f(new) - f(old)), with theta . M taken once and f's
    change memoized; its statistic is cheap to recount whole."""

    def __init__(self, t, Y, th, directed):
        self.t, self.directed, self.memo = t, directed, {}
        self.W = (t.M @ th).tolist() if t.M is not None else None
        self.th = float(th[0])
        self.s0 = t.stat(Y, directed)

    def score(self, Y, i, j, old, new):
        d = self.memo.get((old, new))
        if d is None:
            a, b = self.t.f(np.array([old, new], float))
            d = self.memo[(old, new)] = float(b - a)
        return d * (self.th if self.W is None else self.W[i][j])

    accept = None

    def moved(self, Y):
        return self.t.stat(Y, self.directed) - self.s0


class _CovarChain:
    """VCovar from running sums: with R_r the sum of node r's (transformed) values, P the
    sum of R_r^2, Q the sum of squared values, mu the mean value (0 uncentered) and m = n - 1,
    the statistic is (P - Q - n m (m - 1) mu^2) / (n - 2) (halved undirected), so a move
    needs only the one or two R_r it touches."""

    def __init__(self, t, Y, th, directed):
        n = len(Y)
        T = np.sqrt(Y) if t.sqrt else Y.astype(float)
        T = np.where(np.eye(n, dtype=bool), 0.0, T)
        self.R = (T.T if t.which == "in" else T).sum(1).tolist()
        self.P, self.Q, self.tot = float(np.dot(self.R, self.R)), float((T * T).sum()), float(T.sum())
        self.sqrt, self.inn, self.center, self.directed = t.sqrt, t.which == "in", t.center, directed
        self.n, self.th = n, float(th[0])
        self.div = (1 if directed else 2) * max(n - 2, 1)
        self.s0 = self.s = self._stat(self.P, self.Q, self.tot)

    def _stat(self, P, Q, tot):
        n, m = self.n, self.n - 1
        mu = tot / (n * m) if self.center else 0.0
        return (P - Q - n * m * (m - 1) * mu * mu) / self.div

    def score(self, Y, i, j, old, new):
        a, b = (math.sqrt(old), math.sqrt(new)) if self.sqrt else (old, new)
        ds, R = b - a, self.R
        rows = (j,) if self.inn else (i,) if self.directed else (i, j)
        P = self.P + sum((R[r] + ds) ** 2 - R[r] ** 2 for r in rows)
        self.new = (rows, ds, P, self.Q + len(rows) * (b * b - a * a), self.tot + len(rows) * ds)
        self.d = self._stat(*self.new[2:]) - self.s
        return self.th * self.d

    def accept(self, i, j, old, new):
        rows, ds, self.P, self.Q, self.tot = self.new
        self.s += self.d
        for r in rows:
            self.R[r] += ds

    def moved(self, Y):
        return np.array([self.s - self.s0])


class _TransChain:
    """VTransitive from sparse running state: Z (Y, or Y transposed for cyclicalweights) as
    dicts of nonzero values by row (zo) and column (zi), and c_ab = combine over k of
    twopath(Z_ak, Z_kb), kept where nonzero. Changing Z_pq changes only c_pb, b out of q,
    and c_aq, a into p; each is recounted over its few shared k. Values are at least 0,
    so a zero value adds nothing."""

    def __init__(self, t, Y, th, directed):
        n = len(Y)
        self.t, self.directed, self.th, self.n = t, directed, float(th[0]), n
        Z = (Y.T if t.cyc else Y).astype(float)
        self.zo = [{b: Z[a, b] for b in np.flatnonzero(Z[a]).tolist() if b != a} for a in range(n)]
        self.zi = [{a: Z[a, b] for a in np.flatnonzero(Z[:, b]).tolist() if a != b} for b in range(n)]
        self.tp = min if t.tp is np.minimum else lambda x, y: math.sqrt(x * y)
        self.aff = min if t.aff is np.minimum else lambda x, y: math.sqrt(x * y)
        self.C = {}
        for a in range(n):
            P = t.tp(Z[a][:, None], Z)
            row = P.max(0) if t.comb == "max" else P.sum(0)
            row[a] = 0
            self.C.update(((a, b), row[b]) for b in np.flatnonzero(row).tolist())
        self.s0 = self.s = float(t.stat(Y, directed)[0])

    def _c(self, a, b):
        za, zb = self.zo[a], self.zi[b]
        if len(zb) < len(za):
            za, zb = zb, za
        v = [self.tp(self.zo[a][k], self.zi[b][k]) for k in za if k in zb]
        return (max(v) if self.t.comb == "max" else sum(v)) if v else 0.0

    def _set(self, p, q, v):
        if v:
            self.zo[p][q] = self.zi[q][p] = v
        else:
            self.zo[p].pop(q, None)
            self.zi[q].pop(p, None)

    def _entries(self, i, j):                         # the entries of Z that y_ij is
        if not self.directed:
            return (i, j), (j, i)
        return ((j, i),) if self.t.cyc else ((i, j),)

    def score(self, Y, i, j, old, new):
        E = self._entries(i, j)
        hit = {(i, j)}                                 # pairs whose c can change (and i, j's own y)
        for p, q in E:
            hit.update((p, b) for b in self.zo[q])
            hit.update((a, q) for a in self.zi[p])
        if not self.directed:
            hit = {(a, b) if a < b else (b, a) for a, b in hit}
        for p, q in E:
            self._set(p, q, new)
        d, newC, me = 0.0, [], (i, j) if self.directed or i < j else (j, i)
        for a, b in hit:
            if a == b:
                continue
            y = Y.item(a, b)
            c_new = self._c(a, b)
            newC.append(((a, b), c_new))
            d += self.aff(new if (a, b) == me else y, c_new) - self.aff(y, self.C.get((a, b), 0.0))
        for p, q in E:
            self._set(p, q, old)
        self.pending, self.d = newC, d
        return self.th * d

    def accept(self, i, j, old, new):
        for p, q in self._entries(i, j):
            self._set(p, q, new)
        for k, c in self.pending:
            if c:
                self.C[k] = c
            else:
                self.C.pop(k, None)
        self.s += self.d

    def moved(self, Y):
        return np.array([self.s - self.s0])


class VBinary(Term):
    """B(term, form): a binary term of the network of dyads that pass test (default: nonzero)."""

    def __init__(self, names, base, test=None, kind=("nonzero",)):   # kind: the test as VDyadic's
        super().__init__(names)
        self.base, self.kind = base, kind
        self.dependent = base.dependent
        self.test = test or (lambda y: np.asarray(y) != 0)

    def stat(self, Y, directed):
        A = np.zeros(Y.shape)
        s = np.zeros(len(self.names))
        ii, jj = np.nonzero(self.test(Y) & _pairs(len(Y), directed))
        for i, j in zip(ii.tolist(), jj.tolist()):
            s += self.base.one(A, i, j, directed)
            A[i, j] = 1
            if not directed:
                A[j, i] = 1
        return s

    def change(self, Y, i, j, v, directed):
        was, now = self.test(np.array([Y[i, j], v], float))
        if was == now:
            return np.zeros(len(self.names))
        A = self.test(Y).astype(float)
        A[i, j] = 0
        if not directed:
            A[j, i] = 0
        ch = self.base.one(A, i, j, directed)
        return ch if now else -ch


def coef_names(terms):
    return [f"offset({n})" if t.offset else n for t in terms for n in t.coef_names]


def _blocks(terms, theta):
    at = 0
    for t in terms:
        m = len(t.coef_names)
        yield t, np.asarray(theta[at:at + m], float)
        at += m


def eta(terms, theta):
    """The statistics' weights from the coefficients (the same for terms that aren't curved)."""
    return np.concatenate([t.eta(p) for t, p in _blocks(terms, theta)])


def jac(terms, theta):
    """d eta / d theta (statistics x coefficients)."""
    parts = [t.jac(p) for t, p in _blocks(terms, theta)]
    J = np.zeros((sum(x.shape[0] for x in parts), sum(x.shape[1] for x in parts)))
    r = c = 0
    for x in parts:
        J[r:r + x.shape[0], c:c + x.shape[1]] = x
        r, c = r + x.shape[0], c + x.shape[1]
    return J


# ---- formulas ----------------------------------------------------------------------

def _values(graph, nodes, name, numeric):
    f = graph.node_schema.get(name)
    if f is None:
        raise GuessError(f"no node field {name!r}")
    vals = [f.get(n) for n in nodes]
    if numeric:
        try:
            return np.array([float(v) for v in vals])
        except (TypeError, ValueError):
            raise GuessError(f"{name} should be a numeric field") from None
    return vals


_MATH = {f: getattr(math, f) for f in ("log", "exp", "sqrt")} | {"abs": abs, "true": True, "false": False}


def _node_values(values, field, numeric, n):
    """A node field's values, or an expression's (nodecov(wealth^2)) worked out node by node."""
    if not isinstance(field, Expr):
        return values(str(field), numeric)
    tree = ast.parse(field, mode="eval")
    for x in ast.walk(tree):
        if isinstance(x, ast.BinOp) and isinstance(x.op, ast.BitXor):     # R's ^
            x.op = ast.Pow()
    names = {x.id for x in ast.walk(tree) if isinstance(x, ast.Name)} - set(_MATH)
    cols = {nm: values(nm, False) for nm in names}
    code = compile(tree, "<formula>", "eval")
    try:
        out = [eval(code, {"__builtins__": {}, **_MATH}, {nm: cols[nm][k] for nm in names}) for k in range(n)]
        return np.array(out, float) if numeric else out
    except Exception as e:
        raise GuessError(f"can't work out {field} for every node ({e})") from None


def read_formula(text):
    """A formula string as a Formula: "edges + nodematch(dept)" (R's ~ in front is ignored)."""
    if not isinstance(text, str) or not text.strip():
        raise GuessError('a model is a formula, e.g. edges + nodematch(dept) + gwesp(0.5)')
    # R's spellings: a:b is the interaction (** here), !x is not x, and a leading ~ only marks a formula
    # (in layer logic, a&!b is a & ~b, and ~. is every layer)
    text = re.sub(r'("[^"]*"|\'[^\']*\')|(:)|((?<=[&|])\s*!(?!=))|(\s*~\s*\.(?=\s*[),]))|!(?!=)|(?:^|(?<=[(,=]))\s*~',
                  lambda m: m.group(1) or (" ** " if m.group(2) else "~" if m.group(3) else '"."' if m.group(4)
                                           else " not " if m.group(0) == "!" else ""),
                  text.strip())
    try:
        tree = ast.parse(text.strip(), mode="eval").body
    except SyntaxError:
        raise GuessError(f"can't read the formula {text!r}") from None
    return as_formula(_formula_of(tree))


_CMP = {ast.Eq: "==", ast.NotEq: "!=", ast.Lt: "<", ast.Gt: ">", ast.LtE: "<=", ast.GtE: ">="}


def _formula_of(t):
    if isinstance(t, ast.BinOp) and isinstance(t.op, (ast.Add, ast.Sub, ast.Mult, ast.Pow)):
        left, right = as_formula(_formula_of(t.left)), _formula_of(t.right)
        return {ast.Add: left.__add__, ast.Sub: left.__sub__, ast.Mult: left.__mul__,
                ast.Pow: left.__pow__}[type(t.op)](right)
    if isinstance(t, ast.UnaryOp) and isinstance(t.op, ast.Invert):     # B(~edges), Dyads(fix=~nodematch(x))
        return _formula_of(t.operand)
    if isinstance(t, ast.UnaryOp) and isinstance(t.op, ast.Not):        # F(edges, not nodematch(x))
        return FTerm("not", [_one_term(t.operand)])
    if isinstance(t, ast.Compare) and len(t.ops) == 1 and type(t.ops[0]) in _CMP:     # F(edges, absdiff(x) < 1)
        v = _read_term(ast.Call(ast.Name("c"), [t.comparators[0]], []))[1][0]
        return FTerm(_CMP[type(t.ops[0])], [_one_term(t.left), v])
    name, args, kw = _read_term(t)
    return FTerm(name, args, kw)


def _one_term(t):
    f = as_formula(_formula_of(t))
    if len(f) != 1:
        raise GuessError(f"a filter compares one term with a number, e.g. absdiff(grade) < 1, not {ast.unparse(t)!r}")
    return f.terms[0]


def parse(formula, graph, nodes, directed, values=None, relation=None, mode1=None, valued=False, multi=None):
    """Terms from a formula (a Formula, a Term or a string). values(name, numeric) gives
    a node field's values (defaults to the graph's; temporal models use a saved state's);
    relation(x, attr) gives edgecov's n x n matrix; mode1 marks a bipartite network's
    first-mode nodes; valued: the terms of a valued model (Krivitsky 2012); multi: the
    model's layers or networks (Multi), for L, N and the cross-layer terms."""
    if values is None:
        def values(name, numeric):
            return _values(graph, nodes, name, numeric)
    terms = []
    for t in as_formula(formula):
        try:
            inner = t.args[0] if t.name == "offset" and len(t.args) == 1 and not t.kw else None
            m = as_formula(inner).terms if inner is not None else [t]
            if len(m) == 1 and (m[0].name in MULTI_TERMS or (multi is not None and multi.layers is not None)):
                t_ = m[0] if m[0].name in MULTI_TERMS else FTerm("L", [Formula([m[0]])], {"Ls": ""})
                out = (_n_terms if t_.name == "N" else _layer_terms)(t_, graph, nodes, directed, values, relation,
                                                                     mode1, multi)
                for x in out:
                    x.offset = inner is not None
                terms += out
                continue
            terms += _build(t, graph, nodes, directed, values, relation, mode1, valued)
        except GuessError as e:
            msg = str(e)
            head = repr(t)
            named = msg.startswith((t.name, head)) or f"'{t.name}'" in msg or t.name in ("offset", "B")
            raise GuessError(msg if named else f"{head}: {msg}") from None
    seen = set()                     # a name that comes again gets .1, .2, ... (R's make.unique)
    for t in terms:
        names = list(t.names)
        for k, nm in enumerate(names):
            c = 0
            while names[k] in seen and not isinstance(t, Curved):
                c += 1
                names[k] = f"{nm}.{c}"
            seen.add(names[k])
        t.names = names
    return terms


def _build(t, graph, nodes, directed, values, relation, mode1, valued):
    off = t.name == "offset"
    if off:
        inner = as_formula(t.args[0]).terms if len(t.args) == 1 and not t.kw else []
        if len(inner) != 1:
            raise GuessError("offset takes one term, e.g. offset(edges); its coefficient comes from offsetCoef=")
        t = inner[0]
    if t.name in FILTER_OPS:
        raise GuessError(f"{t!r} is a filter: write it inside F, e.g. F(edges, {t!r})")
    if t.name in OPERATORS:
        if valued:
            raise GuessError(f"{t.name if t.name != ':' else 'a:b'} is for binary models")
        out = _operator_terms(t, graph, nodes, directed, values, relation, mode1)
        for term in out:
            term.offset = off
        return out
    if t.name in TERGM_OPS:
        raise GuessError(f"{t.name}(...) is a tergm operator: tergm({t.name}(...) + ...) or simulateTERGM")
    if t.name == "B":
        out = _b_terms(t, graph, nodes, directed, values, relation, mode1, valued)
        for term in out:
            term.offset = off
        return out
    allowed = term_options(t.name, "terms", valued)
    for k in t.kw:
        if k not in allowed:
            raise GuessError(f"{t.name} has no option {k}=" + (f"; options: {', '.join(allowed)}" if allowed
                                                               else "; it takes no options"))
    term = (_vterm if valued else _term)(t.name, t.args, values, nodes, directed, t.kw, relation, mode1)
    if off:
        if isinstance(term, Curved):
            raise GuessError(f"offset({t.name}): give the decay and fixed=true, e.g. offset({t.name}(0.5, fixed=true))")
        term.offset = True
    return [term]


def term_options(name, kind="terms", valued=None):
    """The keyword options of a term (valued None: of either kind of model) or a constraint."""
    if kind == "constraints":
        return {"bd": ("maxout", "maxin", "minout", "minin"), "blocks": ("levels2",),
                "Dyads": ("fix", "vary")}.get(name, ())
    if name == "B":
        return ("form",)
    if kind == "latent" and name in ("euclidean", "rsender", "rreceiver", "rsociality"):
        from .ergmm import LATENT_KEYWORDS
        return LATENT_KEYWORDS.get(name, ())
    if kind == "saom" and name == "Behaviour":
        return ("continuous",)
    if kind == "btergm" and name in ("memory", "delrecip", "timecov"):
        from .btergm import BTERGM_KEYWORDS
        return BTERGM_KEYWORDS[name]
    if name in USER_TERMS:                    # the stat function's keyword parameters
        import inspect
        return tuple(p.name for p in inspect.signature(USER_TERMS[name][0]).parameters.values()
                     if p.default is not p.empty)
    return KEYWORDS.get(name, ()) + (VKEYWORDS.get(name, ()) if valued is not False else ())


def _read_term(t):
    """(name, args, keywords) of one term of a formula; a term or formula as an
    argument (offset(edges), B(edges + mutual)) is read as one."""
    from .formula import undot
    t = undot(t, TERM_DOCS)
    if isinstance(t, ast.Name):
        return t.id, [], {}
    if not (isinstance(t, ast.Call) and isinstance(t.func, ast.Name) and all(k.arg for k in t.keywords)):
        raise GuessError(f"can't read the term {ast.unparse(t)!r} (terms are joined with +)")

    def arg(a):
        if isinstance(a, ast.Constant):
            return a.value
        if isinstance(a, ast.Name):         # a field named without quotes; true / false as in GUESS
            return Ref(a.id)
        if isinstance(a, (ast.List, ast.Tuple)):
            return [arg(x) for x in a.elts]
        if isinstance(a, ast.UnaryOp) and isinstance(a.op, ast.USub):
            v = arg(a.operand)
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                return -v
        if isinstance(a, (ast.Call, ast.BinOp, ast.Compare, ast.BoolOp)) or isinstance(a, ast.UnaryOp):
            if formula:
                return _formula_of(a)
            if any(isinstance(x, ast.Name) for x in ast.walk(a)):        # nodecov(wealth^2): fields, node by node
                return Expr(_unparse_expr(a))
            if not isinstance(a, ast.Call):
                return eval(compile(ast.Expression(a), "<formula>", "eval"), {"__builtins__": {}})
        raise GuessError(f"can't read the term {ast.unparse(t)!r}")
    wrap = term_wrappers().get(t.func.id) or term_wrappers("constraints").get(t.func.id, ())
    args, kw = [], {}
    for k, a in enumerate(t.args):
        formula = "*" in wrap or k in wrap
        args.append(arg(a))
    for k in t.keywords:
        formula = k.arg in wrap
        kw[k.arg] = arg(k.value)
    return t.func.id, args, kw


def _unparse_expr(a):
    """An expression's text, without R's ~ in front (which Python reads as part of the expression)."""
    import copy
    from .formula import strip_tilde
    return ast.unparse(strip_tilde(copy.deepcopy(a)))


_FACTOR = ("nodefactor", "nodeifactor", "nodeofactor", "b1factor", "b2factor")
KEYWORDS = {"nodematch": ("diff", "levels"), **{t: ("levels",) for t in _FACTOR}, "mutual": ("by",),
            "b1nodematch": ("beta",), "b2nodematch": ("beta",),
            **{t: ("levels", "levels2") for t in ("nodemix", "mm")}, "absdiff": ("pow",),
            **{t: ("by",) for t in ("degree", "idegree", "odegree")},
            **{t: ("type",) for t in ("esp", "dsp", "nsp")},
            **{t: ("type", "fixed", "cutoff") for t in ("gwesp", "gwdsp", "gwnsp")},
            **{t: ("fixed", "cutoff") for t in ("gwdegree", "gwidegree", "gwodegree", "gwb1degree", "gwb2degree")},
            **{t: ("to",) for t in ("degrange", "idegrange", "odegrange")}, "Sum": ("weights",), "Prod": ("powers",),
            "L": ("Ls",), "CMBL": ("Ls",), "mutualL": ("Ls",), "twostarL": ("Ls", "type", "distinct"), "N": ("lm",)}


TERMS = ("edges, density, mutual, asymmetric, sender, receiver, triangle, ttriple, ctriple, transitive, "
         "intransitive, transitiveties, cyclicalties, m2star, cycle(k), triadcensus, balance, kstar(k), istar(k), ostar(k), degree(k), idegree(k), odegree(k), "
         "degrange(from, to), idegrange(from, to), odegrange(from, to), concurrent, isolates, gwdegree(decay), "
         "gwidegree(decay), gwodegree(decay), esp(k), dsp(k), nsp(k), gwesp(decay), gwdsp(decay), gwnsp(decay), "
         "nodematch(field, diff=false), nodemix(field), mm(field), nodefactor(field), nodeifactor(field), nodeofactor(field), "
         "nodecov(field), nodeicov(field), nodeocov(field), absdiff(field), absdiffcat(field), edgecov(x), "
         "dyadcov(x), b1factor(field), b2factor(field), b1cov(field), b2cov(field), b1star(k), b2star(k), gwb1degree(decay), "
         "gwb2degree(decay), b1nodematch(field), b2nodematch(field), gwb1nsp(decay), gwb2nsp(decay)")

SP_TYPES = ("OTP", "ITP", "OSP", "ISP")


def _lab(v):
    """A value in a statistic's name, as R prints it (2, not 2.0)."""
    return f"{v:g}" if isinstance(v, float) else str(v)


class _NetValues(list):
    """One network's values of a node field, with the levels of the field over all networks."""
    levels = None


def _levels(v):
    if getattr(v, "levels", None) is not None:
        return v.levels
    return sorted({x for x in v if x is not None}, key=lambda x: (str(type(x)), x))


def _keep(name, lv, levels, drop_first, v=()):
    """The levels a factor term keeps: by default all, or all but the first (the baseline);
    levels= a list of values, true (all), negative numbers (statnet's: drop those
    positions, -1 the first), or LARGEST / SMALLEST (the value most or fewest of the
    values v have; -LARGEST drops it)."""
    if levels is None:
        return lv[1:] if drop_first else lv
    if levels is True:
        return lv
    if isinstance(levels, Ref) and str(levels).lstrip("-") in ("LARGEST", "SMALLEST"):
        counts = [sum(x == lev for x in v) for lev in lv]
        pick = lv[(np.argmax if "LARGEST" in levels else np.argmin)(counts)]
        return [x for x in lv if (x == pick) != levels.startswith("-")]
    sel = levels if isinstance(levels, list) else [levels]
    if sel and all(isinstance(x, int) and not isinstance(x, bool) and x < 0 for x in sel):
        drop = {-x - 1 for x in sel}
        return [x for k, x in enumerate(lv) if k not in drop]
    for x in sel:
        if x not in lv:
            raise GuessError(f"{name}: no node has the value {x!r} (values: {', '.join(map(repr, lv))})")
    return [x for x in lv if x in sel]


def _cells(name, cells, levels2):
    """The mixing cells levels2= keeps: by default all but the first; true all; numbers
    pick positions from 1 (negative ones drop them), as statnet's."""
    if levels2 is None:
        return cells[1:]
    if levels2 is True:
        return cells
    sel = levels2 if isinstance(levels2, list) else [levels2]
    if not sel or not all(isinstance(x, int) and not isinstance(x, bool) and x != 0 for x in sel) or \
            len({x > 0 for x in sel}) > 1:
        raise GuessError(f"{name}: levels2 should be true or positions of cells, e.g. levels2=[-1, -2]")
    past = [x for x in sel if abs(x) > len(cells)]
    if past:
        raise GuessError(f"{name}: levels2 position {past[0]} is past the last of the {len(cells)} cells")
    if sel[0] < 0:
        return [c for k, c in enumerate(cells) if -(k + 1) not in sel]
    return [cells[x - 1] for x in sel]


def _term(name, args, values, nodes, directed, kw=None, relation=None, mode1=None):
    kw = kw or {}
    n = len(nodes)
    def need(count, what):
        if len(args) != count:
            raise GuessError(f"{name} takes {what}")

    def number(x, what):
        if not isinstance(x, (int, float)) or isinstance(x, bool):
            raise GuessError(f"{name}: {what} should be a number")
        return x

    def ks(x, least=0):
        """k as a number or a list (one statistic each)."""
        out = [int(number(k, "k")) for k in (x if isinstance(x, list) else [x])]
        if not out or min(out) < least:
            raise GuessError(f"{name}: k should be {least} or more")
        return out

    def only(kind):
        if (kind == "directed") != directed:
            raise GuessError(f"{name} is for {kind} networks")

    def sp_type():
        t = str(kw.get("type", "OTP")).upper()
        if t not in SP_TYPES:
            raise GuessError(f"{name}: type should be one of {', '.join(SP_TYPES)}")
        return t

    if name in ("b1factor", "b2factor", "b1cov", "b2cov", "b1star", "b2star", "gwb1degree", "gwb2degree",
                "b1nodematch", "b2nodematch", "gwb1nsp", "gwb2nsp"):
        if mode1 is None:
            raise GuessError(f"{name} is for two-mode networks: ergm(..., bipartite=field) says which side "
                             "each node is on")
        mask = (mode1 if "1" in name[:4] else ~mode1).astype(float)
    if mode1 is not None and directed:
        raise GuessError("two-mode (bipartite) ERGMs are for undirected networks")

    if name == "edges":
        need(0, "no arguments")
        return Edges(["edges"])
    if name == "density":
        need(0, "no arguments")
        dyads = (mode1.sum() * (n - mode1.sum()) if mode1 is not None else n * (n - 1) / (1 if directed else 2))
        return Dyadic(["density"], np.full((n, n, 1), 1 / dyads))
    if name in ("mutual", "asymmetric"):
        need(0, "no arguments")
        only("directed")
        if name == "mutual" and kw.get("by") is not None:      # statnet's mutual(by=): every value kept
            bv = _node_values(values, kw["by"], False, n)
            lv = _levels(bv)
            return Reciprocated([f"mutual.by.{kw['by']}.{_lab(lev)}" for lev in lv],
                                np.stack([np.array([x == lev for x in bv], float) for lev in lv], -1))
        return Mutual(["mutual"]) if name == "mutual" else Asymmetric(["asymmetric"])
    if name in ("b1nodematch", "b2nodematch", "gwb1nsp", "gwb2nsp"):
        need(1, f"a node field, e.g. {name}(grp)" if "match" in name else f"a decay, e.g. {name}(0.5)")
        mem = mask > 0
        if name.startswith("gw"):
            a = float(number(args[0], "decay"))
            if a <= 0:
                raise GuessError(f"{name}: the decay should be above 0")
            P = (mem[:, None] & mem[None, :]).astype(float)
            np.fill_diagonal(P, 0)
            return PairSP([f"{name}.fixed.{a:g}"], _sp_gw(a), P)
        beta = float(number(kw.get("beta", 1), "beta"))
        if not 0 < beta <= 1:
            raise GuessError(f"{name}: beta should be above 0 and at most 1")
        v = _node_values(values, args[0], False, n)
        code = {lev: k for k, lev in enumerate(_levels(v))}
        c = np.array([code.get(x, -1) if m else -1 for x, m in zip(v, mem)])
        S = ((c[:, None] == c[None, :]) & (c[:, None] >= 0)).astype(float)
        np.fill_diagonal(S, 0)
        return BNodeMatch([f"{name}.{args[0]}"], S, mem, beta)
    if name in ("sender", "receiver"):
        # Holland & Leinhardt's p1: one out-tie (sender) or in-tie (receiver) effect per node,
        # the first node dropped for identifiability
        need(0, "no arguments")
        only("directed")
        if n > 200:
            # shortcut: dense n x n x (n-1) change statistics; switch to a sparse design if bigger p1 fits are needed
            raise GuessError(f"{name} handles up to 200 nodes (this graph has {n})")
        M = np.zeros((n, n, n - 1))
        idx = np.arange(1, n)
        if name == "sender":
            M[idx, :, idx - 1] = 1
        else:
            M[:, idx, idx - 1] = 1
        labels = [str(getattr(v, "name", v)) for v in nodes[1:]]
        return Dyadic([f"{name}.{lab}" for lab in labels], M)
    if name in ("triangle", "triangles"):
        need(0, "no arguments")
        return Triangle(["triangle"])
    if name in ("ttriple", "ctriple"):
        need(0, "no arguments")
        only("directed")
        return (TTriple if name == "ttriple" else CTriple)([name])
    if name in ("transitiveties", "cyclicalties"):
        need(0, "no arguments")
        return ClosedTies([name], name == "cyclicalties")
    if name in ("transitive", "intransitive", "m2star"):
        need(0, "no arguments")
        only("directed")
        return TwoPaths([name], {"transitive": True, "intransitive": False, "m2star": None}[name])
    if name in ("triadcensus", "balance"):
        need(0, "no arguments")
        if name == "triadcensus":                       # every type but the empty one, as in statnet
            types = TRIAD_TYPES[1:] if directed else ["1", "2", "3"]
            W = np.eye(16 if directed else 4)[:, 1:]
            return Triads([f"triadcensus.{t}" for t in types], W)
        balanced = [TRIAD_TYPES.index("102"), TRIAD_TYPES.index("300")] if directed else [1, 3]
        W = np.zeros((16 if directed else 4, 1))
        W[balanced] = 1
        return Triads(["balance"], W)
    if name == "cycle":
        need(1, "the cycle lengths, e.g. cycle(3) or cycle([3, 4])")
        k = ks(args[0], 2 if directed else 3)
        return Cycles([f"cycle{x}" for x in k], k)
    if name in ("kstar", "istar", "ostar", "b1star", "b2star"):
        need(1, f"the number of edges in the star, e.g. {name}(2)")
        k = ks(args[0], 1)
        if name in ("kstar", "b1star", "b2star"):
            only("undirected")
            return KStar([f"{name}{x}" for x in k], k, "both", mask if name != "kstar" else None)
        only("directed")
        return KStar([f"{name}{x}" for x in k], k, {"istar": "in", "ostar": "out"}[name])
    if name in ("gwesp", "gwdsp", "gwnsp", "gwdegree", "gwidegree", "gwodegree", "gwb1degree", "gwb2degree"):
        fixed = kw.get("fixed", bool(args))     # gwesp(0.5) holds the decay fixed; gwesp() estimates it, as statnet
        if fixed not in (True, False):
            raise GuessError(f"{name}: fixed should be true or false")
        if len(args) > 1 or (fixed and not args):
            raise GuessError(f"{name} takes a decay, e.g. {name}(0.5), or fixed=false to estimate it")
        a = float(number(args[0], "decay")) if args else 0.5
        if a <= 0:
            raise GuessError(f"{name}: the decay should be above 0")
        sp = name in ("gwesp", "gwdsp", "gwnsp")
        if not sp:
            only("directed" if name in ("gwidegree", "gwodegree") else "undirected")
        t = sp_type() if sp else None
        if not fixed:
            cut = int(number(kw.get("cutoff", 30), "cutoff"))
            top = max(1, min(cut, n - (2 if sp else 1)))
            ks_ = list(range(1, top + 1))
            if sp:
                stat = f"{name[2:]}.{t}" if directed else name[2:]
                base = SharedPartners([f"{stat}#{k}" for k in ks_], name[2:], _sp_counts(ks_), t)
            else:
                base = Degree([f"{name}#{k}" for k in ks_], [(k, k + 1) for k in ks_],
                              {"gwidegree": "in", "gwodegree": "out"}.get(name, "both"),
                              mask if name.startswith("gwb") else None)
            return Curved(f"{name}.{t}" if sp and directed else name, base, a)
        if sp:
            return SharedPartners([f"{name}.{t}.fixed.{a:g}" if directed else f"{name}.fixed.{a:g}"], name[2:],
                                  _sp_gw(a), t)
        label = {"gwdegree": "gwdeg", "gwidegree": "gwideg", "gwodegree": "gwodeg", "gwb1degree": "gwb1deg",
                 "gwb2degree": "gwb2deg"}[name]
        which = {"gwidegree": "in", "gwodegree": "out"}.get(name, "both")
        return GWDegree([f"{label}.fixed.{a:g}"], a, which, mask if name.startswith("gwb") else None)
    if name in ("esp", "dsp", "nsp"):
        need(1, f"the numbers of shared partners, e.g. {name}(1) or {name}([0, 1, 2])")
        k = ks(args[0])
        t = sp_type()
        return SharedPartners([f"{name}.{t}{x}" if directed else f"{name}{x}" for x in k], name, _sp_counts(k), t)
    if name in ("degree", "isolates", "concurrent", "idegree", "odegree"):
        only("directed" if name in ("idegree", "odegree") else "undirected")
        which = {"idegree": "in", "odegree": "out"}.get(name, "both")
        if name in ("isolates", "concurrent"):
            need(0, "no arguments")
            return Degree([name], [(0, 1) if name == "isolates" else (2, math.inf)])
        need(1, f"a degree, e.g. {name}(1) or {name}([1, 2])")
        k = ks(args[0])
        by = kw.get("by")
        if by is None:
            return Degree([f"{name}{x}" for x in k], [(x, x + 1) for x in k], which)
        bv = _node_values(values, by, False, n)       # one statistic per value and degree, as statnet's by=
        lab = {"degree": "deg", "idegree": "ideg", "odegree": "odeg"}[name]
        return Stacked([Degree([f"{lab}{x}.{by}.{_lab(lev)}" for x in k], [(x, x + 1) for x in k], which,
                               np.array([y == lev for y in bv], float)) for lev in _levels(bv)])
    if name in ("degrange", "idegrange", "odegrange"):
        only("undirected" if name == "degrange" else "directed")
        if len(args) not in (1, 2) or (len(args) == 2 and "to" in kw):
            raise GuessError(f"{name} takes from and (optionally) to, e.g. {name}(1, 3): degrees from 1 up to 2")
        lo = ks(args[0])
        to = args[1] if len(args) == 2 else kw.get("to", math.inf)
        hi = [math.inf if x in (math.inf, "inf", "Inf") else x for x in (to if isinstance(to, list) else [to])]
        hi = [x if x == math.inf else int(number(x, "to")) for x in hi]
        if len(lo) != len(hi) and 1 not in (len(lo), len(hi)):
            raise GuessError(f"{name}: from and to should be the same length (or one number)")
        pairs = list(zip(lo * (len(hi) if len(lo) == 1 else 1), hi * (len(lo) if len(hi) == 1 else 1)))
        label = {"degrange": "deg", "idegrange": "ideg", "odegrange": "odeg"}[name]
        return Degree([f"{label}{a}+" if b == math.inf else f"{label}{a}to{b}" for a, b in pairs], pairs,
                      {"degrange": "both", "idegrange": "in", "odegrange": "out"}[name])
    if name in ("nodematch", "nodecov", "nodeicov", "nodeocov", "absdiff", "absdiffcat", "nodefactor", "nodeifactor",
                "nodeofactor", "nodemix", "mm", "b1factor", "b2factor", "b1cov", "b2cov"):
        need(1, f"a node field, e.g. {name}(dept)")
        field = str(args[0])
        numeric = name in ("nodecov", "nodeicov", "nodeocov", "absdiff", "absdiffcat", "b1cov", "b2cov")
        v = _node_values(values, args[0], numeric, n)
        levels = kw.get("levels")
        if name == "nodematch":
            diff = kw.get("diff", False)
            if diff not in (True, False):
                raise GuessError("nodematch: diff should be true or false")
            keep = _keep(name, _levels(v), levels, False, v)
            mats = [np.array([x == lev for x in v], float) for lev in keep]
            if diff:
                return Dyadic([f"nodematch.{field}.{_lab(lev)}" for lev in keep],
                              np.stack([m[:, None] * m[None, :] for m in mats], -1))
            return Dyadic([f"nodematch.{field}"], sum(m[:, None] * m[None, :] for m in mats)[..., None])
        if name in ("nodefactor", "nodeifactor", "nodeofactor", "b1factor", "b2factor"):
            # b1factor / b2factor: the values of that mode's nodes only, as statnet
            lv = _levels([x for x, m in zip(v, mask) if m] if name.startswith("b") else v)
            if levels is None and len(lv) < 2:
                raise GuessError(f"{name}({field}) needs at least two values")
            keep = _keep(name, lv, levels, True, v)    # the first level is the baseline, as in statnet
            if name in ("nodeifactor", "nodeofactor"):
                only("directed")
            mats = []
            for lev in keep:
                ind = np.array([x == lev for x in v], float)
                if name.startswith("b"):
                    ind = ind * mask
                mats.append(np.repeat(ind[None, :], n, 0) if name == "nodeifactor" else
                            np.repeat(ind[:, None], n, 1) if name == "nodeofactor" else ind[:, None] + ind[None, :])
            if not mats:
                raise GuessError(f"{name}({field}): levels= leaves no values")
            return Dyadic([f"{name}.{field}.{_lab(lev)}" for lev in keep], np.stack(mats, -1))
        if name in ("nodemix", "mm"):
            label = ((lambda a, b: f"mix.{field}.{a}.{b}") if name == "nodemix" else
                     (lambda a, b: f"mm[{field}={a},{field}={b}]"))
            if mode1 is not None:
                # two-mode, as statnet: a first-mode value by a second-mode value, column by column
                k1 = _keep(name, _levels([x for x, m in zip(v, mode1) if m]), levels, False, v)
                k2 = _keep(name, _levels([x for x, m in zip(v, mode1) if not m]), levels, False, v)
                cells = _cells(name, [(r, col) for col in k2 for r in k1], kw.get("levels2"))
                if not cells:
                    raise GuessError(f"{name}({field}) needs at least two values")
                va = np.array(v, object)
                mats = [np.outer(mode1 & (va == r), ~mode1 & (va == col)) for r, col in cells]
                return Dyadic([label(_lab(r), _lab(col)) for r, col in cells],
                              np.stack([m | m.T for m in mats], -1).astype(float))
            keep = _keep(name, _levels(v), levels, False, v)
            code = {lev: k for k, lev in enumerate(keep)}
            c = np.array([code.get(x, -1) for x in v])
            # every pair of values (undirected: unordered), column by column as statnet; levels2= picks
            # cells by position (default: all but the first, the baseline)
            L = len(keep)
            cells = _cells(name, [(r, col) for col in range(L) for r in range(L if directed else col + 1)],
                           kw.get("levels2"))
            if not cells:
                raise GuessError(f"{name}({field}) needs at least two values")
            ci, cj = c[:, None], c[None, :]
            mats = [((ci == r) & (cj == col)) | (((ci == col) & (cj == r)) if not directed else False)
                    for r, col in cells]
            return Dyadic([label(_lab(keep[r]), _lab(keep[col])) for r, col in cells],
                          np.stack(mats, -1).astype(float))
        if name == "absdiff":
            pw = float(number(kw.get("pow", 1), "pow"))
            return Dyadic([f"absdiff.{field}" if pw == 1 else f"absdiff{pw:g}.{field}"],
                          (np.abs(v[:, None] - v[None, :]) ** pw)[..., None])
        if name == "absdiffcat":
            D = np.abs(v[:, None] - v[None, :])
            diffs = sorted(set(D[~np.eye(n, dtype=bool)].tolist()) - {0.0})
            if not diffs:
                raise GuessError(f"absdiffcat({field}): every node has the same value")
            return Dyadic([f"absdiff.{field}.{d:g}" for d in diffs],
                          np.stack([D == d for d in diffs], -1).astype(float))
        if name == "nodecov":
            return Dyadic([f"nodecov.{field}"], (v[:, None] + v[None, :])[..., None])
        if name in ("b1cov", "b2cov"):
            w = v * mask
            return Dyadic([f"{name}.{field}"], (w[:, None] + w[None, :])[..., None])
        only("directed")
        M = np.repeat(v[None, :], n, 0) if name == "nodeicov" else np.repeat(v[:, None], n, 1)
        return Dyadic([f"{name}.{field}"], M[..., None])
    if name in ("edgecov", "dyadcov"):
        if len(args) not in (1, 2):
            raise GuessError(f'{name} takes a relation, e.g. {name}(clubs), or a graph and its edge field, '
                             f'e.g. {name}(other, "weight")')
        if relation is None:
            raise GuessError(f"{name} isn't available here")
        attr = str(args[1]) if len(args) == 2 else None
        X = np.asarray(relation(args[0], attr), float)
        label = f"{name}.{attr or (args[0] if isinstance(args[0], str) else getattr(args[0], 'label', 'matrix'))}"
        if name == "edgecov":
            return Dyadic([label], X[..., None])
        # dyadcov reads the upper triangle, as statnet
        if not directed:
            return Dyadic([label], (np.triu(X, 1) + np.triu(X, 1).T)[..., None])
        return DyadCov([f"{label}.mutual", f"{label}.utri", f"{label}.ltri"], X)
    if name in USER_TERMS:
        stat, change = USER_TERMS[name]
        vals = [np.array(values(str(a), False)) if isinstance(a, Ref) else a for a in args]   # a field: its values
        label = name + "".join(f".{_lab(a)}" for a in args)
        t = UserTerm([label], stat, change, vals, kw, n)
        k = len(t.base_stats)
        t.names = [label] if k == 1 else [f"{label}.{c + 1}" for c in range(k)]
        return t
    if name in VTERM_NAMES:
        raise GuessError(f"{name} is a term for valued networks: give the edge field with ergm(..., response=field)")
    raise unknown(name, "terms")


VTERMS = ("sum, nonzero (edges is nonzero), atleast(k), atmost(k), greaterthan(k), equalto(k, tolerance=0), "
          "ininterval(lower, upper, open=[true, true]), CMP, mutual(form=\"min\"), "
          "transitiveweights(twopath, combine, affect), cyclicalweights(twopath, combine, affect), nodecovar, "
          "nodeocovar, nodeicovar, B(term), and with form=\"sum\" (default) or \"nonzero\": nodematch, "
          "nodemix, nodefactor, nodeifactor, nodeofactor, nodecov, nodeicov, nodeocov, absdiff, absdiffcat, "
          "edgecov, sender, receiver; with reference=\"CompleteOrder\": rank.deference, rank.nonconformity(to, par), "
          "rank.inconsistency(x), rank.edgecov(x), rank.nodeicov(field)")
_VFORM = ("nodematch", "nodemix", "nodefactor", "nodeifactor", "nodeofactor", "nodecov", "nodeicov", "nodeocov",
          "absdiff", "absdiffcat", "edgecov", "sender", "receiver")
_WEIGHTS = ("twopath", "combine", "affect")
VKEYWORDS = {"sum": ("pow",), "equalto": ("tolerance",), "ininterval": ("open",), "mutual": ("form",),
             "transitiveweights": _WEIGHTS, "cyclicalweights": _WEIGHTS,
             **{t: ("center", "transform") for t in ("nodecovar", "nodeocovar", "nodeicovar")},
             **{t: ("form",) for t in _VFORM}, "rank.inconsistency": ("weights", "wtcenter")}
VTERM_NAMES = ("sum", "nonzero", "atleast", "atmost", "greaterthan", "equalto", "ininterval", "CMP",
               "transitiveweights", "cyclicalweights", "nodecovar", "nodeocovar", "nodeicovar", "rank.deference",
               "rank.nonconformity", "rank.inconsistency", "rank.edgecov", "rank.nodeicov")


# what each term counts (hover help inside model calls, help(ergm.gwesp)); its names come from here
_DOCS = """\
edges: the number of ties
density: the share of possible ties that are present
mutual: pairs tied both ways (directed); by=field counts each node of a pair under its value; in a valued model, mutual(form="min") (also "nabsdiff", "product", "geometric")
asymmetric: pairs tied one way only (directed)
sender: each node's out-tie effect (but the first's), Holland & Leinhardt's p1 (directed)
receiver: each node's in-tie effect (but the first's), p1 (directed)
triangle: closed triangles
triangles: the same as triangle
ttriple: transitive triples i->j, j->k, i->k (directed)
ctriple: cyclic triples i->j->k->i (directed)
transitive: two-paths i->j->k closed by i->k (directed)
intransitive: two-paths i->j->k not closed by i->k (directed)
transitiveties: ties i->j with a two-path i->k->j (undirected: ties in a triangle)
cyclicalties: ties i->j with a two-path j->k->i (undirected: ties in a triangle)
m2star: mixed two-stars, two-paths i->j->k (directed)
cycle(k): cycles of length k (a number or a list)
triadcensus: the triad census, one statistic per type but the empty one
balance: balanced triads
kstar(k): k-stars, nodes with k ties counted every way
istar(k): in-k-stars (directed)
ostar(k): out-k-stars (directed)
degree(k): nodes of degree k (a number or a list), e.g. degree(1) or degree([0, 1]); by=field counts each value apart
idegree(k): nodes of in-degree k (directed); by=
odegree(k): nodes of out-degree k (directed); by=
degrange(from, to): nodes with degree from from up to (not including) to
idegrange(from, to): nodes with in-degree in [from, to) (directed)
odegrange(from, to): nodes with out-degree in [from, to) (directed)
concurrent: nodes with two or more ties
isolates: nodes with no ties
gwdegree(decay): geometrically weighted degree; fixed=false estimates the decay, cutoff= caps the counts
gwidegree(decay): geometrically weighted in-degree (directed)
gwodegree(decay): geometrically weighted out-degree (directed)
esp(k): ties whose ends share k partners (a number or a list); type="OTP", "ITP", "OSP", "ISP" on directed networks
dsp(k): pairs that share k partners; type= as esp
nsp(k): unconnected pairs that share k partners; type= as esp
gwesp(decay): geometrically weighted edgewise shared partners (closure); fixed=false estimates the decay; type= as esp
gwdsp(decay): geometrically weighted dyadwise shared partners; fixed=, type= as gwesp
gwnsp(decay): geometrically weighted non-edgewise shared partners; fixed=, type= as gwesp
nodematch(field): ties within the same value of a node field (homophily); diff=true gives each value its own; levels= (values, true, -1 to drop the first, LARGEST or -LARGEST, SMALLEST)
nodemix(field): ties for each pair of values (the first is the baseline); levels=, levels2= (true: every pair; numbers: positions of pairs, negative to drop)
mm(field): nodemix with statnet 4's names, mm[field=a,field=b]; levels=, levels2=
nodefactor(field): ties of nodes with each value (the first is the baseline); levels=
nodeifactor(field): in-ties of nodes with each value (directed); levels=
nodeofactor(field): out-ties of nodes with each value (directed); levels=
nodecov(field): the sum of a numeric field over each tie's two ends
nodeicov(field): a numeric field of each tie's receiver (directed)
nodeocov(field): a numeric field of each tie's sender (directed)
absdiff(field): the absolute difference of a numeric field across each tie; pow= raises it to a power
absdiffcat(field): ties for each absolute difference of a field
edgecov(x): the sum of a dyadic covariate over the ties: x a relation (an edge field, another graph, a matrix), or edgecov(graph, field)
dyadcov(x): a dyadic covariate split into mutual and one-way parts (statnet's dyadcov)
b1factor(field): two-mode: ties of first-mode nodes with each value
b2factor(field): two-mode: ties of second-mode nodes with each value
b1cov(field): two-mode: a numeric field of the first-mode end of each tie
b2cov(field): two-mode: a numeric field of the second-mode end of each tie
b1star(k): two-mode: k-stars centred on first-mode nodes
b2star(k): two-mode: k-stars centred on second-mode nodes
gwb1degree(decay): two-mode: geometrically weighted degree of first-mode nodes
gwb2degree(decay): two-mode: geometrically weighted degree of second-mode nodes
b1nodematch(field): two-mode: two-paths between first-mode nodes with the same value; beta= (0 to 1) discounts each node's count
b2nodematch(field): two-mode: two-paths between second-mode nodes with the same value; beta=
gwb1nsp(decay): two-mode: geometrically weighted shared partners of pairs of first-mode nodes
gwb2nsp(decay): two-mode: geometrically weighted shared partners of pairs of second-mode nodes
sum: valued: the sum of the values; pow= raises them first
nonzero: valued: dyads with a nonzero value
atleast(k): valued: dyads with a value of at least k
atmost(k): valued: dyads with a value of at most k
greaterthan(k): valued: dyads with a value above k
equalto(k): valued: dyads with a value within tolerance= of k
ininterval(lower, upper): valued: dyads with a value between lower and upper; open=[true, true]
CMP: valued: Conway-Maxwell-Poisson dispersion (with the Poisson reference)
transitiveweights(twopath, combine, affect): valued: transitivity of values ("min", "max", "min" by default)
cyclicalweights(twopath, combine, affect): valued: cyclicality of values (directed)
nodecovar: valued: covariance of a node's values; center=true, transform="sqrt"
nodeocovar: valued: covariance of a node's out-values (directed)
nodeicovar: valued: covariance of a node's in-values (directed)
offset(term): the term with its coefficient fixed at offsetCoef= instead of estimated
B(terms, form): valued: binary terms counted on the network of nonzero values, e.g. B(edges + mutual); form a valued 0/1 term counts the dyads it passes instead, B(edges, atleast(2)), or "sum" weighs dyad-independent terms by the values
rank.deference: ranks (reference="CompleteOrder"; higher values preferred): i ranks j over k but j ranks k over i (negative: mutuality)
rank.nonconformity(to, par): ranks: i ranks j over k but another ego l ranks k over j; to="all" (default), "localAND" (only when i ranks l over both), "local1", "local2", "thresholds" (par: values l reaches in i's ranking, e.g. [4, 12]), "geometric" (par to the number of alters i ranks above l)
rank.inconsistency(x): ranks: pairs of alters ranked the other way round in x (another ranking: an edge field); weights= (n x n x n, or a function of three nodes), wtcenter=true
rank.edgecov(x): ranks: the tendency to rank j high when x is high for i, j
rank.nodeicov(field): ranks: the tendency to rank nodes high by a numeric node field
Form(terms): tergm: the terms counted on the ties of either wave (y0 | y1): how ties form
Persist(terms): tergm: the terms counted on the ties of both waves (y0 & y1): how ties last
Diss(terms): tergm: minus Persist's statistics: how ties dissolve
Cross(terms): tergm: the terms counted on the later wave: a cross-sectional model of each wave
Change(terms): tergm: the terms counted on the dyads that changed (y0 xor y1)
F(terms, filter): the terms counted only on dyads that pass a filter, e.g. F(edges, absdiff(grade) < 1), F(triangle, not nodematch(group))
S(terms, nodes): the terms counted on the subgraph of some nodes, e.g. S(edges + mutual, group == "Turks"); S(terms, tails, heads): on the bipartite ties from tails to heads
Symmetrize(terms, rule): undirected terms counted on a directed network made undirected: "weak" (either way), "strong" (both), "upper", "lower"
Sum(terms, label): one statistic, the sum of the terms' statistics; weights= weighs them ([1, 2]), "mean", or a matrix (a list of rows) for a statistic per row; a list of formulas, Sum([edges + mutual, triangle + asymmetric], label), adds them elementwise, weights= then one per formula (a number, a list or a matrix)
Prod(terms, label): one statistic, the product of the terms' statistics (each at least 0); powers= raises them ([1, 2]), "geomean", or a matrix of powers for a statistic per row; a list of formulas multiplies them elementwise, powers= then one per formula
L(terms, layers): multilayer (ergm(..., layers=field)): the terms on a layer or a logical one, e.g. L(edges, friends), L(mutual, advice & friends); a list of layers sums them; L(terms) on every layer
CMBL(layers): multilayer: Conway-Maxwell-Binomial dependence, the sum over dyads of log(E!(R-E)!/R!), E of the R layers tied; CMBL() over every layer
mutualL(layers): multilayer: ties in one layer reciprocated in another, mutualL([advice, friends]) (directed)
twostarL(layers, type): multilayer: two-stars with one tie in each of two layers; type "out", "in" or "path" (directed); distinct=false lets the two ties share a dyad
N(terms, lm): several networks (ergm(..., networks=field)): the terms on each network, summed, or with network covariates, e.g. N(edges, ~log(n)), N(edges, ~I(n <= 20) + region), N(mutual, ~0 + factor(network)) for one coefficient per network"""
TERM_DOCS = {line.split(":")[0].split("(")[0]: line for line in _DOCS.splitlines()}

CONSTRAINT_DOCS = {line.split(":")[0].split("(")[0]: line for line in """\
edges: the number of ties stays as observed
degrees: every node's degree stays as observed
bd(maxout=, maxin=, minout=, minin=): degrees stay within bounds (undirected networks use the out ones)
blockdiag(field): only ties within a group vary
blocks(field, levels2=[[a, b]]): ties between those values stay as observed
fixallbut(x): only the dyads of relation x vary
Dyads(fix=, vary=): dyad-independent terms say which dyads stay as observed (fix=) or vary
egocentric(field): dyads of nodes where field is true stay as observed
observed: missing dyads stay as observed""".splitlines()}


def _lgamma1(y):
    return np.array([math.lgamma(x + 1) for x in np.ravel(y)])


def _vterm(name, args, values, nodes, directed, kw=None, relation=None, mode1=None):
    """A term of a valued model (statnet's ergm.count names and definitions)."""
    kw = dict(kw or {})

    def need(lo, hi, what):
        if not lo <= len(args) <= hi:
            raise GuessError(f"{name} takes {what}")

    def number(x, what):
        if not isinstance(x, (int, float)) or isinstance(x, bool):
            raise GuessError(f"{name}: {what} should be a number")
        return x

    def choice(key, value, options):
        if value not in options:
            raise GuessError(f"{name}: {key} should be one of {', '.join(map(repr, options))}")
        return value

    def directedness(kind):
        if (kind == "directed") != directed:
            raise GuessError(f"{name} is for {kind} networks")

    if name in ("sum", "nonzero", "edges", "CMP"):
        need(0, 0, "no arguments")
        if name == "sum":
            pw = float(number(kw.get("pow", 1), "pow"))
            return VDyadic(["sum" if pw == 1 else f"sum{pw:g}"], (lambda y: y) if pw == 1 else
                           (lambda y: np.power(y, pw)), kind=("pow", pw))
        if name == "CMP":                          # with the Poisson reference: Conway-Maxwell-Poisson
            return VDyadic(["CMP"], _lgamma1, kind=("lgamma",))
        return VDyadic(["nonzero"], lambda y: (y != 0).astype(float), kind=("nonzero",))
    if name in ("atleast", "atmost", "greaterthan", "equalto"):
        need(1, 1, f"a value, e.g. {name}(2)")
        k = number(args[0], "the value")
        if name == "equalto":
            tol = number(kw.get("tolerance", 0), "tolerance")
            return VDyadic([f"equalto.{_lab(k)}.pm.{_lab(tol)}"], lambda y: (np.abs(y - k) <= tol).astype(float),
                           kind=("equalto", k, tol))
        test = {"atleast": np.greater_equal, "atmost": np.less_equal, "greaterthan": np.greater}[name]
        return VDyadic([f"{name}.{_lab(k)}"], lambda y: test(y, k).astype(float), kind=(name, k))
    if name == "ininterval":
        need(2, 2, "a lower and an upper value, e.g. ininterval(1, 3)")
        lo, hi = number(args[0], "lower"), number(args[1], "upper")
        op = kw.get("open", [True, True])
        if not (isinstance(op, list) and len(op) == 2 and all(x in (True, False) for x in op)):
            raise GuessError("ininterval: open should be two true/false values, e.g. open=[false, true]")
        label = f"ininterval{'(' if op[0] else '['}{_lab(lo)},{_lab(hi)}{')' if op[1] else ']'}"
        return VDyadic([label], lambda y: (((y > lo) if op[0] else (y >= lo)) &
                                           ((y < hi) if op[1] else (y <= hi))).astype(float),
                       kind=("ininterval", lo, hi, *op))
    if name == "mutual":
        need(0, 0, 'no arguments, e.g. mutual(form="min")')
        directedness("directed")
        form = choice("form", kw.get("form", "min"), tuple(_MUTUAL))
        return VMutual([f"mutual.{'geom.mean' if form == 'geometric' else form}"], form)
    if name in ("transitiveweights", "cyclicalweights"):
        need(0, 3, f'up to three options, e.g. {name}("min", "max", "min")')
        if name == "cyclicalweights":
            directedness("directed")
        opts = dict(zip(_WEIGHTS, ["min", "max", "min"]))
        opts.update(zip(_WEIGHTS, args))
        opts.update(kw)
        tp = choice("twopath", opts["twopath"], tuple(_TWOPATH))
        comb = choice("combine", opts["combine"], ("max", "sum"))
        aff = choice("affect", opts["affect"], tuple(_TWOPATH))
        return VTransitive([f"{name}.{tp}.{comb}.{aff}"], tp, comb, aff, name == "cyclicalweights")
    if name in ("nodecovar", "nodeocovar", "nodeicovar"):
        need(0, 0, 'no arguments, e.g. nodecovar(transform="sqrt")')
        directedness("undirected" if name == "nodecovar" else "directed")
        center = choice("center", kw.get("center", False), (True, False))
        tr = choice("transform", kw.get("transform", "identity"), ("identity", "sqrt"))
        return VCovar([name], "in" if name == "nodeicovar" else "out", center, tr == "sqrt")
    if name.startswith("rank."):
        from .ergmrank import rank_term
        return rank_term(name, args, kw, values, nodes, directed, relation)
    if name in _VFORM:
        form = choice("form", kw.pop("form", "sum"), ("sum", "nonzero"))
        t = _term(name, args, values, nodes, directed, kw, relation, mode1)
        if name == "nodemix":
            names = t.names                         # statnet leaves the form out of nodemix's names
        else:
            names = [(f"{a}.{form}{b}" if name in ("sender", "receiver") else f"{a}.{form}.{b}")
                     for a, b in (nm.split(".", 1) for nm in t.names)]
        return VDyadic(names, (lambda y: y) if form == "sum" else (lambda y: (y != 0).astype(float)), t.M,
                       ("pow", 1) if form == "sum" else ("nonzero",))
    _term(name, args, values, nodes, directed, kw, relation, mode1)        # its own errors first
    raise GuessError(f"{name} is a term for binary networks: in a valued model, B({name}) counts it on the "
                     f"network of nonzero values; valued terms: {VTERMS}")


def _b_terms(t, graph, nodes, directed, values, relation, mode1, valued):
    """B(formula, form): binary terms of the network of nonzero values (form "nonzero"), of
    the dyads a valued 0/1 term counts (form atleast(2), ininterval(1, 3), ...), or, for
    dyad-independent terms, each dyad's covariate times its value (form "sum")."""
    if not valued:
        raise GuessError("B(...) is for valued models: ergm(..., response=field)")
    if len(t.args) not in (1, 2) or set(t.kw) - {"form"} or (len(t.args) == 2 and "form" in t.kw):
        raise GuessError('B takes binary terms and a form: "nonzero" (the default), "sum", or a valued term '
                         'counting 0 or 1 per dyad, e.g. B(edges + mutual, atleast(2))')
    form = t.args[1] if len(t.args) == 2 else t.kw.get("form", "nonzero")
    bases = parse(t.args[0], graph, nodes, directed, values, relation, mode1)
    if any(isinstance(b, Curved) for b in bases):
        raise GuessError("B(...): give the curved terms a decay, e.g. B(gwesp(0.5))")
    if form == "sum":
        Z = np.zeros((len(nodes),) * 2)
        out = []
        for b in bases:
            if b.dependent:
                raise GuessError(f'B(..., "sum") takes dyad-independent terms, not {b.names[0]}')
            out.append(VDyadic([f"B(sum)~{nm}" for nm in b.names], lambda y: y, b.all(Z, directed), ("pow", 1)))
        return out
    if form == "nonzero":
        test, lab, kind = None, "nonzero", ("nonzero",)
    else:
        f = parse(form, graph, nodes, directed, values, relation, mode1, valued=True) if not isinstance(form, str) else []
        ok = len(f) == 1 and isinstance(f[0], VDyadic) and f[0].M is None and f[0].f(np.zeros(1))[0] == 0
        if not ok:
            raise GuessError(f'B(..., form): form is "nonzero", "sum" or one valued term that counts 0 or 1 per '
                             f'dyad and 0 for a 0 value (atleast(k), atmost(k), greaterthan(k), equalto(k), '
                             f'ininterval(a, b)), not {form!r}')
        fn = f[0].f
        test, lab, kind = (lambda y: fn(np.asarray(y, float)) != 0), repr(form), f[0].kind
    return [VBinary([f"B({lab})~{nm}" for nm in b.names], b, test, kind) for b in bases]


# ---- one network to fit ------------------------------------------------------------

class Problem:
    """A network (adjacency y), which dyads are free to vary, and the model's terms on it.
    proposal: "tnt" (any free dyad toggles), "edges" (the tie count is fixed: a tie and a
    non-tie swap) or "degrees" (degrees are fixed: double edge swaps); bounds: arrays
    (minout, maxout, minin, maxin) that degrees must stay within (statnet's bd), or None;
    missing: free dyads whose tie wasn't observed (y is 0 there)."""

    def __init__(self, y, free, terms, directed, proposal="tnt", bounds=None, missing=None):
        self.y, self.terms, self.directed = y, terms, directed
        n = len(y)
        base = ~np.eye(n, dtype=bool) if directed else np.triu(np.ones((n, n), bool), 1)
        self.free = base & free
        self.k = sum(len(t.names) for t in terms)
        self.proposal, self.bounds = proposal, bounds
        self.missing = self.free & (np.zeros_like(self.free) if missing is None else missing)

    def restricted(self, mask):
        """The same problem with only the dyads of mask free (missing data's conditional sampler)."""
        q = Problem(self.y, self.free & mask, self.terms, self.directed, self.proposal, self.bounds)
        return q

    def change_all(self, A):
        return np.concatenate([t.all(A, self.directed) for t in self.terms], -1)

    def change_one(self, A, i, j):
        return np.concatenate([t.one(A, i, j, self.directed) for t in self.terms])

    def changer(self, A, G):
        """change_one for the sampler: terms with a fast() read G (Bits, kept equal to A),
        the rest call one() on A."""
        fs = [t.fast(G) or (lambda i, j, t=t: t.one(A, i, j, self.directed).tolist()) for t in self.terms]
        if len(fs) == 1:
            return fs[0]
        return lambda i, j: [x for f in fs for x in f(i, j)]

    def stats(self, y=None):
        """The statistics of y (default: the observed network), relative to the empty network.
        Fixed ties (not free) are added first; only differences between networks matter."""
        y = self.y if y is None else y
        ties = np.triu(y, 1) if not self.directed else y
        A = np.where(self.free | self.free.T, 0.0, y) if not self.directed else np.where(self.free, 0.0, y)
        s = np.zeros(self.k)
        ii, jj = np.nonzero((ties > 0) & self.free)
        for i, j in zip(ii.tolist(), jj.tolist()):
            s += self.change_one(A, i, j)
            A[i, j] = 1
            if not self.directed:
                A[j, i] = 1
        return s

    def mple_rows(self):
        """(X, y) over the free, observed dyads: change statistics with the dyad's tie taken out."""
        D = self.change_all(self.y)
        ii, jj = np.nonzero(self.free & ~self.missing)
        return D[ii, jj], self.y[ii, jj]

    def mple_design(self):
        """mple_rows with a weight per row (X, y, w): from the kernel, its distinct rows and their
        counts (no n x n matrices); else every row, weight 1."""
        if ENGINE[0] != "python":
            from . import ergmkernel
            got = ergmkernel.mple(self)
            if got is not None:
                return got
        X, y = self.mple_rows()
        return X, y, np.ones(len(y))


class Reference:
    """A valued model's reference measure h(y) (Krivitsky 2012): its support lo..hi and
    log h; proper: whether sum_y h(y) is finite (a model at theta = 0)."""

    def __init__(self, name, lo, hi, logh, proper=True):
        self.name, self.lo, self.hi, self.logh, self.proper = name, lo, hi, logh, proper

    def check(self, Y, where):
        v = Y[where]
        if np.any(v != np.round(v)) or np.any(v < self.lo) or np.any(v > self.hi):
            span = f"{self.lo} to {self.hi}" if math.isfinite(self.hi) else f"{self.lo} or more"
            raise GuessError(f"the {self.name} reference needs whole numbers from {span} as values")


REFERENCES = 'Poisson, Binomial(trials), Geometric, DiscUnif(a, b), CompleteOrder'


def read_reference(spec):
    """reference= as statnet writes it: "Poisson", "Binomial(3)" or "Binomial(trials=3)",
    "Geometric", "DiscUnif(0, 3)", "CompleteOrder" (case ignored)."""
    text = str(spec).strip().lstrip("~").strip()
    try:
        name, args, kw = _read_term(ast.parse(text, mode="eval").body)
    except (SyntaxError, GuessError):
        raise GuessError(f"reference should be one of {REFERENCES}") from None
    name = name.lower()
    args += [kw.pop(k) for k in ("trials", "a", "b") if k in kw]
    whole = all(isinstance(a, int) and not isinstance(a, bool) for a in args)
    if name == "poisson" and not args and not kw:
        return Reference("Poisson", 0, math.inf, lambda y: -math.lgamma(y + 1))
    if name == "geometric" and not args and not kw:
        return Reference("Geometric", 0, math.inf, lambda y: 0.0, False)
    if name == "binomial" and len(args) == 1 and whole and args[0] >= 1 and not kw:
        m = args[0]
        return Reference(f"Binomial({m})", 0, m, lambda y: math.log(math.comb(m, int(y))))
    if name == "discunif" and len(args) == 2 and whole and args[0] < args[1] and not kw:
        a, b = args
        return Reference(f"DiscUnif({a}, {b})", a, b, lambda y: 0.0)
    if name == "completeorder" and not args and not kw:
        from .ergmrank import OrderReference
        return OrderReference()
    raise GuessError(f"reference should be one of {REFERENCES}, e.g. \"Binomial(3)\" (trials a whole number)")


class ValuedProblem(Problem):
    """A valued network Y, its free dyads, the valued terms and the reference measure."""

    def __init__(self, y, free, terms, directed, reference):
        super().__init__(y, free, terms, directed)
        self.reference = reference

    def stats(self, y=None):
        """The statistics of y (default: the observed network)."""
        y = self.y if y is None else y
        return np.concatenate([t.stat(y, self.directed) for t in self.terms])

    def change_value(self, Y, i, j, v):
        return np.concatenate([t.change(Y, i, j, v, self.directed) for t in self.terms])


def _logistic(X, y, w, off=None, xy=None):
    """Weighted logistic regression by Newton's method, with an optional offset added to
    the linear predictor: (theta, covariance, loglik, separated). xy= fits to the
    statistics X'y instead of y (ergm's target=)."""
    k = X.shape[1]
    off = 0.0 if off is None else off

    def loglik(th):
        p = np.clip(1 / (1 + np.exp(-np.clip(X @ th + off, -50, 50))), 1e-300, 1 - 1e-16)
        if xy is not None:
            return float(th @ xy + np.sum(w * np.log(1 - p)))
        return float(np.sum(w * (y * np.log(p) + (1 - y) * np.log(1 - p))))
    theta = np.zeros(k)
    H = np.eye(k)
    ll = loglik(theta)
    for _ in range(100):
        p = 1 / (1 + np.exp(-np.clip(X @ theta + off, -50, 50)))
        g = X.T @ (w * (y - p)) if xy is None else xy - X.T @ (w * p)
        H = X.T @ (X * (w * p * (1 - p))[:, None]) + 1e-9 * np.eye(k)
        step = np.linalg.solve(H, g)
        # a full Newton step can overshoot far from 0 (an offset puts the start there): halve it until it helps
        for _h in range(30):
            new = loglik(theta + step)
            if new >= ll - 1e-9:
                break
            step = step / 2
        theta, ll = theta + step, new
        if np.max(np.abs(step), initial=0) < 1e-10:
            break
    return theta, np.linalg.pinv(H), loglik(theta), bool(np.any(np.abs(theta) > 25))


def _mple(X, y, off=None, w=None, xy=None):
    """The logistic fit of the rows X (weights w, default 1) to y (or to the statistics xy,
    with y all 0), over their distinct rows."""
    cols = [X, y[:, None]] + ([] if off is None else [off[:, None]])
    rows, inv = np.unique(np.column_stack(cols), axis=0, return_inverse=True)
    counts = np.bincount(inv.ravel(), weights=w, minlength=len(rows)).astype(float)
    k = X.shape[1]
    return _logistic(rows[:, :k], rows[:, k], counts, None if off is None else rows[:, k + 1], xy)


def mple(problems):
    rows = [p.mple_design() for p in problems]
    return _mple(*(np.concatenate([r[x] for r in rows]) for x in range(2)), None,
                 np.concatenate([r[2] for r in rows]))


# ---- simulation (Metropolis-Hastings) -----------------------------------------------

def _scorer(theta):
    """theta . change, where theta may hold -inf or inf (an offset forbidding or forcing a
    statistic, or a statistic no tie changes): those count only where the change isn't 0."""
    fin = np.isfinite(theta)
    if fin.all():
        return lambda ch: theta @ ch
    th, inf = np.where(fin, theta, 0.0), ~fin

    def score(ch):
        c = ch[inf]
        hit = c != 0
        extra = float(np.sum(theta[inf][hit] * c[hit])) if hit.any() else 0.0
        out = th @ ch + extra
        return -math.inf if math.isnan(out) else out
    return score


def _list_scorer(theta):
    """_scorer for changes given as lists."""
    theta = np.asarray(theta, float)
    if np.isfinite(theta).all():
        th = theta.tolist()
        return lambda ch: sum([a * b for a, b in zip(th, ch)])
    score = _scorer(theta)
    return lambda ch: score(np.array(ch, float))


def _degree_state(problem, A):
    if problem.bounds is None:
        return None
    return A.sum(1), A.sum(0)


def _bd_ok(problem, deg, toggles):
    """Whether toggling (i, j, add) in turn keeps every degree within the bounds
    (undirected networks use the out bounds)."""
    lo_o, hi_o, lo_i, hi_i = problem.bounds
    outd, ind = deg[0].copy(), deg[1].copy()
    for i, j, add in toggles:
        s = 1 if add else -1
        outd[i] += s
        (ind if problem.directed else outd)[j] += s
    for v in {v for i, j, _ in toggles for v in (i, j)}:
        if not lo_o[v] <= outd[v] <= hi_o[v] or (problem.directed and not lo_i[v] <= ind[v] <= hi_i[v]):
            return False
    return True


def _bd_apply(problem, deg, toggles):
    for i, j, add in toggles:
        s = 1 if add else -1
        deg[0][i] += s
        deg[1 if problem.directed else 0][j] += s


TRI_FOCUS = 0.25        # statnet's triadic hint: how often the proposal picks a dyad with a shared partner


def simulate(problem, theta, steps, rng, start=None, every=0, cap=None):
    """Metropolis-Hastings from `start` (default: the observed network) with the problem's
    proposal: tie / no-tie over the free dyads (Morris, Handcock & Hunter 2008), mixed, as
    statnet's default (SPDyad), with a quarter of picks among the dyads that have a shared
    partner (Wang & Atchade 2013; directed: a two-path i->k->j), or swaps that keep the tie
    count or the degrees. theta: the statistics' weights (eta). Returns (network, statistic
    changes from start) and, with every > 0, the changes after each `every` steps. cap: stop
    with DEGENERATE once the free ties outnumber it (statnet's density guard, checked as it goes)."""
    from . import ergmkernel
    why = "engine=\"python\"" if ENGINE[0] == "python" else ergmkernel.unsupported(problem, theta)
    if why is None:
        out = ergmkernel.simulate(problem, theta, steps, rng, start, every, cap)
        if out is not None:
            ENGINES_RUN.add("kernel")
            return out
        why = "no compiled kernel here (no C compiler, or the page hasn't loaded it yet)"
    _python_sampler(why)
    if isinstance(problem, ValuedProblem):
        return _simulate_valued(problem, theta, steps, rng, start, every)
    if problem.proposal != "tnt":
        return _simulate_swaps(problem, theta, steps, rng, start, every)
    A = (problem.y if start is None else start).copy()
    directed = problem.directed
    score = _list_scorer(theta)
    deg = _degree_state(problem, A)
    fi, fj = np.nonzero(problem.free)
    N = len(fi)
    if N == 0:
        return A, np.zeros(problem.k), [np.zeros(problem.k)] * (steps // every if every else 0)
    index = {}
    ties = []                                         # free dyads that are tied: (i, j)
    for d in np.flatnonzero(A[fi, fj]).tolist():
        index[(fi[d], fj[d])] = len(ties)
        ties.append((int(fi[d]), int(fj[d])))
    # sp lists the free dyads with a shared partner (k with i-k-j; directed i->k->j), counted
    # from G's bit rows as needed; Python lists and dicts: the loop is per toggle
    free = problem.free if directed else problem.free | problem.free.T
    n = len(A)
    if N == (n * (n - 1) if directed else n * (n - 1) // 2):
        free = None                                   # every dyad is free
    G = Bits(A, directed)
    o, n_ = G.out, G.inn
    change = problem.changer(A, G)
    sp_index, sp = {}, []
    for a in range(n):
        reach = 0                                     # the ends of two-paths from a
        for k in _bits_of(o[a]):
            reach |= o[k]
        for b in _bits_of(reach & ~(1 << a)):
            if (directed or a < b) and (free is None or free[a, b]):
                sp_index[(a, b)] = len(sp)
                sp.append((a, b))

    def touched(i, j):
        """The dyads whose shared partners the tie i, j adds to (or takes from)."""
        if directed:                                  # i->j->k and k->i->j
            return [(i, k) for k in _bits_of(o[j]) if k != i] + [(k, j) for k in _bits_of(n_[i]) if k != j]
        return ([(i, k) if i < k else (k, i) for k in _bits_of(o[j]) if k != i] +
                [(j, k) if j < k else (k, j) for k in _bits_of(o[i]) if k != j])

    def sp_set(d, on):
        if on:
            sp_index[d] = len(sp)
            sp.append(d)
        else:
            x = sp_index.pop(d)
            last = sp.pop()
            if x < len(sp):
                sp[x] = last
                sp_index[last] = x

    def q(e, m, in_sp, remove):
        """The chance of proposing this toggle with e free ties and m shared-partner dyads."""
        tnt = (0.5 / e + 0.5 / N) if remove else (0.5 / N if e > 0 else 1 / N)
        return tnt if m == 0 else (1 - TRI_FOCUS) * tnt + TRI_FOCUS * in_sp / m
    out = []
    u = rng.random(steps).tolist()
    pick = rng.random(steps).tolist()
    dyads = rng.integers(N, size=steps).tolist()
    fi, fj = fi.tolist(), fj.tolist()
    delta = [0.0] * problem.k                         # a list: numpy is slow one small vector at a time
    for s in range(steps):
        if s % 20000 == 0:
            check_time()
            progress(s, steps, "MCMC steps")
        e, m, r = len(ties), len(sp), pick[s]
        if m:
            r = (r - TRI_FOCUS) / (1 - TRI_FOCUS)
        if r < 0:
            i, j = sp[int(u[s] * m) % m]
        elif r < 0.5 and e:
            i, j = ties[int(u[s] * e) % e]
        else:
            d = dyads[s]
            i, j = fi[d], fj[d]
        on = G.out[i] >> j & 1 == 1
        if deg is not None and not _bd_ok(problem, deg, [(i, j, not on)]):
            if every and (s + 1) % every == 0:
                out.append(np.array(delta))
            continue
        if on:
            A[i, j] = 0
            if not directed:
                A[j, i] = 0
            G.flip(i, j)
        pairs = touched(i, j)
        # the free dyads that lose (gain) their only shared partner: none but i, j's (G lacks i, j now)
        hit = [(a, b) for a, b in pairs if not o[a] & n_[b] and (free is None or free[a, b])]
        m2 = m - len(hit) if on else m + len(hit)
        in_sp = (i, j) in sp_index
        ch = change(i, j)
        if on:
            logr = -score(ch) + math.log(q(e - 1, m2, in_sp, False) / q(e, m, in_sp, True))
        else:
            logr = score(ch) + math.log(q(e + 1, m2, in_sp, True) / q(e, m, in_sp, False))
        if logr >= 0 or rng.random() < math.exp(logr):
            if deg is not None:
                _bd_apply(problem, deg, [(i, j, not on)])
            for d in hit:
                sp_set(d, not on)
            if on:
                delta = [a - b for a, b in zip(delta, ch)]
                k = index.pop((i, j))
                last = ties.pop()
                if k < len(ties):
                    ties[k] = last
                    index[last] = k
            else:
                A[i, j] = 1
                if not directed:
                    A[j, i] = 1
                G.flip(i, j)
                delta = [a + b for a, b in zip(delta, ch)]
                index[(i, j)] = len(ties)
                ties.append((i, j))
                if cap is not None and len(ties) > cap:
                    raise GuessError(DEGENERATE.format("complete"))
        elif on:
            A[i, j] = 1
            if not directed:
                A[j, i] = 1
            G.flip(i, j)
        if every and (s + 1) % every == 0:
            out.append(np.array(delta))
    return A, np.array(delta), out


def _simulate_valued(problem, theta, steps, rng, start, every):
    """Metropolis-Hastings on dyad values. The dyad is picked as in the binary sampler's
    tie / no-tie proposal (half the time among the nonzero dyads), and its value moves to
    another value of the reference's support, uniformly when the support is bounded, else
    by a symmetric random walk (steps of 1, 2, ... with probability halving); the
    acceptance ratio has h(new) / h(old) beside the model's (Krivitsky 2012)."""
    Y = (problem.y if start is None else start).astype(float)
    ref, directed = problem.reference, problem.directed
    if ref.name == "CompleteOrder":
        from .ergmrank import simulate_order
        return simulate_order(problem, theta, steps, rng, start, every, _scorer(np.asarray(theta, float)))
    theta = np.asarray(theta, float)
    chains, at = [], 0
    for t in problem.terms:
        th = theta[at:at + len(t.names)]
        chains.append(t.chain(Y, th, directed) if hasattr(t, "chain") else _VChain(t, th, directed))
        at += len(t.names)
    movers = [c for c in chains if c.accept is not None]

    def moved():
        return np.concatenate([c.moved(Y) for c in chains])

    logh = {}

    def lh(v):
        r = logh.get(v)
        if r is None:
            r = logh[v] = ref.logh(v)
        return r
    fi, fj = np.nonzero(problem.free)
    N = len(fi)
    delta = np.zeros(problem.k)
    out = []
    if N == 0:
        return Y, delta, [delta.copy()] * (steps // every if every else 0)
    index, nz = {}, []                                 # free dyads with a nonzero value
    for d in np.flatnonzero(Y[fi, fj]).tolist():
        index[(int(fi[d]), int(fj[d]))] = len(nz)
        nz.append((int(fi[d]), int(fj[d])))

    def pick_p(e, on):                                 # the chance of picking a dyad, e nonzero dyads
        return (0.5 / e + 0.5 / N) if on else (0.5 / N if e else 1 / N)

    dyads = rng.integers(N, size=steps)
    pick, u, w = rng.random(steps), rng.random(steps), rng.random(steps)
    bounded = math.isfinite(ref.hi)
    if bounded:
        jump = rng.integers(ref.lo, ref.hi, size=steps)     # another value: skip over the current one
    else:
        jump = rng.geometric(0.5, size=steps) * np.where(rng.random(steps) < 0.5, -1, 1)
    # Python numbers: numpy scalars are slow one at a time
    fi, fj, dyads, pick, u, w, jump = (x.tolist() for x in (fi, fj, dyads, pick, u, w, jump))
    for s in range(steps):
        if s % 20000 == 0:
            check_time()
            progress(s, steps, "MCMC steps")
        e = len(nz)
        if pick[s] < 0.5 and e:
            i, j = nz[int(w[s] * e) % e]
        else:
            i, j = fi[dyads[s]], fj[dyads[s]]
        old = Y.item(i, j)
        new = float(jump[s] + (jump[s] >= old)) if bounded else old + jump[s]
        if ref.lo <= new <= ref.hi:
            logr = 0.0
            for c in chains:
                logr += c.score(Y, i, j, old, new)
            logr += lh(new) - lh(old)
            if old == 0 or new == 0:                   # else the pick chances cancel
                logr += math.log(pick_p(e + (new != 0) - (old != 0), new != 0) / pick_p(e, old != 0))
            if logr >= 0 or u[s] < math.exp(logr):
                Y[i, j] = new
                if not directed:
                    Y[j, i] = new
                for c in movers:
                    c.accept(i, j, old, new)
                if old == 0 and new != 0:
                    index[(i, j)] = len(nz)
                    nz.append((i, j))
                elif new == 0 and old != 0:
                    k = index.pop((i, j))
                    last = nz.pop()
                    if k < len(nz):
                        nz[k] = last
                        index[last] = k
        if every and (s + 1) % every == 0:
            out.append(moved())
    return Y, moved(), out


def _simulate_swaps(problem, theta, steps, rng, start, every):
    """Metropolis-Hastings that keeps the tie count (a tie and a non-tie trade places) or
    every degree (double edge swaps: a-b, c-d become a-d, c-b; directed, the alternating
    rectangles of Rao, Jana & Bandyopadhyay 1996). Both proposals are symmetric, so a
    move is accepted with probability min(1, exp(theta . change))."""
    A = (problem.y if start is None else start).copy()
    directed, free = problem.directed, problem.free
    score = _scorer(np.asarray(theta, float))
    deg = _degree_state(problem, A)
    fi, fj = np.nonzero(free)
    N = len(fi)
    index, ties = {}, []
    for d in np.flatnonzero(A[fi, fj]).tolist():
        index[(int(fi[d]), int(fj[d]))] = len(ties)
        ties.append((int(fi[d]), int(fj[d])))
    delta = np.zeros(problem.k)
    out = []

    def key(i, j):
        return (i, j) if directed or i < j else (j, i)

    def setv(i, j, v):
        A[i, j] = v
        if not directed:
            A[j, i] = v

    for s in range(steps):
        if s % 20000 == 0:
            check_time()
            progress(s, steps, "MCMC steps")
        e = len(ties)
        moves = None
        if problem.proposal == "edges":
            if 0 < e < N:
                off = ties[int(rng.integers(e))]
                for _ in range(50):                  # a free non-tie, uniformly
                    d = int(rng.integers(N))
                    if not A[fi[d], fj[d]]:
                        moves = ([off], [(int(fi[d]), int(fj[d]))])
                        break
        elif e >= 2:
            a, b = ties[int(rng.integers(e))]
            c, d = ties[int(rng.integers(e))]
            if not directed and rng.random() < 0.5:
                c, d = d, c
            n1, n2 = key(a, d), key(c, b)
            if len({a, b, c, d}) == 4 and free[n1] and free[n2] and not A[n1] and not A[n2]:
                moves = ([key(a, b), key(c, d)], [n1, n2])
        if moves is not None and deg is not None and not _bd_ok(
                problem, deg, [(i, j, False) for i, j in moves[0]] + [(i, j, True) for i, j in moves[1]]):
            moves = None
        if moves is not None:
            ch = np.zeros(problem.k)
            for i, j in moves[0]:
                setv(i, j, 0)
                ch -= problem.change_one(A, i, j)
            for i, j in moves[1]:
                ch += problem.change_one(A, i, j)
                setv(i, j, 1)
            logr = score(ch)
            if logr >= 0 or rng.random() < math.exp(logr):
                delta += ch
                if deg is not None:
                    _bd_apply(problem, deg, [(i, j, False) for i, j in moves[0]] + [(i, j, True) for i, j in moves[1]])
                for old, new in zip(moves[0], moves[1]):
                    k = index.pop(old)
                    ties[k] = new
                    index[new] = k
            else:
                for i, j in moves[1]:
                    setv(i, j, 0)
                for i, j in moves[0]:
                    setv(i, j, 1)
        if every and (s + 1) % every == 0:
            out.append(delta.copy())
    return A, delta, out


def sample_stats(problems, theta, samples, interval, burnin, rng, guard=False):
    """samples x k statistics (summed over the problems), relative to the observed networks.
    guard: stop with DEGENERATE if a chain piles up near the empty or complete network."""
    total = np.zeros((samples, problems[0].k))
    whole = (burnin + samples * interval) * len(problems) or 1     # MCMC steps, for the progress ring
    for i, p in enumerate(problems):
        # binary chains stop as soon as they pass _guard's tie count, as statnet's density guard
        cap = 20 * max(_ties_ref(p), 5) if guard and not isinstance(p, ValuedProblem) else None
        at = i * (burnin + samples * interval)
        with progress_span(at / whole, (at + burnin) / whole):
            A, d0, _ = simulate(p, theta, burnin, rng, cap=cap)
        if guard:
            _guard(p, A)
        with progress_span((at + burnin) / whole, (at + burnin + samples * interval) / whole):
            A, _, rows = simulate(p, theta, samples * interval, rng, start=A, every=interval, cap=cap)
        if guard:
            _guard(p, A)
        total += d0 + np.array(rows)
    return total


DEGENERATE = ("the model looks degenerate: its simulated networks pile up near the {} network, far from the "
              "observed one, so the fit can't converge. Replace triangle by gwesp(0.5, fixed=true) (kstar by "
              "gwdegree), drop terms, or hold the tie count with constraints=\"edges\"")


def _ties_ref(p):
    """The tie count (or total value) a chain is compared with: the observed one, or with
    ergm(target=) the target's (ties_ref)."""
    ref = getattr(p, "ties_ref", None)
    return float(p.y[p.free].sum()) if ref is None else ref


def _guard(p, A):
    """Like statnet's density guard: a chain with over 20 times the observed ties (or total
    value), nearly every free dyad tied, or almost none of many observed ties."""
    free = p.free
    obs, now, full = _ties_ref(p), float(A[free].sum()), int(free.sum())
    binary = not isinstance(p, ValuedProblem)
    if now > 20 * max(obs, 5) or (binary and now >= 0.95 * full and obs < 0.5 * full):
        raise GuessError(DEGENERATE.format("complete" if binary else "largest-valued"))
    if obs >= 100 and now < obs / 20:
        raise GuessError(DEGENERATE.format("empty"))


# ---- MCMC maximum likelihood --------------------------------------------------------

def _hull_gamma(Gt, target):
    """Hummel, Hunter & Handcock (2012)'s stepping: the largest gamma in [0, 1] that puts
    mean + gamma (target - mean) inside the sample's convex hull, shrunk toward the mean
    by 1.05. shortcut: the hull is tested along 400 random directions and the step's
    own (an outer approximation); use a linear program if a step ever lands outside."""
    m = Gt.mean(0)
    d = target - m
    if not d.any():
        return 1.0
    sd = Gt.std(0)
    sd = np.where(sd > 0, sd, 1.0)
    U = np.vstack([np.random.default_rng(0).normal(size=(400, len(d))) / sd, d])
    reach = ((Gt - m) / 1.05 @ U.T).max(0)              # how far the hull goes along each direction
    along = U @ d
    pos = along > 1e-12
    return float(np.clip((reach[pos] / along[pos]).min(), 0.0, 1.0)) if pos.any() else 1.0


def _weighted(S, x):
    """Mean and covariance of the rows of S weighted by exp(x)."""
    if len(S) == 1:
        return S[0], 0.0
    w = np.exp(x - x.max())
    w /= w.sum()
    m = w @ S
    return m, (S - m).T @ ((S - m) * w[:, None])


def mcmc_mle(problems, theta, samples, interval, burnin, rng, maxit=20, est=None, cond=None, obs=None,
             stepping=False, say=None):
    """Geyer-Thompson MCMC MLE from theta (the MPLE). The simulated statistics are
    relative to the observed ones, so the observed point is 0 (obs: the target=
    statistics instead). est: the coefficients to estimate (offsets and -inf stay).
    cond: the problems restricted to their missing dyads; the observed side is then a
    second sample, conditional on the observed ties (Handcock & Gile 2010). Curved terms
    move by Gauss-Newton through d eta / d theta (Hunter & Handcock 2006).
    Returns (theta, covariance over est, iterations, converged, est, last sample). The
    covariance (inverse Fisher information) leaves out MCMC error. With a constraint
    that holds a statistic constant (constraints="edges" and the edges term), its
    coefficient is dropped from est and set to 0, as statnet does."""
    terms = problems[0].terms
    k = problems[0].k
    theta = np.asarray(theta, float).copy()
    est = np.ones(len(theta), bool) if est is None else est.copy()
    linear = not any(isinstance(t, Curved) for t in terms)
    constrained = any(p.proposal != "tnt" or p.bounds is not None for p in problems)
    say = say or (lambda *_: None)

    boost = [1]                                # statnet's MCMLE.last.boost: the last iteration samples 4x

    def draw(th):
        e = eta(terms, th)
        G = sample_stats(problems, e, samples * boost[0], interval, burnin, rng, guard=True)
        H = (sample_stats(cond, e, samples * boost[0], interval, burnin, rng) if cond else
             np.zeros((1, k)) if obs is None else np.asarray(obs, float)[None, :])
        return G, H

    def change(step):                          # eta(theta + step) - eta(theta), step over est
        if linear:
            z = np.zeros(k)
            z[est] = step
            return z
        th = theta.copy()
        th[est] += step
        d = eta(terms, th) - eta(terms, theta)
        return np.where(np.isfinite(d), d, 0.0)          # -inf statistics never change

    def J_at(step=None):
        th = theta.copy()
        if step is not None:
            th[est] += step
        return jac(terms, th)[:, est]

    decays = np.zeros(len(theta), bool)
    at = 0
    for t in terms:
        decays[at + 1:at + len(t.coef_names)] = isinstance(t, Curved)
        at += len(t.coef_names)

    def sane(step):
        th = theta.copy()
        th[est] += step
        return bool(np.all((th[decays] > 1e-3) & (th[decays] < 30)))

    def lme(x):
        return float(x.max() + np.log(np.mean(np.exp(x - x.max()))))

    def gain(step):                            # the log-likelihood change the samples predict
        de = change(step)
        return lme(Hp @ de) - lme(G @ de)

    with progress_span(0, 1 / (maxit + 1)):
        G, H = draw(theta)
    inside = 0
    for it in progress_range(maxit, "MCMLE iterations", 1):
        check_time()
        J = J_at()
        sd = (G @ J).std(0)
        if np.any(sd == 0):
            if not constrained:
                raise GuessError("the simulated networks don't vary in some statistic: the model may be "
                                 "degenerate (all or nothing); try other terms or decays, or estimate=\"MPLE\"")
            ix = np.flatnonzero(est)[sd == 0]
            est[ix] = False
            theta[ix] = 0.0
            if not est.any():
                raise GuessError("the constraints hold every statistic of the model constant: nothing to estimate")
            J = J_at()
        q = int(est.sum())
        # aim at a point between the sample's mean and the observed network (0) that the
        # sample still surrounds (Hummel, Hunter & Handcock 2012's partial stepping: the
        # approximation can't be trusted beyond the sample), then maximize
        # log mean exp(step.H) - log mean exp(step.G) by Newton (H: the observed point)
        mean = G.mean(0)
        Gt = G @ J
        target = H.mean(0) @ J
        C0 = np.cov(Gt.T).reshape(q, q) + 1e-9 * np.eye(q)
        gap = Gt.mean(0) - target
        far = math.sqrt(max(float(gap @ np.linalg.solve(C0, gap)), 0.0))
        gamma = _hull_gamma(Gt, target)
        if not stepping:                    # also within two standard deviations of the sample
            gamma = min(gamma, 2.0 / far if far > 0 else 0.0)
        Hp = H + (1 - gamma) * (mean - H.mean(0))
        # converged when the observed network sits well inside the sample twice running
        inside = inside + 1 if far <= 2.0 else 0
        # a target on the edge of the sample (e.g. every simulated network has at least the
        # observed count) has no finite step: Newton runs off, so move the target toward the mean
        for _ in range(20):
            step = np.zeros(q)
            for _ in range(100):
                de = change(step)
                m, C = _weighted(G, G @ de)
                mh, Ch = _weighted(Hp, Hp @ de)
                Jn = J if linear else J_at(step)
                s = np.linalg.solve(Jn.T @ (C - Ch) @ Jn + 1e-9 * np.eye(q), Jn.T @ (mh - m))
                if not linear:                       # Gauss-Newton can overshoot: damp it, keep decays sane
                    s = s / max(1.0, float(np.max(np.abs(s))) / 0.5)
                    for _ in range(30):
                        if sane(step + s) and gain(step + s) >= gain(step) - 1e-12:
                            break
                        s = s / 2
                step = step + s
                if np.max(np.abs(s)) < 1e-8:
                    break
            else:
                Hp = (Hp + mean) / 2
                continue
            break
        # keep the step where the sample still speaks for it (effective sample size)
        for _ in range(30):
            x = G @ change(step)
            w = np.exp(x - x.max())
            if w.sum() ** 2 / (w ** 2).sum() >= len(G) / 4:
                break
            step /= 2
        theta[est] += step
        if inside >= 1:                      # the next iteration may be the last: a bigger sample for its step
            boost[0] = 4
        G, H = draw(theta)
        say(f"iteration {it}: distance {far:.2f}" + (f", step {gamma:.2f}" if stepping else "") + "; "
            + ", ".join(f"{n} {v:.4g}" for n, v in zip(coef_names(terms), theta)))
        if inside >= 2:
            break
    J = J_at()
    Ct = np.cov((G @ J).T).reshape(len(J.T), len(J.T))
    if cond:
        Ct = Ct - np.cov((H @ J).T).reshape(Ct.shape)
    return theta, np.linalg.pinv(Ct), it, inside >= 2, est, G


def cd_start(problems, theta, est, samples, rng, steps=8, iterations=60, obs=None, say=None):
    """A starting point by contrastive divergence (Hinton 2002; for ERGMs, Hummel 2011 and
    Krivitsky 2017): many short chains (steps toggles) from the observed network show
    which way the likelihood rises; Newton steps on them until they stop drifting."""
    terms = problems[0].terms
    theta = np.asarray(theta, float).copy()
    target = np.zeros(problems[0].k) if obs is None else np.asarray(obs, float)
    for it in progress_range(iterations, "contrastive divergence steps"):
        check_time()
        e = eta(terms, theta)
        G = np.array([sum(simulate(p, e, steps, rng)[1] for p in problems) for _ in range(samples)])
        J = jac(terms, theta)[:, est]
        Gt = G @ J
        q = Gt.shape[1]
        C = np.cov(Gt.T).reshape(q, q) + 1e-6 * np.eye(q)
        s = np.linalg.solve(C, target @ J - Gt.mean(0))
        s *= min(1.0, 1.0 / max(np.max(np.abs(s)), 1e-12))     # at most 1 per step
        theta[est] += s
        if say:
            say(f"contrastive divergence {it + 1}: " + ", ".join(f"{n} {v:.4g}" for n, v in
                                                               zip(coef_names(terms), theta)))
        if np.max(np.abs(s)) < 0.01:
            break
    return theta


def bridge_loglik(problems, e, e0, ll0, samples, interval, burnin, rng, bridges=16):
    """The log-likelihood of a dyad-dependent fit (weights e) by path sampling from a
    reference e0 whose log-likelihood ll0 is known exactly: the dyad-independent terms'
    own MLE (Hunter & Handcock 2006, section 4.3; Gelman & Meng 1998).
    log kappa(e) - log kappa(e0) is the integral over t in [0, 1] of
    (e - e0) . E_{e0 + t (e - e0)}[g], taken at the midpoints of `bridges` steps."""
    held = np.where(~np.isfinite(e) & (e == e0), e, 0.0)   # -inf (inf) in both: those toggles never happen
    e = np.where(np.isfinite(e), e, 0.0)            # -inf in e alone: statistics no tie changes, always 0
    e0 = np.where(np.isfinite(e0), e0, 0.0)
    total = 0.0
    state = [(p.y, np.zeros(p.k)) for p in problems]  # each chain goes on from the last bridge
    for b in progress_range(bridges, "bridges"):
        check_time()
        t = e0 + (b + 0.5) / bridges * (e - e0) + held
        mean = np.zeros(problems[0].k)
        for c, p in enumerate(problems):
            A, moved = state[c]
            A, d, _ = simulate(p, t, burnin if b == 0 else max(1, burnin // 4), rng, start=A)
            A, d2, rows = simulate(p, t, samples * interval, rng, start=A, every=interval)
            mean += moved + d + np.mean(rows, 0)
            state[c] = (A, moved + d + d2)
        total += float((e - e0) @ mean) / bridges
    return ll0 - total


# ---- goodness of fit ---------------------------------------------------------------

def degrees(A, directed):
    return {"degree": A.sum(1)} if not directed else {"outdegree": A.sum(1), "indegree": A.sum(0)}


def esp(A):
    """Edgewise shared partners of each tie (direction ignored)."""
    U = np.maximum(A, A.T).astype(np.float32)      # float32: exact for counts below 2^24, twice as fast
    S = U @ U
    return S[np.triu(U, 1) > 0]


def distances(A):
    """Counts of node pairs at each geodesic distance (index 0: unreachable)."""
    from . import igr
    n, ig = len(A), igr.module()
    if ig is not None:                     # BFS in C: the matrix version below is O(n^3) per level
        i, j = np.nonzero(A > 0)
        h = ig.Graph(n, list(zip(i.tolist(), j.tolist())), directed=True).path_length_hist(directed=True)
        counts = [int(h.unconnected)] + [int(b[2]) for b in h.bins()]
        while len(counts) > 1 and counts[-1] == 0:
            counts.pop()
        return counts
    reach = np.eye(n, dtype=bool)
    frontier = reach.copy()
    B = A > 0
    counts = [0]
    while frontier.any():
        nxt = (frontier.astype(float) @ B.astype(float) > 0) & ~reach
        c = int(nxt.sum())
        if not c:
            break
        counts.append(c)
        reach |= nxt
        frontier = nxt
    counts[0] = int((~reach).sum())
    return counts


def _hist(vals, size):
    vals = np.asarray(vals, int)
    return np.bincount(vals[vals < size], minlength=size)[:size] if len(vals) else np.zeros(size, int)


def gof_rows(y, sims, directed, cap=30):
    """Rows {statistic, observed, simulated mean, 2.5%, 97.5%, p} for degree, ESP and distance."""
    def series(A):
        out = {}
        for k, v in degrees(A, directed).items():
            out[k] = v
        out["esp"] = esp(A)
        return out
    obs = series(y)
    sim = [series(A) for A in sims]
    rows = []
    for key in obs:
        top = int(min(cap, max([obs[key].max(initial=0)] + [s[key].max(initial=0) for s in sim]) + 1))
        o = _hist(obs[key], top)
        S = np.array([_hist(s[key], top) for s in sim])
        rows += _rows(key, o, S, range(top))
    # pairs, as statnet counts them: an undirected pair once
    half = (lambda d: np.asarray(d) // 2) if not directed else np.asarray
    dist_o = half(distances(y))
    dist_s = [half(distances(A)) for A in sims]
    top = min(cap, max([len(dist_o)] + [len(d) for d in dist_s]))
    pad = lambda d: np.array((list(d) + [0] * top)[:top])          # noqa: E731
    rows += _rows("distance", pad(dist_o), np.array([pad(d) for d in dist_s]), ["inf"] + list(range(1, top)))
    return rows


def _rows(key, o, S, labels):
    rows = []
    for c, lab in enumerate(labels):
        col = S[:, c]
        if o[c] == 0 and not col.any():
            continue
        p = min(1.0, 2 * min((col <= o[c]).mean(), (col >= o[c]).mean()))
        rows.append({"statistic": f"{key} {lab}", "observed": int(o[c]), "simulated": round(float(col.mean()), 2),
                     "low": float(np.percentile(col, 2.5)), "high": float(np.percentile(col, 97.5)),
                     "p": round(p, 3), "_sims": col.tolist()})
    return rows


# ---- results and commands ----------------------------------------------------------

def gof_row(label, o, col):
    """[a GOF table row for observed o against simulated col], or [] when neither varies from 0."""
    if o == 0 and not col.any():
        return []
    p = min(1.0, 2 * min((col <= o + 1e-9).mean(), (col >= o - 1e-9).mean()))
    return [{"statistic": label, "observed": round(float(o), 4),
             "simulated": round(float(col.mean()), 2), "low": round(float(np.percentile(col, 2.5)), 4),
             "high": round(float(np.percentile(col, 97.5)), 4), "p": round(float(p), 3),
             "_sims": col.tolist()}]


def _p(z):
    return math.erfc(abs(z) / math.sqrt(2))


class Fit:
    """An ERGM or STERGM fit: .coef, .se, .table (rows), .method; print it for the summary.
    fixed marks offset coefficients (given, not estimated); nobs (observed dyads) gives BIC;
    engine: the MCMC sampler that ran ("kernel", "python"; None: no MCMC)."""
    engine = None
    fitted = None       # exact valued fits: a row per dyad (source, target, value, fitted, residual)
    deviance = None     # Poisson regressions: R's glm deviance

    def __init__(self, title, names, theta, cov, method, notes, parts, loglik=None, fixed=None, nobs=None):
        self.title, self.names, self.method, self.notes, self.parts = title, names, method, notes, parts
        self.theta = np.asarray(theta, float)
        self.fixed = np.zeros(len(names), bool) if fixed is None else np.asarray(fixed, bool)
        se = np.sqrt(np.clip(np.diag(cov), 0, None))
        self.coef = dict(zip(names, map(float, self.theta)))
        self.se = {nm: (None if f else float(e)) for nm, e, f in zip(names, se, self.fixed)}
        self.loglik, self.nobs = loglik, nobs
        k = int((~self.fixed & np.isfinite(self.theta)).sum())     # as statnet: -inf / inf coefficients don't count
        self.aic = None if loglik is None else -2 * loglik + 2 * k
        self.bic = None if loglik is None or not nobs else -2 * loglik + k * math.log(nobs)
        self.table = [Row(effect=nm, estimate=round(float(t), 4), se=None if f else round(float(e), 4),
                          z=round(float(t / e), 3) if e > 0 and not f else None,
                          p=round(_p(t / e), 4) if e > 0 and not f else None)
                      for nm, t, e, f in zip(names, self.theta, se, self.fixed)]

    def rows(self):
        return self.table

    def __repr__(self):
        w = max(len(r["term"]) for r in self.table) + 2
        how = {"kernel": ", compiled sampler", "python": ", Python sampler"}.get(self.engine, "")
        lines = [self.title, f"Estimated by {self.method}{how}.", "",
                 f"{'':{w}}{'estimate':>10}{'std.error':>11}{'z':>9}{'p':>9}"]
        for r in self.table:
            z = "" if r["z"] is None else f"{r['z']:.2f}"
            p = "" if r["p"] is None else ("<0.0001" if r["p"] < 1e-4 else f"{r['p']:.4f}")
            stars = "" if r["p"] is None else "***" if r["p"] < .001 else "**" if r["p"] < .01 else "*" if r["p"] < .05 else ""
            est = r["estimate"]
            if not math.isfinite(est):
                est, se = ("-Inf" if est < 0 else "Inf"), "NA"
            else:
                est, se = f"{est:.4f}", "fixed" if r["std.error"] is None else f"{r['std.error']:.4f}"
            lines.append(f"{r['term']:{w}}{est:>10}{se:>11}{z:>9}{p:>9} {stars}")
        if self.aic is not None:
            lines += ["", f"log-likelihood {self.loglik:.2f}, AIC {self.aic:.2f}"
                      + ("" if self.bic is None else f", BIC {self.bic:.2f}")]
        lines += [""] + self.notes if self.notes else []
        return "\n".join(lines + ["", HINT])


def _adjacency(nodes, edges, directed):
    idx = {n: i for i, n in enumerate(nodes)}
    A = np.zeros((len(nodes), len(nodes)))
    for a, b, d in edges:
        i, j = idx.get(a), idx.get(b)
        if i is None or j is None or i == j:
            continue
        A[i, j] = 1
        if not (directed and d):
            A[j, i] = 1
    return A


def _numbers(v, count, what):
    """count numbers from a number or a list; inf and -inf may be given as text."""
    vals = v if isinstance(v, (list, tuple, np.ndarray)) else [v]
    out = []
    for x in vals:
        try:
            out.append(float(x))
        except (TypeError, ValueError):
            raise GuessError(f"{what}: {x!r} isn't a number") from None
    if len(out) != count:
        raise GuessError(f"{what} needs {count} value{'s' if count != 1 else ''} (it has {len(out)})")
    return np.array(out)


def _coef_vector(coef, names):
    """Given coefficients (a list, or {name: value} naming every one) in the model's order."""
    if isinstance(coef, dict):
        missing = [nm for nm in names if nm not in coef]
        if missing or set(coef) - set(names):
            raise GuessError(f"coef: give every coefficient ({', '.join(names)})")
        coef = [coef[nm] for nm in names]
    return _numbers(coef, len(names), f"coef (one value per coefficient: {', '.join(names)})")


def _lin(X, e):
    """X @ e where e may hold -inf or inf (counted only where X isn't 0)."""
    fin = np.isfinite(e)
    out = X[:, fin] @ e[fin]
    for j in np.flatnonzero(~fin):
        hit = X[:, j] != 0
        out[hit] = out[hit] + e[j] * X[hit, j]
    return out


_DEGENERATE = ("the simulated networks don't vary", "looks degenerate")


def _mcmc_fit(problems, theta, samples, interval, burnin, rng, maxit, mest, cond, obs, say, how):
    """mcmc_mle from theta, and if it doesn't converge (or degenerates), again with
    Hummel stepping from the same start (unless maxit was given)."""
    start, retry = theta.copy(), maxit is None       # a maxit= the user gives caps the whole fit
    maxit = 20 if maxit is None else int(maxit)
    res, err = None, None
    try:
        res = mcmc_mle(problems, theta, samples, interval, burnin, rng, maxit, mest, cond, obs, say=say)
    except GuessError as e:
        if not any(m in str(e) for m in _DEGENERATE):
            raise
        err = e
    if retry and (res is None or not res[3]):        # fall back on stepping from the same start
        if say:
            say("trying again with Hummel stepping")
        try:
            res2 = mcmc_mle(problems, start, samples, interval, burnin, rng, 30, mest, cond, obs,
                            stepping=True, say=say)
            if res is None or res2[3]:
                res = res2
                how.append("Hummel stepping")
        except GuessError as e:
            if not any(m in str(e) for m in _DEGENERATE) or res is None:
                raise err or e
    if res is None:
        raise err
    return res


def _given(names, fixed, theta, offsetCoef, init):
    """Puts offsetCoef= and init= coefficients into theta; whether init gave a start."""
    if fixed.any():
        if offsetCoef is None:
            raise GuessError("give the offset terms' coefficients with offsetCoef=, e.g. offsetCoef=[-1.5]")
        theta[fixed] = _numbers(offsetCoef, int(fixed.sum()), "offsetCoef")
    elif offsetCoef is not None:
        raise GuessError("offsetCoef= gives the coefficients of offset(...) terms, and the formula has none")
    start_given = init is not None and not (isinstance(init, str) and init.upper() in ("MPLE", "CD"))
    if isinstance(init, str) and init.upper() not in ("MPLE", "CD"):
        raise GuessError('init should be "MPLE", "CD" or the starting coefficients')
    if start_given:
        if isinstance(init, dict):
            for nm, v in init.items():
                if nm not in names:
                    raise GuessError(f"init: no coefficient {nm!r} (coefficients: {', '.join(names)})")
                if not fixed[names.index(nm)]:
                    theta[names.index(nm)] = float(v)
        else:
            vals = _numbers(init, len(names), "init (one value per coefficient)")
            theta[~fixed] = vals[~fixed]
    return start_given


def _estimate(problems, estimate, samples, interval, burnin, seed, offsetCoef=None, init=None, target=None,
              maxit=None, verbose=False, loglik=True):
    """The fit of the problems' model, a dict: theta, cov, method, notes, loglik, fixed
    (offsets), nobs, and for MCMC fits samples (the last iteration's statistics) and
    observed. A statistic no tie can change (nodematch for a value only one node has)
    gets -inf, as in statnet."""
    terms = problems[0].terms
    names = coef_names(terms)
    p = len(names)
    say = print if verbose else None
    notes = []
    fixed = np.array([t.offset for t in terms for _ in t.coef_names], bool)
    decay = np.zeros(p, bool)
    theta = np.zeros(p)
    at = 0
    for t in terms:
        if isinstance(t, Curved):
            theta[at + 1], decay[at + 1] = t.decay, True
        at += len(t.coef_names)
    curved = decay.any()
    start_given = _given(names, fixed, theta, offsetCoef, init)
    rows = [q.mple_design() for q in problems]
    X, y, w = (np.concatenate([r[x] for r in rows]) for x in range(3))
    Xt = X @ jac(terms, np.where(decay | fixed, theta, 1.0)) if curved else X
    indep = np.array([not (t.dependent or isinstance(t, Curved)) for t in terms for _ in t.coef_names])
    dead = ~Xt.any(0) & ~fixed & ~decay & (indep if target is not None else True)  # (the network isn't the target's)
    if curved:                                       # a curved term whose counts never change: its decay too
        dead[1:] |= decay[1:] & dead[:-1]
    statnames = [nm for t in terms for nm in t.names]
    observed = sum(q.stats() for q in problems)
    tv = None
    if target is not None:
        if isinstance(target, dict):
            tv = observed.copy()
            for nm, v in target.items():
                if nm not in statnames:
                    raise GuessError(f"target: no statistic {nm!r} (statistics: {', '.join(statnames)})")
                tv[statnames.index(nm)] = float(v)
        else:
            tv = _numbers(target, len(statnames), "target (one value per statistic)")
        base = observed - (w * y) @ X        # the dyad-independent statistics of the empty network
    # a dyad-independent statistic at its smallest (largest) attainable value: every dyad that would
    # raise (lower) it is empty (with target=: the target is there). statnet fixes its coefficient at
    # -inf (inf) and fits the rest
    extreme = np.zeros(p)
    if not any(q.missing.any() for q in problems):
        ci = si = 0
        for t in terms:
            if not (t.dependent or t.offset or isinstance(t, Curved)):
                for c in range(len(t.names)):
                    x = X[:, si + c]
                    if tv is None:
                        up = ((x > 0) & (y == 1)) | ((x < 0) & (y == 0))
                        down = ((x > 0) & (y == 0)) | ((x < 0) & (y == 1))
                        low, high = not up.any(), not down.any()
                    else:
                        lo, hi = base[si + c] + w @ np.minimum(x, 0), base[si + c] + w @ np.maximum(x, 0)
                        tol = 1e-9 * max(1.0, abs(lo), abs(hi))
                        if not lo - tol <= tv[si + c] <= hi + tol:
                            raise GuessError(f"target: {statnames[si + c]} can only be from {lo:g} to {hi:g} "
                                             f"(the target is {tv[si + c]:g})")
                        low, high = tv[si + c] <= lo + tol, tv[si + c] >= hi - tol
                    extreme[ci + c] = 0 if not x.any() else -1 if low else 1 if high else 0
            ci, si = ci + len(t.coef_names), si + len(t.names)
    extreme = extreme * ~dead
    theta[extreme != 0] = extreme[extreme != 0] * np.inf
    held = fixed | (extreme != 0)
    first = ~held & ~dead & ~decay
    off = None
    keep = np.ones(len(y), bool)
    if held.any():
        off = off_all = _lin(X, eta(terms, np.where(held, theta, 0.0)))
        if np.any(np.isnan(off)):
            raise GuessError("offsets of inf and -inf meet on the same dyads: the model has no networks")
        if tv is None and (np.any((off == -np.inf) & (y == 1)) or np.any((off == np.inf) & (y == 0))):
            raise GuessError("the observed network has a tie an offset of -inf forbids (or lacks one inf forces): "
                             "the model gives it probability 0")
        keep = np.isfinite(off)
        off = off[keep]
    if tv is None:
        th_m, cov_m, ll, separated = _mple(Xt[keep][:, first], y[keep], off, w[keep])
    else:
        # the dyad-independent terms fitted exactly to the targets (the others start at 0)
        first &= indep
        T = tv - base - (w[~keep] * (off_all[~keep] > 0)) @ X[~keep] if held.any() else tv - base   # forced ties
        Tt = T @ jac(terms, np.where(decay | fixed, theta, 1.0)) if curved else T
        th_m, cov_m, ll, separated = _mple(Xt[keep][:, first], np.zeros(int(keep.sum())), off, w[keep], Tt[first])
        ll += float(np.where(held & np.isfinite(theta), theta, 0.0) @ Tt)
    cov = np.full((p, p), np.nan)
    cov[np.ix_(first, first)] = cov_m
    if not start_given:
        theta[first] = th_m
    if separated:
        notes.append("Some estimates are very large: those terms (nearly) perfectly predict ties or no ties.")
    nobs = sum(int((q.free & ~q.missing).sum()) for q in problems)
    out = {"fixed": fixed, "nobs": nobs, "notes": notes}

    def done(th, cv, method, ll_):
        th = th.copy()
        th[dead] = -np.inf
        cv[dead, :], cv[:, dead] = np.nan, np.nan
        for sign, which in ((-1, "smallest"), (1, "largest")):
            if (extreme == sign).any():
                notes.append(f"{', '.join(n for n, x in zip(names, extreme) if x == sign)}: the observed statistic "
                             f"is at its {which} attainable value, so its coefficient is fixed at "
                             f"{'-' if sign < 0 else ''}Inf, as statnet does.")
        if dead.any():
            notes.append(f"{', '.join(n for n, d in zip(names, dead) if d)}: no tie can change this statistic "
                         "(e.g. a value only one node has), so its estimate is -inf.")
        out.update(theta=th, cov=cv, method=method, loglik=ll_)
        return out

    constrained = any(q.proposal != "tnt" or q.bounds is not None for q in problems)
    needs_mcmc = any(t.dependent for t in terms) or constrained
    est = (estimate or ("MLE" if needs_mcmc else "MPLE")).upper()
    if est not in ("MLE", "MPLE"):
        raise GuessError('estimate should be "MLE" or "MPLE"')
    if not needs_mcmc:
        return done(theta, cov, "maximum likelihood (the terms are dyad-independent, so the MPLE is the MLE)"
                    if tv is None else "maximum likelihood of the target statistics (exact: the terms are "
                    "dyad-independent)", ll)
    if est == "MPLE":
        notes.append("MPLE: with dyad-dependent terms or constraints its standard errors are too small; "
                     'estimate="MLE" fits by MCMC.' + (" The decays stay at their starting values." if curved else ""))
        return done(theta, cov, "maximum pseudo-likelihood (MPLE)", None)
    if separated and not start_given:
        raise GuessError("the MPLE doesn't exist (separation), so MCMC can't start from it; drop or change terms, "
                         "or give init=")
    obs = None if tv is None else tv - observed
    if tv is not None and len(problems) == 1:
        problems[0].ties_ref = float(tv[statnames.index("edges")] if "edges" in statnames else problems[0].free.sum())
    cond = [q.restricted(q.missing) for q in problems] if any(q.missing.any() for q in problems) else None
    rng = np.random.default_rng(seed)
    theta[dead] = -np.inf
    mest = ~held & ~dead
    how = []
    if isinstance(init, str) and init.upper() == "CD":
        theta = cd_start(problems, theta, mest, samples, rng, obs=obs, say=say)
        how.append("contrastive divergence start")
    theta, cq, it, ok, est_, G = _mcmc_fit(problems, theta, samples, interval, burnin, rng, maxit, mest, cond, obs,
                                           say, how)
    cov = np.full((p, p), np.nan)
    cov[np.ix_(est_, est_)] = cq
    held = mest & ~est_
    if held.any():
        notes.append(f"{', '.join(n for n, h in zip(names, held) if h)}: the constraints hold this statistic "
                     "constant, so it can't be estimated (shown as 0, as statnet does).")
    if not ok:
        notes.append(f"MCMC did not converge in {it} iterations: try more samples=, interval=, burnin= or maxit=, "
                     "or other terms.")
    ll = None
    if loglik and not cond and not constrained and np.all(np.isfinite(theta[fixed])):
        # the reference: the dyad-independent terms alone, whose MLE and log-likelihood are exact
        indep = np.array([not t.dependent for t in terms for _ in t.coef_names]) & ~dead
        th0 = np.where(indep & held, theta, 0.0)
        off0 = _lin(X, eta(terms, th0))
        if (indep & ~held).any():
            k0 = np.isfinite(off0)
            t0, _, ll0, _ = _mple(Xt[k0][:, indep & ~held], y[k0], off0[k0], w[k0])
            th0[indep & ~held] = t0
        else:
            q = 1 / (1 + np.exp(-off0))
            ll0 = float(np.sum(w * (y * np.log(q) + (1 - y) * np.log(1 - q))))
        ll = bridge_loglik(problems, eta(terms, theta), eta(terms, th0), ll0, max(100, samples // 5), interval,
                           burnin, rng)
        if obs is not None:                          # as statnet: the likelihood of the target statistics
            ll += float(np.where(np.isfinite(eta(terms, theta)), eta(terms, theta), 0.0) @ obs)
    out.update(samples=G + observed, observed=observed, statnames=statnames)
    method = f"MCMC maximum likelihood ({it} iterations, {samples} networks each" + \
             "".join(f"; {h}" for h in how) + (", conditional on the observed ties" if cond else "") + ")"
    return done(theta, cov, method, ll)


def _estimate_valued(problems, samples, interval, burnin, seed, offsetCoef=None, init=None, maxit=None,
                     verbose=False, loglik=True):
    """A valued model's fit, as _estimate returns it: exact when every term is
    dyad-independent, else by MCMC MLE. There is no MPLE, so the start is the exact fit of
    the dyad-independent terms (the others 0), or init= ("CD": contrastive divergence from
    the reference's own fit of the mean value, the sum coefficient). The log-likelihood
    is, as statnet reports it, relative to theta = 0 (the reference measure itself),
    bridged from there; not for Geometric, which has no model at 0."""
    terms = problems[0].terms
    names = coef_names(terms)
    p = len(names)
    say = print if verbose else None
    fixed = np.array([t.offset for t in terms for _ in t.coef_names], bool)
    theta = np.zeros(p)
    start_given = _given(names, fixed, theta, offsetCoef, init)
    ref = problems[0].reference
    rng = np.random.default_rng(seed)
    free_vals = np.concatenate([q.y[q.free] for q in problems])
    how, notes = [], []
    if not any(t.dependent for t in terms) and np.all(np.isfinite(theta[fixed])):
        r = _exact_valued(problems, theta, fixed)
        if r is not None:
            return r
    if not start_given:
        if "sum" in names and not fixed[names.index("sum")]:
            m = min(max(free_vals.mean(), 1e-3), (ref.hi - 1e-3) if math.isfinite(ref.hi) else math.inf)
            theta[names.index("sum")] = {"Poisson": math.log(m), "Geometric": math.log(m / (1 + m))}.get(
                ref.name, math.log(m / (ref.hi - m)) if ref.name.startswith("Binomial") else 0.0)
        indep = np.array([not t.dependent for t in terms for _ in t.coef_names])
        r = None
        if indep.any() and not (isinstance(init, str) and init.upper() == "CD"):
            # as the binary MPLE start: the dyad-independent terms' exact fit, the others 0
            # (contrastive divergence can land in a far, heavy-valued phase MCMC can't leave)
            part = [ValuedProblem(q.y, q.free, [t for t in terms if not t.dependent], q.directed, ref)
                    for q in problems]
            r = _exact_valued(part, theta[indep], fixed[indep])
        if r is not None:
            theta[indep] = r["theta"]
            how.append("start: the dyad-independent terms' exact fit")
        else:
            theta = cd_start(problems, theta, ~fixed, samples, rng, say=say)
            how.append("contrastive divergence start")
    theta, cq, it, ok, est_, G = _mcmc_fit(problems, theta, samples, interval, burnin, rng, maxit, ~fixed, None,
                                           None, say, how)
    cov = np.full((p, p), np.nan)
    cov[np.ix_(est_, est_)] = cq
    if not ok:
        notes.append(f"MCMC did not converge in {it} iterations: try more samples=, interval=, burnin= or maxit=, "
                     "or other terms.")
    ll = None
    if loglik and ref.proper and np.all(np.isfinite(theta)):
        ll = bridge_loglik(problems, eta(terms, theta), np.zeros(problems[0].k), 0.0, max(100, samples // 5),
                           interval, burnin, rng)
        notes.append("The log-likelihood is relative to the reference measure (every coefficient 0), as statnet "
                     "gives it: compare it only between models with the same reference.")
    observed = sum(q.stats() for q in problems)
    method = (f"MCMC maximum likelihood ({it} iterations, {samples} networks each" + "".join(f"; {h}" for h in how)
              + f"), {ref.name} reference")
    return {"theta": theta, "cov": cov, "method": method, "notes": notes, "loglik": ll, "fixed": fixed,
            "nobs": len(free_vals), "samples": G + observed, "observed": observed,
            "statnames": [nm for t in terms for nm in t.names]}


def _exact_valued(problems, theta, fixed, iterations=100):
    """A dyad-independent valued model's exact MLE (no MCMC): each dyad's value has its own
    distribution, h(v) exp(theta . g_d(v)) / Z_d, and dyads with the same covariates share
    it, so Newton's method runs over those groups and values. The support is cut where
    the distribution has no mass left (unbounded references). None (the caller fits by
    MCMC instead) for a term it can't tabulate or when Newton doesn't settle (an estimate
    off at infinity)."""
    terms, ref = problems[0].terms, problems[0].reference
    names = coef_names(terms)
    if not all(isinstance(t, (VDyadic, VBinary)) for t in terms):
        return None
    rows, ys, dyads = [], [], []            # per free dyad: each term's covariates; its value; (i, j)
    for q in problems:
        ii, jj = np.nonzero(q.free)
        cols = [t.base.all(np.zeros(q.y.shape), q.directed)[ii, jj] if isinstance(t, VBinary)
                else np.ones((len(ii), 1)) if t.M is None else t.M[ii, jj] for t in terms]
        rows.append(np.hstack(cols))
        ys.append(q.y[ii, jj].astype(float))
        dyads.append((ii, jj))
    X, y = np.vstack(rows), np.concatenate(ys)
    if ref.name == "Poisson" and all(isinstance(t, VDyadic) and t.kind == ("pow", 1) for t in terms):
        r = _poisson_glm(X, y, theta, fixed, names, ref)
        if r is not None and len(problems) == 1:
            r["dyads"] = dyads[0]
        return r
    top = float(y.max(initial=0))
    hi = ref.hi if math.isfinite(ref.hi) else 4 * top + 30
    theta, est = theta.copy(), ~fixed
    ob = (y - ref.lo).astype(int)
    U, grp, cnt = np.unique(X, axis=0, return_inverse=True, return_counts=True)
    grp = grp.ravel()
    while True:
        if len(U) * (hi - ref.lo + 1) * X.shape[1] > 2e7:
            return None                     # too many covariate groups and values to tabulate: MCMC
        vals = np.arange(ref.lo, hi + 1, dtype=float)
        logh = np.array([ref.logh(v) for v in vals])
        F, at = [], 0                       # G[group, value, statistic]
        for t in terms:
            k = len(t.names)
            fv = t.f(vals) if isinstance(t, VDyadic) else t.test(vals).astype(float)
            F.append(fv[None, :, None] * U[:, None, at:at + k])
            at += k
        G = np.concatenate(F, 2)
        gobs = G[grp, ob].sum(0)

        def fit_at(th):
            L = G @ th + logh
            m = L.max(1, keepdims=True)
            P = np.exp(L - m)
            Z = P.sum(1, keepdims=True)
            P /= Z
            E = np.einsum("pv,pvk->pk", P, G)
            D = G - E[:, None, :]
            C = np.einsum("pvk,pvl->kl", D * (cnt[:, None] * P)[:, :, None], D)
            ll = float(th @ gobs - cnt @ (np.log(Z[:, 0]) + m[:, 0]))
            return ll, gobs - cnt @ E, C, P[:, -1]

        ll, g, C, tail = fit_at(theta)
        for _ in range(iterations):
            Ce = C[np.ix_(est, est)]
            if np.any(np.diag(Ce) <= 1e-12):
                return None                 # a statistic the model can't vary: MCMC says why
            step = np.linalg.solve(Ce, g[est])
            for _ in range(40):
                th2 = theta.copy()
                th2[est] += step
                r2 = fit_at(th2)
                if r2[0] >= ll - 1e-10:
                    break
                step /= 2
            theta, (ll, g, C, tail) = th2, r2
            if np.max(np.abs(step)) < 1e-9:
                break
        else:
            return None
        if math.isfinite(ref.hi) or tail.max() < 1e-12:
            break
        if hi > 4000:
            return None
        hi *= 2                              # mass left at the cut: widen the support and refit
    cov = np.full((len(names), len(names)), np.nan)
    cov[np.ix_(est, est)] = np.linalg.inv(C[np.ix_(est, est)])
    notes = []
    loglik = None
    if ref.proper:
        loglik = ll - fit_at(np.zeros(len(theta)))[0]
        notes.append("The log-likelihood is relative to the reference measure (every coefficient 0), as statnet "
                     "gives it: compare it only between models with the same reference.")
    L = G @ theta + logh
    P = np.exp(L - L.max(1, keepdims=True))
    mean = (P @ vals / P.sum(1))[grp]       # each dyad's expected value under the fit
    return {"theta": theta, "cov": cov, "notes": notes, "loglik": loglik, "fixed": fixed, "nobs": len(ob),
            "method": f"maximum likelihood (the terms are dyad-independent: exact, without MCMC), {ref.name} "
                      "reference", "samples": None, "observed": sum(q.stats() for q in problems),
            "statnames": [nm for t in terms for nm in t.names],
            "fitted": mean, "residuals": y - mean, "y": y, "dyads": dyads[0] if len(problems) == 1 else None}


def _poisson_glm(X, y, theta, fixed, names, ref, iterations=100):
    """A dyad-independent Poisson model with terms linear in the values is a Poisson regression
    (log link) of each dyad's value on its covariates: fitted by IRLS, as R's glm, with no table of
    values (counts in the hundreds of thousands are fine). Offsets (fixed coefficients) enter the
    linear predictor. None if it doesn't converge (an estimate off at infinity: MCMC says why)."""
    est = ~fixed
    off = X[:, fixed] @ theta[fixed] if fixed.any() else np.zeros(len(y))
    Xe = X[:, est]
    if np.linalg.matrix_rank(Xe) < Xe.shape[1]:
        return None                         # a statistic the model can't vary: MCMC says why
    mu = y + 0.1                            # glm's start
    eta_ = np.log(mu)
    dev = math.inf
    for _ in range(iterations):
        z = eta_ - off + (y - mu) / mu
        XtW = Xe.T * mu
        b = np.linalg.solve(XtW @ Xe, XtW @ z)
        eta_ = Xe @ b + off
        if eta_.max() > 700:
            return None
        mu = np.exp(eta_)
        d = 2 * float(np.sum(np.where(y > 0, y * np.log(np.where(y > 0, y, 1) / mu), 0) - (y - mu)))
        if abs(d - dev) <= 1e-10 * (abs(d) + 0.1):
            break
        dev = d
    else:
        return None
    th = theta.copy()
    th[est] = b
    cov = np.full((len(names), len(names)), np.nan)
    cov[np.ix_(est, est)] = np.linalg.inv((Xe.T * mu) @ Xe)
    lgy = np.array([math.lgamma(v + 1) for v in y])
    ll_glm = float(np.sum(y * eta_ - mu - lgy))       # R's logLik(glm)
    k = int(est.sum())

    def poisson_dev(m):
        return 2 * float(np.sum(np.where(y > 0, y * np.log(np.where(y > 0, y, 1) / m), 0) - (y - m)))
    # glm's null model: the intercept alone (a constant column, e.g. sum) with the offsets, else the offsets alone
    icpt = bool(len(y)) and any(np.ptp(c) == 0 and c[0] != 0 for c in Xe.T)
    mu0 = np.exp(off) * (y.sum() / np.exp(off).sum() if icpt else 1.0)
    notes = [f"Deviance {d:.2f} on {len(y) - k} degrees of freedom; on R's glm scale the log-likelihood is "
             f"{ll_glm:.2f} and AIC {-2 * ll_glm + 2 * k:.2f}.",
             "The log-likelihood is relative to the reference measure (every coefficient 0), as statnet "
             "gives it: compare it only between models with the same reference."]
    resid = np.sign(y - mu) * np.sqrt(np.maximum(2 * (np.where(y > 0, y * np.log(np.where(y > 0, y, 1) / mu), 0)
                                                     - (y - mu)), 0))
    return {"theta": th, "cov": cov, "notes": notes, "loglik": float(np.sum(y * eta_ - mu + 1)), "fixed": fixed,
            "nobs": len(y), "method": f"maximum likelihood (a Poisson regression: the terms are dyad-independent "
                                      f"and linear in the values; exact, by IRLS), {ref.name} reference",
            "samples": None, "observed": X.T @ y, "statnames": names,
            "fitted": mu, "residuals": resid, "y": y, "deviance": d, "glm_loglik": ll_glm,
            "glm_aic": -2 * ll_glm + 2 * k, "null_deviance": poisson_dev(mu0), "df_null": len(y) - int(icpt),
            "df_residual": len(y) - k}


CONSTRAINTS = ("edges, degrees, bd(maxout=, maxin=, minout=, minin=), blockdiag(field), blocks(field, levels2=[[a, b]]), "
               "fixallbut(x), Dyads(fix=terms, vary=terms), egocentric(field), observed")


def read_constraints(spec, A, nodes, directed, values, relation, missing, mode1=None):
    """statnet's constraints= (written from its documentation), a formula or its string:
    (free mask, proposal, bounds). Dyad masks multiply; edges keeps the tie count, degrees every degree,
    bd(...) bounds the degrees."""
    n = len(A)
    free = np.ones((n, n), bool)
    proposal, bounds = "tnt", None
    if spec is None:
        return free, proposal, bounds

    def dyads_of(f):
        """Dyads that change any statistic of a dyad-independent formula (Dyads(fix=, vary=))."""
        terms = parse(f, None, nodes, directed, values, relation, mode1)
        if any(t.dependent for t in terms):
            raise GuessError("Dyads(...) takes dyad-independent terms (nodematch, nodemix, edgecov, ...)")
        return np.concatenate([t.all(np.zeros((n, n)), directed) for t in terms], -1).any(-1)

    for t in as_formula(spec):
        name, args, kw = t.name, t.args, t.kw
        if name == "Dyads":
            given = dict(kw)
            if args:
                given.setdefault("fix", args[0])
            if not given or set(given) - {"fix", "vary"}:
                raise GuessError("Dyads takes fix= and/or vary=, e.g. Dyads(fix=nodematch(dept))")
            vary = np.zeros((n, n), bool)
            if "fix" in given:
                vary |= ~dyads_of(given["fix"])
            if "vary" in given:
                vary |= dyads_of(given["vary"])
            free &= vary
            continue
        if name == "edges":
            proposal = "degrees" if proposal == "degrees" else "edges"
        elif name == "degrees":
            proposal = "degrees"
        elif name == "bd":
            if args or set(kw) - {"maxout", "maxin", "minout", "minin"}:
                raise GuessError("bd takes maxout=, maxin=, minout= and minin=, e.g. bd(maxout=3)")

            def bound(k, default):
                v = kw.get(k)
                if v is None:
                    return np.full(n, default, float)
                vals = v if isinstance(v, list) else [v] * n
                if len(vals) != n:
                    raise GuessError(f"bd: {k} is a number or one per node ({n})")
                return np.array([default if x is None else float(x) for x in vals])
            bounds = (bound("minout", 0), bound("maxout", math.inf), bound("minin", 0), bound("maxin", math.inf))
            outd, ind = A.sum(1), A.sum(0)
            if np.any(outd < bounds[0]) or np.any(outd > bounds[1]) or (
                    directed and (np.any(ind < bounds[2]) or np.any(ind > bounds[3]))):
                raise GuessError("the observed network breaks the degree bounds of bd(...)")
        elif name in ("blockdiag", "blocks", "egocentric"):
            if len(args) != 1:
                raise GuessError(f"{name} takes a node field, e.g. {name}(dept)")
            v = values(str(args[0]), False)
            if name == "egocentric":
                if kw:
                    raise GuessError("egocentric takes a node field only")
                ego = np.array([bool(x) for x in v])
                free &= ~(ego[:, None] | ego[None, :])
            elif name == "blockdiag":
                if kw:
                    raise GuessError("blockdiag takes a node field only")
                same = np.array([[a == b for b in v] for a in v])
                if (A * ~same).any():
                    raise GuessError(f"blockdiag({args[0]}): some ties join different {args[0]} values")
                free &= same
            else:
                if set(kw) - {"levels2"}:
                    raise GuessError("blocks takes a node field and levels2=, the pairs of values whose dyads are fixed")
                cells = kw.get("levels2", False)
                if cells is True:
                    free[:] = False
                elif cells is not False:
                    pairs = cells if cells and isinstance(cells[0], list) else [cells]
                    for pr in pairs:
                        if not isinstance(pr, list) or len(pr) != 2:
                            raise GuessError("blocks: levels2 is a list of value pairs, e.g. levels2=[[1, 2], [2, 2]]")
                        a, b = (np.array([x == pr[0] for x in v]), np.array([x == pr[1] for x in v]))
                        hit = a[:, None] & b[None, :]
                        free &= ~(hit | hit.T) if not directed else ~hit
        elif name == "fixallbut":
            if len(args) not in (1, 2) or kw:
                raise GuessError("fixallbut takes the dyads free to vary, as edgecov takes a relation: fixallbut(x)")
            M = np.asarray(relation(args[0], str(args[1]) if len(args) == 2 else None), float) != 0
            free &= M if directed else (M | M.T)
        elif name == "observed":
            free &= ~(missing | missing.T)
        else:
            raise GuessError(f"unknown constraint {name!r}; constraints: {CONSTRAINTS}")
    return free, proposal, bounds


def _autocorr(x):
    """(lag-1 autocorrelation, effective sample size) of a chain, the size by Geyer's
    (1992) initial positive sequence."""
    n = len(x)
    x = x - x.mean()
    v = float(x @ x) / n
    if v == 0:
        return 0.0, float(n)
    rho = [float(x[:-t] @ x[t:]) / n / v for t in range(1, n // 2)]
    s = 0.0
    for m in range(0, len(rho) - 1, 2):
        pair = rho[m] + rho[m + 1]
        if pair <= 0:
            break
        s += pair
    return (rho[0] if rho else 0.0), n / (1 + 2 * s) if s > 0 else float(n)


def _acf(x, lag):
    """The autocorrelation of a chain at lag (as R's acf: mean removed, divided by n)."""
    x = x - x.mean()
    v = float(x @ x)
    return float(x[:-lag] @ x[lag:]) / v if v and 0 < lag < len(x) else None


def _spectrum0(x):
    """A chain's spectral density at frequency 0, the variance its mean has times n: an
    autoregressive model by Yule-Walker (Levinson-Durbin), order by AIC up to 10 log10(n), as
    coda's spectrum0.ar."""
    x = np.asarray(x, float)
    n = len(x)
    x = x - x.mean()
    pmax = min(n - 1, int(10 * math.log10(max(n, 1))))
    r = np.array([x[:n - k] @ x[k:] / n for k in range(pmax + 1)])
    if n < 3 or r[0] <= 0:
        return 0.0
    phi, v = np.zeros(0), r[0]
    best = (n * math.log(v), 0, phi, v)
    for k in range(1, pmax + 1):
        a = (r[k] - phi @ r[k - 1:0:-1]) / v
        phi = np.append(phi - a * phi[::-1], a)
        v *= 1 - a * a
        if v <= 0:
            break
        if n * math.log(v) + 2 * k < best[0]:
            best = (n * math.log(v) + 2 * k, k, phi, v)
    _, p, phi, v = best
    return v * n / (n - p - 1) / (1 - phi.sum()) ** 2


def _spectrum0_mv(X):
    """The multivariate spectral density at 0 of a chain (rows: draws) from a vector
    autoregression fitted by Yule-Walker (as R's ar), its innovation variance scaled by
    n / (n - (p+1)k); at a given order this equals statnet's spectrum0.mvar."""
    # shortcut: order by AIC with at most one parameter per ten draws; R's own AIC isn't documented,
    # this reproduces its choices on Geweke windows. A least-squares fit with AIC's own order
    # overfitted the 10% window of correlated statistics and made the joint Geweke test reject.
    X = np.asarray(X, float)
    X = X - X.mean(0)
    n, k = X.shape
    pmax = max(0, min(int(10 * math.log10(max(n, 1))), n // (10 * k) - 1))
    G = [X[:n - h].T @ X[h:] / n for h in range(pmax + 1)]      # G[h] = Cov(x_t, x_{t+h})

    def fit(p):
        if p == 0:
            return np.zeros((k, k)), G[0]
        R = np.block([[G[j - i] if j >= i else G[i - j].T for j in range(p)] for i in range(p)])
        rhs = np.hstack([G[h].T for h in range(1, p + 1)])
        A = np.linalg.solve(R.T, rhs.T).T
        return sum(A[:, j * k:(j + 1) * k] for j in range(p)), G[0] - A @ rhs.T
    best = None
    for p in range(pmax + 1):
        try:
            A, S = fit(p)
        except np.linalg.LinAlgError:
            break
        sign, logdet = np.linalg.slogdet(S)
        if sign <= 0:
            break
        if best is None or n * logdet + 2 * p * k * k < best[0]:
            best = (n * logdet + 2 * p * k * k, p, A, S)
    if best is None:
        return G[0]
    _, p, A, S = best
    M = np.linalg.inv(np.eye(k) - A)
    return M @ (S * n / max(n - (p + 1) * k, 1)) @ M.T


def _geweke(X, frac1=0.1, frac2=0.5):
    """Geweke's (1992) test that a chain's start and end have the same mean, as coda's
    geweke.diag: (z per column, joint chi-squared, df, joint p); windows of the first 10% and
    the last 50%, each mean's variance from its spectral density at 0."""
    from .saom import chi2_p
    n = len(X)
    A, B = X[:math.ceil(1 + frac1 * (n - 1))], X[math.floor(n - frac2 * (n - 1)) - 1:]
    d = A.mean(0) - B.mean(0)
    v = np.array([_spectrum0(A[:, c]) / len(A) + _spectrum0(B[:, c]) / len(B) for c in range(X.shape[1])])
    z = [float(d[c] / math.sqrt(v[c])) if v[c] > 0 else None for c in range(len(d))]
    live = np.flatnonzero(v > 0)
    if not len(live):
        return z, None, 0, None
    V = _spectrum0_mv(A[:, live]) / len(A) + _spectrum0_mv(B[:, live]) / len(B)
    chi = float(d[live] @ np.linalg.pinv(V) @ d[live])
    return z, chi, len(live), chi2_p(chi, len(live))


def _density(x, points=60):
    """A Gaussian kernel density (Silverman's bandwidth) as (x, density) points."""
    x = np.asarray(x, float)
    h = 1.06 * x.std() * len(x) ** -0.2 or 1.0
    grid = np.linspace(x.min() - 3 * h, x.max() + 3 * h, points)
    d = np.exp(-0.5 * ((grid[:, None] - x[None, :]) / h) ** 2).sum(1) / (len(x) * h * math.sqrt(2 * math.pi))
    return [(round(float(a), 6), float(b)) for a, b in zip(grid, d)]


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def network(directed=None):
        g = session.graph
        nodes = g._nodes_list()
        if len(nodes) > MAX_NODES:
            raise GuessError(f"ERGMs here handle up to {MAX_NODES} nodes (this graph has {len(nodes)})")
        edges = [(e._n1, e._n2, e._directed) for e in g._edges_list()]
        if directed is None:
            directed = any(d for _a, _b, d in edges)
        return g, nodes, _adjacency(nodes, edges, directed), directed

    def relation(nodes):
        """edgecov's matrix: x as qapRegression takes a relation (a name in the formula may
        be a variable), or an edge field of another graph (attr) matched by node name."""
        def get(x, attr):
            if attr is None:
                v = session.ns.get(x) if isinstance(x, str) else None
                named = (hasattr(v, "values") and hasattr(v, "nodes")) or is_plain_matrix(v) or is_named_matrix(v)
                return session.dyadic_relation(v if named else x,
                                               nodes, "edgecov")[0]
            ws = getattr(session, "workspaces", None)
            if not ws or x not in ws["stored"]:
                raise GuessError(f"edgecov: no other graph {x!r} (edgecov(graph, field) reads that graph's edge field)")
            data = ws["stored"][x]
            idx = {n._name: i for i, n in enumerate(nodes)}
            M = np.zeros((len(nodes), len(nodes)))
            for e in data["edges"]:
                s, t = data["nodes"][e["s"]], data["nodes"][e["t"]]
                a, b, val = idx.get(s["name"]), idx.get(t["name"]), (e.get("vals") or {}).get(attr)
                if a is None or b is None or val is None or not (e.get("alive", True) and s.get("alive", True)
                                                                  and t.get("alive", True)):
                    continue
                try:
                    M[a, b] += float(val)
                except (TypeError, ValueError):
                    raise GuessError(f"edgecov: {attr} in {x!r} has values that aren't numbers") from None
                if not e["d"] and a != b:
                    M[b, a] += float(val)
            return M
        return get

    def mcmc_defaults(n, samples, interval, burnin, valued=False):
        dyads = n * (n - 1) // 2
        # a value proposal moves one dyad by a little, so valued chains need about two sweeps per network
        # binary: statnet's 1024 toggles between draws and 16 x that to burn in; fewer gave draws so alike
        # (lag-1 autocorrelation 0.98 on Lazega) that gof drifted far from a converged fit (SAND 6.11)
        step = max(100, min(4000, 2 * dyads)) if valued else 1024
        return (int(samples), int(interval or step),
                int(burnin if burnin is not None else max(16 * step if not valued else 2000, min(50000, 5 * dyads))))

    def multi_network(g, nodes, A, directed, layers, networks):
        """(adjacency, free dyads, Multi) of a multilayer (layers=) or multi-network (networks=) model."""
        from .model import EDGE, NODE, as_field
        if layers is not None and networks is not None:
            # shortcut: one or the other; ergm.multi nests them (Networks of Layers) if ever asked
            raise GuessError("give layers= or networks=, not both")
        n = len(nodes)
        if networks is not None:
            f = as_field(g, networks, "networks=", kinds=(NODE,))
            v = [f.get(x) for x in nodes]
            if None in v:
                raise GuessError(f"networks={f.name}: every node needs a value (its network)")
            labels = _levels(v)
            code = np.array([labels.index(x) for x in v])
            same = code[:, None] == code[None, :]
            if (A * ~same).any():
                raise GuessError(f"networks={f.name}: some ties join nodes of different networks")
            return A, same, Multi(f.name, nets=[(lab, np.flatnonzero(code == k)) for k, lab in enumerate(labels)])
        idx = {v: i for i, v in enumerate(nodes)}
        if isinstance(layers, (list, tuple)):       # 0/1 edge fields, a layer each (Lazega's advice, friendship, ...)
            fs = [as_field(g, x, "layers=", kinds=(EDGE,)) for x in layers]
            if len(fs) < 2:
                raise GuessError("layers= takes one edge field whose values are the layers, or a list of 0/1 fields")
            field, names = None, [x.name for x in fs]
            edges = [(e, x.name) for x in fs for e in g._edges_list() if x.get(e) not in (None, 0, False, "", "0")]
        else:
            f = as_field(g, layers, "layers=", kinds=(EDGE,))
            field = f.name
            edges = [(e, f.get(e)) for e in g._edges_list() if f.get(e) is not None]
            names = _levels([v for _e, v in edges])
        if not edges:
            raise GuessError(f"layers={field or ', '.join(names)}: no edge is in a layer")
        B = np.zeros((len(names) * n,) * 2)
        for e, v in edges:
            i, j, o = idx.get(e._n1), idx.get(e._n2), names.index(v) * n
            if i is None or j is None or i == j:
                continue
            B[o + i, o + j] = 1
            if not (directed and e._directed):
                B[o + j, o + i] = 1
        free = np.kron(np.eye(len(names)), np.ones((n, n))) > 0
        return B, free, Multi(field, layers=names, n=n)

    def multi_title(multi):
        if multi is None:
            return ""
        if multi.layers is not None:
            return (f"\n{len(multi.layers)} layers of {multi.field or 'edge fields'}: "
                    f"{', '.join(map(str, multi.layers))}")
        return f"\n{len(multi.nets)} networks of {multi.field}: {', '.join(str(k) for k, _i in multi.nets)}"

    @cmd
    @takes_formula(formula="terms", constraints="constraints")
    def ergm(formula, estimate=None, samples=500, interval=None, burnin=None, seed=0, bipartite=None,
             constraints=None, offsetCoef=None, missing=None, init=None, target=None, maxit=None, verbose=False,
             loglik=True, response=None, reference=None, layers=None, networks=None, timeout=600, engine="auto",
             directed=None):
        """Fits an exponential random graph model to the graph: how likely each
        tie is given the rest of the network and the nodes' fields. A positive
        estimate means networks with more of that statistic are more likely
        (homophily for nodematch, closure for gwesp). The network is directed
        if any edge is. Returns the fit (fit.coef, fit.se, fit.table);
        ergmGOF(fit) checks it and simulateERGM(fit) draws a network from it.
        fit.loglik and fit.aic are on statnet's scale (relative to the
        model with every coefficient 0); a Poisson fit of dyad-independent
        terms also has R glm's numbers: fit.glm_loglik, fit.glm_aic,
        fit.deviance, fit.null_deviance.
        Written from the published methods (Hunter & Handcock 2006 and
        others; see the manual), up to 3000 nodes.

        Arguments:
            formula    the model's terms joined by +, named as in statnet's
                       ergm: edges, density, mutual, asymmetric, sender,
                       receiver, triangle, ttriple, ctriple, transitive,
                       intransitive, m2star, cycle(k), triadcensus, balance,
                       kstar(k), istar(k), ostar(k), degree(k), idegree(k),
                       odegree(k), degrange(from, to), idegrange,
                       odegrange, concurrent, isolates, gwdegree(decay),
                       gwidegree, gwodegree, esp(k), dsp(k), nsp(k),
                       gwesp(decay), gwdsp(decay), gwnsp(decay),
                       nodematch(field), nodemix(field), nodefactor(field),
                       nodeifactor, nodeofactor, nodecov(field), nodeicov,
                       nodeocov, absdiff(field), absdiffcat(field),
                       edgecov(x), dyadcov(x), and for two-mode networks
                       b1factor(field), b2factor, b1cov(field), b2cov,
                       b1star(k), b2star(k), gwb1degree(decay), gwb2degree.
                       Operators: F(terms, filter) counts terms on the
                       dyads a filter passes (absdiff(grade) < 1, not
                       nodematch(group)); S(terms, group == "a") on a
                       subgraph; Symmetrize(terms, "weak") on a directed
                       network made undirected; a:b and a*b interact
                       dyad-independent terms; Sum(terms, label). A
                       field expression is a covariate: nodecov(wealth^2).
                       k may be a list, e.g. esp([0, 1, 2]), for one term
                       each. nodematch(field, diff=true) gives each value
                       its own homophily term. Factor terms (nodefactor,
                       nodeifactor, nodeofactor, nodemix, nodematch,
                       b1factor, b2factor) take levels=[values to keep];
                       levels=-1 drops the first value, levels=true keeps
                       all. On directed networks the shared-partner terms
                       (esp, dsp, nsp, gwesp, gwdsp, gwnsp) count partners k
                       of i->j with i->k->j (type="OTP", the default), or
                       type="ITP" (j->k->i), "OSP" (i->k, j->k), "ISP"
                       (k->i, k->j). transitive and intransitive count
                       two-paths i->j->k closed or not by i->k, as statnet
                       computes them. edgecov(x) and dyadcov(x) are a value
                       for each pair of nodes, given as qapRegression takes
                       a relation (an edge field, another graph's name, a
                       matrix), or edgecov(graph, field) for an edge field
                       of another graph.
                       sender and receiver give each node (but the first) its
                       own out-tie and in-tie effect, so "edges + sender +
                       receiver + mutual" is Holland & Leinhardt's p1 model
                       (directed networks, up to 200 nodes).
                       offset(term) fixes a term's coefficient at its value
                       in offsetCoef, e.g. "offset(edges) + triangle".
                       gwesp(0.5) and the other gw terms hold the decay
                       fixed; gwesp(0.5, fixed=false) or gwesp() estimate it
                       too (coefficients gwesp and gwesp.decay, a curved
                       model; 0.5 is then the starting value; cutoff= caps
                       the counts, 30 by default). triangles is triangle
            estimate   "MPLE" (pseudo-likelihood, fast; the exact MLE when no
                       term depends on other ties) or "MLE" (by MCMC); default:
                       "MLE" when a term depends on other ties, else "MPLE"
            samples    how many simulated networks each MCMC step uses
            interval   how many tie toggles between simulated networks
                       (default: from the number of node pairs)
            burnin     how many toggles before the first simulated network
                       (default: from the number of node pairs)
            seed       random seed for the MCMC
            bipartite  for a two-mode network, the node field saying which
                       side each node is on (its first value is statnet's
                       first mode, as in twoModeStats); only ties between
                       the sides vary
            constraints  which networks the model ranges over, as statnet's
                       constraints joined by +: "edges" (the tie count is
                       fixed), "degrees" (every degree is fixed),
                       "bd(maxout=3)" (degrees bounded: maxout, maxin,
                       minout, minin; undirected networks use the out
                       ones), "blockdiag(dept)" (only ties within a
                       group vary), "blocks(dept, levels2=[[a, b]])" (ties
                       between those values stay as observed),
                       "fixallbut(x)" (only the dyads of relation x vary),
                       "Dyads(fix=nodematch(dept))" or "Dyads(vary=...)"
                       (dyad-independent terms say which dyads vary),
                       "egocentric(field)" (dyads of nodes where field is
                       true stay as observed), "observed" (missing dyads
                       stay empty). Statistics a constraint holds constant
                       get 0, as in statnet
            offsetCoef  the coefficients of the offset(...) terms, in order:
                       a number or a list; -inf forbids the statistic (no
                       network has more than the least possible), inf
                       forces it
            missing    the ties nobody observed (statnet's NA edges): an
                       edge field, whose edges with the value true or no
                       value mark their pair of nodes unobserved (they
                       aren't ties), or nodes whose ties are unknown
                       (directed: the ties they send). The MPLE leaves
                       those dyads out and the MLE samples them
                       (Handcock & Gile 2010)
            init       where the MCMC starts: "MPLE" (default), "CD"
                       (contrastive divergence), or the starting
                       coefficients (a list in the fit's order, or
                       {"edges": -2})
            target     fit to these statistics instead of the network's:
                       one per statistic (a list) or {"edges": 40}; exact
                       when every term is dyad-independent. The graph may
                       be empty (then say directed=true if it is)
            maxit      the most MCMC iterations; by default 20, and if
                       they don't converge from the MPLE, up to 30 more
                       with Hummel, Hunter & Handcock's (2012) stepping
            verbose    true prints a line per MCMC iteration
            loglik     false skips the log-likelihood (AIC, BIC) of a fit
                       by MCMC, which takes 16 more samples (bridge
                       sampling)
            response   an edge field of counts: fits a valued ERGM
                       (Krivitsky 2012) to its values (no edge: 0), exactly
                       when every term is dyad-independent, else by MCMC,
                       with the valued terms sum, nonzero (edges is
                       nonzero), atleast(k), atmost(k), greaterthan(k),
                       equalto(k, tolerance=0), ininterval(lower, upper,
                       open=[true, true]), CMP, mutual(form="min") (also
                       "nabsdiff", "product", "geometric"),
                       transitiveweights(twopath, combine, affect) and
                       cyclicalweights (twopath "min" or "geomean",
                       combine "max" or "sum", affect "min" or "geomean"),
                       nodecovar, nodeocovar, nodeicovar (center=true,
                       transform="sqrt"), B(terms) for binary terms of the
                       network of nonzero values, and nodematch, nodemix,
                       nodefactor, nodeifactor, nodeofactor, nodecov,
                       nodeicov, nodeocov, absdiff, absdiffcat, edgecov,
                       sender, receiver with form="sum" (the values,
                       default) or form="nonzero". Constraints that fix
                       dyads work; missing=, target= and the edges,
                       degrees and bd constraints don't yet
            reference  a valued model's reference measure, the
                       distribution of a dyad's value when every
                       coefficient is 0: "Poisson" (default),
                       "Binomial(3)" (3 trials), "Geometric" or
                       "DiscUnif(0, 3)"
            layers     a multilayer model (Krivitsky, Koehly & Marcum 2020;
                       statnet's ergm.multi): the edge field whose values
                       are the layers (relation = advice, friends, ...),
                       one network per value on the same nodes, or a list
                       of 0/1 edge fields, a layer each (layers=[advice,
                       friendship, cowork], as loadStatnetData("Lazega")
                       gives them). Terms
                       inside L(terms, layer) count on one layer, e.g.
                       L(edges, friends), or on a logical one: advice &
                       friends (both), advice | friends (either), advice &
                       ~friends (not), xor(a, b), t(advice) (reversed),
                       sums and comparisons ((a + b + c) > 1); a list,
                       L(edges, [advice, friends]), sums the layers, and
                       L(edges) counts on every layer. Cross-layer terms:
                       CMBL(layers) (Conway-Maxwell-Binomial dependence of
                       a dyad's layers), mutualL([a, b]) (a tie in a
                       reciprocated in b), twostarL([a, b], "out")
                       (two-stars across layers; "in", "path"). A term
                       outside L is summed over the layers, as statnet's
            networks   a model of several networks (Krivitsky, Coletti &
                       Hens 2023; ergm.multi's Networks): the node field
                       saying which network each node is in (no ties
                       between networks). N(terms) sums the terms over the
                       networks (one pooled coefficient); N(terms, ~lm)
                       makes the coefficients depend on network
                       covariates, an R-style formula of n (the network's
                       size) and node fields with one value per network:
                       N(edges, ~log(n)), N(edges, ~I(n <= 20) + region),
                       N(mutual, ~0 + factor(network)) (one coefficient
                       per network). ergmGOF(fit) checks each network
                       (statnet's gofN)
            timeout    the most seconds the fit may take (default 600;
                       None: no limit): a fit that hasn't converged by then
                       stops with an error. A model whose simulated
                       networks fill up (or empty out) stops sooner, with
                       a message saying it looks degenerate
            engine     the MCMC sampler: "auto" (default) the compiled one
                       when every term has a compiled version, else
                       Python's; "python" always Python's; "kernel" the
                       compiled one or an error saying why not
            directed   true or false: whether the network is directed
                       (default: directed if any edge is), e.g. for an
                       empty graph and target=

        Example: ergm("edges + nodematch(dept) + gwesp(0.5)", constraints="bd(maxout=5)")"""
        formula = as_formula(formula)
        if (layers is not None or networks is not None) and response is not None:
            raise GuessError("layers= and networks= are for binary models")     # shortcut: binary only until asked
        if layers is not None and (bipartite, constraints, missing) != (None, None, None):
            # shortcut: the block network of layers takes no constraints yet; add them if asked
            raise GuessError("a multilayer model (layers=) takes no bipartite=, constraints= or missing= yet")
        if networks is not None and bipartite is not None:
            raise GuessError("a multi-network model (networks=) isn't for two-mode networks yet")
        if response is not None:
            return valued_ergm(formula, response, reference, estimate, samples, interval, burnin, seed, bipartite,
                               constraints, offsetCoef, missing, init, target, maxit, verbose, loglik, timeout, engine)
        if reference is not None:
            raise GuessError("reference= is for valued models: give the edge field with response=")
        if directed not in (None, True, False):
            raise GuessError("directed should be true or false")
        g, nodes, A, directed = network(directed)
        free, mode1 = np.ones_like(A, bool), None
        if bipartite is not None:
            free, mode1 = two_mode(g, nodes, A, bipartite)
        miss = np.zeros_like(A, bool)
        if missing is not None:
            A, miss = missing_dyads(g, nodes, directed, missing)
        multi = None
        if layers is not None or networks is not None:
            A, mfree, multi = multi_network(g, nodes, A, directed, layers, networks)
            free, miss = (mfree, np.zeros_like(A, bool)) if layers is not None else (free & mfree, miss)
        rel = relation(nodes)
        terms = parse(formula, g, nodes, directed, relation=rel, mode1=mode1, multi=multi)
        cfree, proposal, bounds = read_constraints(
            constraints, A, nodes, directed, lambda name, numeric: _values(g, nodes, name, numeric), rel, miss, mode1)
        prob = Problem(A, free & cfree, terms, directed, proposal, bounds, miss)
        samples, interval, burnin = mcmc_defaults(len(A), samples, interval, burnin)
        with deadline(timeout), use_engine(engine):
            r = _estimate([prob], estimate, samples, interval, burnin, seed, offsetCoef, init, target, maxit, verbose,
                          loglik)
        title = (f"ERGM: {formula}\n{len(nodes)} nodes, {int(A.sum() if directed else A.sum() / 2)} ties, "
                 f"{'directed' if directed else 'undirected'}"
                 + (f", {int(prob.missing.sum())} dyads missing" if prob.missing.any() else "")
                 + (f"\nconstraints: {constraints}" if constraints is not None else "") + multi_title(multi))
        fit = Fit(title, coef_names(terms), r["theta"], r["cov"], r["method"], r["notes"], [("ergm", prob)],
                  r["loglik"], r["fixed"], r["nobs"])
        fit.nodes, fit.directed, fit.mcmc = nodes, directed, (samples, interval, burnin)
        fit.eta = eta(terms, fit.theta)
        fit.statnames = [nm for t in terms for nm in t.names]
        fit.samples, fit.observed = r.get("samples"), r.get("observed")
        fit.model, fit.multi, fit.engine = formula, multi, engine_used()
        return fit

    def two_mode(g, nodes, A, bipartite):
        """(free dyads, first-mode mask) for bipartite=."""
        from .twomode import side_field
        f, vals = side_field(g, bipartite, "ergm(..., bipartite=field)")
        if any(f.get(v) is None for v in nodes):
            raise GuessError(f"every node needs a {f.name} value for a two-mode ERGM")
        mode1 = np.array([f.get(v) == vals[0] for v in nodes])
        if (A * (mode1[:, None] == mode1[None, :])).any():
            raise GuessError(f"some ties join two nodes with the same {f.name}: not a two-mode network")
        return mode1[:, None] != mode1[None, :], mode1       # only ties between the modes can form

    def valued_net(g, nodes, directed, response, what):
        """(the edge field, the valued network Y) of response=; parallel edges add up."""
        from .model import EDGE, as_field
        f = as_field(g, response, f"{what}(..., response=)", kinds=(EDGE,))
        idx = {v: i for i, v in enumerate(nodes)}
        Y = np.zeros((len(nodes), len(nodes)))
        for e in g._edges_list():
            i, j, v = idx.get(e._n1), idx.get(e._n2), f.get(e)
            if i is None or j is None or i == j:
                continue
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                raise GuessError(f"{what}(..., response={f.name}): every edge needs a number ({v!r} isn't one)")
            Y[i, j] += v
            if not (directed and e._directed):
                Y[j, i] += v
        return f, Y

    def valued_ergm(formula, response, reference, estimate, samples, interval, burnin, seed, bipartite,
                    constraints, offsetCoef, missing, init, target, maxit, verbose, loglik, timeout, engine):
        from .model import EDGE, as_field
        for name, v in (("missing", missing), ("target", target)):
            if v is not None:
                # shortcut: valued fits take neither yet; add them (as in binary fits) if asked
                raise GuessError(f"{name}= isn't available for valued models (response=) yet")
        if estimate is not None and str(estimate).upper() != "MLE":
            raise GuessError('a valued model has no pseudo-likelihood: estimate="MLE" (MCMC) only')
        ref = read_reference("Poisson" if reference is None else reference)
        g, nodes, _, directed = network()
        f, Y = valued_net(g, nodes, directed, response, "ergm")
        free, mode1 = np.ones_like(Y, bool), None
        if bipartite is not None:
            free, mode1 = two_mode(g, nodes, Y != 0, bipartite)
        rel = relation(nodes)
        terms = parse(formula, g, nodes, directed, relation=rel, mode1=mode1, valued=True)
        cfree, proposal, bounds = read_constraints(
            constraints, (Y != 0).astype(float), nodes, directed, lambda name, numeric: _values(g, nodes, name, numeric),
            rel, np.zeros_like(Y, bool), mode1)
        if proposal != "tnt" or bounds is not None:
            # shortcut: only constraints that fix dyads; edges/degrees/bd need valued swap proposals
            raise GuessError("valued models take only the constraints that fix dyads (blockdiag, blocks, "
                             "fixallbut, Dyads, egocentric, observed)")
        prob = ValuedProblem(Y, free & cfree, terms, directed, ref)
        ref.check(Y, prob.free)
        samples, interval, burnin = mcmc_defaults(len(nodes), samples, interval, burnin, valued=True)
        with deadline(timeout), use_engine(engine):
            r = _estimate_valued([prob], samples, interval, burnin, seed, offsetCoef, init, maxit, verbose, loglik)
        m = _pairs(len(Y), directed)
        title = (f"ERGM: {formula}\n{len(nodes)} nodes, {int((Y[m] != 0).sum())} nonzero ties, "
                 f"{'directed' if directed else 'undirected'}; values: {f.name}, {ref.name} reference"
                 + (f"\nconstraints: {constraints}" if constraints is not None else ""))
        fit = Fit(title, coef_names(terms), r["theta"], r["cov"], r["method"], r["notes"], [("ergm", prob)],
                  r["loglik"], r["fixed"], r["nobs"])
        fit.nodes, fit.directed, fit.mcmc = nodes, directed, (samples, interval, burnin)
        fit.eta = eta(terms, fit.theta)
        fit.statnames, fit.samples, fit.observed = r["statnames"], r["samples"], r["observed"]
        fit.response, fit.reference = f.name, ref.name
        fit.model, fit.engine = formula, engine_used()
        if r.get("dyads") is not None:
            # as R's fitted() and residuals(): each dyad's expected value (deviance residuals for the Poisson regression)
            ii, jj = r["dyads"]
            fit.fitted = [Row(source=nodes[i], target=nodes[j], value=float(v), fitted=float(m), residual=float(e))
                          for i, j, v, m, e in zip(ii, jj, r["y"], r["fitted"], r["residuals"])]
            fit.deviance = r.get("deviance")
        for key in ("glm_loglik", "glm_aic", "null_deviance", "df_null", "df_residual"):
            if key in r:                        # R's glm numbers, for a Poisson fit by IRLS
                setattr(fit, key, r[key])
        return fit

    def missing_dyads(g, nodes, directed, missing):
        """(adjacency without the unobserved dyads' ties, unobserved dyads) from missing=."""
        from .model import EDGE, Field, Node, as_field, elements_of
        idx = {v: i for i, v in enumerate(nodes)}
        n = len(nodes)
        miss = np.zeros((n, n), bool)
        edges = g._edges_list()
        keep = edges
        if isinstance(missing, (str, Field)):
            f = as_field(g, missing, "ergm(..., missing=)", kinds=(EDGE,))
            keep = []
            for e in edges:
                v = f.get(e)
                i, j = idx.get(e._n1), idx.get(e._n2)
                if (v is None or v is True) and i is not None and j is not None:
                    miss[i, j] = True
                    if not (directed and e._directed):
                        miss[j, i] = True
                else:
                    keep.append(e)
        else:
            who = [x for x in elements_of(missing) if isinstance(x, Node)]
            if not who:
                raise GuessError("missing= takes an edge field (true or no value: unobserved) or the nodes whose "
                                 "ties are unknown")
            for v in who:
                if v in idx:
                    miss[idx[v], :] = True
                    if not directed:
                        miss[:, idx[v]] = True
        np.fill_diagonal(miss, False)
        A = _adjacency(nodes, [(e._n1, e._n2, e._directed) for e in keep], directed)
        A[miss] = 0
        return A, miss

    @cmd
    @takes_formula(formation="terms", persistence="terms", targets="terms")
    def tergm(formation, persistence=None, states=None, estimate=None, samples=500, interval=None, burnin=None,
              seed=0, offsetCoef=None, targets=None, target=None):
        """Fits a temporal ERGM to a network saved at several moments
        (saveState), one transition at a time (Krivitsky & Handcock 2014,
        with tergm 4's operators). The model joins operators, each with its
        own terms: Form(...) counts them on the ties of either wave (how ties
        form), Persist(...) on the ties of both waves (how ties last),
        Diss(...) is minus Persist (how ties dissolve), Cross(...) counts them
        on the later wave and Change(...) on the dyads that changed. Form,
        Persist and Diss fit apart (formation on the dyads that were not
        tied, persistence on those that were); Cross and Change make one joint
        fit. Each transition counts; node fields are read at the start of
        each. Returns the fit (fit.model is its formula); simulateTERGM(fit)
        runs it forward and ergmGOF(fit) compares each wave with simulations.

        Arguments:
            formation    the model: operators joined by +, e.g.
                         Form(edges + mutual) + Persist(edges); or the
                         formation terms alone, with persistence's next
            persistence  the persistence terms, when formation holds the
                         formation terms alone: tergm(f, p) is
                         tergm(Form(f) + Persist(p))
            states       the saved states' names in time order, at least two
                         (default: all, in the order saved)
            estimate     "MPLE" or "MLE", as in ergm; "EGMME" fits the
                         model to one network (the graph) instead: the
                         coefficients whose simulated long run matches
                         the targets= statistics (Krivitsky & Handcock
                         2014), with Form, Persist and Diss operators
            samples      how many simulated networks each MCMC step uses
            interval     how many tie toggles between simulated networks
                         (default: from the number of node pairs)
            burnin       how many toggles before the first simulated network
                         (default: from the number of node pairs)
            seed         random seed for the MCMC
            offsetCoef   the coefficients of offset(...) terms in the
                         formula's order, e.g. Persist(offset(edges)) with
                         offsetCoef=[2]
            targets      for EGMME, the statistics to match: terms
                         counted on the network (edges + gwesp(0.5)) or,
                         with target=, across a step (Persist(edges):
                         the ties that last a step); at least as many as
                         the coefficients not fixed by offset()
            target       for EGMME, the targets' values (default: the
                         graph's statistics), e.g. [40, 36] for edges +
                         Persist(edges) when ties last 10 steps on average

        Example: tergm(Form(edges + nodematch(dept)) + Persist(edges), states=["s1", "s2", "s3"])"""
        ENGINES_RUN.clear()
        if estimate == "EGMME" or targets is not None or target is not None:
            if estimate != "EGMME" or persistence is not None or states is not None or targets is None:
                raise GuessError('tergm(model, estimate="EGMME", targets=...) fits one network: the graph '
                                 "(no states= or persistence=)")
            return egmme(tergm_ops(formation), targets, target, offsetCoef, burnin, seed)
        if isinstance(persistence, (list, tuple)) and states is None:      # tergm(model, ["s1", "s2"])
            persistence, states = None, persistence
        if persistence is None:
            ops = tergm_ops(formation)
        else:
            ops = [("Form", as_formula(formation)), ("Persist", as_formula(persistence))]
        g = session.graph
        names_ = list(states) if states is not None else list(g.states)
        waves = None
        if states is None and len(names_) < 2:
            from .ranges import wave_snapshots
            waves = wave_snapshots(g)                     # makeFromWaves: its waves are the states
        if waves:
            names_, snaps = waves
        if len(names_) < 2:
            raise GuessError("tergm needs at least two saved states (saveState(...)) in time order, "
                             "or a graph from makeFromWaves")
        if not waves:
            snaps = [g.state_lookup(s) for s in names_]
        directed = any(e._directed for sn in snaps for e in sn.shown_edges())
        sep = all(k in SEPARABLE for k, _ in ops)
        form, pers, joint, waves = [], [], [], []
        n_form = n_pers = 0
        for st, s0, s1 in zip(names_[1:], snaps, snaps[1:]):
            # nodes matched by name: states saved from graphs loaded one by one hold different node objects
            by0 = {n._name: n for n in s0.nodes}
            nodes = sorted((by0[n._name] for n in s1.nodes if n._name in by0), key=lambda n: n._id)
            if not nodes:
                raise GuessError(f"tergm: states {names_[names_.index(st) - 1]!r} and {st!r} share no nodes")
            if len(nodes) > MAX_NODES:
                raise GuessError(f"ERGMs here handle up to {MAX_NODES} nodes")
            y0 = _adjacency(nodes, [(e._n1, e._n2, e._directed) for e in s0.shown_edges()], directed)
            y1 = _adjacency(nodes, [(by0.get(e._n1._name), by0.get(e._n2._name), e._directed)
                                    for e in s1.shown_edges()], directed)
            values, rel = state_values(g, s0, nodes), relation(nodes)
            bases = [(k, b) for k, f in ops for b in parse(f, g, nodes, directed, values, rel)]
            waves.append((st, nodes, y0, y1, bases))
            ties = int(y0.sum()) // (1 if directed else 2)
            n_pers += ties
            n_form += len(nodes) * (len(nodes) - 1) // (1 if directed else 2) - ties
            if sep:
                terms = [op_term(k, b) for k, b in bases]
                ft, pt = [t for t in terms if op_kind(t) == "Form"], [t for t in terms if op_kind(t) != "Form"]
                if ft:
                    form.append(Problem(np.maximum(y0, y1), y0 == 0, ft, directed))
                if pt:
                    pers.append(Problem(np.minimum(y0, y1), y0 == 1, pt, directed))
            else:
                joint.append(Problem(y1, np.ones_like(y1, bool), [op_term(k, b, y0) for k, b in bases], directed))
        n = max(len(w[1]) for w in waves)
        samples, interval, burnin = mcmc_defaults(n, samples, interval, burnin)
        terms0 = [op_term(k, b) for k, b in waves[0][4]]
        names = coef_names(terms0)
        if sep:
            # separable: formation and persistence are two independent fits; their parts go back in formula order
            cg = np.array([op_kind(t) == "Form" for t in terms0 for _ in t.coef_names], bool)
            sg = np.array([op_kind(t) == "Form" for t in terms0 for _ in t.names], bool)
            fixed0 = np.array([t.offset for t in terms0 for _ in t.coef_names], bool)
            if offsetCoef is not None and not fixed0.any():
                raise GuessError("offsetCoef= gives the coefficients of offset(...) terms, and the formula has none")
            oc = None if offsetCoef is None else _numbers(offsetCoef, int(fixed0.sum()), "offsetCoef")

            def part(probs, m, sd):
                if not probs:
                    return None
                return _estimate(probs, estimate, samples, interval, burnin, sd,
                                 offsetCoef=None if oc is None or not (fixed0 & m).any() else oc[m[fixed0]])
            rf, rp = part(form, cg, seed), part(pers, ~cg, seed + 1)
            p = len(names)
            theta, cov, fixed = np.zeros(p), np.zeros((p, p)), np.zeros(p, bool)
            # the last MCMLE iteration samples more (statnet's last boost): size S by what the parts return
            ns = [len(r["samples"]) for r in (rf, rp) if r is not None and r.get("samples") is not None]
            S, O = np.zeros((min(ns, default=samples), len(sg))), np.zeros(len(sg))
            ll, notes, methods = 0.0, [], []
            for r, m, ms, free in ((rf, cg, sg, n_form), (rp, ~cg, ~sg, n_pers)):
                if r is None:                  # no terms: each of these dyads changes with chance 1/2
                    ll = None if ll is None else ll + free * math.log(0.5)
                    continue
                theta[m], cov[np.ix_(m, m)], fixed[m] = r["theta"], r["cov"], r["fixed"]
                ll = None if ll is None or r["loglik"] is None else ll + r["loglik"]
                notes, methods = notes + r["notes"], methods + [r["method"]]
                if r.get("samples") is None:
                    S = None
                elif S is not None:
                    S[:, ms], O[ms] = r["samples"][:len(S)], r["observed"]
            notes = list(dict.fromkeys(notes))
            method = methods[0] if len(set(methods)) == 1 else f"formation: {methods[0]}; persistence: {methods[1]}"
            O = None if S is None else O
            parts = [("form", form), ("persist", pers)]
        else:
            r = _estimate(joint, estimate, samples, interval, burnin, seed, offsetCoef=offsetCoef)
            theta, cov, fixed, ll, notes, method = r["theta"], r["cov"], r["fixed"], r["loglik"], r["notes"], r["method"]
            S, O = r.get("samples"), r.get("observed")
            parts = [("tergm", joint)]
        model = Formula([FTerm(k, [f]) for k, f in ops])
        where = f"{len(snaps) - 1} transitions between states {', '.join(map(repr, names_))}"
        title = (f"STERGM: formation {ops[0][1]}; persistence {ops[1][1]}\n{where}" if persistence is not None
                 else f"TERGM: {model}\n{where}")
        fit = Fit(title, names, theta, cov, method, notes, parts, ll, fixed, n_form + n_pers)
        fit.directed, fit.mcmc, fit.model, fit.ops = directed, (samples, interval, burnin), model, ops
        fit.engine = engine_used()
        fit.formulas = tuple(f for _, f in ops)
        fit.eta, fit.statnames, fit.waves = eta(terms0, theta), [nm for t in terms0 for nm in t.names], waves
        fit.samples, fit.observed = S, O
        return fit

    def egmme(ops, targets, target, offsetCoef, burnin, seed):
        """Equilibrium generalized method of moments (Krivitsky & Handcock 2014): the
        coefficients whose simulated long run matches the target statistics, from one
        network. Start: the MPLE of the cross-section with Form's terms free (offsets as
        offsets); the targets' slope in the coefficients from the long run's covariance
        (targets on the network) or by regression on jittered runs (targets across a
        step); then Newton steps on simulated means (stochastic approximation), averaged."""
        g = session.graph
        nodes = g._nodes_list()
        if len(nodes) > MAX_NODES:
            raise GuessError(f"ERGMs here handle up to {MAX_NODES} nodes (this graph has {len(nodes)})")
        shown = [e for e in g._edges_list() if e._vals.get("visible", True)]
        directed = any(e._directed for e in shown)
        y = _adjacency(nodes, [(e._n1, e._n2, e._directed) for e in shown], directed)
        if any(k not in SEPARABLE for k, _ in ops):
            # shortcut: EGMME takes separable models only; add Cross/Change if a workshop needs them
            raise GuessError("EGMME fits Form, Persist and Diss operators (not Cross or Change)")
        rel = relation(nodes)
        bases = [(k, b) for k, f in ops for b in parse(f, g, nodes, directed, relation=rel)]
        terms = [op_term(k, b) for k, b in bases]
        if any(isinstance(t, Curved) for t in terms):
            raise GuessError("EGMME holds curved terms' decay fixed: write gwesp(0.5), not gwesp(0.5, fixed=false)")
        names = coef_names(terms)
        p = len(names)
        fixed = np.array([t.offset for t in terms for _ in t.names], bool)
        isform = np.array([op_kind(t) == "Form" for t in terms for _ in t.names], bool)
        theta = np.zeros(p)
        if fixed.any():
            if offsetCoef is None:
                raise GuessError("give the offset(...) terms' coefficients with offsetCoef=")
            theta[fixed] = _numbers(offsetCoef, int(fixed.sum()), "offsetCoef")
        tb = [(k, b) for k, f in tergm_ops(targets, plain="") for b in parse(f, g, nodes, directed, relation=rel)]
        tnames = [nm if k == "" else f"{k}~{nm}" for k, b in tb for nm in b.names]
        empty = np.concatenate([b.empty(len(nodes)) if k == "" else np.zeros(len(b.names)) for k, b in tb])

        def tstats(y0, y1):
            d = op_stats(tb, y0, y1, directed, plain="")
            return np.array([d[nm] for nm in tnames], float) + empty
        if target is not None:
            T = _coef_vector(target, tnames)
        elif any(k for k, _ in tb):
            raise GuessError("targets counted across a step (Form, Persist, ...) need their values: target=[...]")
        else:
            T = tstats(y, y)
        free = ~fixed
        k = int(free.sum())
        if len(T) < k:
            raise GuessError(f"EGMME needs at least as many targets ({', '.join(tnames)}) as free coefficients "
                             f"({', '.join(n for n, f in zip(names, free) if f)}); fix the others with offset()")
        n = len(nodes)
        ii, jj = np.nonzero(~np.eye(n, dtype=bool) if directed else np.triu(np.ones((n, n), bool), 1))
        X = np.concatenate([t.all(y, directed) for t in terms], -1)[ii, jj]
        sf = free & isform
        if sf.any():                    # the cross-section's ERGM is about Form + Persist (Carnegie et al. 2015)
            theta[sf] = _mple(X[:, sf], y[ii, jj], X[:, ~sf] @ theta[~sf])[0]
        # a step's draw needs a few sweeps of the dyads, not a whole ergm burn-in
        burnin = int(burnin) if burnin is not None else max(500, 4 * len(ii))
        rng = np.random.default_rng(seed)
        net = [y]
        snames = [nm if k == "Form" else f"{k}~{nm}" for k, b in bases for nm in b.names]

        def run(th, steps, skip=0, cross=False):
            """Targets per step (and, with cross, the model's statistics on each network)."""
            out = []
            for _ in range(skip + steps):
                y1 = transition(bases, eta(terms, th), net[0], directed, burnin, rng)
                t_ = tstats(net[0], y1)
                if cross:
                    d = op_stats(bases, y1, y1, directed, plain="Form")
                    t_ = np.concatenate([t_, [d[nm] for nm in snames]])
                out.append(t_)
                net[0] = y1
            return np.array(out[skip:])
        # shortcut: fixed run lengths (about 1500 steps in all); expose them if fits need longer runs
        q = len(T)
        if any(k for k, _ in tb):
            # targets across a step: their slope by regression on runs with jittered coefficients
            run(theta, 20)
            M, h = max(8, 6 * k), 0.25
            J, means = [], []
            for _ in range(M):
                d = np.zeros(p)
                d[free] = h * rng.choice([-1.0, 1.0], k)
                means.append(run(theta + d, 20, skip=10).mean(0))
                J.append(d[free])
            G = np.linalg.lstsq(np.column_stack([np.ones(M), J]), np.array(means), rcond=None)[0][1:].T
        else:
            # targets on the network: the long run is about an ERGM, whose slope is a covariance (as in
            # Snijders' 2002 stochastic approximation); it can't point the wrong way
            C = np.cov(run(theta, 200, skip=20, cross=True).T)
            G = C[:q, q:][:, free]
        Gp = np.linalg.pinv(G)
        trace, kept = [], []
        for it in range(40):
            m = run(theta, 25).mean(0)
            trace.append({"iteration": it + 1, **{nm: round(float(v), 4) for nm, v in zip(names, theta)},
                          **{f"simulated {nm}": round(float(v), 4) for nm, v in zip(tnames, m)}})
            step = (0.5 if it < 10 else 5 / it) * (Gp @ (m - T))
            theta[free] -= step / max(1.0, np.abs(step).max() / 0.5)       # at most 0.5 a coefficient per step
            if it >= 20:
                kept.append(theta.copy())
        theta = np.mean(kept, 0)
        S = run(theta, 200, skip=10)
        cov = np.zeros((p, p))
        cov[np.ix_(free, free)] = Gp @ np.cov(S.T).reshape(len(T), len(T)) @ Gp.T
        sim = S.mean(0)
        notes = ["Fitted from one network: the standard errors (approximate) take its statistics as one draw "
                 "from the model's long run (Krivitsky & Handcock 2014).",
                 "Simulated targets at the estimates (mean of 200 steps): "
                 + ", ".join(f"{nm} {s_:.2f} (target {t_:g})" for nm, s_, t_ in zip(tnames, sim, T))]
        model = Formula([FTerm(kk, [f]) for kk, f in ops])
        fit = Fit(f"TERGM: {model}\nEGMME to the targets {', '.join(tnames)} of {n} nodes",
                  names, theta, cov, "EGMME (stochastic approximation)", notes, [("egmme", [])], fixed=fixed)
        fit.directed, fit.mcmc, fit.model, fit.ops = directed, (0, 0, burnin), model, ops
        fit.formulas = tuple(f for _, f in ops)
        fit.eta, fit.waves, fit.trace = eta(terms, theta), [], trace
        fit.samples, fit.observed, fit.statnames = S, T, tnames
        fit.engine = engine_used()
        return fit

    def _check_fit(fit):
        if not isinstance(fit, Fit):
            raise GuessError("give the result of ergm(...) or tergm(...)")

    def as_fit(fit, coef, what, response=None, reference=None):
        """fit itself, or a model with given coefficients (a formula and coef=; valued with
        response= and reference=) as a fit."""
        if coef is None:
            if isinstance(fit, (Formula, FTerm, str)):
                raise GuessError(f"{what}(formula) needs the coefficients: coef=[...], one per term's statistic")
            if response is not None or reference is not None:
                raise GuessError(f"response= and reference= go with {what}(formula, coef=[...]); a fit has its own")
            _check_fit(fit)
            return fit
        if isinstance(fit, Fit):
            raise GuessError(f"coef= is for {what}(formula, coef=[...]); a fit has its own coefficients")
        if response is None and reference is not None:
            raise GuessError("reference= is for valued models: give the edge field with response=")
        model = as_formula(fit)
        g, nodes, A, directed = network()
        valued = response is not None
        if valued:
            ref = read_reference("Poisson" if reference is None else reference)
            f, A = valued_net(g, nodes, directed, response, what)
        terms = parse(model, g, nodes, directed, relation=relation(nodes), valued=valued)
        names = coef_names(terms)
        theta = _coef_vector(coef, names)
        if valued:
            prob = ValuedProblem(A, np.ones_like(A, bool), terms, directed, ref)
            ref.check(A, prob.free)
        else:
            prob = Problem(A, np.ones_like(A, bool), terms, directed)
        out = Fit(f"ERGM: {model} (given coefficients)", names, theta, np.zeros((len(names), len(names))),
                  "given coefficients", [], [("ergm", prob)], fixed=np.ones(len(names), bool))
        if valued:
            out.response, out.reference = f.name, ref.name
        out.nodes, out.directed, out.mcmc = nodes, directed, mcmc_defaults(len(nodes), 0, None, None, valued)
        out.eta, out.statnames, out.model = eta(terms, theta), [nm for t in terms for nm in t.names], model
        out.samples = out.observed = None
        return out

    @takes_formula(formula="terms")
    def model(formula):
        """A model formula kept for later: inside model(...) and the formula
        arguments of ergm, tergm, ergmStats, ergmGOF and simulateERGM, names
        are statnet's terms (degree is the term degree(k), not the field;
        inside a term's parentheses names are fields again). Formulas add
        (m + mutual) and drop terms (fit.model - mutual), as R's update();
        printed, a formula reads back the same: ergm(str(m)) is ergm(m).
        Outside a model call, write a term as ergm.gwesp(0.5).

        Arguments:
            formula  the terms joined by +, or a formula string

        Example: m = model(edges + nodematch(club))"""
        return as_formula(formula)

    # not a protected name: scripts keep their own `model = ...` (the economics cookbook's dropdown)
    session.ns["model"] = runtime.command(model)

    for _name in TERM_DOCS:
        _t = FTerm(_name)
        _t.__doc__ = TERM_DOCS[_name]
        setattr(ergm, _name, _t)      # ergm.edges, ergm.gwesp(0.5): terms written anywhere

    @cmd
    def registerTerm(name, stat, change=None):
        """Adds your own ERGM term (as statnet's ergm.userterms): after
        registerTerm("mindegree", f), ergm(edges + mindegree(2)) fits it,
        and ergmStats, ergmGOF and simulateERGM use it too. stat(A)
        gives the statistic (a number, or a list of numbers for several) of
        the network with adjacency matrix A (numpy, rows and columns in the
        graph's node order, symmetric if undirected); the term's arguments
        follow A (a field named without quotes arrives as an array of its
        values, node by node; keyword parameters with defaults become
        options). Without change= each tie's effect is found by working out
        stat with and without it, slow on big graphs; change(A, i, j, ...)
        gives it directly: the change in the statistics when the tie i -> j
        (both ways if undirected) is added to A, which lacks it. stat's
        docstring is the term's help. Registering a name again replaces it.

        Arguments:
            name    the term's name, used in formulas
            stat    function(A, args...): the statistic(s) of A
            change  function(A, i, j, args...): the change from adding the
                    tie i -> j (optional)

        Example: registerTerm("mindegree", lambda A, k: (A.sum(1) >= k).sum())"""
        name = str(name)
        if not name.isidentifier():
            raise GuessError(f"registerTerm: {name!r} isn't a name a formula can use")
        if name in TERM_DOCS and name not in USER_TERMS or name in VTERM_NAMES or name in OPERATORS:
            raise GuessError(f"registerTerm: {name} is a built-in term; pick another name")
        for fn, what in ((stat, "stat"), (change, "change")):
            if fn is not None and not callable(fn):
                raise GuessError(f"registerTerm: {what} should be a function")
        USER_TERMS[name] = (stat, change)
        import inspect
        doc = (inspect.getdoc(stat) or "").split("\n")[0] or "a term added with registerTerm"
        TERM_DOCS[name] = f"{name}: {doc}"
        t = FTerm(name)
        t.__doc__ = TERM_DOCS[name]
        setattr(ergm, name, t)

    @cmd
    @takes_formula(formula="terms")
    def ergmStats(formula, states=None, response=None, bipartite=None, layers=None, networks=None):
        """The observed statistics of a model formula, without fitting it (as
        statnet's summary(net ~ terms)): for the graph, or for each saved
        state. Returns {statistic: value}, or a table with a row per state.

        Arguments:
            formula    the terms, as in ergm
            states     saved states' names (saveState): a row for each
            response   an edge field of counts: the statistics of valued
                       terms (as ergm's response=)
            bipartite  for two-mode terms, the node field saying which side
                       each node is on (as in ergm)
            layers     for multilayer terms (L, CMBL, mutualL, twostarL), the
                       edge field whose values are the layers, or a list of
                       0/1 edge fields (as in ergm)
            networks   for N(...), the node field saying which network each
                       node is in (as in ergm)

        Example: ergmStats(edges + triangle + nodematch(club))"""
        formula = as_formula(formula)
        if layers is not None or networks is not None:
            if (states, response, bipartite) != (None, None, None):
                raise GuessError("ergmStats(..., layers= or networks=) takes no states=, response= or bipartite=")
            g, nodes, A, directed = network()
            A, _free, multi = multi_network(g, nodes, A, directed, layers, networks)
            return stats_of(formula, g, nodes, A, directed, multi=multi)
        if states is None:
            return stats_now(formula, response, bipartite)
        if response is not None or bipartite is not None:
            # shortcut: saved states give binary one-mode statistics only; add the rest if asked
            raise GuessError("ergmStats(..., states=) takes binary one-mode formulas (no response= or bipartite=)")
        g = session.graph
        snaps = [(st, g.state_lookup(st)) for st in ([states] if isinstance(states, str) else list(states))]
        directed = any(e._directed for _st, sn in snaps for e in sn.shown_edges())
        rows = []
        for st, sn in snaps:
            nodes = sorted(sn.nodes, key=lambda n: n._id)
            A = _adjacency(nodes, [(e._n1, e._n2, e._directed) for e in sn.shown_edges()], directed)
            rows.append({"state": st, **stats_of(formula, g, nodes, A, directed, state_values(g, sn, nodes))})
        from .outformats import Rows, to_format
        return Rows(rows, to_format(session, "table"))

    def state_values(g, s0, nodes):
        """A node field's values as saved in state s0 (temporal models read fields there)."""
        def values(name, numeric):
            f = g.node_schema.get(name)
            if f is None:
                raise GuessError(f"no node field {name!r}")
            vals = [s0.nodes[n].get(name, f.default) for n in nodes]
            if numeric:
                try:
                    return np.array([float(v) for v in vals])
                except (TypeError, ValueError):
                    raise GuessError(f"{name} should be a numeric field") from None
            return vals
        return values

    def stats_of(formula, g, nodes, Y, directed, values=None, mode1=None, valued=False, multi=None):
        terms = parse(formula, g, nodes, directed, values, relation(nodes), mode1, valued, multi)
        free = np.ones_like(Y, bool)
        prob = (ValuedProblem(Y, free, terms, directed, read_reference("Poisson")) if valued
                else Problem(Y, free, terms, directed))
        names = [nm for t in terms for nm in t.names]
        s = prob.stats()
        if not valued:                       # absolute values, as statnet's summary(): degree(0) counts isolates
            s = s + np.concatenate([t.empty(len(nodes)) for t in terms])
        return {nm: (int(v) if float(v).is_integer() else round(float(v), 6)) for nm, v in zip(names, s)}

    def stats_now(formula, response, bipartite):
        g, nodes, A, directed = network()
        Y = A
        if response is not None:
            from .model import EDGE, as_field
            f = as_field(g, response, "ergmStats(..., response=)", kinds=(EDGE,))
            idx = {v: i for i, v in enumerate(nodes)}
            Y = np.zeros_like(A)
            for e in g._edges_list():
                i, j, v = idx.get(e._n1), idx.get(e._n2), f.get(e)
                if i is None or j is None or i == j:
                    continue
                if isinstance(v, bool) or not isinstance(v, (int, float)):
                    raise GuessError(f"ergmStats(..., response={f.name}): every edge needs a number ({v!r} isn't one)")
                Y[i, j] += v
                if not (directed and e._directed):
                    Y[j, i] += v
        mode1 = two_mode(g, nodes, Y != 0, bipartite)[1] if bipartite is not None else None
        return stats_of(formula, g, nodes, Y, directed, mode1=mode1, valued=response is not None)

    def tergm_gof(fit, samples, seed):
        """Each observed transition of a tergm fit against one-step simulations from the
        wave before it, on the model's statistics: rows "<state> <statistic>"."""
        if not fit.waves:
            raise GuessError("an EGMME fit has no observed transitions: simulateTERGM(fit, monitor=...) checks its targets")
        rng = np.random.default_rng(seed)
        burnin = fit.mcmc[2]
        rows = []
        for st, nodes, y0, y1, bases in fit.waves:
            obs = op_stats(bases, y0, y1, fit.directed)
            sims = [op_stats(bases, y0, transition(bases, fit.eta, y0, fit.directed, burnin, rng), fit.directed)
                    for _ in range(int(samples))]
            for nm, o in obs.items():
                rows += gof_row(f"{st} {nm}", o, np.array([s_[nm] for s_ in sims], float))
        bad = [r["statistic"] for r in rows if r["p"] < 0.05]
        print(f"{len(rows)} statistics over {len(fit.waves)} transitions compared with {samples} simulated steps "
              f"each; " + (f"{len(bad)} outside the model's range: {', '.join(bad[:8])}{' ...' if len(bad) > 8 else ''}"
                           if bad else "none outside the model's range"))
        from .outformats import Rows, to_format
        return Rows(rows, to_format(session, "table"))

    def gof_chart(rows, title):
        """statnet's plot(gof): per panel (model, degree, esp, distance, or a tergm wave),
        the simulated values as a box per statistic and the observed ones as a line."""
        data = []
        for k, r in enumerate(rows):
            panel, _sp, lab = r["statistic"].partition(" ")
            data += [{"panel": panel, "statistic": lab, "order": k, "simulated": v} for v in r["_sims"]]
            data.append({"panel": panel, "statistic": lab, "order": k, "observed": r["observed"]})
        x = {"field": "statistic", "type": "ordinal", "sort": {"field": "order"}, "title": None}
        spec = {"$schema": "https://vega.github.io/schema/vega-lite/v6.json", "data": {"values": data},
                "facet": {"field": "panel", "type": "nominal", "sort": {"field": "order"}, "title": None},
                "columns": 2, "resolve": {"scale": {"x": "independent", "y": "independent"}},
                "spec": {"width": 260, "height": 180, "layer": [
                    {"transform": [{"filter": "isValid(datum.simulated)"}],
                     "mark": {"type": "boxplot", "extent": "min-max", "color": "#888"},
                     "encoding": {"x": x, "y": {"field": "simulated", "type": "quantitative", "title": None}}},
                    {"transform": [{"filter": "isValid(datum.observed)"}],
                     "mark": {"type": "line", "point": {"color": "black"}, "color": "black"},
                     "encoding": {"x": x, "y": {"field": "observed", "type": "quantitative"},
                                  "tooltip": [{"field": "statistic"}, {"field": "observed"}]}}]}}
        session.vega_out(spec, title)

    def net_gof(fit, GOF, sims):
        """gofN (Krivitsky, Coletti & Hens 2023): each network's statistics, observed and
        simulated, with Pearson residuals; GOF the statistics (default: the model's, inside N)."""
        multi, g = fit.multi, session.graph
        if GOF is None:
            GOF = Formula([x for t in fit.model for x in (as_formula(t.args[0]).terms if t.name == "N" else [t])])
        rel = relation(fit.nodes)
        rows = []
        for k, (label, idx) in enumerate(multi.nets):
            terms = _net_terms(as_formula(GOF), k, g, fit.nodes, fit.directed,
                               lambda nm, numeric: _values(g, fit.nodes, nm, numeric), rel, multi)
            m = len(idx)
            empty = np.concatenate([t.empty(m) for t in terms])
            dep = Problem(np.zeros((m, m)), np.ones((m, m), bool), [t for t in terms if t.dependent], fit.directed)
            # a dyad-independent term's statistic is the sum of its (fixed) change statistics over the ties
            fixed = [None if t.dependent else t.all(np.zeros((m, m)), fit.directed) for t in terms]

            seen = {}                                  # small networks repeat across draws

            def stats(A):
                B = A[np.ix_(idx, idx)]
                key = B.tobytes()
                if key not in seen:
                    seen[key] = stats_of(B)
                return seen[key]

            def stats_of(B):
                ties = (B > 0) & dep.free
                s, k, out = dep.stats(B) if dep.k else [], 0, []
                for t, D in zip(terms, fixed):
                    if D is None:
                        out.append(s[k:k + len(t.names)])
                        k += len(t.names)
                    else:
                        out.append(D[ties].sum(0))
                return np.concatenate(out) + empty
            o, S = stats(fit.parts[0][1].y), np.array([stats(A) for A in sims])
            # each row's observed value points at its network: the nodes and the ties among them
            own = [fit.nodes[i] for i in idx]
            ids = set(own)
            own += [e for e in g._edges_list() if e._n1 in ids and e._n2 in ids]
            for c, nm in enumerate(nm for t in terms for nm in t.names):
                sd = S[:, c].std()
                rows += [dict(r, pearson=round(float((o[c] - S[:, c].mean()) / sd), 3) if sd > 0 else None,
                              _links={"observed": own})
                         for r in gof_row(f"{label} {nm}", o[c], S[:, c])]
        return rows

    @cmd
    def anova(*fits):
        """The analysis of deviance of one or more ergm fits, as R's anova: a
        row for the null model (every coefficient 0), then one per fit with its
        degrees of freedom and the deviance it explains over the row before,
        its residual degrees of freedom and deviance, and the chi-squared test
        of the change. Fits of the same network, simplest first. Poisson
        fits with terms linear in the values (fit as a Poisson regression)
        start from glm's null model instead, the intercept alone, as R's
        anova of the glm. Show it with >> table.

        Arguments:
            fits  one or more ergm(...) fits (or a list of them)

        Example: anova(fit) >> table"""
        from .outformats import Rows, to_format
        from .saom import chi2_p
        if len(fits) == 1 and isinstance(fits[0], (list, tuple)):
            fits = tuple(fits[0])
        if not fits:
            raise GuessError("anova needs at least one fit")
        for k, f in enumerate(fits):
            if not isinstance(f, Fit) or f.loglik is None or not f.nobs:
                raise GuessError(f"anova: fit {k + 1} has no log-likelihood (ergm fits by MCMC or exact maximum "
                                 "likelihood have one; MPLE fits and fits with loglik=false don't)")
        n = fits[0].nobs
        if any(f.nobs != n for f in fits):
            raise GuessError("anova compares fits of the same dyads: these have different numbers of them")
        if all(getattr(f, "null_deviance", None) is not None for f in fits):
            # Poisson regressions (fit by IRLS): glm's analysis of deviance, from the intercept-only model
            rows = [Row(model="NULL", df=None, deviance=None, resid_df=fits[0].df_null,
                        resid_deviance=round(fits[0].null_deviance, 2), p=None)]
            prev_dev, prev_df = fits[0].null_deviance, fits[0].df_null
            for k, f in enumerate(fits):
                dev, df = prev_dev - f.deviance, prev_df - f.df_residual
                rows.append(Row(model=f"model {k + 1}" if len(fits) > 1 else "model", df=df, deviance=round(dev, 2),
                                resid_df=f.df_residual, resid_deviance=round(f.deviance, 2),
                                p=chi2_p(dev, df) if df > 0 else None))
                prev_dev, prev_df = f.deviance, f.df_residual
            return Rows(rows, to_format(session, "table"))
        # binary: the null model makes every dyad a coin flip; valued fits' log-likelihoods are relative to theirs
        null = 0.0 if getattr(fits[0], "reference", None) else -n * math.log(2)
        rows = [Row(model="NULL", df=None, deviance=None, resid_df=n, resid_deviance=round(-2 * null, 2), p=None)]
        prev_ll, prev_k = null, 0
        for k, f in enumerate(fits):
            kk = int((~f.fixed & np.isfinite(f.theta)).sum())
            ll = f.loglik + (null if getattr(f, "reference", None) else 0.0)
            dev, df = 2 * (ll - prev_ll), kk - prev_k
            rows.append(Row(model=f"model {k + 1}" if len(fits) > 1 else "model", df=df, deviance=round(dev, 2),
                            resid_df=n - kk, resid_deviance=round(-2 * ll, 2),
                            p=chi2_p(dev, df) if df > 0 else None))
            prev_ll, prev_k = ll, kk
        return Rows(rows, to_format(session, "table"))

    @cmd
    @takes_formula(fit="terms", GOF="terms")
    @engine_arg
    def ergmGOF(fit, samples=50, seed=0, coef=None, chart=False, GOF=None, engine="auto"):
        """Checks an ERGM fit (Hunter, Goodreau & Handcock 2008): it simulates
        networks from the fitted model (within its constraints) and compares
        them with the observed one: first on the model's own statistics
        ("model edges", ...), which a converged fit reproduces on average, then
        on the degree distribution, edgewise shared partners (ESP) and geodesic
        distances, statistics the model wasn't fitted to (for a valued fit,
        of the network of nonzero values). Each row gives the
        observed count, the simulated mean and middle 95%, and a p-value: small
        p (and observed outside the range) marks where the model misses.
        For a tergm fit it draws each observed transition again from the wave
        before it and compares the model's statistics, a row per transition
        ("<state> Form~edges"). Returns the table.

        Arguments:
            fit      the result of ergm(...), bergm(...) (each network
                     from its own posterior draw, as Bergm's bgof),
                     ergmm(...) (likewise, as latentnet's gof.ergmm),
                     tergm(...) or btergm(...) (each wave simulated from
                     the pooled coefficients, rows "<state>.degree 2"),
                     or a model formula with coef=
            samples  how many networks to simulate
            seed     random seed for the simulation
            coef     the coefficients of a formula given as fit, one per
                     statistic (a list, or {"edges": -2, ...})
            chart    true also draws statnet's GOF plot: a panel per kind of
                     statistic, the simulated values as boxes and the
                     observed ones as a black line through them
            GOF      for a multi-network fit (networks=), the statistics to
                     check in each network (default: the model's own, inside
                     N), as ergm.multi's gofN: rows "<network> <statistic>"
                     with a Pearson residual, (observed - simulated mean) /
                     simulated sd. A multilayer fit (layers=) gets each
                     layer's degrees, shared partners and distances
                     ("advice.outdegree 3")
            engine   the MCMC sampler, as in ergm: "auto", "python" or
                     "kernel"

        Example: ergmGOF(fit, chart=true)"""
        fit = fit if hasattr(fit, "set_mkl") and coef is None else as_fit(fit, coef, "ergmGOF")
        if hasattr(fit, "ops"):
            out = tergm_gof(fit, samples, seed)
            if chart:
                gof_chart(out.value, "Goodness of fit")
            for r in out.value:
                del r["_sims"]
            return out
        if hasattr(fit, "set_mkl"):                    # ergmm: networks from posterior draws (gof.ergmm)
            rows = fit.gof(samples, seed)
        elif fit.parts[0][0] == "ego":                 # against the ego data's own statistics
            from .ergmego import gof
            rows = gof(fit, samples, seed)
        elif fit.parts[0][0] == "btergm":              # each wave simulated from the pooled coefficients
            from .btergm import gof
            rows = gof(fit, samples, seed, mcmc_defaults)
        elif fit.parts[0][0] != "ergm":
            raise GuessError("ergmGOF checks ergm(...) and tergm(...) fits")
        else:
            rows = None
        if rows is not None:
            bad = [r["statistic"] for r in rows if r["p"] < 0.05]
            print(f"{len(rows)} statistics compared with {samples} simulated networks; "
                  + (f"{len(bad)} outside the model's range: {', '.join(bad[:8])}{' ...' if len(bad) > 8 else ''}"
                     if bad else "none outside the model's range"))
            if chart:
                gof_chart(rows, "Goodness of fit")
            for r in rows:
                del r["_sims"]
            from .outformats import Rows, to_format
            return Rows(rows, to_format(session, "table"))
        prob = fit.parts[0][1]
        _, interval, burnin = fit.mcmc
        rng = np.random.default_rng(seed)
        with progress_span(0, burnin / (burnin + int(samples) * interval)):
            A, moved, _ = simulate(prob, fit.eta, burnin, rng)
        sims, stats = [], []
        draws = getattr(fit, "draws", None)
        draws = None if draws is None else draws.reshape(-1, draws.shape[-1])
        for _ in progress_range(int(samples), "networks"):
            if draws is not None:                      # bergm: each network from its own posterior draw (bgof)
                A, moved, _ = simulate(prob, draws[rng.integers(len(draws))], burnin, rng)
            else:
                A, d, _ = simulate(prob, fit.eta, interval, rng, start=A)
                moved = moved + d
            sims.append(A.copy())
            stats.append(moved.copy())
        # the model's own statistics first (they should fit: the MLE matches them on average)
        obs = prob.stats()
        S = obs + np.array(stats)
        rows = [r for c, nm in enumerate(fit.statnames) for r in gof_row(f"model {nm}", obs[c], S[:, c])]
        y, nodes, multi = prob.y, fit.nodes, getattr(fit, "multi", None)
        if GOF is not None and (multi is None or multi.nets is None):
            raise GuessError("GOF= is for multi-network fits (ergm(..., networks=)); other fits compare degrees, "
                             "shared partners and distances")
        if isinstance(prob, ValuedProblem):            # the structure statistics are of the nonzero ties
            y, sims = (y != 0).astype(float), [(A != 0).astype(float) for A in sims]
        if multi is not None and multi.nets is not None:
            rows += net_gof(fit, GOF, sims)
        elif multi is not None:                        # each layer's degrees, shared partners and distances
            for B, lay in zip(multi.blocks(y), multi.layers):
                rows += [dict(r, statistic=f"{lay}.{r['statistic']}")
                         for r in gof_rows(B, [multi.blocks(A)[multi.layers.index(lay)] for A in sims], fit.directed)]
        else:
            rows += gof_rows(y, sims, fit.directed)
        # the observed counts point at what they count: nodes of that degree, ties with that many partners
        U = np.maximum(y, y.T)
        S = U @ U
        by_esp = defaultdict(list)
        idx = {n: i for i, n in enumerate(nodes)}
        for e in session.graph._edges_list():
            i, j = idx.get(e._n1), idx.get(e._n2)
            if i is not None and j is not None and i != j:
                by_esp[int(S[i, j])].append(e)
        series = {k: v for k, v in degrees(y, fit.directed).items()}
        for r in rows:
            key, _sp, lab = r["statistic"].partition(" ")
            if key in series and lab.isdigit():
                r["_links"] = {"observed": [nodes[i] for i in np.flatnonzero(series[key] == int(lab))]}
            elif key == "esp" and lab.isdigit():
                r["_links"] = {"observed": by_esp[int(lab)]}
        bad = [r["statistic"] for r in rows if r["p"] < 0.05]
        print(f"{len(rows)} statistics compared with {samples} simulated networks; "
              + (f"{len(bad)} outside the model's range: {', '.join(bad[:8])}{' ...' if len(bad) > 8 else ''}"
                 if bad else "none outside the model's range"))
        if chart:
            gof_chart(rows, "Goodness of fit")
        for r in rows:
            del r["_sims"]
        from .outformats import Rows, to_format
        return Rows(rows, to_format(session, "table"))

    @cmd
    def ergmDiagnostics(fit, chart=True, top=8):
        """Checks the MCMC behind an ERGM fit, as statnet's mcmc.diagnostics:
        for each statistic of the last iteration's sample of networks, its
        observed value, the sample mean and spread, the autocorrelation at
        lag 1 (and lag5, lag10, lag50), the effective sample size (how many
        independent networks the correlated sample is worth), Geweke's test
        that the sample's start (first 10%) and end (last 50%) have the same
        mean (gewekeZ, gewekeP; as coda's geweke.diag), and a test that the
        sample mean equals the observed value (diffZ, diffP), each mean's
        variance from the chain's spectral density at 0. A good fit's sample
        centres on the observed values; a trace that drifts, a small Geweke
        p or a small effective size asks for more interval= or burnin=.
        Prints the joint Geweke and mean tests (chi-squared over all the
        statistics) and the statistics' cross-correlations; the table
        carries them as .geweke, .meanTest ({"chi2", "df", "p"}) and
        .crosscorr ({statistic: {statistic: r}}). Draws a trace and a
        density chart per statistic. Returns the table.

        Arguments:
            fit    the result of ergm(...) or tergm(...) fitted by MCMC, or
                   of bergm(...) or ergmm(...) (the posterior's traces)
            chart  false skips the charts
            top    the most statistics to chart (the table has all)

        Example: ergmDiagnostics(fit)"""
        if hasattr(fit, "diagnostics"):                # bergm and ergmm fits: posterior traces
            return fit.diagnostics(session, chart, top)
        _check_fit(fit)
        S = getattr(fit, "samples", None)
        if S is None:
            raise GuessError("this fit has no MCMC sample: it was fitted by MPLE (dyad-independent terms or "
                             'estimate="MPLE")')
        rows, drawn = [], 0
        S = np.asarray(S, float)
        gz, gchi, gdf, gp = _geweke(S)
        r = lambda v, d=3: None if v is None else round(v, d)  # noqa: E731
        diff = S.mean(0) - np.asarray(fit.observed, float)
        var = np.array([_spectrum0(S[:, c]) / len(S) for c in range(S.shape[1])])
        for c, nm in enumerate(fit.statnames):
            x, o = S[:, c], float(fit.observed[c])
            sd = float(x.std())
            ac1, ess = _autocorr(x)
            dz = float(diff[c] / math.sqrt(var[c])) if var[c] > 0 else None
            rows.append({"statistic": nm, "observed": round(o, 4), "mean": round(float(x.mean()), 4),
                         "sd": round(sd, 4), "autocorrelation": None if sd == 0 else round(ac1, 3),
                         **{f"lag{k}": r(_acf(x, k)) for k in (5, 10, 50)},
                         "ess": None if sd == 0 else round(ess, 1),
                         "gewekeZ": r(gz[c]), "gewekeP": r(None if gz[c] is None else _p(gz[c])),
                         "diffZ": r(dz), "diffP": r(None if dz is None else _p(dz))})
            if chart and sd > 0 and drawn < top:
                drawn += 1
                plot = session.ns["plotLine"]
                plot({"sample": list(enumerate(x.tolist())), "observed": [(0, o), (len(x) - 1, o)]},
                     title=f"MCMC trace: {nm}", xlabel="sampled network", ylabel=nm, dashed=["observed"])
                plot({"density": _density(x), "observed": [(o, 0), (o, float(max(v for _, v in _density(x))))]},
                     title=f"MCMC density: {nm}", xlabel=nm, ylabel="density", dashed=["observed"])
        live = [x for x in rows if x["ess"] is not None]
        print(f"{len(S)} networks sampled at the final estimates"
              + (f"; effective sample sizes {min(x['ess'] for x in live):.0f} to {max(x['ess'] for x in live):.0f}"
                 if live else "") + (f"; charts for the first {drawn} statistics" if chart and drawn < len(live) else ""))
        keep = np.flatnonzero(var > 0)
        mchi = None
        if len(keep):
            from .saom import chi2_p
            mchi = float(diff[keep] @ np.linalg.pinv(_spectrum0_mv(S[:, keep]) / len(S)) @ diff[keep])
        joint = lambda chi, df: {"chi2": r(chi), "df": df, "p": r(None if chi is None else chi2_p(chi, df), 4)}  # noqa: E731
        geweke, mean_test = joint(gchi, gdf), joint(mchi, len(keep))
        if gchi is not None:
            print(f"joint Geweke test (start vs end of the sample): chi-squared {geweke['chi2']} on {gdf} df, "
                  f"p {geweke['p']}; sample mean vs observed: chi-squared {mean_test['chi2']}, p {mean_test['p']}")
        C = np.corrcoef(S[:, keep].T).reshape(len(keep), len(keep)) if len(keep) else np.zeros((0, 0))
        names = [fit.statnames[c] for c in keep]
        crosscorr = {a: {b: round(float(C[i, j]), 3) for j, b in enumerate(names)} for i, a in enumerate(names)}
        if len(names) > 1:
            session.say_table(["statistic"] + names, [[a] + list(v.values()) for a, v in crosscorr.items()],
                              "cross-correlations of the sampled statistics")
        from .outformats import Rows, to_format
        out = Rows(rows, to_format(session, "table"))
        out.geweke, out.meanTest, out.crosscorr = geweke, mean_test, crosscorr
        return out

    def transition(bases, e_, y0, directed, steps, rng):
        """y1 drawn from a tergm given y0: bases [(operator, term)], e_ their statistics'
        weights. A separable model draws formation and persistence apart; dyads that no
        term covers change with chance 1/2, as the model says."""
        if not all(k in SEPARABLE for k, _ in bases):
            prob = Problem(y0, np.ones_like(y0, bool), [op_term(k, b, y0) for k, b in bases], directed)
            return simulate(prob, e_, steps, rng)[0]
        terms = [op_term(k, b) for k, b in bases]
        sg = np.array([op_kind(t) == "Form" for t in terms for _ in t.names], bool)

        def draw(ts, w, free):
            if ts:
                return simulate(Problem(y0, free, ts, directed), w, steps, rng)[0]
            U = (rng.random(y0.shape) < 0.5) & free
            if not directed:
                U = np.triu(U, 1)
                U = U | U.T
            np.fill_diagonal(U, False)
            return np.where(free, U, y0).astype(float)
        yp = draw([t for t in terms if op_kind(t) == "Form"], e_[sg], y0 == 0)
        ym = draw([t for t in terms if op_kind(t) != "Form"], e_[~sg], y0 == 1)
        return np.maximum(ym, yp * (1 - y0))           # ties that persisted, and new ones

    def op_stats(bases, y0, y1, directed, plain=None):
        """{name: value} of each term under its operator for y0 -> y1; operator `plain`
        counts on y1 under the term's own name (monitor=)."""
        out = {}
        for k, b in bases:
            N = (y1 if k in (plain, "Cross") else np.maximum(y0, y1) if k == "Form"
                 else np.abs(y1 - y0) if k == "Change" else np.minimum(y0, y1))
            v = Problem(N, np.ones_like(N, bool), [b], directed).stats() * (-1 if k == "Diss" else 1)
            for nm, x in zip(b.names, v):
                out[nm if k == plain else f"{k}~{nm}"] = int(x) if float(x).is_integer() else round(float(x), 6)
        return out

    def put(A, nodes, directed, fld=None, multi=None):
        """Makes the graph's edges network A, keeping the edges it shares (fld: the edge
        field of a valued network's values; multi: a multilayer fit's layers, A their
        block network); returns (kept, added)."""
        g = session.graph
        n = len(nodes)
        idx = {v: i for i, v in enumerate(nodes)}
        if multi is not None and multi.layers is not None and multi.field is None:
            # shortcut: layers from several 0/1 fields aren't written back; write each field's ties if asked
            raise GuessError("a model whose layers= are several edge fields can't put its networks on the graph: "
                             "draw them with count= for a table of their statistics")
        lf = g.edge_schema.get(multi.field) if multi is not None and multi.layers is not None else None
        if multi is not None and multi.layers is not None and lf is None:
            raise GuessError(f"the edge field {multi.field!r} is gone; fit again")

        def at(e):
            """e's row and column in A; None for an edge in no layer (the model leaves it be)."""
            i, j = idx[e._n1], idx[e._n2]
            if lf is None:
                return i, j
            v = lf.get(e)
            return None if v not in multi.layers else (multi.layers.index(v) * n + i, multi.layers.index(v) * n + j)
        keep, done = [], set()
        for e in g._edges_list():
            p = at(e)
            if p is None:
                keep.append(e)
                continue
            i, j = p
            if not A[i, j]:
                continue
            if fld is not None:                         # one edge per dyad carries its value
                key = (i, j) if directed else (min(i, j), max(i, j))
                if key in done:
                    continue
                done.add(key)
                fld.set(e, float(A[i, j]))             # the field's type converts it
            keep.append(e)
        kept = set(keep)
        g.remove([e for e in g._edges_list() if e not in kept])
        have = {p if directed else (min(p), max(p)) for p in map(at, keep) if p is not None}
        ii, jj = np.nonzero(A if directed else np.triu(A, 1))
        added = 0
        for i, j in zip(ii.tolist(), jj.tolist()):
            if (i, j) not in have:
                e = g.addEdge(nodes[i % n], nodes[j % n], directed)
                if fld is not None:
                    fld.set(e, float(A[i, j]))
                if lf is not None:
                    lf.set(e, multi.layers[i // n])
                added += 1
        return len(keep), added

    def tie_pairs(A, directed):
        return [(int(i), int(j)) for i, j in zip(*np.nonzero(A if directed else np.triu(A, 1)))]

    def write_spells(spells, nodes, directed, shown, end):
        """The simulated history as ranges: an edge per tie (the graph's own where it has
        one), the others an empty range, every node on from 0 to end."""
        g = session.graph
        idx = {v: i for i, v in enumerate(nodes)}
        have = {}
        for e in shown:
            i, j = idx[e._n1], idx[e._n2]
            have.setdefault((i, j) if directed else (min(i, j), max(i, j)), e)
        g.ranges.clear()
        for e in g._edges_list():
            g.ranges[e] = []
        for (i, j), iv in spells.items():
            e = have.get((i, j)) or g.addEdge(nodes[i], nodes[j], directed)
            g.ranges[e] = [(float(a), float(b)) for a, b in iv]
        for v in nodes:
            g.ranges[v] = [(0.0, float(end))]
        note(f"ranges written: {len(spells)} ties over 0..{end} (spells [onset, terminus))")

    def save_nets(nets, names, nodes, directed, fld=None, multi=None):
        """Saves each network as a state; the graph goes back as it was. Hidden edges
        (showTime, makeSnapshots) are no ties, so they go first."""
        g = session.graph
        save, load = session.ns["saveState"], session.ns["loadState"]
        save("_simulate_now")
        try:
            g.remove([e for e in g._edges_list() if not e._vals.get("visible", True)])
            for A, nm in zip(nets, names):
                put(A, nodes, directed, fld, multi)
                save(nm)
        finally:
            load("_simulate_now")
            g.states.pop("_simulate_now", None)

    def _value(x):
        return int(x) if float(x).is_integer() else round(float(x), 6)

    @cmd
    @takes_formula(fit="terms", monitor="terms", constraints="constraints")
    @engine_arg
    def simulateERGM(fit, seed=0, coef=None, count=1, save=None, popsize=None, response=None, reference=None,
                     monitor=None, constraints=None, engine="auto"):
        """Replaces the graph's edges with a network drawn from the fitted
        model, keeping the nodes and their positions, so you can see what the
        model thinks networks like this look like; undo() brings the real
        edges back. The fit's constraints hold (fixed degrees stay fixed). For a tergm(...) fit it draws the next step from the
        current graph: ties form and persist by the fitted models. For a
        valued fit (response=) the simulated values go in that edge field;
        dyads drawn as 0 have no edge. With count= above 1 (or save=) it
        draws several networks instead, leaves the graph as it is and returns
        a table of each one's model statistics.

        Arguments:
            fit    the result of ergm(...) or tergm(...), or a model formula
                   with coef=
            seed   random seed for the simulation
            coef   the coefficients of a formula given as fit, one per
                   statistic (a list, or {"edges": -2, ...})
            count  how many networks to draw (ergm fits): above 1, a table
                   of their statistics instead of replacing the graph
            save   true saves draw k as state simk (a name instead of sim:
                   that name and k)
            popsize  for an ergmEgo fit, the size of the population to
                     draw (default its pseudo-population's); such a fit
                     always returns the table of statistics
            response   with a formula and coef=, an edge field of counts:
                       a valued model, as ergm(..., response=); the draws'
                       values go in that field
            reference  with response=, the reference measure, as in ergm
                       ("Poisson" by default, "Binomial(3)", ...)
            monitor    more terms to count on each draw, columns after the
                       model's (valued terms for a valued model, e.g.
                       transitiveweights); gives the table as count= does
            constraints  more constraints on the draws, as in ergm(...,
                         constraints=), on top of the fit's: "edges"
                         keeps the graph's tie count, "degrees" every
                         degree (binary ergm fits)
            engine     the MCMC sampler, as in ergm: "auto", "python" or
                       "kernel"

        Example: simulateERGM(edges + triangle, coef=[-2, 0.3])
        Example: simulateERGM("sum + nonzero", coef=[0.3, -1], response="nominations", count=1000, monitor="transitiveweights")"""
        fit = as_fit(fit, coef, "simulateERGM", response, reference)
        if fit.parts[0][0] == "ego":
            if constraints is not None:
                raise GuessError("constraints= isn't available for an ergmEgo fit")
            if monitor is not None:
                raise GuessError("monitor= isn't available for an ergmEgo fit")
            if save:
                raise GuessError("an ergmEgo fit's population isn't the graph's nodes: save= isn't available")
            from .ergmego import draws
            N, S, _ = draws(fit, count, seed, popsize)
            rows = [{"draw": k + 1, **{nm: _value(v) for nm, v in zip(fit.statnames[1:], s[1:])}}
                    for k, s in enumerate(S)]
            print(f"{int(count)} network{'s' if count != 1 else ''} of {N} nodes drawn; the ego data's statistics "
                  f"at that size: " + ", ".join(f"{nm} {fit.m[nm] * N / fit.ppopsize:.4g}" for nm in fit.statnames[1:]))
            from .outformats import Rows, to_format
            return Rows(rows, to_format(session, "table"))
        if popsize is not None:
            raise GuessError("popsize= is for ergmEgo fits")
        g = session.graph
        rng = np.random.default_rng(seed)
        _, interval, burnin = fit.mcmc
        temporal = hasattr(fit, "ops")
        valued = not temporal and isinstance(fit.parts[0][1], ValuedProblem)
        fld = None
        if valued:
            fld = g.edge_schema.get(fit.response)
            if fld is None:
                raise GuessError(f"the edge field {fit.response!r} is gone; fit again")
        if not temporal and [n for n in fit.nodes] != g._nodes_list():
            raise GuessError("the graph's nodes have changed since the fit; fit again")
        prob = None if temporal else fit.parts[0][1]
        if constraints is not None:
            if temporal or valued:
                raise GuessError("constraints= is for binary ergm fits (and formulas with coef=)")
            cfree, proposal, bounds = read_constraints(
                constraints, prob.y, fit.nodes, fit.directed,
                lambda name, numeric: _values(g, fit.nodes, name, numeric), relation(fit.nodes), prob.missing)
            prob = Problem(prob.y, prob.free & cfree, prob.terms, prob.directed, proposal, bounds, prob.missing)
        if count != 1 or save or monitor is not None:
            if temporal:
                raise GuessError("for a tergm fit, simulateTERGM(fit, steps=) draws several steps")
            if int(count) < 1:
                raise GuessError("count= is how many networks to draw: 1 or more")
            save = "sim" if save is True else save
            mon = [] if monitor is None else parse(monitor, g, fit.nodes, fit.directed, relation=relation(fit.nodes),
                                                   valued=valued)
            mnames = [nm for t in mon for nm in t.names]
            if set(mnames) & set(fit.statnames):
                raise GuessError(f"monitor= repeats the model's statistics: {', '.join(set(mnames) & set(fit.statnames))}")
            with progress_span(0, burnin / (burnin + int(count) * interval)):
                A, moved, _ = simulate(prob, fit.eta, burnin, rng)
            obs, rows, nets = prob.stats(), [], []
            for k in progress_range(int(count), "networks"):
                A, d, _ = simulate(prob, fit.eta, interval, rng, start=A)
                moved = moved + d
                ms = (ValuedProblem(A, prob.free, mon, fit.directed, prob.reference).stats() if valued
                      else abs_stats(mon, A, fit.directed)) if mon else []
                rows.append({"draw": k + 1, **{nm: _value(v) for nm, v in zip(fit.statnames, obs + moved)},
                             **{nm: _value(v) for nm, v in zip(mnames, ms)}})
                if save:
                    nets.append(A.copy())
            if save:
                save_nets(nets, [f"{save}{k}" for k in range(1, int(count) + 1)], fit.nodes, fit.directed, fld,
                          getattr(fit, "multi", None))
            print(f"{int(count)} networks drawn" + (f"; saved as states {save}1 to {save}{int(count)}" if save else ""))
            from .outformats import Rows, to_format
            return Rows(rows, to_format(session, "table"))
        if not temporal:
            A, _, _ = simulate(prob, fit.eta, burnin, rng)
            nodes, directed = fit.nodes, fit.directed
        else:
            g_, nodes, y0, directed = network(fit.directed)
            bases = [(k, b) for k, f in fit.ops for b in parse(f, g, nodes, directed, relation=relation(nodes))]
            A = transition(bases, fit.eta, y0, directed, burnin, rng)
        kept, added = put(A, nodes, directed, fld, None if temporal else getattr(fit, "multi", None))
        print(f"simulated network: {kept + added} ties ({kept} kept, {added} new); undo() goes back")

    @cmd
    def dissolutionCoef(duration, deathRate=0):
        """The Persist(edges) coefficient that makes ties last `duration`
        steps on average, as EpiModel's dissolution_coefs(~offset(edges)):
        a tie survives a step with chance 1 - 1/duration, so its coefficient
        is log(duration - 1) (crude). With deathRate, each partner also
        leaves with that chance per step, so the tie itself must last
        longer: chance (1 - 1/duration) / (1 - deathRate)^2 (adjusted).
        Subtract it from the formation coefficient of edges fitted on a
        cross-section (EpiModel's edges-dissolution approximation). Returns
        {"crude": ..., "adjusted": ...}.

        Arguments:
            duration   the mean length of a tie, in steps (above 1)
            deathRate  the chance per step that a node leaves (default 0)

        Example: dissolutionCoef(25, deathRate=0.001)"""
        d, mu = float(duration), float(deathRate)
        if d <= 1 or not 0 <= mu < 1:
            raise GuessError("dissolutionCoef: duration should be above 1 and deathRate from 0 to below 1")
        p = (1 - 1 / d) / (1 - mu) ** 2
        if p >= 1:
            raise GuessError("dissolutionCoef: with this deathRate no tie can last that long on average")
        out = {"crude": math.log(d - 1), "adjusted": math.log(p / (1 - p))}
        print(f"dissolution: crude {out['crude']:.6g}, adjusted {out['adjusted']:.6g} (duration {d:g}, "
              f"death rate {mu:g})")
        return out

    @cmd
    @takes_formula(fit="terms", monitor="terms")
    def simulateTERGM(fit, steps=10, coef=None, monitor=None, save=True, seed=0, ranges=False):
        """Runs a temporal ERGM forward from the graph, one step at a time:
        each step draws the next network from the one before by the model's
        operators (Form, Persist, Diss, Cross, Change; see tergm). Each step
        is saved as a state (sim1, sim2, ...) for loadState, morph and
        stateGallery; the graph itself stays as it is. Returns a table with a
        row per step: the model's statistics for that step's transition, then
        the monitor terms counted on the step's network.

        Arguments:
            fit      the result of tergm(...), or a tergm formula with coef=,
                     e.g. Form(edges + mutual) + Persist(edges)
            steps    how many steps to simulate
            coef     the coefficients of a formula given as fit, one per
                     statistic (a list, or {"Form~edges": -3, ...})
            monitor  terms to count on each step's network, e.g.
                     edges + mutual (an operator counts across the step:
                     Form(edges))
            save     true saves step k as state simk; a name saves it as that
                     name and k; false saves none
            seed     random seed for the simulation
            ranges   true also writes the history on the graph as ranges
                     (spells, as tergm's networkDynamic output): the start
                     network is time 0 and step k the spell [k, k + 1); each
                     tie gets an edge (new ties a new one) whose range says
                     when it was on, edges never on get an empty range, and
                     every node the range 0 to steps + 1. It replaces the
                     graph's ranges; then spellDurations, makeSnapshots,
                     temporalReach and plotSpells read the history

        Example: simulateTERGM(Form(edges) + Persist(edges), coef=[-2.5, 0.7], steps=100, monitor=edges)"""
        g = session.graph
        nodes = g._nodes_list()
        if len(nodes) > MAX_NODES:
            raise GuessError(f"ERGMs here handle up to {MAX_NODES} nodes (this graph has {len(nodes)})")
        shown = [e for e in g._edges_list() if e._vals.get("visible", True)]
        if coef is None:
            if not hasattr(fit, "ops"):
                raise GuessError("simulateTERGM takes a tergm(...) fit, or a tergm formula with coef=[...], "
                                 "e.g. simulateTERGM(Form(edges) + Persist(edges), coef=[-2.5, 0.7])")
            ops, directed = fit.ops, fit.directed
        elif isinstance(fit, Fit):
            raise GuessError("coef= is for simulateTERGM(formula, coef=[...]); a fit has its own coefficients")
        else:
            ops, directed = tergm_ops(fit), any(e._directed for e in shown)
        y0 = _adjacency(nodes, [(e._n1, e._n2, e._directed) for e in shown], directed)
        rel = relation(nodes)
        bases = [(k, b) for k, f in ops for b in parse(f, g, nodes, directed, relation=rel)]
        terms = [op_term(k, b) for k, b in bases]
        e_ = fit.eta if coef is None else eta(terms, _coef_vector(coef, coef_names(terms)))
        if len(e_) != sum(len(t.names) for t in terms):
            raise GuessError("the graph's fields have changed since the fit (other values, other statistics); fit again")
        mon = [] if monitor is None else [(k, b) for k, f in tergm_ops(monitor, plain="")
                                          for b in parse(f, g, nodes, directed, relation=rel)]
        burnin = mcmc_defaults(len(nodes), 0, None, None)[2] if coef is not None else fit.mcmc[2]
        rng = np.random.default_rng(seed)
        save = "sim" if save is True else save
        rows, nets = [], []
        onset, spells = ({p: 0 for p in tie_pairs(y0, directed)} if ranges else {}), {}
        for t in range(1, int(steps) + 1):
            y1 = transition(bases, e_, y0, directed, burnin, rng)
            rows.append({"step": t, **op_stats(bases, y0, y1, directed), **op_stats(mon, y0, y1, directed, plain="")})
            if save:
                nets.append(y1)
            if ranges:
                for p in tie_pairs(y1 > y0, directed):
                    onset[p] = t
                for p in tie_pairs(y0 > y1, directed):
                    spells.setdefault(p, []).append((onset.pop(p), t))
            y0 = y1
        if save:
            save_nets(nets, [f"{save}{t}" for t in range(1, len(nets) + 1)], nodes, directed)
        if ranges:
            for p, a in onset.items():
                spells.setdefault(p, []).append((a, int(steps) + 1))
            write_spells(spells, nodes, directed, shown, int(steps) + 1)
        print(f"{len(rows)} steps simulated" + (f"; saved as states {save}1 to {save}{len(rows)}" if save and rows else ""))
        from .outformats import Rows, to_format
        return Rows(rows, to_format(session, "table"))

    def egp_model(formula, coef, process, rate, duration, what, bipartite=None):
        """An ERGM generating process on the graph: (nodes, A, directed, shown edges, terms,
        statistics' names, weights, rates(D, on, q), its process name, a two-mode network's
        first-mode mask or None)."""
        if isinstance(formula, Fit):
            if hasattr(formula, "ops"):
                raise GuessError(f"{what}: a tergm fit's coefficients are per discrete step; give the "
                                 "formula with coef=, e.g. Form(edges) + Persist(edges)")
            if coef is not None:
                raise GuessError(f"coef= is for {what}(formula, coef=[...]); a fit has its own coefficients")
            formula, coef = formula.model, formula.theta
        elif coef is None:
            raise GuessError(f"{what}(formula) needs the coefficients: coef=[...], one per term's statistic")
        g = session.graph
        nodes = g._nodes_list()
        if len(nodes) > MAX_NODES:
            raise GuessError(f"ERGMs here handle up to {MAX_NODES} nodes (this graph has {len(nodes)})")
        shown = [e for e in g._edges_list() if e._vals.get("visible", True)]
        directed = any(e._directed for e in shown)
        A = _adjacency(nodes, [(e._n1, e._n2, e._directed) for e in shown], directed)
        f, rel = as_formula(formula), relation(nodes)
        mode1 = None
        if bipartite is not None:
            if directed:
                raise GuessError("two-mode (bipartite) processes are for undirected networks")
            mode1 = two_mode(g, nodes, A, bipartite)[1]
        ops = tergm_ops(f) if any(t.name in TERGM_OPS for t in f) else None
        want = "CSTERGM" if ops else "CDCSTERGM" if duration is not None else process or "LERGM"
        if (want not in EGP_PROCESSES and not ops and duration is None) or process not in (None, want):
            raise GuessError(f"{what}: process is one of {', '.join(EGP_PROCESSES)}; a formula of Form(...) "
                             "+ Persist(...) or Diss(...) is a CSTERGM, and duration= makes a CDCSTERGM")
        if ops:
            if duration is not None or any(k not in SEPARABLE for k, _ in ops):
                raise GuessError(f"{what}: a continuum STERGM joins Form(...) with Persist(...) or Diss(...) "
                                 "(no duration=, Cross or Change)")
            terms = [op_term(k, b) for k, f_ in ops for b in parse(f_, g, nodes, directed, relation=rel, mode1=mode1)]
        else:
            terms = parse(f, g, nodes, directed, relation=rel, mode1=mode1)
        names = coef_names(terms)
        e_ = eta(terms, _coef_vector(coef, names))
        form = np.array([op_kind(t) == "Form" for t in terms for _ in t.names], bool) if ops else None
        if duration is not None and not float(duration) > 0:
            raise GuessError("duration= is the mean time a tie lasts: a number above 0")
        diss = None if duration is None else -math.log(float(duration))
        if not float(rate) > 0:
            raise GuessError("rate= scales how fast the process runs: a number above 0")
        lr = math.log(float(rate))
        return (nodes, A, directed, shown, terms, [nm for t in terms for nm in t.names], e_,
                lambda D, on, q: egp_log_rates(want, D, on, e_, q, form, diss) + lr, want, mode1)

    def abs_stats(terms, A, directed):
        """The statistics of A as statnet's summary() counts them (from the empty network's)."""
        return (Problem(A, np.ones_like(A, bool), terms, directed).stats()
                + np.concatenate([t.empty(len(A)) for t in terms]))

    @cmd
    @takes_formula(formula="terms", monitor="terms")
    def simulateEGP(formula, coef=None, time=None, events=None, process=None, rate=1, duration=None,
                    checkpoints=1, logSpaced=False, runs=1, monitor=None, save=True, ranges=False, seed=0,
                    bipartite=None):
        """Runs an ERGM generating process from the graph (Butts 2023, as
        ergmgp's simEGP and simEGPTraj): in continuous time, one tie forms
        or dissolves at a time, each pair of nodes at a rate set by the
        model, and in the long run the networks are the model's ERGM. Each
        checkpoint is saved as a state (sim1, sim2, ...); the graph stays as
        it is. Returns a table with a row per checkpoint (and the start):
        the time, the toggles so far, the model's statistics and the
        monitor terms. Stop by time= for equilibrium draws: stopping after a
        number of events biases the last network.

        Arguments:
            formula      the model's terms, or an ergm(...) fit; Form(...) +
                         Persist(...) (or Diss(...)) makes a continuum STERGM
                         (CSTERGM): ties form at rate exp(the Form potential
                         gained) and end at rate exp(minus the Persist
                         potential lost); Diss(edges) alone is a constant
                         dissolution rate (CDCSTERGM), Form(edges) alone a
                         constant formation rate (CFCSTERGM)
            coef         the coefficients, one per statistic (a list, or
                         {"edges": -2, ...}); a fit has its own
            time         how long to run (the process's time units)
            events       or how many toggles to run
            process      how a toggle's rate follows the potential q
                         (coefficients x statistics) it gains, d:
                           "LERGM"   1 / (1 + exp(-d)) (default)
                           "CRSAOM"  exp(q after the toggle)
                           "CI"      min(1, exp(d))
                           "DS"      exp(-q before) / the number of dyads
                           "CTERGM"  exp(d); its equilibrium is the ERGM
                                     with twice the coefficients
            rate         multiplies every rate (the time scale)
            duration     the mean time a tie lasts: ties end at rate
                         1 / duration and form at that rate times
                         exp(d), so the equilibrium is the formula's ERGM
                         (a CDCSTERGM from an ERGM)
            checkpoints  how many checkpoints, evenly spaced up to time=
                         (or events=); the last is the end
            logSpaced    true spaces the checkpoints in log time: the k-th
                         of K at (T + 1)^(k / K) - 1
            runs         how many independent runs from the graph, each a
                         block of rows (column run); save and ranges keep
                         the first
            monitor      more terms to count at each checkpoint, e.g.
                         triangle + kstar(2)
            save         true saves checkpoint k as state simk; a name
                         saves it as that name and k; false saves none
            ranges       true writes the first run's history on the graph
                         as ranges (spells [onset, terminus), real-valued
                         times; the start network's ties begin at 0); it
                         replaces the graph's ranges, so spellDurations,
                         makeSnapshots, temporalReach, plotSpells and
                         showTime read the history
            seed         random seed
            bipartite    for a two-mode network, the node field saying which
                         side each node is on (as in ergm): only ties
                         between the sides form, and two-mode terms
                         (b1star, gwb1degree, ...) can be used

        Example: simulateEGP(edges + esp(0), coef=[-2, 0.5], time=100, checkpoints=10, ranges=true)"""
        nodes, A, directed, shown, terms, statnames, e_, rates, proc, mode1 = egp_model(
            formula, coef, process, rate, duration, "simulateEGP", bipartite)
        free = None if mode1 is None else mode1[:, None] != mode1[None, :]
        if (time is None) == (events is None):
            raise GuessError("simulateEGP: give time= (how long to run) or events= (how many toggles)")
        by_time = time is not None
        until = float(time) if by_time else int(events)
        K = int(checkpoints)
        if not until > 0 or K < 1 or int(runs) < 1:
            raise GuessError("simulateEGP: time= (or events=), checkpoints= and runs= should be above 0")
        k = np.arange(1, K + 1)
        marks = (until + 1) ** (k / K) - 1 if logSpaced else until * k / K
        marks = [0] + (list(marks) if by_time else sorted(set(np.rint(marks).astype(int).tolist())))
        rel = relation(nodes)
        mon = [] if monitor is None else parse(as_formula(monitor), session.graph, nodes, directed, relation=rel,
                                               mode1=mode1)
        mnames = [nm for t in mon for nm in t.names]
        s0 = abs_stats(terms, A, directed)
        rng = np.random.default_rng(seed)
        rows, nets, log, end = [], [], [], 0.0
        for r in range(int(runs)):
            snaps, lg, T, stuck = egp_run(rates, terms, A, s0, e_, directed, rng, until, by_time, marks,
                                          ranges and r == 0, free)
            for t, ev, A_, s_ in snaps:
                rows.append({**({"run": r + 1} if int(runs) > 1 else {}), "time": round(t, 6), "events": ev,
                             **{nm: _value(v) for nm, v in zip(statnames, s_)},
                             **({nm: _value(v) for nm, v in zip(mnames, abs_stats(mon, A_, directed))} if mon else {})})
            if r == 0:
                nets, log, end = [A_ for _t, _e, A_, _s in snaps[1:]], lg, T
        save = "sim" if save is True else save
        if save:
            save_nets(nets, [f"{save}{t}" for t in range(1, len(nets) + 1)], nodes, directed)
        if ranges:
            onset, spells = {p: 0.0 for p in tie_pairs(A, directed)}, {}
            for t, i, j in log:
                if (i, j) in onset:
                    spells.setdefault((i, j), []).append((onset.pop((i, j)), t))
                else:
                    onset[(i, j)] = t
            for p, a in onset.items():
                spells.setdefault(p, []).append((a, end))
            write_spells(spells, nodes, directed, shown, end)
        if stuck:
            print("the process stopped early: no dyad can toggle (every rate is 0: do -inf coefficients forbid every "
                  "change?)")
        print(f"{proc}: {int(runs)} run{'s' if int(runs) > 1 else ''} to time {end:g}, {rows[-1]['events']} toggles"
              + (" in the last" if int(runs) > 1 else "")
              + (f"; checkpoints saved as states {save}1 to {save}{len(nets)}" if save and nets else ""))
        from .outformats import Rows, to_format
        return Rows(rows, to_format(session, "table"))

    @cmd
    @takes_formula(formula="terms")
    def egpHazard(formula, coef=None, process=None, rate=1, duration=None, toggles="all", bipartite=None):
        """The rate at which each pair of nodes would toggle next (form or
        end its tie) under an ERGM generating process, from the graph as it
        is (ergmgp's EGPHazard). Returns a table, fastest first: from, to,
        formation (true for a tie that would form) and logHazard (the log
        rate; exp(logHazard) is the expected toggles per unit of time).

        Arguments:
            formula   the model, as in simulateEGP
            coef      the coefficients, as in simulateEGP
            process   "LERGM" (default), "CRSAOM", "CI", "DS" or "CTERGM",
                      as in simulateEGP
            rate      multiplies every rate
            duration  the mean tie duration of a CDCSTERGM, as in
                      simulateEGP
            toggles   "all" pairs, "edges" (ties that would end) or
                      "nulls" (ties that would form)
            bipartite  for a two-mode network, the node field saying which
                       side each node is on: only pairs across the sides

        Example: egpHazard(edges + esp(0), coef=[-1.5, 0.3]) >> table"""
        if toggles not in ("all", "edges", "nulls"):
            raise GuessError('toggles is "all", "edges" or "nulls"')
        nodes, A, directed, _shown, terms, _names, _e, rates, _proc, mode1 = egp_model(
            formula, coef, process, rate, duration, "egpHazard", bipartite)
        n = len(nodes)
        ii, jj = np.nonzero((~np.eye(n, dtype=bool) if directed else np.triu(np.ones((n, n), bool), 1))
                            & (True if mode1 is None else mode1[:, None] != mode1[None, :]))
        D = np.concatenate([t.all(A, directed) for t in terms], -1)[ii, jj]
        on = A[ii, jj] > 0
        L = rates(D, on, float(abs_stats(terms, A, directed) @ _e))
        keep = {"all": np.ones_like(on), "edges": on, "nulls": ~on}[toggles]
        rows = [{"from": nodes[ii[d]], "to": nodes[jj[d]], "formation": not on[d], "logHazard": round(float(L[d]), 6)}
                for d in np.flatnonzero(keep)[np.argsort(-L[keep], kind="stable")].tolist()]
        from .outformats import Rows, to_format
        return Rows(rows, to_format(session, "table"))

    session.ergm_helpers = {"relation": relation, "state_values": state_values,      # for btergm.py
                            "gof_chart": gof_chart}                                  # and saomGOF
