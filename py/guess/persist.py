"""Session files (.guess, JSON): the graph with all fields, removed elements,
saved states, ranges, hulls, legends and display settings — plus, for apps, a
startup script.

    saveSession("work.guess")          download a session file
    makeFromSession("work.guess")      load one (also: Open… / drag and drop)
    exportApp("app.guess", "ui.py")    a session that runs ui.py when opened with ?app=1

User variables are not saved (use log()/stopLog() to keep a script).
"""
import json
import os

from .colors import normalize
from .model import EDGE, NODE, Edge, GuessError, Node, note
from .states import Snapshot

VERSION = 2   # 2: background None means "follow the light/dark theme"


def _jsonable(v):
    if isinstance(v, (str, int, float, bool)) or v is None:
        return v
    return str(v)


def _vals(d):
    return {k: _jsonable(v) for k, v in d.items()}


def serialize(session, script=None, app=False, subset=None, workspaces=True, edge_subset=None):
    """The session as JSON-able data. subset: node ids to keep (a subgraph:
    those nodes, the edges among them, the view settings; no history);
    edge_subset: if given, only these edge ids (among those nodes) are kept."""
    g = session.graph
    # every element we know about: current, deleted, and referenced by states
    nodes, edges = [], []
    nidx, eidx = {}, {}

    def note_node(n):
        if id(n) not in nidx:
            nidx[id(n)] = len(nodes)
            nodes.append(n)

    def note_edge(e):
        if id(e) not in eidx:
            note_node(e._n1)
            note_node(e._n2)
            eidx[id(e)] = len(edges)
            edges.append(e)

    if subset is not None:
        for n in g._nodes_list():
            if n._id in subset:
                note_node(n)
        for e in g._edges_list():
            if e._n1._id in subset and e._n2._id in subset and (edge_subset is None or e._id in edge_subset):
                note_edge(e)
        return _data(session, g, nodes, edges, nidx, eidx, subset=True)
    for n in g._nodes_list():
        note_node(n)
    for e in g._edges_list():
        note_edge(e)
    for x in g._deleted.values():
        (note_node if isinstance(x, Node) else note_edge)(x)
    for snap in g.states.values():
        for n in snap.nodes:
            note_node(n)
        for e in snap.edges:
            note_edge(e)
    groups = getattr(session, "groups", {})
    for mid, info in groups.items():
        meta = g._node_ids.get(mid)
        if meta is not None:
            note_node(meta)
        for n in info["members"]:
            note_node(n)
        for e in info["edges"]:
            note_edge(e)

    data = _data(session, g, nodes, edges, nidx, eidx)
    ws = getattr(session, "workspaces", None)
    if workspaces and ws and ws["stored"]:
        data["workspaces"] = {"current": ws["current"], "stored": ws["stored"],
                              "order": list(getattr(session, "_graph_order", []))}
    if script is not None:
        data["script"] = script
    if app:
        data["app"] = True
    return data


def _drawings_out(view, nidx, eidx):
    """Drawings, with a node or edge anchor as its index and a shape anchor as the shape's place in the list."""
    live, hulls = view.session.graph._node_ids, list(view.hulls)
    edges = view.session.graph._edges
    out = []
    for d in view.drawings:
        on = d.get("on")
        if on and on[0] == "n":
            n = live.get(on[1])
            if n is None or id(n) not in nidx:
                continue
            d = {**d, "on": ["n", nidx[id(n)]]}
        elif on and on[0] == "e":
            e = edges.get(on[1])
            if e is None or id(e) not in eidx:
                continue
            d = {**d, "on": ["e", eidx[id(e)]]}
        elif on and on[0] == "h":
            if on[1] not in hulls:
                continue
            d = {**d, "on": ["h", hulls.index(on[1])]}
        out.append(d)
    return out


def _data(session, g, nodes, edges, nidx, eidx, subset=False):
    groups = {} if subset else getattr(session, "groups", {})

    def fields(schema):
        return [{"name": f.name, "type": f.type, "default": _jsonable(f.default), **({"derived": True} if f.derived else {}),
                 **({"categorical": True} if getattr(f, "categorical", False) else {}),
                 **({"order": f.order if isinstance(f.order, str) else list(f.order)} if f.order else {}),
                 **({"ranked": f.ranked} if f.order else {})}
                for f in schema.values() if not f.builtin and f.compute is None]

    view = session.view
    data = {
        "format": "guess-session",
        "version": VERSION,
        "source": g.source,
        "nodeFields": fields(g.node_schema),
        "edgeFields": fields(g.edge_schema),
        "nodes": [{"name": n._name, "alive": g._nodes.get(n._name) is n, "vals": _vals(n._vals)} for n in nodes],
        "edges": [{"s": nidx[id(e._n1)], "t": nidx[id(e._n2)], "d": e._directed,
                   "alive": e._id in g._edges and g._edges[e._id] is e, "vals": _vals(e._vals)} for e in edges],
        "deleted": [["n", nidx[id(x)]] if isinstance(x, Node) else ["e", eidx[id(x)]] for x in (() if subset else g._deleted.values())],
        "states": [{"key": k, "nodes": [[nidx[id(n)], _vals(v)] for n, v in snap.nodes.items()],
                    "edges": [[eidx[id(e)], _vals(v)] for e, v in snap.edges.items()]}
                   for k, snap in (() if subset else g.states.items())],
        "ranges": [["n", nidx[id(x)], iv] if isinstance(x, Node) else ["e", eidx[id(x)], iv]
                   for x, iv in g.ranges.items() if id(x) in nidx or id(x) in eidx],
        "timed": [["n", nidx[id(x)], f, [[a, b, _jsonable(v)] for a, b, v in sp]] if isinstance(x, Node)
                  else ["e", eidx[id(x)], f, [[a, b, _jsonable(v)] for a, b, v in sp]]
                  for x, fs in getattr(g, "timed", {}).items() if id(x) in nidx or id(x) in eidx for f, sp in fs.items()],
        "bends": [[eidx[id(e)], pts] for e, pts in g.bends.items() if id(e) in eidx],
        "messages": [{"nodes": [nidx[id(n)] for n in m._nodes], "edges": [eidx[id(e)] for e in m._edges],
                      **{k: v for k, v in m._look.items() if v is not None}}
                     for m in (() if subset else view.messages.values())
                     if all(id(n) in nidx for n in m._nodes) and all(id(e) in eidx for e in m._edges)],
        "hulls": [{"nodes": [nidx[id(n)] for n in h._nodes if id(n) in nidx], "color": h._color, **h.changed_look(), **({"query": h._query} if h._query else {}),
                   **({"auto": True} if h._auto else {})}
                  for h in (() if subset else view.hulls.values())],
        "legends": [lg.record() for lg in view.legends.values()],
        "groups": [[nidx[id(g._node_ids[mid])], [nidx[id(n)] for n in info["members"]],
                    [eidx[id(e)] for e in info["edges"]], list(info["centre"]),
                    *([[[eidx[id(g._edges[i])], p] for i, p in info["ports"].items() if i in g._edges]]
                      if info.get("matrix") else [])]
                   for mid, info in groups.items() if mid in g._node_ids],
        "view": {"background": view.background, "image": view.image, "arrow": view.arrow,
                 "curvature": view.curvature, "lombardi": view.lombardi, "edgeColor": view.edge_color, "labels": view.labels,
                 "directedStyle": view.directed,
                 "styles": view.styles, "pie": view.pie, "borderWidth": view.border_width,
                 "slides": getattr(view, "slides", []), "guides": view.guides, "guidesNote": view.guides_note,
                 "map": view.map, "raiseChanged": view.raise_changed, "drawings": _drawings_out(view, nidx, eidx),
                 "hullGroups": [] if subset else view.hull_groups,
                 "hoverFields": view.hover_fields, "multi": view.multi, "zoomGroups": view.zoom_groups, "selStyle": view.sel_style, "hoverStyle": view.hover_style,
                 "meta": view.meta},
    }
    if getattr(session, "color_mode", "default") != "default":
        data["colorNames"] = session.color_mode       # a reader-stored "grey66" still parses on reopening
    if subset:
        data["ranges"] = []
        data["timed"] = []
        for n_rec in data["nodes"]:
            n_rec["alive"] = True
    return data


def load(session, data):
    if data.get("format") != "guess-session":
        raise GuessError("not a GUESS session file")
    if data.get("version", 0) > VERSION:
        raise GuessError("session file is from a newer version of GUESS")
    if data.get("colorNames") == "r" and getattr(session, "color_mode", "default") != "r":
        session.set_color_names("r")
    g = session.graph
    g.clear()
    g._dropped_lazy.clear()   # a saved graph brings its own fields
    g.states.clear()
    g.source = data.get("source")
    g._from_session = True              # keep the saved source, not "makeFromSession(...)"
    g.ranges.clear()
    view = session.view
    view.hulls.clear()
    view.messages.clear()
    view.legends.clear()
    for spec in data.get("nodeFields", []):
        f = g.addNodeField(spec["name"], spec["type"], spec["default"])
        f.derived, f.categorical = bool(spec.get("derived")), bool(spec.get("categorical"))
        f._order, f.ranked = spec.get("order"), bool(spec.get("ranked", isinstance(spec.get("order"), list)))   # older files: only bins had an order
    for spec in data.get("edgeFields", []):
        f = g.addEdgeField(spec["name"], spec["type"], spec["default"])
        f.derived, f.categorical = bool(spec.get("derived")), bool(spec.get("categorical"))
        f._order, f.ranked = spec.get("order"), bool(spec.get("ranked", isinstance(spec.get("order"), list)))   # older files: only bins had an order
    nodes, renamed = [], []
    alive_names = {rec["name"] for rec in data["nodes"] if rec.get("alive", True)}
    for i, rec in enumerate(data["nodes"]):
        # a deleted node a state still holds can share its name with a live one (the graph was
        # reloaded after saveState): load it under a stand-in name so addNode doesn't merge them
        clash = not rec.get("alive", True) and (rec["name"] in alive_names or rec["name"] in g._nodes)
        n = g.addNode(f"{rec['name']}\x00{i}" if clash else rec["name"])
        n._vals.update(rec["vals"])
        nodes.append(n)
        if clash:
            renamed.append((n, rec["name"]))
    edges = []
    for rec in data["edges"]:
        e = g.addEdge(nodes[rec["s"]], nodes[rec["t"]], rec["d"])
        e._vals.update(rec["vals"])
        edges.append(e)

    def elem(kind, i):
        return nodes[i] if kind == "n" else edges[i]

    # states reference element objects, so build them before removing anything
    for st in data.get("states", []):
        snap = Snapshot.__new__(Snapshot)
        snap.nodes = {nodes[i]: dict(v) for i, v in st["nodes"]}
        snap.edges = {edges[i]: dict(v) for i, v in st["edges"]}
        g.states[st["key"]] = snap
    for i, pts in data.get("bends", []):
        g.bends[edges[i]] = [tuple(p) for p in pts]
    for kind, i, iv in data.get("ranges", []):
        g.ranges[elem(kind, i)] = [tuple(p) for p in iv]
    g.timed = {}
    for kind, i, f, sp in data.get("timed", []):
        g.timed.setdefault(elem(kind, i), {})[f] = [tuple(p) for p in sp]
    deleted = {(k, i) for k, i in data.get("deleted", [])}
    gone = [e for i, (e, rec) in enumerate(zip(edges, data["edges"])) if not rec["alive"]]
    gone += [n for i, (n, rec) in enumerate(zip(nodes, data["nodes"])) if not rec["alive"]]
    g.remove(gone, keep=False)
    for n, name in renamed:
        object.__setattr__(n, "_name", name)
    for k, i in deleted:
        x = elem(k, i)
        g._deleted[(type(x).__name__, x._id)] = x
    if hasattr(session, "groups"):
        session.groups.clear()
        for mi, members, eds, centre, *matrix in data.get("groups", []):
            session.groups[nodes[mi]._id] = {"members": [nodes[i] for i in members],
                                             "edges": [edges[i] for i in eds], "centre": tuple(centre)}
            if matrix:                                   # NodeTrix: [[edge, port], ...]
                session.groups[nodes[mi]._id].update(matrix=True, ports={edges[i]._id: p for i, p in matrix[0]})
    from .visuals import ConvexHull, Legend
    hull_ids = []
    for h in data.get("hulls", []):
        look = {k: v for k, v in h.items() if k not in ("nodes", "color")}
        hull = ConvexHull(view, view.next_id(), [nodes[i] for i in h["nodes"]], h["color"], **look)
        view.hulls[hull._id] = hull
        hull_ids.append(hull._id)
    from .messages import Message
    for rec in data.get("messages", []):
        m = Message(view, view.next_id(), [nodes[i] for i in rec["nodes"]], [edges[i] for i in rec["edges"]],
                    rec.get("start", 0), rec.get("duration", 1), rec.get("color"), rec.get("size"))
        view.messages[m._id] = m
    for rec in data.get("legends", []):
        lg = Legend(view, view.next_id())
        lg._entries, lg._ramp, lg._auto = rec["entries"], rec.get("ramp"), rec.get("auto")
        view.legends[lg._id] = lg
    v = data.get("view", {})
    bg = v.get("background")
    if data.get("version", 1) < 2 and bg == "white":
        bg = None    # version 1 stored the old default explicitly; let it follow the theme
    view.background = None if bg is None else normalize(bg)
    view.image = v.get("image")
    view.arrow = v.get("arrow", {"length": None, "width": None})
    view.curvature = float(v.get("curvature", 0.0))
    view.lombardi = bool(v.get("lombardi", False))
    view.multi = v.get("multi")
    view.zoom_groups = v.get("zoomGroups")
    view.edge_color = v.get("edgeColor", "original")
    view.directed = v.get("directedStyle", "taper")
    view.labels = {"outline": False, "cull": False, "along": False, "placement": "candidates", "screen": False, "by": None, "padding": 0.0,
                   "auto": True, **v.get("labels", {})}
    view.styles = {str(k): list(map(str, c)) for k, c in v.get("styles", {}).items()}
    view.pie = v.get("pie")
    view.border_width = float(v.get("borderWidth", 0.75))
    view.guides = [dict(x) for x in v.get("guides", [])]
    view.map = v.get("map")
    view.drawings = []
    for x in v.get("drawings", []):
        x = dict(x)
        on = x.get("on")
        if on:
            x["on"] = [on[0], {"n": nodes, "e": edges}[on[0]][on[1]]._id if on[0] in "ne" else hull_ids[on[1]]]
        view.drawings.append(x)
    view.hull_groups = [{**g, "removed": g.get("removed", [])} for g in v.get("hullGroups", [])]
    view.guides_note = v.get("guidesNote", "")
    view.raise_changed = bool(v.get("raiseChanged", True))
    view.sel_style = v.get("selStyle")
    view.meta = v.get("meta")
    view.hover_style = v.get("hoverStyle")
    hf = v.get("hoverFields") or {}
    view.hover_fields = {"n": [str(x) for x in hf.get("n", [])], "e": [str(x) for x in hf.get("e", [])]}
    view.slides = [dict(s) for s in v.get("slides", []) if s.get("state") in g.states or s.get("camera")]
    session.emit({"type": "slides", "slides": [{"note": s["note"]} for s in view.slides], "index": None})
    ws = getattr(session, "workspaces", None)
    if ws is not None and "workspaces" in data:
        ws["current"] = data["workspaces"]["current"]
        ws["stored"] = dict(data["workspaces"]["stored"])
        session._graph_order = list(data["workspaces"].get("order") or [ws["current"], *ws["stored"]])
        session.emit({"type": "graphs", "names": session._graph_order, "current": ws["current"]})
    view.changed()
    session.graph._adopt_computed()
    session.scene()
    return data


def install(session):
    def saveSession(filename="session.guess", bom=False):
        """Saves the graph, fields, states, hulls, legends and view to a .guess
        file (downloaded by the browser), with the console's cells, notes and
        pictures, shown again (not run) when the file is opened. User
        variables are not saved.

        Arguments:
            filename  the file to write (default session.guess)
            bom       true starts the file with a UTF-8 byte-order mark (Excel needs one to
                      read accented or non-Latin text; default false)"""
        text = json.dumps(serialize(session))
        _write_and_offer(session, filename, text, ".guess", bom=bom)

    def makeFromSession(filename):
        """Loads a .guess session file, replacing the current graph.

        Arguments:
            filename  the .guess file to read"""
        with open(filename, encoding="utf-8-sig") as fh:
            data = json.load(fh)
        load(session, data)
        if isinstance(data.get("console"), list) and data["console"] and os.path.basename(filename) != "autosave.guess":
            session.emit({"type": "consoleLog", "name": os.path.basename(filename), "cells": data["console"]})
        if data.get("script"):
            session.run_script(data["script"], filename=f"{filename}:script")
        note(f"loaded session {os.path.basename(filename)}: "
              f"{len(session.graph._nodes)} nodes, {len(session.graph._edges)} edges")

    def exportApp(filename="app.guess", script=None, bom=False):
        """Saves a session that opens as an app: with ?app=1 the console is hidden
        and a script runs on load, e.g. to dock panels and set graphevents
        handlers.

        Arguments:
            filename  the file to write (default app.guess)
            script    the code to run on load: Gython source, or the name of a .py
                      file (default: none)
            bom       true starts the file with a UTF-8 byte-order mark (Excel needs one to
                      read accented or non-Latin text; default false)"""
        if script is not None and os.path.exists(str(script)):
            with open(script, encoding="utf-8-sig") as fh:
                script = fh.read()
        text = json.dumps(serialize(session, script=script, app=True))
        _write_and_offer(session, filename, text, ".guess", bom=bom)

    for fn in (saveSession, makeFromSession, exportApp):
        session.register_command(fn.__name__, fn)


def _write_and_offer(session, filename, text, ext="", bom=False):
    from .webexport import _offer_text      # a name ending in .zip gets a zip
    _offer_text(session, filename, text, ext, bom)


__all__ = ["serialize", "load", "install", "NODE", "EDGE", "Edge"]
