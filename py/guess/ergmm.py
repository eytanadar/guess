"""Bayesian latent space models (statnet's latentnet ergmm): ties depend on dyad-independent
ERGM terms, distances between latent positions, optionally clustered (Handcock, Raftery &
Tantrum 2007), and random sender, receiver or sociality effects (Krivitsky et al. 2009):

    eta_ij = beta . x_ij - |z_i - z_j| + s_i + r_j        (or c_i + c_j for sociality)

with Bernoulli (logit), binomial (logit) or Poisson (log) ties. The posterior is sampled
by Metropolis-within-Gibbs; positions are Procrustes-aligned and cluster labels matched
by Stephens' (2000) relabelling. The default priors are latentnet's documented ones.
Written from the papers and latentnet's documentation, not its GPL code."""
import itertools
import math

import numpy as np

from .formula import Formula, as_formula, takes_formula
from .model import DOUBLE, EDGE, INT, GuessError, as_field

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
    if family == "Bernoulli":
        return Y * eta - np.logaddexp(0, eta)
    if family == "binomial":
        return Y * eta - trials * np.logaddexp(0, eta)
    return Y * eta - np.exp(eta)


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

    def re_mat(Rd):
        E = np.zeros((n, n))
        if "sender" in Rd:
            E += Rd["sender"][:, None]
        if "receiver" in Rd:
            E += Rd["receiver"][None, :]
        if "sociality" in Rd:
            E += Rd["sociality"][:, None] + Rd["sociality"][None, :]
        return E

    def full_eta(b, Zz, Rd):
        E = np.tensordot(X, b, ([0], [0])) if p else np.zeros((n, n))
        E = E - dist(Zz) + re_mat(Rd)
        return E if directed else np.triu(E, 1) + np.triu(E, 1).T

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
        lvl = math.log(max(ybar, 1e-3)) if family == "Poisson" else math.log(max(ybar, 1e-3) / max(1 - ybar, 1e-3))
        beta[one[0]] = lvl + dist(Z)[M].mean()
    E = full_eta(beta, Z, R)
    LL = _ll(E, Y, family, trials)
    zd, red = 0.6 if d else 0.0, 0.6        # latentnet's starting Z.delta and RE.delta
    gdim = p + (1 if d else 0) + len(re)
    C, cs = np.eye(gdim) * 0.01, 1.0
    pilots = 4
    plen = max(1, burnin // pilots)
    hist, acc_node, acc_grp, tries_node, tries_grp = [], 0, 0, 0, 0
    total = burnin + samples * interval
    out = {k: [] for k in ("beta", "Z", "K", "mu", "var", "pK", "lpY")}
    out.update({k: [] for k in re}, **{k + ".var": [] for k in re})
    for it in range(total):
        if it % 200 == 0:
            from .model import check_time
            check_time()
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
        # Gibbs steps: random effect variances, then the clusters (or the positions' spread)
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
                an, ag = acc_node / max(tries_node, 1), acc_grp / max(tries_grp, 1)
                f = min(2.0, max(0.3, an / TARGET))
                zd, red = zd * f, red * f
                cs *= min(2.0, max(0.2, ag / TARGET))
                H = np.array(hist[len(hist) // 2:])
                if len(H) > 2:
                    C = cs * (2.38 ** 2 / gdim) * np.atleast_2d(np.cov(H.T)) + 1e-8 * np.eye(gdim)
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
            for k in re:
                out[k].append(R[k].copy())
                out[k + ".var"].append(Rv[k])
    out = {k: np.array(v) for k, v in out.items()}
    return out, acc_node / max(tries_node, 1), acc_grp / max(tries_grp, 1)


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
    membership probabilities), draws (the aligned, relabelled posterior sample)."""

    def __init__(self, title, names, draws, rates, nodes, re, G):
        self.title, self.names, self.draws, self.rates, self.nodes, self.G = title, names, draws, rates, nodes, G
        B = draws["beta"]
        q = np.quantile(B, [0.025, 0.975], axis=0) if len(B) else np.zeros((2, len(names)))
        self.coef = {nm: float(B[:, c].mean()) for c, nm in enumerate(names)}
        self.se = {nm: float(B[:, c].std(ddof=1)) for c, nm in enumerate(names)}
        self.table = [{"term": nm, "mean": round(self.coef[nm], 4), "sd": round(self.se[nm], 4),
                       "2.5%": round(float(q[0, c]), 4), "97.5%": round(float(q[1, c]), 4)}
                      for c, nm in enumerate(names)]
        for k in re:
            v = draws[k + ".var"]
            qv = np.quantile(v, [0.025, 0.975])
            self.table.append({"term": f"{k} variance", "mean": round(float(v.mean()), 4),
                               "sd": round(float(v.std(ddof=1)), 4), "2.5%": round(float(qv[0]), 4),
                               "97.5%": round(float(qv[1]), 4)})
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
        lines = [self.title, f"Posterior from {T} draws; acceptance: nodes {self.rates[0]:.2f}, "
                             f"coefficients {self.rates[1]:.2f}", "",
                 f"{'':{w}}" + "".join(f"{c:>10}" for c in cols)]
        lines += [f"{r['term']:{w}}" + "".join(f"{r[c]:>10.4f}" for c in cols) for r in self.table]
        if self.G > 1:
            P = self.draws["pZK"]
            sizes = np.bincount(P.argmax(1), minlength=self.G)
            lines += ["", "clusters (most likely members, mean share, mean variance):"]
            for g in range(self.G):
                lines.append(f"  {g}: {sizes[g]} nodes, share {self.draws['pK'][:, g].mean():.3f}, "
                             f"variance {self.draws['var'][:, g].mean():.3f}")
        return "\n".join(lines)

    def diagnostics(self, session, chart=True, top=8):
        """mcmc.diagnostics: each coefficient's (and the log-likelihood's) trace and density."""
        from .ergm import _autocorr, _density
        series = [("lpY", self.draws["lpY"])] + [(nm, self.draws["beta"][:, c]) for c, nm in enumerate(self.names)]
        series += [(k, v) for k, v in self.draws.items() if k.endswith(".var") and v.ndim == 1]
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
    def ergmm(formula, response=None, family="Bernoulli", trials=None, samples=1000, burnin=10000, interval=5,
              seed=0, layout=True):
        """Fits a Bayesian latent space model, as statnet's latentnet ergmm:
        each node gets a position in an unseen social space and ties are
        likelier between close nodes, beside the dyad-independent ERGM terms
        of the formula and an intercept. euclidean(d=2, G=3) clusters the
        positions into 3 groups (Handcock, Raftery & Tantrum 2007);
        rsender, rreceiver and rsociality add each node's random effect
        (Krivitsky et al. 2009). The posterior is sampled by MCMC with
        latentnet's default priors. Prints the coefficients' posterior
        means, sds and 95% intervals (and the random effects' variances);
        stores the posterior mean positions in latent0, latent1, ..., and
        with clusters the most likely one in latent_group and each
        cluster's membership probability in latent_p0, latent_p1, ...
        (pieChart([latent_p0, latent_p1, latent_p2]) draws latentnet's pie
        plot). ergmDiagnostics(fit) draws the traces. latentSpace is the
        quick maximum likelihood version.

        Arguments:
            formula   euclidean(d, G=0) and the random effects, plus
                      dyad-independent ergm terms (nodematch(group),
                      nodefactor(leader), absdiff(age), ...)
            response  an edge field of counts for the binomial or Poisson
                      family (no edge: 0)
            family    "Bernoulli" (ties, default), "binomial" (counts out
                      of trials=) or "Poisson" (counts)
            trials    the binomial family's number of trials
            samples   posterior draws kept
            burnin    iterations dropped first, while the proposals tune
            interval  iterations between kept draws
            seed      random seed
            layout    true (default) moves the nodes to their positions

        Example: fit = ergmm(euclidean(d=2, G=3) + rreceiver)"""
        from .ergm import MAX_NODES, coef_names, parse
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
        family = {"bernoulli": "Bernoulli", "binomial": "binomial", "poisson": "Poisson"}.get(str(family).lower())
        if family is None:
            raise GuessError('family is "Bernoulli", "binomial" or "Poisson"')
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
        if family != "Bernoulli" and ((Y < 0).any() or (Y != np.round(Y)).any()):
            raise GuessError(f"ergmm(..., response={fr.name}): counts must be whole numbers, 0 or more")
        if family == "binomial" and (Y > int(trials)).any():
            raise GuessError(f"ergmm: a count is above trials={int(trials)}")
        terms = parse(Formula(rest), g, nodes, directed) if rest else []
        if any(t.dependent for t in terms):
            # shortcut: dyad-independent terms only (latentnet's pseudo-likelihood for others isn't built)
            raise GuessError("ergmm takes dyad-independent terms (nodematch, nodefactor, absdiff, ...)")
        names = coef_names(terms)
        if sum(len(t.names) for t in terms) != len(names):
            raise GuessError("ergmm takes no curved terms")
        A0 = np.zeros((n, n))
        X = [np.moveaxis(t.all(A0, directed), -1, 0) for t in terms]
        X = np.concatenate(X) if X else np.zeros((0, n, n))
        if "edges" not in names:                     # latentnet's intercept
            X = np.concatenate([np.ones((1, n, n)), X])
            names = ["(Intercept)"] + names
        M = ~np.eye(n, dtype=bool) if directed else np.triu(np.ones((n, n), bool), 1)
        prior = default_prior(n, d, G, re, X, M, names)
        rng = np.random.default_rng(seed)
        Z0 = np.zeros((n, 0))
        if d:
            Z0 = mle_fit((Y > 0).astype(float), np.zeros((0, n, n)), d, directed, rng)[2]
        draws, a_node, a_grp = sample(Y, X, names, d, G, re, directed, family, int(trials or 1), prior,
                                      int(samples), int(burnin), int(interval), rng, Z0)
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
        out = LatentFit(title, names, draws, (a_node, a_grp), nodes, re, G)
        out.prior = prior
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
