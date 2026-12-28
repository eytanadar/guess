"""Latent space models: each node gets a position z_i in a d-dimensional
"social space", and two nodes are more likely to be tied the closer they are:

    logit P(tie i->j) = alpha + beta . x_ij - |z_i - z_j|

    latentSpace(dims, covariates, groups, layout, seed)   fit the model, store
                                     latent0, latent1, ... (and latent_group)

x_ij are optional dyadic covariates made from node fields: "same value" for a
text field, absolute difference for a number. The fit is maximum likelihood
(gradient ascent from classical MDS of the shortest-path distances), as in
Hoff, Raftery and Handcock, "Latent space approaches to social network
analysis" (JASA 2002). groups=k then clusters the fitted positions with a
Gaussian mixture, a two-stage stand-in for the latent position cluster model
of Handcock, Raftery and Tantrum, "Model-based clustering for social networks"
(JRSS-A 2007), which fits positions and clusters together by MCMC.

latentSpace(model="eigen") fits Hoff's latent eigenmodel instead ("Modeling
homophily and stochastic equivalence in symmetric relational data", NIPS
2007): logit P(tie i-j) = alpha + beta . x_ij + u_i' L u_j, with L diagonal,
so a dimension with a negative entry in L ties unlike nodes together. It is
fitted by penalised maximum likelihood (a standard normal prior on u and L),
not by Hoff's MCMC. missing= leaves dyads out of either fit.
"""
import math

import numpy as np

from .model import DOUBLE, INT, NODE, GuessError, as_field

NUMERIC = (INT, DOUBLE)


def geodesics(n, nbrs):
    """Hop distances between all pairs (unreachable: the largest + 1)."""
    D = np.full((n, n), -1.0)
    for s in range(n):
        D[s, s] = 0
        frontier, d = [s], 0
        while frontier:
            d += 1
            nxt = []
            for u in frontier:
                for v in nbrs[u]:
                    if D[s, v] < 0:
                        D[s, v] = d
                        nxt.append(v)
            frontier = nxt
    D[D < 0] = D.max() + 1
    return D


def cmds(D, d):
    """Classical (Torgerson) MDS of a distance matrix into d dimensions."""
    n = len(D)
    J = np.eye(n) - 1.0 / n
    B = -0.5 * J @ (D ** 2) @ J
    w, V = np.linalg.eigh(B)
    top = np.argsort(w)[::-1][:d]
    return V[:, top] * np.sqrt(np.maximum(w[top], 1e-9))


def lbfgs(f, x, iters=500, m=10, tol=1e-7):
    """Minimise f (returns value, gradient) from x by L-BFGS with backtracking."""
    fx, g = f(x)
    S, Yv = [], []
    for _ in range(iters):
        q = g.copy()
        al = []
        for s, y in reversed(list(zip(S, Yv))):
            a = s @ q / (y @ s)
            al.append(a)
            q -= a * y
        if S:
            q *= (S[-1] @ Yv[-1]) / (Yv[-1] @ Yv[-1])
        for (s, y), a in zip(zip(S, Yv), reversed(al)):
            q += s * (a - y @ q / (y @ s))
        p = -q
        if g @ p >= 0:                       # not a descent direction: restart memory
            p, S, Yv = -g, [], []
        t = 1.0 if S else 1.0 / max(1.0, np.abs(g).max())
        while True:
            xn = x + t * p
            fn, gn = f(xn)
            if fn <= fx + 1e-4 * t * (g @ p) or t < 1e-12:
                break
            t *= 0.5
        s, y = xn - x, gn - g
        if s @ y > 1e-10:
            S.append(s)
            Yv.append(y)
            if len(S) > m:
                S.pop(0)
                Yv.pop(0)
        done = abs(fx - fn) <= tol * max(1.0, abs(fx))
        x, fx, g = xn, fn, gn
        if done:
            break
    return x, fx


def fit(Y, X, d, directed, rng, mask=None):
    """MLE of (alpha, beta, Z). Y: n x n 0/1, X: (k, n, n) covariates, mask:
    1 for the dyads that count (default: all but the diagonal). Returns alpha,
    beta, Z (centred), P (fitted probabilities), log-likelihood."""
    n, k = len(Y), len(X)
    mask = 1.0 - np.eye(n) if mask is None else mask
    w = 1.0 if directed else 0.5           # undirected: each pair is in the matrix twice
    G = geodesics(n, [np.flatnonzero(Y[i] + Y[:, i]) for i in range(n)])
    Z0 = cmds(G, d) + rng.normal(0, 0.05, (n, d))    # jitter: MDS stacks equivalent nodes
    D0 = np.sqrt(((Z0[:, None] - Z0[None]) ** 2).sum(-1))
    dens = Y[mask > 0].mean()
    a0 = math.log(max(dens, 1e-6) / max(1 - dens, 1e-6)) + D0[mask > 0].mean()

    def unpack(th):
        return th[0], th[1:1 + k], th[1 + k:].reshape(n, d)

    def eta_of(a, b, Z):
        diff = Z[:, None] - Z[None]
        D = np.sqrt((diff ** 2).sum(-1) + 1e-12)
        return a + np.tensordot(b, X, 1) - D if k else a - D, diff, D

    def f(th):
        a, b, Z = unpack(th)
        eta, diff, D = eta_of(a, b, Z)
        ll = w * (mask * (Y * eta - np.logaddexp(0, eta))).sum()
        R = mask * (Y - 1 / (1 + np.exp(-eta)))
        Wm = (R + R.T) / D
        gz = -w * (Wm.sum(1)[:, None] * Z - Wm @ Z)
        gb = w * np.array([(R * x).sum() for x in X])
        return -ll, -np.concatenate([[w * R.sum()], gb, gz.ravel()])

    th, nll = lbfgs(f, np.concatenate([[a0], np.zeros(k), Z0.ravel()]))
    a, b, Z = unpack(th)
    Z = Z - Z.mean(0)
    eta = eta_of(a, b, Z)[0]
    return a, b, Z, 1 / (1 + np.exp(-eta)), -nll


def fit_eigen(Y, X, d, mask, rng):
    """Penalised MLE of Hoff's eigenmodel on symmetric Y: (alpha, beta, U, L,
    P, log-likelihood), U with orthonormal columns and L sorted by size, as
    eigenmodel reports them (U L U' is unchanged)."""
    n, k = len(Y), len(X)
    dens = Y[mask > 0].mean()
    a0 = math.log(max(dens, 1e-6) / max(1 - dens, 1e-6))
    w, V = np.linalg.eigh(mask * (Y - dens))
    top = np.argsort(-np.abs(w))[:d]
    U0 = V[:, top] * np.sqrt(np.abs(w[top]) * 4) + rng.normal(0, 0.01, (n, d))
    L0 = np.sign(w[top]) * 1.0

    def unpack(th):
        return th[0], th[1:1 + k], th[1 + k:1 + k + d], th[1 + k + d:].reshape(n, d)

    def f(th):
        a, b, lam, U = unpack(th)
        eta = a + (np.tensordot(b, X, 1) if k else 0) + (U * lam) @ U.T
        ll = 0.5 * (mask * (Y * eta - np.logaddexp(0, eta))).sum()
        R = mask * (Y - 1 / (1 + np.exp(-eta)))
        pen = 0.5 * (lam @ lam + (U * U).sum())
        gU = R @ U * lam - U
        gl = 0.5 * np.einsum("ik,ij,jk->k", U, R, U) - lam
        gb = 0.5 * np.array([(R * x).sum() for x in X])
        return -(ll - pen), -np.concatenate([[0.5 * R.sum()], gb, gl, gU.ravel()])

    th, _ = lbfgs(f, np.concatenate([[a0], np.zeros(k), L0, U0.ravel()]), iters=2000, tol=1e-10)
    a, b, lam, U = unpack(th)
    w, V = np.linalg.eigh((U * lam) @ U.T)
    top = np.argsort(-np.abs(w))[:d]
    U, L = V[:, top], w[top]
    eta = a + (np.tensordot(b, X, 1) if k else 0) + (U * L) @ U.T
    ll = 0.5 * (mask * (Y * eta - np.logaddexp(0, eta))).sum()
    return a, b, U, L, 1 / (1 + np.exp(-eta)), ll


def ses(P, X, directed, mask=None):
    """Standard errors of alpha, beta from the observed information, holding Z fixed."""
    n = len(P)
    sel = ~np.eye(n, dtype=bool) if directed else np.triu(np.ones((n, n), bool), 1)
    if mask is not None:
        sel &= mask > 0
    V = P[sel] * (1 - P[sel])
    F = np.column_stack([np.ones(V.size)] + [x[sel] for x in X])
    try:
        return np.sqrt(np.diag(np.linalg.inv(F.T @ (F * V[:, None]))))
    except np.linalg.LinAlgError:
        return np.full(F.shape[1], np.nan)


def auc(score, y):
    """Probability a random tie scores above a random non-tie (ties count half); nan without both."""
    from .stattests import auc as rank_auc
    y = np.asarray(y, bool)
    return rank_auc(score, y) if y.any() and not y.all() else float("nan")


def gmm(Z, k, rng, iters=200):
    """Spherical Gaussian mixture by EM (Handcock et al. 2007 use spherical
    clusters): most likely group of each row, k-means++ style seeds."""
    n, d = Z.shape
    C = [Z[rng.integers(n)]]
    for _ in range(k - 1):
        dd = np.min([((Z - c) ** 2).sum(1) for c in C], 0)
        C.append(Z[rng.choice(n, p=dd / dd.sum()) if dd.sum() > 0 else rng.integers(n)])
    mu = np.array(C)
    var = np.full(k, Z.var() + 1e-9)
    pi = np.full(k, 1.0 / k)
    for _ in range(iters):
        sq = ((Z[:, None] - mu[None]) ** 2).sum(-1)
        logr = np.log(pi) - 0.5 * d * np.log(var) - sq / (2 * var)
        logr -= logr.max(1, keepdims=True)
        r = np.exp(logr)
        r /= r.sum(1, keepdims=True)
        nk = r.sum(0) + 1e-9
        mu_new = (r.T @ Z) / nk[:, None]
        var = np.maximum((r * sq).sum(0) / (d * nk), 1e-6)
        pi = nk / n
        if np.allclose(mu_new, mu, atol=1e-8):
            break
        mu = mu_new
    return r.argmax(1)


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    @cmd
    def latentSpace(dims=2, covariates=None, groups=None, layout=True, seed=0, model="distance", missing=None, folds=None):
        """Fits Hoff, Raftery and Handcock's latent space model: every node gets a
        position in an unseen "social space", and the chance of a tie falls with
        distance, logit P(tie) = alpha - |z_i - z_j|. Positions are stored in
        latent0, latent1 (one field per dimension). Prints alpha, the
        log-likelihood, AIC/BIC and the AUC (how well the fitted probabilities
        separate ties from non-ties), and the absent ties the model finds most
        likely. Positions are identified only up to rotation, reflection and
        shift; they are centred at 0.

        model="eigen" fits Hoff's latent eigenmodel (2007) instead, for
        undirected networks: logit P(tie) = alpha + u_i' L u_j, where each
        dimension of L can be positive (alike nodes tie: homophily) or
        negative (unlike nodes tie, as between the two sides of a bipartite
        network), so it also captures nodes that are tied alike without
        being tied to each other. Fitted by penalised maximum likelihood
        (standard normal priors on u and L), not by MCMC as R's eigenmodel
        does, and on the logit scale (R's probit coefficients are about
        1/1.7 of these). latent0, latent1, ... then hold the eigenvectors U
        (as R's eigen(ULU)$vectors) and the result L under "eigenvalues".

        Arguments:
            dims        number of dimensions of the social space (default 2)
            covariates  node fields to add a term for (default: none): for text,
                        1 when the two share a value ("same.office"); for numbers,
                        the absolute difference ("absdiff.seniority"). Their beta
                        says how much the field matters beyond position
            groups      cluster the positions into this many Gaussian groups,
                        stored in latent_group (a two-stage stand-in for Handcock
                        et al.'s clustered model; default: none)
            layout      true (default) moves the nodes to their positions; false
                        leaves them
            seed        seed for the fitting (default 0)
            model       "distance" (default) or "eigen"
            missing     dyads to leave out of the fit, a list of node pairs
                        (for cross-validation); their fitted probabilities
                        come back under "missing" as (node, node, p)
            folds       k-fold cross-validation (default: none): splits the
                        dyads into k random folds (by seed), refits with each
                        fold left out and prints the AUC of the held-out
                        probabilities; they come back under "cv" as
                        (node, node, tie, p). Costs k more fits

        Example: r = latentSpace(covariates=[gender], groups=2),
        latentSpace(model="eigen", missing=[(a, b), (c, d)]),
        latentSpace(model="eigen", folds=5)["cv"]["auc"]"""
        gr = session.graph
        nodes = gr._nodes_list()
        n = len(nodes)
        dims = int(dims)
        if n < 3 or dims < 1:
            raise GuessError("latentSpace needs at least 3 nodes and dims >= 1")
        if model not in ("distance", "eigen"):
            raise GuessError('latentSpace: model is "distance" or "eigen"')
        idx = {nd: i for i, nd in enumerate(nodes)}
        edges = gr._edges_list()
        directed = any(e._directed for e in edges)
        Y = np.zeros((n, n))
        for e in edges:
            a, b = idx[e._n1], idx[e._n2]
            if a != b:
                Y[a, b] = 1
                if not e._directed:
                    Y[b, a] = 1
        if not Y.any():
            raise GuessError("latentSpace needs a graph with edges")
        if model == "eigen" and directed:
            raise GuessError('latentSpace: model="eigen" is for undirected networks')
        mask = 1.0 - np.eye(n)
        held = []
        for pair in missing or []:
            ab = [gr._nodes.get(x, x) if isinstance(x, str) else x for x in pair]
            if len(ab) != 2 or any(x not in idx for x in ab):
                raise GuessError(f"latentSpace: missing= takes pairs of nodes, not {pair!r}")
            i, j = idx[ab[0]], idx[ab[1]]
            held.append((i, j))
            for u, v in ((i, j),) if directed else ((i, j), (j, i)):
                mask[u, v] = 0
                Y[u, v] = 0
        cov = covariates if isinstance(covariates, (list, tuple)) else [] if covariates is None else [covariates]
        X, names = [], []
        for c in cov:
            f = as_field(gr, c, "latentSpace covariates", (NODE,))
            v = [f.get(nd) for nd in nodes]
            if f.type in NUMERIC:
                if any(x is None for x in v):
                    raise GuessError(f"{f.name} has missing values")
                v = np.array(v, float)
                X.append(np.abs(v[:, None] - v[None]))
                names.append(f"absdiff.{f.name}")
            else:
                X.append(np.array([[float(x is not None and x == y) for y in v] for x in v]))
                names.append(f"same.{f.name}")
        X = np.array(X).reshape(len(X), n, n)
        rng = np.random.default_rng(seed)
        sel = ~np.eye(n, dtype=bool) if directed else np.triu(np.ones((n, n), bool), 1)
        sel &= mask > 0
        cv = None
        if folds:
            k = int(folds)
            dy = np.argwhere(sel)
            if not 2 <= k <= len(dy):
                raise GuessError(f"latentSpace: folds is between 2 and the number of dyads ({len(dy)})")
            crng = np.random.default_rng(seed)             # its own stream: the full fit is the same with or without folds
            dy = dy[crng.permutation(len(dy))]
            pcv = np.empty(len(dy))
            for part in np.array_split(np.arange(len(dy)), k):
                i, j = dy[part].T
                m = mask.copy()
                m[i, j] = 0
                if not directed:
                    m[j, i] = 0
                Pf = (fit_eigen(Y * m, X, dims, m, crng)[4] if model == "eigen"
                      else fit(Y * m, X, dims, directed, crng, m)[3])
                pcv[part] = Pf[i, j]
            ycv = Y[dy[:, 0], dy[:, 1]]
            cv = {"auc": auc(pcv, ycv), "folds": k,
                  "heldout": [(nodes[i], nodes[j], int(t), float(p)) for (i, j), t, p in zip(dy, ycv, pcv)]}
        if model == "eigen":
            a, b, Z, L, P, ll = fit_eigen(Y, X, dims, mask, rng)
            npar = 1 + len(b) + n * dims - dims * (dims - 1) // 2   # a rank-dims symmetric matrix
        else:
            a, b, Z, P, ll = fit(Y, X, dims, directed, rng, mask)
            npar = 1 + len(b) + n * dims - dims * (dims + 1) // 2   # minus rotation + shift
        se = ses(P, X, directed, mask)

        dyads = int(sel.sum())
        a_uc = auc(P[sel], Y[sel])
        for j in range(dims):
            fld = gr.addNodeField(f"latent{j}", DOUBLE, None)
            for i, nd in enumerate(nodes):
                fld.set(nd, float(Z[i, j]))
        grp = None
        if groups:
            grp = gmm(Z, int(groups), rng)
            fg = gr.addNodeField("latent_group", INT, None)
            for i, nd in enumerate(nodes):
                fg.set(nd, int(grp[i]))
        absent = np.argwhere(sel & (Y == 0))
        pa = P[absent[:, 0], absent[:, 1]]
        top = [(nodes[absent[o, 0]], nodes[absent[o, 1]], round(float(pa[o]), 3)) for o in np.argsort(-pa)[:10]]

        coef = {"alpha": float(a), **{nm: float(x) for nm, x in zip(names, b)}}
        print(f"latent {'eigenmodel' if model == 'eigen' else 'space model'}, {dims} dimensions, {n} nodes, "
              f"{'directed' if directed else 'undirected'}" + (f", {len(held)} dyads left out" if held else ""))
        if model == "eigen":
            print("  eigenvalues L: " + ", ".join(f"{x:.3f}" for x in L))
        for (nm, v), s in zip(coef.items(), se):
            print(f"  {nm:<20} {v:8.3f}  (se {s:.3f}, given the positions)")
        print(f"  log-likelihood {ll:.2f}, AIC {2 * npar - 2 * ll:.1f}, BIC {npar * math.log(dyads) - 2 * ll:.1f}")
        print(f"  AUC {a_uc:.3f} (1 = fitted probabilities rank every tie above every non-tie)")
        if cv:
            print(f"  cross-validated AUC {cv['auc']:.3f} ({cv['folds']} folds over {len(cv['heldout'])} dyads, "
                  "each predicted by a fit without it)")
        if top:
            print("  most likely absent ties: " + ", ".join(f"{x.name}-{y.name} {p}" for x, y, p in top[:5]))

        if layout and dims >= 2:
            from .layouts import _Layouts, auto_box
            lay = getattr(session, "_layouts", None) or _Layouts(session)
            s = lay.snap()
            ii = [idx[nd] for nd in s.nodes]
            Q = Z[ii, :2]
            span = np.ptp(Q, 0).max() or 1.0
            side = auto_box(s)
            lay.apply(s, (Q - Q.min(0)) / span * side)
        return {"coef": coef, "se": dict(zip(coef, map(float, se))), "loglik": float(ll),
                "aic": 2 * npar - 2 * ll, "bic": npar * math.log(dyads) - 2 * ll, "auc": a_uc,
                "positions": {nd: tuple(map(float, Z[i])) for i, nd in enumerate(nodes)},
                "groups": None if grp is None else {nd: int(grp[i]) for i, nd in enumerate(nodes)},
                "top": top, "eigenvalues": [float(x) for x in L] if model == "eigen" else None,
                "missing": [(nodes[i], nodes[j], float(P[i, j])) for i, j in held], "cv": cv}
