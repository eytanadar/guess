"""Egocentric ERGMs (statnet's ergm.ego and egor): ego-network samples held as
ego data, their descriptives, and an ERGM fitted from them by Krivitsky & Morris
(2017): each ego's share of the model's statistics, averaged over the egos and
scaled to a pseudo-population of egos, with the -log N' edges offset (Krivitsky,
Handcock & Morris 2011) and standard errors that count the sampling of egos.
Written from the papers and the packages' documentation, not their GPL code."""
import csv
import math
from collections import Counter

import numpy as np

from .formula import as_formula, takes_formula
from .model import GuessError


class EgoData:
    """Egocentric data: egos (a dict of fields each), the alters each ego named (dicts)
    and, when surveyed, the ties among each ego's alters (pairs of positions in its
    alter list; None: not surveyed)."""

    def __init__(self, ids, egos, alters, ties=None):
        self.ids, self.egos, self.alters, self.ties = ids, egos, alters, ties

    @property
    def fields(self):
        return sorted({k for d in self.egos for k in d} | {k for a in self.alters for d in a for k in d})

    def degrees(self):
        return np.array([len(a) for a in self.alters])

    def __len__(self):
        return len(self.egos)

    def __repr__(self):
        t = ("no alter-alter ties" if self.ties is None else
             f"{sum(len(t) for t in self.ties)} alter-alter ties")
        return (f"ego data: {len(self.egos)} egos, {sum(len(a) for a in self.alters)} alters, {t}; "
                f"fields {', '.join(self.fields) or '(none)'}")


def _cell(v):
    v = v.strip()
    if v == "" or v.upper() == "NA":
        return None
    for f in (int, float):
        try:
            return f(v)
        except ValueError:
            pass
    return v


def _table(x, what):
    """Rows (dicts) of a CSV file's path or of a list of dicts."""
    if isinstance(x, str):
        try:
            with open(x, newline="", encoding="utf-8-sig") as fh:
                return [{k: _cell(v or "") for k, v in r.items()} for r in csv.DictReader(fh)]
        except OSError:
            raise GuessError(f"{what}: can't read {x!r}") from None
    if isinstance(x, (list, tuple)) and all(isinstance(r, dict) for r in x):
        return [dict(r) for r in x]
    raise GuessError(f"{what}: give a CSV file's path or a list of rows ({{column: value}})")


def read_ego(egos, alters, aaties, egoID, alterID, source, target):
    """EgoData from tables as egor() takes them: egos (one row each), alters (one row per
    alter named, with its ego's id) and optional alter-alter ties (ego id, two alter ids)."""
    E, A = _table(egos, "egos"), _table(alters, "alters")
    for rows, what, col in ((E, "egos", egoID), (A, "alters", egoID)):
        if rows and col not in rows[0]:
            raise GuessError(f"{what}: no column {col!r} (columns: {', '.join(rows[0])}); egoID= names it")
    ids = [r.pop(egoID) for r in E]
    at = {e: k for k, e in enumerate(ids)}
    if len(at) != len(ids):
        raise GuessError("egos: each ego id should appear once")
    alt = [[] for _ in ids]
    names = [{} for _ in ids]
    for r in A:
        e = r.pop(egoID)
        if e not in at:
            raise GuessError(f"alters: ego {e!r} isn't among the egos")
        k = at[e]
        if alterID in r:
            names[k][r.pop(alterID)] = len(alt[k])
        alt[k].append(r)
    ties = None
    if aaties is not None:
        ties = [[] for _ in ids]
        for r in _table(aaties, "aaties"):
            e, a, b = r.get(egoID), r.get(source), r.get(target)
            if e not in at or a not in names[at[e]] or b not in names[at[e]]:
                raise GuessError(f"aaties: {e!r}: {a!r} - {b!r} isn't a tie between two of that ego's alters "
                                 f"(columns {egoID}, {source}, {target}; alters need {alterID})")
            ties[at[e]].append((names[at[e]][a], names[at[e]][b]))
    return EgoData(ids, E, alt, ties)


def read_wide(egos, count, aaties, egoID):
    """EgoData from one wide table (egor's onefile_to_egor): a row per ego; alter k's
    fields in columns <field><k> (k = 1..count), an alter existing when any of them has a
    value; with aaties a column prefix, a tie between alters a and b where <prefix><a><b>
    (or <prefix><a>_<b>) is neither empty nor 0. Other columns are the ego's fields."""
    import re
    rows = _table(egos, "egos")
    if not rows:
        raise GuessError("egos: the table is empty")
    if egoID not in rows[0]:
        raise GuessError(f"egos: no column {egoID!r} (columns: {', '.join(rows[0])}); egoID= names it")
    sep = "_?" if count < 10 else "_"           # two digits run together only below 10 alters
    tie_col = re.compile(re.escape(str(aaties)) + r"(\d+)" + sep + r"(\d+)$") if aaties else None
    alter_col = re.compile(r"(.*?\D)(\d+)$")
    ties, slots, own = {}, {}, []
    for col in rows[0]:
        t = tie_col.match(col) if tie_col else None
        m = alter_col.match(col)
        if t and 1 <= int(t[1]) <= count and 1 <= int(t[2]) <= count and t[1] != t[2]:
            ties[col] = (int(t[1]), int(t[2]))
        elif m and 1 <= int(m[2]) <= count and col != egoID:
            slots.setdefault(int(m[2]), {})[col] = m[1]
        else:
            own.append(col)
    if not slots:
        raise GuessError(f"egos: no alter columns (<field>1 .. <field>{count}, such as age1)")
    E, A, T = [], [], []
    for r in rows:
        E.append({c: r[c] for c in own})
        named = set()
        for k in sorted(slots):
            d = {stem: r[col] for col, stem in slots[k].items()}
            if any(v is not None for v in d.values()):
                A.append({egoID: r[egoID], "alterID": k, **d})
                named.add(k)
        seen = set()                             # close12 and close21 are one tie
        for col, (a, b) in ties.items():
            if a in named and b in named and r[col] not in (None, 0, "0", False) and (min(a, b), max(a, b)) not in seen:
                seen.add((min(a, b), max(a, b)))
                T.append({egoID: r[egoID], "Source": a, "Target": b})
    return read_ego(E, A, T if aaties else None, egoID, "alterID", "Source", "Target")


def from_graph(graph, n, seed, replace, fields):
    """Ego data of n of the graph's nodes (all, in order, when n is None): each node's
    neighbours (ties' direction ignored) and the ties among them."""
    nodes = graph._nodes_list()
    if fields is None:
        fields = [f for f, fd in graph.node_schema.items() if not fd.builtin]
    else:
        fields = [fields] if isinstance(fields, str) else list(fields)
        bad = [f for f in fields if f not in graph.node_schema]
        if bad:
            raise GuessError(f"no node field {bad[0]!r}")
    idx = {v: i for i, v in enumerate(nodes)}
    nb = [set() for _ in nodes]
    for e in graph._edges_list():
        i, j = idx.get(e._n1), idx.get(e._n2)
        if i is not None and j is not None and i != j:
            nb[i].add(j)
            nb[j].add(i)
    if n is None:
        pick = list(range(len(nodes)))
    else:
        n = int(n)
        if n < 1 or (n > len(nodes) and not replace):
            raise GuessError(f"n: from 1 to {len(nodes)} egos (replace=true samples with replacement)")
        pick = sorted(np.random.default_rng(seed).choice(len(nodes), n, replace=bool(replace)).tolist())
    rec = [{f: graph.node_schema[f].get(v) for f in fields} for v in nodes]
    alters, ties = [], []
    for i in pick:
        al = sorted(nb[i])
        pos = {j: k for k, j in enumerate(al)}
        alters.append([dict(rec[j]) for j in al])
        ties.append([(pos[a], pos[b]) for a in al for b in nb[a] if b in pos and a < b])
    return EgoData([nodes[i]._name for i in pick], [dict(rec[i]) for i in pick], alters, ties)


def resample(ego, n, seed, replace):
    n = len(ego) if n is None else int(n)
    if n < 1 or (n > len(ego) and not replace):
        raise GuessError(f"n: from 1 to {len(ego)} egos (replace=true samples with replacement)")
    pick = np.random.default_rng(seed).choice(len(ego), n, replace=bool(replace)).tolist()
    return EgoData([ego.ids[i] for i in pick], [ego.egos[i] for i in pick], [ego.alters[i] for i in pick],
                   None if ego.ties is None else [ego.ties[i] for i in pick])


# ---- each ego's share of the statistics ---------------------------------------------

def _shared(ego):
    """Per ego, each alter's partners shared with the ego (its ties to the other alters)."""
    out = []
    for al, tt in zip(ego.alters, ego.ties):
        s = np.zeros(len(al))
        for a, b in tt:
            s[a] += 1
            s[b] += 1
        out.append(s)
    return out


def ego_stats(ego, formula):
    """(statistic names, H): H[i] is ego i's share of each statistic, so that a whole
    network's statistic is the sum of H over its nodes (Krivitsky & Morris 2017). A
    dyad-independent term's tie is shared by its two ends; a degree term belongs to the
    node; a tie's shared partners (esp, gwesp, transitiveties) need the alter-alter ties."""
    from . import ergm as E
    # nodes: the egos, then each distinct alter: a dyad-independent term needs only their fields
    profiles, prof_of = {}, []
    for al in ego.alters:
        row = []
        for d in al:
            key = tuple(sorted(d.items(), key=lambda kv: kv[0]))
            row.append(profiles.setdefault(key, len(ego.egos) + len(profiles)))
        prof_of.append(row)
    recs = ego.egos + [dict(k) for k in profiles]

    def values(name, numeric):
        vals = [r.get(name) for r in recs]
        if all(v is None for v in vals):
            raise GuessError(f"no ego or alter field {name!r} (fields: {', '.join(ego.fields)})")
        if numeric:
            try:
                return np.array([float(v) for v in vals])
            except (TypeError, ValueError):
                raise GuessError(f"{name} should be numeric for every ego and alter") from None
        return vals
    terms = E.parse(as_formula(formula), None, list(range(len(recs))), False, values=values)
    Z = np.zeros((len(recs), len(recs)))
    deg = ego.degrees()
    sp = None

    def share(t):
        nonlocal sp
        if t.offset:
            raise GuessError("ergmEgo takes no offset(...) terms (it has its own, netsize.adj)")
        if isinstance(t, E.Curved):
            return share(t.base)
        if isinstance(t, E.Stacked):
            return np.concatenate([share(p) for p in t.parts], 1)
        if not t.dependent:
            return np.array([0.5 * sum((t.one(Z, i, j, False) for j in prof_of[i]), np.zeros(len(t.names)))
                             for i in range(len(ego))])
        if isinstance(t, E.NodeTerm) and t.which == "both":
            F = t.f(np.arange(max(deg.max(initial=0), 1)))
            cum = np.vstack([np.zeros(F.shape[1]), np.cumsum(F, 0)])
            g0 = (np.array([lo <= 0 < hi for lo, hi in t.ranges], float) if isinstance(t, E.Degree)
                  else np.zeros(F.shape[1]))
            w = np.ones(len(recs)) if t.mask is None else t.mask
            return (g0 + cum[deg]) * w[:len(ego), None]
        closure = ((isinstance(t, E.SharedPartners) and t.items == "esp") or isinstance(t, E.Triangle)
                   or (isinstance(t, E.ClosedTies) and not t.cyclical))
        if closure:
            if ego.ties is None:
                raise GuessError(f"{t.names[0]} needs the ties among each ego's alters (aaties=)")
            sp = _shared(ego) if sp is None else sp
            if isinstance(t, E.Triangle):
                return np.array([[len(tt) / 3] for tt in ego.ties])
            if isinstance(t, E.ClosedTies):
                return np.array([[0.5 * float((s > 0).sum())] for s in sp])
            return np.array([0.5 * t.f(s).sum(0) if len(s) else np.zeros(len(t.names)) for s in sp])
        raise GuessError(f"{t.names[0]}: can't be counted from ego data; ergmEgo takes edges, nodecov, "
                         "nodefactor, nodematch, nodemix, absdiff, absdiffcat, degree, degrange, concurrent, "
                         "isolates, kstar, gwdegree and, with alter-alter ties, triangle, esp, gwesp, "
                         "transitiveties")
    H = np.concatenate([share(t) for t in terms], 1) if terms else np.zeros((len(ego), 0))
    return [nm for t in terms for nm in t.names], H


# ---- the pseudo-population ------------------------------------------------------------

def population(ego, formula, size):
    """(terms, Problem) on a pseudo-population of egos: each ego round(size / n) times,
    no ties; the terms start with netsize.adj, an offset edges term."""
    from . import ergm as E
    copies = max(1, round(size / len(ego)))
    N = copies * len(ego)
    if N > E.MAX_NODES:
        raise GuessError(f"the pseudo-population would have {N} nodes; ERGMs here handle up to {E.MAX_NODES}")

    def values(name, numeric):
        vals = [ego.egos[p % len(ego)].get(name) for p in range(N)]
        if numeric:
            try:
                return np.array([float(v) for v in vals])
            except (TypeError, ValueError):
                raise GuessError(f"{name} should be numeric for every ego") from None
        return vals
    ns = E.Edges(["netsize.adj"])
    ns.offset = True
    terms = [ns] + E.parse(as_formula(formula), None, list(range(N)), False, values=values)
    return terms, E.Problem(np.zeros((N, N)), np.ones((N, N), bool), terms, False)


def _match(X, w, t, off):
    """theta with sum(w p X) = t, p the logistic of X theta + off: a dyad-independent
    ERGM's MLE for the statistics t (a concave problem: Newton with step halving).
    Returns (theta, inverse information)."""
    th = np.zeros(X.shape[1])

    def ll(th):
        return float(th @ t - np.sum(w * np.logaddexp(0, X @ th + off)))
    cur, H = ll(th), np.eye(len(th))
    for _ in range(100):
        p = 1 / (1 + np.exp(-(X @ th + off)))
        H = X.T @ (X * (w * p * (1 - p))[:, None])
        step = np.linalg.lstsq(H, t - X.T @ (w * p), rcond=None)[0]
        for _h in range(40):
            new = ll(th + step)
            if new >= cur - 1e-12:
                break
            step = step / 2
        th, cur = th + step, new
        if np.max(np.abs(step), initial=0) < 1e-10:
            break
    return th, np.linalg.pinv(H)


def fit(ego, formula, popsize, ppopsize, mcmc, seed, init, maxit, verbose):
    """The ergmEgo fit's parts: (terms, problem, theta, ergm covariance, covariance with
    sampling, statistic estimates m, their covariance V, estimate's result dict, notes)."""
    from . import ergm as E
    n = len(ego)
    if n < 2:
        raise GuessError("ergmEgo needs at least two egos")
    popsize = float(popsize)
    if popsize <= 0:
        raise GuessError("popsize: the population's size, or 1 (the default) for coefficients per capita")
    size = ppopsize if ppopsize is not None else (popsize if popsize != 1 else n)
    terms, prob = population(ego, formula, float(size))
    N = len(prob.y)
    statnames, H = ego_stats(ego, formula)
    if statnames != [nm for t in terms[1:] for nm in t.names]:
        # shortcut: factor levels come from the egos; take ego and alter values together if surveys need it
        raise GuessError("a factor term's levels differ between the egos and the alters (a value only alters "
                         "have?): give them with levels=")
    H = np.column_stack([ego.degrees() / 2, H])          # netsize.adj counts ties, as edges
    m = N * H.mean(0)                                    # the statistics scaled to the pseudo-population
    V = N * N * np.cov(H, rowvar=False, ddof=1).reshape(len(m), len(m)) / n
    empty = np.concatenate([t.empty(N) for t in terms])
    names = E.coef_names(terms)
    off = 0.0 - math.log(N / popsize)
    notes = []
    if not any(t.dependent for t in terms):
        X, _, w = prob.mple_design()                     # the kernel's distinct rows and counts, if it can
        rows, inv = np.unique(X, axis=0, return_inverse=True)
        th, cov = _match(rows[:, 1:], np.bincount(inv.ravel(), weights=w), (m - empty)[1:], off * rows[:, 0])
        theta = np.concatenate([[off], th])
        C = np.full((len(names), len(names)), np.nan)
        C[1:, 1:] = cov
        if np.any(np.abs(th) > 25):
            notes.append("Some estimates are very large: no ego reported ties of that kind (or every one did).")
        r = {"theta": theta, "cov": C, "fixed": np.r_[True, np.zeros(len(th), bool)], "notes": [],
             "method": "maximum likelihood (the terms are dyad-independent: exact)", "loglik": None}
    else:
        # the start: the dyad-independent terms fitted to their targets, and a network drawn from that
        # fit (on the empty network a closure term can't change, so it would look inestimable)
        at, cols = 1, []                                 # statistic 0 is netsize.adj
        for t in terms[1:]:
            if not t.dependent:
                cols += range(at, at + len(t.names))
            at += len(t.names)
        # a row per dyad, as the draw below needs each dyad's, but of the dyad-independent terms only
        # (their matrices exist already; the dependent terms' would be n x n products)
        X, _ = E.Problem(prob.y, prob.free, [terms[0]] + [t for t in terms[1:] if not t.dependent], False).mple_rows()
        rows, w = np.unique(X, axis=0, return_counts=True)
        th, _ = _match(rows[:, 1:], w.astype(float), (m - empty)[cols], off * rows[:, 0])
        statnames = [nm for t in terms for nm in t.names]
        start = init if init is not None else {statnames[c]: float(v) for c, v in zip(cols, th)}
        ii, jj = np.nonzero(prob.free)
        hit = np.random.default_rng(seed).random(len(ii)) < 1 / (1 + np.exp(-(X[:, 1:] @ th + off * X[:, 0])))
        y = np.zeros_like(prob.y)
        y[ii[hit], jj[hit]] = 1
        prob = E.Problem(y + y.T, prob.free, terms, False)
        samples, interval, burnin = mcmc
        r = E._estimate([prob], "MLE", samples, interval, burnin, seed, offsetCoef=[off], init=start,
                        target=list(m - empty), maxit=maxit, verbose=verbose, loglik=False)
        r["observed"] = m - empty                       # what the samples aim at (ergmDiagnostics)
        theta = r["theta"]
        # the fit's last sample is short for a covariance (few effective draws on a big pseudo-population),
        # and the sandwich below squares its error: take the ERGM covariance from a chain run into the
        # fitted model and sampled 4 times as sparsely
        # shortcut: a fixed 4x; statnet grows the sample to an effective size, do that if s.e. still wander
        e, rng = E.eta(terms, theta), np.random.default_rng(seed + 1)
        A, _, _ = E.simulate(prob, e, 10 * burnin, rng)
        G = E.sample_stats([E.Problem(A, prob.free, terms, False)], e, samples, 4 * interval, burnin, rng)
        est = ~r["fixed"] & np.isfinite(theta)
        J = E.jac(terms, np.where(np.isfinite(theta), theta, 0.0))[:, est]
        r["cov"][np.ix_(est, est)] = np.linalg.pinv(np.cov((G @ J).T).reshape(int(est.sum()), -1))
    est = ~r["fixed"] & np.isfinite(theta)
    J = E.jac(terms, np.where(np.isfinite(theta), theta, 0.0))[:, est]
    C = r["cov"][np.ix_(est, est)]
    cov = np.full_like(r["cov"], np.nan)
    cov[np.ix_(est, est)] = C @ J.T @ V @ J @ C
    return terms, prob, theta, r["cov"], cov, m, V, r, notes


def degree_table(ego, by, scaleto, prob):
    """Rows {degree, count} of the egos' degrees (by: a column per value of an ego field)."""
    deg = ego.degrees()
    top = int(deg.max(initial=0))
    scale = (float(scaleto) / len(ego)) if scaleto is not None else 1.0
    groups = {"count": np.ones(len(ego), bool)}
    if by is not None:
        vals = [e.get(by) for e in ego.egos]
        if all(v is None for v in vals):
            raise GuessError(f"by: no ego field {by!r} (fields: {', '.join(ego.fields)})")
        groups = {str(v): np.array([x == v for x in vals]) for v in sorted(set(vals), key=lambda v: (str(type(v)), v))}
    rows = []
    for k in range(top + 1):
        row = {"degree": k}
        for g, sel in groups.items():
            c = float(np.sum(deg[sel] == k))
            row[g] = round(c / max(1, sel.sum()), 4) if prob else (round(c * scale, 4) if scaleto is not None else int(c))
        rows.append(row)
    return rows


def mixing(ego, field):
    """{ego value: {alter value: ties}} from the egos' reports: every ego-alter tie counts
    once, in the ego's row (a tie between two egos is reported twice)."""
    out = {}
    for e, al in zip(ego.egos, ego.alters):
        a = e.get(field)
        row = out.setdefault(a, Counter())
        for d in al:
            row[d.get(field)] += 1
    if all(k is None for k in out):
        raise GuessError(f"no ego field {field!r} (fields: {', '.join(ego.fields)})")
    return {a: dict(r) for a, r in out.items()}


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def check(ego):
        if not isinstance(ego, EgoData):
            raise GuessError("give ego data: egoSample(...) or egoData(egos, alters)")
        return ego

    @cmd
    def egoSample(n=None, seed=0, replace=False, fields=None, data=None):
        """Ego data from the graph, as a survey of egos would collect it
        (egor's as.egor): for each ego its fields, its alters (neighbours,
        with their fields) and the ties among its alters. Ties' direction
        is ignored. With data= it samples egos from ego data instead (the
        workshop's resampling). ergmEgo fits an ERGM to the result.

        Arguments:
            n        how many egos (default: every node, or every ego of
                     data=)
            seed     random seed for the sample
            replace  true samples with replacement (an ego may repeat)
            fields   the node fields to keep (default: all but the
                     built-in ones such as color and x)
            data     ego data to sample egos from, instead of the graph

        Example: e = egoSample(50, seed=1)"""
        if data is not None:
            return resample(check(data), n, seed, replace)
        return from_graph(session.graph, n, seed, replace, fields)

    @cmd
    def egoData(egos, alters, aaties=None, egoID="egoID", alterID="alterID", source="Source", target="Target"):
        """Ego data from survey tables, as egor() reads them: one row per
        ego, one row per alter an ego named (with that ego's id), and
        optionally the ties among each ego's alters. Columns other than
        the ids are fields. ergmEgo fits an ERGM to the result. With alters
        a number, egos is one wide file instead (egor's onefile_to_egor): a
        row per ego, alter k's fields in columns ending in k (age1 .. age5
        give the alters' age), and aaties the prefix of the alter-alter tie
        columns (close12, close13, ... or close1_2: a tie unless empty or 0).
            e = egoData("gss.csv", 5, aaties="close", egoID="id")

        Arguments:
            egos     the egos: a CSV file's path or a list of rows
                     ({column: value})
            alters   the alters, one row each, as egos; or how many alter
                     slots the wide file egos has
            aaties   the ties among an ego's alters: ego id, and the two
                     alters' ids (needed for triangle, esp, gwesp); for a
                     wide file, the tie columns' prefix
            egoID    the column holding the ego's id (in all three)
            alterID  the alters' column of their ids (used by aaties)
            source   aaties' column of the first alter
            target   aaties' column of the second alter

        Example: e = egoData("egos.csv", "alters.csv", "aaties.csv")"""
        if isinstance(alters, int) and not isinstance(alters, bool):
            if alters < 1:
                raise GuessError("egoData: give at least 1 alter slot")
            return read_wide(egos, alters, aaties, egoID)
        return read_ego(egos, alters, aaties, egoID, alterID, source, target)

    @cmd
    def makeFromEgoData(data):
        """Replace the graph with ego data's ego networks, side by side (egor's
        as_igraph): each ego, its alters (a node each, even when two egos
        name the same person) and the ties among them. Nodes keep the egos'
        and alters' fields, plus role ("ego" or "alter") and ego (the ego's
        id), so egoStats(family, nodes=(role == "ego")) describes the egos'
        networks: size, density, the alters' make-up and diversity.

        Arguments:
            data  ego data (egoData or egoSample)

        Example: makeFromEgoData(e)"""
        import re
        from .interop import _infer_type
        from .model import STRING, scatter_position, note
        ego = check(data)
        gr = session.graph
        gr.clear()
        recs = []                                   # (name, fields, ego id, role)
        edges = []
        for k, eid in enumerate(ego.ids):
            name = "ego_" + re.sub(r"\W", "_", str(eid))
            recs.append((name, ego.egos[k], eid, "ego"))
            for a, d in enumerate(ego.alters[k]):
                recs.append((f"{name}_{a + 1}", d, eid, "alter"))
                edges.append((name, f"{name}_{a + 1}"))
            edges += [(f"{name}_{a + 1}", f"{name}_{b + 1}") for a, b in (ego.ties[k] if ego.ties else [])]
        from .gexf import _field_name
        fname = {}                                  # age.years -> age_years, as the CSV readers name columns
        for f in ego.fields:
            typ = _infer_type(r[1].get(f) for r in recs) or STRING
            fname[f] = _field_name(f, gr.node_schema)
            gr.addNodeField(fname[f], typ, None)
        gr.addNodeField("ego", STRING, "")
        gr.addNodeField("role", STRING, "")
        for name, d, eid, role in recs:
            v = gr.addNode(name)
            v.x, v.y = scatter_position(name)
            for f, x in d.items():
                setattr(v, fname[f], str(x) if x is not None and gr.node_schema[fname[f]].type == STRING else x)
            v.ego, v.role = str(eid), role
        for a, b in edges:
            gr.addEdge(a, b, False)
        session.scene()
        note(f"{len(ego)} ego networks: {len(gr._nodes)} nodes, {len(gr._edges)} edges")

    @cmd
    def egoDegrees(data, by=None, scaleto=None, prob=False):
        """The egos' degree distribution (the number of alters each named),
        as egor's degreedist. Returns a table: a row per degree.

        Arguments:
            data     ego data (egoSample or egoData)
            by       an ego field: a column per value
            scaleto  scale the counts to a population of this size
            prob     true gives proportions (of each column's egos)

        Example: egoDegrees(e, by="sex")"""
        from .outformats import Formatted, to_format
        return Formatted(degree_table(check(data), by, scaleto, prob), to_format(session, "table"))

    @cmd
    def egoMixing(data, field, rowprob=False, show=True):
        """Mixing by a field from the egos' reports: how many of each value's
        egos' alters have each value. A tie between two sampled egos counts
        once from each. Returns {ego value: {alter value: count}}.

        Arguments:
            data     ego data (egoSample or egoData)
            field    a field of egos and alters
            rowprob  true divides each row by its total
            show     true prints the table

        Example: egoMixing(e, "race", rowprob=true)"""
        out = mixing(check(data), field)
        if rowprob:
            out = {a: {b: round(c / sum(r.values()), 4) for b, c in r.items()} if r else {} for a, r in out.items()}
        if show and out:
            keys = sorted({k for r in out.values() for k in r} | set(out), key=lambda v: (str(type(v)), v))
            session.say_table([field] + [str(k) for k in keys],
                              [[str(a)] + [str(out[a].get(b, 0)) for b in keys] for a in keys if a in out],
                              ann=f"egos (rows) by their alters' {field} (columns)")
        return out

    @cmd
    def egoHomophily(data, field):
        """How much more often egos name alters like themselves than chance
        would give: the odds that an ego-alter pair matches on field, over the
        odds that two egos paired at random (every ego with every other) match.
        1 is no homophily; 2 means matching is twice as likely in the odds.
        Pairs with a value missing are left out. Returns {"oddsRatio",
        "observed" (share of ego-alter pairs that match), "chance" (share of
        random pairs that match)}.

        Arguments:
            data   ego data (egoSample or egoData)
            field  a field of egos and alters

        Example: egoHomophily(e, "race")"""
        ego = check(data)
        same = diff = 0
        for e, al in zip(ego.egos, ego.alters):
            a = e.get(field)
            for d in al:
                if a is not None and d.get(field) is not None:
                    same += d.get(field) == a
                    diff += d.get(field) != a
        counts = Counter(e.get(field) for e in ego.egos if e.get(field) is not None)
        n = sum(counts.values())
        pairs = n * (n - 1)
        match = sum(c * (c - 1) for c in counts.values())
        if not same + diff or not pairs:
            raise GuessError(f"egoHomophily: no ego-alter pairs or egos with a value of {field!r}")
        if not diff or not match or match == pairs:
            raise GuessError("egoHomophily: the odds ratio is undefined (no mismatched pairs, or every random pair "
                             "matches or none do)")
        orr = (same / diff) / (match / (pairs - match))
        return {"oddsRatio": orr, "observed": same / (same + diff), "chance": match / pairs}

    @cmd
    @takes_formula(formula="terms")
    def ergmEgo(data, formula, popsize=1, ppopsize=None, samples=500, interval=None,
                burnin=None, seed=0, init=None, maxit=None, verbose=False):
        """Fits an ERGM from ego data (Krivitsky & Morris 2017, as statnet's
        ergm.ego): each ego's share of the model's statistics, averaged and
        scaled to a pseudo-population of the egos, gives the statistics the
        model must match. An offset, netsize.adj = -log(N'/popsize), keeps
        the mean degree as the network grows, so the coefficients hardly
        depend on the pseudo-population's size N' once it is a few hundred
        (a larger ppopsize helps with few egos). Standard errors count the
        sampling of egos. The terms are those a node's ego network fixes:
        edges, nodecov, nodefactor, nodematch, nodemix, absdiff, absdiffcat,
        degree, degrange, concurrent, isolates, kstar, gwdegree, and with
        alter-alter ties triangle, esp, gwesp and transitiveties. ergmGOF
        and simulateERGM take the fit. Undirected only.

        Arguments:
            data      ego data (egoSample or egoData)
            formula   the model's terms joined by +
            popsize   the population's size; 1 (the default) gives the
                      edges coefficient per capita; the population's size
                      gives the log-odds of a tie in it
            ppopsize  the pseudo-population's size N' (default popsize,
                      or the number of egos when popsize is 1): each ego
                      appears round(N'/egos) times
            samples   MCMC networks per iteration (degree and closure
                      terms are fitted by MCMC; the rest exactly)
            interval  MCMC steps between networks
            burnin    MCMC steps before the first
            seed      random seed
            init      starting coefficients (MCMC)
            maxit     the most MCMC iterations
            verbose   true prints a line per MCMC iteration

        Example: f = ergmEgo(e, edges + degree(0) + nodematch(race), popsize=1000)"""
        from . import ergm as E
        ego = check(data)
        formula = as_formula(formula)
        size = ppopsize if ppopsize is not None else (popsize if float(popsize) != 1 else len(ego))
        N = max(1, round(float(size) / len(ego))) * len(ego)
        dyads = N * (N - 1) // 2
        mcmc = (int(samples), int(interval or max(50, min(1000, dyads // 20))),
                int(burnin if burnin is not None else max(2000, min(50000, 5 * dyads))))
        E.ENGINES_RUN.clear()
        terms, prob, theta, ecov, cov, m, V, r, notes = fit(ego, formula, popsize, ppopsize, mcmc, seed,
                                                            init, maxit, verbose)
        sampled = (f"\n{len(ego)} egos, {int(ego.degrees().sum())} alters; pseudo-population of {N}"
                   + (f", population {float(popsize):g}" if float(popsize) != 1 else ""))
        f = E.Fit(f"ERGM from ego data: {formula}{sampled}", E.coef_names(terms), theta, cov, r["method"],
                  notes + r["notes"] + ["Standard errors count the sampling of egos (Krivitsky & Morris 2017); "
                                        "fit.ergmCov is the ERGM's alone."],
                  [("ego", prob)], None, r["fixed"])
        f.nodes, f.directed, f.mcmc, f.model = list(range(N)), False, mcmc, formula
        f.engine = E.engine_used()
        f.eta = E.eta(terms, theta)
        f.statnames = [nm for t in terms for nm in t.names]
        f.samples, f.observed = r.get("samples"), r.get("observed")
        f.ego, f.popsize, f.ppopsize = ego, float(popsize), N
        f.m = dict(zip(f.statnames, map(float, m)))
        f.statCov, f.ergmCov = V, ecov
        return f

    return ergmEgo


def sim_population(fit, size):
    """(terms, problem, eta) of an ergmEgo fit on a pseudo-population of about size egos."""
    from . import ergm as E
    terms, prob = population(fit.ego, fit.model, size)
    th = np.array(fit.theta, float)
    th[0] = -math.log(len(prob.y) / fit.popsize)
    return terms, prob, E.eta(terms, th)


def draws(fit, count, seed, size=None):
    """Statistics (absolute, as summary() counts them) of count networks from an ergmEgo
    fit, and their degree distributions; size: the population's (default the fit's N')."""
    from . import ergm as E
    terms, prob, et = sim_population(fit, fit.ppopsize if size is None else size)
    M = len(prob.y)
    dyads = M * (M - 1) // 2
    interval, burnin = max(50, min(1000, dyads // 20)), max(2000, min(50000, 5 * dyads))    # as ergm's
    rng = np.random.default_rng(seed)
    # there's no observed network to start from: a random one with the expected tie count, then
    # a longer burn-in (from the empty network closure terms take many sweeps to build up)
    ii, jj = np.nonzero(prob.free)
    pick = rng.choice(len(ii), min(len(ii), round(fit.m["netsize.adj"] * M / fit.ppopsize)), replace=False)
    A0 = np.zeros((M, M))
    A0[ii[pick], jj[pick]] = 1
    A0 = A0 + A0.T
    A, moved, _ = E.simulate(prob, et, 4 * burnin, rng, start=A0)
    moved = moved + prob.stats(A0)
    empty = np.concatenate([t.empty(M) for t in terms])
    S, D = [], []
    for _ in range(int(count)):
        A, d, _ = E.simulate(prob, et, interval, rng, start=A)
        moved = moved + d
        S.append(empty + moved)
        D.append(A.sum(1).astype(int))
    return len(prob.y), np.array(S), D


def gof(fit, samples, seed):
    """GOF rows of an ergmEgo fit: the model's statistics and the degree distribution
    of networks drawn on the pseudo-population, against the ego data's, scaled to it."""
    from .ergm import gof_row
    N, S, D = draws(fit, samples, seed)
    rows = [r for c, nm in enumerate(fit.statnames) if c > 0 for r in gof_row(f"model {nm}", fit.m[nm], S[:, c])]
    deg = fit.ego.degrees()
    top = int(min(30, max([deg.max(initial=0)] + [d.max(initial=0) for d in D]) + 1))
    obs = np.bincount(deg, minlength=top)[:top] * N / len(fit.ego)
    sim = np.array([np.bincount(d, minlength=top)[:top] for d in D])
    return rows + [r for k in range(top) for r in gof_row(f"degree {k}", obs[k], sim[:, k])]
