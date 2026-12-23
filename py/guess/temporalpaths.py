"""Time-respecting paths: in a network of timestamped contacts (each edge an
event at a time), something can pass from a to c through b only if a meets b
before b meets c. Static paths overstate who can reach whom.

    temporalReach(source, time)       who the source can reach, and when (earliest arrival)
    temporalPath(source, target, time) the edges of the earliest-arriving journey
    temporalCentrality(time)          temporal reach, closeness and betweenness of every node

A journey steps along contacts at strictly increasing times; the source can use
a contact at the start time itself. Written from Holme and Saramäki, "Temporal
networks" (Physics Reports 2012) and Pan and Saramäki (2011).
"""
from .model import DOUBLE, EDGE, INT, GSet, GuessError, Node
from .timeline import _num, duration, fmt_time, is_dates, to_time

DIRECTIONS = ("out", "in", "both")


def events_of(gr, time, direction):
    """[(t, from index, to index, edge)] sorted by time, the edges each way they
    can pass something; and dates? (times are then seconds since 1970)."""
    from .model import Field
    f = time if isinstance(time, Field) else gr.edge_schema.get(str(getattr(time, "name", time)))
    if f is None or f.kind != EDGE:
        raise GuessError("needs an edge field of times, e.g. temporalReach(v1, time)")
    if direction is not None and direction not in DIRECTIONS:
        raise GuessError('direction should be "out", "in" or "both"')
    edges = gr._edges_list()
    dates = is_dates(f.get(e) for e in edges)
    read = to_time if dates else _num
    idx = {x: i for i, x in enumerate(gr._nodes_list())}
    ev = []
    for e in edges:
        t = read(f.get(e))
        if t is None or e._n1 is e._n2:
            continue
        a, b = idx[e._n1], idx[e._n2]
        way = direction or ("out" if e._directed else "both")
        if way in ("out", "both"):
            ev.append((t, a, b, e))
        if way in ("in", "both"):
            ev.append((t, b, a, e))
    ev.sort(key=lambda x: x[0])           # stable: same-time events keep edge order
    if not ev:
        raise GuessError(f"no edge has a time in {f.name}")
    return ev, dates


def foremost(ev, s, t0, t1=None):
    """Earliest arrival from s, starting at t0 and ending at t1 (None: no end):
    ({node: time}, {node: (from, edge)})."""
    arr, pred = {s: t0}, {}
    for t, u, v, e in ev:
        if t1 is not None and t > t1:
            break
        if t < t0 or v in arr:
            continue
        au = arr.get(u)
        if au is not None and (t > au or (u == s and t >= au)):
            arr[v] = t
            pred[v] = (u, e)
    return arr, pred


def static_reach(ev, s, t0=None, t1=None):
    """Nodes reachable from s over the contacts between t0 and t1, ignoring their order."""
    nbrs = {}
    for t, u, v, _e in ev:
        if (t0 is None or t >= t0) and (t1 is None or t <= t1):
            nbrs.setdefault(u, set()).add(v)
    seen, todo = {s}, [s]
    while todo:
        for v in nbrs.get(todo.pop(), ()):
            if v not in seen:
                seen.add(v)
                todo.append(v)
    return len(seen) - 1


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def g():
        return session.graph

    def node_of(x, what):
        gr = g()
        n = x if isinstance(x, Node) else gr.getNodeByName(str(x)) if x is not None else None
        if not isinstance(n, Node):
            raise GuessError(f"{what} should be a node, e.g. v1")
        return n

    def start_of(start, ev, dates):
        if start is None:
            return ev[0][0]
        t = to_time(start) if dates else _num(start)
        if t is None:
            raise GuessError("start should be a time like the edges' times")
        return t

    def end_of(end, t0, dates):
        """end: a time like the edges', or for dates also a length after the start ("1d", "12h")."""
        if end is None:
            return None
        if dates:
            t = to_time(end)
            if t is None:
                d = duration(end)
                t = t0 + d if d is not None else None
        else:
            t = _num(end)
        if t is None:
            raise GuessError('end should be a time like the edges\' times, or a length such as "1d"')
        return t

    def show(t, dates, with_time):
        return fmt_time(t, with_time) if dates else t

    def with_clock(ev):
        return any(t % 86400 for t, *_ in ev)

    @cmd
    def temporalReach(source, time, start=None, end=None, direction=None):
        """temporalReach(v1, time) asks whom v1 could reach through contacts
        that happen in time order (each edge an event at its `time`, a
        number or a date): v1 meets b, then b meets c later, and so on.
        Starts at `start` (default: the first event) and stops at `end`
        (default: the last; for dates also a length, end="1d"). Stores, for every node
        reached, `arrival` (the earliest time it could have it) and
        `reached_by` (the node it got it from; blank for the source and the
        unreached), prints how many it reaches against how many a static
        path reaches, and returns the nodes reached, earliest first.
        Directed edges pass things in their direction; direction="in"
        reverses them (a reply edge author -> parent passes news from the
        parent), "both" ignores it."""
        gr = g()
        s = node_of(source, "source")
        ev, dates = events_of(gr, time, direction)
        nodes = gr._nodes_list()
        i = nodes.index(s)
        t0 = start_of(start, ev, dates)
        t1 = end_of(end, t0, dates)
        arr, pred = foremost(ev, i, t0, t1)
        clock = with_clock(ev)
        fa = gr.addNodeField("arrival", "VARCHAR" if dates else DOUBLE, None)
        fr = gr.addNodeField("reached_by", "VARCHAR", "")
        for k, x in enumerate(nodes):
            fa.set(x, show(arr[k], dates, clock) if k in arr else None)
            fr.set(x, nodes[pred[k][0]]._name if k in pred else "")
        reached = sorted((k for k in arr if k != i), key=lambda k: arr[k])
        print(f"{s._name} reaches {len(reached)} of {len(nodes) - 1} nodes in time order "
              f"(by static paths over the same contacts: {static_reach(ev, i, t0, t1)}); last at {show(arr[reached[-1]], dates, clock) if reached else '-'}")
        return GSet([nodes[k] for k in reached], f"reached from {s._name} in time order")

    @cmd
    def temporalPath(source, target, time, start=None, end=None, direction=None):
        """temporalPath(a, b, time) is the earliest-arriving journey from a to b
        through contacts in time order (see temporalReach): its edges, in
        order, or an empty list when b can't be reached. Each edge's time is
        later than the one before."""
        gr = g()
        s, t = node_of(source, "source"), node_of(target, "target")
        ev, dates = events_of(gr, time, direction)
        nodes = gr._nodes_list()
        idx = {x: k for k, x in enumerate(nodes)}
        t0 = start_of(start, ev, dates)
        arr, pred = foremost(ev, idx[s], t0, end_of(end, t0, dates))
        k, path = idx[t], []
        if k not in arr:
            print(f"{t._name} can't be reached from {s._name} in time order")
            return GSet([], "no journey")
        while k in pred:
            k, e = pred[k]
            path.append(e)
        return GSet(path[::-1], f"journey {s._name} -> {t._name}, arriving {show(arr[idx[t]], dates, with_clock(ev))}")

    @cmd
    def temporalCentrality(time, start=None, end=None, direction=None):
        """temporalCentrality(time) measures every node by time-respecting
        journeys that start at `start` (default: the first event) and end by
        `end` (default: the last; for dates also a length, end="1d"):
          temporal_reach        how many nodes it can reach in time order
          temporal_closeness    how soon, on average over the other nodes:
                                1 - (arrival - start) / (end - start)
                                for those reached, 0 for the rest; 1 would
                                mean reaching everyone at once
          temporal_betweenness  how many (source, target) earliest-arrival
                                journeys pass through it (one journey per
                                pair; ties go to the earlier edge)
        Prints the mean temporal and static reach. A node met late in the
        data has little time left, so its numbers are low: compare nodes
        that were active over the same period, or set start=."""
        gr = g()
        ev, dates = events_of(gr, time, direction)
        nodes = gr._nodes_list()
        n = len(nodes)
        t0 = start_of(start, ev, dates)
        t1 = end_of(end, t0, dates)
        span = (t1 if t1 is not None else ev[-1][0]) - t0
        reach, close, betw = [0] * n, [0.0] * n, [0] * n
        for s in range(n):
            arr, pred = foremost(ev, s, t0, t1)
            reach[s] = len(arr) - 1
            close[s] = sum(1 - (t - t0) / span if span > 0 else 1.0 for k, t in arr.items() if k != s) / max(n - 1, 1)
            sub = {k: 1 for k in arr}
            for k in sorted(pred, key=lambda k: -arr[k]):
                p = pred[k][0]
                sub[p] += sub[k]
                if p != s:
                    betw[p] += sub[k]
        for name, typ, vals in (("temporal_reach", INT, reach), ("temporal_closeness", DOUBLE, close),
                                ("temporal_betweenness", INT, betw)):
            f = gr.addNodeField(name, typ, 0)
            for x, v in zip(nodes, vals):
                f.set(x, round(v, 4) if typ == DOUBLE else v)
        static = sum(static_reach(ev, s, t0, t1) for s in range(n)) / n
        print(f"temporal reach: {sum(reach) / n:.1f} nodes on average, against {static:.1f} by static paths; "
              "stored temporal_reach, temporal_closeness, temporal_betweenness")

