"""Bayesian ERGMs (statnet's Bergm): the posterior of an ERGM's coefficients under a
normal prior, sampled by Caimo & Friel's (2011) approximate exchange algorithm
(Murray, Ghahramani & MacKay 2006) with a population of chains moved by adaptive
direction sampling. Written from the papers and Bergm's documentation, not its GPL
code."""
import math

import numpy as np

from .ergm import Fit, _autocorr, _density, simulate
from .formula import takes_formula
from .model import GuessError, progress_range
from .statrows import HINT, Row

QUANTILES = (0.025, 0.25, 0.5, 0.75, 0.975)


def exchange(prob, start, mean, sd, iterations, burnin, aux, gamma, rng, target=0.25):
    """Draws (iterations x chains x p), each chain's acceptance rate and the tuned gamma.
    Each chain proposes theta + gamma (theta_a - theta_b) + N(0, 0.05^2) from two other
    chains (ter Braak's differential evolution: symmetric), draws an auxiliary network
    at the proposal by `aux` toggles from the observed one, and accepts with the
    exchange ratio, in which the intractable normalising constants cancel. gamma is
    tuned toward `target` acceptance during burn-in only."""
    H, p = start.shape
    th = start.copy()

    def logprior(t):
        return -0.5 * float((((t - mean) / sd) ** 2).sum())
    out = np.empty((iterations, H, p))
    acc = np.zeros(H)
    others = [[c for c in range(H) if c != h] for h in range(H)]
    for it in progress_range(burnin + iterations, "iterations"):
        moved = 0
        for h in range(H):
            a, b = rng.choice(others[h], 2, replace=False)
            prop = th[h] + gamma * (th[a] - th[b]) + rng.normal(0, 0.05, p)
            delta = simulate(prob, prop, aux, rng)[1]          # s(y') - s(y)
            if math.log(rng.random()) < float((th[h] - prop) @ delta) + logprior(prop) - logprior(th[h]):
                th[h] = prop
                moved += 1
                acc[h] += it >= burnin
        if it < burnin:
            gamma *= math.exp((moved / H - target) / math.sqrt(it + 1))
        else:
            out[it - burnin] = th
    return out, acc / max(iterations, 1), gamma


def summary_rows(names, draws):
    """Bergm's summary: posterior mean, sd, naive and time-series standard errors, quantiles.
    draws: iterations x chains x p; the time-series error counts each chain's autocorrelation."""
    T, H, p = draws.shape
    flat = draws.reshape(-1, p)
    rows = []
    for c, nm in enumerate(names):
        x = flat[:, c]
        ess = sum(_autocorr(draws[:, h, c])[1] for h in range(H))
        q = np.quantile(x, QUANTILES)
        qs = {f"{100 * a:g}%": round(float(v), 4) for a, v in zip(QUANTILES, q)}
        rows.append(Row(effect=nm, estimate=round(float(x.mean()), 4), se=round(float(x.std(ddof=1)), 4),
                        lower=qs.pop("2.5%"), upper=qs.pop("97.5%"),
                        **{"naive.se": round(float(x.std(ddof=1) / math.sqrt(len(x))), 4),
                           "ts.se": round(float(x.std(ddof=1) / math.sqrt(ess)), 4), "ess": round(ess, 1)}, **qs))
    return rows


class BayesFit(Fit):
    """An ERGM fit by bergm: coef and se are the posterior means and sds; draws holds the
    posterior sample (iterations x chains x coefficients) and table Bergm's summary."""

    def __init__(self, base, draws, acceptance, prior, gamma):
        flat = draws.reshape(-1, draws.shape[2])
        cov = np.atleast_2d(np.cov(flat.T))
        super().__init__(base.title.replace("ERGM:", "Bayesian ERGM:", 1), base.names, flat.mean(0), cov,
                         "the exchange algorithm (Caimo & Friel 2011)", [], base.parts)
        for k in ("nodes", "directed", "mcmc", "statnames", "model", "multi"):
            setattr(self, k, getattr(base, k, None))
        self.eta = self.theta                       # no curved terms: the statistics' weights are theta
        self.samples = self.observed = None
        self.draws, self.acceptance, self.prior, self.gamma = draws, acceptance, prior, gamma
        self.table = summary_rows(self.names, draws)

    def __repr__(self):
        T, H, _ = self.draws.shape
        w = max(len(r["term"]) for r in self.table) + 2
        cols = ["mean", "sd", "naive.se", "ts.se", "2.5%", "50%", "97.5%"]
        lines = [self.title, f"Posterior from {T} iterations of {H} chains ({T * H} draws) by {self.method}.",
                 f"Prior: normal, means {self._fmt(self.prior[0])}, sds {self._fmt(self.prior[1])}.", "",
                 f"{'':{w}}" + "".join(f"{c:>10}" for c in cols)]
        lines += [f"{r['term']:{w}}" + "".join(f"{r[c]:>10.4f}" for c in cols) for r in self.table]
        lines += ["", f"acceptance rate {self.acceptance.mean():.2f} (chains {', '.join(f'{a:.2f}' for a in self.acceptance)})"]
        return "\n".join(lines + ["", HINT])

    def diagnostics(self, session, chart=True, top=8):
        """Bergm's plot: each coefficient's trace (every chain) and posterior density, and a
        table of the time-series diagnostics."""
        from .outformats import Formatted, to_format
        H = self.draws.shape[1]
        rows = [{"statistic": r["term"], "mean": r["mean"], "sd": r["sd"], "ess": r["ess"],
                 "acceptance": round(float(self.acceptance.mean()), 3)} for r in self.table]
        for c, nm in enumerate(self.names[:top] if chart else []):
            plot = session.ns["plotLine"]
            plot({f"chain {h + 1}": list(enumerate(self.draws[:, h, c].tolist())) for h in range(H)},
                 title=f"Posterior trace: {nm}", xlabel="iteration", ylabel=nm)
            plot({"posterior": _density(self.draws[:, :, c].ravel())},
                 title=f"Posterior density: {nm}", xlabel=nm, ylabel="density")
        return Formatted(rows, to_format(session, "table"))

    @staticmethod
    def _fmt(v):
        return ", ".join(f"{x:g}" for x in v)


def _per_coef(v, names, what, default):
    """One value per coefficient from a number, a list or {name: value}."""
    if v is None:
        return np.full(len(names), float(default))
    if isinstance(v, dict):
        bad = set(v) - set(names)
        if bad:
            raise GuessError(f"bergm: {what} names no coefficient {sorted(bad)[0]!r} (they are {', '.join(names)})")
        return np.array([float(v.get(nm, default)) for nm in names])
    if isinstance(v, (int, float)):
        return np.full(len(names), float(v))
    v = [float(x) for x in v]
    if len(v) != len(names):
        raise GuessError(f"bergm: {what} needs {len(names)} values, one per coefficient ({', '.join(names)})")
    return np.array(v)


def install(session):
    @takes_formula(formula="terms", constraints="constraints")
    def bergm(formula, priorMean=0, priorSD=10, chains=None, iterations=1000, burnin=100, aux=1000, gamma=0.5,
              seed=0, constraints=None, bipartite=None, chart=False):
        """Fits a Bayesian ERGM, as statnet's Bergm: instead of one estimate
        per term it samples the posterior distribution of the coefficients
        given the network and a normal prior, by Caimo & Friel's (2011)
        exchange algorithm. Several chains move together (adaptive direction
        sampling); each step simulates a network at the proposed
        coefficients, so no likelihood is ever computed. The result prints
        Bergm's summary: posterior mean, sd, the naive and time-series
        (autocorrelation-aware) standard errors of the mean, and quantiles.
        fit.coef and fit.se are the posterior means and sds, fit.draws the
        sample; ergmGOF(fit) is Bergm's bgof (each simulated network from
        its own posterior draw) and ergmDiagnostics(fit) draws the traces.

        Arguments:
            formula      the model's terms, as in ergm (no offset() or
                         curved terms: gwesp(0.5) with its decay fixed
                         works)
            priorMean    the prior means: a number for every coefficient,
                         a list, or {"edges": -2} (default 0)
            priorSD      the prior standard deviations, likewise (default
                         10, Bergm's prior.sigma of 100)
            chains       how many chains (default twice the coefficients,
                         at least 4)
            iterations   draws kept from each chain
            burnin       iterations dropped from each chain first, while
                         the move size gamma is tuned toward 25% acceptance
            aux          tie toggles per auxiliary network: raise it for
                         larger networks
            gamma        the starting move size
            seed         random seed
            constraints  as in ergm
            bipartite    as in ergm
            chart        true draws each coefficient's trace and density

        Example: fit = bergm(edges + kstar(2), iterations=2000)"""
        base = session.ns["ergm"](formula, estimate="MPLE", seed=seed, constraints=constraints, bipartite=bipartite,
                                  loglik=False)
        prob = base.parts[0][1]
        if prob.k != len(base.names) or base.fixed.any():
            # shortcut: canonical models only; curved terms need log-scale decay moves (Bergm 6 has them)
            raise GuessError("bergm takes no offset() or curved terms (fix the decay: gwesp(0.5))")
        if not np.isfinite(base.theta).all():
            raise GuessError("bergm: a term's statistic can't change in this network (its MPLE is infinite); "
                             "drop it")
        p = len(base.names)
        mean = _per_coef(priorMean, base.names, "priorMean", 0)
        sd = _per_coef(priorSD, base.names, "priorSD", 10)
        if (sd <= 0).any():
            raise GuessError("bergm: priorSD must be positive")
        H = int(chains) if chains is not None else max(4, 2 * p)
        if H < 3:
            raise GuessError("bergm needs at least 3 chains (each moves along the difference of two others)")
        rng = np.random.default_rng(seed)
        start = base.theta + rng.normal(0, 0.1, (H, p))
        draws, acc, g = exchange(prob, start, mean, sd, int(iterations), int(burnin), int(aux), float(gamma), rng)
        fit = BayesFit(base, draws, acc, (mean, sd), g)
        if chart:
            fit.diagnostics(session)
        return fit

    session.register_command("bergm", bergm)
