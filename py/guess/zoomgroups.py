"""Semantic zoom: groups drawn as one node from far away, opening into their
members as you zoom in on them (docs/archive/SEMANTIC_ZOOM_PLAN.md).

    zoomGroups(louvain_class)                  each community one node until you zoom in on it
    zoomGroups(dept, show="pie", by=jobfun)    drawn as a group representation (showGroupsAs)
    zoomGroups([region, country])              nested: regions open into countries, countries into nodes
    zoomGroups(louvainLevels())                Louvain's own levels, nested
    zoomGroups(dept, show="hull")              each group the shape around its members; faint once open
    zoomGroups(dept, show="hull", shape="blob")  ... as a box, roundbox, ellipse or blob
    zoomGroups(dept, at=2)                     every group opens at zoom 2
    zoomGroups(dept, transition="fade")        members fade in where they are (hulls' default)
    zoomGroups(None)                           off
    louvainClusters() >> zoomGroups            as a pipe

Only the display changes: the graph, queries, undo and saved states always
see every node. The page decides what to draw as the view moves; this module
sends the groups (their members, size and look) and resends them when the
grouping fields or the nodes change.
"""
from collections import Counter

from . import igr
from .model import Field, GuessError, NODE, INT, natural_key

LEVEL = "louvain_level"


def watched(zg):
    """The node fields the groups depend on (they are resent when these change)."""
    return frozenset(zg["fields"]) if zg else frozenset()


def record(session, zg):
    """The overlay record for zoomGroups settings zg: each group's members, parent, size and look."""
    if not zg:
        return None
    from . import grouprep
    g = session.graph
    fields = [g.node_schema.get(f) for f in zg["fields"]]
    if any(f is None for f in fields):
        return None
    rep = session.group_reps.get(zg["show"]) if zg["show"] not in (None, "hull") else None
    nodes = [n for n in g._nodes_list() if n._vals.get("visible", True)]
    out, index = [], {}
    for level, f in enumerate(fields):
        buckets = {}
        for n in nodes:
            key = tuple(fields[j].get(n) for j in range(level + 1))
            if None not in key:
                buckets.setdefault(key, []).append(n)
        for key in sorted(buckets, key=lambda k: [natural_key(v) for v in k]):
            members = buckets[key]
            parent = index.get(key[:-1]) if level else None
            if len(members) < zg["smallest"] or (level and parent is None):
                continue
            from .groups import group_name
            rec = {"name": group_name(f, key[-1]), "n": [n._id for n in members],
                   "c": _color(members), "w": (rep.size if rep and rep.size else grouprep.default_size)(len(members))}
            if parent is not None:
                rec["p"] = parent
            if rep is not None:
                rec["s"] = rep.shape if rep.shape is not None else 3
                gl = _marks(session, rep, members, zg["options"])
                if gl:
                    rec["gl"] = gl
            index[key] = len(out)
            out.append(rec)
    return {"groups": out, **({"at": zg["at"]} if zg["at"] else {}), **({"hull": True} if zg["show"] == "hull" else {}),
            **({"hullShape": zg["options"]["shape"]} if zg["show"] == "hull" and zg["options"].get("shape", "hull") != "hull" else {}),
            **({"fade": True} if zg.get("transition", "fade" if zg["show"] == "hull" else "spread") == "fade" else {})}


def _color(members):
    from . import colors
    return colors.to_rgba_int(Counter(n.color for n in members).most_common(1)[0][0], (100, 149, 237, 255))[0]


def _marks(session, rep, members, opts):
    from .grouprep import Group
    edges = list({id(e): e for n in members for e in n._inc.values()}.values())
    try:
        marks = list(rep.draw(Group(session, None, {"members": members, "edges": edges}), **opts))
    except Exception:   # noqa: BLE001 - checked when chosen; drawing must never fail
        return None
    out = {"m": marks}
    if not rep.fill:
        out["f"] = 0
    if rep.shape is not None:
        out["s"] = rep.shape
    return out


def install(session):
    view = session.view
    g = lambda: session.graph            # noqa: E731 - the graph can be replaced

    def zoomGroups(fields, show=None, at=None, smallest=2, transition=None, **options):
        """Draws each group of nodes with the same value as one node from far away;
        zooming in on a group opens it into its members (it opens once its node is
        big enough on screen, so groups near where you zoom open first). Clicking
        a group zooms in on it; Shift+click selects its members. Only the display
        changes: queries, undo and saved states still see every node.
        zoomGroups(None) turns it off.

        Arguments:
            fields      a node field, or a list of fields from coarse to fine to
                        nest them, e.g. [region, country] or louvainLevels(); None
                        turns zoom groups off
            show        how a group is drawn: None or "node", a plain node; "hull",
                        a closed group as the shape around its members, with its
                        name, and an open one as a faint shape behind them
                        (shape="box", "roundbox", "ellipse" or "blob" instead of the
                        convex hull); or any representation of showGroupsAs, e.g.
                        show="pie", by=dept, drawn as a node
            at          zoom at which every group opens (1 is the whole graph in
                        view) (default: each opens when its node is big enough on
                        screen)
            smallest    fewest members a group needs
            transition  "spread" moves the members out of a group as it opens (and
                        back as it closes); "fade" fades them in where they are, as
                        the group fades out (default: hulls fade, other groups
                        spread)

        Example: zoomGroups([region, country])"""
        if fields is None:
            if view.zoom_groups is not None:
                view.zoom_groups = None
                view.changed()
            return None
        flist = list(fields) if isinstance(fields, (list, tuple)) else [fields]
        names = []
        for f in flist:
            if not isinstance(f, Field) or f.kind != NODE:
                raise GuessError("zoomGroups needs node fields, e.g. zoomGroups(dept) or zoomGroups([region, country])")
            names.append(f.name)
        if not names:
            raise GuessError("zoomGroups needs a node field, e.g. zoomGroups(dept)")
        rep, opts = None, {}
        if show == "hull":
            from .grouprep import _hull_shape
            opts = {"shape": _hull_shape(options.pop("shape", "hull"))}
            if options:
                raise GuessError(f"show=\"hull\" takes only shape=, not {', '.join(sorted(options))}")
        elif show not in (None, "node"):
            from .grouprep import Group, _jsonable
            rep = session.group_reps.get(str(show))
            if rep is None:
                raise GuessError(f"no group representation {show!r}; there are: node, {', '.join(sorted(session.group_reps))}")
            groups = [Group(session, None, {"members": list(grp), "edges": []})
                      for grp in _groups_of(g(), flist[-1])]
            try:
                opts = _jsonable(rep.prepare(groups, **options) if rep.prepare else dict(options))
                for grp in groups[:1]:
                    list(rep.draw(grp, **opts))           # bad options fail here, not while drawing
            except GuessError:
                raise
            except TypeError as e:
                raise GuessError(f"zoomGroups(show={show!r}): {e}") from None
        elif options:
            raise GuessError(f"options {sorted(options)} need show=..., e.g. show=\"pie\", by=dept")
        if transition not in (None, "spread", "fade"):
            raise GuessError('transition is "spread" (members move out of the group) or "fade" (they fade in where they are)')
        if at is not None and not float(at) > 0:
            raise GuessError("at= is a zoom above 0 (1 is the whole graph in view)")
        view.zoom_groups = {"fields": names, "show": "hull" if show == "hull" else rep.name if rep else None, "options": opts,
                            "at": float(at) if at is not None else None, "smallest": max(1, int(smallest)),
                            "transition": transition or ("fade" if show == "hull" else "spread")}
        view.changed()
        rec = record(session, view.zoom_groups) or {"groups": []}
        top = sum(1 for x in rec["groups"] if "p" not in x)
        print(f"{top} group{'s' * (top != 1)} drawn as one node until you zoom in"
              + (f" ({len(rec['groups'])} in all, nested)" if len(rec["groups"]) > top else ""))
        return None

    zoomGroups.pipe_target = True
    session.choices["zoomGroups.transition"] = lambda: ["spread", "fade"]
    session.choices["zoomGroups.show"] = lambda: ["node", "hull", *sorted(session.group_reps)]
    session.register_command("zoomGroups", zoomGroups)

    def louvainLevels(resolution=1.0, seed=0, weight=None):
        """Runs Louvain and keeps every level it passes through: louvain_level1 is
        the coarsest communities, then finer ones, each inside one of the level
        above. It returns the fields from coarse to fine, so
        zoomGroups(louvainLevels()) opens communities into smaller ones as you
        zoom in.

        Arguments:
            resolution  Louvain's resolution: higher gives more, smaller
                        communities
            seed        random seed
            weight      an edge field of tie strengths (default: unweighted,
                        every edge 1)"""
        from .analysis import _weighted_nx
        gr = g()
        if not gr._nodes:
            raise GuessError("louvainLevels needs some nodes")
        wname = igr.weight_name(gr, weight, "louvainLevels")
        fast = igr.louvain_graph(gr, float(resolution), seed, levels=True, weight=wname)
        if fast:
            levels = fast[0]
        else:
            G = _weighted_nx(gr, False, wname)
            levels = igr.louvain(G, weight=wname and "weight", resolution=float(resolution), seed=seed, levels=True)
        levels.reverse()                                  # coarsest first
        # each level's communities numbered by size, largest 0
        out = []
        for k, parts in enumerate(levels, 1):
            f = gr.addNodeField(f"{LEVEL}{k}", INT, -1)
            f.categorical = True
            for i, c in enumerate(sorted(parts, key=len, reverse=True)):
                for n in c:
                    f.set(n, i)
            out.append(f)
        print(f"{len(out)} level{'s' * (len(out) != 1)} ({igr.weight_note(wname)}): " + ", ".join(f"{len(p)} communities" for p in levels))
        return out

    session.register_command("louvainLevels", louvainLevels)


def _groups_of(graph, field):
    groups = {}
    for n in graph._nodes_list():
        v = field.get(n)
        if v is not None:
            groups.setdefault(v, []).append(n)
    return list(groups.values())
