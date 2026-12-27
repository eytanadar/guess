"""saomPath: one simulated SAOM period, ministep by ministep, on the graph for the Timeline.

    s = saom(outdegree + recip + transTrip, waves=["w1", "w2", "w3"])
    saomPath(s)              wave 1's network, with each simulated change a time step
    showTime(5)              the network after the first five changes (or scrub the Timeline bar)
"""
import numpy as np

from .model import GuessError
from .outformats import Rows, to_format
from .saom import Groups, SaomFit, _nrates, _period, _rates_at


def record(fit, m, rng):
    """One run of period m (0-based) at the fit's estimates, in Python: the ministeps (as
    _period's rec) and the network and raw behaviour reached."""
    data, rates, effs = fit._sim
    theta = fit.theta
    k0 = _nrates(data) + len(rates)
    k1 = k0 + sum(e.beh is None for e in effs)
    lam, drates, lz = _rates_at(data, rates, theta, m)
    rec = []
    X, zr, *_ = _period(data, effs, theta[k0:k1], theta[k1:], lam, lz, m, 1, rng, None, None, rec, drates)
    return rec, X[0], None if zr is None else zr[0]


def install(session):
    g = session.graph

    def saomPath(fit, period=1, seed=0):
        """Plays one simulated path between two waves of a saom(...) fit,
        change by change: the graph goes back to the period's first wave
        (its layout stays put) and each tie made or dropped, and each
        behaviour step, becomes one time step. showTime(k), or the
        Timeline bar (time from ranges), shows the network after k
        changes; with a Behaviour, nodes are coloured by it (viridis, low
        to high) and recolour as it moves. Returns a table of the changes:
        who changed what, with facts about that moment (the other actor
        names them back, two-paths the tie closes, the two values of the
        behaviour, which way the friends' mean lies); they describe the
        step, they don't say which effect caused it. One run of the
        fitted model, not the observed path (which no one saw).
        loadState(wave) goes back.

        Arguments:
            fit     the result of saom(...) with waves=[...] (saved states)
            period  which period: 1 runs from the first wave to the second
            seed    random seed

        Example: saomPath(s, period=2) >> table"""
        if not isinstance(fit, SaomFit):
            raise GuessError("saomPath takes a saom(...) fit")
        if isinstance(fit._sim[0], Groups):
            raise GuessError("saomPath: not for a fit of several groups yet")
        if fit._sim[0].net2 is not None or fit._sim[0].mode1 is not None:
            raise GuessError("saomPath: not for two networks or a two-mode network yet")
        if fit.waves is None:
            raise GuessError("saomPath needs a fit from saved states: saom(..., waves=[\"w1\", \"w2\", ...])")
        data = fit._sim[0]
        M, bh = len(data.Y) - 1, data.beh
        if period not in range(1, M + 1):
            raise GuessError(f"period should be 1 to {M}")
        m = period - 1
        rec, _X, _z = record(fit, m, np.random.default_rng(seed))
        session.ns["loadState"](fit.waves[m])
        nodes = [g._nodes[nm] for nm in data.names]
        edge = {(e._n1._name, e._n2._name): e for e in g._edges_list() if e._directed}
        for e in edge.values():
            g.ranges.pop(e, None)
        X = data.Y[m].copy()
        z = bh.waves[m].copy() if bh else None
        if bh:
            from . import colors, scales
            stops = scales.get("viridis").stops
            colour = lambda v: colors.mix_stops(stops, (v - bh.lo) / bh.r)
            integer = g.node_schema[bh.name].type == "INTEGER"
            value = (lambda v: int(v)) if integer else float
            for n, v in zip(nodes, z):
                n.color = colour(v)
                g.timed.get(n, {}).pop(bh.name, None)
                g.timed.get(n, {}).pop("color", None)
        since, spans, moves, rows = {}, {}, {}, []
        for kind, i, j in rec:
            if (kind == "net" and j == i) or (kind == "beh" and j == 0):
                continue
            k = len(rows) + 1
            a = data.names[i]
            if kind == "net":
                b = data.names[j]
                notes = [f"{b} names {a}"] if X[j, i] else []
                two = int(X[i] @ X[:, j])
                if two:
                    notes.append(f"{two} two-path{'s' * (two > 1)} {a} → … → {b}")
                if bh:
                    notes.append(f"{bh.name} {z[i]:g} and {z[j]:g}")
                if X[i, j]:
                    spans.setdefault((i, j), []).append((since.pop((i, j), 0), k - 1))
                    change = f"drops {b}"
                else:
                    since[(i, j)] = k
                    change = f"names {b}"
                X[i, j] = 1 - X[i, j]
            else:
                friends = X[i] > 0
                notes = []
                if friends.any():
                    mean = z[friends].mean()
                    d0, d1 = abs(z[i] - mean), abs(z[i] + j - mean)
                    way = "toward" if d1 < d0 else "away from" if d1 > d0 else "no nearer"
                    notes.append(f"{way} friends' mean {mean:.2g}")
                else:
                    notes.append("names no one")
                change = f"{bh.name} {z[i]:g} → {z[i] + j:g}"
                z[i] += j
                moves.setdefault(i, []).append((k, z[i]))
            rows.append({"step": k, "actor": a, "change": change, "facts": "; ".join(notes)})
        T = len(rows)
        for (i, j), k in since.items():
            spans.setdefault((i, j), []).append((k, T))
        for (i, j), iv in spans.items():
            e = edge.get((data.names[i], data.names[j]))
            if e is None:
                eid = g._next_edge_id
                g.addEdge(nodes[i], nodes[j], True)
                e = g._edges[eid]
            g.ranges[e] = iv
        for i, steps in moves.items():
            first = [(0, bh.waves[m][i])] + steps
            ends = [k for k, _v in steps] + [T + 1]
            g.timed.setdefault(nodes[i], {})[bh.name] = [(k, e, value(v)) for (k, v), e in zip(first, ends)]
            g.timed[nodes[i]]["color"] = [(k, e, colour(v)) for (k, v), e in zip(first, ends)]
        session.ns["showTime"](0)
        ties = sum(r["change"].startswith(("names", "drops")) for r in rows)
        said = f", {T - ties} {bh.name} steps" if bh else ""
        print(f"{data.labels[m]} -> {data.labels[m + 1]}: {len(rec)} ministeps, {T} changes ({ties} ties{said}). "
              f"showTime(k) shows the network after k changes (0 to {T}); the Timeline bar scrubs and plays them")
        return Rows(rows, to_format(session, "table"))

    session.register_command("saomPath", saomPath)
