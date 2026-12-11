"""The cluster viewer: a dock panel of small drawings, one per group of a node
field (clusterView), or of motif patterns (showMotifs(panel=true)).

Each tile is self-contained: its nodes as [x, y, size, colour] in any units (the
app scales each tile to fit), its edges as pairs of node indexes, and the live
elements it stands for (hovering a tile highlights them, clicking selects).
"""
from . import colors
from .model import NODE, GuessError, group_by


def emit_tiles(session, key, title, tiles, columns=None, live=False, images=False):
    """Show tiles in the dock's cluster viewer (one panel per key). Sent as a chart,
    so one made by a chart command (clusterView) can be live."""
    cid = f"tiles:{key}"
    if live and session._refreshing is None:
        session.live_charts.add(cid)
    session.chart_out({"type": "tiles", "id": cid, "title": title, "tiles": tiles,
                       **({"columns": int(columns)} if columns else {}), **({"images": True} if images else {})})


def _colour(n):
    return colors.to_rgba_int(n.color, (100, 149, 237, 255))[0]


def _guess_field(g):
    """The clustering to show when none is named: the newest *_class field (louvainClusters, ...)."""
    names = [k for k, f in g.node_schema.items() if k.endswith("_class") or k in ("cluster", "community")]
    if not names:
        raise GuessError("clusterView(field): no cluster field yet (louvainClusters() makes louvain_class)")
    return g.node_schema[names[-1]]


def _ordered(g, groups, f, order):
    """The groups in the order asked for (see clusterView)."""
    if isinstance(order, (list, tuple)):
        rank = {v: k for k, v in enumerate(order)}
        return sorted(groups, key=lambda grp: (rank.get(getattr(grp[0], f.name), len(rank)), -len(grp)))
    name = getattr(order, "name", order)
    name = str(name)
    rev = name.startswith("-")
    name = name.lstrip("-")
    if name == "size":
        key = lambda grp: -len(grp)                                             # noqa: E731
    elif name == "value":
        def key(grp):
            v = getattr(grp[0], f.name)
            num = isinstance(v, (int, float)) and not isinstance(v, bool)
            return (v is None, not num, v if num else 0, "" if num else str(v))   # numbers in number order
    else:
        o = g.node_schema.get(name)
        if o is None:
            raise GuessError(f'clusterView order= is "size", "value", a node field or a list of values, not {order!r}')

        def key(grp):
            vals = [v for v in (o.get(n) for n in grp) if isinstance(v, (int, float)) and not isinstance(v, bool)]
            return -(sum(vals) / len(vals)) if vals else float("inf")
    out = sorted(groups, key=key)
    return out[::-1] if rev else out


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    @cmd
    def clusterView(field=None, relayout=False, count=60, order="size", columns=None, live=False, images=False):
        """clusterView(louvain_class) opens a panel with a small drawing of each
        group of a node field (largest first, up to count), each scaled to fit
        its tile. relayout=true lays each group out on its own (a spring
        layout of just its nodes and the edges among them) instead of keeping
        its place in the whole drawing. Hovering a tile highlights its nodes,
        clicking selects them; pointing at nodes in the graph lights up their
        tiles. With no field, the newest clustering (a *_class field).
        order= sets the order of the tiles: "size" (largest first, the default),
        "value" (by the field's value), a numeric node field (highest group
        average first, e.g. order=pagerank), or a list of values; a leading
        "-" reverses it ("-size": smallest first). columns=1 shows one tile
        per row (wider tiles); the default fits as many as the panel allows.
        live=true redraws it after every change to the graph (or click Live
        on the panel). images=true draws each tile as a picture (PNG) instead
        of SVG, which is much lighter with many or big clusters (count=500)."""
        g = session.graph
        from .model import as_field
        f = _guess_field(g) if field is None else as_field(g, field)
        if f.kind != NODE:
            raise GuessError("clusterView(field) needs a node field, e.g. clusterView(louvain_class)")
        groups = _ordered(g, group_by([n for n in g._nodes_list() if n.visible], f), f, order)
        shown = groups[:int(count)]
        from .algorithms import _nx
        nx = _nx() if relayout else None
        tiles = []
        for grp in shown:
            index = {n._id: k for k, n in enumerate(grp)}
            edges = [e for e in g._edges_list() if e.visible and e._n1._id in index and e._n2._id in index
                     and e._n1 is not e._n2]
            if nx is not None and len(grp) > 1:
                G = nx.Graph()
                G.add_nodes_from(range(len(grp)))
                G.add_edges_from((index[e._n1._id], index[e._n2._id]) for e in edges)
                pos = nx.spring_layout(G, seed=1)
                xy = [(float(pos[k][0]), float(pos[k][1])) for k in range(len(grp))]
                size = [1.0] * len(grp)
            else:
                xy = [(n.x + n.width / 2, n.y + n.height / 2) for n in grp]
                size = [max(n.width, n.height) for n in grp]
            value = getattr(grp[0], f.name)
            tiles.append({
                "label": f"{value}", "caption": f"{len(grp)} nodes, {len(edges)} edges",
                "nodes": [c for k, n in enumerate(grp) for c in (xy[k][0], xy[k][1], size[k], _colour(n))],
                "edges": [c for e in edges for c in (index[e._n1._id], index[e._n2._id])],
                "ids": [["n", n._id] for n in grp] + [["e", e._id] for e in edges],
                "q": f"{f.name} == {value!r}",
            })
        more = f" (the {len(shown)} largest of {len(groups)})" if len(groups) > len(shown) else ""
        emit_tiles(session, f.name, f"{f.name}: {len(groups)} groups{more}", tiles, columns=columns, live=live, images=images)
        import sys
        if sys.platform != "emscripten":
            print(f"{len(groups)} groups of {f.name}{more}: the cluster viewer shows in the GUESS app")
