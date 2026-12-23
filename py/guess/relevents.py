"""Relational event models: who sends the next event (an email, a call, a
message) to whom, given everything that happened before.

    relationalEvents(time)                     events are the edges, at their `time`
    relationalEvents([(a, b, t), ...])         or a list of (sender, receiver, time)
    relationalEvents("events.csv")             or a file of sender,receiver,time rows

Each event is one choice among every ordered pair (sender, receiver) that
could have been next (the risk set). The chance of pair (i, j) is
exp(b . x_ij) / sum over the risk set of exp(b . x), a conditional logit, with
statistics x_ij computed from the events strictly before it. Written from
Butts, "A relational event framework for social action" (Sociological
Methodology 2008), with case-control sampling of the risk set from Vu,
Pattison and Robins, "Relational event models for social learning in MOOCs"
(Social Networks 2015) and Lerner and Lomi, "Reliability of relational event
model estimates under sampling" (Network Science 2020). numpy only.
"""
import csv
import math
import os

import numpy as np

from .model import NODE, Field, GuessError, Node, as_field
from .timeline import _num, is_dates, to_time

STATS = ("inertia", "reciprocity", "senderOut", "receiverIn", "transitivity")
MAX_CELLS = 10_000_000      # events x risk set x terms kept in memory before switching to sampling


def read_events(gr, events):
    """[(sender name, receiver name, time)] from an edge field, a list or a CSV file."""
    if isinstance(events, (Field, str)) and not (isinstance(events, str) and os.path.isfile(events)):
        f = events if isinstance(events, Field) else gr.edge_schema.get(events)
        if f is None or f.kind == NODE:
            raise GuessError("relationalEvents needs an edge field of times, a list of "
                             "(sender, receiver, time) or a CSV file")
        rows = [(e._n1._name, e._n2._name, f.get(e)) for e in gr._edges_list()]
    elif isinstance(events, str):
        with open(events, newline="") as fh:
            rows = [[x.strip() for x in r] for r in csv.reader(fh) if r and any(x.strip() for x in r)]
        if rows and len(rows[0]) > 2 and _num(rows[0][2]) is None and to_time(rows[0][2]) is None:
            rows = rows[1:]                      # a header
    else:
        rows = list(events)
    out = []
    for r in rows:
        if not isinstance(r, (tuple, list)) or len(r) < 3:
            raise GuessError("relationalEvents: each event should be (sender, receiver, time)")
        a, b = (x._name if isinstance(x, Node) else str(x) for x in r[:2])
        if r[2] not in (None, "") and a != b:
            out.append((a, b, r[2]))
    if not out:
        raise GuessError("relationalEvents: no events with a time")
    dates = is_dates(t for _, _, t in out)
    read = to_time if dates else _num
    ev = []
    for a, b, t in out:
        x = read(t)
        if x is None:
            raise GuessError(f"relationalEvents: {t!r} isn't a time (use numbers or dates)")
        ev.append((a, b, x))
    ev.sort(key=lambda e: e[2])
    return ev


def endogenous(ev, idx, stats):
    """For each event, the n x n x len(stats) statistics from strictly earlier
    events (log(1 + count)), yielded lazily as (event number, array)."""
    n = len(idx)
    C = np.zeros((n, n))                 # C[i, j] = past events i -> j
    B = np.zeros((n, n))                 # B[i, j] = 1 once i -> j has happened
    T = np.zeros((n, n))                 # T[i, j] = number of k with i -> k -> j
    k = 0
    while k < len(ev):
        t = ev[k][2]
        group = []
        while k < len(ev) and ev[k][2] == t:
            group.append(k)
            k += 1
        parts = {"inertia": C, "reciprocity": C.T,
                 "senderOut": np.broadcast_to(C.sum(1)[:, None], (n, n)),
                 "receiverIn": np.broadcast_to(C.sum(0)[None, :], (n, n)), "transitivity": T}
        S = np.log1p(np.stack([parts[s] for s in stats], -1)) if stats else np.zeros((n, n, 0))
        for e in group:
            yield e, S
        for e in group:                  # same-time events don't see each other
            a, b = idx[ev[e][0]], idx[ev[e][1]]
            C[a, b] += 1
            if not B[a, b]:
                B[a, b] = 1
                T[a, :] += B[b, :]       # new two-paths a -> b -> j
                T[:, b] += B[:, a]       # and i -> a -> b
                np.fill_diagonal(T, 0)   # i -> j -> i isn't a two-path to oneself that counts


def conditional_logit(X, most=50):
    """Maximum likelihood for X (events, candidates, terms), observed candidate 0:
    (b, covariance, log-likelihood at b, at b = 0)."""
    E, m, p = X.shape
    b = np.zeros(p)

    def ll_grad_hess(b):
        u = X @ b
        u -= u.max(1, keepdims=True)
        w = np.exp(u)
        Z = w.sum(1)
        P = w / Z[:, None]
        ll = float((u[:, 0] - np.log(Z)).sum())
        mean = np.einsum("em,emp->ep", P, X)
        g = (X[:, 0] - mean).sum(0)
        H = -(np.einsum("em,emp,emq->pq", P, X, X) - mean.T @ mean)
        return ll, g, H

    ll, g, H = ll_grad_hess(b)
    ll0 = ll
    for _ in range(most):
        step = np.linalg.lstsq(-H, g, rcond=None)[0]
        s = 1.0
        while s > 1e-6:
            nll, ng, nH = ll_grad_hess(b + s * step)
            if nll >= ll - 1e-10:
                break
            s /= 2
        else:
            break                        # no step improves: at the maximum to rounding
        done = nll - ll < 1e-10
        b, ll, g, H = b + s * step, nll, ng, nH
        if done:
            break
    return b, np.linalg.pinv(-H), ll, ll0


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    @cmd
    def relationalEvents(events, stats=None, covariates=None, controls=None, seed=0):
        """Fits a relational event model (Butts 2008): why the next event (an
        email, call or message) went from this sender to this receiver rather
        than any other pair. Every ordered pair of nodes that takes part in
        some event could have been next; each term below raises or lowers a
        pair's chance, counted over the events strictly before. Prints and
        returns coefficients, standard errors, z, p and exp(coef), the factor
        by which one unit of the term multiplies a pair's rate.

        Arguments:
            events      an edge field of times (numbers or dates): the edges
                        are the events, sender -> receiver; or a list of
                        (sender, receiver, time); or a CSV file of
                        sender,receiver,time rows
            stats       a term name or a list of them, from the table below
                        (default: all)
            covariates  node fields: a numeric field adds "sender x" and
                        "receiver x" terms, any other adds "same x" (1 when
                        both ends share the value)
            controls    compare each event with this many pairs drawn at
                        random instead of all n(n-1) (case-control sampling:
                        the same coefficients with wider errors); default:
                        all pairs, or sampling chosen for you on big data
            seed        random seed for the sampled pairs

        Terms:
          inertia       i has sent to j before (habit)
          reciprocity   j has sent to i before (returning the favour)
          senderOut     i has sent many events (busy senders)
          receiverIn    j has received many (popular receivers)
          transitivity  how many k with i -> k -> j (a friend's contact)
        Counts enter as log(1 + count).

        Example: relationalEvents(time, covariates=["dept"])"""
        gr = session.graph
        if stats is None:
            stats = list(STATS)
        stats = [stats] if isinstance(stats, str) else list(stats)
        for s in stats:
            if s not in STATS:
                raise GuessError(f"relationalEvents: stats should be some of {', '.join(STATS)}")
        ev = read_events(gr, events)
        names = sorted({a for a, _, _ in ev} | {b for _, b, _ in ev})
        idx = {x: i for i, x in enumerate(names)}
        n, E = len(names), len(ev)
        if n < 3:
            raise GuessError("relationalEvents needs events among at least three nodes")

        terms, static = list(stats), []
        covs = [covariates] if isinstance(covariates, (str, Field)) else list(covariates or [])
        for c in covs:
            f = as_field(gr, c, "relationalEvents covariates", (NODE,))
            vals = []
            for x in names:
                v = gr.getNodeByName(x)
                vals.append(None if v is None else f.get(v))
            nums = [_num(v) for v in vals]
            if all(v is not None for v in nums):
                x = np.array(nums)
                static += [np.broadcast_to(x[:, None], (n, n)), np.broadcast_to(x[None, :], (n, n))]
                terms += [f"sender {f.name}", f"receiver {f.name}"]
            else:
                a = np.array([("\0none" if v in (None, "") else str(v)) for v in vals], dtype=object)
                same = (a[:, None] == a[None, :]) & (a[:, None] != "\0none")
                static.append(same.astype(float))
                terms.append(f"same {f.name}")
        if not terms:
            raise GuessError("relationalEvents: no terms to fit")
        S0 = np.stack(static, -1) if static else np.zeros((n, n, 0))

        m_full = n * (n - 1)
        if controls is None and E * m_full * len(terms) > MAX_CELLS:
            controls = max(10, min(100, MAX_CELLS // (E * len(terms))))
        rng = np.random.default_rng(seed)
        off = ~np.eye(n, dtype=bool)
        if controls is not None:
            controls = int(controls)
            if controls < 1:
                raise GuessError("relationalEvents: controls should be at least 1")
        m = m_full if controls is None else controls + 1
        X = np.empty((E, m, len(terms)))
        for e, S in endogenous(ev, idx, stats):
            a, b = idx[ev[e][0]], idx[ev[e][1]]
            full = np.concatenate([S, S0], -1)
            if controls is None:
                rest = full[off]                          # row-major pairs (i, j), i != j
                k = a * (n - 1) + (b if b < a else b - 1)
                X[e, 0] = rest[k]
                X[e, 1:] = np.delete(rest, k, 0)
            else:
                i = rng.integers(0, n, controls)
                j = (i + rng.integers(1, n, controls)) % n           # never i itself
                bad = (i == a) & (j == b)
                while bad.any():                                    # never the observed pair
                    i[bad] = rng.integers(0, n, bad.sum())
                    j[bad] = (i[bad] + rng.integers(1, n, bad.sum())) % n
                    bad = (i == a) & (j == b)
                X[e, 0] = full[a, b]
                X[e, 1:] = full[i, j]
        const = [t for c, t in enumerate(terms) if np.ptp(X[:, :, c]) == 0]
        if const:
            raise GuessError(f"relationalEvents: {', '.join(const)} never changes, so it can't be fitted")
        b, cov, ll, ll0 = conditional_logit(X)
        se = np.sqrt(np.maximum(np.diag(cov), 0))
        r = lambda v: round(float(v), 4)  # noqa: E731
        coefs = {}
        for t, est, s in zip(terms, b, se):
            z = est / s if s > 0 else 0.0
            coefs[t] = {"coef": r(est), "se": r(s), "z": r(z), "p": r(math.erfc(abs(z) / math.sqrt(2))),
                        "exp": r(math.exp(min(est, 700)))}
        risk = "all" if controls is None else f"{controls} sampled"
        aic = -2 * ll + 2 * len(terms)
        session.say_table(["term", "coef", "se", "z", "p", "exp(coef)"],
                          [[t, v["coef"], v["se"], v["z"], v["p"], v["exp"]] for t, v in coefs.items()],
                          f"relational event model: {E} events among {n} nodes, {risk} of {m_full} pairs "
                          f"per event; log-likelihood {r(ll)} (no effects: {r(ll0)}), AIC {r(aic)}")
        sig = sorted((t for t, v in coefs.items() if v["p"] < 0.05), key=lambda t: -abs(coefs[t]["z"]))
        if sig:
            print("  strongest: " + "; ".join(
                f"{t} x{coefs[t]['exp']}" for t in sig[:3]) + " (rate multiplier per unit)")
        return {"coefficients": coefs, "logLik": r(ll), "nullLogLik": r(ll0), "aic": r(aic),
                "events": E, "nodes": n, "riskSet": m_full if controls is None else controls + 1}
