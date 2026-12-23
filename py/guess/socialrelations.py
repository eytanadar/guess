"""The social relations model (SRM) for a single round-robin group.

    socialRelations(weight, edges, covariates)   decompose every directed value
                                     into sender, receiver and relationship parts

Each ordered pair (i, j), i != j, has a value y_ij (1/0 for a tie, or the edge
weight), modelled as

    y_ij = mu + a_i + b_j + g_ij

a_i is i's sender (actor) effect, b_j is j's receiver (partner) effect and
g_ij the part unique to the relationship. The estimators are the ANOVA-style
ones of Warner, Kenny and Stoto, "A new round robin analysis of variance for
social interaction data" (JPSP 1979), as summarised in Kenny, "Interpersonal
Perception" (1994, ch. 2 and appendix). With covariates the values are first
regressed on node and dyad terms and the residuals decomposed, a two-stage
version of the additive part of Hoff's AME models (Hoff, "Dyadic data analysis
with amen", 2015), which fits both together.
"""
import math

import numpy as np

from .model import DOUBLE, EDGE, INT, NODE, Edge, GuessError, as_field

NUMERIC = (INT, DOUBLE)


def srm(Y):
    """Round-robin SRM of the n x n matrix Y (the diagonal is ignored).
    Returns mu, a (sender effects), b (receiver effects), G (relationship
    effects, 0 on the diagonal) and the variance components."""
    n = len(Y)
    if n < 4:
        raise GuessError("socialRelations needs at least 4 nodes")
    off = ~np.eye(n, dtype=bool)
    Y = np.where(off, Y, 0.0)
    row = Y.sum(1) / (n - 1)
    col = Y.sum(0) / (n - 1)
    mu = Y.sum() / (n * (n - 1))
    c1, c2, c3 = (n - 1) ** 2 / (n * (n - 2)), (n - 1) / (n * (n - 2)), (n - 1) / (n - 2)
    a = c1 * row + c2 * col - c3 * mu
    b = c1 * col + c2 * row - c3 * mu
    G = np.where(off, Y - mu - a[:, None] - b[None], 0.0)
    iu = np.triu_indices(n, 1)
    s = (G[iu] + G.T[iu]) / 2
    d = (G[iu] - G.T[iu]) / 2
    pairs = n * (n - 1) / 2
    ms_s = 2 * (s ** 2).sum() / (pairs - n)          # sum-of-dyad mean square, df (n-1)(n-2)/2 - 1
    ms_d = 2 * (d ** 2).sum() / (pairs - n + 1)      # difference mean square, df (n-1)(n-2)/2
    ms_a, ms_b, ms_ab = a @ a / (n - 1), b @ b / (n - 1), a @ b / (n - 1)
    var_g = (ms_s + ms_d) / 2
    cov_g = (ms_s - ms_d) / 2
    var_a = ms_a - ms_s / (2 * (n - 2)) - ms_d / (2 * n)
    var_b = ms_b - ms_s / (2 * (n - 2)) - ms_d / (2 * n)
    cov_ab = ms_ab - ms_s / (2 * (n - 2)) + ms_d / (2 * n)
    return mu, a, b, G, {"sender": var_a, "receiver": var_b, "relationship": var_g,
                         "sender_receiver": cov_ab, "dyadic": cov_g}


def _corr(c, v1, v2):
    return float(c / math.sqrt(v1 * v2)) if v1 > 0 and v2 > 0 else float("nan")


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    @cmd
    def socialRelations(weight=None, edges=None, covariates=None):
        """Fits Kenny's social relations model: every directed value y_ij = mean +
        sender effect of i + receiver effect of j + a relationship part. It says
        how much of the variation comes from who is sending (some people name many
        others), who is receiving (some are named by many) and the particular
        pair. Sender and receiver effects are stored in srm_sender and
        srm_receiver. Prints the variance of each part and its share of the total,
        the generalized reciprocity correlation (do people who send much also
        receive much?) and the dyadic reciprocity correlation (beyond that, is a
        pair's i->j value matched by j->i?).

        An absent edge always counts as 0, never as missing. An undirected edge
        counts in both directions. Estimates are the ANOVA ones of Warner, Kenny
        and Stoto (1979) for a single group; a variance estimate can come out
        negative, which means "about zero".

        Arguments:
            weight      edge field whose value is used, parallel edges adding up
                        (default: 1 if there is an edge i->j, 0 if not)
            edges       use only these edges, e.g. (relation == "advice"); every
                        node still takes part (default: all edges)
            covariates  node fields, e.g. [age, dept], to regress the values on
                        first, decomposing what is left: a number gives a sender
                        term, a receiver term and the absolute difference; text
                        gives "same value" (default: none)

        Example: r = socialRelations(edges=(relation == "advice"))"""
        gr = session.graph
        nodes = gr._nodes_list()
        n = len(nodes)
        idx = {nd: i for i, nd in enumerate(nodes)}
        es = gr._edges_list() if edges is None else [e for e in edges if isinstance(e, Edge)]
        wf = None if weight is None else as_field(gr, weight, "socialRelations", (EDGE,))
        Y = np.zeros((n, n))
        for e in es:
            i, j = idx[e._n1], idx[e._n2]
            if i == j:
                continue
            for x, y in ((i, j),) if e._directed else ((i, j), (j, i)):
                if wf is None:
                    Y[x, y] = 1.0                  # a tie is there or not; parallel edges don't make it 2
                else:
                    Y[x, y] += float(wf.get(e) or 0)
        if not Y.any():
            raise GuessError("socialRelations needs edges")

        cov = covariates if isinstance(covariates, (list, tuple)) else [] if covariates is None else [covariates]
        off = ~np.eye(n, dtype=bool)
        coef = {}
        if cov:
            X, names = [np.ones((n, n))], ["intercept"]
            for c in cov:
                f = as_field(gr, c, "socialRelations covariates", (NODE,))
                v = [f.get(nd) for nd in nodes]
                if f.type in NUMERIC:
                    if any(x is None for x in v):
                        raise GuessError(f"{f.name} has missing values")
                    v = np.array(v, float)
                    X += [np.repeat(v[:, None], n, 1), np.repeat(v[None], n, 0), np.abs(v[:, None] - v[None])]
                    names += [f"sender.{f.name}", f"receiver.{f.name}", f"absdiff.{f.name}"]
                else:
                    X.append(np.array([[float(x is not None and x == y) for y in v] for x in v]))
                    names.append(f"same.{f.name}")
            F = np.column_stack([x[off] for x in X])
            beta, *_ = np.linalg.lstsq(F, Y[off], rcond=None)
            if np.linalg.matrix_rank(F) < F.shape[1]:
                raise GuessError("socialRelations: a covariate is constant or a combination of the others")
            coef = {nm: float(x) for nm, x in zip(names, beta)}
            R = np.zeros((n, n))
            R[off] = Y[off] - F @ beta
            Y = R
        mu, a, b, G, v = srm(Y)

        fa = gr.addNodeField("srm_sender", DOUBLE, None)
        fb = gr.addNodeField("srm_receiver", DOUBLE, None)
        for i, nd in enumerate(nodes):
            fa.set(nd, float(a[i]))
            fb.set(nd, float(b[i]))
        parts = ("sender", "receiver", "relationship")
        tot = sum(max(v[k], 0) for k in parts)
        share = {k: float(max(v[k], 0) / tot if tot > 0 else float("nan")) for k in parts}
        r_gen = _corr(v["sender_receiver"], v["sender"], v["receiver"])
        r_dy = _corr(v["dyadic"], v["relationship"], v["relationship"])

        what = "1 per edge" if wf is None else f"weight {wf.name}"
        print(f"social relations model, {n} nodes, values = {what}, absent edge = 0"
              + (", residuals after covariates" if cov else ""))
        for nm, x in coef.items():
            print(f"  {nm:<22} {x:9.4f}")
        if not cov:
            print(f"  mean {mu:.4f}")
        for k in parts:
            print(f"  {k:<13} variance {v[k]:9.4f}  ({100 * share[k]:5.1f}% of total)")
        print(f"  generalized reciprocity (sender-receiver) r = {r_gen:.3f}  (cov {v['sender_receiver']:.4f})")
        print(f"  dyadic reciprocity (relationship)          r = {r_dy:.3f}  (cov {v['dyadic']:.4f})")
        return {"mean": float(mu), "variance": {k: float(v[k]) for k in parts}, "share": share,
                "covariance": {"sender_receiver": float(v["sender_receiver"]), "dyadic": float(v["dyadic"])},
                "reciprocity": {"generalized": r_gen, "dyadic": r_dy}, "coef": coef,
                "sender": {nd: float(a[i]) for i, nd in enumerate(nodes)},
                "receiver": {nd: float(b[i]) for i, nd in enumerate(nodes)},
                "relationship": {(nodes[i], nodes[j]): float(G[i, j])
                                 for i in range(n) for j in range(n) if i != j}}
