"""Observed diffusion: given when each node took up an innovation (a node field
of times, numbers or dates; empty for those who never did), how far did its
contacts lead it?

    adoptionCurve(time)        adopters, people at risk and hazard per period, the
                               cumulative curve, a Bass fit, and whether exposure
                               predicts adopting (discrete-time logistic regression)
    adoptionThresholds(time)   each adopter's exposure when it adopted (its threshold)
                               and Valente's early/late x low/high threshold types
    adoptionInfluence(time)    each adopter's susceptibility and infectiousness

Exposure is the share of a node's contacts (weighted by an edge field if given)
who adopted strictly before it. Written from Valente, "Network Models of the
Diffusion of Innovations" (1995) and "Social network thresholds in the
diffusion of innovations" (Social Networks 1996); Myers, "Spatial interactions:
a simple model of contagion" (2000), with susceptibility and infectiousness adapted from
Valente et al. (2015, Social Science & Medicine) and Vega Yon
and Valente, "netdiffuseR" (2017; our shares are not normalised the way
netdiffuseR's are); Bass, "A new product growth model" (1969);
Allison, "Discrete-time methods for the analysis of event histories" (1982).
"""
import math

import numpy as np

from .model import DOUBLE, EDGE, NODE, STRING, GSet, GuessError, as_field
from .timeline import _num, fmt_time, is_dates, to_time

DIRECTIONS = ("out", "in", "both")


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def g():
        return session.graph

    def table(rows):
        from .outformats import Formatted, to_format
        return Formatted(rows, to_format(session, "table"))

    def read(time, weight=None, direction=None):
        """(nodes, {node: adoption time}, {node: [(influencer, w)]}, show): times
        of dates are in days; show(t) gives a time back as the user wrote it."""
        gr = g()
        f = as_field(gr, time, "adoption analysis", (NODE,))
        if direction is not None and direction not in DIRECTIONS:
            raise GuessError('direction should be "out", "in" or "both"')
        nodes = gr._nodes_list()
        dates = is_dates(f.get(n) for n in nodes)
        at = {}
        for n in nodes:
            t = to_time(f.get(n)) / 86400 if dates and f.get(n) not in (None, "") else _num(f.get(n))
            if t is not None:
                at[n] = t
        if not at:
            raise GuessError(f"no node has an adoption time in {f.name}")
        w = as_field(gr, weight, "weight", (EDGE,)) if weight is not None else None
        nb = {n: [] for n in nodes}
        for e in gr._edges_list():
            a, b = e._n1, e._n2
            if a is b:
                continue
            x = 1.0 if w is None else _num(w.get(e)) or 0.0
            way = direction or ("out" if e._directed else "both")
            if way in ("out", "both"):
                nb[a].append((b, x))       # a names b: b's adoption exposes a
            if way in ("in", "both"):
                nb[b].append((a, x))
        show = (lambda t: fmt_time(t * 86400)) if dates else (lambda t: t)
        return nodes, at, nb, show

    def exposed(n, t, at, nb, count=False):
        """Share (weighted) of n's contacts who adopted strictly before t; None without contacts.
        count=True: their number (total weight) instead, 0 without contacts."""
        tot = sum(x for _, x in nb[n])
        if tot <= 0 and not count:
            return None
        k = sum(x for m, x in nb[n] if at.get(m) is not None and at[m] < t)
        return k if count else k / tot

    def r4(v):
        return None if v is None else round(float(v), 4)

    @cmd
    def adoptionCurve(time, weight=None, direction=None, exposure="share", periods="trend", covariates=None):
        """Follow an innovation through the network. Returns a table with a
        row per period (each distinct adoption time): adopters, cumulative,
        share (of all nodes: the S-shaped curve), atRisk (not yet adopted),
        hazard (adopters / atRisk) and exposure (the mean share of contacts
        who had already adopted, among those at risk). Prints a Bass fit
        (p: adopting on one's own, q: by imitation) and a discrete-time
        logistic regression of adopting in a period on exposure at its start,
        with a linear time trend, among those at risk: is exposure tied to
        adopting beyond the general rise over time? As netdiffuseR's
        diffreg, the regression starts at the second period (the first has
        no earlier adopters to be exposed to) and nodes without contacts
        are in it with exposure 0.

        Arguments:
            time       node field with when each node took the innovation up
                       (a number or a date; empty: never)
            weight     edge field that weighs each contact (default: all
                       count the same)
            direction  on directed ties, which nodes count as contacts:
                       "out" (the nodes it points to, the default), "in"
                       (those pointing to it) or "both"; on undirected ties,
                       all neighbours
            exposure   in the regression: "share" of contacts who had
                       adopted (the default) or "count", their number (total
                       weight), as netdiffuseR's exposure(normalized=FALSE)
            periods    in the regression: "trend" (a linear time trend, the
                       default) or "fixed" (a dummy for each period: period
                       fixed effects, as factor(per))
            covariates  node fields to add to the regression (numbers), e.g.
                       [city]

        Example: adoptionCurve(adopted)"""
        if exposure not in ("share", "count") or periods not in ("trend", "fixed"):
            raise GuessError('adoptionCurve: exposure should be "share" or "count", periods "trend" or "fixed"')
        nodes, at, nb, show = read(time, weight, direction)
        cov = [as_field(g(), c, "covariates", (NODE,)) for c in (covariates or [])]
        bad = next(((c, n) for c in cov for n in nodes if _num(c.get(n)) is None), None)
        if bad:
            raise GuessError(f"adoptionCurve: {bad[1]._name} has no number in {bad[0].name}")
        times = sorted(set(at.values()))
        M, P = len(nodes), len(times)
        rows, X, y, before = [], [], [], 0
        for k, t in enumerate(times):
            risk = [n for n in nodes if n not in at or at[n] >= t]
            ex = [(exposed(n, t, at, nb), at.get(n) == t) for n in risk]
            ex = [(e, a) for e, a in ex if e is not None]
            if k:
                for n in risk:
                    e = exposed(n, t, at, nb, exposure == "count") or 0.0
                    X.append([1.0, e] + ([k] if periods == "trend" else [float(j == k) for j in range(2, P)])
                             + [_num(c.get(n)) for c in cov])
                    y.append(float(at.get(n) == t))
            new = sum(1 for v in at.values() if v == t)
            rows.append({"period": show(t), "adopters": new, "cumulative": before + new,
                         "share": r4((before + new) / M), "atRisk": len(risk), "hazard": r4(new / len(risk)),
                         "exposure": r4(np.mean([e for e, _ in ex])) if ex else None})
            before += new
        # discrete Bass: n_t = (M - N_{t-1}) (p + q N_{t-1} / M), least squares on p and q
        N = np.cumsum([0] + [x["adopters"] for x in rows])[:-1]
        A = np.column_stack([M - N, (M - N) * N / M])
        (p, q), *_ = np.linalg.lstsq(A, [x["adopters"] for x in rows], rcond=None)
        print(f"{len(at)} of {M} nodes adopted over {P} periods; Bass p = {p:.4f} (on their own), "
              f"q = {q:.4f} (imitation)")
        X, y = np.array(X), np.array(y)
        if P > 2 and 0 < y.sum() < len(y) and np.ptp(X[:, 1]) > 0:
            from .inference import _logit
            b, z, _ = _logit(X, y)
            pval = math.erfc(abs(z[1]) / math.sqrt(2))
            per = "time trend" if periods == "trend" else "period"
            print(f"exposure predicts adopting: odds ratio {math.exp(b[1]):.3g} "
                  + ("per adopted contact" if exposure == "count" else "from no contact adopted to all")
                  + f", z = {z[1]:.2f}, p = {pval:.3g} ({len(y)} node-periods at risk, {per} held fixed)"
                  + "".join(f"; {c.name} {b[-len(cov) + i]:.4g} (z = {z[-len(cov) + i]:.2f})"
                            for i, c in enumerate(cov)))
        return table(rows)

    @cmd
    def adoptionThresholds(time, weight=None, direction=None):
        """Store in `threshold` each adopter's exposure when it adopted
        (Valente 1996): the share of its contacts who had adopted strictly
        before it. Empty for those who never adopted or have no contacts. Each
        adopter's `adopter_type` crosses time with threshold: "early, low
        threshold", "early, high threshold", "late, low threshold" or "late,
        high threshold", early and low meaning below the adopters' mean.
        Early adopters with high thresholds held out against little;
        late ones with low thresholds held out though their contacts had
        adopted. Returns the adopters in order of adoption.

        Arguments:
            time       node field with when each node adopted (a number or a
                       date; empty: never)
            weight     edge field that weighs each contact (default: all
                       count the same)
            direction  which nodes count as contacts, as in adoptionCurve:
                       "out", "in" or "both"

        Example: adoptionThresholds(adopted) >> table(adopted, threshold, adopter_type)"""
        nodes, at, nb, _ = read(time, weight, direction)
        gr = g()
        th = {n: exposed(n, t, at, nb) for n, t in at.items()}
        ft = gr.addNodeField("threshold", DOUBLE, None)
        fc = gr.addNodeField("adopter_type", STRING, None)
        fc.categorical = True
        known = [v for v in th.values() if v is not None]
        mt, mh = np.mean(list(at.values())), (np.mean(known) if known else 0.0)
        counts = {}
        for n in nodes:
            ft.set(n, r4(th.get(n)))
            c = None
            if th.get(n) is not None:
                c = f"{'early' if at[n] < mt else 'late'}, {'low' if th[n] < mh else 'high'} threshold"
                counts[c] = counts.get(c, 0) + 1
            fc.set(n, c)
        print(f"mean threshold {mh:.3f}; " + ", ".join(f"{k}: {v}" for k, v in sorted(counts.items()))
              + "; stored threshold, adopter_type")
        return GSet(sorted(at, key=lambda n: at[n]))

    @cmd
    def adoptionInfluence(time, window=3, direction=None):
        """Ask, for each adopter, how closely its adoption follows its
        contacts' and leads theirs (Myers 2000; Valente et al. 2015), counting
        an adoption k periods away as 1/k:
          susceptibility   of those who adopted 1..window periods before
                           it, the (1/k-weighted) share who were its contacts
          infectiousness   of those who adopted 1..window periods after it,
                           the share who count it as a contact
        Each runs 0..1; empty when nobody adopted in the window, or for
        non-adopters. A high infectiousness with many adopters in the
        window is telling; with one or two it is noise. Contacts are
        unweighted. Returns the adopters, most infectious first.

        Arguments:
            time       node field with when each node adopted (a number or a
                       date; empty: never)
            window     how many periods back and ahead to look (days, for
                       dates)
            direction  which nodes count as contacts, as in adoptionCurve:
                       "out", "in" or "both"

        Example: adoptionInfluence(adopted, window=3)"""
        K = _num(window)
        if K is None or K <= 0:
            raise GuessError("window should be a number of periods above 0, e.g. window=3")
        nodes, at, nb, _ = read(time, None, direction)
        gr = g()
        ties = {(n, m) for n in nodes for m, _ in nb[n]}      # (n, m): m's adoption exposes n

        def share(i, later):
            num = den = 0.0
            for j, tj in at.items():
                k = (tj - at[i]) if later else (at[i] - tj)
                if j is i or not 0 < k <= K:
                    continue
                den += 1 / k
                num += ((j, i) if later else (i, j)) in ties and 1 / k
            return r4(num / den) if den else None

        fs = gr.addNodeField("susceptibility", DOUBLE, None)
        fi = gr.addNodeField("infectiousness", DOUBLE, None)
        for n in nodes:
            fs.set(n, share(n, False) if n in at else None)
            fi.set(n, share(n, True) if n in at else None)
        known = [fi.get(n) for n in at if fi.get(n) is not None]
        print(f"mean infectiousness {np.mean(known) if known else 0:.3f}, mean susceptibility "
              f"{np.mean([v for n in at if (v := fs.get(n)) is not None] or [0]):.3f} "
              f"(window {window}); stored susceptibility, infectiousness")
        return GSet(sorted(at, key=lambda n: -(fi.get(n) or 0)))
