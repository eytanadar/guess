"""Relational event models: who sends the next event (an email, a call, a
message) to whom, given everything that happened before.

    relationalEvents(time)                     events are the edges, at their `time`
    relationalEvents([(a, b, t), ...])         or a list of (sender, receiver, time)
    relationalEvents("events.csv")             or a file of sender,receiver,time rows
    simulateEvents(fit, events=100)            new sequences from a fit or chosen coefficients
    pShiftCount(time)                          Gibson's participation shifts

Each event is one choice among every ordered pair (sender, receiver) that
could have been next (the risk set). The chance of pair (i, j) is
exp(b . x_ij) / sum over the risk set of exp(b . x), a conditional logit, with
statistics x_ij computed from the events strictly before it (the ordinal
likelihood). With exact times each pair is a clock with rate exp(b . x_ij)
and the waiting times count too (the temporal likelihood). Written from
Butts, "A relational event framework for social action" (Sociological
Methodology 2008) and Gibson, "Taking turns and talking ties" (Social Forces
2003) for participation shifts, with case-control sampling of the risk set
from Vu, Pattison and Robins, "Relational event models for social learning
in MOOCs" (Social Networks 2015) and Lerner and Lomi, "Reliability of
relational event model estimates under sampling" (Network Science 2020).
Term names are relevent's (rem.dyad), whose numbers these match. numpy only.
"""
import csv
import math
import os
import re
from collections import Counter

import numpy as np

from .model import EDGE, NODE, Field, GuessError, Node, as_field
from .timeline import _num, is_dates, to_time

STATS = ("inertia", "reciprocity", "senderOut", "receiverIn", "transitivity")
PSHIFTS = ("PSAB-BA", "PSAB-BY", "PSAB-XA", "PSAB-XB", "PSAB-XY", "PSAB-AY")
ENDO = STATS + ("NIDSnd", "NIDRec", "NODSnd", "NODRec", "NTDegSnd", "NTDegRec", "FrPSndSnd", "FrRecSnd",
                "RRecSnd", "RSndSnd", "OTPSnd", "ITPSnd", "ISPSnd") + PSHIFTS
FIXED_EFFECTS = ("FESnd", "FERec", "FEInt")
ALIASES = {"FrPSnd": "FrPSndSnd", "PAAB-BY": "PSAB-BY"}
GIBSON = ("AB-BA", "AB-B0", "AB-BY", "A0-X0", "A0-XA", "A0-XY", "AB-X0", "AB-XA", "AB-XB", "AB-XY",
          "A0-AY", "AB-A0", "AB-AY")
MAX_CELLS = 10_000_000      # events x risk set x terms kept in memory before switching to sampling


class Events(list):
    """(sender, receiver, time) rows, sorted; .dates when the times were dates (in seconds);
    .ends the rows' end times when given (a fourth column)."""
    dates = False
    ends = None


def read_events(gr, events, who="relationalEvents"):
    """[(sender name, receiver name, time)] from an edge field, a list or a CSV file."""
    if isinstance(events, (Field, str)) and not (isinstance(events, str) and os.path.isfile(events)):
        f = events if isinstance(events, Field) else gr.edge_schema.get(events)
        if f is None or f.kind == NODE:
            raise GuessError(f"{who} needs an edge field of times, a list of "
                             "(sender, receiver, time) or a CSV file")
        rows = [(e._n1._name, e._n2._name, f.get(e)) for e in gr._edges_list()]
    elif isinstance(events, str):
        with open(events, newline="", encoding="utf-8-sig") as fh:
            rows = [[x.strip() for x in r] for r in csv.reader(fh) if r and any(x.strip() for x in r)]
        if rows and len(rows[0]) > 2 and _num(rows[0][2]) is None and to_time(rows[0][2]) is None:
            rows = rows[1:]                      # a header
    else:
        rows = list(events)
    out = []
    for r in rows:
        if not isinstance(r, (tuple, list)) or len(r) < 3:
            raise GuessError(f"{who}: each event should be (sender, receiver, time)")
        a, b = (x._name if isinstance(x, Node) else str(x) for x in r[:2])
        if r[2] not in (None, "") and a != b:
            out.append((a, b, r[2], r[3] if len(r) > 3 and r[3] not in (None, "") else None))
    if not out:
        raise GuessError(f"{who}: no events with a time")
    ev = Events()
    ev.dates = is_dates(t for _, _, t, _e in out)
    read = to_time if ev.dates else _num
    rows = []
    for a, b, t, end in out:
        x, y = read(t), None if end is None else read(end)
        if x is None or (end is not None and y is None):
            raise GuessError(f"{who}: {t if x is None else end!r} isn't a time (use numbers or dates)")
        rows.append((a, b, x, y))
    rows.sort(key=lambda e: e[2])
    ev.extend(r[:3] for r in rows)
    if any(r[3] is not None for r in rows):
        ev.ends = [r[3] for r in rows]
    return ev


class History:
    """What the next event's statistics depend on: the events so far."""

    def __init__(self, n):
        self.n, self.m, self.last = n, 0, None
        self.C = np.zeros((n, n))        # C[i, j] = past events i -> j
        self.B = np.zeros((n, n))        # B[i, j] = 1 once i -> j has happened
        self.T = np.zeros((n, n))        # T[i, j] = number of k with i -> k -> j (binary ties)
        self.Rs = np.zeros((n, n))       # Rs[i, j] = j's rank among those i sent to, latest first (0: never)
        self.Rr = np.zeros((n, n))       # Rr[i, j] = j's rank among those who sent to i

    def add(self, a, b):
        self.C[a, b] += 1
        if not self.B[a, b]:
            self.B[a, b] = 1
            self.T[a, :] += self.B[b, :]     # new two-paths a -> b -> j
            self.T[:, b] += self.B[:, a]     # and i -> a -> b
            np.fill_diagonal(self.T, 0)      # i -> j -> i isn't a two-path to oneself that counts
        for R, i, j in ((self.Rs, a, b), (self.Rr, b, a)):
            r, k = R[i], R[i, j]
            r[(r > 0) & ((r < k) | (k == 0))] += 1
            r[j] = 1
        self.m += 1
        self.last = (a, b)

    def stat(self, name):
        n, C = self.n, self.C
        out, inn = C.sum(1), C.sum(0)
        if name in STATS:
            return np.log1p({"inertia": C, "reciprocity": C.T, "senderOut": np.broadcast_to(out[:, None], (n, n)),
                             "receiverIn": np.broadcast_to(inn[None, :], (n, n)), "transitivity": self.T}[name])
        u = 1 / (n - 1)                  # before any events, shares are even (as in relevent)
        if name[0] == "N":
            m = max(self.m, 1)
            deg = {"ID": inn / m, "OD": out / m, "TDeg": (inn + out) / (2 * m)}[name[1:-3]] if self.m else np.full(n, u)
            return np.broadcast_to(deg[:, None] if name.endswith("Snd") else deg[None, :], (n, n))
        if name == "FrPSndSnd":
            return np.where(out[:, None] > 0, C / np.maximum(out, 1)[:, None], u)
        if name == "FrRecSnd":
            return np.where(inn[:, None] > 0, C.T / np.maximum(inn, 1)[:, None], u)
        if name in ("RRecSnd", "RSndSnd"):
            R = self.Rr if name == "RRecSnd" else self.Rs
            return np.divide(1, R, out=np.zeros((n, n)), where=R > 0)
        if name in ("OTPSnd", "ITPSnd"):               # two-paths weighted by their weaker step
            P = np.minimum(C[:, :, None], C[None, :, :]).sum(1)
            return P if name == "OTPSnd" else P.T
        if name == "ISPSnd":                           # k -> i and k -> j, the weaker of the two
            return np.minimum(C[:, :, None], C[:, None, :]).sum(0)
        S = np.zeros((n, n))             # a participation shift after the last event A -> B
        if self.last is not None:
            a, b = self.last
            other = np.ones(n, bool)
            other[[a, b]] = False
            one = lambda k: np.arange(n) == k     # noqa: E731
            i, j = {"BA": (one(b), one(a)), "BY": (one(b), other), "XA": (other, one(a)),
                    "XB": (other, one(b)), "XY": (other, other), "AY": (one(a), other)}[name[-2:]]
            S[np.ix_(i, j)] = 1
        return S


def endogenous(ev, idx, stats):
    """For each event, the n x n x len(stats) statistics from strictly earlier
    events, yielded lazily as (event number, array); then (len(ev), the
    statistics after the last event). Events at the same time all see the
    history before any of them."""
    h = History(len(idx))
    now = lambda: np.stack([h.stat(s) for s in stats], -1) if stats else np.zeros((h.n, h.n, 0))  # noqa: E731
    k = 0
    while k < len(ev):
        t = ev[k][2]
        group = []
        while k < len(ev) and ev[k][2] == t:
            group.append(k)
            k += 1
        S = now()
        for e in group:
            yield e, S
        for e in group:
            h.add(idx[ev[e][0]], idx[ev[e][1]])
    yield len(ev), now()


def conditional_logit(X, most=50, offset=None, prior=False):
    """Maximum likelihood for X (events, candidates, terms), observed candidate 0:
    (b, covariance, log-likelihood at b, at b = 0). `offset` (events,
    candidates) is the fixed terms' part of each candidate's score; prior:
    the posterior mode instead (_prior)."""
    off = 0 if offset is None else offset

    def ll_grad_hess(b):
        u = X @ b + off
        u = u - u.max(1, keepdims=True)
        w = np.exp(u)
        Z = w.sum(1)
        P = w / Z[:, None]
        ll = float((u[:, 0] - np.log(Z)).sum())
        mean = np.einsum("em,emp->ep", P, X)
        g = (X[:, 0] - mean).sum(0)
        H = -(np.einsum("em,emp,emq->pq", P, X, X) - mean.T @ mean)
        return ll, g, H

    return _newton(ll_grad_hess, np.zeros(X.shape[2]), most, prior)


def timed_logit(X, dt, Xend, dtend, most=50, offset=None, offend=None, prior=False):
    """Maximum likelihood with exact times: pair (i, j) happens at rate
    exp(b . x); event e came dt[e] after the one before, and nothing happened
    for dtend after the last (statistics Xend). Returns as conditional_logit."""
    off = 0 if offset is None else offset
    oend = 0 if offend is None else offend

    def ll_grad_hess(b):
        u, ue = X @ b + off, Xend @ b + oend
        w, we = dt[:, None] * np.exp(np.minimum(u, 700)), dtend * np.exp(np.minimum(ue, 700))
        ll = float(u[:, 0].sum() - w.sum() - we.sum())
        g = X[:, 0].sum(0) - np.einsum("em,emp->p", w, X) - we @ Xend
        H = -(np.einsum("em,emp,emq->pq", w, X, X) + np.einsum("m,mp,mq->pq", we, Xend, Xend))
        return ll, g, H

    return _newton(ll_grad_hess, np.zeros(X.shape[2]), most, prior)


def _prior(f, scale=100.0, nu=4.0):
    """f's log-likelihood, gradient and Hessian plus relevent's default prior's (fit.method="BPM"):
    a t with location 0, scale 100 and 4 degrees of freedom on each coefficient (relevent's
    estimates under other scales match independent t's, not one multivariate t)."""
    def post(b):
        ll, g, H = f(b)
        q = b * b / scale ** 2
        c = (nu + 1) / (scale ** 2 * (nu + q))
        return ll - (nu + 1) / 2 * np.log1p(q / nu).sum(), g - c * b, H + np.diag(c * (2 * q / (nu + q) - 1))
    return post


def _newton(f0, b, most, prior=False):
    """Newton's method from b: (b, covariance, log-likelihood at b, at the start); prior: the
    posterior's mode and covariance (_prior), the log-likelihood still f0's."""
    f = _prior(f0) if prior else f0
    ll, g, H = f(b)
    ll0 = ll
    for _ in range(most):
        step = np.linalg.lstsq(-H, g, rcond=None)[0]
        s = 1.0
        while s > 1e-6:
            nll, ng, nH = f(b + s * step)
            if math.isfinite(nll) and nll >= ll - 1e-10:
                break
            s /= 2
        else:
            break                        # no step improves: at the maximum to rounding
        done = nll - ll < 1e-10
        b, ll, g, H = b + s * step, nll, ng, nH
        if done:
            break
    return b, np.linalg.pinv(-H), f0(b)[0] if prior else ll, ll0


def parse_terms(gr, stats, covariates, names, who="relationalEvents"):
    """[(label, kind, argument)]: kind is an ENDO name, or "static" with an
    n x n array of values as the argument."""
    n = len(names)
    out = []

    def values(field, what):
        f = as_field(gr, field, f"{who} {what}", (NODE,))
        vals = []
        for x in names:
            v = gr.getNodeByName(x)
            vals.append(None if v is None else f.get(v))
        return f, vals

    for s in stats:
        s = ALIASES.get(s, s) if isinstance(s, str) else s
        if not isinstance(s, str):
            raise GuessError(f"{who}: terms are names such as \"PSAB-BA\" or \"CovSnd(x)\", not {s!r}")
        m = re.fullmatch(r"\s*([\w-]+)\s*\(\s*(.+?)\s*\)\s*", s) or re.fullmatch(r"(sender|receiver|same) (.+)", s)
        kind, arg = (m.group(1), m.group(2).strip("'\"")) if m else (s.strip(), None)
        if kind in ENDO and arg is None:
            out.append((kind, kind, None))
        elif kind == "intercept" and arg is None:
            out.append((kind, "static", np.ones((n, n))))
        elif kind in FIXED_EFFECTS:
            for a in (names[1:] if arg is None else [arg]):      # the first actor is the reference, as in relevent
                if a not in names:
                    raise GuessError(f"{who}: {kind}({a}): {a} isn't among the nodes")
                x = (np.arange(n) == names.index(a)) * 1.0
                S = {"FESnd": x[:, None], "FERec": x[None, :], "FEInt": x[:, None] + x[None, :]}[kind]
                out.append((f"{kind}({a})", "static", np.broadcast_to(S, (n, n))))
        elif kind in ("CovSnd", "CovRec", "CovInt", "sender", "receiver") and arg:
            f, vals = values(arg, kind)
            nums = [_num(v) for v in vals]
            if None in nums:
                k = nums.index(None)
                raise GuessError(f"{who}: {kind} {f.name} needs a number on every node ({names[k]} has {vals[k]!r})")
            x = np.array(nums)
            S = {"CovSnd": x[:, None], "sender": x[:, None], "CovRec": x[None, :], "receiver": x[None, :],
                 "CovInt": x[:, None] + x[None, :]}[kind]
            out.append((f"{kind} {f.name}" if kind in ("sender", "receiver") else f"{kind}({f.name})", "static",
                        np.broadcast_to(S, (n, n))))
        elif kind == "CovEvent" and arg:
            f = as_field(gr, arg, f"{who} CovEvent", (EDGE,))
            idx = {x: i for i, x in enumerate(names)}
            S = np.zeros((n, n))
            for e in gr._edges_list():
                v, i, j = _num(f.get(e)), idx.get(e._n1._name), idx.get(e._n2._name)
                if v is not None and i is not None and j is not None:
                    S[i, j] += v
                    if not e._directed:
                        S[j, i] += v
            out.append((f"CovEvent({f.name})", "static", S))
        elif kind == "same" and arg:
            f, vals = values(arg, "same")
            a = np.array([("\0none" if v in (None, "") else str(v)) for v in vals], dtype=object)
            out.append((f"same {f.name}", "static", ((a[:, None] == a[None, :]) & (a[:, None] != "\0none")) * 1.0))
        else:
            raise GuessError(f"{who}: unknown term {s!r}; use {', '.join(ENDO)}, intercept, CovSnd(field), "
                             "CovRec(field), CovInt(field), CovEvent(edge field), FESnd, FERec or FEInt")
    covs = [covariates] if isinstance(covariates, (str, Field)) else list(covariates or [])
    for c in covs:                       # a number adds sender and receiver terms, anything else "same"
        f, vals = values(c, "covariates")
        kinds = ["sender", "receiver"] if all(_num(v) is not None for v in vals) else ["same"]
        out += parse_terms(gr, [f"{k} {f.name}" for k in kinds], None, names, who)
    labels = [t[0] for t in out]
    dup = sorted({t for t in labels if labels.count(t) > 1})
    if dup:
        raise GuessError(f"{who}: {', '.join(dup)} given twice")
    return out


def statistics(ev, idx, terms):
    """(event number, n x n x p statistics) for each event, then (len(ev), after the last)."""
    endo = [kind for _, kind, _ in terms if kind != "static"]
    n = len(idx)
    for e, S in endogenous(ev, idx, endo):
        cols, k = [], 0
        for _, kind, arg in terms:
            if kind == "static":
                cols.append(arg)
            else:
                cols.append(S[:, :, k])
                k += 1
        yield e, np.stack(cols, -1) if cols else np.zeros((n, n, 0))


def _when(t):
    x = _num(t)
    return x if x is not None else to_time(t)


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    @cmd
    def relationalEvents(events, stats=None, covariates=None, controls=None, seed=0, ordinal=True,
                         fixed=None, start=None, end=None, nodes=None, method="ml"):
        """Fits a relational event model (Butts 2008): why the next event (an
        email, call or message) went from this sender to this receiver rather
        than any other pair. Every ordered pair of nodes that takes part in
        some event could have been next; each term below raises or lowers a
        pair's chance, counted over the events strictly before. Prints and
        returns coefficients, standard errors, z, p and exp(coef), the factor
        by which one unit of the term multiplies a pair's rate; AIC, AICc and
        BIC; and, using all pairs, each event's deviance residual and rank
        (1: the model's likeliest pair) and how often the likeliest pair had
        the right sender and receiver ("matched": per event, as relevent's
        predicted.match; among pairs tied as likeliest, the first in the
        graph's node order, sender then receiver, counts, as relevent).

        Arguments:
            events      an edge field of times (numbers or dates): the edges
                        are the events, sender -> receiver; or a list of
                        (sender, receiver, time); or a CSV file of
                        sender,receiver,time rows
            stats       a term name or a list of them, from the table below
                        (default: the first five)
            covariates  node fields: a numeric field adds "sender x" and
                        "receiver x" terms, any other adds "same x" (1 when
                        both ends share the value)
            controls    compare each event with this many pairs drawn at
                        random instead of all n(n-1) (case-control sampling:
                        the same coefficients with wider errors); default:
                        all pairs, or sampling chosen for you on big data;
                        ordinal fits only
            seed        random seed for the sampled pairs
            ordinal     true (the default) uses only the order of events;
                        false also uses the waiting times between them (add
                        the "intercept" term for the base rate)
            fixed       {term: coefficient} for terms held at a value
                        instead of fitted
            start       with ordinal=false, when observation began (default:
                        0, or the first event when times are dates)
            end         with ordinal=false, when observation ended (default:
                        the last event's time, and that event only ends
                        observation, as relevent: it is not fitted)
            nodes       who could send or receive: "all" for every node of
                        the graph, as R's rem.dyad(n=), or a list of nodes;
                        default: those in some event
            method      "ml" (default) maximum likelihood; "bpm" the
                        posterior mode under relevent's default prior (its
                        fit.method="BPM": a t with location 0, scale 100
                        and 4 degrees of freedom on each coefficient), which keeps estimates
                        finite when a term separates the events perfectly

        Terms (i sends to j; counts are of the events before):
          inertia       i has sent to j, log(1 + count)
          reciprocity   j has sent to i, log(1 + count)
          senderOut     i has sent, log(1 + count)
          receiverIn    j has received, log(1 + count)
          transitivity  how many k with i -> k -> j, log(1 + count)
          PSAB-BA       the last event was j -> i: an answer (participation
                        shifts after A -> B, X and Y others: PSAB-BY,
                        PSAB-XA, PSAB-XB, PSAB-XY, PSAB-AY)
          RRecSnd       1 / j's rank among those who sent to i, latest first
          RSndSnd       1 / j's rank among those i sent to, latest first
          NIDSnd        events i received / all events (NIDRec: j received;
                        NODSnd, NODRec: sent; NTDegSnd, NTDegRec: both / 2)
          FrPSndSnd     share of i's events sent to j
          FrRecSnd      share of i's received events that came from j
                        (these shares are 1/(n - 1) before there are any)
          OTPSnd        sum over k of the smaller of count(i -> k) and
                        count(k -> j) (ITPSnd: j -> k -> i; ISPSnd: k -> i
                        and k -> j)
          intercept     1 for every pair (the base rate; ordinal=false)
          CovSnd(x)     node field x of i (CovRec(x): of j; CovInt(x): i's
                        plus j's; CovEvent(w): edge field w of an i -> j edge)
          FESnd         a term per sender but the first (FERec, FEInt)

        Example: relationalEvents(time, stats=["CovInt(icr)", "PSAB-BA", "RRecSnd"])"""
        gr = session.graph
        if method not in ("ml", "bpm"):
            raise GuessError('relationalEvents: method= is "ml" (maximum likelihood) or "bpm" (posterior mode)')
        stats = list(STATS) if stats is None else [stats] if isinstance(stats, str) else list(stats)
        ev = read_events(gr, events)
        names = sorted({a for a, _, _ in ev} | {b for _, b, _ in ev})
        if nodes is not None:
            given = {v._name for v in gr._nodes_list()} if isinstance(nodes, str) and nodes == "all" else {
                x._name if isinstance(x, Node) else str(x) for x in nodes}
            if not set(names) <= given:
                raise GuessError(f"relationalEvents: nodes= leaves out {sorted(set(names) - given)[0]!r}, who takes part")
            names = sorted(given)
        if not ordinal and end is None:
            end = ev.pop()[2]
            if not ev:
                raise GuessError("relationalEvents: with ordinal=false and no end=, the last event ends observation, "
                                 "so at least two are needed")
        idx = {x: i for i, x in enumerate(names)}
        n, E = len(names), len(ev)
        if n < 3:
            raise GuessError("relationalEvents needs events among at least three nodes")
        terms = parse_terms(gr, stats, covariates, names)
        if not terms:
            raise GuessError("relationalEvents: no terms to fit")
        labels = [t for t, _, _ in terms]
        fixed = dict(fixed or {})
        bad = [t for t in fixed if t not in labels]
        if bad:
            raise GuessError(f"relationalEvents: fixed term {bad[0]!r} isn't in the model")
        free = [k for k, t in enumerate(labels) if t not in fixed]
        fk = [k for k, t in enumerate(labels) if t in fixed]
        fv = np.array([float(fixed[labels[k]]) for k in fk])
        if not free:
            raise GuessError("relationalEvents: every term is fixed; use simulateEvents with coef=")

        m_full = n * (n - 1)
        if controls is not None and not ordinal:
            raise GuessError("relationalEvents: controls= works with the ordinal likelihood only")
        if controls is None and ordinal and E * m_full * len(terms) > MAX_CELLS:
            controls = max(10, min(100, MAX_CELLS // (E * len(terms))))
        rng = np.random.default_rng(seed)
        off = ~np.eye(n, dtype=bool)
        if controls is not None:
            controls = int(controls)
            if controls < 1:
                raise GuessError("relationalEvents: controls should be at least 1")
        m = m_full if controls is None else controls + 1
        X = np.empty((E, m, len(terms)))
        pos = np.empty(E, int)            # the observed pair's place among the n(n-1), row-major
        for e, full in statistics(ev, idx, terms):
            if e == E:
                Xend = full[off]
                break
            a, b = idx[ev[e][0]], idx[ev[e][1]]
            if controls is None:
                rest = full[off]                          # row-major pairs (i, j), i != j
                k = pos[e] = a * (n - 1) + (b if b < a else b - 1)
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
        # a constant cancels out of the ordinal likelihood; with times only an all-zero term does
        const = [labels[c] for c in free if np.ptp(X[:, :, c]) == 0 and (ordinal or not X[:, :, c].any())]
        if const:
            raise GuessError(f"relationalEvents: {', '.join(const)} never changes, so it can't be fitted")
        offset = X[:, :, fk] @ fv if fk else None
        if ordinal:
            bf, covf, ll, ll0 = conditional_logit(X[:, :, free], offset=offset, prior=method == "bpm")
        else:
            times = np.array([t for _, _, t in ev])
            t0 = (times[0] if ev.dates else 0.0) if start is None else _when(start)
            t1 = times[-1] if end is None else _when(end)
            if t0 is None or t1 is None or t0 > times[0] or t1 < times[-1]:
                raise GuessError("relationalEvents: start and end should be times before and after the events")
            dt = np.diff(np.concatenate([[t0], times]))
            bf, covf, ll, _ = timed_logit(X[:, :, free], dt, Xend[:, free], t1 - times[-1], offset=offset,
                                          offend=Xend[:, fk] @ fv if fk else None, prior=method == "bpm")
            ll0 = E * math.log(E / (m_full * (t1 - t0))) - E if t1 > t0 else float("nan")   # one constant rate
        b = np.zeros(len(terms))
        b[free], b[fk] = bf, fv
        cov = np.zeros((len(terms), len(terms)))
        cov[np.ix_(free, free)] = covf
        se = np.sqrt(np.maximum(np.diag(cov), 0))
        r = lambda v: round(float(v), 4)  # noqa: E731
        coefs = {}
        for t, est, s in zip(labels, b, se):
            ex = r(math.exp(min(est, 700)))
            if t in fixed:
                coefs[t] = {"coef": r(est), "se": None, "z": None, "p": None, "exp": ex, "fixed": True}
                continue
            z = est / s if s > 0 else 0.0
            coefs[t] = {"coef": r(est), "se": r(s), "z": r(z), "p": r(math.erfc(abs(z) / math.sqrt(2))), "exp": ex}
        p = len(free)
        aic = -2 * ll + 2 * p
        aicc = aic + 2 * p * (p + 1) / (E - p - 1) if E > p + 1 else float("inf")
        bic = -2 * ll + p * math.log(E)
        out = {"coefficients": coefs, "logLik": r(ll), "nullLogLik": r(ll0), "aic": r(aic),
               "events": E, "nodes": n, "riskSet": m_full if controls is None else controls + 1,
               "aicc": r(aicc), "bic": r(bic), "ordinal": bool(ordinal), "names": names,
               "cov": {t: {s: r(cov[i, j]) for j, s in enumerate(labels)} for i, t in enumerate(labels)}}
        diag = ""
        if controls is None:              # per-event diagnostics need the whole risk set
            u = X @ b
            top = u.max(1)
            if ordinal:
                lp = u[:, 0] - top - np.log(np.exp(u - top[:, None]).sum(1))
            else:                         # this event's rate, less the total rate over the wait for it
                lp = u[:, 0] - dt * np.exp(np.minimum(u, 700)).sum(1)
            rank = 1 + (u[:, 1:] > u[:, :1]).sum(1)
            order = {v._name: k for k, v in enumerate(gr._nodes_list())}
            rk = np.array([order.get(x, len(order) + k) for k, x in enumerate(names)])
            si, rj = np.divmod(np.arange(m_full), n - 1)
            rj = rj + (rj >= si)
            key = rk[si] * (rk.max() + 1) + rk[rj]           # tied likeliest pairs: the first in node order
            best = []
            for e in range(E):
                f = np.insert(u[e, 1:], pos[e], u[e, 0])
                top = np.flatnonzero(f == f.max())
                best.append(top[key[top].argmin()])
            si, rj = si[best], rj[best]
            snd = si == np.array([idx[a] for a, _, _ in ev])
            rec = rj == np.array([idx[c] for _, c, _ in ev])
            both = snd & rec
            out.update({"residuals": [r(-2 * v) for v in lp], "ranks": rank.tolist(),
                        "predicted": [(names[i], names[j]) for i, j in zip(si, rj)],
                        "matched": [(bool(a), bool(c)) for a, c in zip(snd, rec)],
                        "match": {"sender": r(snd.mean()), "receiver": r(rec.mean()), "both": r(both.mean())}})
            diag = (f"; the likeliest pair was right for {r(100 * both.mean())}% of events (sender "
                    f"{r(100 * snd.mean())}%, receiver {r(100 * rec.mean())}%), median rank {float(np.median(rank)):g}")
        risk = "all" if controls is None else f"{controls} sampled"
        session.say_table(["term", "coef", "se", "z", "p", "exp(coef)"],
                          [[t, v["coef"], "fixed" if v.get("fixed") else v["se"], v["z"], v["p"], v["exp"]]
                           for t, v in coefs.items()],
                          f"relational event model ({'ordinal' if ordinal else 'with times'}"
                          f"{', posterior mode' if method == 'bpm' else ''}): {E} events among "
                          f"{n} nodes, {risk} of {m_full} pairs per event; log-likelihood {r(ll)} "
                          f"({'no effects' if ordinal else 'one rate'}: "
                          f"{r(ll0)}), AIC {r(aic)}, AICc {r(aicc)}, BIC {r(bic)}{diag}")
        sig = sorted((t for t, v in coefs.items() if v["p"] is not None and v["p"] < 0.05),
                     key=lambda t: -abs(coefs[t]["z"]))
        if sig:
            print("  strongest: " + "; ".join(
                f"{t} x{coefs[t]['exp']}" for t in sig[:3]) + " (rate multiplier per unit)")
        return out

    @cmd
    def simulateEvents(model, events=None, coef=None, prefix=None, nodes=None, until=None, seed=None):
        """Simulates a relational event sequence from a relationalEvents fit,
        or from terms with coefficients you choose (a model without data).
        Each step draws the next pair with chance proportional to exp(b . x),
        the statistics counted over every event so far, after a waiting time
        with rate the sum of exp(b . x) (after an ordinal fit only the order
        means much). Node and edge covariates are read from the graph's
        fields now, so change a field to simulate an intervention. Returns
        the events as (sender, receiver, time), prefix included.

        Arguments:
            model    a relationalEvents result, or a term or list of terms
                     as relationalEvents' stats= takes them
            events   how many new events to draw (default: as many as the
                     fitted data had)
            coef     coefficients: {term: value} replacing some of the fit's
                     (unnamed terms of a list are 0), or a list in the
                     terms' order
            prefix   observed events (as relationalEvents takes them) to
                     continue: kept as they are, new events follow
            nodes    the nodes taking part (nodes or names); default: the
                     fit's, else every node in the graph
            until    stop at this time instead of after `events` events
            seed     random seed

        Example: simulateEvents(fit, coef={"PSAB-BA": 0}, seed=1)"""
        gr = session.graph
        default, names, count = None, None, None
        if isinstance(model, dict) and "coefficients" in model:
            labels = list(model["coefficients"])
            default = {t: v["coef"] for t, v in model["coefficients"].items()}
            names, count = model.get("names"), model["events"]
        else:
            labels = [model] if isinstance(model, str) else list(model)
            if coef is None:
                raise GuessError("simulateEvents: give coef= for a list of terms")
        if nodes is not None:
            names = sorted({x._name if isinstance(x, Node) else str(x) for x in nodes})
        if names is None:
            names = sorted(v._name for v in gr._nodes_list())
        if len(names) < 2:
            raise GuessError("simulateEvents needs at least two nodes")
        idx = {x: i for i, x in enumerate(names)}
        terms = parse_terms(gr, labels, None, names, "simulateEvents")
        labels = [t for t, _, _ in terms]
        if isinstance(coef, dict):
            bad = [t for t in coef if t not in labels]
            if bad:
                raise GuessError(f"simulateEvents: no term {bad[0]!r} in the model ({', '.join(labels)})")
            b = np.array([coef.get(t, (default or {}).get(t, 0.0)) for t in labels], float)
        elif coef is not None:
            b = np.atleast_1d(np.asarray(coef, float))
            if len(b) != len(labels):
                raise GuessError(f"simulateEvents: coef= needs {len(labels)} numbers ({', '.join(labels)})")
        else:
            b = np.array([default[t] for t in labels], float)
        pre = read_events(gr, prefix, "simulateEvents") if prefix is not None else []
        for a, c, _ in pre:
            if a not in idx or c not in idx:
                raise GuessError(f"simulateEvents: prefix event {a} -> {c} involves a node outside the model")
        if events is None and until is None:
            if count is None:
                raise GuessError("simulateEvents: give events= or until=")
            events = count
        n = len(names)
        pairs = np.argwhere(~np.eye(n, dtype=bool))
        endo = [(k, kind) for k, (_, kind, _) in enumerate(terms) if kind != "static"]
        base = sum((arg * b[k] for k, (_, kind, arg) in enumerate(terms) if kind == "static"), np.zeros((n, n)))
        h = History(n)
        for a, c, _ in pre:
            h.add(idx[a], idx[c])
        rng = np.random.default_rng(seed)
        t = pre[-1][2] if pre else 0.0
        out, new = [tuple(e) for e in pre], 0
        while events is None or new < events:
            u = base + sum((b[k] * h.stat(kind) for k, kind in endo), np.zeros((n, n)))
            u = u[pairs[:, 0], pairs[:, 1]]
            top = u.max()
            w = np.exp(u - top)
            Z = w.sum()
            t += rng.exponential() / (Z * math.exp(min(top, 700)))
            if until is not None and t > _when(until):
                break
            i, j = pairs[rng.choice(len(w), p=w / Z)]
            h.add(i, j)
            out.append((names[i], names[j], float(t)))
            new += 1
        return out

    @cmd
    def pShiftCount(events):
        """Counts Gibson's (2003) participation shifts: how each event
        follows the one before. After A -> B the next event can be B -> A
        (AB-BA, turn receiving), B -> Y (AB-BY), X -> A or X -> B (AB-XA,
        AB-XB, turn usurping), X -> Y (AB-XY) or A -> Y (AB-AY, turn
        continuing); a repeat of A -> B is no shift. As tsna's
        pShiftCount, events from one sender at the same time (and end,
        when given) are one event to the group ("0"): AB-B0, AB-X0, AB-A0
        and, after one, A0-X0, A0-XA, A0-XY and A0-AY. Events are in time
        order (then end; same-time events keep their order).
        Returns {shift: count} in Gibson's order.

        Arguments:
            events   an edge field of times, a list of (sender, receiver,
                     time) or (sender, receiver, time, end), or a CSV file
                     of those columns, as relationalEvents takes them

        Example: pShiftCount(time)"""
        ev = read_events(session.graph, events, "pShiftCount")
        ends = getattr(ev, "ends", None) or [None] * len(ev)
        order = sorted(range(len(ev)), key=lambda k: (ev[k][2], -math.inf if ends[k] is None else ends[k]))
        size = Counter((ev[k][0], ev[k][2], ends[k]) for k in order)
        turns, done = [], set()
        for k in order:
            a, b, t = ev[k]
            key = (a, t, ends[k])
            if size[key] == 1:
                turns.append((a, b))
            elif key not in done:                       # several at once from one sender: to the group
                done.add(key)
                turns.append((a, None))
        counts = dict.fromkeys(GIBSON, 0)
        for (a, b), (x, y) in zip(turns, turns[1:]):
            if (x, y) == (a, b):
                continue
            if b is None:
                key = "A0-AY" if x == a else "A0-X0" if y is None else "A0-XA" if y == a else "A0-XY"
            elif y is None:
                key = "AB-A0" if x == a else "AB-B0" if x == b else "AB-X0"
            else:
                key = "AB-" + ("A" if x == a else "B" if x == b else "X") + ("A" if y == a else "B" if y == b else "Y")
            counts[key] += 1
        session.say_table(["shift", "count"], [[k, v] for k, v in counts.items()],
                          f"participation shifts over {len(turns)} events")
        return counts
