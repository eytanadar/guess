"""Time-respecting paths: in a network of timestamped contacts (each edge an
event at a time), something can pass from a to c through b only if a meets b
before b meets c. Static paths overstate who can reach whom.

    temporalReach(source, time)       who the source can reach, and when (earliest arrival)
    temporalPath(source, target, time) the edges of the foremost, fastest or shortest journey
    temporalCentrality(time)          temporal reach, closeness and betweenness of every node
    interEventTimes(time)             the gaps between each node's contacts; burstiness(gaps)

A journey steps along contacts at strictly increasing times; the source can use
a contact at the start time itself. maxWait= bounds the wait at each node in
between (Pan and Saramäki's delta-constrained paths). Written from Holme and
Saramäki, "Temporal networks" (Physics Reports 2012), Pan and Saramäki (2011)
and Wu et al., "Path problems in temporal graphs" (PVLDB 2014).

Without a time field they read the edges' ranges (addRange) as spells, as
tsna's tPath and tReach: an edge passes things on at any time while it is on,
stepTime= is how long each step takes, and backward=true asks who could
reach a node in time instead of whom it reaches.
"""
import heapq
import math
from collections import deque
from itertools import groupby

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


# label: (arrival, departure, hops, node, edge, previous label)
KEEP = {"foremost": lambda l: -l[0], "fastest": lambda l: (l[1], -l[2]), "shortest": lambda l: (-l[2], l[1])}
RANK = {"foremost": lambda l: (l[0], l[0] - l[1], l[2]), "fastest": lambda l: (l[0] - l[1], l[0], l[2]),
        "shortest": lambda l: (l[2], l[0], l[0] - l[1])}


def journeys(ev, s, t0, t1=None, wait=None, kind="foremost"):
    """The best journey from s to every node it reaches, as {node: label}: the
    earliest arrival (foremost), the least time from leaving s to arriving
    (fastest) or the fewest contacts (shortest), waiting at most `wait` at each
    node in between. One pass over the contacts in time order (Wu et al. 2014):
    each node keeps its journeys in, by arrival, and the best of those still
    within the wait in a monotonic queue."""
    keep, rank = KEEP[kind], RANK[kind]
    q, best = {}, {}
    for t, grp in groupby(ev, key=lambda x: x[0]):
        if t < t0:
            continue
        if t1 is not None and t > t1:
            break
        new = {}                          # contacts at the same moment don't chain
        for _t, u, v, e in grp:
            if v == s:
                continue
            if u == s:                    # the source may leave whenever it likes
                lab = (t, t, 1, v, e, None)
            else:
                dq = q.get(u)
                if wait is not None:
                    while dq and dq[0][0] < t - wait:
                        dq.popleft()
                if not dq:
                    continue
                p = dq[0]
                lab = (t, p[1], p[2] + 1, v, e, p)
            o = new.get(v)
            if o is None or keep(lab) > keep(o):
                new[v] = lab
        for v, lab in new.items():
            dq = q.setdefault(v, deque())
            while dq and keep(dq[-1]) <= keep(lab):
                dq.pop()
            dq.append(lab)
            if v not in best or rank(lab) < rank(best[v]):
                best[v] = lab
    return best


def chain(lab):
    """The labels of a journey, first contact first."""
    out = []
    while lab is not None:
        out.append(lab)
        lab = lab[5]
    return out[::-1]


def spell_adjacency(gr, direction, backward=False):
    """{from index: [(to index, spells, edge)]} over the edges' ranges read as spells
    [onset, terminus) (no ranges: always on); backward reverses time and the edges."""
    from .ranges import _alive
    if direction is not None and direction not in DIRECTIONS:
        raise GuessError('direction should be "out", "in" or "both"')
    if not any(_alive(gr, e) for e in gr.ranges):
        raise GuessError("needs an edge field of times (temporalReach(v1, time)) or ranges (addRange) as spells")
    idx = {x: i for i, x in enumerate(gr._nodes_list())}
    adj = {}
    for e in gr._edges_list():
        if e._n1 is e._n2:
            continue
        iv = gr.ranges.get(e, [(-math.inf, math.inf)])
        if backward:
            iv = sorted((-b, -a) for a, b in iv)
        a, b = idx[e._n1], idx[e._n2]
        way = direction or ("out" if e._directed else "both")
        if backward and way != "both":
            way = "in" if way == "out" else "out"
        if way in ("out", "both"):
            adj.setdefault(a, []).append((b, iv, e))
        if way in ("in", "both"):
            adj.setdefault(b, []).append((a, iv, e))
    return adj


def spell_bounds(adj):
    ts = [t for nbrs in adj.values() for _v, iv, _e in nbrs for p in iv for t in p if math.isfinite(t)]
    if not ts:
        raise GuessError("the edges' ranges have no finite times")
    return min(ts), max(ts)


def spell_foremost(adj, s, t0, t1=None, step=0.0):
    """Earliest arrival from s leaving at t0 over spells (tsna's paths.fwd.earliest):
    ({node: arrival}, {node: (from, edge, departure)}). An edge can be crossed from
    d = max(arrival, onset) when d is before its terminus and before t1, and takes step;
    the crossing must end by the terminus (an instant spell takes it whenever)."""
    arr, pred, heap, done = {s: t0}, {}, [(t0, s)], set()
    while heap:
        a, u = heapq.heappop(heap)
        if u in done:
            continue
        done.add(u)
        if t1 is not None and a >= t1:
            continue
        for v, iv, e in adj.get(u, ()):
            for on, te in iv:
                d = max(a, on)
                if t1 is not None and d >= t1:
                    break
                if (d < te and d + step <= te) or on == te == d:
                    if d + step < arr.get(v, math.inf):
                        arr[v] = d + step
                        pred[v] = (u, e, d)
                        heapq.heappush(heap, (d + step, v))
                    break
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

    def wait_of(maxWait, dates):
        """maxWait: for dates a number of days or a length ("12h", "30min"); else in the times' units."""
        if maxWait is None:
            return None
        w = duration(maxWait) if dates else _num(maxWait)
        if w is None or w < 0:
            raise GuessError('maxWait should be a length of time of at least 0, e.g. 2 or "12h" for dates')
        return w

    def kind_of(kind):
        if kind not in KEEP:
            raise GuessError('kind should be "foremost", "fastest" or "shortest"')
        return kind

    def span_text(sec, dates):
        if not dates:
            return f"{sec:g}"
        for unit, name in ((86400, "d"), (3600, "h"), (60, "min")):
            if sec >= unit:
                return f"{round(sec / unit, 1):g}{name}"
        return f"{sec:g}s"

    def with_clock(ev):
        return any(t % 86400 for t, *_ in ev)

    def spells_of(gr, start, end, direction, maxWait, kind, stepTime, backward):
        """(adjacency, t0, t1, step) for paths over the edges' ranges as spells; backward
        works in reversed time (t -> -t)."""
        if maxWait is not None or kind != "foremost":
            raise GuessError('over ranges (no time field) paths are foremost (earliest arrival) and take no maxWait')
        step = _num(stepTime)
        if step is None or step < 0:
            raise GuessError("stepTime should be a number of at least 0")
        adj = spell_adjacency(gr, direction, backward)
        lo, hi = spell_bounds(adj)
        if backward:                         # adj runs in reversed time: lo is minus the last terminus
            return adj, lo if end is None else -float(end), None if start is None else -float(start), step
        return adj, lo if start is None else float(start), None if end is None else float(end), step

    def no_time_options(stepTime, backward):
        if stepTime or backward:
            raise GuessError("stepTime= and backward= are for ranges read as spells: leave out the time field")

    def spell_static(adj, s, t0, t1):
        """Nodes reachable from s over spells on between t0 and t1, ignoring their order."""
        seen, todo = {s}, [s]
        while todo:
            for v, iv, _e in adj.get(todo.pop(), ()):
                if v not in seen and any(b > t0 and (t1 is None or a < t1) for a, b in iv):
                    seen.add(v)
                    todo.append(v)
        return len(seen) - 1

    @cmd
    def temporalReach(source, time=None, start=None, end=None, direction=None, maxWait=None, stepTime=0,
                      backward=False):
        """Asks whom a node could reach through contacts that happen in time
        order: v1 meets b, then b meets c later, and so on. Stores, for every
        node reached, `arrival` (the earliest time it could have it) and
        `reached_by` (the node it got it from; blank for the source and the
        unreached), prints how many it reaches against how many a static path
        reaches, and returns the nodes reached, earliest first. maxWait models
        a rumour that goes stale or an infection that clears; the source
        itself may wait as long as it likes. direction="in" suits reply edges
        author -> parent, which pass news from the parent. With no time field
        it reads the edges' ranges as spells (tsna's tPath): an edge passes
        things on at any time while it is on; backward=true stores instead
        `departure` (the latest time each node could set out and still reach
        the source by end) and `passes_to` (the next node on the way).

        Arguments:
            source     the node it starts from
            time       the edge field of times (numbers or dates): each edge is
                       an event at its time. Default: the edges' ranges as
                       spells [onset, terminus) (addRange)
            start      when to start, a time like the edges' (default: the
                       first event)
            end        when to stop, a time like the edges', or for dates also
                       a length after the start such as "1d" (default: the
                       last event; over spells, forward: no end)
            direction  "out" passes things along each edge from its first node
                       to its second, "in" the other way, "both" either way;
                       default: directed edges one way, undirected both
            maxWait    the longest anything can wait at a node in between
                       before it moves on (for dates a number of days or a
                       length such as "12h"; otherwise in the times' own
                       units); default: no limit
            stepTime   over spells: how long each step takes (tsna's
                       graph.step.time); the edge must stay on that long
            backward   over spells: true finds who could reach the source by
                       end, latest departure first (tsna's bkwd paths)

        Example: temporalReach(v1, time, end="1d", maxWait="2h"); temporalReach(v1, stepTime=1)"""
        gr = g()
        s = node_of(source, "source")
        if time is None:
            return spell_reach(gr, s, start, end, direction, maxWait, stepTime, backward)
        no_time_options(stepTime, backward)
        ev, dates = events_of(gr, time, direction)
        nodes = gr._nodes_list()
        i = nodes.index(s)
        t0 = start_of(start, ev, dates)
        t1 = end_of(end, t0, dates)
        w = wait_of(maxWait, dates)
        if w is None:
            arr, pred = foremost(ev, i, t0, t1)
        else:
            best = journeys(ev, i, t0, t1, w)
            arr = {i: t0, **{k: lab[0] for k, lab in best.items()}}
            pred = {k: ((lab[5][3] if lab[5] else i), lab[4]) for k, lab in best.items()}
        clock = with_clock(ev)
        fa = gr.addNodeField("arrival", "VARCHAR" if dates else DOUBLE, None)
        fr = gr.addNodeField("reached_by", "VARCHAR", "")
        for k, x in enumerate(nodes):
            fa.set(x, show(arr[k], dates, clock) if k in arr else None)
            fr.set(x, nodes[pred[k][0]]._name if k in pred else "")
        reached = sorted((k for k in arr if k != i), key=lambda k: arr[k])
        waiting = f", waiting at most {span_text(w, dates)} at each" if w is not None else ""
        print(f"{s._name} reaches {len(reached)} of {len(nodes) - 1} nodes in time order{waiting} "
              f"(by static paths over the same contacts: {static_reach(ev, i, t0, t1)}); last at {show(arr[reached[-1]], dates, clock) if reached else '-'}")
        return GSet([nodes[k] for k in reached], f"reached from {s._name} in time order")

    def spell_reach(gr, s, start, end, direction, maxWait, stepTime, backward):
        adj, t0, t1, step = spells_of(gr, start, end, direction, maxWait, "foremost", stepTime, backward)
        nodes = gr._nodes_list()
        i = nodes.index(s)
        arr, pred = spell_foremost(adj, i, t0, t1, step)
        sign = -1 if backward else 1
        fa = gr.addNodeField("departure" if backward else "arrival", DOUBLE, None)
        fr = gr.addNodeField("passes_to" if backward else "reached_by", "VARCHAR", "")
        for k, x in enumerate(nodes):
            fa.set(x, sign * arr[k] + 0.0 if k in arr else None)
            fr.set(x, nodes[pred[k][0]]._name if k in pred else "")
        reached = sorted((k for k in arr if k != i), key=lambda k: arr[k])
        static = spell_static(adj, i, t0, t1)
        if backward:
            last = f"; the latest to set out is {nodes[reached[0]]._name} at {sign * arr[reached[0]]:g}" if reached else ""
            print(f"{len(reached)} of {len(nodes) - 1} nodes can reach {s._name} in time order by {-t0:g} "
                  f"(by static paths: {static}){last}")
            return GSet([nodes[k] for k in reached], f"reach {s._name} in time order")
        print(f"{s._name} reaches {len(reached)} of {len(nodes) - 1} nodes in time order over spells "
              f"(by static paths over the same spells: {static}); last at {arr[reached[-1]]:g}" if reached else
              f"{s._name} reaches no one in time order over spells (by static paths: {static})")
        return GSet([nodes[k] for k in reached], f"reached from {s._name} in time order")

    @cmd
    def plotTransmission():
        """Draws the last temporalReach as a transmission timeline (tsna's
        transmissionTimeline): each node reached at its arrival time (across)
        and generation (hops from the source, up), with a line from the node
        it got it from. Pointing at a line highlights its node.

        Example: temporalReach(v1); plotTransmission()"""
        from . import colors
        gr = g()
        fa, fr = gr.node_schema.get("arrival"), gr.node_schema.get("reached_by")
        if fa is None or fr is None or fa.type != DOUBLE:
            # shortcut: numeric times only (ranges, number fields); dates would need a time axis
            raise GuessError("plotTransmission draws temporalReach's arrival and reached_by fields: run "
                             "temporalReach(source) first, with ranges or a field of numbers")
        nodes = {x._name: x for x in gr._nodes_list()}
        got = {x: fa.get(x) for x in nodes.values() if fa.get(x) is not None}

        def generation(x):
            k, seen = 0, {x}
            while (p := nodes.get(fr.get(x) or "")) in got and p not in seen:
                seen.add(p)
                x, k = p, k + 1
            return k

        series = []
        for x in sorted(got, key=lambda x: (got[x], x._name)):
            k = generation(x)
            col = colors.to_rgba_int(x.color, (78, 121, 167, 255))[0]
            p = nodes.get(fr.get(x) or "")
            pts = [[got[x], k]] if k == 0 else [[got[p], k - 1], [got[x], k]]
            series.append({"name": x._name, "color": col, "points": pts, "of": [["n", x._id]],
                           **({"big": True} if k == 0 else {})})
        if len(series) < 2:
            raise GuessError("plotTransmission: the last temporalReach reached no one")
        return session.chart_emit("line", "Transmission timeline", "arrival", "generation", [], series=series,
                                  nokey=True, dots=True)

    @cmd
    def temporalPath(source, target, time=None, start=None, end=None, direction=None, kind="foremost", maxWait=None,
                     stepTime=0):
        """A journey from source to target through contacts in time order (see
        temporalReach): its edges, in order, or an empty list when the target
        can't be reached. Each edge's time is later than the one before. The
        list's label gives when the journey leaves and arrives, how long it
        takes and its hops. With no time field it reads the edges' ranges as
        spells (see temporalReach).

        Arguments:
            source     the node it starts from
            target     the node it ends at
            time       the edge field of times (numbers or dates): each edge is
                       an event at its time. Default: the edges' ranges as
                       spells [onset, terminus) (addRange)
            start      when to start, a time like the edges' (default: the
                       first event)
            end        when to stop, a time like the edges', or for dates also
                       a length after the start such as "1d" (default: the
                       last event)
            direction  "out" passes things along each edge from its first node
                       to its second, "in" the other way, "both" either way;
                       default: directed edges one way, undirected both
            kind       "foremost" arrives earliest; "fastest" takes the least
                       time from its first contact to its last, even if it
                       leaves later; "shortest" uses the fewest contacts
            maxWait    the longest anything can wait at a node in between
                       before it moves on (for dates a number of days or a
                       length such as "12h"; otherwise in the times' own
                       units); default: no limit
            stepTime   over spells: how long each step takes (tsna's
                       graph.step.time)

        Example: temporalPath(v1, v5, time, kind="fastest", maxWait=2)"""
        gr = g()
        s, t = node_of(source, "source"), node_of(target, "target")
        if time is None:
            adj, t0, t1, step = spells_of(gr, start, end, direction, maxWait, kind, stepTime, False)
            nodes = gr._nodes_list()
            i, j = nodes.index(s), nodes.index(t)
            arr, pred = spell_foremost(adj, i, t0, t1, step)
            if j not in arr or j == i:
                print(f"{t._name} can't be reached from {s._name} in time order over spells")
                return GSet([], "no journey")
            hops, k = [], j
            while k != i:
                hops.append(pred[k])
                k = pred[k][0]
            hops.reverse()
            d, a, h = hops[0][2], arr[j], len(hops)
            return GSet([x[1] for x in hops], f"foremost journey {s._name} -> {t._name}: leaves {d:g}, arrives {a:g}, "
                                              f"takes {a - d:g}, {h} hop{'s' * (h != 1)}")
        no_time_options(stepTime, False)
        ev, dates = events_of(gr, time, direction)
        kind = kind_of(kind)
        nodes = gr._nodes_list()
        idx = {x: k for k, x in enumerate(nodes)}
        t0 = start_of(start, ev, dates)
        w = wait_of(maxWait, dates)
        best = journeys(ev, idx[s], t0, end_of(end, t0, dates), w, kind)
        lab = best.get(idx[t])
        if lab is None:
            waiting = f", waiting at most {span_text(w, dates)} at each node" if w is not None else ""
            print(f"{t._name} can't be reached from {s._name} in time order{waiting}")
            return GSet([], "no journey")
        clock = with_clock(ev)
        a, d, h = lab[0], lab[1], lab[2]
        return GSet([x[4] for x in chain(lab)],
                    f"{kind} journey {s._name} -> {t._name}: leaves {show(d, dates, clock)}, "
                    f"arrives {show(a, dates, clock)}, takes {span_text(a - d, dates)}, {h} hop{'s' * (h != 1)}")

    @cmd
    def temporalCentrality(time=None, start=None, end=None, direction=None, kind="foremost", maxWait=None, stepTime=0):
        """Measures every node by time-respecting journeys, stored in three
        fields. Prints the mean temporal and static reach. A node met late in
        the data has little time left, so its numbers are low: compare nodes
        that were active over the same period, or set start. With no time
        field it reads the edges' ranges as spells (see temporalReach;
        temporal_reach + 1 is tsna's tReach).

        Arguments:
            time       the edge field of times (numbers or dates): each edge is
                       an event at its time. Default: the edges' ranges as
                       spells [onset, terminus) (addRange)
            start      when to start, a time like the edges' (default: the
                       first event)
            end        when to stop, a time like the edges', or for dates also
                       a length after the start such as "1d" (default: the
                       last event)
            direction  "out" passes things along each edge from its first node
                       to its second, "in" the other way, "both" either way;
                       default: directed edges one way, undirected both
            kind       which journeys count: "foremost" (earliest arrival);
                       "fastest" (closeness becomes 1 - (arrival - departure)
                       / (end - start)); "shortest" (fewest contacts;
                       closeness becomes the mean of 1 / hops)
            maxWait    the longest anything can wait at a node in between
                       before it moves on (for dates a number of days or a
                       length such as "12h"; otherwise in the times' own
                       units); default: no limit
            stepTime   over spells: how long each step takes (tsna's
                       graph.step.time)

        Fields:
          temporal_reach        how many nodes it can reach in time order
          temporal_closeness    how soon, on average over the other nodes:
                                1 - (arrival - start) / (end - start)
                                for those reached, 0 for the rest; 1 would
                                mean reaching everyone at once
          temporal_betweenness  how many (source, target) earliest-arrival
                                journeys pass through it (one journey per
                                pair; ties go to the earlier edge)

        Example: temporalCentrality(time, end="1d", kind="fastest")"""
        gr = g()
        nodes = gr._nodes_list()
        n = len(nodes)
        if time is None:
            adj, t0, t1, step = spells_of(gr, start, end, direction, maxWait, kind, stepTime, False)
            span = (t1 if t1 is not None else spell_bounds(adj)[1]) - t0
            w = None
            run = lambda s: spell_foremost(adj, s, t0, t1, step)       # noqa: E731
            static_of = lambda s: spell_static(adj, s, t0, t1)          # noqa: E731
        else:
            no_time_options(stepTime, False)
            ev, dates = events_of(gr, time, direction)
            t0 = start_of(start, ev, dates)
            t1 = end_of(end, t0, dates)
            span = (t1 if t1 is not None else ev[-1][0]) - t0
            kind, w = kind_of(kind), wait_of(maxWait, dates)
            run = lambda s: foremost(ev, s, t0, t1)                     # noqa: E731
            static_of = lambda s: static_reach(ev, s, t0, t1)           # noqa: E731
        reach, close, betw = [0] * n, [0.0] * n, [0] * n
        for s in range(n):
            if kind != "foremost" or w is not None:
                best = journeys(ev, s, t0, t1, w, kind)
                reach[s] = len(best)
                score = {"foremost": lambda lab: 1 - (lab[0] - t0) / span if span > 0 else 1.0,
                         "fastest": lambda lab: 1 - (lab[0] - lab[1]) / span if span > 0 else 1.0,
                         "shortest": lambda lab: 1 / lab[2]}[kind]
                close[s] = sum(score(lab) for lab in best.values()) / max(n - 1, 1)
                for lab in best.values():
                    for k in {x[3] for x in chain(lab)[:-1]} - {lab[3]}:
                        betw[k] += 1
                continue
            arr, pred = run(s)
            reach[s] = len(arr) - 1
            close[s] = sum(1 - (t - t0) / span if span > 0 else 1.0 for k, t in arr.items() if k != s) / max(n - 1, 1)
            sub = {k: 1 for k in arr}
            depth = {s: 0}                  # over spells a hop can take no time: children by depth, not just time
            for k in pred:
                up = []
                while k not in depth:
                    up.append(k)
                    k = pred[k][0]
                for x in reversed(up):
                    depth[x] = depth[k] + 1
                    k = x
            for k in sorted(pred, key=lambda k: (-arr[k], -depth[k])):
                p = pred[k][0]
                sub[p] += sub[k]
                if p != s:
                    betw[p] += sub[k]
        for name, typ, vals in (("temporal_reach", INT, reach), ("temporal_closeness", DOUBLE, close),
                                ("temporal_betweenness", INT, betw)):
            f = gr.addNodeField(name, typ, 0)
            for x, v in zip(nodes, vals):
                f.set(x, round(v, 4) if typ == DOUBLE else v)
        static = sum(static_of(s) for s in range(n)) / n
        print(f"temporal reach: {sum(reach) / n:.1f} nodes on average, against {static:.1f} by static paths; "
              "stored temporal_reach, temporal_closeness, temporal_betweenness")


    @cmd
    def interEventTimes(time, minimum=0):
        """The gaps between a node's successive contacts (inter-event times),
        pooled over every node: for each node, the distinct times of the edges
        it is on, sorted, and the differences between neighbors in that list.
        Returns the gaps as a list (in seconds when the times are dates);
        burstiness(gaps) tells how bursty they are.

        Arguments:
            time     the edge field holding each contact's time
            minimum  gaps of this length or less are left out (e.g. 20 when
                     contacts are logged every 20 seconds, so a contact that
                     goes on isn't counted as new ones)

        Example: gaps = interEventTimes(time, minimum=20); burstiness(gaps)"""
        ev, _dates = events_of(g(), time, "both")
        times = {}
        for t, u, _v, _e in ev:
            times.setdefault(u, set()).add(t)
        lo, out = float(minimum), []
        for ts in times.values():
            ts = sorted(ts)
            out += [b - a for a, b in zip(ts, ts[1:]) if b - a > lo]
        return out

    @cmd
    def burstiness(gaps):
        """The burstiness index B = (sd - mean) / (sd + mean) of inter-event
        times (Goh and Barabasi 2008): -1 for perfectly regular events, about
        0 for a Poisson process, towards 1 for bursts separated by long
        silences.

        Arguments:
            gaps  the inter-event times (a list of numbers, e.g. from
                  interEventTimes), or an edge field of contact times, whose
                  interEventTimes are used

        Example: burstiness(interEventTimes(time))"""
        from .model import Field
        if isinstance(gaps, (Field, str)):
            gaps = interEventTimes(gaps)
        x = [float(v) for v in gaps]
        if len(x) < 2:
            raise GuessError("burstiness needs at least two inter-event times")
        mu = sum(x) / len(x)
        sd = math.sqrt(sum((v - mu) ** 2 for v in x) / len(x))
        return 0.0 if sd + mu == 0 else (sd - mu) / (sd + mu)
