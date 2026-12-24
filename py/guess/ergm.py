"""Exponential random graph models (ERGMs) and separable temporal ERGMs, written
from the published methods (not from statnet's GPL code):

- change statistics and pseudo-likelihood (MPLE): Strauss and Ikeda (1990);
- curved terms gwesp / gwdegree with fixed decay: Hunter (2007), Snijders,
  Pattison, Robins and Handcock (2006);
- MCMC maximum likelihood: Geyer and Thompson (1992), Hunter and Handcock
  (2006), with steps kept where the sample supports them (effective sample
  size, in the spirit of Hummel, Hunter and Handcock 2012);
- the tie / no-tie (TNT) Metropolis-Hastings sampler: Morris, Handcock and
  Hunter (2008);
- goodness of fit on degrees, edgewise shared partners and geodesic distances:
  Hunter, Goodreau and Handcock (2008);
- separable temporal ERGMs (formation and persistence, conditional MLE):
  Krivitsky and Handcock (2014).

A model is a formula string, as in R: "edges + nodematch(dept) + gwesp(0.5)".
Term names and labels follow statnet's so results can be compared.
"""
import ast
import math
from collections import defaultdict

import numpy as np

from .model import GuessError, check_time

MAX_NODES = 3000


# ---- terms -------------------------------------------------------------------------
# Each term gives, for every dyad, the change in its statistic(s) when that dyad's
# tie is added to the network without it ("all", for MPLE), and the same for one
# dyad of the current network ("one", for simulation). Observed statistics are the
# sum of the changes as the network's ties are added one by one.

def _comb_table(n, k):
    return np.array([math.comb(d, k) for d in range(n + 2)], float)


class Term:
    dependent = True          # the change depends on the rest of the network

    def __init__(self, names):
        self.names = names

    def all(self, A, directed):
        raise NotImplementedError

    def one(self, A, i, j, directed):
        raise NotImplementedError


class Edges(Term):
    dependent = False

    def all(self, A, directed):
        return np.ones(A.shape + (1,))

    def one(self, A, i, j, directed):
        return np.ones(1)


class Mutual(Term):
    def all(self, A, directed):
        return A.T[..., None]

    def one(self, A, i, j, directed):
        return np.array([A[j, i]])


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


class TTriple(Term):
    def all(self, A, directed):
        return (A @ A.T + A.T @ A + A @ A)[..., None]

    def one(self, A, i, j, directed):
        return np.array([A[i] @ A[j] + A[:, i] @ A[:, j] + A[i] @ A[:, j]])


class CTriple(Term):
    def all(self, A, directed):
        return (A @ A).T[..., None]

    def one(self, A, i, j, directed):
        return np.array([A[j] @ A[:, i]])


class KStar(Term):
    """kstar(k) (undirected), istar(k) / ostar(k) (directed: by in- or out-degree)."""

    def __init__(self, names, k, which):
        super().__init__(names)
        self.k, self.which = k, which

    def _degs(self, A):
        return A.sum(0) if self.which == "in" else A.sum(1)

    def all(self, A, directed):
        c = _comb_table(len(A), self.k - 1)
        if self.which == "both":
            d = A.sum(1)
            return (c[(d[:, None] - A).astype(int)] + c[(d[None, :] - A).astype(int)])[..., None]
        d = self._degs(A)
        if self.which == "in":
            return c[(d[None, :] - A).astype(int)][..., None]
        return c[(d[:, None] - A).astype(int)][..., None]

    def one(self, A, i, j, directed):
        c = math.comb
        if self.which == "both":
            return np.array([c(int(A[i].sum()), self.k - 1) + c(int(A[j].sum()), self.k - 1)], float)
        if self.which == "in":
            return np.array([c(int(A[:, j].sum()), self.k - 1)], float)
        return np.array([c(int(A[i].sum()), self.k - 1)], float)


class GWESP(Term):
    """Geometrically weighted edgewise shared partners, fixed decay. Directed: outgoing
    two-paths (OTP), so the partners of a tie i->j are the k with i->k and k->j."""

    def __init__(self, names, decay):
        super().__init__(names)
        self.a, self.r = decay, 1 - math.exp(-decay)

    def all(self, A, directed):
        S = A @ A
        M = A * self.r ** S
        # shared partners of the other ties counted without the tie i-j itself: one fewer when it is there
        # (one more partner multiplies a tie's term by r, so the change is r ** partners)
        other = (M @ A.T + A.T @ M) if directed else (M @ A + (M @ A).T)
        return (math.exp(self.a) * (1 - self.r ** S) + other / self.r ** A)[..., None]

    def one(self, A, i, j, directed):
        r = self.r
        if directed:
            out = math.exp(self.a) * (1 - r ** (A[i] @ A[:, j]))
            m = np.flatnonzero(A[i] * A[j])               # ties i->m that gain j as a partner
            out += (r ** (A[i] @ A[:, m])).sum()
            m = np.flatnonzero(A[:, i] * A[:, j])         # ties m->j that gain i
            return np.array([out + (r ** (A[m] @ A[:, j])).sum()])
        cn = np.flatnonzero(A[i] * A[j])
        s = A[i] @ A[j]
        out = math.exp(self.a) * (1 - r ** s)
        if len(cn):
            out += (r ** (A[i] @ A[:, cn]) + r ** (A[j] @ A[:, cn])).sum()
        return np.array([out])


class GWDegree(Term):
    """Geometrically weighted degree, fixed decay; which: both (undirected), in, out."""

    def __init__(self, names, decay, which):
        super().__init__(names)
        self.r, self.which = 1 - math.exp(-decay), which

    def all(self, A, directed):
        if self.which == "in":
            d = A.sum(0)
            return (self.r ** (d[None, :] - A))[..., None]
        d = A.sum(1)
        if self.which == "out":
            return (self.r ** (d[:, None] - A))[..., None]
        return (self.r ** (d[:, None] - A) + self.r ** (d[None, :] - A))[..., None]

    def one(self, A, i, j, directed):
        if self.which == "in":
            return np.array([self.r ** A[:, j].sum()])
        if self.which == "out":
            return np.array([self.r ** A[i].sum()])
        return np.array([self.r ** A[i].sum() + self.r ** A[j].sum()])


class Degree(Term):
    """degree(k): nodes with exactly k ties (isolates: k = 0); undirected."""

    def __init__(self, names, k):
        super().__init__(names)
        self.k = k

    def all(self, A, directed):
        d = A.sum(1)
        di, dj = d[:, None] - A, d[None, :] - A
        k = self.k
        return ((di + 1 == k).astype(float) - (di == k) + (dj + 1 == k) - (dj == k))[..., None]

    def one(self, A, i, j, directed):
        k, di, dj = self.k, A[i].sum(), A[j].sum()
        return np.array([float(di + 1 == k) - float(di == k) + float(dj + 1 == k) - float(dj == k)])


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


def parse(formula, graph, nodes, directed, values=None, relation=None):
    """Terms from a formula string. values(name, numeric) gives a node field's values
    (defaults to the graph's; temporal models use a saved state's); relation(x, attr)
    gives edgecov's n x n matrix."""
    if values is None:
        def values(name, numeric):
            return _values(graph, nodes, name, numeric)
    if not isinstance(formula, str) or not formula.strip():
        raise GuessError('a model is a formula, e.g. "edges + nodematch(dept) + gwesp(0.5)"')
    try:
        tree = ast.parse(formula.strip(), mode="eval").body
    except SyntaxError:
        raise GuessError(f"can't read the formula {formula!r}") from None
    parts = []

    def split(t):
        if isinstance(t, ast.BinOp) and isinstance(t.op, ast.Add):
            split(t.left)
            split(t.right)
        else:
            parts.append(t)
    split(tree)
    n = len(nodes)
    terms = []
    for t in parts:
        if isinstance(t, ast.Name):
            name, args = t.id, []
        elif isinstance(t, ast.Call) and isinstance(t.func, ast.Name) and all(k.arg for k in t.keywords):
            name = t.func.id

            def arg(a):
                if isinstance(a, ast.Constant):
                    return a.value
                if isinstance(a, ast.Name):         # a field named without quotes; true / false as in GUESS
                    return {"true": True, "false": False, "True": True, "False": False}.get(a.id, a.id)
                raise GuessError(f"can't read the term {ast.unparse(t)!r}")
            args = [arg(a) for a in t.args]
            kw = {k.arg: arg(k.value) for k in t.keywords}
        else:
            raise GuessError(f"can't read the term {ast.unparse(t)!r} (terms are joined with +)")
        if isinstance(t, ast.Name):
            kw = {}
        allowed = KEYWORDS.get(name, ())
        for k in kw:
            if k not in allowed:
                raise GuessError(f"{name} has no option {k}=" + (f"; options: {', '.join(allowed)}" if allowed
                                                                  else "; it takes no options"))
        terms.append(_term(name, args, values, nodes, directed, kw, relation))
    return terms


KEYWORDS = {"nodematch": ("diff",)}


TERMS = ("edges, mutual, sender, receiver, triangle, ttriple, ctriple, kstar(k), istar(k), ostar(k), gwesp(decay), "
         "gwdegree(decay), gwidegree(decay), gwodegree(decay), degree(k), isolates, nodematch(field, diff=false), "
         "edgecov(x), nodecov(field), nodeicov(field), nodeocov(field), absdiff(field), nodefactor(field)")


def _term(name, args, values, nodes, directed, kw=None, relation=None):
    kw = kw or {}
    n = len(nodes)
    def need(count, what):
        if len(args) != count:
            raise GuessError(f"{name} takes {what}")

    def number(x, what):
        if not isinstance(x, (int, float)) or isinstance(x, bool):
            raise GuessError(f"{name}: {what} should be a number")
        return x

    def only(kind):
        if (kind == "directed") != directed:
            raise GuessError(f"{name} is for {kind} networks")

    if name == "edges":
        need(0, "no arguments")
        return Edges(["edges"])
    if name == "mutual":
        need(0, "no arguments")
        only("directed")
        return Mutual(["mutual"])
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
    if name == "triangle":
        need(0, "no arguments")
        return Triangle(["triangle"])
    if name in ("ttriple", "ctriple"):
        need(0, "no arguments")
        only("directed")
        return (TTriple if name == "ttriple" else CTriple)([name])
    if name in ("kstar", "istar", "ostar"):
        need(1, "the number of edges in the star, e.g. kstar(2)")
        k = int(number(args[0], "k"))
        if k < 1:
            raise GuessError(f"{name}: k should be 1 or more")
        only("undirected" if name == "kstar" else "directed")
        return KStar([f"{name}{k}"], k, {"kstar": "both", "istar": "in", "ostar": "out"}[name])
    if name in ("gwesp", "gwdegree", "gwidegree", "gwodegree"):
        need(1, f"a decay, e.g. {name}(0.5)")
        a = float(number(args[0], "decay"))
        if a <= 0:
            raise GuessError(f"{name}: the decay should be above 0")
        if name == "gwesp":
            # shortcut: directed GWESP is OTP only (statnet's default); add ITP/OSP/ISP if asked
            return GWESP([f"gwesp.OTP.fixed.{a:g}" if directed else f"gwesp.fixed.{a:g}"], a)
        only("undirected" if name == "gwdegree" else "directed")
        label = {"gwdegree": "gwdeg", "gwidegree": "gwideg", "gwodegree": "gwodeg"}[name]
        return GWDegree([f"{label}.fixed.{a:g}"], a, {"gwdegree": "both", "gwidegree": "in", "gwodegree": "out"}[name])
    if name in ("degree", "isolates"):
        only("undirected")
        if name == "isolates":
            need(0, "no arguments")
            return Degree(["isolates"], 0)
        need(1, "a degree, e.g. degree(1)")
        k = int(number(args[0], "k"))
        return Degree([f"degree{k}"], k)
    if name in ("nodematch", "nodecov", "nodeicov", "nodeocov", "absdiff", "nodefactor"):
        need(1, f"a node field, e.g. {name}(dept)")
        field = str(args[0])
        numeric = name not in ("nodematch", "nodefactor")
        v = values(field, numeric)
        if name == "nodematch" and kw.get("diff", False) is not False:
            if kw["diff"] is not True:
                raise GuessError("nodematch: diff should be true or false")
            levels = sorted({x for x in v if x is not None}, key=lambda x: (str(type(x)), x))
            mats = [np.array([x == lev for x in v], float) for lev in levels]
            return Dyadic([f"nodematch.{field}.{lev}" for lev in levels],
                          np.stack([m[:, None] * m[None, :] for m in mats], -1))
        if name == "nodematch":
            codes = {x: i for i, x in enumerate(dict.fromkeys(v))}
            c = np.array([codes[x] if x is not None else -1 - i for i, x in enumerate(v)])
            return Dyadic([f"nodematch.{field}"], (c[:, None] == c[None, :]).astype(float)[..., None])
        if name == "nodefactor":
            levels = sorted({x for x in v if x is not None}, key=lambda x: (str(type(x)), x))
            if len(levels) < 2:
                raise GuessError(f"nodefactor({field}) needs at least two values")
            mats = []
            for lev in levels[1:]:                      # the first level is the baseline, as in statnet
                ind = np.array([x == lev for x in v], float)
                mats.append(ind[:, None] + ind[None, :])
            return Dyadic([f"nodefactor.{field}.{lev}" for lev in levels[1:]], np.stack(mats, -1))
        if name == "absdiff":
            return Dyadic([f"absdiff.{field}"], np.abs(v[:, None] - v[None, :])[..., None])
        if name == "nodecov":
            return Dyadic([f"nodecov.{field}"], (v[:, None] + v[None, :])[..., None])
        only("directed")
        M = np.repeat(v[None, :], n, 0) if name == "nodeicov" else np.repeat(v[:, None], n, 1)
        return Dyadic([f"{name}.{field}"], M[..., None])
    if name == "edgecov":
        if len(args) not in (1, 2):
            raise GuessError('edgecov takes a relation, e.g. edgecov(clubs), or a graph and its edge field, '
                             'e.g. edgecov(other, "weight")')
        if relation is None:
            raise GuessError("edgecov isn't available here")
        attr = str(args[1]) if len(args) == 2 else None
        return Dyadic([f"edgecov.{attr or args[0]}"], np.asarray(relation(args[0], attr), float)[..., None])
    raise GuessError(f"unknown term {name!r}; terms: {TERMS}")


# ---- one network to fit ------------------------------------------------------------

class Problem:
    """A network (adjacency y), which dyads are free to vary, and the model's terms on it."""

    def __init__(self, y, free, terms, directed):
        self.y, self.terms, self.directed = y, terms, directed
        n = len(y)
        base = ~np.eye(n, dtype=bool) if directed else np.triu(np.ones((n, n), bool), 1)
        self.free = base & free
        self.k = sum(len(t.names) for t in terms)

    def change_all(self, A):
        return np.concatenate([t.all(A, self.directed) for t in self.terms], -1)

    def change_one(self, A, i, j):
        return np.concatenate([t.one(A, i, j, self.directed) for t in self.terms])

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
        """(X, y) over the free dyads: change statistics with the dyad's tie taken out."""
        D = self.change_all(self.y)
        ii, jj = np.nonzero(self.free)
        return D[ii, jj], self.y[ii, jj]


def _logistic(X, y, w):
    """Weighted logistic regression by Newton's method: (theta, covariance, loglik, separated)."""
    k = X.shape[1]
    theta = np.zeros(k)
    H = np.eye(k)
    for _ in range(100):
        p = 1 / (1 + np.exp(-np.clip(X @ theta, -50, 50)))
        g = X.T @ (w * (y - p))
        H = X.T @ (X * (w * p * (1 - p))[:, None]) + 1e-9 * np.eye(k)
        step = np.linalg.solve(H, g)
        theta += step
        if np.max(np.abs(step)) < 1e-10:
            break
    p = np.clip(1 / (1 + np.exp(-np.clip(X @ theta, -50, 50))), 1e-300, 1 - 1e-16)
    ll = float(np.sum(w * (y * np.log(p) + (1 - y) * np.log(1 - p))))
    return theta, np.linalg.pinv(H), ll, bool(np.any(np.abs(theta) > 25))


def mple(problems):
    X = np.concatenate([p.mple_rows()[0] for p in problems])
    y = np.concatenate([p.mple_rows()[1] for p in problems])
    rows, counts = np.unique(np.column_stack([X, y]), axis=0, return_counts=True)
    return _logistic(rows[:, :-1], rows[:, -1], counts.astype(float))


# ---- simulation (TNT sampler) --------------------------------------------------------

def simulate(problem, theta, steps, rng, start=None, every=0):
    """Metropolis-Hastings with tie / no-tie proposals over the free dyads, from `start`
    (default: the observed network). Returns (network, statistic changes from start)
    and, with every > 0, the changes after each `every` steps."""
    A = (problem.y if start is None else start).copy()
    directed = problem.directed
    theta = np.where(np.isfinite(theta), theta, 0.0)  # -inf marks statistics no toggle changes
    fi, fj = np.nonzero(problem.free)
    N = len(fi)
    if N == 0:
        return A, np.zeros(problem.k), []
    index = {}
    ties = []                                         # free dyads that are tied: (i, j)
    for d in np.flatnonzero(A[fi, fj]).tolist():
        index[(fi[d], fj[d])] = len(ties)
        ties.append((int(fi[d]), int(fj[d])))
    delta = np.zeros(problem.k)
    out = []
    u = rng.random(steps)
    pick = rng.random(steps)
    dyads = rng.integers(N, size=steps)
    for s in range(steps):
        if s % 20000 == 0:
            check_time()
        e = len(ties)
        if pick[s] < 0.5 and e:
            i, j = ties[int(u[s] * e) % e]
        else:
            d = dyads[s]
            i, j = int(fi[d]), int(fj[d])
        on = A[i, j] == 1
        if on:
            A[i, j] = 0
            if not directed:
                A[j, i] = 0
        ch = problem.change_one(A, i, j)
        if on:                                        # remove: q(forward) uses e ties, the reverse e - 1
            fwd = 0.5 / e + 0.5 / N
            rev = 0.5 / N if e - 1 > 0 else 1 / N
            logr = -theta @ ch + math.log(rev / fwd)
        else:
            fwd = 0.5 / N if e > 0 else 1 / N
            rev = 0.5 / (e + 1) + 0.5 / N
            logr = theta @ ch + math.log(rev / fwd)
        if logr >= 0 or rng.random() < math.exp(logr):
            if on:
                delta -= ch
                k = index.pop((i, j))
                last = ties.pop()
                if k < len(ties):
                    ties[k] = last
                    index[last] = k
            else:
                A[i, j] = 1
                if not directed:
                    A[j, i] = 1
                delta += ch
                index[(i, j)] = len(ties)
                ties.append((i, j))
        elif on:
            A[i, j] = 1
            if not directed:
                A[j, i] = 1
        if every and (s + 1) % every == 0:
            out.append(delta.copy())
    return A, delta, out


def sample_stats(problems, theta, samples, interval, burnin, rng):
    """samples x k statistics (summed over the problems), relative to the observed networks."""
    total = np.zeros((samples, problems[0].k))
    for p in problems:
        A, d0, _ = simulate(p, theta, burnin, rng)
        _, _, rows = simulate(p, theta, samples * interval, rng, start=A, every=interval)
        total += d0 + np.array(rows)
    return total


def mcmc_mle(problems, theta, samples, interval, burnin, rng, maxit=20, live=None):
    """Geyer-Thompson MCMC MLE from theta (the MPLE). The simulated statistics are
    relative to the observed ones, so the observed point is 0. Returns
    (theta, covariance, iterations, converged). The covariance (inverse Fisher
    information) comes from a sample at the final theta; it leaves out MCMC error.
    live: the statistics that can change at all (the others stay 0 and don't move theta)."""
    k = len(theta)
    G = sample_stats(problems, theta, samples, interval, burnin, rng)
    inside = 0
    for it in range(1, maxit + 1):
        check_time()
        sd = G.std(0)
        if np.any(sd[live] == 0 if live is not None else sd == 0):
            raise GuessError("the simulated networks don't vary in some statistic: the model may be "
                             "degenerate (all or nothing); try other terms or decays, or estimate=\"MPLE\"")
        # aim at a point between the sample's mean and the observed network (0) that the
        # sample still surrounds (Hummel, Hunter & Handcock 2012's partial stepping: the
        # approximation can't be trusted beyond the sample), then maximize
        # step.xi - log mean exp(step.G) by Newton
        mean = G.mean(0)
        C0 = np.cov(G.T).reshape(k, k) + 1e-9 * np.eye(k)
        far = math.sqrt(max(float(mean @ np.linalg.solve(C0, mean)), 0.0))
        xi = mean * (1 - min(1.0, 2.0 / far)) if far > 0 else mean
        # converged when the observed network sits well inside the sample twice running
        inside = inside + 1 if far <= 2.0 else 0
        # a target on the edge of the sample (e.g. every simulated network has at least the
        # observed count) has no finite step: Newton runs off, so move the target toward the mean
        for _ in range(20):
            step = np.zeros(k)
            for _ in range(100):
                x = G @ step
                w = np.exp(x - x.max())
                w /= w.sum()
                m = w @ G
                C = (G - m).T @ ((G - m) * w[:, None])
                s = np.linalg.solve(C + 1e-9 * np.eye(k), xi - m)
                step = step + s
                if np.max(np.abs(s)) < 1e-8:
                    break
            else:
                xi = (xi + mean) / 2
                continue
            break
        # keep the step where the sample still speaks for it (effective sample size)
        for _ in range(30):
            x = G @ step
            w = np.exp(x - x.max())
            if w.sum() ** 2 / (w ** 2).sum() >= samples / 4:
                break
            step /= 2
        theta = theta + step
        G = sample_stats(problems, theta, samples, interval, burnin, rng)
        if inside >= 2:
            return theta, np.linalg.pinv(np.cov(G.T).reshape(k, k)), it, True
    return theta, np.linalg.pinv(np.cov(G.T).reshape(k, k)), maxit, False


# ---- goodness of fit ---------------------------------------------------------------

def degrees(A, directed):
    return {"degree": A.sum(1)} if not directed else {"outdegree": A.sum(1), "indegree": A.sum(0)}


def esp(A):
    """Edgewise shared partners of each tie (direction ignored)."""
    U = np.maximum(A, A.T)
    S = U @ U
    return S[np.triu(U, 1) > 0]


def distances(A):
    """Counts of node pairs at each geodesic distance (index 0: unreachable)."""
    n = len(A)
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
    dist_o = distances(y)
    dist_s = [distances(A) for A in sims]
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
                     "p": round(p, 3)})
    return rows


# ---- results and commands ----------------------------------------------------------

def _p(z):
    return math.erfc(abs(z) / math.sqrt(2))


class Fit:
    """An ERGM or STERGM fit: .coef, .se, .table (rows), .method; print it for the summary."""

    def __init__(self, title, names, theta, cov, method, notes, parts, loglik=None):
        self.title, self.names, self.method, self.notes, self.parts = title, names, method, notes, parts
        self.theta = np.asarray(theta, float)
        se = np.sqrt(np.clip(np.diag(cov), 0, None))
        self.coef = dict(zip(names, map(float, self.theta)))
        self.se = dict(zip(names, map(float, se)))
        self.loglik = loglik
        k = len(names)
        self.aic = None if loglik is None else -2 * loglik + 2 * k
        self.table = [{"term": nm, "estimate": round(float(t), 4), "std.error": round(float(e), 4),
                       "z": round(float(t / e), 3) if e > 0 else None,
                       "p": round(_p(t / e), 4) if e > 0 else None}
                      for nm, t, e in zip(names, self.theta, se)]

    def __repr__(self):
        w = max(len(r["term"]) for r in self.table) + 2
        lines = [self.title, f"Estimated by {self.method}.", "",
                 f"{'':{w}}{'estimate':>10}{'std.error':>11}{'z':>9}{'p':>9}"]
        for r in self.table:
            z = "" if r["z"] is None else f"{r['z']:.2f}"
            p = "" if r["p"] is None else ("<0.0001" if r["p"] < 1e-4 else f"{r['p']:.4f}")
            stars = "" if r["p"] is None else "***" if r["p"] < .001 else "**" if r["p"] < .01 else "*" if r["p"] < .05 else ""
            lines.append(f"{r['term']:{w}}{r['estimate']:>10.4f}{r['std.error']:>11.4f}{z:>9}{p:>9} {stars}")
        if self.aic is not None:
            lines += ["", f"log-likelihood {self.loglik:.2f}, AIC {self.aic:.2f}"]
        lines += [""] + self.notes if self.notes else []
        return "\n".join(lines)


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


def _estimate(problems, estimate, samples, interval, burnin, seed):
    """(theta, cov, method, notes, loglik) by MPLE or MCMC MLE. A statistic no tie can
    change (nodematch for a value only one node has) gets -inf, as in statnet."""
    dead = ~np.concatenate([p.mple_rows()[0] for p in problems]).any(0)
    theta, cov, method, notes, ll = _estimate_live(problems, estimate, samples, interval, burnin, seed, ~dead)
    if dead.any():
        theta[dead], cov[dead, :], cov[:, dead] = -np.inf, np.nan, np.nan
        names = [nm for t in problems[0].terms for nm in t.names]
        notes.append(f"{', '.join(n for n, d in zip(names, dead) if d)}: no tie can change this statistic "
                     "(e.g. a value only one node has), so its estimate is -inf.")
    return theta, cov, method, notes, ll


def _estimate_live(problems, estimate, samples, interval, burnin, seed, live):
    names_dep = any(t.dependent for p in problems for t in p.terms)
    est = (estimate or ("MLE" if names_dep else "MPLE")).upper()
    if est not in ("MLE", "MPLE"):
        raise GuessError('estimate should be "MLE" or "MPLE"')
    theta, cov, ll, separated = mple(problems)
    notes = []
    if separated:
        notes.append("Some estimates are very large: those terms (nearly) perfectly predict ties or no ties.")
    if not names_dep:
        return theta, cov, "maximum likelihood (the terms are dyad-independent, so the MPLE is the MLE)", notes, ll
    if est == "MPLE":
        notes.append("MPLE: with dyad-dependent terms its standard errors are too small; "
                     'estimate="MLE" fits by MCMC.')
        return theta, cov, "maximum pseudo-likelihood (MPLE)", notes, None
    if separated:
        raise GuessError("the MPLE doesn't exist (separation), so MCMC can't start from it; drop or change terms")
    rng = np.random.default_rng(seed)
    theta, cov, it, ok = mcmc_mle(problems, theta, samples, interval, burnin, rng, live=live)
    if not ok:
        notes.append(f"MCMC did not converge in {it} iterations: try more samples=, interval= or burnin=, "
                     "or other terms.")
    return theta, cov, f"MCMC maximum likelihood ({it} iterations, {samples} networks each)", notes, None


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
                return session.dyadic_relation(v if hasattr(v, "values") and hasattr(v, "nodes") else x,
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

    def mcmc_defaults(n, samples, interval, burnin):
        dyads = n * (n - 1) // 2
        return (int(samples), int(interval or max(50, min(1000, dyads // 20))),
                int(burnin if burnin is not None else max(2000, min(50000, 5 * dyads))))

    @cmd
    def ergm(formula, estimate=None, samples=500, interval=None, burnin=None, seed=0):
        """Fits an exponential random graph model to the graph: how likely each
        tie is given the rest of the network and the nodes' fields. A positive
        estimate means networks with more of that statistic are more likely
        (homophily for nodematch, closure for gwesp). The network is directed
        if any edge is. Returns the fit (fit.coef, fit.se, fit.table);
        ergmGOF(fit) checks it and simulateERGM(fit) draws a network from it.
        Written from the published methods (Hunter & Handcock 2006 and
        others; see the manual), up to 3000 nodes.

        Arguments:
            formula    the model's terms joined by +, named as in statnet's
                       ergm: edges, mutual, sender, receiver, triangle,
                       ttriple, ctriple, kstar(k), istar(k), ostar(k),
                       gwesp(decay), gwdegree(decay), gwidegree(decay),
                       gwodegree(decay), degree(k), isolates,
                       nodematch(field), nodecov(field), nodeicov(field),
                       nodeocov(field), absdiff(field), nodefactor(field),
                       edgecov(x). nodematch(field, diff=true) gives each
                       value its own homophily term. edgecov(x) is a value
                       for each pair of nodes, given as qapRegression takes
                       a relation (an edge field, another graph's name, a
                       matrix), or edgecov(graph, field) for an edge field
                       of another graph. On directed networks gwesp counts
                       partners k of a tie i->j with i->k->j (statnet's
                       OTP).
                       sender and receiver give each node (but the first) its
                       own out-tie and in-tie effect, so "edges + sender +
                       receiver + mutual" is Holland & Leinhardt's p1 model
                       (directed networks, up to 200 nodes)
            estimate   "MPLE" (pseudo-likelihood, fast; the exact MLE when no
                       term depends on other ties) or "MLE" (by MCMC); default:
                       "MLE" when a term depends on other ties, else "MPLE"
            samples    how many simulated networks each MCMC step uses
            interval   how many tie toggles between simulated networks
                       (default: from the number of node pairs)
            burnin     how many toggles before the first simulated network
                       (default: from the number of node pairs)
            seed       random seed for the MCMC

        Example: ergm("edges + nodematch(dept) + gwesp(0.5)")"""
        g, nodes, A, directed = network()
        terms = parse(formula, g, nodes, directed, relation=relation(nodes))
        prob = Problem(A, np.ones_like(A, bool), terms, directed)
        samples, interval, burnin = mcmc_defaults(len(nodes), samples, interval, burnin)
        theta, cov, method, notes, ll = _estimate([prob], estimate, samples, interval, burnin, seed)
        names = [nm for t in terms for nm in t.names]
        title = (f"ERGM: {formula}\n{len(nodes)} nodes, {int(A.sum() if directed else A.sum() / 2)} ties, "
                 f"{'directed' if directed else 'undirected'}")
        fit = Fit(title, names, theta, cov, method, notes, [("ergm", prob)], ll)
        fit.nodes, fit.directed, fit.mcmc = nodes, directed, (samples, interval, burnin)
        return fit

    @cmd
    def tergm(formation, persistence, states=None, estimate=None, samples=500, interval=None, burnin=None, seed=0):
        """Fits a separable temporal ERGM (Krivitsky & Handcock 2014) to a
        network saved at several moments (saveState): one model for which ties
        form between one moment and the next (Form~ terms, fitted on the dyads
        that were not tied) and one for which ties persist (Persist~ terms, on
        the dyads that were). Each transition counts; node fields are read at
        the start of each. Returns the fit; simulateERGM(fit) draws the next
        step from the current graph.

        Arguments:
            formation    the terms for ties forming, as in ergm's formula
            persistence  the terms for ties persisting, as in ergm's formula
            states       the saved states' names in time order, at least two
                         (default: all, in the order saved)
            estimate     "MPLE" or "MLE", as in ergm
            samples      how many simulated networks each MCMC step uses
            interval     how many tie toggles between simulated networks
                         (default: from the number of node pairs)
            burnin       how many toggles before the first simulated network
                         (default: from the number of node pairs)
            seed         random seed for the MCMC

        Example: tergm("edges + nodematch(dept)", "edges", ["s1", "s2", "s3"])"""
        g = session.graph
        names_ = list(states) if states is not None else list(g.states)
        if len(names_) < 2:
            raise GuessError("tergm needs at least two saved states (saveState(...)) in time order")
        snaps = [g.state_lookup(s) for s in names_]
        directed = any(e._directed for sn in snaps for e in sn.edges)
        form, pers = [], []
        for s0, s1 in zip(snaps, snaps[1:]):
            nodes = sorted(set(s0.nodes) & set(s1.nodes), key=lambda n: n._id)
            if len(nodes) > MAX_NODES:
                raise GuessError(f"ERGMs here handle up to {MAX_NODES} nodes")
            y0 = _adjacency(nodes, [(e._n1, e._n2, e._directed) for e in s0.edges], directed)
            y1 = _adjacency(nodes, [(e._n1, e._n2, e._directed) for e in s1.edges], directed)

            def values(name, numeric, s0=s0, nodes=nodes):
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
            form.append(Problem(np.maximum(y0, y1), y0 == 0, parse(formation, g, nodes, directed, values, relation(nodes)), directed))
            pers.append(Problem(np.minimum(y0, y1), y0 == 1, parse(persistence, g, nodes, directed, values, relation(nodes)), directed))
        n = max(len(p.y) for p in form)
        samples, interval, burnin = mcmc_defaults(n, samples, interval, burnin)
        t_f, c_f, m_f, notes_f, ll_f = _estimate(form, estimate, samples, interval, burnin, seed)
        t_p, c_p, m_p, notes_p, ll_p = _estimate(pers, estimate, samples, interval, burnin, seed + 1)
        names = [f"Form~{nm}" for t in form[0].terms for nm in t.names] + \
                [f"Persist~{nm}" for t in pers[0].terms for nm in t.names]
        k_f = len(t_f)
        cov = np.zeros((len(names), len(names)))
        cov[:k_f, :k_f], cov[k_f:, k_f:] = c_f, c_p
        method = m_f if m_f == m_p else f"formation: {m_f}; persistence: {m_p}"
        title = (f"STERGM: formation {formation}; persistence {persistence}\n"
                 f"{len(snaps) - 1} transitions between states {', '.join(map(repr, names_))}")
        ll = None if ll_f is None or ll_p is None else ll_f + ll_p
        notes = list(dict.fromkeys(notes_f + notes_p))
        fit = Fit(title, names, np.concatenate([t_f, t_p]), cov, method, notes, [("form", form), ("persist", pers)], ll)
        fit.directed, fit.mcmc, fit.formulas, fit.k_f = directed, (samples, interval, burnin), (formation, persistence), k_f
        return fit

    def _check_fit(fit):
        if not isinstance(fit, Fit):
            raise GuessError("give the result of ergm(...) or tergm(...)")

    @cmd
    def ergmGOF(fit, samples=50, seed=0):
        """Checks an ERGM fit (Hunter, Goodreau & Handcock 2008): it simulates
        networks from the fitted model and compares them with the observed one
        on the degree distribution, edgewise shared partners (ESP) and geodesic
        distances, statistics the model wasn't fitted to. Each row gives the
        observed count, the simulated mean and middle 95%, and a p-value: small
        p (and observed outside the range) marks where the model misses.
        Returns the table.

        Arguments:
            fit      the result of ergm(...) (not tergm)
            samples  how many networks to simulate
            seed     random seed for the simulation

        Example: ergmGOF(fit)"""
        _check_fit(fit)
        if fit.parts[0][0] != "ergm":
            raise GuessError("ergmGOF checks ergm(...) fits")
        prob = fit.parts[0][1]
        _, interval, burnin = fit.mcmc
        rng = np.random.default_rng(seed)
        A, _, _ = simulate(prob, fit.theta, burnin, rng)
        sims = []
        for _ in range(int(samples)):
            A, _, _ = simulate(prob, fit.theta, interval, rng, start=A)
            sims.append(A.copy())
        rows = gof_rows(prob.y, sims, fit.directed)
        # the observed counts point at what they count: nodes of that degree, ties with that many partners
        y, nodes = prob.y, fit.nodes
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
        from .outformats import Formatted, to_format
        return Formatted(rows, to_format(session, "table"))

    @cmd
    def simulateERGM(fit, seed=0):
        """Replaces the graph's edges with a network drawn from the fitted
        model, keeping the nodes and their positions, so you can see what the
        model thinks networks like this look like; undo() brings the real
        edges back. For a tergm(...) fit it draws the next step from the
        current graph: ties form and persist by the fitted models.

        Arguments:
            fit   the result of ergm(...) or tergm(...)
            seed  random seed for the simulation

        Example: simulateERGM(fit)"""
        _check_fit(fit)
        g = session.graph
        rng = np.random.default_rng(seed)
        _, interval, burnin = fit.mcmc
        if fit.parts[0][0] == "ergm":
            prob = fit.parts[0][1]
            if [n for n in fit.nodes] != g._nodes_list():
                raise GuessError("the graph's nodes have changed since the fit; fit again")
            A, _, _ = simulate(prob, fit.theta, burnin, rng)
            nodes, directed = fit.nodes, fit.directed
        else:
            g_, nodes, y0, directed = network(fit.directed)
            f_terms = parse(fit.formulas[0], g, nodes, directed, relation=relation(nodes))
            p_terms = parse(fit.formulas[1], g, nodes, directed, relation=relation(nodes))
            yp, _, _ = simulate(Problem(y0, y0 == 0, f_terms, directed), fit.theta[:fit.k_f], burnin, rng)
            ym, _, _ = simulate(Problem(y0, y0 == 1, p_terms, directed), fit.theta[fit.k_f:], burnin, rng)
            A = np.maximum(ym, yp * (1 - y0))           # ties that persisted, and new ones
        keep = []
        for e in g._edges_list():
            i, j = nodes.index(e._n1), nodes.index(e._n2)
            keep.append(e) if A[i, j] else None
        g.remove([e for e in g._edges_list() if e not in set(keep)])
        have = {(min(nodes.index(e._n1), nodes.index(e._n2)), max(nodes.index(e._n1), nodes.index(e._n2)))
                if not directed else (nodes.index(e._n1), nodes.index(e._n2)) for e in keep}
        ii, jj = np.nonzero(A if directed else np.triu(A, 1))
        added = 0
        for i, j in zip(ii.tolist(), jj.tolist()):
            if (i, j) not in have:
                g.addEdge(nodes[i], nodes[j], directed)
                added += 1
        print(f"simulated network: {len(keep) + added} ties ({len(keep)} kept, {added} new); undo() goes back")
