"""Cascades from event logs, and compartmental models fitted to case counts.

    cascadesFromEvents(events, window)   chain events of linked nodes into cascades
    fitEpidemic(cases, model="SIR")      fit SIR / SEIR curves to incidence or prevalence

Ported from SNAP (BSD-3, Copyright (c) 2007-2019 Jure Leskovec):
- snap-core/casc.h/.cpp and examples/cascadegen (CascGraph / CascFind): an
  event follows an earlier event of a linked node that ended at most W before
  it; cascades are the connected pieces of that event graph. Used for
  information cascades in blogs and memes (Leskovec, McGlohon, Faloutsos,
  Glance & Hurst, "Patterns of cascading behavior in large blog graphs",
  SDM 2007; Leskovec, Backstrom & Kleinberg, "Meme-tracking and the dynamics
  of the news cycle", KDD 2009) and phone-call cascades.
- snap-exp/sir.h/.cpp (TEpidemModel, TEstEpidemParams): SIR-type ODEs
  integrated with Runge-Kutta and fitted to an observed curve by least
  squares (Kermack & McKendrick 1927; as used for Twitter/news popularity in
  Yang & Leskovec, "Patterns of temporal variation in online media",
  WSDM 2011). SNAP searches parameters by a random walk; here a vectorized
  random search followed by Nelder-Mead (numpy only, no scipy).
"""
import bisect
import csv
import math
import os
from collections import defaultdict

import numpy as np

from .model import INT, Field, GSet, GuessError, Node


class Cascades(GSet):
    """Cascades, largest first: each a GSet of its nodes and the edges it
    traveled. .times is [{node name: time}, ...] (each node's earliest event
    in that cascade), ready for inferNetwork(c.times); .table the summary rows."""

    def __repr__(self):
        return f"<{len(self)} cascades: sizes {', '.join(str(r['size']) for r in self.table[:10])}" \
               f"{' …' if len(self) > 10 else ''}>"


class EpidemicFit(dict):
    """A fitted compartmental model: .beta .gamma (.sigma) .R0 .I0 .N .rmse,
    .days, .observed and .fitted (lists); also readable as a dict."""

    def __getattr__(self, k):
        try:
            return self[k]
        except KeyError:
            raise AttributeError(k) from None

    def __repr__(self):
        extra = f", sigma = {self['sigma']:.3g}" if "sigma" in self else ""
        return (f"<{self['model']} fit: R0 = {self['R0']:.2f}, beta = {self['beta']:.3g}, "
                f"gamma = {self['gamma']:.3g}{extra}, N = {self['N']:.0f}, rmse = {self['rmse']:.3g}>")


# ---- cascades ------------------------------------------------------------------

def find_cascades(events, neighbours, window):
    """events: [(item, node, time, source or None)]; neighbors(node) -> nodes
    whose earlier events it can follow. Returns (cascades, links) where each
    cascade is a list of event indices (earliest first) and links[(a, b)]
    means event b follows event a (0 < tb - ta <= window). As SNAP's
    CascGraph + CascFind: weakly connected pieces of the event graph."""
    at = defaultdict(list)                       # (item, node) -> sorted [(time, event index)]
    for i, (it, v, t, _s) in enumerate(events):
        at[(it, v)].append((t, i))
    for lst in at.values():
        lst.sort()
    parent = list(range(len(events)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    links = []
    for j, (it, v, t, src) in enumerate(events):
        for u in ([src] if src is not None else neighbours(v)):
            lst = at.get((it, u))
            if not lst or u == v:
                continue
            lo = bisect.bisect_left(lst, (t - window, -1))
            for tu, i in lst[lo:]:
                if tu >= t:
                    break
                links.append((i, j))
                a, b = find(i), find(j)
                if a != b:
                    parent[a] = b
    groups = defaultdict(list)
    for i in range(len(events)):
        groups[find(i)].append(i)
    cascades = [sorted(g, key=lambda i: events[i][2]) for g in groups.values()]
    return cascades, links


# ---- compartmental models --------------------------------------------------------

STEPS_PER_DAY = 4
BOUNDS = {"beta": (1e-3, 5.0), "gamma": (1e-3, 2.0), "sigma": (1e-2, 2.0)}


def integrate(model, beta, gamma, sigma, i0, N, days):
    """RK4 with STEPS_PER_DAY fixed steps per day from S = N - i0, I = i0.
    Works on floats or numpy arrays (many parameter sets at once). Returns
    (cumulative infections N - S, prevalence I) at days 0..days-1."""
    h = 1.0 / STEPS_PER_DAY
    seir = model == "seir"

    def d(s, e, i):
        inf = beta * s * i / N
        if seir:
            return -inf, inf - sigma * e, sigma * e - gamma * i
        return -inf, 0.0 * e, inf - gamma * i

    s, e, i = N - i0, 0.0 * i0, i0 + 0.0
    cum, prev = [N - s], [i]
    for _day in range(days - 1):
        for _ in range(STEPS_PER_DAY):
            a = d(s, e, i)
            b = d(s + h / 2 * a[0], e + h / 2 * a[1], i + h / 2 * a[2])
            c = d(s + h / 2 * b[0], e + h / 2 * b[1], i + h / 2 * b[2])
            k = d(s + h * c[0], e + h * c[1], i + h * c[2])
            s = s + h / 6 * (a[0] + 2 * b[0] + 2 * c[0] + k[0])
            e = e + h / 6 * (a[1] + 2 * b[1] + 2 * c[1] + k[1])
            i = i + h / 6 * (a[2] + 2 * b[2] + 2 * c[2] + k[2])
        cum.append(N - s)
        prev.append(i)
    return cum, prev


def predict(model, kind, p, days):
    cum, prev = integrate(model, p["beta"], p["gamma"], p.get("sigma", 1.0), p["I0"], p["N"], days)
    if kind == "prevalence":
        return prev
    return [cum[0]] + [cum[k] - cum[k - 1] for k in range(1, days)]


def nelder_mead(f, x0, scale=0.3, iters=400, tol=1e-10):
    n = len(x0)
    pts = [np.array(x0, float)] + [np.array(x0, float) + scale * np.eye(n)[k] for k in range(n)]
    vals = [f(p) for p in pts]
    for _ in range(iters):
        order = np.argsort(vals)
        pts, vals = [pts[k] for k in order], [vals[k] for k in order]
        if abs(vals[-1] - vals[0]) <= tol * (abs(vals[0]) + 1e-12):
            break
        c = np.mean(pts[:-1], axis=0)
        r = c + (c - pts[-1])
        fr = f(r)
        if fr < vals[0]:
            x = c + 2 * (c - pts[-1])
            fx = f(x)
            pts[-1], vals[-1] = (x, fx) if fx < fr else (r, fr)
        elif fr < vals[-2]:
            pts[-1], vals[-1] = r, fr
        else:
            x = c + 0.5 * (pts[-1] - c) if fr >= vals[-1] else c + 0.5 * (r - c)
            fx = f(x)
            if fx < min(fr, vals[-1]):
                pts[-1], vals[-1] = x, fx
            else:                                   # shrink toward the best
                for k in range(1, n + 1):
                    pts[k] = pts[0] + 0.5 * (pts[k] - pts[0])
                    vals[k] = f(pts[k])
    k = int(np.argmin(vals))
    return pts[k], vals[k]


def fit(model, kind, y, N=None, seed=0, samples=3000):
    """Least-squares fit of `model` ("sir"/"seir") to counts y per day (kind
    "incidence" or "prevalence"). N=None also fits the population (at least
    the cases seen). Returns (params dict, sse)."""
    y = np.asarray(y, float)
    days = len(y)
    names = ["beta", "gamma"] + (["sigma"] if model == "seir" else []) + ["I0"] + ([] if N else ["N"])
    seen = float(y.sum()) if kind == "incidence" else float(y.max())
    top_i0 = max(1.0, float(y[0]) * 3, seen * 0.2)
    lo = {**{k: math.log(v[0]) for k, v in BOUNDS.items()}, "I0": math.log(0.05), "N": math.log(1.0)}
    hi = {**{k: math.log(v[1]) for k, v in BOUNDS.items()}, "I0": math.log(top_i0), "N": math.log(seen * 50 + 10)}

    def params(x):                                   # log-space vector -> parameters, clipped to bounds
        p = {k: np.exp(np.clip(x[j], lo[k], hi[k])) for j, k in enumerate(names)}
        p["N"] = float(N) if N else seen + p["N"]     # fitted N is cases seen + an unseen excess
        if model != "seir":
            p["sigma"] = 1.0
        return p

    def sse(x):
        pred = predict(model, kind, params(x), days)
        return float(sum((float(a) - b) ** 2 for a, b in zip(pred, y)))

    rng = np.random.default_rng(seed)
    X = np.stack([rng.uniform(lo[k], hi[k], samples) for k in names], 1)
    pred = np.array(predict(model, kind, params(X.T), days))          # days x samples, all at once
    err = np.nan_to_num(((pred - y[:, None]) ** 2).sum(0), nan=np.inf)
    best = None
    for j in np.argsort(err)[:4]:
        x, v = nelder_mead(sse, X[j])
        x, v = nelder_mead(sse, x, scale=0.05)       # a restart escapes a collapsed simplex
        if best is None or v < best[1]:
            best = (x, v)
    p = {k: float(v) for k, v in params(best[0]).items() if k in names + ["N"]}
    if model != "seir":
        p.pop("sigma", None)
    return p, best[1]


# ---- commands ------------------------------------------------------------------

def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def num(t, what):
        try:
            x = float(t)
        except (TypeError, ValueError):
            raise GuessError(f"{what}: {t!r} isn't a number (times should be numbers, e.g. days)") from None
        if not math.isfinite(x):
            raise GuessError(f"{what}: {t!r} isn't a finite number")
        return x

    def key(x):
        return x._name if isinstance(x, Node) else str(x)

    def node_field(f, what):
        gr = session.graph
        if isinstance(f, str):
            if f not in gr.node_schema:
                raise GuessError(f"{what}: there's no node field '{f}'")
            f = gr.node_schema[f]
        if not isinstance(f, Field) or f.name not in gr.node_schema:
            raise GuessError(f"{what}: {getattr(f, 'name', f)!r} should be a node field")
        out = []
        for v in gr._nodes_list():
            t = f.get(v)
            if t is not None and t != "" and not isinstance(t, bool):
                t = num(t, what)
                if t >= 0:                           # -1 = never (spread's infected_at)
                    out.append((v._name, t))
        return out

    def read_events(events):
        """[(item, node name, time, source name or None)] from any input form."""
        what = "cascadesFromEvents"
        if isinstance(events, Field) or (isinstance(events, str) and events in session.graph.node_schema):
            return [(None, v, t, None) for v, t in node_field(events, what)]
        if isinstance(events, str):
            if not os.path.isfile(events):
                raise GuessError(f"{what}: {events!r} is neither a node field nor a file")
            with open(events, newline="", encoding="utf-8-sig") as fh:
                rows = [[x.strip() for x in r] for r in csv.reader(fh) if r and any(x.strip() for x in r)]
            if rows:
                tcol = 1 if len(rows[0]) == 2 else 2
                try:
                    float(rows[0][tcol])
                except (ValueError, IndexError):
                    rows = rows[1:]                  # a header
            events = [tuple(x if x != "" else None for x in r) for r in rows]
        if isinstance(events, dict):
            events = list(events.items())
        out = []
        for e in events:
            if not isinstance(e, (tuple, list)) or len(e) not in (2, 3, 4):
                raise GuessError(f"{what}: give a node field of times, a list of (node, time), "
                                 "(item, node, time) or (item, node, time, source) events, or a CSV file")
            if len(e) == 2:
                e = (None,) + tuple(e)
            it, v, t = e[0], e[1], e[2]
            src = e[3] if len(e) == 4 else None
            if t is None:
                continue
            out.append((it, key(v), num(t, what), None if src in (None, "") else key(src)))
        return out

    @cmd
    def cascadesFromEvents(events, window, name="cascade", minSize=2, show=True):
        """Finds cascades in a log of events (posts, purchases, calls,
        infections): an event at node v follows an event at a neighbor u (an
        edge u - v, or u -> v when directed) that happened before it, at most
        `window` earlier (0 < t_v - t_u <= window); chains of such events form a
        cascade (SNAP's CascGraph / CascFind; Leskovec et al. 2007). Returns the
        cascades, largest first, each a set of its nodes and the edges it
        traveled (c.edges is every edge touching its nodes, as for any set);
        .times is [{node: time}, ...] for inferNetwork(c.times) to guess who
        passed it to whom without the graph. Time grows with events x degree.

        Arguments:
            events   the events, one of (nodes are nodes or names):
                       a node field              one event per node (blank or
                                                 negative: none)
                       [(node, time), ...]       several events per node allowed
                       [(item, node, time), ...] item = what spread (a meme, a
                                                 product, a URL): only events of
                                                 the same item chain
                       [(item, node, time, src)] src = the node it replied to /
                                                 reshared from: follows src's
                                                 event instead of the graph (no
                                                 edge needed; None = graph)
                       "events.csv"              rows node,time or
                                                 item,node,time[,source]
            window   the longest gap between an event and the one it follows,
                     above 0
            name     node field for each node's cascade, 0 = largest, -1 = none;
                     a node in several takes the largest (default "cascade"). The
                     edges events traveled along get <name>_edge
            minSize  cascades with fewer events than this are left out (default 2)
            show     true (default) prints a table (size = nodes, events, depth =
                     longest chain of hops, duration, start node; point at a row
                     to see the cascade) and charts the size distribution"""
        w = num(window, "cascadesFromEvents")
        if w <= 0:
            raise GuessError("cascadesFromEvents: window should be above 0")
        ev = read_events(events)
        if not ev:
            raise GuessError("cascadesFromEvents: no events")
        gr = session.graph
        adj = defaultdict(dict)                      # node name -> {earlier-side neighbor name: edge}
        for e in gr._edges_list():
            if e._n1 is e._n2:
                continue
            adj[e._n2._name][e._n1._name] = e
            if not e._directed:
                adj[e._n1._name][e._n2._name] = e
        groups, links = find_cascades(ev, lambda v: adj.get(v, {}), w)
        groups = [g for g in groups if len(g) >= max(1, int(minSize))]
        groups.sort(key=lambda g: (-len({ev[i][1] for i in g}), -len(g), ev[g[0]][2]))
        rank = {i: r for r, g in enumerate(groups) for i in g}
        depth = [0] * len(ev)
        kids = defaultdict(list)
        for a, b in links:
            kids[a].append(b)
        for i in sorted(rank, key=lambda i: ev[i][2]):      # links go forward in time
            for b in kids[i]:
                depth[b] = max(depth[b], depth[i] + 1)
        travelled = defaultdict(set)
        for a, b in links:
            if a in rank:
                u, v = ev[a][1], ev[b][1]
                e = adj.get(v, {}).get(u)
                if e is None and ev[b][3] is not None:     # a given source: its edge either way, if there is one
                    e = adj.get(u, {}).get(v)
                if e is not None:
                    travelled[rank[a]].add(e)
        fn = gr.addNodeField(str(getattr(name, "name", name)), INT, -1)
        fn.categorical = True
        fe = gr.addEdgeField(f"{fn.name}_edge", INT, -1)
        fe.categorical = True
        fn.set_all(gr._nodes_list(), -1)             # clear an earlier run's ids
        fe.set_all(gr._edges_list(), -1)
        out, times, rows = [], [], []
        for r in range(len(groups) - 1, -1, -1):              # largest last, so it wins shared elements
            for e in travelled[r]:
                fe.set(e, r)
            for v in {ev[i][1] for i in groups[r]}:
                if v in gr._nodes:
                    fn.set(gr._nodes[v], r)
        for r, g in enumerate(groups):
            first = {}
            for i in g:
                v, t = ev[i][1], ev[i][2]
                first[v] = min(t, first.get(v, math.inf))
            nodes = [n for n in (gr._nodes.get(v) for v in first) if n is not None]
            edges = sorted(travelled[r], key=lambda e: e._id)
            out.append(GSet(nodes + edges, f"cascade {r}"))
            times.append(first)
            t0 = ev[g[0]][2]
            rows.append({"cascade": r, "size": len(first), "events": len(g),
                         "depth": max(depth[i] for i in g), "duration": ev[g[-1]][2] - t0,
                         "start": ev[g[0]][1], "start_time": t0,
                         "item": ev[g[0]][0]})
        res = Cascades(out, f"{len(out)} cascades")
        object.__setattr__(res, "times", times)
        object.__setattr__(res, "table", rows)
        if show:
            in_any = len({ev[i][1] for g in groups for i in g})
            print(f"{len(groups)} cascades (window {window:g}) from {len(ev)} events; "
                  f"{in_any} nodes in them, the largest has {rows[0]['size'] if rows else 0}")
            items = any(r["item"] is not None for r in rows)
            cols = ["cascade", "size", "events", "depth", "duration", "start", "start time"] + (["item"] if items else [])
            body = []
            for r, row in zip(out, rows[:200]):
                start = gr._nodes.get(row["start"])
                body.append([(str(row["cascade"]), list(r)), row["size"], row["events"], row["depth"],
                             row["duration"], start if start is not None else row["start"], row["start_time"]]
                            + ([str(row["item"])] if items else []))
            if body:
                session.say_table(cols, body, ann=f"cascades (window {window:g})")
            if len(rows) > 200:
                print(f"  … {len(rows) - 200} more cascades")
            if len(rows) >= 3:
                counts = defaultdict(int)
                for row in rows:
                    counts[row["size"]] += 1
                session.ns["plotLine"](sorted(counts.items()), title="Cascade sizes", xlabel="cascade size (nodes)",
                                       ylabel="cascades", log=True, dots=True)
        return res

    # ---- fitEpidemic -------------------------------------------------------------
    def read_cases(cases):
        """(days list starting at the first case, counts, population from a graph or None)."""
        what = "fitEpidemic"
        gr = session.graph
        if cases is None:
            if "infected_at" not in gr.node_schema:
                raise GuessError("fitEpidemic: give case counts, or a node field of onset days "
                                 "(or run spread() first: it stores infected_at)")
            cases = "infected_at"
        if isinstance(cases, Field) or isinstance(cases, str):
            ts = [t for _v, t in node_field(cases, what)]
            if not ts:
                raise GuessError("fitEpidemic: no cases in that field")
            counts = defaultdict(int)
            for t in ts:
                counts[math.floor(t)] += 1
            pop = len(gr._nodes_list())
        else:
            pop = None
            if isinstance(cases, dict):
                counts = {}
                for d, c in cases.items():
                    counts[math.floor(num(d, what))] = counts.get(math.floor(num(d, what)), 0) + num(c, what)
            else:
                try:
                    counts = {k: num(c, what) for k, c in enumerate(cases)}
                except TypeError:
                    raise GuessError("fitEpidemic: cases should be counts per day ([3, 5, 9, ...]), "
                                     "{day: count}, or a node field of onset days") from None
        if not counts or any(c < 0 for c in counts.values()):
            raise GuessError("fitEpidemic: case counts should be numbers >= 0")
        first = min(d for d, c in counts.items() if c > 0) if any(counts.values()) else None
        if first is None:
            raise GuessError("fitEpidemic: no cases")
        days = list(range(first, max(counts) + 1))
        return days, [counts.get(d, 0) for d in days], pop

    @cmd
    def fitEpidemic(cases=None, model="SIR", population=None, kind="incidence", show=True, seed=0):
        """Fits a compartmental epidemic model to an outbreak's curve by least
        squares, assuming a well-mixed population (everyone equally likely to
        meet everyone: compare with spread() and outbreaks() on the contact
        network, where clusters and hubs bend the curve). The fit starts at the
        first case, with I0 (fitted) infected. Returns the parameters and R0
        = beta / gamma (.beta .gamma .sigma .R0 .I0 .N .rmse .fitted). Note the rates are per day of a continuous model, not
        spread()'s chances per contact per step. A few seconds for a few hundred
        days (SNAP's sir.cpp).

        Arguments:
            cases       the outbreak, one of:
                          [3, 5, 9, ...]  counts per day (day 0 first)
                          {day: count}    missing days count 0
                          a node field    onset days, counted per day (e.g. onset,
                                          or infected_at after spread(); negative
                                          = never)
                        Default: infected_at from the last spread()
            model       "SIR" (default; beta = transmission rate, gamma = recovery
                        rate per day) or "SEIR" (+ sigma = 1 / mean latent period;
                        cases counted when infected)
            population  N (default: the number of nodes for a node field; for
                        counts, estimated too, poorly determined until the curve
                        has turned)
            kind        "incidence" (default): the cases are new cases per day;
                        "prevalence": the number currently infected each day
            show        true (default) prints the parameters and plots observed
                        vs fitted
            seed        seed for the fit's random starting points (default 0)"""
        m = str(model).lower()
        if m not in ("sir", "seir"):
            raise GuessError('fitEpidemic: model should be "SIR" or "SEIR"')
        kind = str(kind).lower()
        if kind not in ("incidence", "prevalence"):
            raise GuessError('fitEpidemic: kind should be "incidence" or "prevalence"')
        days, y, pop = read_cases(cases)
        if len(days) < 3:
            raise GuessError("fitEpidemic: needs at least three days of data")
        if population is not None:
            pop = num(population, "fitEpidemic")
            total = sum(y) if kind == "incidence" else max(y)
            if pop < total:
                raise GuessError(f"fitEpidemic: population ({pop:g}) is smaller than the cases ({total:g})")
        p, err = fit(m, kind, y, pop, seed=int(seed))
        fitted = [float(x) for x in predict(m, kind, {"sigma": 1.0, **p}, len(y))]
        res = EpidemicFit(model=m.upper(), kind=kind, **p, R0=p["beta"] / p["gamma"],
                          rmse=math.sqrt(err / len(y)), days=days, observed=y, fitted=fitted)
        if show:
            rows = [["R0 = beta / gamma", res.R0, "new infections per case in a fully susceptible population"],
                    ["beta", p["beta"], "transmission rate per day"],
                    ["gamma", p["gamma"], f"recovery rate per day (infectious {1 / p['gamma']:.3g} days)"]]
            if m == "seir":
                rows.append(["sigma", p["sigma"], f"1 / latent period ({1 / p['sigma']:.3g} days)"])
            rows += [["I0", p["I0"], f"infected on day {days[0]}"],
                     ["N", p["N"], "population" + (" (fitted)" if pop is None else "")],
                     ["rmse", res.rmse, f"{kind} per day, {len(y)} days"]]
            session.say_table(["parameter", "value", "meaning"], rows,
                              ann=f"{m.upper()} fitted to {kind} (well-mixed population)")
            session.ns["plotLine"]({"observed": list(zip(days, y)), f"{m.upper()} fit": list(zip(days, fitted))},
                                   title=f"{m.upper()} fit", xlabel="day",
                                   ylabel="new cases" if kind == "incidence" else "infected",
                                   dots=True, dashed=[f"{m.upper()} fit"])
        return res
