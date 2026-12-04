"""Collapse groups of nodes into meta-nodes and expand them again (Cytoscape
groups, yEd folding).

    collapse(dept == 'dept3')            one meta-node standing for those nodes
    collapseBy(louvain_class)         a meta-node per community
    matrixGroup(sel); nodeTrix()         the same, drawn as adjacency matrices (NodeTrix)
    expand(group1); expandAll()          bring the members back

A meta-node sits at its members' centre, is sized by how many it holds, takes
their most common colour, and has the field `members` (the count). Edges to the
outside are merged into one edge per neighbour (weight = sum of weights, width
grows with the count). Members and their edges are kept (as with remove) and
come back where they were, shifted if the meta-node was moved. Double-click a
meta-node to expand it. Collapsing and expanding are ordinary undo steps.
"""
import contextlib
import io
import math
from collections import Counter

from .model import INT, GSet, GuessError, Node, elements_of


CELL = 12   # a matrix cell's side, for groups of up to 60 (bigger ones fit in 720)


def install(session):
    g = session.graph
    groups = session.groups = {}   # meta node id -> {"members", "edges", "centre"}

    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def alive(x):
        return g._alive(x)

    def unique_name(base):
        name, k = base, 2
        while name in g._nodes:
            name, k = f"{base}_{k}", k + 1
        return name

    @cmd
    def collapse(seq, name=None):
        """collapse(seq) replaces those nodes with one meta-node (see module help);
        collapse(seq, "name") names it. Returns the meta-node."""
        return _collapse(seq, name, False)

    @cmd
    def matrixGroup(seq, name=None):
        """matrixGroup(seq) collapses those nodes into one node drawn as their
        adjacency matrix (NodeTrix, Henry, Fekete and McGuffin 2007): a row
        and a column per member, ordered so that dense blocks show, a filled
        cell for each edge between two members. Edges to the rest of the
        graph stay one per member, attached at that member's row (left or
        right side) or column (top or bottom), whichever faces the other end;
        between two matrices an edge runs from a row of one to a column of
        the other. expand(it) or a double-click brings the nodes back.
        nodeTrix() does this for every community. Returns the matrix node."""
        return _collapse(seq, name, True)

    @cmd
    def nodeTrix(field=None, smallest=3):
        """nodeTrix(field) draws each group of nodes sharing a value of field
        (with at least `smallest` members) as an adjacency matrix, keeping the
        node-link drawing between them (matrixGroup). Dense communities read
        better as matrices; the sparse links between them read better as
        lines. With no field it finds communities first (louvainClusters()).
        Nodes are then nudged apart (noverlapLayout) to leave room for the
        members' names. expandAll() goes back. Returns the matrix nodes."""
        from .model import Field, NODE, group_by
        if field is None:
            with contextlib.redirect_stdout(io.StringIO()):
                session.ns["louvainClusters"]()
            field = g.node_schema["louvain_class"]
        if not isinstance(field, Field) or field.kind != NODE:
            raise GuessError("nodeTrix needs a node field, e.g. nodeTrix(louvain_class)")
        made = GSet(annotation=f"matrices by {field.name}")
        for grp in group_by(field.elements(), field):
            live = [n for n in grp if alive(n)]
            if len(live) >= int(smallest):
                made.append(_collapse(live, f"{field.name}_{field.get(live[0])}", True))
        if made:
            longest = max(len(m._name) for x in made for m in groups[x._id]["members"])
            with contextlib.redirect_stdout(io.StringIO()):
                session.ns["noverlapLayout"](margin=6 * longest + 10)   # room for the names beside each matrix
        print(f"{len(made)} groups drawn as matrices; expandAll() goes back")
        return made

    @cmd
    def nodeTrixLinks(mode="each", width=None):
        """nodeTrixLinks(mode) chooses how links between NodeTrix matrices
        (and to other nodes) are drawn, the three options of Henry, Fekete
        and McGuffin (2007):
          "each"       every underlying link, from its member's row or column
                       (the default; shows who links the groups)
          "merged"     the same links drawn thick (width=, default 6), so links
                       leaving neighbouring rows blend into bands whose
                       thickness counts them
          "bundled"    every link, but those between the same two groups leave
                       their rows or columns square to the side, gather into
                       one band, and fan out again at the other end
          "aggregate"  one link per pair of groups, as wide as the number of
                       links it stands for, labelled with that number (shows
                       how groups interact, not who)
        width= sets the links' width in any mode. Layouts straighten bundled
        links again (removeBundles() too)."""
        m = str(mode).lower()
        if m not in ("each", "merged", "bundled", "aggregate"):
            raise GuessError('mode should be "each", "merged", "bundled" or "aggregate"')
        _drop_aggregates()
        links = [e for e in g._edges_list() if any(e._id in groups.get(x._id, {}).get("ports", ()) for x in (e._n1, e._n2))]
        if not links:
            raise GuessError("no NodeTrix links: make some matrices first (nodeTrix() or matrixGroup(...))")
        for e in links:
            e.visible = m != "aggregate"
            g.set_bends(e, None)
            if m == "merged" or width is not None:
                e.width = float(width if width is not None else 6)
        if m == "bundled":
            _bundle_links(links)
        if m == "aggregate":
            pairs = {}
            for e in links:
                key = (e._n1, e._n2) if e._n1._id < e._n2._id else (e._n2, e._n1)
                pairs[key] = pairs.get(key, 0) + 1
            g.addEdgeField("nodetrix_links", INT, 0)
            for (a, b), count in pairs.items():
                agg = g.addEdge(a, b, False)
                agg.nodetrix_links = count
                agg.width = float(width) if width is not None else min(1.5 + 2 * math.log1p(count), 14)
                if count > 1:
                    agg.label = str(count)
                    agg.labelvisible = True
            print(f"{len(pairs)} aggregated links stand for {len(links)} links")
        session.view.changed()

    def _bundle_links(links):
        """Route links between the same two ends (and sides) through one band:
        out of each port square to its side, to a shared point beyond the
        middle of those ports, across, and back in (a B-spline)."""
        from .glyphs import _bspline
        STUB = 14
        ends = {e: edge_ends(session, e) for e in links}

        def side(p):
            return (round(p[2]), round(p[3]))

        gather = {}
        for e, (pa, pb) in ends.items():
            for p, me, other, pq in ((pa, e._n1, e._n2, pb), (pb, e._n2, e._n1, pa)):
                if p[2] or p[3]:
                    gather.setdefault((me, side(p), other, side(pq)), []).append(p)

        def anchor(p, me, other, pq, out):
            ps = gather[(me, side(p), other, side(pq))]
            mx = sum(q[0] for q in ps) / len(ps)
            my = sum(q[1] for q in ps) / len(ps)
            return (mx + p[2] * 3 * out, my + p[3] * 3 * out)

        for e, (pa, pb) in ends.items():
            # close matrices get a shorter run out, so the bands don't overshoot each other
            out = min(STUB, math.hypot(pb[0] - pa[0], pb[1] - pa[1]) / 8)
            ctrl = [(pa[0], pa[1])]
            if pa[2] or pa[3]:
                ctrl += [(pa[0] + pa[2] * out, pa[1] + pa[3] * out), anchor(pa, e._n1, e._n2, pb, out)]
            if pb[2] or pb[3]:
                ctrl += [anchor(pb, e._n2, e._n1, pa, out), (pb[0] + pb[2] * out, pb[1] + pb[3] * out)]
            ctrl.append((pb[0], pb[1]))
            g.set_bends(e, _bspline(ctrl, 24)[1:-1])

    def _drop_aggregates():
        """Remove nodeTrixLinks("aggregate")'s links and show the underlying ones."""
        if "nodetrix_links" not in g.edge_schema:
            return
        agg = [e for e in g._edges_list() if (e._vals.get("nodetrix_links") or 0) > 0]
        if agg:
            g.remove(agg, keep=False)
            for e in g._edges_list():
                if any(e._id in groups.get(x._id, {}).get("ports", ()) for x in (e._n1, e._n2)):
                    e.visible = True

    def _collapse(seq, name, matrix):
        _drop_aggregates()                               # collapse the underlying links, not their summaries
        members = [x for x in elements_of(seq) if isinstance(x, Node) and alive(x)]
        members = list(dict.fromkeys(members))
        if not members:
            raise GuessError("matrixGroup needs some nodes" if matrix else "collapse needs some nodes")
        inside = set(members)
        cx = sum(_num(n.x) + _num(n.width) / 2 for n in members) / len(members)
        cy = sum(_num(n.y) + _num(n.height) / 2 for n in members) / len(members)
        colour = Counter(n.color for n in members).most_common(1)[0][0]
        base = name or f"group{len(groups) + 1}"
        mname = unique_name(str(base).replace(" ", "_"))
        if matrix:
            members = matrix_order(members)
            size = len(members) * (CELL if len(members) <= 60 else max(4.0, 720 / len(members)))
        else:
            size = 12 + 6 * math.sqrt(len(members))
        g.addNodeField("members", INT, 0)
        meta = g.addNode(mname, color=colour, style=1 if matrix else 3, members=len(members))
        # fields every member shares (e.g. louvain_class) carry over, so colorize(...) etc. reach the group
        from .ai import _VISUAL
        for fname in list(g.node_schema):
            if fname in _VISUAL or fname in ("name", "members"):
                continue
            f = g.node_schema[fname]
            vals = {repr(f.get(n)) for n in members}
            if len(vals) == 1 and f.get(members[0]) is not None:
                try:
                    f.set(meta, f.get(members[0]))
                except Exception:
                    pass                                 # a computed or read-only field
        meta.width = meta.height = size
        meta.x, meta.y = cx - size / 2, cy - size / 2
        meta.label = f"{base} ({len(members)})"
        meta.labelvisible = True
        if matrix:
            meta.labelpos = "below"          # member names run along the top
            return _matrix(meta, members, inside, cx, cy)
        # merge edges to the outside: one per (neighbour, direction)
        boundary = {}
        removed_edges, seen = [], set()
        for n in members:
            for e in list(n._inc.values()):
                if e._id in seen:
                    continue
                seen.add(e._id)
                removed_edges.append(e)
                a_in, b_in = e._n1 in inside, e._n2 in inside
                if a_in and b_in:
                    continue
                other = e._n2 if a_in else e._n1
                key = (other, e._directed and a_in, e._directed and not a_in)
                w = boundary.setdefault(key, [0.0, 0])
                w[0] += _num(e.weight, 1.0)
                w[1] += 1
        groups[meta._id] = {"members": members, "edges": removed_edges, "centre": (cx, cy)}
        g.remove(members)
        for (other, out_dir, in_dir), (weight, count) in boundary.items():
            if out_dir:
                e = g.addEdge(meta, other, True)
            elif in_dir:
                e = g.addEdge(other, meta, True)
            else:
                e = g.addEdge(meta, other, False)
            e.weight = weight
            e.width = min(1.5 + 1.5 * math.log1p(count), 10)
            if count > 1:
                e.label = str(count)
        return meta

    def _matrix(meta, members, inside, cx, cy):
        """Keep every edge to the outside, each remembering its member (its port)."""
        index = {n: i for i, n in enumerate(members)}
        ports, removed_edges, seen, outside = {}, [], set(), []
        for n in members:
            for e in list(n._inc.values()):
                if e._id not in seen:
                    seen.add(e._id)
                    removed_edges.append(e)
                    if not (e._n1 in inside and e._n2 in inside):
                        outside.append(e)
        groups[meta._id] = {"members": members, "edges": removed_edges, "centre": (cx, cy),
                            "matrix": True, "ports": ports}
        g.remove(members)
        for e in outside:
            a_in = e._n1 in inside
            other = e._n2 if a_in else e._n1
            new = g.addEdge(meta, other, e._directed) if a_in else g.addEdge(other, meta, e._directed)
            new.weight = _num(e.weight, 1.0)
            ports[new._id] = index[e._n1 if a_in else e._n2]
            theirs = groups.get(other._id, {}).get("ports")
            if theirs is not None and e._id in theirs:          # the other end is a matrix too
                theirs[new._id] = theirs[e._id]
        session.view.changed()
        return meta

    @cmd
    def collapseBy(field, smallest=2):
        """collapseBy(field) collapses each group of nodes sharing a value of field
        (with at least `smallest` members) into a meta-node named after the value."""
        from .model import Field, NODE, group_by
        if not isinstance(field, Field) or field.kind != NODE:
            raise GuessError("collapseBy needs a node field, e.g. collapseBy(dept)")
        made = GSet(annotation=f"groups by {field.name}")
        for grp in group_by(field.elements(), field):
            live = [n for n in grp if alive(n)]
            if len(live) >= int(smallest):
                made.append(collapse(live, f"{field.name}_{field.get(live[0])}"))
        return made

    @cmd
    def expand(node):
        """expand(node) brings back the nodes a meta-node stands for (also:
        double-click it). Returns them."""
        if isinstance(node, str):
            node = g._nodes.get(node)
        info = groups.get(getattr(node, "_id", None))
        if info is None or not isinstance(node, Node) or not alive(node):
            raise GuessError(f"{getattr(node, '_name', node)!r} is not a collapsed group")
        dx = _num(node.x) + _num(node.width) / 2 - info["centre"][0]
        dy = _num(node.y) + _num(node.height) / 2 - info["centre"][1]
        g.remove(node, keep=False)
        restored = g.add(info["members"])
        for n in info["members"]:
            if dx or dy:
                n.x, n.y = _num(n.x) + dx, _num(n.y) + dy
        reconnect()
        return GSet([x for x in restored if isinstance(x, Node)], f"members of {node._name}")

    def reconnect():
        """Restore stored edges whose endpoints are visible again; an endpoint
        still inside a collapsed group is represented by that group's node-node."""
        owner_of = {}
        for mid, info in groups.items():
            for n in info["members"]:
                owner_of[n._id] = mid

        def owner(n, depth=0):
            while not alive(n) and n._id in owner_of and depth < 50:
                n = g._node_ids.get(owner_of[n._id]) or _dead(owner_of[n._id])
                depth += 1
            return n if alive(n) else None

        def _dead(mid):
            # a node-node that was itself collapsed into another group
            for info in groups.values():
                for m in info["members"]:
                    if m._id == mid:
                        return m
            return None

        for info in groups.values():
            for e in info["edges"]:
                if alive(e):
                    continue
                a, b = owner(e._n1), owner(e._n2)
                if a is None or b is None:
                    continue
                if a is e._n1 and b is e._n2:      # both ends visible (self-loops too)
                    g.add([e])
                elif a is b:
                    continue
                elif is_matrix(a) or is_matrix(b):
                    m = g.addEdge(a, b, e._directed)
                    m.weight = _num(e.weight, 1.0)
                    for end, orig in ((a, e._n1), (b, e._n2)):
                        info = groups.get(end._id)
                        if is_matrix(end) and orig in info["members"]:
                            info["ports"][m._id] = info["members"].index(orig)
                elif not any(x.opposite(a) is b for x in a._inc.values()):
                    m = g.addEdge(a, b, False)
                    m.weight = _num(e.weight, 1.0)

    @cmd
    def expandAll():
        """Expand every collapsed group (repeatedly, for nested groups)."""
        while True:
            metas = [g._node_ids[i] for i in groups if i in g._node_ids and alive(g._node_ids[i])]
            if not metas:
                return
            for m in metas:
                expand(m)

    def is_matrix(node):
        return bool(groups.get(node._id, {}).get("matrix"))

    @cmd
    def isGroup(node):
        """True if node is a collapsed group (meta-node)."""
        return isinstance(node, Node) and node._id in groups and alive(node)


def matrix_order(members):
    """Members in reverse Cuthill-McKee order (breadth-first from the least
    connected, neighbours by degree, reversed): edges gather near the
    diagonal, so communities inside the group show as blocks."""
    inside = set(members)
    nb = {n: sorted({e.opposite(n) for e in n._inc.values()} & inside - {n}, key=lambda x: x._id) for n in members}
    deg = {n: len(v) for n, v in nb.items()}
    order, seen = [], set()
    for start in sorted(members, key=lambda n: (deg[n], n._id)):
        if start in seen:
            continue
        seen.add(start)
        queue = [start]
        while queue:
            n = queue.pop(0)
            order.append(n)
            for m in sorted(nb[n], key=lambda x: (deg[x], x._id)):
                if m not in seen:
                    seen.add(m)
                    queue.append(m)
    return order[::-1]


def port_point(node, k, size, ox, oy):
    """NodeTrix: where an edge meets a matrix node of `size` members: member
    k's row (left or right side) or column (top or bottom), on the side that
    faces (ox, oy), the other end's centre; with the side's outward normal.
    As matrixPort in the renderer."""
    x, y, w, h = _num(node.x), _num(node.y), _num(node.width), _num(node.height)
    dx, dy = ox - (x + w / 2), oy - (y + h / 2)
    if abs(dx) * h >= abs(dy) * w:                  # beyond a vertical side: the row
        return (x + w if dx > 0 else x, y + (k + 0.5) * h / size, 1 if dx > 0 else -1, 0)
    return (x + (k + 0.5) * w / size, y + h if dy > 0 else y, 0, 1 if dy > 0 else -1)


def edge_ends(session, e):
    """((x, y, nx, ny), (x, y, nx, ny)): where an edge is drawn from and to.
    Centres (normal 0, 0), or a matrix member's port (with the side's normal)."""
    def centre(n):
        return (_num(n.x) + _num(n.width) / 2, _num(n.y) + _num(n.height) / 2, 0, 0)
    ca, cb = centre(e._n1), centre(e._n2)
    a, b = ca, cb
    groups = getattr(session, "groups", {})
    ia, ib = groups.get(e._n1._id), groups.get(e._n2._id)
    if ia and ia.get("matrix") and e._id in ia["ports"]:
        a = port_point(e._n1, ia["ports"][e._id], len(ia["members"]), cb[0], cb[1])
    if ib and ib.get("matrix") and e._id in ib["ports"]:
        b = port_point(e._n2, ib["ports"][e._id], len(ib["members"]), ca[0], ca[1])
    return a, b


def matrix_record(info):
    """What the renderer draws: members' names in order and the filled cells (row, column, ...)."""
    index = {n: i for i, n in enumerate(info["members"])}
    cells = []
    for e in info["edges"]:
        i, j = index.get(e._n1), index.get(e._n2)
        if i is not None and j is not None:
            cells += [i, j] if e._directed or i == j else [i, j, j, i]
    return {"o": [n._name for n in info["members"]], "c": cells}


def _num(v, d=0.0):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return d
    return f if math.isfinite(f) else d
