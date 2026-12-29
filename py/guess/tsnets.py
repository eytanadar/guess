"""Networks from repeated measures (experience sampling), the time-series
companion of varnets.py, written from the published methods:

    makeFromTimeSeries(file)                 one person: graphicalVAR, a lag-1 vector
                                             autoregression with L1 penalties on the
                                             temporal coefficients and on the residual
                                             precision, both chosen by EBIC (Rothman,
                                             Levina & Zhu 2010; Wild et al. 2010;
                                             Epskamp, Waldorp, Mottus & Borsboom 2018)
    makeFromTimeSeries(file, id="id",        many people: the two-step multilevel VAR
                       method="mlVAR")       (Bringmann et al. 2013; Epskamp et al. 2018),
                                             fixed effects only

numpy only; the graphical lasso and EBIC come from varnets.
"""
import math

import numpy as np

from .model import DOUBLE, GuessError
from .varnets import binned, ebic_glasso, entropy, glasso, matrix, norm_cdf, read_table, refit_ggm, to_pcor

METHODS = ("graphicalVAR", "mlVAR", "granger", "cgranger", "lagged", "lasso", "te", "mle", "tap")


def lag_pairs(ids, days, beeps, ok):
    """(previous, current) row indices of consecutive measurements: same
    person, same day, and the next beep number when beeps are given (the next
    row otherwise). Rows where ok is False (a blank) are in no pair, so a
    missed beep breaks the chain instead of joining its neighbours."""
    prev, cur = [], []
    for t in range(1, len(ok)):
        if not (ok[t] and ok[t - 1]) or ids[t] != ids[t - 1] or days[t] != days[t - 1]:
            continue
        if beeps is not None and beeps[t] != beeps[t - 1] + 1:
            continue
        prev.append(t - 1)
        cur.append(t)
    return np.array(prev, dtype=int), np.array(cur, dtype=int)


def mrce(X, Y, lam_b, lam_k, iters=100, tol=1e-4):
    """Multivariate regression with covariance estimation (Rothman, Levina &
    Zhu 2010): B and K minimizing -log det K + tr(S(B) K) + lam_b |B| +
    lam_k |K off the diagonal|, S(B) = (Y - XB)'(Y - XB)/n, by alternating a
    proximal-gradient lasso step for B with a graphical lasso for K. lam_k
    is an array: one fit per value, solved together. B[j, i] is the effect
    of column j of X on column i of Y. Returns (B, K, S) stacks."""
    n, p = X.shape
    L = len(lam_k)
    XtX, XtY = X.T @ X / n, X.T @ Y / n
    top = np.linalg.eigvalsh(XtX)[-1]
    B, K = np.zeros((L, p, p)), np.broadcast_to(np.eye(p), (L, p, p)).copy()
    start = None
    for _ in range(iters):
        B_old = B
        step = 1 / (2 * top * np.linalg.eigvalsh(K)[:, -1])[:, None, None]
        V, Bk, t = B.copy(), B.copy(), 1.0               # FISTA on tr(S(B)K) + lam_b|B|
        for _ in range(300):
            W = V - step * 2 * (XtX @ V - XtY) @ K
            Bn = np.sign(W) * np.maximum(np.abs(W) - step * lam_b, 0)
            tn = (1 + math.sqrt(1 + 4 * t * t)) / 2
            V = Bn + (t - 1) / tn * (Bn - Bk)
            moved = np.abs(Bn - Bk).max()
            Bk, t = Bn, tn
            if moved < tol / 10:
                break
        B = Bk
        R = Y[None] - X[None] @ B
        S = np.swapaxes(R, 1, 2) @ R / n
        K, start = glasso(S, lam_k[:, None, None], start)
        if np.abs(B - B_old).max() < tol:
            break
    return B, K, S


def graphical_var(X, Y, gamma=0.5, nlambda=50, ratio=0.05):
    """graphicalVAR: mrce over a grid of lam_b x lam_k (log-spaced from the
    smallest giving no edges down to ratio of it), keeping the fit with the
    lowest extended BIC, -2 log-likelihood + E log n + 4 gamma E log 2p with E
    the nonzero temporal coefficients plus contemporaneous edges, the
    likelihood that of K refitted without the penalty on its chosen zeros
    (as R's graphicalVAR, whose lam_b is half of ours).
    X, Y are standardized lagged and current values. Returns (B, K)."""
    n, p = X.shape
    S0 = Y.T @ Y / n
    b_top = 2 * np.abs(X.T @ Y / n @ np.linalg.inv(S0)).max()
    k_top = np.abs(np.corrcoef(Y, rowvar=False) - np.eye(p)).max()
    lam_k = np.exp(np.linspace(math.log(k_top), math.log(k_top * ratio), nlambda))
    best = (np.inf, None, None)
    for lb in np.exp(np.linspace(math.log(b_top), math.log(b_top * ratio), nlambda)):
        B, K, S = mrce(X, Y, lb, lam_k)
        Kr = refit_ggm(S, K != 0)[0]
        sign, logdet = np.linalg.slogdet(Kr)
        E = (np.triu(K, 1) != 0).sum(axis=(1, 2)) + (B != 0).sum(axis=(1, 2))
        e = -n * (logdet - np.trace(S @ Kr, axis1=1, axis2=2)) + E * (math.log(n) + 4 * gamma * math.log(2 * p))
        e = np.where(sign > 0, e, np.inf)
        i = int(np.argmin(e))
        if e[i] < best[0]:
            best = (e[i], B[i], K[i])
    if best[1] is None:
        raise GuessError("graphicalVAR found no positive-definite fit")
    return best[1], best[2]


def pdc(B, K):
    """Partial directed correlations (Wild et al. 2010): PDC[j, i] =
    B[j, i] / sqrt(Sigma_ii K_jj + B[j, i]^2), Sigma the residual covariance."""
    sig = np.diag(np.linalg.inv(K))
    return B / np.sqrt(np.outer(np.diag(K), sig) + B * B)


def pooled_var(X, Y, groups):
    """Node-wise OLS of Y on X pooled over people, with standard errors
    clustered by person (robust to effects that differ between people).
    Returns (B, two-sided p values, residuals); B[j, i] is j -> i."""
    XtXi = np.linalg.inv(X.T @ X)
    B = XtXi @ X.T @ Y
    E = Y - X @ B
    P = np.zeros_like(B)
    for i in range(Y.shape[1]):
        G = np.array([X[groups == g].T @ E[groups == g, i] for g in np.unique(groups)])
        se = np.sqrt(np.diag(XtXi @ (G.T @ G) @ XtXi))
        P[:, i] = 2 * (1 - norm_cdf(np.abs(B[:, i]) / se))
    return B, P, E


def granger(X, Y):
    """Pairwise Granger scores S[j, i] = log(s_own / s_both): s_own the
    residual sd of Y[:, i] regressed on 1 and X[:, i], s_both with X[:, j]
    added (netrd's GrangerCausality at lag 1)."""
    n, p = X.shape
    S = np.zeros((p, p))
    for i in range(p):
        D = np.column_stack([np.ones(n), X[:, i]])
        hat = D @ np.linalg.pinv(D)
        r = Y[:, i] - hat @ Y[:, i]                   # own residuals
        R = X - hat @ X                               # the others' pasts, with i's own past taken out
        rr = (R * R).sum(0)
        drop = np.where(rr > 1e-12, (R.T @ r) ** 2 / np.where(rr > 1e-12, rr, 1), 0)
        S[:, i] = 0.5 * np.log(r @ r / np.maximum(r @ r - drop, 1e-300))
        S[i, i] = 0
    return S


def conditional_granger(X, Y):
    """Conditional Granger scores S[j, i] = log(s_without_j / s_all): s_all the
    residual sd of Y[:, i] regressed on 1 and every column of X, s_without_j
    the same with X[:, j] left out. The drop in the residual sum of squares
    from leaving j out is B[j, i]^2 / inv(D'D)[j, j], so one fit per target."""
    n, p = X.shape
    D = np.column_stack([np.ones(n), X])
    G = np.linalg.pinv(D.T @ D)
    B = G @ D.T @ Y
    rss = np.maximum(((Y - D @ B) ** 2).sum(0), 1e-300)
    diag = np.diag(G)[1:, None]
    drop = np.where(diag > 1e-12, B[1:] ** 2 / np.where(diag > 1e-12, diag, 1), 0)
    S = 0.5 * np.log((rss + drop) / rss)
    np.fill_diagonal(S, 0)
    return S


def lagged_correlation(X, Y):
    """S[j, i] = corr(X[:, j], Y[:, i]): a's value with b's next one (0 for a
    constant column)."""
    Xc, Yc = X - X.mean(0), Y - Y.mean(0)
    sx, sy = np.sqrt((Xc * Xc).sum(0)), np.sqrt((Yc * Yc).sum(0))
    S = (Xc.T @ Yc) / np.where(sx > 0, sx, np.inf)[:, None] / np.where(sy > 0, sy, np.inf)[None]
    np.fill_diagonal(S, 0)
    return S


def lasso_cd(G, c, lam, B=None, iters=1000, tol=1e-6):
    """Coordinate descent for every target at once: column i of B minimizes
    b'Gb/2 - c_i'b + lam_i |b|, G = X'X/n and c = X'Y/n of centred data
    (scikit-learn's Lasso objective, (1/2n)|y - Xb|^2 + lam |b|)."""
    p = G.shape[0]
    B = np.zeros(c.shape) if B is None else B.copy()
    d = np.diag(G)
    for _ in range(iters):
        moved = 0.0
        for j in range(p):
            if d[j] <= 0:
                continue
            r = c[j] - G[j] @ B + d[j] * B[j]
            new = np.sign(r) * np.maximum(np.abs(r) - lam, 0) / d[j]
            moved = max(moved, float(np.abs(new - B[j]).max()))
            B[j] = new
        if moved < tol:
            break
    return B


def neighbourhood_lasso(X, Y, train, ratio=1e-3, nlambda=20):
    """L1 neighbourhood selection on transitions: each column of Y regressed
    on every column of X (standardized) by the lasso, the penalty picked from
    nlambda values (from the smallest giving no coefficients down to ratio of
    it) by the squared error on the rows not in `train` (fitted on train),
    then refitted on every row. Returns B, B[j, i] the effect of j on i."""
    def moments(Xs, Ys):
        Xc = Xs - Xs.mean(0)
        sd = Xc.std(0)
        Xc = Xc / np.where(sd > 0, sd, 1)
        return Xc, Ys - Ys.mean(0), sd

    Xt, Yt, _ = moments(X[train], Y[train])
    Xv, Yv = X[~train], Y[~train]
    mu, sd = X[train].mean(0), X[train].std(0)
    Xv = (Xv - mu) / np.where(sd > 0, sd, 1)
    n = len(Xt)
    G, c = Xt.T @ Xt / n, Xt.T @ Yt / n
    top = np.abs(c).max(0)
    grid = np.exp(np.linspace(0, math.log(ratio), nlambda))
    best, pick, B = np.full(Y.shape[1], np.inf), top.copy(), None
    for r in grid:
        B = lasso_cd(G, c, top * r, B)
        err = ((Yv - Y[train].mean(0) - Xv @ B) ** 2).mean(0)
        better = err < best
        best, pick = np.where(better, err, best), np.where(better, top * r, pick)
    Xa, Ya, _ = moments(X, Y)
    n = len(Xa)
    return lasso_cd(Xa.T @ Xa / n, Xa.T @ Ya / n, pick)


def transfer_entropy(X, Y, bins=2):
    """T[j, i] = H(Y_i | X_i) - H(Y_i | X_i, X_j) in nats, every column cut
    into `bins` equal-width bins (netrd's NaiveTransferEntropy, lag 1)."""
    p = X.shape[1]
    Xc = [binned(X[:, j], bins) for j in range(p)]
    Yc = [binned(Y[:, j], bins) for j in range(p)]
    T = np.zeros((p, p))
    for i in range(p):
        own = entropy(Yc[i], Xc[i]) - entropy(Xc[i])
        for j in range(p):
            if j != i:
                T[j, i] = own - entropy(Yc[i], Xc[i], Xc[j]) + entropy(Xc[i], Xc[j])
    return T


def kinetic_mle(X, Y, iters=10000):
    """Kinetic Ising couplings by gradient ascent of the likelihood of
    Y given X (+1/-1 states), rate 1/(n+1), each node stopping when its mean
    squared error stops falling (netrd's MaximumLikelihoodEstimation).
    W[j, i] is j's coupling to i."""
    n, p = X.shape
    rate = 1 / (n + 1)
    W, cost, on = np.zeros((p, p)), np.full(p, np.inf), np.arange(p)
    for _ in range(iters):
        W[:, on] += rate * X.T @ (Y[:, on] - np.tanh(X @ W[:, on]))
        c = ((Y[:, on] - np.tanh(X @ W[:, on])) ** 2).mean(0)
        stop = c >= cost[on]
        cost[on] = c
        on = on[~stop]
        if not len(on):
            break
    return W


def kinetic_tap(Z, X, Y):
    """Kinetic Ising couplings by the Thouless-Anderson-Palmer mean-field
    inversion (Roudi & Hertz 2011; netrd's ThoulessAndersonPalmer): Z every
    state, X and Y the lagged pairs. W[j, i] is j's coupling to i."""
    m = Z.mean(0)
    C = np.cov(Z, rowvar=False, bias=True)
    D = (Y - Y.mean(0)).T @ (X - X.mean(0)) / len(X)       # D[i, j] = cov(s_i(t + 1), s_j(t))
    B = D @ np.linalg.inv(C)
    a = 1 - m * m
    nmf = B / a[:, None]
    temp = a * (nmf ** 2 @ a)
    F = np.arange(0, 1 / 3, 0.001)
    hit = F[None] * (1 - F[None]) ** 2 - temp[:, None] >= 0
    f = np.where(hit.any(1), F[hit.argmax(1)], F[-1])
    return (B / (a * (1 - f))[:, None]).T


def correlation(M):
    return np.corrcoef(M, rowvar=False)


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def build(title, use, means, edges, directed, fields, place, nodefields=None):
        """A new graph tab of the variables and edges [(i, j, {field: value})]."""
        from .builders import _ident
        if not session.graph._nodes_list() and title not in session.ns["graphNames"]():
            session.ns["renameGraph"](title)            # an empty first tab: use it
        else:
            session.ns["newGraph"](title)
        gr = session.graph
        for f in ("weight",) + fields:
            if f not in gr.edge_schema:
                gr.addEdgeField(f, DOUBLE, 1.0 if f == "weight" else 0.0)
        gr.addNodeField("mean", DOUBLE, 0.0)
        for f in nodefields or {}:
            gr.addNodeField(f, DOUBLE, 0.0)
        names = []
        for j, c in enumerate(use):
            nd = gr.addNode(_ident(c))
            nd.label, nd.mean = c, float(means[j])
            for f, v in (nodefields or {}).items():
                setattr(nd, f, float(v[j]))
            names.append(nd._name)
        add = gr.addDirectedEdge if directed else gr.addUndirectedEdge
        for i, j, attrs in edges:
            add(names[i], names[j], **attrs)
        if place:                                       # same positions in every tab
            for nd in gr._nodes_list():
                nd.x, nd.y = place[nd._name]
        else:
            session.ns["frLayout"]()
            place.update({nd._name: (nd.x, nd.y) for nd in gr._nodes_list()})
        session.scene()
        return session.workspaces["current"]

    def undirected(P, field="pcor"):
        a, b = np.nonzero(np.triu(P != 0, 1))
        return [(i, j, {"weight": float(abs(P[i, j])), field: float(P[i, j])}) for i, j in zip(a, b)]

    @cmd
    def makeFromTimeSeries(filename, columns=None, id=None, day=None, beep=None, method="graphicalVAR",  # noqa: A002
                           gamma=0.5, person=None, alpha=0.05):
        """Builds the networks psychologists draw from experience sampling, where
        people answer the same short questions several times a day. The file has
        one row per measurement in time order: one numeric column per item, and
        optionally a person column, a day column and a beep number within the
        day. Rows follow on only within a day, and with beep only when the beep
        numbers are consecutive, so nights and missed beeps (blank answers) are
        never treated as one step.
        It opens new graphs (use(name) switches between them; the nodes sit in
        the same places in each):
          "temporal"         directed: an edge a -> b when a at one beep
                             predicts b at the next, with every item's
                             previous value held fixed. Edges get beta (the
                             signed coefficient, in standard deviations) and
                             weight (its size); nodes get autoregression (how
                             much an item carries over to the next beep).
          "contemporaneous"  undirected partial correlations of what the
                             temporal model didn't predict: items that move
                             together within the same beep. Edges get pcor
                             and weight.
          "between"          (mlVAR only) partial correlations of the
                             people's average answers: who is sadder on
                             average is also more tired on average.

        Arguments:
            filename  the table to read (CSV)
            columns   the item columns (default: every numeric column but the
                      id, day and beep columns)
            id        the column naming each person (required for "mlVAR")
            day       the column of days
            beep      the column numbering the beeps within a day
            method    "granger", "cgranger", "lagged", "lasso", "te", "mle"
                      and "tap" score every ordered pair a -> b, opening one
                      directed graph named after the method whose edges get
                      score (how much a's last value helps predict b's next)
                      and weight (its size); rank them rather than read them
                      as tests. "granger": log of how much a's past shrinks
                      the residual sd of b given b's own past (lag-1
                      regressions). "cgranger" (conditional Granger): the
                      same, given every item's past, so a common driver
                      doesn't link the items it drives. "lagged": the
                      correlation of a with b's next value. "lasso" (L1
                      neighbourhood selection): each item's next value
                      regressed on every item's value by the lasso, the
                      penalty chosen by the error on the last 30% of each
                      run (each day), then refitted on all of it; score is
                      the coefficient on standardized values and only
                      nonzero ones become edges. "te": transfer
                      entropy in nats, the same question in information
                      terms, each item cut into two equal-width bins. "mle"
                      and "tap" are for +1/-1 states (spins, votes): the
                      couplings of a kinetic Ising model, by maximum
                      likelihood (gradient ascent) or by the
                      Thouless-Anderson-Palmer mean-field formula (fast).
                      "graphicalVAR" is for one person: a lag-1 vector
                      autoregression on standardized items, with lasso penalties
                      on the temporal coefficients and on the contemporaneous
                      partial correlations, both chosen by the extended BIC;
                      temporal edges also get pdc, the partial directed
                      correlation. "mlVAR" is for many people: each person's
                      items are centered on their own means, each item at a beep
                      is regressed on all items at the previous beep, pooled over
                      people, and a temporal edge is kept when its p value
                      (standard errors clustered by person) is below alpha; edges
                      get p. The contemporaneous network is the EBIC graphical
                      lasso of the residuals and the between network that of the
                      person means. This estimates the average (fixed) effects
                      only: how much the effects vary from person to person
                      (random effects) is not estimated, and so neither are
                      personal networks
            gamma     the extended BIC's extra penalty, for the lasso choices of
                      both methods; higher keeps fewer edges (default 0.5)
            person    for "graphicalVAR" with an id column: which person's rows to
                      use
            alpha     for "mlVAR": the p value below which a temporal edge is kept
                      (default 0.05)

        Example: makeFromTimeSeries("diary.csv", day="day", beep="beep") or
        makeFromTimeSeries("esm.csv", id="id", day="day", beep="beep",
        method="mlVAR") or makeFromTimeSeries("spins.csv", method="granger") or
        makeFromTimeSeries("runs.csv", day="run", beep="step", method="lasso")"""
        if method not in METHODS:
            raise GuessError(f"method should be one of {', '.join(METHODS)}")
        gamma = float(gamma)
        cols, rows, use = read_table(filename, id, columns)
        for c in (day, beep):
            if c is not None and c not in cols:
                raise GuessError(f"no column {c!r} (columns: {', '.join(cols)})")
        if columns is None:
            use = [c for c in use if c not in (day, beep)]
        if len(use) < 2:
            raise GuessError("need at least two numeric item columns")
        ids = [r[id] for r in rows] if id else [None] * len(rows)
        if method == "graphicalVAR" and len(set(ids)) > 1:
            if person is None:
                raise GuessError(f"graphicalVAR is for one person; person= picks one of {len(set(ids))} "
                                 f"(e.g. person={ids[0]!r}), or use method=\"mlVAR\"")
            rows = [r for r in rows if r[id] == str(person)]
            if not rows:
                raise GuessError(f"no rows with {id} = {person!r}")
            ids = [None] * len(rows)
        if method == "mlVAR" and id is None:
            raise GuessError('method="mlVAR" needs id= the column naming each person')
        days = [r[day] for r in rows] if day else [None] * len(rows)
        try:
            beeps = [float(r[beep]) for r in rows] if beep else None
        except ValueError:
            raise GuessError(f"the {beep} column should be beep numbers") from None
        D = matrix(rows, use)
        ok = ~np.isnan(D).any(1)
        prev, cur = lag_pairs(ids, days, beeps, ok)
        p = len(use)
        if len(cur) < 2 * p + 2:
            raise GuessError(f"{len(cur)} consecutive pairs of measurements is too few for {p} items")
        means = np.nanmean(D, axis=0)
        place = {}
        made = []
        if method not in ("graphicalVAR", "mlVAR"):
            X, Y = D[prev], D[cur]
            if method in ("mle", "tap") and not np.isin(D[ok], (-1, 1)).all():
                raise GuessError(f'method="{method}" needs +1/-1 states')
            if method == "lasso":
                runs = {}                               # the first 70% of each run's steps fit, the rest choose the penalty
                for k, t in enumerate(cur):
                    runs.setdefault((ids[t], days[t]), []).append(k)
                train = np.zeros(len(cur), bool)
                for ks in runs.values():
                    train[ks[:max(1, int(0.7 * len(ks)))]] = True
                if train.all():
                    raise GuessError('method="lasso" needs runs of at least two steps (it holds out the last 30%)')
                S = neighbourhood_lasso(X, Y, train)
            else:
                S = {"granger": granger, "cgranger": conditional_granger, "lagged": lagged_correlation,
                     "te": transfer_entropy, "mle": kinetic_mle}.get(method, lambda X, Y: kinetic_tap(D[ok], X, Y))(X, Y)
            edges = [(j, i, {"weight": float(abs(S[j, i])), "score": float(S[j, i])})
                     for j in range(p) for i in range(p) if i != j and (method != "lasso" or S[j, i] != 0)]
            made.append(build(method, use, means, edges, True, ("score",), place))
            session.ns["use"](made[0])
            print(f"{p} items, {len(cur)} consecutive pairs ({method}): '{made[0]}' {len(edges)} edges")
            return
        if method == "graphicalVAR":
            Z = (D - D[ok].mean(0)) / D[ok].std(0)
            X, Y = Z[prev] - Z[prev].mean(0), Z[cur] - Z[cur].mean(0)
            B, K = graphical_var(X, Y, gamma)
            Pd, Pc = pdc(B, K), to_pcor(K)
            temporal = [(j, i, {"weight": float(abs(B[j, i])), "beta": float(B[j, i]), "pdc": float(Pd[j, i])})
                        for j, i in zip(*np.nonzero(B)) if i != j]
            made.append(build("temporal", use, means, temporal, True, ("beta", "pdc"), place,
                              {"autoregression": np.diag(B)}))
            made.append(build("contemporaneous", use, means, undirected(Pc), False, ("pcor",), place))
            n_t = len(temporal)
        else:
            groups = np.array(ids)
            W = D.copy()                                # within-person centered and scaled
            for g in np.unique(groups):
                m = groups == g
                W[m] -= np.nanmean(D[m], axis=0)
            W /= np.nanstd(W[ok], axis=0)
            X, Y = W[prev], W[cur]
            B, Pv, E = pooled_var(X, Y, groups[cur])
            keep = Pv < float(alpha)
            temporal = [(j, i, {"weight": float(abs(B[j, i])), "beta": float(B[j, i]), "p": float(Pv[j, i])})
                        for j, i in zip(*np.nonzero(keep)) if i != j]
            made.append(build("temporal", use, means, temporal, True, ("beta", "p"), place,
                              {"autoregression": np.where(np.diag(keep), np.diag(B), 0.0)}))
            Pc = ebic_glasso(correlation(E), len(E), gamma)[0]
            made.append(build("contemporaneous", use, means, undirected(Pc), False, ("pcor",), place))
            pm = np.array([np.nanmean(D[(groups == g) & ok], axis=0) for g in np.unique(groups)])
            if len(pm) < p + 2:
                print(f"only {len(pm)} people: too few for a between-person network of {p} items")
                Pb = None
            else:
                Pb = ebic_glasso(correlation(pm), len(pm), gamma)[0]
                made.append(build("between", use, means, undirected(Pb), False, ("pcor",), place))
            n_t = len(temporal)
        session.ns["use"](made[0])
        print(f"{p} items, {len(cur)} consecutive pairs ({method}, gamma {gamma}): "
              f"'{made[0]}' {n_t} edges, '{made[1]}' {len(undirected(Pc))} edges"
              + (f", '{made[2]}' {len(undirected(Pb))} edges" if len(made) > 2 else ""))

    @cmd
    def voterLikelihood(filename, noise=0.05):
        """How probable a voter-model time series is if the current graph is the
        network it ran on: the log-likelihood log P(data | graph). Each step every
        node copies the state a random neighbour had at the step before, or with
        probability noise picks +1 or -1 at random, so a node goes to +1 with
        probability (1 - noise) f + noise / 2, f the share of its neighbours at
        +1. Compare candidate networks on the same data: the higher (closer to 0)
        is the more likely. Columns are matched to node names or labels; one row
        per step, values +1 and -1.

        Arguments:
            filename  the time series (CSV), one row per step, one column per node
            noise     the chance a node ignores its neighbours

        Example: voterLikelihood("voter.csv", noise=0.05)"""
        from .builders import _ident
        _, rows, use = read_table(filename)
        gr = session.graph
        nodes = {}
        for nd in gr._nodes_list():
            nodes.setdefault(str(nd.label), nd._name)
            nodes[nd._name] = nd._name
        missing = [c for c in use if c not in nodes and _ident(c) not in nodes]
        if missing:
            raise GuessError(f"no node for column{'s' if len(missing) > 1 else ''} {', '.join(missing[:5])}")
        idx = {nodes.get(c, nodes.get(_ident(c))): k for k, c in enumerate(use)}
        A = np.zeros((len(use), len(use)))
        for e in gr._edges_list():               # shortcut: edges count both ways, unweighted; fine for undirected graphs
            i, j = idx.get(e._n1._name), idx.get(e._n2._name)
            if i is not None and j is not None and i != j:
                A[i, j] = A[j, i] = 1
        S = matrix(rows, use) == 1
        deg = A.sum(1, keepdims=True)
        f = np.where(deg > 0, A @ S[:-1].T / np.maximum(deg, 1), 0.5)   # a node with no neighbours: a coin flip
        up = (1 - float(noise)) * f + float(noise) / 2
        P = np.where(S[1:].T, up, 1 - up)
        ll = float(np.log(np.maximum(P, 1e-300)).sum())
        print(f"log-likelihood {ll:.1f} ({len(use)} nodes, {len(rows) - 1} steps, noise {noise})")
        return ll
