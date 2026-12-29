"""Missing-tie imputation for directed networks with non-respondents: people
whose own nominations (outgoing ties) were never collected, though others may
have named them.

    imputeTies(missing, respondent, method, covariates, imputations, seed, name)

Methods follow Huisman, "Imputation of missing network data: some simple
procedures" (J. Social Structure 2009) and Krause, Huisman and Snijders,
"Multiple imputation for longitudinal network data" (Italian J. Applied
Statistics 2018):

  reconstruct   i -> j when j -> i was reported (j a respondent); ties between
                two non-respondents drawn at the observed density
  symmetric     the same, but no ties between two non-respondents
  probabilistic each reverse tie kept with a chance (default: the respondents'
                reciprocity); none between two non-respondents
  preferential  i -> j at random, likelier the more j is named
                (in-degree + 1), so each non-respondent gets about the
                respondents' mean out-degree (a simplification of Huisman's,
                which draws an exact out-degree and weights by in-degree)
  model         a logistic model of tie presence fitted on the observed dyads
                (reciprocity, the target's in-degree, optional same-value /
                difference terms for node fields), then ties drawn by its
                probabilities
"""
import numpy as np

from .model import DOUBLE, INT, NODE, GuessError, as_field

METHODS = ("reconstruct", "symmetric", "probabilistic", "preferential", "model")


def _logit_fit(X, y, ridge=1e-4, iters=50):
    """Logistic regression by Newton-Raphson, a small ridge keeps it finite."""
    b = np.zeros(X.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-X @ b))
        H = X.T @ (X * (p * (1 - p))[:, None]) + ridge * np.eye(len(b))
        step = np.linalg.solve(H, X.T @ (y - p) - ridge * b)
        b += step
        if np.abs(step).max() < 1e-8:
            break
    return b


def impute_probs(Y, miss, method, cov=(), chance=None):
    """P(i -> j) for each non-respondent sender i (rows of miss), from the
    observed n x n 0/1 matrix Y (rows of non-respondents are ignored).
    Returns (P, fixed, coef): fixed marks dyads imputed for sure. chance: for
    "probabilistic", the chance of each reverse tie (default: the share of
    respondents' ties to respondents that are returned)."""
    n = len(Y)
    resp = ~miss
    Y = Y * resp[:, None]                      # non-respondents' own reports aren't data
    off = ~np.eye(n, dtype=bool)
    P = np.zeros((n, n))
    fixed = np.zeros((n, n), bool)
    coef = None
    obs = off & resp[:, None]                  # dyads whose tie we saw (or saw absent)
    dens = Y[obs].mean() if obs.any() else 0.0
    if method in ("reconstruct", "symmetric"):
        fixed = miss[:, None] & resp[None, :] & (Y.T > 0)
        if method == "reconstruct":
            P[miss[:, None] & miss[None, :] & off] = dens
    elif method == "probabilistic":
        if chance is None:
            R = Y[np.ix_(resp, resp)]
            chance = (R * R.T).sum() / R.sum() if R.sum() else 0.0
        P[miss[:, None] & resp[None, :] & (Y.T > 0)] = float(chance)
    elif method == "preferential":
        w = Y.sum(0) + 1.0
        m = Y[resp].sum(1).mean() if resp.any() else 0.0
        for i in np.flatnonzero(miss):
            wi = w * off[i]
            P[i] = np.minimum(1.0, m * wi / wi.sum())
    elif method == "model":
        indeg = Y.sum(0)
        feats = lambda I, J, own: np.column_stack(  # noqa: E731
            [np.ones(len(I)), Y[J, I], miss[J].astype(float), np.log1p(indeg[J] - own)]
            + [c[I, J] for c in cov])
        I, J = np.nonzero(obs)
        X = feats(I, J, Y[I, J])                # leave the dyad's own tie out of j's in-degree
        coef = _logit_fit(X, Y[I, J])
        I, J = np.nonzero(miss[:, None] & off)
        P[I, J] = 1 / (1 + np.exp(-feats(I, J, 0) @ coef))
    return P, fixed, coef


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    @cmd
    def imputeTies(missing=None, respondent="respondent", method="reconstruct", covariates=None,
                   imputations=1, seed=0, name="imputed", chance=None):
        """imputeTies() fills in the outgoing ties of non-respondents in a
        directed network: people who were named by others but never filled in
        the survey themselves. Leaving their ties out makes them look like
        isolates who name nobody; imputing guesses them. Any outgoing ties
        non-respondents already have are left alone and not used. Returns the
        new edges; one undo step.

        Arguments:
            missing      the non-respondents, a node or list of nodes
                         (default: the nodes whose respondent field is false)
            respondent   the node field that is true for people who answered
            method       "reconstruct" adds i -> j wherever j named i, on the
                         idea that ties are mostly mutual; ties between two
                         non-respondents are drawn at the observed density.
                         "symmetric" is the same with no ties between two
                         non-respondents. "probabilistic" keeps each such
                         reverse tie with a chance (chance=, default the
                         respondents' reciprocity), none between two
                         non-respondents.
                         "preferential" draws ties to popular people: j is
                         picked with chance proportional to its in-degree + 1,
                         about as many ties per person as the respondents
                         report. "model" fits a logistic model on the dyads
                         that were observed, tie ~ reciprocity + log(1 +
                         target's in-degree) (+ covariates), prints its
                         coefficients and draws ties by its probabilities
                         (Huisman 2009; Krause, Huisman and Snijders 2018)
            covariates   for method="model", node fields to add to the model:
                         same value for text, absolute difference for numbers
            imputations  how many times to draw: with more than 1, keeps the
                         ties drawn in at least half of them, with the name
                         field the share of draws that had the tie
            seed         random seed, to fix the draws
            name         the edge field set to 1 on new edges and 0 on
                         observed ones, so colorize(imputed) shows them and
                         remove(imputed > 0) takes them out
            chance       for method="probabilistic", the chance each reverse
                         tie is kept (default: the share of ties among
                         respondents that are returned, as reciprocity())

        Example: imputeTies(method="model", covariates=[dept])"""
        gr = session.graph
        if method not in METHODS:
            raise GuessError(f"imputeTies: method is one of {', '.join(repr(m) for m in METHODS)}")
        nodes = gr._nodes_list()
        n = len(nodes)
        idx = {v: i for i, v in enumerate(nodes)}
        edges = gr._edges_list()
        if any(not e._directed for e in edges):
            # shortcut: directed only; in an undirected survey a non-respondent's ties are already seen from the other end
            raise GuessError("imputeTies needs a directed network")
        miss = np.zeros(n, bool)
        if missing is not None:
            for v in (missing if isinstance(missing, (list, tuple, set)) else [missing]):
                miss[idx[gr._resolve(v)]] = True
        else:
            f = as_field(gr, respondent, "imputeTies respondent=", (NODE,))
            miss[:] = [not f.get(v) for v in nodes]
        if not miss.any():
            raise GuessError("imputeTies: no non-respondents (give missing= or set a respondent field)")
        if miss.all():
            raise GuessError("imputeTies: every node is a non-respondent; nothing to learn from")
        Y = np.zeros((n, n))
        for e in edges:
            Y[idx[e._n1], idx[e._n2]] = 1
        cov = []
        if method == "model":
            for c in covariates if isinstance(covariates, (list, tuple)) else [] if covariates is None else [covariates]:
                f = as_field(gr, c, "imputeTies covariates", (NODE,))
                v = [f.get(x) for x in nodes]
                if f.type in (INT, DOUBLE):
                    v = np.array([np.nan if x is None else x for x in v], float)
                    cov.append((f"absdiff.{f.name}", np.nan_to_num(np.abs(v[:, None] - v[None]))))
                else:
                    cov.append((f"same.{f.name}", np.array([[float(x is not None and x == y) for y in v] for x in v])))
        if chance is not None and not 0 <= float(chance) <= 1:
            raise GuessError("imputeTies: chance should be between 0 and 1")
        P, fixed, coef = impute_probs(Y, miss, method, [c for _, c in cov], chance)
        if coef is not None:
            labels = ["intercept", "reciprocity", "target missing", "log(1+indegree)"] + [k for k, _ in cov]
            print("model: " + ", ".join(f"{k} {b:+.2f}" for k, b in zip(labels, coef)))
        k = max(1, int(imputations))
        rng = np.random.default_rng(seed)
        share = np.mean([(rng.random((n, n)) < P) | fixed for _ in range(k)], axis=0)
        share[Y > 0] = 0                       # never duplicate a tie that is there
        add = np.argwhere(share >= 0.5) if k > 1 else np.argwhere(share > 0)
        fld = gr.addEdgeField(str(getattr(name, "name", name)), DOUBLE, 0.0)
        new = [gr.addEdge(nodes[i], nodes[j], True) for i, j in add.tolist()]
        for e, (i, j) in zip(new, add.tolist()):
            fld.set(e, float(share[i, j]))
        print(f"imputed {len(new)} ties for {int(miss.sum())} non-respondents (method={method!r})")
        return new
