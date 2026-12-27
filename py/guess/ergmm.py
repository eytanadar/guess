"""Bayesian latent space models (statnet's latentnet ergmm): ties depend on dyad-independent
ERGM terms, distances between latent positions, optionally clustered (Handcock, Raftery &
Tantrum 2007), and random sender, receiver or sociality effects (Krivitsky et al. 2009):

    eta_ij = beta . x_ij - |z_i - z_j| + s_i + r_j        (or c_i + c_j for sociality)

with Bernoulli (logit), binomial (logit), Poisson (log) or normal (identity) ties. The
posterior is sampled by Metropolis-within-Gibbs; positions are Procrustes-aligned and
cluster labels matched by Stephens' (2000) relabelling. The default priors are latentnet's
documented ones. The minimum Kullback-Leibler (MKL) estimates fit the posterior mean tie
values; ergmGOF simulates networks from posterior draws, as gof.ergmm. Dyad-dependent
terms enter, as in latentnet, through their change statistics in the observed network
(in effect a pseudo-likelihood).
Written from the papers and latentnet's documentation, not its GPL code."""
import itertools
import math

import numpy as np

from .formula import Formula, as_formula, takes_formula
from .model import DOUBLE, EDGE, INT, GuessError, as_field, progress
from .statrows import HINT, Row

LATENT_DOCS = {
    "euclidean": "euclidean(d, G=0): ergmm only: latent positions in d dimensions, the tie's log-odds falling "
                 "with their distance; G > 0 clusters them into G spherical Gaussian groups",
    "rsender": "rsender: ergmm only: each node's random sender effect (directed networks)",
    "rreceiver": "rreceiver: ergmm only: each node's random receiver effect (directed networks)",
    "rsociality": "rsociality: ergmm only: each node's random sociality effect (on its sent and received ties)",
}
LATENT_KEYWORDS = {"euclidean": ("d", "G")}
RE_KINDS = ("sender", "receiver", "sociality")
TARGET = 0.234


def _sinvchisq(rng, df, scale, m=0, ss=0.0):
    """A draw of a variance from its scaled inverse chi-squared posterior: prior (df, scale),
    m more degrees of freedom and sum of squares ss from the data."""
    return (df * scale + ss) / rng.chisquare(df + m)


def _ll(eta, Y, family, trials):
    """Each dyad's log-likelihood; trials is the binomial's trials or the normal's variance."""
    if family == "Bernoulli":
        return Y * eta - np.logaddexp(0, eta)
    if family == "binomial":
        return Y * eta - trials * np.logaddexp(0, eta)
    if family == "normal":
        return -0.5 * (Y - eta) ** 2 / trials - 0.5 * math.log(2 * math.pi * trials)
    return Y * eta - np.exp(eta)


def _mean(eta, family, trials):
    """The expected tie value given the linear predictor."""
    if family == "normal":
        return eta
    if family == "Poisson":
        return np.exp(eta)
    return (trials if family == "binomial" else 1) / (1 + np.exp(-eta))


def _eta(X, b, Z, Rd, directed):
    """eta_ij = b . x_ij - |z_i - z_j| + random effects (zero diagonal; undirected symmetric)."""
    n = len(Z)
    E = np.tensordot(X, b, ([0], [0])) if len(b) else np.zeros((n, n))
    E = E - np.sqrt(((Z[:, None] - Z[None]) ** 2).sum(-1))
    if "sender" in Rd:
        E = E + Rd["sender"][:, None]
    if "receiver" in Rd:
        E = E + Rd["receiver"][None, :]
    if "sociality" in Rd:
        E = E + Rd["sociality"][:, None] + Rd["sociality"][None, :]
    return E * ~np.eye(n, dtype=bool) if directed else np.triu(E, 1) + np.triu(E, 1).T


def procrustes(Z, ref):
    """Rotation/reflection R with (Z - mean) R closest to ref (centred)."""
    U, _s, Vt = np.linalg.svd((Z - Z.mean(0)).T @ ref)
    return U @ Vt


def relabel(P, iters=50):
    """Stephens' (2000) relabelling: a permutation per draw (P: draws x n x G membership
    probabilities) bringing every draw closest, in Kullback-Leibler terms, to their mean."""
    T, n, G = P.shape
    perms = np.array(list(itertools.permutations(range(G))))
    logP = np.log(np.maximum(P, 1e-300))
    pick = np.zeros(T, int)
    for _ in range(iters):
        Q = P[np.arange(T)[:, None], :, perms[pick]].transpose(0, 2, 1).mean(0) if G > 1 else P.mean(0)
        # score[t, k] = sum_i sum_g Q[i, g] log P_t[i, perm_k(g)]
        score = np.einsum("ig,tkig->tk", Q, logP[:, :, perms].transpose(0, 2, 1, 3))
        new = score.argmax(1)
        if (new == pick).all():
            break
        pick = new
    return perms[pick]


def sample(Y, X, names, d, G, re, directed, family, trials, prior, samples, burnin, interval, rng, Z0):
    """The posterior sample: a dict of arrays (draws first) and acceptance rates."""
    n, p = len(Y), len(names)
    M = ~np.eye(n, dtype=bool) if directed else np.triu(np.ones((n, n), bool), 1)
    off = ~np.eye(n, dtype=bool)
    beta = np.zeros(p)
    Z = Z0.copy() if d else np.zeros((n, 0))
    R = {k: np.zeros(n) for k in re}
    Rv = {k: prior[k + ".var"] for k in re}
    Gc = max(G, 1)
    K = np.zeros(n, int)
    mu, var, pK = np.zeros((Gc, d)), np.full(Gc, prior.get("Z.var", 1.0)), np.full(Gc, 1.0 / Gc)
    if d and G > 1:
        from .latentspace import gmm
        K = gmm(Z, G, rng)
        for g in range(G):
            mu[g] = Z[K == g].mean(0) if (K == g).any() else 0
        pK = np.bincount(K, minlength=G) / n

    def dist(A):
        return np.sqrt(((A[:, None] - A[None]) ** 2).sum(-1)) if d else np.zeros((n, n))

    def full_eta(b, Zz, Rd):
        return _eta(X, b, Zz, Rd, directed)

    def z_prior(Zz):
        if not d:
            return 0.0
        return float(-0.5 * (((Zz - mu[K]) ** 2).sum(1) / var[K]).sum())

    def b_prior(b):
        return float(-0.5 * (((b - prior["beta.mean"]) ** 2) / prior["beta.var"]).sum())

    def re_prior(Rd):
        return float(sum(-0.5 * (Rd[k] ** 2).sum() / Rv[k] for k in Rd))

    # an intercept near the right level first, so the positions' scale isn't fitted to a wrong one
    one = [k for k in range(p) if np.all(X[k][M] == 1)]
    if one:
        ybar = Y[M].mean() / (trials if family == "binomial" else 1)
        lvl = (ybar if family == "normal" else math.log(max(ybar, 1e-3)) if family == "Poisson"
               else math.log(max(ybar, 1e-3) / max(1 - ybar, 1e-3)))
        beta[one[0]] = lvl + dist(Z)[M].mean()
    from .ergm import ENGINE, ENGINES_RUN, _python_sampler
    why = 'engine="python"' if ENGINE[0] == "python" else None
    if why is None:
        from . import ergmkernel
        if ergmkernel.latent_backend() is not None:
            ENGINES_RUN.add("kernel")
            return _sample_kernel(Y, X, d, G, re, directed, family, trials, prior, samples, burnin, interval, rng,
                                  beta, Z, R, Rv, K, mu, var, pK)
        why = "no compiled kernel here (no C compiler, or the page hasn't loaded it yet)"
    _python_sampler(why)
    E = full_eta(beta, Z, R)
    LL = _ll(E, Y, family, trials)
    zd, red = 0.6 if d else 0.0, 0.6        # latentnet's starting Z.delta and RE.delta
    gdim = p + (1 if d else 0) + len(re)
    C, cs = np.eye(gdim) * 0.01, 1.0
    pilots = 4
    plen = max(1, burnin // pilots)
    hist, acc_node, acc_grp, tries_node, tries_grp = [], 0, 0, 0, 0
    total = burnin + samples * interval
    out = {k: [] for k in ("beta", "Z", "K", "mu", "var", "pK", "lpY", "dispersion")}
    out.update({k: [] for k in re}, **{k + ".var": [] for k in re})
    for it in range(total):
        if it % 200 == 0:
            from .model import check_time
            check_time()
            progress(it, total, "MCMC iterations")
        # each node's position and random effects, one Metropolis step
        for i in rng.permutation(n):
            zi = Z[i] + rng.normal(0, zd, d) if d else Z[i]
            ri = {k: R[k][i] + rng.normal(0, red) for k in re}
            dn = np.sqrt(((Z - zi) ** 2).sum(1)) if d else np.zeros(n)
            do = np.sqrt(((Z - Z[i]) ** 2).sum(1)) if d else np.zeros(n)
            row = E[i] + do - dn
            col = E[:, i] + do - dn
            for k in re:
                dr = ri[k] - R[k][i]
                if k == "sender":
                    row = row + dr
                elif k == "receiver":
                    col = col + dr
                else:
                    row, col = row + dr, col + dr
            m = off[i]
            if directed:
                new_ll = _ll(row[m], Y[i, m], family, trials).sum() + _ll(col[m], Y[m, i], family, trials).sum()
                old_ll = LL[i, m].sum() + LL[m, i].sum()
            else:
                new_ll = _ll(row[m], Y[i, m], family, trials).sum()
                old_ll = LL[i, m].sum()
            lp = new_ll - old_ll
            if d:
                g = K[i]
                lp += -0.5 * (((zi - mu[g]) ** 2).sum() - ((Z[i] - mu[g]) ** 2).sum()) / var[g]
            for k in re:
                lp += -0.5 * (ri[k] ** 2 - R[k][i] ** 2) / Rv[k]
            tries_node += 1
            if math.log(rng.random()) < lp:
                acc_node += 1
                Z[i] = zi
                for k in re:
                    R[k][i] = ri[k]
                if directed:
                    E[i], E[:, i] = row, col
                    E[i, i] = 0
                    LL[i] = _ll(E[i], Y[i], family, trials)
                    LL[:, i] = _ll(E[:, i], Y[:, i], family, trials)
                else:
                    row[i] = 0
                    E[i], E[:, i] = row, row
                    LL[i] = LL[:, i] = _ll(row, Y[i], family, trials)
        # the group move: coefficients, the positions' scale and the random effects' shifts together
        u = rng.multivariate_normal(np.zeros(gdim), C)
        b2 = beta + u[:p]
        s = u[p] if d else 0.0
        Z2 = Z * math.exp(s)
        R2 = {k: R[k] + u[p + (1 if d else 0) + c] for c, k in enumerate(re)}
        E2 = full_eta(b2, Z2, R2)
        LL2 = _ll(E2, Y, family, trials)
        lp = (LL2[M].sum() - LL[M].sum() + b_prior(b2) - b_prior(beta) + z_prior(Z2) - z_prior(Z)
              + re_prior(R2) - re_prior(R) + n * d * s)            # n d s: the scaling's Jacobian
        tries_grp += 1
        if math.log(rng.random()) < lp:
            acc_grp += 1
            beta, Z, R, E, LL = b2, Z2, R2, E2, LL2
        # Gibbs steps: the normal's variance, random effect variances, then the clusters (or the positions' spread)
        if family == "normal":
            trials = _sinvchisq(rng, prior["dispersion.df"], prior["dispersion"], int(M.sum()),
                                float(((Y - E)[M] ** 2).sum()))
            LL = _ll(E, Y, family, trials)
        for k in re:
            Rv[k] = _sinvchisq(rng, prior[k + ".var.df"], prior[k + ".var"], n, float((R[k] ** 2).sum()))
        if d and G > 1:
            sq = ((Z[:, None] - mu[None]) ** 2).sum(-1)
            lw = np.log(pK) - 0.5 * d * np.log(var) - sq / (2 * var)
            w = np.exp(lw - lw.max(1, keepdims=True))
            w /= w.sum(1, keepdims=True)
            K = (rng.random(n)[:, None] > np.cumsum(w, 1)).sum(1)
            cnt = np.bincount(K, minlength=G)
            pK = rng.dirichlet(prior["Z.pK"] + cnt)
            for g in range(G):
                prec = cnt[g] / var[g] + 1 / prior["Z.mean.var"]
                mu[g] = rng.normal(Z[K == g].sum(0) / var[g] / prec, math.sqrt(1 / prec))
                var[g] = _sinvchisq(rng, prior["Z.var.df"], prior["Z.var"], cnt[g] * d,
                                    float(((Z[K == g] - mu[g]) ** 2).sum()))
        elif d:
            var[0] = _sinvchisq(rng, prior["Z.var.df"], prior["Z.var"], n * d, float((Z ** 2).sum()))
        if it < burnin:
            hist.append(np.concatenate([beta, [math.log(math.sqrt((Z ** 2).sum(1).mean()))] if d else [],
                                        [R[k].mean() for k in re]]))
            if (it + 1) % plen == 0 and (it + 1) // plen <= pilots:
                # pilot run over: tune the node step to latentnet's target rate, the group move to the
                # pilot sample's covariance (Roberts & Rosenthal's 2.38^2 / dim scaling)
                zd, red, cs, C = _tune(zd, red, cs, C, acc_node / max(tries_node, 1), acc_grp / max(tries_grp, 1), hist)
                hist, acc_node, acc_grp, tries_node, tries_grp = [], 0, 0, 0, 0
            continue
        if (it - burnin + 1) % interval == 0:
            out["beta"].append(beta.copy())
            out["Z"].append(Z.copy())
            out["K"].append(K.copy())
            out["mu"].append(mu.copy())
            out["var"].append(var.copy())
            out["pK"].append(pK.copy())
            out["lpY"].append(float(LL[M].sum()))
            out["dispersion"].append(trials)
            for k in re:
                out[k].append(R[k].copy())
                out[k + ".var"].append(Rv[k])
    out = {k: np.array(v) for k, v in out.items()}
    return out, acc_node / max(tries_node, 1), acc_grp / max(tries_grp, 1)


def _tune(zd, red, cs, C, an, ag, hist):
    """A pilot run's end: the node steps scaled toward latentnet's target acceptance rate, the
    group move's covariance from the pilot's second half (Roberts & Rosenthal's 2.38^2 / dim)."""
    f = min(2.0, max(0.3, an / TARGET))
    cs *= min(2.0, max(0.2, ag / TARGET))
    H = np.array(hist[len(hist) // 2:])
    if len(H) > 2:
        gdim = len(C)
        C = cs * (2.38 ** 2 / gdim) * np.atleast_2d(np.cov(H.T)) + 1e-8 * np.eye(gdim)
    return zd * f, red * f, cs, C


def _sample_kernel(Y, X, d, G, re, directed, family, trials, prior, samples, burnin, interval, rng,
                   beta, Z, R, Rv, K, mu, var, pK):
    """sample()'s iterations in the compiled kernel (ergmkernel.latent_run), from the same
    start, with the same pilot tuning here between calls; its random draws are its own."""
    from . import ergmkernel
    from .ergm import check_time
    n, p, nre, Gc = len(Y), len(beta), len(re), max(G, 1)
    gdim = p + (1 if d else 0) + nre
    kinds = [ergmkernel.LATENT_KINDS[k] for k in re] + [0, 0]
    spec = [n, p, d, G, nre, kinds[0], kinds[1], int(directed), ergmkernel.LATENT_FAMILIES[family]]
    prior_v = np.concatenate([prior["beta.mean"], prior["beta.var"],
                              [prior.get(k, 1.0) for k in ("Z.var", "Z.var.df", "Z.mean.var", "Z.pK")],
                              [prior[k + s] for k in re for s in (".var", ".var.df")],
                              [prior.get("dispersion", 1.0), prior.get("dispersion.df", 1.0)]]).astype(float)
    Yc, Xc = np.ascontiguousarray(Y, float), np.ascontiguousarray(X, float)
    zd, red, cs, C = (0.6 if d else 0.0), 0.6, 1.0, np.eye(gdim) * 0.01
    st = np.concatenate([[zd, red, float(trials), 0, 0, 0, 0], beta, Z.ravel(), *[R[k] for k in re],
                         [Rv[k] for k in re], K, mu.ravel(), var, pK, np.linalg.cholesky(C).ravel()]).astype(float)
    step = max(1, min(200, 4_000_000 // (n * n)))     # iterations per call: the time limit is checked between

    done = [0]

    def run(iters, every):
        rows = []
        while iters > 0:
            check_time()
            progress(done[0], burnin + samples * interval, "MCMC iterations")
            k = min(iters, step if not every else max(1, step // every) * every)
            rows.append(ergmkernel.latent_run(spec, prior_v, Yc, Xc, st, k, every, rng))
            iters -= k
            done[0] += k
        return np.concatenate(rows) if rows else np.zeros((0, 1))

    pilots = 4
    plen = max(1, burnin // pilots)
    npil = min(pilots, burnin // plen)
    for _ in range(npil):
        hist = run(plen, 0)
        zd, red, cs, C = _tune(st[0], st[1], cs, C, st[3] / max(st[4], 1), st[5] / max(st[6], 1), hist)
        st[0], st[1], st[3:7] = zd, red, 0
        st[-gdim * gdim:] = np.linalg.cholesky(C).ravel()
    run(burnin - npil * plen, 0)
    D = run(samples * interval, interval)
    out, at, T = {}, 0, len(D)
    for k, w, shape in [("beta", p, (p,)), ("Z", n * d, (n, d)), ("K", n, (n,)), ("mu", Gc * d, (Gc, d)),
                        ("var", Gc, (Gc,)), ("pK", Gc, (Gc,)), ("lpY", 1, ()), ("dispersion", 1, ())]:
        out[k] = D[:, at:at + w].reshape((T,) + shape)
        at += w
    out["K"] = out["K"].astype(int)
    for k in re:
        out[k], at = D[:, at:at + n], at + n
    for k in re:
        out[k + ".var"], at = D[:, at], at + 1
    return out, st[3] / max(st[4], 1), st[5] / max(st[6], 1)


def default_prior(n, d, G, re, X, M, names):
    """latentnet's default priors: beta ~ N(0, 9 / mean x^2); positions' (or each cluster's)
    variance scaled-inverse-chi^2 with scale (n/G)^(2/d) / 8 and sqrt(n/G) degrees of
    freedom; cluster means ~ N(0, n^(2/d) / 4); Dirichlet(sqrt(n/G)) cluster shares;
    random effect variances scaled-inverse-chi^2 with scale 1 and 3 degrees of freedom."""
    Gc = max(G, 1)
    pr = {"beta.mean": np.zeros(len(names)),
          "beta.var": np.array([9.0 / max(float((X[k][M] ** 2).mean()), 1e-12) for k in range(len(names))])}
    if d:
        pr.update({"Z.var": (n / Gc) ** (2 / d) / 8, "Z.var.df": math.sqrt(n / Gc),
                   "Z.mean.var": 2 * n ** (2 / d) / 8, "Z.pK": math.sqrt(n / Gc)})
    for k in re:
        pr[k + ".var"], pr[k + ".var.df"] = 1.0, 3.0
    return pr


class LatentFit:
    """An ergmm fit: coef (posterior means), se (sds), table, positions, groups, pZK (cluster
    membership probabilities), draws (the aligned, relabelled posterior sample), mkl (the
    minimum Kullback-Leibler estimates: coef, positions and random effects)."""

    def __init__(self, title, names, draws, rates, nodes, re, G, family="Bernoulli"):
        self.title, self.names, self.draws, self.rates, self.nodes, self.G = title, names, draws, rates, nodes, G
        self.family = family
        B = draws["beta"]
        q = np.quantile(B, [0.025, 0.975], axis=0) if len(B) else np.zeros((2, len(names)))
        self.coef = {nm: float(B[:, c].mean()) for c, nm in enumerate(names)}
        self.se = {nm: float(B[:, c].std(ddof=1)) for c, nm in enumerate(names)}
        self.table = [Row(effect=nm, estimate=round(self.coef[nm], 4), se=round(self.se[nm], 4),
                          lower=round(float(q[0, c]), 4), upper=round(float(q[1, c]), 4))
                      for c, nm in enumerate(names)]
        for k in re + (["dispersion"] if family == "normal" else []):
            v = draws[k if k == "dispersion" else k + ".var"]
            qv = np.quantile(v, [0.025, 0.975])
            self.table.append(Row(effect="dispersion (variance)" if k == "dispersion" else f"{k} variance",
                                  estimate=round(float(v.mean()), 4), se=round(float(v.std(ddof=1)), 4),
                                  lower=round(float(qv[0]), 4), upper=round(float(qv[1]), 4)))
        Zm = draws["Z"].mean(0)
        self.positions = {v: tuple(map(float, Zm[i])) for i, v in enumerate(nodes)}
        self.pZK = None
        self.groups = None
        if G > 1:
            self.pZK = {v: [float(x) for x in draws["pZK"][i]] for i, v in enumerate(nodes)}
            self.groups = {v: int(draws["pZK"][i].argmax()) for i, v in enumerate(nodes)}

    def __repr__(self):
        w = max(len(r["term"]) for r in self.table) + 2
        cols = ["mean", "sd", "2.5%", "97.5%"]
        T = len(self.draws["beta"])
        how = {"kernel": " (compiled sampler)", "python": " (Python sampler)"}.get(getattr(self, "engine", None), "")
        lines = [self.title, f"Posterior from {T} draws{how}; acceptance: nodes {self.rates[0]:.2f}, "
                             f"coefficients {self.rates[1]:.2f}", "",
                 f"{'':{w}}" + "".join(f"{c:>10}" for c in cols)]
        lines += [f"{r['term']:{w}}" + "".join(f"{r[c]:>10.4f}" for c in cols) for r in self.table]
        if getattr(self, "mkl", None):
            lines += ["", "minimum Kullback-Leibler estimates: "
                      + ", ".join(f"{nm} {v:.4f}" for nm, v in self.mkl["coef"].items())]
        if self.G > 1:
            P = self.draws["pZK"]
            sizes = np.bincount(P.argmax(1), minlength=self.G)
            lines += ["", "clusters (most likely members, mean share, mean variance):"]
            for g in range(self.G):
                lines.append(f"  {g}: {sizes[g]} nodes, share {self.draws['pK'][:, g].mean():.3f}, "
                             f"variance {self.draws['var'][:, g].mean():.3f}")
        return "\n".join(lines + ["", HINT])

    def rows(self):
        return self.table

    def _draw_eta(self, t):
        Y, X, directed, family, fpar, re = self.model
        D = self.draws
        return _eta(X, D["beta"][t], D["Z"][t], {k: D[k][t] for k in re}, directed)

    def set_mkl(self):
        """latentnet's MKL estimates (Handcock, Raftery & Tantrum 2007): the coefficients, positions
        and random effects whose tie distribution is closest, in Kullback-Leibler divergence, to the
        posterior predictive one: the fit to the posterior mean tie values, as if observed."""
        from .latentspace import lbfgs
        Y, X, directed, family, fpar, re = self.model
        D = self.draws
        T, n, p, d = len(D["beta"]), len(Y), len(self.names), D["Z"].shape[-1]
        if not T:
            self.mkl = None
            return
        fp = 1.0 if family == "normal" else fpar
        EY = sum(_mean(self._draw_eta(t), family, fp) for t in range(T)) / T
        M = ~np.eye(n, dtype=bool) if directed else np.triu(np.ones((n, n), bool), 1)

        def unpack(th):
            return th[:p], th[p:p + n * d].reshape(n, d), {k: th[p + n * d + c * n:p + n * d + (c + 1) * n]
                                                           for c, k in enumerate(re)}

        def f(th):
            b, Z, R = unpack(th)
            eta = _eta(X, b, Z, R, directed)
            r = M * (EY - _mean(eta, family, fp))
            Ws = r + r.T
            Wm = Ws / (np.sqrt(((Z[:, None] - Z[None]) ** 2).sum(-1)) + np.eye(n) + 1e-12)
            g = [np.tensordot(X, r, ([1, 2], [0, 1])) if p else np.zeros(0),
                 -(Wm.sum(1)[:, None] * Z - Wm @ Z).ravel()]
            g += [r.sum(1) if k == "sender" else r.sum(0) if k == "receiver" else Ws.sum(1) for k in re]
            return -float(_ll(eta, EY, family, fp)[M].sum()), -np.concatenate(g)

        # the KL surface has local minima: start from the posterior means and from the likeliest draw
        t = int(D["lpY"].argmax())
        starts = [np.concatenate([D["beta"].mean(0), D["Z"].mean(0).ravel()] + [D[k].mean(0) for k in re]),
                  np.concatenate([D["beta"][t], D["Z"][t].ravel()] + [D[k][t] for k in re])]
        th = min((lbfgs(f, th0, iters=2000, tol=1e-10) for th0 in starts), key=lambda r: r[1])[0]
        b, Z, R = unpack(th)
        if d:
            Zm = D["Z"].mean(0)
            Z = (Z - Z.mean(0)) @ procrustes(Z, Zm - Zm.mean(0))
        self.mkl = {"coef": dict(zip(self.names, map(float, b))),
                    "positions": {v: tuple(map(float, Z[i])) for i, v in enumerate(self.nodes)}}
        for k in re:
            self.mkl[k] = {v: float(R[k][i]) for i, v in enumerate(self.nodes)}

    def gof(self, samples, seed):
        """gof.ergmm: GOF table rows (ergm.gof_rows) for networks simulated from posterior draws,
        each from a draw picked at random; a valued network's ties are its nonzero values."""
        from .ergm import gof_rows
        Y, X, directed, family, fpar, re = self.model
        if family == "normal":
            raise GuessError("ergmGOF compares the network of ties; a normal family fit's simulated values are "
                             "never exactly 0, so every dyad would be a tie")
        rng = np.random.default_rng(seed)
        n, T = len(Y), len(self.draws["beta"])
        sims = []
        for _ in range(int(samples)):
            mu = _mean(self._draw_eta(rng.integers(T)), family, 1)
            A = (rng.binomial(fpar, mu) if family == "binomial" else rng.poisson(mu) if family == "Poisson"
                 else rng.random((n, n)) < mu).astype(float)
            A *= ~np.eye(n, dtype=bool)
            sims.append(A if directed else np.triu(A, 1) + np.triu(A, 1).T)
        return gof_rows((Y != 0).astype(float), sims, directed)

    def diagnostics(self, session, chart=True, top=8):
        """mcmc.diagnostics: each coefficient's (and the log-likelihood's) trace and density."""
        from .ergm import _autocorr, _density
        series = [("lpY", self.draws["lpY"])] + [(nm, self.draws["beta"][:, c]) for c, nm in enumerate(self.names)]
        series += [(k, v) for k, v in self.draws.items() if k.endswith(".var") and v.ndim == 1]
        if self.family == "normal":
            series.append(("dispersion", self.draws["dispersion"]))
        rows = []
        for nm, x in series:
            ac1, ess = _autocorr(x)
            rows.append({"statistic": nm, "mean": round(float(x.mean()), 4), "sd": round(float(x.std()), 4),
                         "autocorrelation": round(ac1, 3), "ess": round(ess, 1)})
            if chart and len(rows) <= top:
                plot = session.ns["plotLine"]
                plot({"draws": list(enumerate(x.tolist()))}, title=f"Posterior trace: {nm}", xlabel="draw",
                     ylabel=nm)
                plot({"posterior": _density(x)}, title=f"Posterior density: {nm}", xlabel=nm, ylabel="density")
        from .outformats import Formatted, to_format
        return Formatted(rows, to_format(session, "table"))


def install(session):
    @takes_formula(formula="latent")
    def ergmm(formula, response=None, family="Bernoulli", trials=None, priorVar=None, priorVarDf=None, samples=1000,
              burnin=10000, interval=5, seed=0, layout=True, engine="auto"):
        """Fits a Bayesian latent space model, as statnet's latentnet ergmm:
        each node gets a position in an unseen social space and ties are
        likelier between close nodes, beside the dyad-independent ERGM terms
        of the formula and an intercept. euclidean(d=2, G=3) clusters the
        positions into 3 groups (Handcock, Raftery & Tantrum 2007);
        rsender, rreceiver and rsociality add each node's random effect
        (Krivitsky et al. 2009). The posterior is sampled by MCMC with
        latentnet's default priors. Prints the coefficients' posterior
        means, sds and 95% intervals (and the random effects' variances)
        and their minimum Kullback-Leibler estimates (fit.mkl: coef,
        positions and random effects closest to the posterior's tie
        distribution); stores the posterior mean positions in latent0, latent1, ..., and
        with clusters the most likely one in latent_group and each
        cluster's membership probability in latent_p0, latent_p1, ...
        (pieChart([latent_p0, latent_p1, latent_p2]) draws latentnet's pie
        plot). ergmDiagnostics(fit) draws the traces; ergmGOF(fit) compares
        the degrees, shared partners and distances of networks simulated
        from posterior draws with the observed ones (latentnet's
        gof.ergmm). Dyad-dependent terms (mutual, triangle) enter as in
        latentnet, through their change statistics in the observed network:
        in effect a pseudo-likelihood. latentSpace is the quick maximum
        likelihood version.

        Arguments:
            formula   euclidean(d, G=0) and the random effects, plus
                      ergm terms (nodematch(group), nodefactor(leader),
                      absdiff(age), ...; not curved ones)
            response  an edge field of counts for the binomial or Poisson
                      family, or of values for the normal (no edge: 0)
            family    "Bernoulli" (ties, default), "binomial" (counts out
                      of trials=), "Poisson" (counts) or "normal" (values,
                      Gaussian with the linear predictor as mean)
            trials    the binomial family's number of trials
            priorVar  the normal family's prior scale for the values'
                      variance (scaled inverse chi-squared; latentnet's
                      fam.par prior.var)
            priorVarDf  its degrees of freedom (prior.var.df)
            samples   posterior draws kept
            burnin    iterations dropped first, while the proposals tune
            interval  iterations between kept draws
            seed      random seed
            layout    true (default) moves the nodes to their positions
            engine    the sampler: "auto" (default) the compiled one when
                      there is one, "python" or "kernel"

        Example: fit = ergmm(euclidean(d=2, G=3) + rreceiver)
                 ergmm(euclidean(d=2), response=weight, family="normal", priorVar=1, priorVarDf=2)"""
        from .ergm import MAX_NODES, coef_names, engine_used, parse, use_engine
        from .latentspace import fit as mle_fit
        f = as_formula(formula)
        lat = [t for t in f.terms if t.name in LATENT_DOCS]
        rest = [t for t in f.terms if t.name not in LATENT_DOCS]
        euc = [t for t in lat if t.name == "euclidean"]
        if len(euc) > 1:
            raise GuessError("ergmm takes one euclidean(...) term")
        d, G = 0, 0
        if euc:
            t = euc[0]
            opts = dict(zip(("d", "G"), t.args), **t.kw)
            d, G = int(opts.get("d", 2)), int(opts.get("G", 0))
            if d < 1 or G < 0:
                raise GuessError("euclidean(d, G): d >= 1 dimensions and G >= 0 clusters")
        re = [k for k in RE_KINDS if any(t.name == "r" + k for t in lat)]
        if "sociality" in re and len(re) > 1:
            raise GuessError("rsociality goes alone: it is a sender and receiver effect in one")
        g = session.graph
        nodes = g._nodes_list()
        n = len(nodes)
        if n < 3 or n > MAX_NODES:
            raise GuessError(f"ergmm needs 3 to {MAX_NODES} nodes")
        edges = g._edges_list()
        directed = any(e._directed for e in edges)
        if not directed and re and re != ["sociality"]:
            raise GuessError("rsender and rreceiver are for directed networks; use rsociality")
        family = {"bernoulli": "Bernoulli", "binomial": "binomial", "poisson": "Poisson",
                  "normal": "normal"}.get(str(family).lower())
        if family is None:
            raise GuessError('family is "Bernoulli", "binomial", "Poisson" or "normal"')
        if family == "normal" and (priorVar is None or priorVarDf is None or float(priorVar) <= 0
                                   or float(priorVarDf) <= 0):
            raise GuessError('family="normal" needs priorVar= and priorVarDf= (> 0), the prior scale and degrees of '
                             "freedom of the values' variance (latentnet's fam.par)")
        if family == "binomial" and (trials is None or int(trials) < 1):
            raise GuessError('family="binomial" needs trials= (how many trials each count is out of)')
        if family != "Bernoulli" and response is None:
            raise GuessError(f'family="{family}" needs response=, the edge field of counts')
        fr = as_field(g, response, "ergmm(..., response=)", kinds=(EDGE,)) if response is not None else None
        idx = {v: i for i, v in enumerate(nodes)}
        Y = np.zeros((n, n))
        for e in edges:
            i, j = idx[e._n1], idx[e._n2]
            if i == j:
                continue
            v = 1.0
            if fr is not None:
                v = fr.get(e)
                if isinstance(v, bool) or not isinstance(v, (int, float)):
                    raise GuessError(f"ergmm(..., response={fr.name}): every edge needs a number ({v!r} isn't one)")
                v = float(v) if family != "Bernoulli" else float(v != 0)
            Y[i, j] = v
            if not (directed and e._directed):
                Y[j, i] = v
        if family in ("binomial", "Poisson") and ((Y < 0).any() or (Y != np.round(Y)).any()):
            raise GuessError(f"ergmm(..., response={fr.name}): counts must be whole numbers, 0 or more")
        if family == "binomial" and (Y > int(trials)).any():
            raise GuessError(f"ergmm: a count is above trials={int(trials)}")
        terms = parse(Formula(rest), g, nodes, directed) if rest else []
        names = coef_names(terms)
        if sum(len(t.names) for t in terms) != len(names):
            raise GuessError("ergmm takes no curved terms")
        dependent = [nm for t in terms if t.dependent for nm in t.names]
        if dependent:                                 # as latentnet: their change statistics in the observed network
            print(f"ergmm: {', '.join(dependent)} make ties depend on each other; the likelihood is in effect a "
                  "pseudo-likelihood (each tie given the rest of the observed network), as in latentnet")
        A0 = (Y != 0).astype(float)                    # the terms' binary versions, whatever the family
        X = [np.moveaxis(t.all(A0, directed), -1, 0) for t in terms]
        X = np.concatenate(X) if X else np.zeros((0, n, n))
        if "edges" not in names:                     # latentnet's intercept
            X = np.concatenate([np.ones((1, n, n)), X])
            names = ["(Intercept)"] + names
        M = ~np.eye(n, dtype=bool) if directed else np.triu(np.ones((n, n), bool), 1)
        prior = default_prior(n, d, G, re, X, M, names)
        if family == "normal":
            prior["dispersion"], prior["dispersion.df"] = float(priorVar), float(priorVarDf)
        fpar = float(priorVar) if family == "normal" else int(trials or 1)
        rng = np.random.default_rng(seed)
        Z0 = np.zeros((n, 0))
        if d:
            Z0 = mle_fit(A0, np.zeros((0, n, n)), d, directed, rng)[2]
        with use_engine(engine):
            draws, a_node, a_grp = sample(Y, X, names, d, G, re, directed, family, fpar, prior,
                                          int(samples), int(burnin), int(interval), rng, Z0)
            used = engine_used()
        if d:                                         # align every draw's positions (and cluster means)
            ref = Z0 - Z0.mean(0)
            for _ in range(3):
                for t in range(len(draws["Z"])):
                    c = draws["Z"][t].mean(0)
                    Rm = procrustes(draws["Z"][t], ref)
                    draws["Z"][t] = (draws["Z"][t] - c) @ Rm
                    draws["mu"][t] = (draws["mu"][t] - c) @ Rm
                ref = draws["Z"].mean(0)
        if d and G > 1:
            Zs, mu, var, pK = draws["Z"], draws["mu"], draws["var"], draws["pK"]
            sq = ((Zs[:, :, None] - mu[:, None]) ** 2).sum(-1)
            lw = np.log(pK)[:, None] - 0.5 * d * np.log(var)[:, None] - sq / (2 * var[:, None])
            P = np.exp(lw - lw.max(2, keepdims=True))
            P /= P.sum(2, keepdims=True)
            perm = relabel(P)                         # draw t's label perm[t][g] is cluster g
            T = np.arange(len(P))[:, None]
            draws["mu"], draws["var"], draws["pK"] = mu[T, perm], var[T, perm], pK[T, perm]
            draws["pZK"] = P[T, :, perm].transpose(0, 2, 1).mean(0)
            inv = np.argsort(perm, 1)
            draws["K"] = inv[T, draws["K"]]
        title = (f"Latent space model (ergmm): {f}\n{n} nodes, {'directed' if directed else 'undirected'}, "
                 f"{family}" + (f"({int(trials)})" if family == "binomial" else "")
                 + (f" on {fr.name}" if fr is not None else ""))
        out = LatentFit(title, names, draws, (a_node, a_grp), nodes, re, G, family)
        out.prior, out.model, out.engine = prior, (Y, X, directed, family, fpar, re), used
        out.set_mkl()
        if d:
            Zm = draws["Z"].mean(0)
            for j in range(d):
                fld = g.addNodeField(f"latent{j}", DOUBLE, None)
                for i, v in enumerate(nodes):
                    fld.set(v, float(Zm[i, j]))
            if G > 1:
                fg = g.addNodeField("latent_group", INT, None)
                for i, v in enumerate(nodes):
                    fg.set(v, int(draws["pZK"][i].argmax()))
                for c in range(G):
                    fp = g.addNodeField(f"latent_p{c}", DOUBLE, None)
                    for i, v in enumerate(nodes):
                        fp.set(v, float(draws["pZK"][i, c]))
            if layout and d >= 2:
                from .layouts import _Layouts, auto_box
                lay = getattr(session, "_layouts", None) or _Layouts(session)
                s = lay.snap()
                Q = Zm[[idx[v] for v in s.nodes], :2]
                span = np.ptp(Q, 0).max() or 1.0
                lay.apply(s, (Q - Q.min(0)) / span * auto_box(s))
        return out

    session.register_command("ergmm", ergmm)
