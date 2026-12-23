"""Collapse groups of nodes into meta-nodes and expand them again (Cytoscape
groups, yEd folding).

    collapse(dept == 'dept3')            one meta-node standing for those nodes
    collapseBy(louvain_class)            a meta-node per community (collapseBy() finds them)
    collapseBy(louvain_class, show="pie", by=dept)   each drawn as a pie of its members (grouprep)
    matrixGroup(sel); nodeTrix()         the same, drawn as adjacency matrices (NodeTrix)
    groupLinks("each")                   how links between groups are drawn
    expand(group1); expandAll()          bring the members back

A meta-node sits at its members' center, is sized by how many it holds, takes
their most common color, and has the field `members` (the count). Edges to the
outside are merged into one edge per neighbor (weight = sum of weights, width
grows with the count). Members and their edges are kept (as with remove) and
come back where they were, shifted if the meta-node was moved. Double-click a
meta-node to expand it. Collapsing and expanding are ordinary undo steps.
"""
import contextlib
import io
import math
from collections import Counter

from .model import INT, Edge, Field, GSet, GuessError, Node, elements_of


CELL = 12   # a matrix cell's side, for groups of up to 60 (bigger ones fit in 720)


def install(session):
    g = session.graph
    groups = session.groups = {}   # meta node id -> {"members", "edges", "center"}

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

    def collapse(seq, name=None, show=None, **options):
        """Replaces some nodes with one meta-node (see module help) and returns it.
        Also a pipe: (dept == 'dept4') >> collapse is collapse(dept == 'dept4'),
        and a field, dept >> collapse(show="pie", by=degree), is collapseBy(dept,
        ...).

        Arguments:
            seq   the nodes to collapse (a field instead collapses each of its
                  values, as collapseBy)
            name  the meta-node's name (default: group1, group2, ...)
            show  how to draw it: None or "node", a plain node; "nodetrix", an
                  adjacency matrix (as matrixGroup); or any of
                  groupRepresentations(), e.g. "pie" with by=dept (a pie of the
                  members' depts), "thumbnail" (a small drawing of them), "hull".
                  Extra keywords such as by= go to that representation"""
        if isinstance(seq, Field):
            if name is not None:
                raise GuessError("a field collapses into one group per value, named after it: "
                                 "collapse(dept) takes show= and smallest=, not a name")
            return collapseBy(seq, show=show, **options)
        if isinstance(seq, Edge) or (isinstance(seq, (GSet, list, tuple)) and seq and all(isinstance(x, Edge) for x in seq)):
            raise GuessError("collapse takes nodes; to gather edges that run alike, use bundleEdges()")
        meta = _collapse(seq, name, show == "nodetrix", fade=show == "hull")
        _after([meta], show, options)
        return meta

    collapse.pipe_target = True            # x >> collapse (outformats._pipe_call)
    cmd(collapse)

    @cmd
    def matrixGroup(seq, name=None):
        """Collapses some nodes into one node drawn as their adjacency matrix
        (NodeTrix, Henry, Fekete and McGuffin 2007): a row and a column per member,
        ordered so that dense blocks show, a filled cell for each edge between two
        members. Edges to the rest of the graph stay one per member, attached at
        that member's row (left or right side) or column (top or bottom),
        whichever faces the other end; between two matrices an edge runs from a
        row of one to a column of the other. expand(it) or a double-click brings
        the nodes back. nodeTrix() does this for every community. Returns the
        matrix node.

        Arguments:
            seq   the nodes to collapse
            name  the matrix node's name (default: group1, group2, ...)"""
        return _collapse(seq, name, True)

    @cmd
    def nodeTrix(field=None, smallest=3):
        """Draws each group of nodes sharing a value of a field as an adjacency
        matrix, keeping the node-link drawing between them (matrixGroup). Dense
        communities read better as matrices; the sparse links between them read
        better as lines. Nodes are then nudged apart (noverlapLayout) to leave room
        for the members' names. expandAll() goes back. Returns the matrix nodes.
        The same as collapseBy(field, show="nodetrix").

        Arguments:
            field     node field whose values define the groups (default: finds
                      communities first with louvainClusters())
            smallest  fewest members a group needs to become a matrix"""
        return _collapse_by(field, smallest, "nodetrix", {}, "nodeTrix")

    def _collapse_by(field, smallest, show, options, who):
        from .model import Field, NODE, group_by
        if field is None:
            with contextlib.redirect_stdout(io.StringIO()):
                session.ns["louvainClusters"]()
            field = g.node_schema["louvain_class"]
        if not isinstance(field, Field) or field.kind != NODE:
            raise GuessError(f"{who} needs a node field, e.g. {who}(louvain_class)")
        matrix = show == "nodetrix"
        made = GSet(annotation=f"{'matrices' if matrix else 'groups'} by {field.name}")
        for grp in group_by(field.elements(), field):
            live = [n for n in grp if alive(n)]
            if len(live) >= int(smallest):
                made.append(_collapse(live, group_name(field, field.get(live[0])), matrix, fade=show == "hull"))
        _after(made, show, options, tidy=True)
        print(f"{len(made)} groups{' drawn as matrices' if matrix else ''}; expandAll() goes back")
        return made

    def _after(made, show, options, tidy=False):
        """After collapsing: the chosen representation, the links as groupLinks() says,
        and (tidy) room around the new nodes, for a matrix's member names too.
        A representation that can't be drawn (a missing option) undoes the collapse."""
        if not made:
            return
        try:
            if show not in (None, "nodetrix", "node"):
                with contextlib.redirect_stdout(io.StringIO()):
                    session.ns["showGroupsAs"](show, groups=list(made), **options)
            elif options:
                raise GuessError(f"options {sorted(options)} need show=..., e.g. show=\"pie\", by=dept")
        except Exception:
            for m in made:
                expand(m)
            raise
        if session.group_links is not None:
            _links(session.group_links, session.group_links_width)
        if not tidy:
            return
        names = [m._name for x in made for m in groups.get(x._id, {}).get("members", ()) if is_matrix(x)]
        with contextlib.redirect_stdout(io.StringIO()):
            session.ns["noverlapLayout"](margin=6 * max(map(len, names)) + 10 if names else 8)

    @cmd
    def groupLinks(mode=None, width=None):
        """Chooses how links to and between collapsed groups (meta-nodes and NodeTrix
        matrices) are drawn, now and for groups made later. The modes:
          "each"       every underlying link (a matrix's from its member's row
                       or column)
          "merged"     the same, drawn thick (width 6 unless given), so links
                       leaving neighboring rows blend into bands
          "bundled"    every link; between two matrices those leaving the same
                       sides gather into one band (Henry, Fekete and McGuffin
                       2007); for meta-nodes, as "each"
          "aggregate"  one link per pair, as wide as the number of links it
                       stands for, labeled with that number

        Arguments:
            mode   "each", "merged", "bundled" or "aggregate"; None goes back to
                   the defaults (one link per neighbor for a meta-node, every link
                   for a matrix)
            width  the links' width, in any mode (default: the mode's own)"""
        m = None if mode is None else str(mode).lower()
        if m not in (None, "each", "merged", "bundled", "aggregate"):
            raise GuessError('mode should be "each", "merged", "bundled" or "aggregate" (or nothing, for the defaults)')
        if not any(alive_meta(i) for i in groups):
            raise GuessError("no collapsed groups: make some first (collapse, collapseBy, nodeTrix)")
        session.group_links, session.group_links_width = m, width
        _links(m, width)
        session.view.changed()

    session.group_links, session.group_links_width = None, None

    def alive_meta(i):
        n = g._node_ids.get(i)
        return n is not None and alive(n)

    def _links(mode, width):
        if any(alive_meta(i) and is_matrix(g._node_ids[i]) for i in groups):
            _matrix_links(mode or "each", width)
        _plain_links(mode or "aggregate", width)

    @cmd
    def nodeTrixLinks(mode="each", width=None):
        """The same as groupLinks(mode): how links between NodeTrix matrices (and to
        other nodes) are drawn, with the options of Henry, Fekete and McGuffin
        2007.

        Arguments:
            mode   "each", "merged", "bundled" or "aggregate" (see groupLinks)
            width  the links' width (default: the mode's own)"""
        if not any(alive_meta(i) and is_matrix(g._node_ids[i]) for i in groups):
            raise GuessError("no NodeTrix links: make some matrices first (nodeTrix() or matrixGroup(...))")
        groupLinks(mode, width)

    def _plain_links(mode, width):
        """Rebuild the links of plain meta-nodes: one per neighbor ("aggregate")
        or one per underlying link (the other modes). Every link touching a
        meta-node was made by collapsing, so they're all rebuilt from the
        members' stored edges."""
        metas = [g._node_ids[i] for i in groups if alive_meta(i) and not is_matrix(g._node_ids[i])]
        if not metas:
            return
        plain = set(metas)
        g.remove([e for m in metas for e in list(m._inc.values())], keep=False)
        owner = owner_fn()
        boundary, seen = {}, set()
        for m in metas:
            for e in groups[m._id]["edges"]:
                if e._id in seen or alive(e):
                    continue
                seen.add(e._id)
                a, b = owner(e._n1), owner(e._n2)
                if a is None or b is None or a is b or (a not in plain and b not in plain):
                    continue
                if mode == "aggregate" and not (is_matrix(a) or is_matrix(b)):
                    if not e._directed and b._id < a._id:
                        a, b = b, a
                    w = boundary.setdefault((a, b, e._directed), [0.0, 0])
                    w[0] += _num(e.weight, 1.0)
                    w[1] += 1
                    continue
                new = g.addEdge(a, b, e._directed)
                new.weight = _num(e.weight, 1.0)
                if mode == "merged" or width is not None:
                    new.width = float(width if width is not None else 6)
                for end, orig in ((a, e._n1), (b, e._n2)):   # a matrix end: the member's row or column
                    if is_matrix(end) and orig in groups[end._id]["members"]:
                        groups[end._id]["ports"][new._id] = groups[end._id]["members"].index(orig)
        for (a, b, directed), (weight, count) in boundary.items():
            e = g.addEdge(a, b, directed)
            e.weight = weight
            e.width = float(width) if width is not None else min(1.5 + 1.5 * math.log1p(count), 10)
            if count > 1:
                e.label = str(count)

    def _matrix_links(m, width):
        _drop_aggregates()
        links = [e for e in g._edges_list() if any(e._id in groups.get(x._id, {}).get("ports", ()) for x in (e._n1, e._n2))]
        if not links:
            return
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

    def _collapse(seq, name, matrix, fade=False):
        _drop_aggregates()                               # collapse the underlying links, not their summaries
        members = [x for x in elements_of(seq) if isinstance(x, Node) and alive(x)]
        members = list(dict.fromkeys(members))
        if not members:
            raise GuessError("matrixGroup needs some nodes" if matrix else "collapse needs some nodes")
        inside = set(members)
        cx = sum(_num(n.x) + _num(n.width) / 2 for n in members) / len(members)
        cy = sum(_num(n.y) + _num(n.height) / 2 for n in members) / len(members)
        colour = Counter(n.color for n in members).most_common(1)[0][0]
        base = name or f"group{sum(1 for i in groups if alive_meta(i)) + 1}"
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
        # the page draws the members gathering into the group (before they leave the graph)
        session.emit({"type": "groupMotion", "group": meta._id, "members": [n._id for n in members],
                      "c": [cx, cy], "opening": False, **({"fade": True} if fade else {})})
        if matrix:
            meta.labelpos = "below"          # member names run along the top
            return _matrix(meta, members, inside, cx, cy)
        # merge edges to the outside: one per (neighbor, direction)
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
    def collapseBy(field=None, smallest=3, show=None, **options):
        """Collapses each group of nodes sharing a value of a field into a meta-node
        named after the value, then nudges nodes apart. expandAll() goes back.

        Arguments:
            field     node field whose values define the groups (default: finds
                      communities first with louvainClusters())
            smallest  fewest members a group needs to be collapsed
            show      how to draw the groups, as in collapse; extra keywords such
                      as by= go to that representation

        Example: collapseBy(louvain_class, show="pie", by=dept) shows what each community is made of"""
        return _collapse_by(field, smallest, show, options, "collapseBy")

    @cmd
    def expand(node):
        """Brings back the nodes a meta-node stands for (also: double-click it).
        Returns them.

        Arguments:
            node  the meta-node, or a list of them to expand each
                  (louvainClusters() >> collapse >> expand)"""
        if isinstance(node, (list, tuple, set, frozenset, GSet)):
            out = []
            for m in list(node):
                out.extend(expand(m))
            return out
        if isinstance(node, str):
            node = g._nodes.get(node)
        info = groups.get(getattr(node, "_id", None))
        if info is None or not isinstance(node, Node) or not alive(node):
            raise GuessError(f"{getattr(node, '_name', node)!r} is not a collapsed group")
        from .grouprep import anchor, spec_of
        ax, ay = anchor(session, node, info)                # where its centre was when collapsed
        dx = _num(node.x) + _num(node.width) / 2 - ax
        dy = _num(node.y) + _num(node.height) / 2 - ay
        # the page draws the members spreading out of the group (and keeps it, fading, meanwhile)
        session.emit({"type": "groupMotion", "group": node._id, "members": [n._id for n in info["members"]],
                      "c": [ax + dx, ay + dy], "opening": True,
                      **({"fade": True} if (spec_of(node) or {}).get("kind") == "hull" else {})})
        g.remove(node, keep=False)
        restored = g.add(info["members"])
        for n in info["members"]:
            if dx or dy:
                n.x, n.y = _num(n.x) + dx, _num(n.y) + dy
        reconnect()
        if session.group_links is not None:
            _links(session.group_links, session.group_links_width)
        if hasattr(session, "drop_group_legend"):
            session.drop_group_legend()
        return GSet([x for x in restored if isinstance(x, Node)], f"members of {node._name}")

    def owner_fn():
        """node -> the node that stands for it now: itself, or the (outermost) group holding it."""
        owner_of = {}
        for mid, info in groups.items():
            for n in info["members"]:
                owner_of[n._id] = mid

        def owner(n, depth=0):
            while n is not None and not alive(n) and n._id in owner_of and depth < 50:
                # its group's node: shown, collapsed into a further group, or gone (expanded)
                n = g._node_ids.get(owner_of[n._id]) or _dead(owner_of[n._id])
                depth += 1
            return n if n is not None and alive(n) else None

        def _dead(mid):
            # a node-node that was itself collapsed into another group
            for info in groups.values():
                for m in info["members"]:
                    if m._id == mid:
                        return m
            return None
        return owner

    def reconnect():
        """Restore stored edges whose endpoints are visible again; an endpoint
        still inside a collapsed group is represented by that group's node-node."""
        owner = owner_fn()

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
    def ungroup(node):
        """Expands a group and every group nested inside it, back to the nodes it was
        made of (expand opens one level). Returns them.

        Arguments:
            node  the group (meta-node) to take apart"""
        if isinstance(node, (list, tuple, set, frozenset, GSet)):
            out = []
            for m in list(node):
                out.extend(ungroup(m))
            return GSet(out, "ungrouped nodes")
        name = getattr(node, "_name", node)
        out, todo = [], list(expand(node))
        while todo:
            x = todo.pop()
            if isGroup(x):
                todo.extend(expand(x))
            else:
                out.append(x)
        return GSet(out, f"members of {name}")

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
        """True if node is a collapsed group (meta-node).

        Arguments:
            node  the node to check"""
        return isinstance(node, Node) and node._id in groups and alive(node)


def group_name(field, value):
    """A group's name: the value when it already says which field (dept3), else field_value (louvain_class_3)."""
    s = str(value)
    return s if s.lower().startswith(field.name.lower()) and len(s) > len(field.name) else f"{field.name}_{s}"


def matrix_order(members):
    """Members in reverse Cuthill-McKee order (breadth-first from the least
    connected, neighbors by degree, reversed): edges gather near the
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
    faces (ox, oy), the other end's center; with the side's outward normal.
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
