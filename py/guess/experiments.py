"""Networked experiments (Aronow and Samii 2017, "Estimating average causal
effects under general interference"; Kolaczyk and Csárdi, chapter 10). A
node's exposure is its own treatment crossed with whether its neighbors are
treated: c11 (treated, a treated neighbor), c10 (treated, none), c01 (not
treated, a treated neighbor), c00 (neither).

    exposureClasses(treated)                each node's exposure class
    exposureProbabilities(4)                its chances under the design, by simulation
    exposureEffects(outcome, treated, p)    Horvitz-Thompson and Hájek effects with standard errors
"""
import numpy as np

from .model import DOUBLE, STRING, Field, GSet, GuessError, Node, elements_of

CLASSES = ("c11", "c10", "c01", "c00")
JOINT_MAX = 2000      # nodes; the joint probabilities take 7 n-by-n matrices


def neighbors_csr(gr):
    """(CSR pointers, neighbor indices, degrees, nodes): neighbors either way, once each."""
    nodes = gr._nodes_list()
    ix = {v: i for i, v in enumerate(nodes)}
    nb = [set() for _ in nodes]
    for e in gr._edges_list():
        a, b = ix[e._n1], ix[e._n2]
        if a != b:
            nb[a].add(b)
            nb[b].add(a)
    deg = np.array([len(s) for s in nb])
    ptr = np.concatenate([[0], np.cumsum(deg)])
    idx = np.array([j for s in nb for j in sorted(s)], dtype=np.intp)
    return ptr, idx, deg, nodes


def classes(Z, ptr, idx, deg, share):
    """Exposure class (0..3 as CLASSES) of every node under each row of treatments Z."""
    Z = np.asarray(Z, bool)
    cs = np.concatenate([np.zeros((Z.shape[0], 1), np.int64), np.cumsum(Z[:, idx], axis=1)], axis=1)
    cnt = cs[:, ptr[1:]] - cs[:, ptr[:-1]]
    exposed = (cnt > 0) & (cnt >= share * deg - 1e-9)
    return np.where(Z, np.where(exposed, 0, 1), np.where(exposed, 2, 3)).astype(np.int8)


def var_total(o, y, pi, J):
    """Aronow-Samii conservative variance of the HT total for one class (their (7)
    plus the Young's-inequality term for pairs never in the class together)."""
    S = np.flatnonzero(o)
    a = y[S] / pi[S]
    M = J[np.ix_(S, S)]
    with np.errstate(divide="ignore", invalid="ignore"):
        W = np.where(M > 0, (M - np.outer(pi[S], pi[S])) / M, 0.0)
    np.fill_diagonal(W, 0.0)
    zero = (J[S] == 0).sum(1) - (np.diag(J)[S] == 0)          # j != i with pi_ij = 0
    return float(((1 - pi[S]) * a ** 2).sum() + a @ W @ a + 2 * (y[S] ** 2 / (2 * pi[S]) * zero).sum())


def cov_total(ok, yk, pk, ol, yl, pl, J):
    """Their covariance estimator (10) between the HT totals of classes k and l."""
    Sk, Sl = np.flatnonzero(ok), np.flatnonzero(ol)
    ak, al = yk[Sk] / pk[Sk], yl[Sl] / pl[Sl]
    M = J[np.ix_(Sk, Sl)]
    with np.errstate(divide="ignore", invalid="ignore"):
        W = np.where(M > 0, (M - np.outer(pk[Sk], pl[Sl])) / M, 0.0)
    corr = (yk[Sk] ** 2 / (2 * pk[Sk]) * (J[Sk] == 0).sum(1)).sum() \
        + (yl[Sl] ** 2 / (2 * pl[Sl]) * (J[:, Sl] == 0).sum(0)).sum()
    return float(ak @ W @ al - corr)


class ExposureProbabilities:
    """Each node's chance of each exposure class under a design (.P, nodes by
    c11, c10, c01, c00) and the joint chances the variances need (.joint)."""

    def __init__(self, nodes, P, joint, share, design, samples):
        self.nodes, self.P, self.joint, self.share, self.design, self.samples = nodes, P, joint, share, design, samples

    def __repr__(self):
        return (f"<exposure probabilities of {len(self.nodes)} nodes under {self.design}, from {self.samples} "
                f"draws: mean " + ", ".join(f"{c} {p:.3f}" for c, p in zip(CLASSES, self.P.mean(0))) + ">")


def estimates(probs, cls, y):
    """[(contrast, HT, HT se, Hájek, Hájek se)] of c11, c10 and c01 against c00 for
    observed classes cls and outcomes y; se None without joint probabilities, nan when
    the variance estimate comes out negative (it can, with rare exposures)."""
    P, J, n = probs.P, probs.joint, len(y)
    o = [cls == k for k in range(4)]
    ht = [float((y[o[k]] / P[o[k], k]).sum() / n) for k in range(4)]
    hj = [float((y[o[k]] / P[o[k], k]).sum() / (1 / P[o[k], k]).sum()) if o[k].any() else float("nan")
          for k in range(4)]
    rows = []
    for k in range(3):
        se = [None, None]
        if J is not None:
            for s, (yk, yl) in enumerate([(y, y), (y - hj[k], y - hj[3])]):
                yk, yl = np.nan_to_num(yk), np.nan_to_num(yl)
                v = (var_total(o[k], yk, P[:, k], J[k, k]) + var_total(o[3], yl, P[:, 3], J[3, 3])
                     - 2 * cov_total(o[k], yk, P[:, k], o[3], yl, P[:, 3], J[k, 3])) / n ** 2
                se[s] = float(np.sqrt(v)) if v >= 0 and not (s and np.isnan(hj[k] - hj[3])) else float("nan")
        rows.append((f"{CLASSES[k]} - c00", ht[k] - ht[3], se[0], hj[k] - hj[3], se[1]))
    return rows


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def treated_vector(treated, nodes):
        if isinstance(treated, Field):
            on = {v for v in nodes if treated.get(v)}
        else:
            on = {x for x in elements_of(treated) if isinstance(x, Node)}
        return np.array([v in on for v in nodes])

    def store_classes(gr, nodes, cls):
        f = gr.addNodeField("exposure", STRING, None)
        f.categorical = True
        for v, c in zip(nodes, cls):
            f.set(v, CLASSES[c])
        return f

    @cmd
    def exposureClasses(treated, share=0):
        """Sorts the nodes by their exposure in a networked experiment: their
        own treatment crossed with having treated neighbors (Aronow and
        Samii's exposure mapping). Stores the node field `exposure`: "c11"
        (treated, with a treated neighbor), "c10" (treated, none), "c01"
        (not treated, with a treated neighbor) or "c00" (neither), and
        returns {class: nodes}. Edges count either way.

        Arguments:
            treated  the treated nodes, or a node field true for them
            share    the share of a node's neighbors that must be treated
                     to count as exposed (default 0: at least one)

        Example: exposureClasses(treated == 1)"""
        ptr, idx, deg, nodes = neighbors_csr(session.graph)
        cls = classes(treated_vector(treated, nodes)[None, :], ptr, idx, deg, float(share))[0]
        store_classes(session.graph, nodes, cls)
        out = {c: GSet([v for v, k in zip(nodes, cls) if k == i], annotation=f"exposure {c}")
               for i, c in enumerate(CLASSES)}
        session.say(*[x for c in CLASSES for x in ((f"{len(out[c])} {c}", out[c]), "  ")])
        return out

    @cmd
    def exposureProbabilities(treated, samples=10000, share=0, seed=0):
        """Each node's chance of each exposure class (see exposureClasses) under a
        randomized design, by simulating the design (Aronow and Samii 2017):
        what exposureEffects weights by. Stores the node fields p_c11,
        p_c10, p_c01 and p_c00 and returns them all, with the joint
        chances of pairs of nodes for the standard errors (up to 2000
        nodes). Chances are smoothed as in the paper, (count + 1) /
        (samples + 1), so none is 0.

        Arguments:
            treated  the design: a whole number m treats m nodes chosen at
                     random (complete randomization); a number between 0
                     and 1 treats each node with that chance (Bernoulli)
            samples  how many random designs to draw (default 10000)
            share    the share of treated neighbors that counts as exposed,
                     as in exposureClasses (default 0: at least one)
            seed     random seed

        Example: p = exposureProbabilities(4)"""
        gr = session.graph
        ptr, idx, deg, nodes = neighbors_csr(gr)
        n, R = len(nodes), int(samples)
        if isinstance(treated, bool) or not isinstance(treated, (int, float)) or treated <= 0:
            raise GuessError("exposureProbabilities: treated is a number of nodes, or a chance between 0 and 1")
        bern = treated < 1
        if not bern and (treated != int(treated) or treated > n):
            raise GuessError(f"exposureProbabilities: treat a whole number of nodes, at most {n}")
        if R < 1 or n == 0:
            raise GuessError("exposureProbabilities needs nodes and samples of at least 1")
        rng = np.random.default_rng(seed)
        m = int(treated)
        counts = np.zeros((n, 4))
        # shortcut: joint chances need n-by-n matrices, so above JOINT_MAX nodes there are no standard errors
        joint = {} if n <= JOINT_MAX else None
        done = 0
        while done < R:
            c = min(1000, R - done)
            if bern:
                Z = rng.random((c, n)) < treated
            else:
                Z = np.zeros((c, n), bool)
                Z[np.arange(c)[:, None], np.argsort(rng.random((c, n)), axis=1)[:, :m]] = True
            K = classes(Z, ptr, idx, deg, float(share))
            ind = [(K == k).astype(np.float32) for k in range(4)]
            for k in range(4):
                counts[:, k] += ind[k].sum(0)
                if joint is not None:
                    for k2 in ((k, 3) if k < 3 else (3,)):
                        joint[k, k2] = joint.get((k, k2), 0) + (ind[k].T @ ind[k2]).astype(float)
            done += c
        P = (counts + 1) / (R + 1)
        if joint is not None:
            for (k, k2), M in joint.items():
                joint[k, k2] = (M + np.eye(n)) / (R + 1) if k == k2 else M / R
        for k, c in enumerate(CLASSES):
            f = gr.addNodeField(f"p_{c}", DOUBLE, 0.0)
            for v, p in zip(nodes, P[:, k]):
                f.set(v, float(p))
        design = f"Bernoulli({treated:g})" if bern else f"{m} of {n} treated"
        return ExposureProbabilities(nodes, P, joint, float(share), design, R)

    @cmd
    def exposureEffects(outcome, treated, probs, show=True):
        """Estimates the average effect of each exposure on an outcome in a
        networked experiment (Aronow and Samii 2017): the mean outcome had
        every node been in c11, c10 or c01, minus had every node been in c00
        (see exposureClasses). Horvitz-Thompson estimates weight each node by one
        over its chance of the exposure it got; Hájek estimates divide by
        the sum of those weights instead of the number of nodes (steadier,
        slightly biased). Standard errors are the paper's conservative ones
        (too large rather than too small), the Hájek ones linearized; nan
        when the variance estimate comes out negative, as it can when an
        exposure is rare (raise samples= or treat more nodes). Stores
        the field `exposure`. Returns a row per effect: contrast, ht,
        ht_se, hajek, hajek_se.

        Arguments:
            outcome  a node field of outcomes (numbers)
            treated  the treated nodes, or a node field true for them
            probs    what exposureProbabilities returned for this design,
                     on this graph
            show     false skips the table

        Example: exposureEffects(score, treated == 1, p)"""
        gr = session.graph
        if not isinstance(probs, ExposureProbabilities):
            raise GuessError("exposureEffects: probs is what exposureProbabilities returned")
        ptr, idx, deg, nodes = neighbors_csr(gr)
        if nodes != probs.nodes:
            raise GuessError("exposureEffects: the nodes changed since exposureProbabilities; run it again")
        f = gr.node_schema.get(getattr(outcome, "name", outcome))
        if f is None:
            raise GuessError(f"exposureEffects: there's no node field {outcome!r}")
        try:
            y = np.array([float(f.get(v)) for v in nodes])
        except (TypeError, ValueError):
            raise GuessError(f"exposureEffects: {f.name} should hold a number on every node") from None
        cls = classes(treated_vector(treated, nodes)[None, :], ptr, idx, deg, probs.share)[0]
        store_classes(gr, nodes, cls)
        rows = estimates(probs, cls, y)
        r4 = lambda x: None if x is None else round(x, 4)      # noqa: E731
        if show:
            session.say_table(["effect", "Horvitz-Thompson", "se", "Hájek", "se"],
                              [[c] + [r4(x) for x in r] for c, *r in rows],
                              ann=f"{f.name}, {probs.design}; nodes per class "
                                  + ", ".join(f"{c} {int((cls == k).sum())}" for k, c in enumerate(CLASSES)))
        return [dict(zip(("contrast", "ht", "ht_se", "hajek", "hajek_se"), r)) for r in rows]
