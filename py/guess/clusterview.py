"""Galleries: dock panels of small drawings. One per group (clusterGallery, or any
groups >> gallery), per saved state (stateGallery: a film strip) or per motif pattern
(showMotifs(panel=true)). All take side="right" (a grid down the right, the default)
or side="bottom" (one long row under the graph), columns= and images=.

Each tile is self-contained: its nodes as [x, y, size, color] in any units (the
app scales each tile to fit), its edges as pairs of node indexes, and the live
elements it stands for (hovering a tile highlights them, clicking selects).
"""
from . import colors
from .model import NODE, Field, GuessError, group_by


SIDES = ("right", "bottom")


def z_color(z):
    """A z-score as a color: blue (rarer than chance) - gray - red (commoner), saturating at |z| = 3;
    no z (nothing to compare with) is cornflower blue."""
    if z is None:
        return 0x6495ED
    t = max(-1.0, min(1.0, z / 3))
    end = (220, 40, 40) if t > 0 else (40, 80, 220)
    r, g, b = (round(220 + (c - 220) * abs(t)) for c in end)
    return (r << 16) | (g << 8) | b


def emit_tiles(session, key, title, tiles, columns=None, live=False, images=False, side="right", shared=False):
    """Show tiles in a gallery panel (one per key). Sent as a chart, so one made by a
    chart command (clusterGallery) can be live. shared=true draws every tile at one
    scale (states of one network: a node sits in the same place in every frame)."""
    if side not in SIDES:
        raise GuessError(f'side= is "right" (a grid down the right) or "bottom" (a row under the graph), not {side!r}')
    cid = f"tiles:{key}"
    if live and session._refreshing is None:
        session.live_charts.add(cid)
    session.chart_out({"type": "tiles", "id": cid, "title": title, "tiles": tiles,
                       **({"columns": int(columns)} if columns else {}), **({"images": True} if images else {}),
                       **({"side": side} if side != "right" else {}), **({"shared": True} if shared else {})})


def outline(xy, pad, shape="hull"):
    """A closed outline around points [(x, y), ...] as a flat [x, y, ...] list: their convex hull
    grown by pad, or shape="ellipse": the ellipse 2 standard deviations out (plus pad)."""
    import numpy as np
    p = np.asarray(xy, float)
    t = np.linspace(0, 2 * np.pi, 24, endpoint=False)
    ring = np.c_[np.cos(t), np.sin(t)]
    if shape == "ellipse":
        val, vec = np.linalg.eigh(np.cov(p.T) if len(p) > 1 else np.zeros((2, 2)))
        out = p.mean(0) + (ring * (2 * np.sqrt(np.maximum(val, 0)) + pad)) @ vec.T
        return [float(v) for v in out.ravel()]
    p = np.unique((p[:, None, :] + pad * ring[None, ::3]).reshape(-1, 2), axis=0)    # a ring of 8 around each point

    def half(pts):                      # Andrew's monotone chain, one side
        h = []
        for q in pts:
            while len(h) > 1 and ((h[-1][0] - h[-2][0]) * (q[1] - h[-2][1])
                                  - (h[-1][1] - h[-2][1]) * (q[0] - h[-2][0])) <= 0:
                h.pop()
            h.append(q)
        return h[:-1]
    return [float(v) for q in half(p) + half(p[::-1]) for v in q]


def method_tile(g, label, caption="", ncolor=None, ecolor=None, code=None, tip=None, hulls=None, paths=None,
                edge_focus=False):
    """A gallery tile of the whole graph as laid out now, for comparing methods (bestX(gallery=true)):
    ncolor / ecolor map a node / edge to a color (anything colors.to_rgba_int takes; missing: as drawn,
    edges a light gray); code runs when the tile is clicked. hulls: outlines [(points, color), ...]
    (points [x, y, ...] as outline() gives); paths: edge -> the (x, y) points it bends through."""
    nodes = [n for n in g._nodes_list() if n.visible]
    index = {n._id: k for k, n in enumerate(nodes)}
    edges = [e for e in g._edges_list() if e.visible and e._n1._id in index and e._n2._id in index
             and e._n1 is not e._n2]
    ncolor, ecolor = ncolor or {}, ecolor or {}

    def rgb(c, default):
        return colors.to_rgba_int(c if c is not None else default)[0]
    tile = {
        "label": str(label), "caption": caption or f"{len(nodes)} nodes, {len(edges)} edges",
        "nodes": [c for n in nodes for c in (n.x + n.width / 2, n.y + n.height / 2, max(n.width, n.height) or 1.0,
                                             rgb(ncolor.get(n), n.color or "cornflowerblue"))],
        "edges": [c for e in edges for c in (index[e._n1._id], index[e._n2._id])],
        "ecolors": [rgb(ecolor.get(e), "230,85,13" if edge_focus and not ecolor else "150,150,150") for e in edges],
        "nids": [n._id for n in nodes], "ids": [],
        "nodeScale": 0.6,           # small dots: the tiles compare what each method does to the edges and groups
    }
    if edge_focus:                  # the edges are the point (backbones, bundles): pin-point nodes, thick edges
        tile["nodeScale"], tile["edgeWidth"] = 0.3, 2.2
    if hulls:
        tile["hulls"] = [{"points": list(p), "color": rgb(c, "gray")} for p, c in hulls]
    if paths:
        tile["paths"] = [[float(v) for q in paths.get(e, ()) for v in q] for e in edges]
    if ecolor:                                   # the edges it picks out stand out; the rest are drawn faint
        tile["faint"] = [k for k, e in enumerate(edges) if e not in ecolor]
    if code:
        tile["code"] = code
    if tip:
        tile["tip"] = list(tip)
    return tile


def method_gallery(session, g, title, rows, key, paint, edge_focus=False):
    """bestX(gallery=true): a method_tile per scored row, best first, captioned with its score;
    paint(row) -> (ncolor, ecolor). Clicking a tile runs the row's link code."""
    rows = sorted((r for r in rows if "score" in r), key=lambda r: -r["score"])
    tiles = [method_tile(g, r[key], f"score {r['score']}", *paint(r), code=next(iter(r.get("_run", {}).values()), None),
                         edge_focus=edge_focus)
             for r in rows]
    emit_tiles(session, f"best:{title}", title, tiles, shared=True)


def mix(t, lo=(220, 220, 220), hi=(253, 141, 60)):
    """A color between lo (t = 0) and hi (t = 1), as "r,g,b"."""
    t = max(0.0, min(1.0, float(t)))
    return ",".join(str(round(a + (b - a) * t)) for a, b in zip(lo, hi))


def group_tile(g, grp, label, q=None, relayout=False):
    """A tile drawing a group of nodes and the visible edges among them: in place, or
    relayout=true laid out on its own."""
    index = {n._id: k for k, n in enumerate(grp)}
    edges = [e for e in g._edges_list() if e.visible and e._n1._id in index and e._n2._id in index
             and e._n1 is not e._n2]
    nx = None
    if relayout and len(grp) > 1:
        from .algorithms import _nx
        nx = _nx()
    if nx is not None:
        G = nx.Graph()
        G.add_nodes_from(range(len(grp)))
        G.add_edges_from((index[e._n1._id], index[e._n2._id]) for e in edges)
        pos = nx.spring_layout(G, seed=1)
        xy = [(float(pos[k][0]), float(pos[k][1])) for k in range(len(grp))]
        size = [1.0] * len(grp)
    else:
        xy = [(n.x + n.width / 2, n.y + n.height / 2) for n in grp]
        size = [max(n.width, n.height) for n in grp]
    return {
        "label": str(label), "caption": f"{len(grp)} nodes, {len(edges)} edges",
        "nodes": [c for k, n in enumerate(grp) for c in (xy[k][0], xy[k][1], size[k], _colour(n))],
        "edges": [c for e in edges for c in (index[e._n1._id], index[e._n2._id])],
        "ids": [["n", n._id] for n in grp] + [["e", e._id] for e in edges],
        **({"q": q} if q else {}),
    }


def _visible(snap):
    nodes = [n for n, v in snap.nodes.items() if v.get("visible", True)]
    ids = {n._id for n in nodes}
    edges = [e for e, v in snap.edges.items() if v.get("visible", True) and e._n1._id in ids
             and e._n2._id in ids and e._n1 is not e._n2]
    return nodes, edges


def _xy(v):
    w, h = v.get("width", 0.0) or 0.0, v.get("height", 0.0) or 0.0
    return (v.get("x", 0.0) + w / 2, v.get("y", 0.0) + h / 2, max(w, h) or 1.0,
            colors.to_rgba_int(v.get("color") or "cornflowerblue")[0])     # unset: the default, as drawn


def state_tile(snap, key, caption="", prev=None, edge_colors=False):
    """A film-strip frame: the saved state drawn as saved (its visible nodes where they
    were, in their colors), each node named so pointing at it follows it from frame to
    frame; clicking the frame morphs to the state. prev (the frame before): mark what is
    new since it and leave faint ghosts of the nodes that left."""
    nodes, edges = _visible(snap)
    index = {n._id: k for k, n in enumerate(nodes)}
    loops = sum(1 for e, v in snap.edges.items() if e._n1 is e._n2 and e._n1._id in index and v.get("visible", True))
    tile = {
        "label": str(key), "caption": caption or f"{len(nodes)} nodes, {len(edges) + loops} edges",
        "nodes": [c for n in nodes for c in _xy(snap.nodes[n])],
        "edges": [c for e in edges for c in (index[e._n1._id], index[e._n2._id])],
        "nids": [n._id for n in nodes], "ids": [],
        "code": f"morph({key!r})",
    }
    if edge_colors:                       # drawn in their own colors, as in the graph (console pictures)
        tile["ecolors"] = [colors.to_rgba_int(snap.edges[e].get("color") or "dandelion")[0] for e in edges]
    if prev is not None:
        pn, pe = _visible(prev)
        pn_set, pe_set = set(pn), set(pe)
        gone = [n for n in pn if n._id not in index]
        tile["added"] = [k for k, n in enumerate(nodes) if n not in pn_set]
        tile["addedEdges"] = [k for k, e in enumerate(edges) if e not in pe_set]
        tile["ghosts"] = [c for n in gone for c in _xy(prev.nodes[n])[:3]]
        if not caption and (tile["added"] or gone):        # nothing came or went: the plain counts
            tile["caption"] = f"+{len(tile['added'])} −{len(gone)} nodes"
    return tile


def gallery_format(ctx, side="right", columns=None, images=False, relayout=False, count=60, order="size", live=False, **_):
    """groups >> gallery: a tile per group (one tile for a set)."""
    from .outformats import _ann, _session
    v = ctx.value
    session = _session
    if isinstance(v, Field) and v.kind == NODE:      # louvain_class >> gallery: a tile per value
        session.system["clusterGallery"][0](v, relayout=relayout, count=count, columns=columns, images=images, side=side,
                                            order=order, live=live)
        return {"g": [f"{v.name}: gallery"], "a": v.name}
    if ctx.kind not in ("groups", "set"):
        return None
    g = session.graph
    groups = [list(x) for x in v] if ctx.kind == "groups" else [list(v)]
    anns = [_ann(x) for x in v] if ctx.kind == "groups" else [_ann(v)]
    tiles = []
    for grp, ann in list(zip(groups, anns))[:int(count)]:
        nodes = [n for n in grp if hasattr(n, "width")]
        if not nodes:
            continue
        query = ann if ann and any(op in ann for op in ("==", "<", ">", "!=")) else None
        label = ann.split("==", 1)[1].strip().strip("'\"") if query and "==" in ann else (ann or f"{len(nodes)} nodes")
        tiles.append(group_tile(g, nodes, label, query, relayout))
    title = _ann(v) or f"{len(tiles)} group{'s' * (len(tiles) != 1)}"
    more = f" (the first {len(tiles)} of {len(groups)})" if len(groups) > len(tiles) else ""
    emit_tiles(session, f"gallery:{title}", f"{title}{more}", tiles, columns=columns, images=images, side=side)
    text = f"{len(tiles)} tile{'s' * (len(tiles) != 1)} in the gallery: {title}{more}"
    return {"g": [text], "a": text}



def _colour(n):
    return colors.to_rgba_int(n.color, (100, 149, 237, 255))[0]


def _guess_field(g):
    """The clustering to show when none is named: the newest *_class field (louvainClusters, ...)."""
    names = [k for k, f in g.node_schema.items() if k.endswith("_class") or k in ("cluster", "community")]
    if not names:
        raise GuessError("clusterGallery(field): no cluster field yet (louvainClusters() makes louvain_class)")
    return g.node_schema[names[-1]]


def _ordered(g, groups, f, order):
    """The groups in the order asked for (see clusterGallery)."""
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
            raise GuessError(f'clusterGallery order= is "size", "value", a node field or a list of values, not {order!r}')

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
    def clusterGallery(field=None, relayout=False, count=60, order="size", columns=None, live=False, images=False,
                       side="right"):
        """Open a gallery with a small drawing of each group of a node field,
        each scaled to fit its tile. Hovering a tile highlights its nodes,
        clicking selects them; pointing at nodes in the graph lights up their
        tiles. Any groups can go in a gallery too: groupBy(dept) >> gallery.
        (clusterView is its old name.)

        Arguments:
            field     the node field whose groups to show (default: the
                      newest clustering, a *_class field)
            relayout  true lays each group out on its own (a spring layout of
                      just its nodes and the edges among them) instead of
                      keeping its place in the whole drawing
            count     the most tiles to show
            order     the order of the tiles: "size" (largest first),
                      "value" (by the field's value), a numeric node field
                      (highest group average first, e.g. order=pagerank), or
                      a list of values; a leading "-" reverses it ("-size":
                      smallest first)
            columns   tiles per row, e.g. 1 for wider tiles (default: as many
                      as the panel allows)
            live      true redraws it after every change to the graph (or
                      click Live on the panel)
            images    true draws each tile as a picture (PNG) instead of SVG,
                      much lighter with many or big clusters (count=500)
            side      "right" (a panel beside the graph) or "bottom" (one
                      long row of tiles under the graph)

        Example: clusterGallery(louvain_class)"""
        g = session.graph
        from .model import as_field
        f = _guess_field(g) if field is None else as_field(g, field)
        if f.kind != NODE:
            raise GuessError("clusterGallery(field) needs a node field, e.g. clusterGallery(louvain_class)")
        groups = _ordered(g, group_by([n for n in g._nodes_list() if n.visible], f), f, order)
        shown = groups[:int(count)]
        tiles = [group_tile(g, grp, getattr(grp[0], f.name), f"{f.name} == {getattr(grp[0], f.name)!r}", relayout)
                 for grp in shown]
        more = f" (the {len(shown)} largest of {len(groups)})" if len(groups) > len(shown) else ""
        emit_tiles(session, f.name, f"{f.name}: {len(groups)} groups{more}", tiles, columns=columns, live=live, images=images,
                   side=side)
        import sys
        if sys.platform != "emscripten":
            print(f"{len(groups)} groups of {f.name}{more}: the gallery shows in the GUESS app")

    session.register_command("clusterView", clusterGallery)      # the old name
