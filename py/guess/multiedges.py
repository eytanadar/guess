"""How several edges between the same two nodes are drawn (multiEdges).

Drawing only: queries, degrees and the data table still see every edge
(groupEdges() is the one that changes the data). The renderer groups the
visible edges by pair; this module sends the style and, for order= and at=,
a rank or a 0..1 position for each edge that has a twin.
"""
from .model import EDGE, Field, GuessError

STYLES = ("fan", "lanes", "merge", "stripes", "badge", "ticks")
MERGED = ("merge", "stripes", "badge", "ticks")       # drawn (or handled) as one edge per pair


def _field_name(f, what):
    if f is None:
        return None
    name = f.name if isinstance(f, Field) else f
    if isinstance(f, Field) and f.kind != EDGE:
        raise GuessError(f"{what} needs an edge field")
    if not isinstance(name, str):
        raise GuessError(f"{what} needs an edge field, e.g. {what}kind")
    return name


def _twins(graph):
    """Edges that share their pair of nodes with another edge."""
    groups = {}
    for e in graph._edges_list():
        a, b = e._n1._id, e._n2._id
        groups.setdefault((min(a, b), max(a, b)), []).append(e)
    return [e for es in groups.values() if len(es) > 1 for e in es]


def _sort_key(v):
    return (0, v, "") if isinstance(v, (int, float)) and not isinstance(v, bool) else (1, 0, str(v))


def record(session, m):
    """The overlay record for the multiEdges settings m (per-edge values read now)."""
    if m is None:
        return None
    from .timeline import to_time
    out = {"style": m["style"], "maxSpread": m["maxSpread"], "expand": m["expand"]}
    gr = session.graph
    twins = None
    if m["order"] and m["order"] in gr.edge_schema:
        f = gr.edge_schema[m["order"]]
        twins = _twins(gr)
        vals = {e: f.get(e) for e in twins}
        ranks = {v: k for k, v in enumerate(sorted({v for v in vals.values() if v is not None}, key=_sort_key))}
        out["order"] = {e._id: ranks[v] for e, v in vals.items() if v is not None}
    if m["at"] and m["at"] in gr.edge_schema:
        f = gr.edge_schema[m["at"]]
        twins = _twins(gr) if twins is None else twins
        pos = {}
        for e in twins:
            v = f.get(e)
            t = v if isinstance(v, (int, float)) and not isinstance(v, bool) else to_time(v)
            if t is not None:
                pos[e._id] = float(t)
        if pos:
            lo, hi = min(pos.values()), max(pos.values())
            out["at"] = {i: (0.5 if hi == lo else (t - lo) / (hi - lo)) for i, t in pos.items()}
    return out


def watched(m):
    """The edge fields the record depends on (it is resent when they or the edges change)."""
    return frozenset(x for x in (m["order"], m["at"]) if x) if m else frozenset()


def install(session):
    view = session.view

    def multiEdges(style="fan", order=None, at=None, maxSpread=0.4, expand=None):
        """Sets how several edges between the same two nodes are drawn; the edges
        themselves don't change (groupEdges() merges them in the data).
        multiEdges() goes back to the default. Styles:
          "fan"      curves spreading out (the default), at most maxSpread of
                     the edge's length to each side; self-loops nest
          "lanes"    straight lines side by side, like rail tracks
          "merge"    one edge per pair: as wide as its edges together, in
                     their most common color; the hover tip counts them
          "stripes"  one band per pair made of each edge's color and width
                     (color by kind first to see the mix)
          "badge"    one edge with the number of edges in a bubble
          "ticks"    one edge with a tick per member, placed along it by at=

        Arguments:
            style      "fan", "lanes", "merge", "stripes", "badge" or "ticks"
            order      edge field: edges with the same value go in the same lane
                       on every pair (fan, lanes, stripes) (default: none)
            at         for "ticks", a number or date edge field placing each tick
                       along the edge, earliest at the source end
            maxSpread  for "fan", how far the curves spread to each side, as a
                       share of the edge's length (above 0, at most 1)
            expand     for the merged styles, "click" opens a merged pair into a
                       fan on click, "hover" while the pointer is on it (default:
                       never)"""
        style = str(style).lower()
        if style not in STYLES:
            raise GuessError("multiEdges style should be " + ", ".join(f'"{s}"' for s in STYLES))
        if expand is not None:
            expand = str(expand).lower()
            if expand not in ("click", "hover"):
                raise GuessError('expand should be "click" or "hover"')
            if style not in MERGED:
                raise GuessError(f'expand= opens merged pairs: use it with {", ".join(MERGED)}')
        if at is not None and style != "ticks":
            raise GuessError('at= places the ticks of multiEdges("ticks", at=date)')
        try:
            spread = float(maxSpread)
        except (TypeError, ValueError):
            raise GuessError("maxSpread should be a number, e.g. 0.4") from None
        if not 0 < spread <= 1:
            raise GuessError("maxSpread should be above 0 and at most 1 (a share of the edge's length)")
        order_name, at_name = _field_name(order, "order="), _field_name(at, "at=")
        for name, what in ((order_name, "order="), (at_name, "at=")):
            if name is not None and name not in session.graph.edge_schema:
                raise GuessError(f"{what}: no edge field {name!r}")
        if style == "fan" and order_name is None and spread == 0.4:
            view.multi = None
        else:
            view.multi = {"style": style, "order": order_name, "at": at_name, "maxSpread": spread, "expand": expand}
        session.graph.watched = watched(view.multi)
        view.changed()

    session.register_command("multiEdges", multiEdges)
    session.choices["multiEdges.style"] = STYLES
    session.choices["multiEdges.expand"] = ["click", "hover"]
