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


def fit(Y, X, d, directed, rng):
    """MLE of (alpha, beta, Z). Y: n x n 0/1, X: (k, n, n) covariates.
    Returns alpha, beta, Z (centred), P (fitted probabilities), log-likelihood."""
    n, k = len(Y), len(X)
    mask = 1.0 - np.eye(n)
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


def ses(P, X, directed):
    """Standard errors of alpha, beta from the observed information, holding Z fixed."""
    n = len(P)
    sel = ~np.eye(n, dtype=bool) if directed else np.triu(np.ones((n, n), bool), 1)
    V = P[sel] * (1 - P[sel])
    F = np.column_stack([np.ones(V.size)] + [x[sel] for x in X])
    try:
        return np.sqrt(np.diag(np.linalg.inv(F.T @ (F * V[:, None]))))
    except np.linalg.LinAlgError:
        return np.full(F.shape[1], np.nan)


def auc(score, y):
    """Probability a random tie scores above a random non-tie (ties count half)."""
    order = np.argsort(score, kind="mergesort")
    s = score[order]
    ranks = np.empty(len(s))
    i = 0
    while i < len(s):                       # average ranks over ties in score
        j = i
        while j + 1 < len(s) and s[j + 1] == s[i]:
            j += 1
        ranks[i:j + 1] = (i + j) / 2 + 1
        i = j + 1
    r = np.empty(len(s))
    r[order] = ranks
    pos = y.sum()
    neg = len(y) - pos
    if not pos or not neg:
        return float("nan")
    return float((r[y == 1].sum() - pos * (pos + 1) / 2) / (pos * neg))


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
    def latentSpace(dims=2, covariates=None, groups=None, layout=True, seed=0):
        """Fits Hoff, Raftery and Handcock's latent space model: every node gets a
        position in an unseen "social space", and the chance of a tie falls with
        distance, logit P(tie) = alpha - |z_i - z_j|. Positions are stored in
        latent0, latent1 (one field per dimension). Prints alpha, the
        log-likelihood, AIC/BIC and the AUC (how well the fitted probabilities
        separate ties from non-ties), and the absent ties the model finds most
        likely. Positions are identified only up to rotation, reflection and
        shift; they are centred at 0.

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

        Example: r = latentSpace(covariates=[gender], groups=2)"""
        gr = session.graph
        nodes = gr._nodes_list()
        n = len(nodes)
        dims = int(dims)
        if n < 3 or dims < 1:
            raise GuessError("latentSpace needs at least 3 nodes and dims >= 1")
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
        a, b, Z, P, ll = fit(Y, X, dims, directed, rng)
        se = ses(P, X, directed)

        sel = ~np.eye(n, dtype=bool) if directed else np.triu(np.ones((n, n), bool), 1)
        dyads = int(sel.sum())
        npar = 1 + len(b) + n * dims - dims * (dims + 1) // 2   # minus rotation + shift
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
        print(f"latent space model, {dims} dimensions, {n} nodes, {'directed' if directed else 'undirected'}")
        for (nm, v), s in zip(coef.items(), se):
            print(f"  {nm:<20} {v:8.3f}  (se {s:.3f}, given the positions)")
        print(f"  log-likelihood {ll:.2f}, AIC {2 * npar - 2 * ll:.1f}, BIC {npar * math.log(dyads) - 2 * ll:.1f}")
        print(f"  AUC {a_uc:.3f} (1 = fitted probabilities rank every tie above every non-tie)")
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
                "top": top}
