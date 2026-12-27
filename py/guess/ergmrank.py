"""Rank-order ERGMs (statnet's ergm.rank; Krivitsky & Butts 2017): each ego ranks
all its alters, the response holds the ranking with higher values preferred (R's
"descrank"), and the CompleteOrder reference is uniform over the complete orders.

Every term is a function of I[a, j, k] = (a ranks j over k), j, k != a. A term's
change when one ego's row changes is the difference of its part touching that row
(part), so the sampler only swaps two alters of one ego and re-counts that part."""
import math

import numpy as np

from .ergm import Term, check_time
from .model import GuessError, progress


def comparisons(Y):
    """I[a, j, k] = 1 when ego a values j above k (j, k != a, j != k)."""
    n = len(Y)
    I = (Y[:, :, None] > Y[:, None, :]).astype(float)
    off = ~np.eye(n, dtype=bool)
    return I * (off[:, :, None] & off[:, None, :])


def row(Y, i):
    """I[i] for row i of Y."""
    r = Y[i]
    m = (r[:, None] > r[None, :]).astype(float)
    m[i, :] = m[:, i] = 0
    return m


class Order:
    """The comparisons of Y, kept as I and two transposed copies (K[x, y, z] = I[y, z, x],
    J[x, y, z] = I[y, x, z]) so the parts are batched matrix products; S sums I over egos."""

    def __init__(self, Y):
        self.Y, self.I = Y, comparisons(Y)
        self.K, self.J = self.I.transpose(2, 0, 1).copy(), self.I.transpose(1, 0, 2).copy()
        self.S = self.I.sum(0)

    def set_row(self, i):
        Ii = row(self.Y, i)
        self.S += Ii - self.I[i]
        self.I[i], self.K[:, i, :], self.J[:, i, :] = Ii, Ii.T, Ii


class RankTerm(Term):
    """A rank term: total(o), its statistic, and part(o, i), the sum of its terms that
    involve ego i's row (o an Order)."""
    rank = True

    def stat(self, Y, directed):
        return np.atleast_1d(self.total(Order(Y)))

    def change(self, Y, i, j, v, directed):
        o = Order(Y.copy())
        before = self.part(o, i)
        o.Y[i, j] = v
        o.set_row(i)
        return np.atleast_1d(self.part(o, i) - before)


class Deference(RankTerm):
    # sum over a, b, c of I[a, b, c] I[b, c, a]: ego i appears as a or as b
    def total(self, o):
        return float(np.einsum("abc,bca->", o.I, o.I))

    def part(self, o, i):
        I = o.I
        return float((I[i] * I[:, :, i]).sum() + (I[:, i, :] * I[i].T).sum())


class Nonconformity(RankTerm):
    """sum over egos a != l and alters j, k of I[a, j, k] W I[l, k, j]; W is 1 ("all"),
    I[a, l, j] (localAND, local2: l over the one a prefers), I[a, l, k] (local1), or a
    weight of a's value for l (thresholds, geometric; doubled, as ergm.rank counts them)."""

    def __init__(self, names, to, par):
        super().__init__(names)
        self.to, self.par = to, par

    def weights(self, v, above):
        """(statistics, ...) weights of an ego's values v for l, with above[...] the number
        of alters it ranks above l, for thresholds and geometric."""
        if self.to == "geometric":
            return (2 * self.par ** above)[None]
        cuts = self.par                                 # from t up to the next higher threshold
        return np.array([2.0 * ((v >= t) & ((v < cuts[k - 1]) if k else True)) for k, t in enumerate(cuts)])

    def total(self, o):
        I = o.I
        if self.to == "all":
            return float((o.S * o.S.T).sum())
        if self.to in ("local1", "local2", "localAND"):
            return float(np.einsum(f"ajk,{'alk' if self.to == 'local1' else 'alj'},lkj->", I, I, I))
        Y, off = o.Y, ~np.eye(len(I), dtype=bool)
        Yd = np.where(off, Y, -np.inf)
        W = self.weights(Y, (Yd[:, None, :] > Y[:, :, None]).sum(2)) * off
        out = [float(np.einsum("al,ajk,lkj->", w, I, I)) for w in W]
        return np.array(out) if len(out) > 1 else out[0]

    def part(self, o, i):
        I, Ii = o.I, o.I[i]
        if self.to == "all":
            return 2.0 * float((Ii * (o.S - Ii).T).sum())
        col = I[:, i, :]                                 # col[a, x] = I[a, i, x]
        if self.to == "local1":
            # a = i: sum over k, l of I[i, l, k] (sum over j of I[l, k, j] I[i, j, k]); l = i likewise
            return float(((o.J @ Ii.T[:, :, None])[:, :, 0] * Ii.T).sum()
                         + ((o.K @ Ii[:, :, None])[:, :, 0] * col.T).sum())
        if self.to in ("local2", "localAND"):
            return float(((o.K @ Ii[:, :, None])[:, :, 0] * Ii.T).sum()
                         + ((o.J @ Ii.T[:, :, None])[:, :, 0] * col.T).sum())
        n, Y = len(I), o.Y
        flat = I.reshape(n, -1)
        Yd = np.where(np.eye(n, dtype=bool), -np.inf, Y)
        wr = self.weights(Y[i], (Yd[i][None, :] > Y[i][:, None]).sum(1))      # i's weights for each l
        wc = self.weights(Y[:, i], (Yd > Y[:, i][:, None]).sum(1))           # each ego's weight for i
        wr[:, i] = wc[:, i] = 0
        out = np.array([float((Ii * (r @ flat).reshape(n, n).T).sum() + ((c @ flat).reshape(n, n) * Ii.T).sum())
                        for r, c in zip(wr, wc)])
        return out if len(out) > 1 else float(out[0])


class Inconsistency(RankTerm):
    """sum over a, j, k of w[a, j, k] when a's ranking of j against k differs from x's."""

    def __init__(self, names, X, W):
        super().__init__(names)
        self.Xc, self.W = comparisons(X), W

    def total(self, o):
        return float((self.W * (o.I != self.Xc)).sum())

    def part(self, o, i):
        return float((self.W[i] * (o.I[i] != self.Xc[i])).sum())


class Covariate(RankTerm):
    """sum over a, j, k of I[a, j, k] (x[a, j] - x[a, k]): rank.edgecov, and rank.nodeicov
    with x[a, j] = v[j]."""

    def __init__(self, names, X):
        super().__init__(names)
        self.D = X[:, :, None] - X[:, None, :]

    def total(self, o):
        return float((o.I * self.D).sum())

    def part(self, o, i):
        return float((o.I[i] * self.D[i]).sum())


def rank_term(name, args, kw, values, nodes, directed, relation):
    """A term of ergm.rank, named and defined as in its documentation."""
    n = len(nodes)
    if not directed:
        raise GuessError(f"{name} is for rankings: directed edges, one from each node to each other node")

    def need(lo, hi, what):
        if not lo <= len(args) <= hi:
            raise GuessError(f"{name} takes {what}")

    def matrix(what):
        need(1, 2, f"{what}, e.g. {name}(rank0)")
        X = np.asarray(relation(args[0], str(args[1]) if len(args) == 2 else None), float)
        return X, str(args[1]) if len(args) == 2 else str(args[0])

    if name == "rank.deference":
        need(0, 0, "no arguments")
        return Deference(["deference"])
    if name == "rank.nonconformity":
        need(0, 2, 'which egos count and a parameter, e.g. rank.nonconformity("localAND")')
        to = args[0] if args else "all"
        tos = ("all", "localAND", "local1", "local2", "thresholds", "geometric")
        if to not in tos:
            raise GuessError(f"rank.nonconformity: to should be one of {', '.join(map(repr, tos))}")
        par = args[1] if len(args) == 2 else None
        if to == "thresholds":
            pars = par if isinstance(par, list) else [par]
            if not pars or not all(isinstance(t, (int, float)) and not isinstance(t, bool) for t in pars):
                raise GuessError('rank.nonconformity("thresholds", par): par is a value or a list, e.g. [4, 12]')
            cuts = sorted(pars, reverse=True)
            return Nonconformity([f"nonconformity.over.{t:g}" for t in cuts], to, cuts)
        if to == "geometric":
            if not isinstance(par, (int, float)) or isinstance(par, bool):
                raise GuessError('rank.nonconformity("geometric", par): par is a number, e.g. 0.5')
            return Nonconformity([f"nonconformity.gw..{par:g}"], to, float(par))
        if par is not None:
            raise GuessError(f'rank.nonconformity("{to}") takes no parameter')
        return Nonconformity(["nonconformity" if to == "all" else f"nonconformity.{to}"], to, None)
    if name == "rank.inconsistency":
        X, label = matrix("a ranking to compare with (an edge field)")
        W = kw.get("weights")
        given = np.ones((n, n, n), bool)               # the weights whose mean wtcenter takes
        if W is None:
            W = np.ones((n, n, n))
        elif callable(W):
            # as ergm.rank: a function's weights are centred over the triples it weighs (i, j, k distinct)
            W = np.array([[[float(W(a, b, c)) if len({a, b, c}) == 3 else 0.0 for c in nodes] for b in nodes]
                          for a in nodes])
            given = np.array([[[len({a, b, c}) == 3 for c in range(n)] for b in range(n)] for a in range(n)])
        else:
            W = np.asarray(W, float)
            if W.shape != (n, n, n):
                raise GuessError(f"rank.inconsistency: weights is {n} x {n} x {n} (ego, j, k) or a function of three nodes")
        center = kw.get("wtcenter", False)
        if center:
            W = W - W[given].mean()
        return Inconsistency([f"inconsistency.{label}" + (":wc" if center else "")], X, W)
    if name == "rank.edgecov":
        X, label = matrix("a dyadic covariate (an edge field, another graph or a matrix)")
        return Covariate([f"edgecov.rank.{label}"], X)
    if name == "rank.nodeicov":
        need(1, 1, "a numeric node field, e.g. rank.nodeicov(age)")
        v = np.asarray(values(str(args[0]), True), float)
        return Covariate([f"nodeicov.rank.{args[0]}"], np.tile(v, (n, 1)))
    raise GuessError(f"unknown rank term {name!r}")


class OrderReference:
    """CompleteOrder: uniform over each ego's complete orders of its alters."""
    name, lo, hi, proper = "CompleteOrder", -math.inf, math.inf, True

    @staticmethod
    def logh(y):
        return 0.0

    def check(self, Y, where):
        for i in range(len(Y)):
            v = Y[i][where[i]]
            if len(np.unique(v)) != len(v):
                raise GuessError("the CompleteOrder reference needs each node to rank its others with no ties: "
                                 "one edge to each other node, with distinct values (higher is preferred)")


def simulate_order(problem, theta, steps, rng, start, every, score):
    """Metropolis-Hastings over complete orders: swap two free alters of one ego (a
    symmetric proposal; ergm.rank's AlterSwap)."""
    o = Order((problem.y if start is None else start).astype(float))
    Y = o.Y
    delta = np.zeros(problem.k)
    out = []
    alters = [np.flatnonzero(problem.free[i]) for i in range(len(Y))]
    egos = [i for i, a in enumerate(alters) if len(a) >= 2]
    if not egos:
        return Y, delta, [delta.copy()] * (steps // every if every else 0)
    terms = problem.terms
    rank = [getattr(t, "rank", False) for t in terms]
    pick, u = rng.integers(len(egos), size=steps), rng.random(steps)
    a1, a2 = rng.random(steps), rng.random(steps)
    for s in range(steps):
        if s % 20000 == 0:
            check_time()
            progress(s, steps, "MCMC steps")
        i = egos[pick[s]]
        al = alters[i]
        m = len(al)
        p = int(a1[s] * m) % m
        q = (p + 1 + int(a2[s] * (m - 1)) % (m - 1)) % m
        j, k = al[p], al[q]
        before = [t.part(o, i) if r else None for t, r in zip(terms, rank)]
        Y[i, j], Y[i, k] = Y[i, k], Y[i, j]
        o.set_row(i)
        ch = np.concatenate([np.atleast_1d(t.part(o, i) - b) if r else _swap_change(t, Y, i, j, k, problem)
                             for t, b, r in zip(terms, before, rank)])
        logr = score(ch)
        if logr >= 0 or u[s] < math.exp(logr):
            delta += ch
        else:
            Y[i, j], Y[i, k] = Y[i, k], Y[i, j]
            o.set_row(i)
        if every and (s + 1) % every == 0:
            out.append(delta.copy())
    return Y, delta, out


def _swap_change(t, Y, i, j, k, problem):
    """Another valued term's change for the swap just made in Y (undone, then redone value by value)."""
    vj, vk = Y[i, j], Y[i, k]
    Y[i, j], Y[i, k] = vk, vj
    c1 = t.change(Y, i, j, vj, problem.directed)
    Y[i, j] = vj
    c2 = t.change(Y, i, k, vk, problem.directed)
    Y[i, k] = vk
    return c1 + c2
