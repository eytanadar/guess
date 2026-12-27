"""saomPath: one simulated SAOM period, ministep by ministep, on the graph for the Timeline.

    s = saom(outdegree + recip + transTrip, waves=["w1", "w2", "w3"])
    saomPath(s)              wave 1's network, with each simulated change a time step
    showTime(5)              the network after the first five changes (or scrub the Timeline bar)
"""
import numpy as np

from .model import GuessError
from .outformats import Rows, to_format
from .saom import SaomFit, _nrates, _period, _rates_at, add_tie, parts_of, pick_group, which_net


def record(fit, m, rng, group=None):
    """One run of period m (0-based) at the fit's estimates (of one group: pick_group's), in
    Python: the ministeps (as _period's rec) and the network and raw behaviour reached."""
    _gl, data, rates, effs, theta = pick_group(fit, group, "saomPath")[0]
    k0 = _nrates(data) + len(rates)
    k1 = k0 + sum(e.beh is None and not e.on2 for e in effs)
    k2 = k1 + sum(e.on2 for e in effs)
    lam, drates, lz, lam2, drates2 = _rates_at(data, rates, theta, m)
    rec = []
    X, zr, *_ = _period(data, effs, theta[k0:k1], theta[k2:], lam, lz, m, 1, rng, None, None, rec, drates,
                        beta2=theta[k1:k2], lam2=lam2, drates2=drates2)
    return rec, X[0], None if zr is None else zr[0]


def install(session):
    g = session.graph

    def saomPath(fit, period=1, seed=0, network=None, group=None):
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
        loadState(wave) goes back. Two networks: network= picks the one
        played (the other stays as it was); a two-mode network plays the
        actors' ties to the second mode; several groups: group= picks one
        (default the first).

        Arguments:
            fit      the result of saom(...) with waves=[...] (saved states)
            period   which period: 1 runs from the first wave to the second
            seed     random seed
            network  with two networks, the one to play (its name); default
                     the first
            group    with several groups, the one to play (g1, g2, ... or
                     the group field's value)

        Example: saomPath(s, period=2) >> table"""
        if not isinstance(fit, SaomFit):
            raise GuessError("saomPath takes a saom(...) fit")
        if fit.waves is None:
            raise GuessError("saomPath needs a fit from saved states: saom(..., waves=[\"w1\", \"w2\", ...])")
        parts = pick_group(fit, group, "saomPath")
        gl, data = parts[0][:2]
        net = which_net(data, network, "saomPath")
        M, bh = len(data.Y) - 1, data.beh
        if bh is not None and bh.cont:
            # shortcut: ministeps only; a continuous behaviour's path (timed values between them) when someone needs it
            raise GuessError("saomPath plays ministeps; a continuous behaviour has none (it moves all the time)")
        if period not in range(1, M + 1):
            raise GuessError(f"period should be 1 to {M}")
        m = period - 1
        rec, _X, _z = record(fit, m, np.random.default_rng(seed), group)
        waves = fit.waves[[p[0] for p in parts_of(fit)].index(gl)] if fit.group is None and gl else fit.waves
        session.ns["loadState"](waves[m])
        nodes = [g._nodes[nm] for nm in data.names]
        mine = data.member[net] if data.net2 else lambda vals: True
        if data.mode1 is None:
            edge = {(e._n1._name, e._n2._name): e for e in g._edges_list() if e._directed and mine(e._vals)}
        else:            # two-mode: from the actor, whichever way the edge was drawn
            side = dict(zip(data.names, data.mode1))
            edge = {(a, b) if side.get(a) else (b, a): e for e in g._edges_list()
                    for a, b in [(e._n1._name, e._n2._name)] if a in side and b in side}
        for e in edge.values():
            g.ranges.pop(e, None)
        kind_net = "net2" if net else "net"
        rec = [(("net" if k == kind_net else "other"), i, j) if k != "beh" else (k, i, j) for k, i, j in rec]
        X = (data.net2.Y if net else data.Y)[m].copy()
        z = bh.waves[m].copy() if bh else None
        if bh:
            from . import colors, scales
            stops = scales.get("viridis").stops
            colour = lambda v: colors.mix_stops(stops, (v - bh.lo) / bh.r)
            integer = g.node_schema[bh.name].type == "INTEGER"
            value = (lambda v: int(v)) if integer else float
            for n, v, a in zip(nodes, z, data.mode1 if data.mode1 is not None else [True] * data.n):
                if a:            # two-mode: the actors have the behaviour
                    n.color = colour(v)
                g.timed.get(n, {}).pop(bh.name, None)
                g.timed.get(n, {}).pop("color", None)
        since, spans, moves, rows = {}, {}, {}, []
        for kind, i, j in rec:
            if (kind == "net" and j == i) or (kind == "beh" and j == 0) or kind == "other":
                continue
            k = len(rows) + 1
            a = data.names[i]
            if kind == "net":
                b = data.names[j]
                notes = [f"{b} names {a}"] if X[j, i] else []
                two = int(X[i] @ X[:, j])
                if two:
                    notes.append(f"{two} two-path{'s' * (two > 1)} {a} → … → {b}")
                if bh and data.mode1 is None:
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
                if data.mode1 is None and not net:     # (the behaviour reads the first network's ties)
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
                e = add_tie(g, data, i, j, net)
            g.ranges[e] = iv
        for i, steps in moves.items():
            first = [(0, bh.waves[m][i])] + steps
            ends = [k for k, _v in steps] + [T + 1]
            g.timed.setdefault(nodes[i], {})[bh.name] = [(k, e, value(v)) for (k, v), e in zip(first, ends)]
            g.timed[nodes[i]]["color"] = [(k, e, colour(v)) for (k, v), e in zip(first, ends)]
        session.ns["showTime"](0)
        ties = sum(r["change"].startswith(("names", "drops")) for r in rows)
        said = f", {T - ties} {bh.name} steps" if bh else ""
        what = (f"{gl}: " if gl else "") + (f"{[data.netname, data.net2.name][net] or 'first network'}, " if data.net2 else "")
        steps = sum(k != "other" for k, _i, _j in rec)
        print(f"{what}{data.labels[m]} -> {data.labels[m + 1]}: {steps} ministeps, {T} changes ({ties} ties{said}). "
              f"showTime(k) shows the network after k changes (0 to {T}); the Timeline bar scrubs and plays them")
        return Rows(rows, to_format(session, "table"))

    session.register_command("saomPath", saomPath)
