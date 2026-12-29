"""Bootstrapped TERGMs (statnet's btergm): one ERGM pseudolikelihood pooled over a panel of
networks, with confidence intervals from resampling the time steps (Desmarais & Cranmer 2012;
Leifeld, Cranmer & Desmarais 2018). btergm's temporal terms are dyadic covariates built from
earlier waves. Written from the papers and btergm's manual, not its GPL code."""
import math

import numpy as np

from .ergm import Dyadic, Fit, Problem, _adjacency, _logistic, coef_names, gof_row, gof_rows, parse, simulate
from .formula import Formula, as_formula, takes_formula
from .model import GuessError, progress_range
from .statrows import HINT, Row

BTERGM_DOCS = {
    "memory": 'memory(type="stability", lag=1): btergm only: the tie lag waves before, as a dyadic covariate: '
              '"autoregression" (1 if tied then), "stability" (1 if tied, -1 if not: both ties and non-ties last), '
              '"innovation" (1 if not tied then: new ties) or "loss" (-1 if tied then: lost ties)',
    "delrecip": "delrecip(mutuality=false, lag=1): btergm only: delayed reciprocity, i -> j answering j -> i lag "
                "waves before; mutuality=true also rewards a non-tie answering a non-tie (+1/-1)",
    "timecov": 'timecov(x, minimum=1, maximum=, transform="t"): btergm only: a time trend, transform(t) for wave t '
               "(counted from 1 over states=, 0 outside minimum..maximum); with a relation x, its interaction "
               "with time (x times transform(t))",
}
BTERGM_KEYWORDS = {"memory": ("type", "lag"), "delrecip": ("mutuality", "lag"),
                   "timecov": ("x", "minimum", "maximum", "transform")}
MEMORY = {"autoregression": lambda Y: Y, "stability": lambda Y: 2 * Y - 1,
          "innovation": lambda Y: 1 - Y, "loss": lambda Y: -Y}


def _opts(t, names):
    o = dict(zip(names, t.args), **t.kw)
    if len(t.args) > len(names):
        raise GuessError(f"{t.name} takes {', '.join(names)}")
    return o


def _lag(t):
    if t.name not in ("memory", "delrecip"):
        return 0
    lag = _opts(t, BTERGM_KEYWORDS[t.name]).get("lag", 1)
    if not isinstance(lag, int) or isinstance(lag, bool) or lag < 1:
        raise GuessError(f"{t.name}: lag is a whole number, 1 or more")
    return lag


def _transform(spec):
    if callable(spec):
        return spec
    code = str(spec).replace("^", "**")
    env = {k: getattr(math, k) for k in ("sqrt", "log", "exp")}
    return lambda t: float(eval(code, {"__builtins__": {}}, dict(env, t=t)))   # noqa: S307 (the user's own formula)


def temporal_term(t, k, ys, relation, T):
    """t's dyadic covariate at wave k (0-based) of T, from the waves ys ({wave: adjacency} in the step's node order)."""
    o = _opts(t, BTERGM_KEYWORDS[t.name])
    if t.name == "memory":
        kind = str(o.get("type", "stability"))
        if kind not in MEMORY:
            raise GuessError(f'memory: type is one of {", ".join(MEMORY)}')
        lag = _lag(t)
        return Dyadic([f"memory.{kind}" + (f".lag{lag}" if lag > 1 else "")], MEMORY[kind](ys[k - lag])[..., None])
    if t.name == "delrecip":
        lag, mut = _lag(t), bool(o.get("mutuality", False))
        Y = ys[k - lag].T
        return Dyadic(["delrecip" + (".mutuality" if mut else "") + (f".lag{lag}" if lag > 1 else "")],
                      (2 * Y - 1 if mut else Y)[..., None])
    lo, hi = o.get("minimum", 1), o.get("maximum", T)
    spec = o.get("transform", "t")
    v = _transform(spec)(k + 1) if lo <= k + 1 <= hi else 0.0
    x = o.get("x")
    X = np.ones_like(ys[k]) if x is None else np.asarray(relation(x, None), float)
    name = "timecov" + (f".{x}" if x is not None else "") + (f"({spec})" if spec != "t" else "")
    return Dyadic([name], (v * X)[..., None])


def _compress(X, y, w):
    """The distinct (row, tie) pairs and their total weights: the bootstrap refits pool these."""
    rows, inv = np.unique(np.column_stack([X, y]), axis=0, return_inverse=True)
    return rows[:, :-1], rows[:, -1], np.bincount(inv.ravel(), weights=w, minlength=len(rows))


def pooled(designs, idx):
    """The MPLE over the steps idx; a coefficient whose column depends on earlier ones is NaN
    (as R's glm leaves aliased coefficients NA: a resample of one wave makes timecov collinear)."""
    X, y, w = (np.concatenate([designs[i][c] for i in idx]) for c in range(3))
    keep = []
    for c in range(X.shape[1]):
        if np.linalg.matrix_rank(X[:, keep + [c]]) == len(keep) + 1:
            keep.append(c)
    theta = np.full(X.shape[1], np.nan)
    theta[keep] = _logistic(X[:, keep], y, w)[0]
    return theta


class BootFit(Fit):
    """A btergm fit: coef the pooled MPLE, se the bootstraps' sd, draws (R x coefficients) the
    bootstrap estimates and table the estimate with its percentile interval."""

    def __init__(self, title, names, theta, draws, parts, steps, level=0.95):
        cov = np.diag(np.nanvar(draws, 0, ddof=1)) if len(draws) > 1 else np.zeros((len(names),) * 2)
        super().__init__(title, names, theta, cov, "MPLE pooled over the time steps, bootstrapped", [], parts)
        self.draws, self.steps, self.eta = draws, steps, self.theta
        a = (1 - level) / 2
        q = np.nanquantile(draws, [a, 1 - a], axis=0) if len(draws) else np.full((2, len(names)), np.nan)
        self.cols = [f"{100 * a:g}%", f"{100 * (1 - a):g}%"]
        self.table = [Row(effect=nm, estimate=round(float(t), 4), se=self.table[c]["se"],
                          lower=round(float(q[0, c]), 4), upper=round(float(q[1, c]), 4))
                      for c, (nm, t) in enumerate(zip(names, self.theta))]

    def __repr__(self):
        w = max(len(r["term"]) for r in self.table) + 2
        lines = [self.title, f"Estimated by {self.method}: {len(self.draws)} replications, percentile intervals.",
                 "", f"{'':{w}}{'estimate':>10}" + "".join(f"{c:>10}" for c in self.cols)]
        lines += [f"{r['term']:{w}}" + "".join(f"{r[c]:>10.4f}" for c in ["estimate", "lower", "upper"]) for r in self.table]
        return "\n".join(lines + ([""] + self.notes if self.notes else []) + ["", HINT])


def gof(fit, samples, seed, mcmc_defaults):
    """btergm's gof: each time step simulated from the pooled coefficients and compared with that
    wave, on the model's statistics, degrees, shared partners and distances ("<state>.degree 2")."""
    rng = np.random.default_rng(seed)
    rows = []
    for st, prob in zip(fit.steps, fit.parts[0][1]):
        _, interval, burnin = mcmc_defaults(len(prob.y), 0, None, None)
        A, moved, _ = simulate(prob, fit.eta, burnin, rng)
        sims, stats = [], []
        for _ in range(int(samples)):
            A, d, _ = simulate(prob, fit.eta, interval, rng, start=A)
            moved = moved + d
            sims.append(A.copy())
            stats.append(moved.copy())
        obs = prob.stats()
        S = obs + np.array(stats)
        names = [nm for t in prob.terms for nm in t.names]
        rows += [r for c, nm in enumerate(names) for r in gof_row(f"{st}.model {nm}", obs[c], S[:, c])]
        rows += [dict(r, statistic=f"{st}.{r['statistic']}") for r in gof_rows(prob.y, sims, prob.directed)]
    return rows


def install(session):
    @takes_formula(formula="btergm")
    def btergm(formula, states=None, R=500, seed=0):
        """Fits a temporal ERGM to a panel of networks by bootstrapped
        pseudolikelihood, as statnet's btergm (Desmarais & Cranmer 2012;
        Leifeld, Cranmer & Desmarais 2018). Each wave is a saved state of
        the graph; the model's terms are counted on each wave (node fields
        as saved there) and one logistic pseudolikelihood is fitted over
        all of them. The confidence intervals come from refitting on
        time steps drawn with replacement, R times (percentile intervals),
        which, unlike the MPLE's own standard errors, allow for the
        dependence between ties. Besides ergm's terms the formula takes
        btergm's temporal ones: memory(type=...) (ties carried over from
        the wave before), delrecip (reciprocity a wave later) and
        timecov(...) (time trends); a lagged term drops the first waves
        as outcomes. Prints the estimates and intervals; fit.draws holds
        the bootstrap estimates. ergmGOF(fit) simulates each wave from
        the pooled coefficients and compares it with the observed one.

        Arguments:
            formula  the model: ergm terms (dyad-dependent ones too, with
                     fixed decays: gwesp(0.5)) and memory(type="stability",
                     lag=1) ("autoregression", "stability", "innovation"
                     or "loss"), delrecip(mutuality=false, lag=1),
                     timecov(x, minimum=1, maximum=, transform="t") (an
                     expression in t, e.g. "t^2" or "sqrt(t)"; with a
                     relation x, its interaction with time)
            states   the saved states' names in time order, at least two
                     (default: all, in the order saved)
            R        bootstrap replications
            seed     random seed for the bootstrap

        Example: fit = btergm(edges + mutual + memory(type="stability") + delrecip, states=["w1", "w2", "w3"])"""
        h = session.ergm_helpers
        g = session.graph
        names_ = list(states) if states is not None else list(g.states)
        if len(names_) < 2:
            raise GuessError("btergm needs at least two saved states (saveState(...)) in time order")
        snaps = [g.state_lookup(s) for s in names_]
        model = as_formula(formula)
        lag = max([_lag(t) for t in model.terms] + [0])
        if lag >= len(snaps):
            raise GuessError(f"btergm: a lag of {lag} needs more than {lag} states")
        directed = any(e._directed for sn in snaps for e in sn.shown_edges())
        probs, designs, terms0 = [], [], None
        for k in range(lag, len(snaps)):
            # nodes matched by name: states saved from graphs loaded one by one hold different node objects
            keep = set.intersection(*({n._name for n in sn.shown_nodes()} for sn in snaps[k - lag:k + 1]))
            nodes = sorted((n for n in snaps[k].shown_nodes() if n._name in keep), key=lambda n: n._id)
            by = {n._name: n for n in nodes}
            ys = {j: _adjacency(nodes, [(by.get(e._n1._name), by.get(e._n2._name), e._directed)
                                        for e in snaps[j].shown_edges()], directed)
                  for j in range(k - lag, k + 1)}
            rel, values = h["relation"](nodes), h["state_values"](g, snaps[k], nodes)
            terms = []
            for t in model.terms:
                if t.name in BTERGM_DOCS:
                    terms.append(temporal_term(t, k, ys, rel, len(snaps)))
                else:
                    terms += parse(Formula([t]), g, nodes, directed, values, rel)
            if any(t.offset for t in terms) or sum(len(t.names) for t in terms) != len(coef_names(terms)):
                # shortcut: no offsets or curved terms (btergm's MPLE takes neither); add when a model needs them
                raise GuessError("btergm takes no offset() or curved terms (fix the decay: gwesp(0.5))")
            terms0 = terms0 or terms
            prob = Problem(ys[k], np.ones_like(ys[k], bool), terms, directed)
            probs.append(prob)
            designs.append(_compress(*prob.mple_design()))
        T = len(designs)
        theta = pooled(designs, range(T))
        rng = np.random.default_rng(seed)
        if np.isnan(theta).any():
            raise GuessError("btergm: " + ", ".join(nm for nm, v in zip(coef_names(terms0), theta) if np.isnan(v))
                             + " can't be told apart from the terms before it (collinear); drop it")
        draws = np.array([pooled(designs, rng.integers(0, T, T))
                          for _ in progress_range(int(R), "bootstrap samples")]).reshape(-1, len(theta))
        steps = names_[lag:]
        title = f"TERGM (btergm): {model}\n{T} time steps: states {', '.join(map(repr, steps))}"
        fit = BootFit(title, coef_names(terms0), theta, draws, [("btergm", probs)], steps)
        fit.directed, fit.model = directed, model
        fit.statnames = list(fit.names)
        dropped = int(np.isnan(draws).any(1).sum())
        if dropped:
            fit.notes.append(f"{dropped} replications ({100 * dropped / len(draws):.1f}%) had collinear terms; "
                             "their coefficients that couldn't be estimated are left out of the intervals")
        if T < 5:
            fit.notes.append(f"only {T} time steps to resample: the intervals are rough")
        return fit

    session.register_command("btergm", btergm)
