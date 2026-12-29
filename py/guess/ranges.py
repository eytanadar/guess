"""Range (existence-interval) queries.

A range is written "1,5-10,20": time 1, the period 5..10 inclusive, and 20.
Ranges are attached to nodes/edges with addRange(obj, "..."), or kept in any
string field. Queries:

    Node rcontains 5          nodes that exist at time 5
    Edge roverlaps (4, 6)     edges existing at some point in 4..6
    g rcontained "0-10"       nodes and edges that only exist within 0..10
    span rexact "1,3"         elements whose `span` field is exactly 1 and 3
    searchContains("5")       all nodes and edges existing at 5

Ranges as spells (networkDynamic's onset and terminus; tsna's durations):

    spellTable()              a row per edge spell: onset, terminus, duration, censoring
    spellDurations("edges")   time each edge is on (or "spells", "dyads", "ties", "nodes")
    plotSpells()              a timeline with a row per edge and a bar per spell
    isActive(e, 0, 1)         is e on at some time in [0, 1) (networkDynamic's is.active)

Time-varying values (networkDynamic's TEAs): a field's value on one element for a spell.

    addTimed(v1, "status", "ill", (3, 8))    v1.status is "ill" over [3, 8)
    getTimed(v1, "status", 5)                "ill"; getTimed(v1, "status") lists the spells
    showTime(5), makeSnapshots(step=1)        set each timed field to its value then

The spell commands, makeSnapshots(), temporalReach() and the other temporal
paths read a range lo-hi as the spell [lo, hi): it starts at lo and has ended
by hi, so "1-3" lasts 2 and a tie on at steps 1 and 2 is "1-3", as in
networkDynamic. showTime and the searches above keep lo and hi both inside.
A range lo-lo is one instant. Elements without ranges count as on all the time.
"""
from .model import EDGE, NODE, Edge, Field, FieldNamespace, Graph, GSet, GuessError, Node, elements_of, note


def parse(spec):
    """Return sorted, merged [(lo, hi), ...] for a range spec."""
    if spec is None:
        return []
    if isinstance(spec, (int, float)) and not isinstance(spec, bool):
        return [(float(spec), float(spec))]
    if isinstance(spec, tuple) and len(spec) == 2 and all(isinstance(v, (int, float)) for v in spec):
        lo, hi = sorted(map(float, spec))
        return [(lo, hi)]
    if isinstance(spec, (list, tuple)):
        out = []
        for part in spec:
            out += parse(part)
        return _merge(out)
    out = []
    for part in str(spec).replace(";", ",").split(","):
        part = part.strip()
        if not part:
            continue
        try:
            if "-" in part[1:]:
                k = part.index("-", 1)
                lo, hi = float(part[:k]), float(part[k + 1:])
                out.append((min(lo, hi), max(lo, hi)))
            else:
                out.append((float(part), float(part)))
        except ValueError:
            raise GuessError(f"bad range {spec!r}: use e.g. \"1,5-10,20\"") from None
    return _merge(out)


def _merge(iv):
    iv = sorted(iv)
    out = []
    for lo, hi in iv:
        if out and lo <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], hi))
        else:
            out.append((lo, hi))
    return out


def _inside(inner, outer):
    return all(any(o[0] <= i[0] and i[1] <= o[1] for o in outer) for i in inner)


def _overlaps(a, b):
    return any(x[0] <= y[1] and y[0] <= x[1] for x in a for y in b)


TESTS = {
    "rcontains": lambda elem, q: bool(q) and _inside(q, elem),
    "roverlaps": lambda elem, q: _overlaps(elem, q),
    "rcontained": lambda elem, q: bool(elem) and _inside(elem, q),
    "rexact": lambda elem, q: elem == q,
}


def fmt(iv):
    return ",".join(f"{_n(lo)}" if lo == hi else f"{_n(lo)}-{_n(hi)}" for lo, hi in iv)


def _n(v):
    return str(int(v)) if float(v).is_integer() else str(v)


def query(lhs, op, spec):
    q = parse(spec)
    test = TESTS[op]
    out = GSet(annotation=f"{lhs!r} {op} {spec!r}")
    if isinstance(lhs, Field):
        for e in lhs.elements():
            if test(parse(lhs.get(e)), q):
                out.append(e)
        return out
    if isinstance(lhs, FieldNamespace):
        graph, kinds = lhs._graph, {lhs._kind}
    elif isinstance(lhs, Graph):
        graph, kinds = lhs, {NODE, EDGE}
    else:
        items = list(elements_of(lhs))
        if not items:
            return out
        graph = items[0]._g
        for e in items:
            if test(graph.ranges.get(e, []), q):
                out.append(e)
        return out
    for e, iv in graph.ranges.items():
        kind = NODE if isinstance(e, Node) else EDGE
        if kind in kinds and _alive(graph, e) and test(iv, q):
            out.append(e)
    # elements without addRange(...) ranges: a text field holding ranges
    # (default "range"; Node.setRangeField(field) chooses another), manual §11.2
    for kind in kinds:
        schema = graph.node_schema if kind == NODE else graph.edge_schema
        f = schema.get(graph.range_fields.get(kind, "range"))
        if f is None:
            continue
        for e in (graph._nodes_list() if kind == NODE else graph._edges_list()):
            if e in graph.ranges:
                continue
            raw = f.get(e)
            if raw in (None, ""):
                continue
            try:
                iv = parse(raw)
            except GuessError:
                continue
            if test(iv, q):
                out.append(e)
    return out


def spell_on(iv, lo, hi=None, rule="any"):
    """Is a spell list on at time lo (hi None) or over [lo, hi)? Spells are half-open
    [onset, terminus); onset == terminus is an instant. None (no ranges) is always on."""
    if iv is None:
        return True
    if hi is None or hi <= lo:
        return any(a <= lo < b or a == b == lo for a, b in iv)
    if rule == "all":
        return any(a <= lo and b >= hi for a, b in iv)
    return any((a < hi and b > lo) or (a == b and lo <= a < hi) for a, b in iv)


def timed_value(spells, lo, hi=None, rule="any"):
    """The value of [(onset, terminus, value), ...] (in onset order) at time lo, or over
    [lo, hi): the earliest there ("any", "earliest"), the latest, or with "all" the one
    lasting the whole window (networkDynamic's rules). None when there is none."""
    hits = [v for a, b, v in spells if spell_on([(a, b)], lo, hi, "all" if rule == "all" else "any")]
    return (hits[-1] if rule == "latest" else hits[0]) if hits else None


def _cut(spells, iv):
    """[(onset, terminus, value)] without the times of the spells iv."""
    out = []
    for a, b, v in spells:
        if a == b:
            out += [] if spell_on(iv, a) else [(a, b, v)]
            continue
        parts = [(a, b)]
        for lo, hi in iv:
            if lo < hi:
                parts = [p for x, y in parts for p in ((x, min(y, lo)), (max(x, hi), y)) if p[0] < p[1]]
        out += [(x, y, v) for x, y in parts]
    return out


def apply_timed(graph, lo, hi=None, rule="any"):
    """Set every timed field (addTimed) to its value at lo or over [lo, hi); the field's
    default where none is in force."""
    for e, fields in graph.timed.items():
        if not _alive(graph, e):
            continue
        schema = graph.node_schema if isinstance(e, Node) else graph.edge_schema
        for name, spells in fields.items():
            f = schema.get(name)
            if f is not None:
                v = timed_value(spells, lo, hi, rule)
                f.set(e, f.default if v is None else v)


def spell_window(graph, start=None, end=None):
    """The observation window (start, end): by default from the first onset to the last
    terminus of any node or edge."""
    ivs = [p for e, iv in graph.ranges.items() if _alive(graph, e) for p in iv]
    if not ivs:
        raise GuessError("no ranges to read as spells: addRange(e, (onset, terminus)), "
                         "makeFromPajek or simulateTERGM(..., ranges=true) give them")
    lo = min(a for a, _ in ivs) if start is None else float(start)
    hi = max(b for _, b in ivs) if end is None else float(end)
    if hi < lo:
        raise GuessError("end should not be before start")
    return lo, hi


def clipped(graph, e, lo, hi):
    """The spells of e inside [lo, hi] as (onset, terminus, onset censored, terminus censored);
    a spell touching the window's edge is censored (it may go on outside it)."""
    iv = graph.ranges.get(e)
    if iv is None:
        iv = [(lo, hi)]
    return [(max(a, lo), min(b, hi), a <= lo, b >= hi) for a, b in iv if spell_on([(a, b)], lo, hi)]


def _alive(graph, e):
    if isinstance(e, Node):
        return graph._nodes.get(e._name) is e
    return e._id in graph._edges


def wave_snapshots(graph):
    """makeFromWaves' graph as states, one per wave (wave k is [t0 + k, t0 + k + 1), as saom reads
    them): (labels, snapshots), or None when no edge has a range."""
    import math
    from .states import Snapshot
    spans = [iv for e in graph._edges_list() for iv in graph.ranges.get(e, [])]
    if not spans:
        return None
    t0, t1 = math.floor(min(a for a, _b in spans)), math.ceil(max(b for _a, b in spans))
    snaps = []
    for t in range(t0, t1):
        sn = Snapshot(graph)
        sn.nodes = {v: x for v, x in sn.nodes.items() if v not in graph.ranges or spell_on(graph.ranges[v], t)}
        for e, x in sn.edges.items():
            x["visible"] = x.get("visible", True) and spell_on(graph.ranges.get(e), t)
        snaps.append(sn)
    return [f"wave {k + 1}" for k in range(len(snaps))], snaps


def install(session):
    g = session.graph
    g.ranges = {}
    # element -> {field: [(onset, terminus, value)]}, in onset order, not overlapping
    # shortcut: undo doesn't restore these (only the field values they set); add them to the undo snapshot if asked
    g.timed = {}

    def addRange(obj, spec):
        """Attaches an existence range to nodes or edges, adding to any range
        they already have.

        Arguments:
            obj   a node, an edge, or a set or list of them
            spec  the range: a string like "1,5-10,20" (time 1, the period
                  5..10 inclusive, and 20), a number, a (low, high) pair, or
                  a list of these"""
        iv = parse(spec)
        for e in elements_of(obj):
            if isinstance(e, (Node, Edge)):
                g.ranges[e] = _merge(g.ranges.get(e, []) + iv)

    def getRange(obj):
        """The range of a node or edge as a string, e.g. "1,5-10,20".

        Arguments:
            obj  the node or edge"""
        return fmt(g.ranges.get(obj, []))

    def isActive(obj, onset, terminus=None, rule="any"):
        """Is a node or edge on at a time, or over the spell [onset, terminus)
        (networkDynamic's is.active)? Its ranges are read as spells; an
        element without ranges is always on. Returns true or false, or for
        a set or list a list of them.

        Arguments:
            obj       a node, an edge, or a set or list of them
            onset     the time, or the start of the spell
            terminus  the end of the spell (default: just the time onset)
            rule      "any": on at some time in the spell; "all": on
                      throughout it

        Example: isActive(g.edges[0], 0, 1)"""
        if rule not in ("any", "all"):
            raise GuessError('isActive: rule is "any" or "all"')
        hi = None if terminus is None else float(terminus)
        test = lambda e: spell_on(g.ranges.get(e), float(onset), hi, rule)      # noqa: E731
        if isinstance(obj, (Node, Edge)):
            return test(obj)
        return [test(e) for e in elements_of(obj)]

    def addTimed(obj, field, value, spec):
        """Gives a field a value on nodes or edges for a time (networkDynamic's
        activate.vertex.attribute): the value holds over each spell [onset,
        terminus) of spec, replacing earlier values over that time. showTime(t)
        and makeSnapshots set the field to the value in force; at other times
        the field has its default. Saved with the graph.

        Arguments:
            obj    a node, an edge, or a set or list of them
            field  the field's name (made if missing, typed by the value)
            value  the value over that time
            spec   when: a (onset, terminus) pair, a number (an instant), a
                   string like "1-3,5-8" or a list of these

        Example: addTimed(v1, "status", "ill", (3, 8))"""
        from .model import _infer_type
        name = getattr(field, "name", field)
        iv = parse(spec)
        for e in elements_of(obj):
            if not isinstance(e, (Node, Edge)):
                continue
            schema = g.node_schema if isinstance(e, Node) else g.edge_schema
            if name not in schema:
                (g.addNodeField if isinstance(e, Node) else g.addEdgeField)(name, _infer_type(value), None)
            old = g.timed.setdefault(e, {}).get(name, [])
            g.timed[e][name] = sorted(_cut(old, iv) + [(lo, hi, value) for lo, hi in iv], key=lambda s: s[:2])

    def getTimed(obj, field, at=None):
        """A field's timed value on a node or edge at a time (addTimed), or
        with no time all of its spells as (onset, terminus, value).

        Arguments:
            obj    the node or edge
            field  the field (or its name)
            at     the time (default: list every spell)

        Example: getTimed(v1, "status", 5)"""
        spells = g.timed.get(obj, {}).get(getattr(field, "name", field), [])
        return list(spells) if at is None else timed_value(spells, float(at))

    def mk(op, name, doc):
        def fn(spec):
            return query(g, op, spec)
        fn.__name__ = name
        fn.__doc__ = doc + """

        Arguments:
            spec  the range to compare with: a string like "1,5-10,20", a
                  number, a (low, high) pair, or a list of these"""
        session.register_command(name, fn)

    OF = ("edges", "spells", "dyads", "ties", "nodes")

    def kinds_of(of, allowed):
        if of not in allowed:
            raise GuessError(f"of should be {', '.join(repr(k) for k in allowed)}, not {of!r}")
        return of

    def spellTable(of="edges", start=None, end=None, filename=None):
        """A row per spell, as networkDynamic's as.data.frame: onset,
        terminus, the edge's two nodes (or the node), duration, and whether
        the spell is censored, that is, reaches the start or end of the
        window and may have begun earlier or gone on later. Spells are cut
        to the window. A range lo-hi is the spell [lo, hi), lasting hi - lo.

        Arguments:
            of     "edges" or "nodes"
            start  the window's start (default: the first onset of any range)
            end    the window's end (default: the last terminus)
            filename  also writes the table as CSV with networkDynamic's
                      column names (onset, terminus, tail, head or
                      vertex.id, onset.censored, terminus.censored,
                      duration, edge.id), which makeFromSpells reads

        Example: spellTable() >> table"""
        from .outformats import Formatted, to_format
        g = session.graph
        kinds_of(of, ("edges", "nodes"))
        lo, hi = spell_window(g, start, end)
        rows = []
        for e in (g._edges_list() if of == "edges" else g._nodes_list()):
            for a, b, c0, c1 in clipped(g, e, lo, hi):
                ends = {"from": e._n1, "to": e._n2} if of == "edges" else {"node": e}
                rows.append({"onset": a, "terminus": b, **ends, "duration": b - a,
                             "onset_censored": c0, "terminus_censored": c1})
        rows.sort(key=lambda r: (r["onset"], r["terminus"]))
        if filename is not None:
            import csv
            import io
            from .webexport import _offer_text
            ids = {}                                       # edge.id: an edge's spells share it
            out = io.StringIO()
            w = csv.writer(out)
            w.writerow(["onset", "terminus"] + (["tail", "head"] if of == "edges" else ["vertex.id"])
                       + ["onset.censored", "terminus.censored", "duration"] + (["edge.id"] if of == "edges" else []))
            for r in rows:
                ends = [r["from"]._name, r["to"]._name] if of == "edges" else [r["node"]._name]
                eid = [ids.setdefault((r["from"], r["to"]), len(ids) + 1)] if of == "edges" else []
                w.writerow([_n(r["onset"]), _n(r["terminus"])] + ends + [str(r["onset_censored"]).upper(),
                           str(r["terminus_censored"]).upper(), _n(r["duration"])] + eid)
            _offer_text(session, filename, out.getvalue(), ".csv")
        return Formatted(rows, to_format(session, "table"))

    def _spell_rows(name, what):
        """The rows of a CSV or TSV spell table as dicts, column names lowercased with _ as ."""
        import csv
        import os
        if not os.path.isfile(str(name)):
            raise GuessError(f"{what}: no file named {name!r}")
        with open(name, newline="", encoding="utf-8-sig") as fh:
            text = fh.read()
        first = text.split("\n", 1)[0]
        rows = list(csv.reader(text.splitlines(), delimiter="\t" if first.count("\t") > first.count(",") else ","))
        if not rows:
            raise GuessError(f"{what}: {name} is empty")
        head = [h.strip().lower().replace("_", ".") for h in rows[0]]
        return head, [dict(zip(head, r)) for r in rows[1:] if any(x.strip() for x in r)]

    def _cell(v):
        """A table cell as a number when it reads as one."""
        v = v.strip()
        for kind in (int, float):
            try:
                return kind(v)
            except ValueError:
                pass
        return v

    def makeFromSpells(filename, nodes=None, directed=False):
        """Replace the graph with a dynamic network from a spell table, as
        networkDynamic's networkDynamic(edge.spells=, vertex.spells=): a row
        per spell with columns onset, terminus, tail and head (also from/to
        or source/target); with other names, the first four columns in that
        order, as networkDynamic reads them. Each spell [onset, terminus) becomes a range on
        its edge: one edge per edge.id when the table has that column, else
        per pair of nodes. Columns networkDynamic writes besides
        (onset.censored, terminus.censored, duration) are skipped; any
        other column is a time-varying value of the edge over its spell
        (addTimed), e.g. weight. spellTable(filename=) writes such a table.
        Values "Inf" and "-Inf" are open-ended spells.

        Arguments:
            filename  the edge spells, a CSV or TSV file
            nodes     a node spell table to read too: onset, terminus and
                      vertex.id (or node, name, id); other columns are
                      time-varying node values. Nodes it leaves out are
                      on all the time
            directed  true makes the edges directed

        Example: makeFromSpells("edge_spells.csv", "vertex_spells.csv")"""
        g = session.graph
        what = "makeFromSpells"

        def pick(head, *names):
            return next((h for h in head if h in names), None)
        head, erows = _spell_rows(filename, what)
        on, off, tail, hd = (pick(head, "onset"), pick(head, "terminus"), pick(head, "tail", "from", "source"),
                             pick(head, "head", "to", "target"))
        if None in (on, off, tail, hd):
            if len(head) < 4:
                raise GuessError(f"{what}: the edge spells need columns onset, terminus, tail and head "
                                 f"(it has {', '.join(head)})")
            on, off, tail, hd = head[:4]
            print(f"{what}: columns by position: onset {on}, terminus {off}, tail {tail}, head {hd}")
        eid = pick(head, "edge.id")
        skip = {on, off, tail, hd, eid, "onset.censored", "terminus.censored", "duration"}
        vrows, vhead, vid = [], [], None
        if nodes is not None:
            vhead, vrows = _spell_rows(nodes, what)
            vid = pick(vhead, "vertex.id", "node", "name", "id")
            if None in (pick(vhead, "onset"), pick(vhead, "terminus"), vid):
                raise GuessError(f"{what}: the node spells need columns onset, terminus and vertex.id "
                                 f"(it has {', '.join(vhead)})")

        def spell(r, where, on="onset", off="terminus"):
            try:
                a, b = float(r[on]), float(r[off])
            except (KeyError, ValueError):
                raise GuessError(f"{what}: {where} has a spell without numbers: {r}") from None
            if b < a:
                raise GuessError(f"{what}: {where} has a spell that ends before it starts: {r}")
            return a, b
        g.clear()
        g.ranges.clear()
        g.timed.clear()
        timed = session.ns["addTimed"]
        for r in vrows:
            v = g.addNode(r[vid].strip())
            sp = spell(r, nodes)
            g.ranges[v] = _merge(g.ranges.get(v, []) + [sp])
            for k in vhead:
                if k not in (vid, "onset", "terminus", "onset.censored", "terminus.censored", "duration") and r[k].strip():
                    timed(v, k.replace(".", "_"), _cell(r[k]), sp)
        edges = {}
        for r in erows:
            a, b = r[tail].strip(), r[hd].strip()
            key = r[eid].strip() if eid else (a, b) if directed or a <= b else (b, a)
            e = edges.get(key)
            if e is None:
                e = edges[key] = g.addEdge(g.addNode(a), g.addNode(b), bool(directed))
            sp = spell(r, filename, on, off)
            g.ranges[e] = _merge(g.ranges.get(e, []) + [sp])
            for k in head:
                if k not in skip and r[k].strip():
                    timed(e, k.replace(".", "_"), _cell(r[k]), sp)
        session.scene()
        merged = sum(len(g.ranges[e]) for e in edges.values())
        note(f"loaded {len(g._nodes_list())} nodes, {len(edges)} edges, {len(erows)} edge spells"
             + (f" ({merged} once overlapping and touching spells merge)" if merged != len(erows) else "")
             + (f", {len(vrows)} node spells" if vrows else ""))

    def makeFromWaves(waves, start=0, directed=None):
        """Combine several networks (panel waves) into one dynamic network,
        as networkDynamic(network.list=): wave k (from 0) is the spell
        [start + k, start + k + 1), so each edge's range says in which waves
        it was there; makeSnapshots, spellDurations, temporalReach and
        tergm then read the waves. Each wave is a saved state or a graph
        file (any format makeFromFile reads); nodes match by name. Node and
        edge fields keep their values from the last wave they are in. Nodes
        get ranges only when some wave lacks them.

        Arguments:
            waves  a list of saved states' names or file names, in order
            start  the time of the first wave
            directed  true makes the edges of wave files without their
                      own direction (edge lists, tables) directed

        Example: makeFromWaves(["wave1.csv", "wave2.csv", "wave3.csv"])"""
        import os
        g = session.graph
        if isinstance(waves, str) or len(waves) < 1:
            raise GuessError("makeFromWaves takes a list of states or files, e.g. makeFromWaves([\"w1.csv\", \"w2.csv\"])")
        node_vals, node_in, edge_vals, edge_in = {}, {}, {}, {}
        for k, w in enumerate(waves):
            if isinstance(w, str) and os.path.isfile(w):
                session.system["makeFromFile"][0](w, directed=directed)
            else:
                session.ns["loadState"](w)
            for v in g._nodes_list():
                node_vals[v._name] = dict(v._vals)
                node_in.setdefault(v._name, []).append(k)
            for e in g._edges_list():
                if not e._vals.get("visible", True):              # hidden by showTime: not in the wave
                    continue
                a, b = e._n1._name, e._n2._name
                key = (a, b, True) if e._directed else (min(a, b), max(a, b), False)
                edge_vals[key] = dict(e._vals)
                edge_in.setdefault(key, []).append(k)
        g.remove(g._edges_list())
        g.ranges.clear()
        ns, es = g.node_schema, g.edge_schema
        for name, vals in node_vals.items():
            if name not in g._nodes:
                v = g.addNode(name)
                v._vals.update({f: x for f, x in vals.items() if f in ns})
        for (a, b, d), vals in edge_vals.items():
            e = g.addEdge(a, b, d)
            e._vals.update({f: x for f, x in vals.items() if f in es and f != "visible"})
            g.ranges[e] = _merge([(start + k, start + k + 1) for k in edge_in[(a, b, d)]])
        if any(len(ks) < len(waves) for ks in node_in.values()):
            for name, ks in node_in.items():
                g.ranges[g._nodes[name]] = _merge([(start + k, start + k + 1) for k in ks])
        session.scene()
        print(f"{len(waves)} waves: {len(node_vals)} nodes, {len(edge_vals)} edges over {_n(start)}..{_n(start + len(waves))} "
              f"(wave k is the spell [{_n(start)} + k, {_n(start)} + k + 1))")

    def spellDurations(of="edges", counts=False, start=None, end=None, direction=None, show=True):
        """How long ties or nodes are on, from their ranges read as spells
        (tsna's edgeDuration, tiedDuration and vertexDuration). Spells are cut
        to the window, so durations of spells that are censored (on at its
        start or end) are lower bounds. Returns the values; for edges, ties
        and nodes also stores them in a field (edge_duration, tied_duration,
        node_duration; with counts, edge_spells, tied_spells, node_spells),
        prints the mean and plots a histogram.

        Arguments:
            of         what to measure: "edges" (each edge's total time on),
                       "spells" (each spell), "dyads" (each pair of nodes,
                       adding up parallel edges), "ties" (each node's total
                       time tied, over its edges) or "nodes" (each node's own
                       ranges)
            counts     true counts spells instead of adding up their time
            start      the window's start (default: the first onset of any
                       range)
            end        the window's end (default: the last terminus)
            direction  for "ties" with directed edges: "out" (the default),
                       "in" or "both"
            show       false prints and plots nothing

        Example: spellDurations("spells"); mean(edge_duration)"""
        g = session.graph
        kinds_of(of, OF)
        if direction is not None and direction not in ("out", "in", "both"):
            raise GuessError('direction should be "out", "in" or "both"')
        lo, hi = spell_window(g, start, end)
        nodes = of in ("ties", "nodes")
        elems = g._nodes_list() if of == "nodes" else g._edges_list()
        spells = {e: clipped(g, e, lo, hi) for e in elems}
        amount = (lambda sp: len(sp)) if counts else (lambda sp: sum(b - a for a, b, _c0, _c1 in sp))
        cut = sum(c0 or c1 for sp in spells.values() for _a, _b, c0, c1 in sp)
        if of == "spells":
            vals = [b - a if not counts else 1 for sp in spells.values() for a, b, _c0, _c1 in sp]
        elif of == "dyads":
            by = {}
            for e, sp in spells.items():
                k = (e._n1, e._n2) if e._directed or e._n1._id <= e._n2._id else (e._n2, e._n1)
                by.setdefault(k, []).extend(sp)
            vals = [amount(sp) for sp in by.values() if sp]
        elif of == "ties":
            tot = {v: 0 for v in g._nodes_list()}
            for e, sp in spells.items():
                way = direction or ("out" if e._directed else "both")
                for v in ([e._n1] if way != "in" else []) + ([e._n2] if way != "out" else []):
                    tot[v] += amount(sp)
            vals = list(tot.values())
        else:
            vals = [amount(spells[e]) for e in elems if spells[e]]
        if of in ("edges", "ties", "nodes"):
            from .model import DOUBLE, INT
            name = {"edges": "edge", "ties": "tied", "nodes": "node"}[of] + ("_spells" if counts else "_duration")
            add = g.addNodeField if nodes else g.addEdgeField
            f = add(name, INT if counts else DOUBLE, 0)
            for e in (g._nodes_list() if nodes else elems):
                f.set(e, tot[e] if of == "ties" else amount(spells[e]))
        if show and vals:
            import statistics
            what = "spells" if counts else "time on"
            print(f"{of}: {len(vals)}, mean {what} {statistics.fmean(vals):.4g}, median {statistics.median(vals):g}; "
                  f"window {_n(lo)}..{_n(hi)}, {cut} spell{'s' * (cut != 1)} censored (cut at its start or end)")
            session.chart_histogram(vals, 10, False, f"{'Spell counts' if counts else 'Durations'}: {of}")
        return vals

    def plotSpells(of="edges", elements=None, start=None, end=None):
        """A timeline of spells (ndtv's timeline): a row per edge or node
        across time, with a bar for each spell, in the element's color.
        Pointing at a bar highlights its element in the graph. Rows go in
        order of first onset. An instant (a range lo-lo) is a dot.

        Arguments:
            of        "edges", "nodes" or "both" (nodes first)
            elements  just these nodes or edges (default: all with ranges)
            start     the window's start (default: the first onset)
            end       the window's end (default: the last terminus)

        Example: plotSpells("both")"""
        from . import colors
        g = session.graph
        kinds_of(of, ("edges", "nodes", "both"))
        lo, hi = spell_window(g, start, end)
        if elements is not None:
            pool = [e for e in elements_of(elements) if isinstance(e, (Node, Edge))]
        else:
            pool = ([v for v in g._nodes_list() if v in g.ranges] if of != "edges" else []) + \
                   ([e for e in g._edges_list() if e in g.ranges] if of != "nodes" else [])
        rows = [(e, sp) for e in pool if (sp := clipped(g, e, lo, hi))]
        rows.sort(key=lambda r: (isinstance(r[0], Edge), r[1][0][0]))
        cap = 400
        if len(rows) > cap:     # shortcut: a fixed row cap keeps the chart readable; add paging if asked
            print(f"plotSpells: showing the first {cap} of {len(rows)} rows (pick some with elements=)")
            rows = rows[:cap]
        if not rows:
            raise GuessError("plotSpells: no spells in the window")
        series = []
        for k, (e, sp) in enumerate(rows, 1):
            label = e._name if isinstance(e, Node) else f"{e._n1._name}–{e._n2._name}"
            col = colors.to_rgba_int(e.color, (78, 121, 167, 255))[0]
            kind = "n" if isinstance(e, Node) else "e"
            for a, b, _c0, _c1 in sp:
                series.append({"name": label, "color": col, "points": [[a, k], [b, k]], "of": [[kind, e._id]],
                               **({"big": True} if a == b else {})})
        ylabel = {"edges": "edges", "nodes": "nodes", "both": "nodes, then edges"}[of]
        return session.chart_emit("line", "Spell timeline", "time", ylabel, [], series=series, nokey=True,
                                  xRange=[lo, hi] if hi > lo else None, yRange=[0, len(rows) + 1])

    session.register_command("spellTable", spellTable)
    session.register_command("makeFromSpells", makeFromSpells)
    session.register_command("makeFromWaves", makeFromWaves)
    session.register_command("spellDurations", spellDurations)
    session.register_command("plotSpells", plotSpells)
    session.register_command("addRange", addRange)
    session.register_command("getRange", getRange)
    session.register_command("isActive", isActive)
    session.register_command("addTimed", addTimed)
    session.register_command("getTimed", getTimed)
    mk("rcontains", "searchContains", "Nodes and edges whose range contains the given range.")
    mk("roverlaps", "searchOverlap", "Nodes and edges whose range overlaps the given range.")
    mk("rcontained", "searchContained", "Nodes and edges whose range lies inside the given range.")
    mk("rexact", "searchExact", "Nodes and edges whose range equals the given range.")
