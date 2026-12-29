"""Saved graph states: saveState / loadState / morph, and state-indexed access.

    saveState(1999)            save the current graph as state 1999
    loadState(1999)            restore it (membership and every field value)
    morph(2000, 2000)          animate to state 2000 over 2000 ms
    bob[1999].jobfunc          a field value in a saved state
    freq[2000] > freq[1999]    edges whose freq grew between the states
"""
import math
import sys

from .model import QUIET, Edge, Field, GSet, GuessError, Node, note


def fit_rotation(A, B):
    """The rotation (or mirror image) R and shift t that best lay points B onto points A,
    least squares (Kabsch/Procrustes, no scaling): B @ R + t is as close to A as it gets.
    A and B are n x 2 arrays of the same points."""
    import numpy as np
    ca, cb = A.mean(0), B.mean(0)
    U, _, Vt = np.linalg.svd((B - cb).T @ (A - ca))
    R = U @ Vt                  # a mirror (det -1) is allowed: it is as arbitrary as a rotation in a layout
    return R, ca - cb @ R


class Snapshot:
    def __init__(self, graph):
        self.nodes = {n: dict(n._vals) for n in graph._nodes_list()}
        self.edges = {e: dict(e._vals) for e in graph._edges_list()}

    def shown_nodes(self):
        """The nodes there in this state: hidden ones (showTime, makeSnapshots) are not."""
        return [n for n, v in self.nodes.items() if v.get("visible", True)]

    def shown_edges(self):
        return [e for e, v in self.edges.items() if v.get("visible", True)]

    def values_for(self, elem):
        table = self.nodes if isinstance(elem, Node) else self.edges
        return table.get(elem)


class StateField(Field):
    """``freq[2000]``: a field read from a saved state."""

    def __init__(self, field, state, snap):
        super().__init__(field.graph, f"{field.name}[{state!r}]", field.kind, field.type,
                         field.default, readonly=True)
        self._base = field
        self._snap = snap

    def get(self, elem):
        if self._base.compute is not None:
            return self._base.compute(elem)
        vals = self._snap.values_for(elem)
        if vals is None:
            return None
        return vals.get(self._base.name, self._base.default)

    def elements(self):
        return list(self._snap.nodes if self.kind == "node" else self._snap.edges)


class ElementState:
    """``bob[1999]``: read-only view of an element's fields in a saved state."""

    def __init__(self, elem, state, snap):
        object.__setattr__(self, "_elem", elem)
        object.__setattr__(self, "_state", state)
        object.__setattr__(self, "_vals", snap.values_for(elem))

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)
        elem = self._elem
        schema = elem._g.node_schema if isinstance(elem, Node) else elem._g.edge_schema
        f = schema.get(name)
        if f is None:
            raise AttributeError(f"no field '{name}'")
        if f.compute is not None:
            return f.compute(elem)
        if self._vals is None:
            return None
        return self._vals.get(name, f.default)

    def __setattr__(self, name, value):
        raise GuessError("saved states are read-only; loadState() the state to edit it")

    def __repr__(self):
        return f"{self._elem!r}[{self._state!r}]"


def install(session):
    g = session.graph
    states = {}
    g.states = states
    timing = {"nodeAppearAfter": 0.5, "nodeDisappearBy": 0.5,
              "edgeAppearAfter": 0.5, "edgeDisappearBy": 0.5}
    session.morph_timing = timing

    def state_name(state):
        """A state's name: a string or number (saved with the session); a field
        stands for its name (saveState(katz) is saveState("katz")), and a command for
        the state saved for it (morph(kkLayout) is morph("kkLayout()"))."""
        if isinstance(state, Field):
            return state.name
        if isinstance(state, (str, int, float)) and not isinstance(state, bool):
            return state
        if callable(state) and hasattr(state, "__name__"):
            # a command stands for the state bestLayout saved for it: morph(kkLayout) is morph("kkLayout()")
            name = state.__name__
            tried = [k for k in states if isinstance(k, str) and (k == name or k.startswith(name + "("))]
            if len(tried) == 1:
                return tried[0]
            if tried:
                raise GuessError(f"{name} was saved more than once ({', '.join(map(repr, tried))}): give the state's name")
            raise GuessError(f"no saved state for {name} (bestLayout saves one for each layout it tries)")
        raise GuessError(f"a state's name is a string or a number, not {type(state).__name__} ({state!r})")

    def lookup(state):
        state = state_name(state)
        if state == "_deleted":
            # weight['_deleted'] > 5: values of removed elements (manual §8)
            snap = Snapshot.__new__(Snapshot)
            snap.nodes = {x: dict(x._vals) for x in g._deleted.values() if isinstance(x, Node)}
            snap.edges = {x: dict(x._vals) for x in g._deleted.values() if not isinstance(x, Node)}
            return snap
        snap = states.get(state)
        if snap is None:                   # 1999 and '1999' name the same state
            alt = str(state) if not isinstance(state, str) else None
            if alt is None:
                try:
                    alt = float(state)
                    alt = int(alt) if alt.is_integer() and "." not in state else alt
                except ValueError:
                    pass
            snap = states.get(alt) if alt is not None else None
        if snap is None:
            raise GuessError(f"no saved state {state!r} (saved: {', '.join(map(repr, states)) or 'none'})")
        return snap

    g.state_lookup = lookup

    def saveState(state):
        """Saves the current graph (which nodes and edges exist, and all field
        values) as a named state, for loadState, morph and field[name].

        Arguments:
            state  the state's name: a string or number (a field stands for its
                   name); saving under an existing name replaces that state"""
        key = state_name(state)
        states[key] = Snapshot(g)
        if not QUIET[0] and _console_call():
            _picture(states[key], key)

    def _console_call():
        """True when the command was called by a console cell's own code (not by another
        command, a script, a watched or live re-run), up to session.pictures times a cell."""
        return session.pictures > 0 and sys._getframe(2).f_code.co_filename == "<console>"

    def _picture(snap, key=None, live=False, view=False):
        """A small picture of snap in the console; clicking it loads state key. live: drawn so
        pointing at a node in it picks out the node in the graph (up to 3000 nodes and edges).
        view: the page crops it to what the graph view shows."""
        from .clusterview import state_tile
        session.pictures -= 1
        tile = state_tile(snap, "" if key is None else key, edge_colors=True)
        del tile["code"]
        if key is not None:
            tile.update(code=f"loadState({key!r})", aria=f"Load state {key}", state=str(key))
        # an image (PNG), coordinates rounded (a 120 px picture), so the message stays small
        image = not live or len(tile["nids"]) + len(tile["edges"]) // 2 > 3000
        if image:
            tile["nodes"] = [round(v, 1) if i % 4 < 3 else v for i, v in enumerate(tile["nodes"])]
            del tile["nids"]                    # nodes in a PNG can't be pointed at
            step = -(-len(tile["edges"]) // 10000)   # at most ~5000 edges: more is a grey blur at this size
            tile["edges"] = [v for k in range(0, len(tile["edges"]), 2 * step) for v in tile["edges"][k:k + 2]]
            tile["ecolors"] = tile["ecolors"][::step]
        session._snap_seq = getattr(session, "_snap_seq", 0) + 1
        session.emit({"type": "tiles", "id": f"snapshot:{session._snap_seq}", "title": "", "inline": True,
                      "tiles": [tile], **({"images": True} if image else {}), **({"view": True} if view else {})})

    def snapshot(name=None, live=False, view=False):
        """Puts a small picture of the network as it is now into the console.
        With a name it also saves the state (as saveState does), and clicking
        the picture loads it again.

        Arguments:
            name  save the state under this name too (default: just the
                  picture)
            live  true draws it so pointing at a node in it picks out the
                  same node in the graph (up to 3000 nodes and edges;
                  bigger networks stay a plain image)
            view  true shows only what the graph view shows now (after
                  zooming in, that region, in the view's shape); with a
                  name the whole state is still saved

        Example: snapshot("before"); snapshot(live=true); snapshot(view=true)"""
        key = None
        if name is not None:
            key = state_name(name)
            states[key] = Snapshot(g)
        if _console_call():
            _picture(states[key] if key is not None else Snapshot(g), key, live, view)

    def loadState(state):
        """Loads a state saved with saveState: restores which nodes and edges
        exist and all their values.

        Arguments:
            state  the name of a saved state"""
        _restore(lookup(state))

    def _restore(snap):
        _restore_into(g, snap)

    def _restore_into(g, snap):
        g.remove([e for e in g._edges_list() if e not in snap.edges])
        g.remove([n for n in g._nodes_list() if n not in snap.nodes])
        g.add([n for n in snap.nodes if g._nodes.get(n._name) is not n])
        g.add([e for e in snap.edges if e._id not in g._edges])
        for n, vals in snap.nodes.items():
            if g._nodes.get(n._name) is n:
                n._vals.clear()
                n._vals.update(vals)
                g._mark(n)
        for e, vals in snap.edges.items():
            if e._id in g._edges:
                e._vals.clear()
                e._vals.update(vals)
                g._mark(e)

    def morph(state, duration=1000, align=False, staged=True, path="straight", center=None, follow=True):
        """Animates from the current display to a saved state.

        Arguments:
            state     the name of a saved state
            duration  how long the animation takes, in milliseconds
            align     true first turns (and if it helps, mirrors) and shifts the
                      state's layout to sit as close as it can to the current
                      one, so nodes don't travel only because a layout came out
                      rotated (states laid out separately); the graph then ends
                      up turned, not exactly as saved, so it's off by default
                      and wrong where orientation means something (a map, axes)
            staged    true animates in steps: what goes fades out (in red), then
                      the nodes move, then what comes fades in (in green); false
                      does it all at once (timed by setNodeAppearAfter and the
                      like)
            path      "straight" (straight lines) or "polar" (arcs around
                      center): polar is easier to follow when a radial or
                      circular layout turns or changes its center (recenter
                      does this)
            center    for path="polar", the node the arcs go around, moving
                      from where it is to where it goes (default: the middle
                      of the graph)
            follow    true moves the view with the nodes to fit where they end
                      up; false leaves the camera where it is"""
        if path not in ("straight", "polar"):
            raise GuessError(f'morph path= is "straight" or "polar", not {path!r}')
        snap = lookup(state)
        session.flush()
        before = {n: (n._vals.get("x", 0.0), n._vals.get("y", 0.0)) for n in g._nodes_list()}
        c0 = _centre(center)
        _restore(snap)
        if align:
            _align(before)
        session.pending_morph = dict(timing, duration=float(duration), staged=bool(staged),
                                     **({"polar": [c0, _centre(center)]} if path == "polar" else {}))
        if follow:
            # send the morph, then fit where the nodes are going: the camera moves while they travel
            session.flush()
            if session.display_paused:
                session._center_pending = True   # fit the view when the display is resumed
            else:
                session.emit({"type": "center", "nodes": [], "edges": []})

    def _centre(node):
        """Where a node's middle is now, or the middle of the shown nodes."""
        if node is not None:
            from .layouts import _node_arg
            v = _node_arg(g, node, "center")
            return [v.x + v.width / 2, v.y + v.height / 2]
        pts = [(n.x + n.width / 2, n.y + n.height / 2) for n in g._nodes_list() if n.visible]
        return [sum(p[0] for p in pts) / max(len(pts), 1), sum(p[1] for p in pts) / max(len(pts), 1)]

    def recenter(node, duration=1000):
        """Lays the graph out as a radial tree around a node (radialLayout) and
        animates there along arcs, so the move reads as the
        tree turning about its center rather than everything flying across
        (Yee, Fisher, Dhamija and Hearst, Animated exploration of dynamic
        graphs with radial layout, 2001). The new center takes the old one's
        place on screen, and the old center stays in the same direction from
        it, so a series of recenter() calls walks through the graph
        without losing your bearings.

        Arguments:
            node      the node to put at the center
            duration  how long the animation takes, in milliseconds"""
        import math
        from .layouts import _node_arg
        session.flush()
        v = _node_arg(g, node, "node")
        old = getattr(session, "radial_focus", None)
        old = old if old is not None and g._nodes.get(old._name) is old else None
        before = {n: (n._vals.get("x", 0.0), n._vals.get("y", 0.0)) for n in g._nodes_list()}
        anchor = _centre(old if old is not None else v)       # where the center sits on screen
        bearing = None
        if old is not None and old is not v:
            a, b = _centre(old), _centre(v)
            bearing = math.atan2(a[1] - b[1], a[0] - b[0])     # old center as seen from the new one, now
        from .layouts import _Snapshot, _radial_positions
        snap = _Snapshot(g)
        snap.write(_radial_positions(snap, g, v))       # radialLayout without its flush: the morph starts from the screen
        c = _centre(v)
        turn = 0.0
        if bearing is not None:
            a = _centre(old)
            turn = bearing - math.atan2(a[1] - c[1], a[0] - c[0])
        cs, sn = math.cos(turn), math.sin(turn)
        for n in g._nodes_list():
            if n not in before:
                continue
            w, h = n.width / 2, n.height / 2
            dx, dy = n.x + w - c[0], n.y + h - c[1]
            n.x = anchor[0] + cs * dx - sn * dy - w
            n.y = anchor[1] + sn * dx + cs * dy - h
        session.radial_focus = v
        session.pending_morph = dict(timing, duration=float(duration), staged=False, polar=[anchor, anchor])

    def _align(before):
        import numpy as np
        now = g._nodes_list()
        both = [n for n in now if n in before]
        if len(both) < 3:
            return
        A = np.array([before[n] for n in both], float)
        B = np.array([(n._vals.get("x", 0.0), n._vals.get("y", 0.0)) for n in both], float)
        R, t = fit_rotation(A, B)
        if np.allclose(R, np.eye(2), atol=1e-9) and np.allclose(t, 0, atol=1e-9):
            return
        P = np.array([(n._vals.get("x", 0.0), n._vals.get("y", 0.0)) for n in now], float) @ R + t
        for n, (x, y) in zip(now, P):
            n.x, n.y = float(x), float(y)

    def layoutStates(states=None, stability=0.5, online=False, groups=None, seed=0, layout=None, weight=None,
                     similarity=False):
        """Lays out every saved state again so that a sequence reads well: the
        states as a whole are laid out once, then each state on its own, pulled
        toward that shared layout (Foresighted Layout with Tolerance, Diehl and
        Goerg). Keeps the graph's scale; changes only the saved positions, so
        morph(state) or stateGallery() shows them. Returns a row per state: its
        nodes and how far they moved, on average, from the state before.

        Arguments:
            states     the state names, in order (default: all saved states)
            stability  0..1: 1 puts a node in the same place in every state
                       (only what changes moves: easy to follow, but each state
                       is drawn less well); 0 lays each state out for itself
                       (then turned to line up with the others); in between
                       trades one for the other
            online     true lays out the states one after another instead, each
                       starting where the one before left off and pulled toward
                       it, the harder the longer a node has been there (a new
                       node starts among its neighbors): for long sequences or
                       ones still growing, and graphs too big to lay out all at
                       once
            groups     a node field naming each node's group (best one from
                       trackCommunities, e.g. community_track): each group gets
                       one place for the whole sequence and pulls its members
                       toward it, so a node that changes group visibly moves
                       (not with online=true)
            seed       random seed, for a repeatable layout
            layout     a layout command (or its name, "kamadaKawai") run in
                       each state on its own instead, starting from where
                       the state before left each node; stability, online
                       and groups don't apply
            weight     an edge field of lengths for the built-in layout
                       (default: every edge one hop)
            similarity  true reads weight as closeness instead: length
                        1 / weight, so heavier ties pull nodes closer"""
        import numpy as np
        from types import SimpleNamespace

        from .layouts import _bfs_hops, _dijkstra_all, _pmds_embed, _stress_fast_gen
        from .outformats import Rows, to_format
        keys = states_order(states)
        if not keys:
            raise GuessError("layoutStates: no saved states yet (saveState(name) saves one)")
        st = max(0.0, min(1.0, float(stability)))
        snaps = [g.states[k] for k in keys]
        vis = [[n for n, v in sn.nodes.items() if v.get("visible", True)] for sn in snaps]
        union = list(dict.fromkeys(n for vs in vis for n in vs))
        # shortcut: all-pairs hop distances are n^2 int16; past ~5000 nodes use a sampled stress instead
        big = max(len(vs) for vs in vis) if online else len(union)
        if big > 5000:
            raise GuessError(f"layoutStates: {big} nodes {'in a state' if online else 'in all'}; it handles up to 5000"
                             + ("" if online else " (online=true lays out one state at a time)"))
        if not union:
            raise GuessError("layoutStates: the states have no visible nodes")
        if layout is not None:
            if weight is not None:
                raise GuessError("layoutStates: weight= is for the built-in layout; give it to yours, "
                                 "e.g. layout=lambda: sgdLayout(weight=w)")
            return layout_each(keys, layout)
        rng = np.random.default_rng(seed)
        wname = None if weight is None else str(getattr(weight, "name", weight))
        if wname is not None and wname not in g.edge_schema:
            raise GuessError(f"layoutStates: no edge field {wname!r}")

        def length(v):
            w = v.get(wname)
            w = abs(float(w)) if isinstance(w, (int, float)) and not isinstance(w, bool) and w else 1.0
            return 1 / w if similarity else w

        def pairs(sn, idx):
            """{(i, j): edge length} of the state's shown edges among idx's nodes."""
            out = {}
            for e, v in sn.edges.items():
                if v.get("visible", True) and e._n1 in idx and e._n2 in idx and e._n1 is not e._n2:
                    ij = (idx[e._n1], idx[e._n2])
                    out[ij] = min(out.get(ij, np.inf), 1.0 if wname is None else length(v))
            return out

        def stress(k, prs, X0, anchor=None, weight=0.0):
            if k < 2:
                return np.zeros((k, 2)) if X0 is None else X0
            p = np.array(sorted(prs), np.intp).reshape(-1, 2)
            a, b = np.concatenate([p[:, 0], p[:, 1]]), np.concatenate([p[:, 1], p[:, 0]])
            if wname is None:
                o = np.lexsort((b, a))
                ind = b[o]
                indptr = np.zeros(k + 1, np.intp)
                np.cumsum(np.bincount(a, minlength=k), out=indptr[1:])
                D = _bfs_hops(indptr, ind, k, np.arange(k)).astype(float)
                D[D < 0] = D.max() + 1                    # apart components: one hop past the diameter
            else:
                # shortcut: pure-Python Dijkstra from every node; fine for hundreds of nodes, slow for thousands
                lens = np.array([prs[ij] for ij in sorted(prs)], float)
                lens = lens / np.median(lens) if len(lens) else lens      # median tie: one hop
                D = _dijkstra_all(SimpleNamespace(n=k, src=p[:, 0], dst=p[:, 1], weight=lens), list(range(k)))
                fin = D[np.isfinite(D)]
                D[~np.isfinite(D)] = (fin.max() if len(fin) else 0) + 1
            X = _pmds_embed(D, rng) if X0 is None else X0.copy()
            w = st if np.ndim(weight) == 0 else weight[:, None]
            for X in _stress_fast_gen(X, D, a, b, np.zeros(k, bool), rng):
                if anchor is not None:
                    X[:] = (1 - w) * X + w * anchor       # = stress plus a pull to the anchor, weighted per node
            return X

        uidx = {n: i for i, n in enumerate(union)}
        if online:
            R = np.zeros((len(union), 2))                 # where each node was last (filled state by state)
            age = np.zeros(len(union))
        else:
            every = {}
            for sn in snaps:
                for ij, d in pairs(sn, uidx).items():
                    every[ij] = min(every.get(ij, np.inf), d)
            R = stress(len(union), every, None)
        # pixels per hop and the center: from the states as they are now
        lens, cs = [], []
        for sn, vs in zip(snaps, vis):
            c = {n: (sn.nodes[n].get("x", 0.0) + (sn.nodes[n].get("width", 0.0) or 0.0) / 2,
                     sn.nodes[n].get("y", 0.0) + (sn.nodes[n].get("height", 0.0) or 0.0) / 2) for n in vs}
            cs += c.values()
            lens += [np.hypot(c[e._n1][0] - c[e._n2][0], c[e._n1][1] - c[e._n2][1])
                     for e, v in sn.edges.items() if v.get("visible", True) and e._n1 in c and e._n2 in c]
        unit = float(np.median(lens)) if lens and np.median(lens) > 0 else 40.0
        centre = np.mean(cs, 0)
        gname = None if groups is None else str(getattr(groups, "name", groups))
        if gname is not None:
            if online:
                raise GuessError("layoutStates: groups= works with the shared layout, not online=true")
            if gname not in g.node_schema:
                raise GuessError(f"layoutStates: no node field {gname!r}")
            # each group's home: the middle of its members' shared positions, over every state
            acc = {}
            for sn, vs in zip(snaps, vis):
                for n in vs:
                    v = sn.nodes[n].get(gname)
                    if v is not None:
                        acc.setdefault(v, []).append(R[uidx[n]])
            home = {v: np.mean(ps, 0) for v, ps in acc.items()}
        rows, prev = [], None
        ref = None if online else R.mean(0)
        for key, sn, vs in zip(keys, snaps, vis):
            idx = {n: i for i, n in enumerate(vs)}
            loc = np.array([uidx[n] for n in vs], np.intp)
            if online:
                prs = pairs(sn, idx)
                old = age[loc] > 0
                if not old.any():
                    X = stress(len(vs), prs, None)
                else:
                    X0 = R[loc].copy()
                    nb = {}
                    for i, j in prs:
                        nb.setdefault(i, []).append(j)
                        nb.setdefault(j, []).append(i)
                    spread = float(np.ptp(X0[old], 0).max()) or 1.0
                    for i in np.flatnonzero(~old):            # a newcomer: among its placed neighbors
                        known = [j for j in nb.get(i, []) if old[j]]
                        X0[i] = (X0[known].mean(0) if known else X0[old].mean(0)) + rng.normal(0, 0.05 * spread, 2)
                    wt = np.where(old, st ** (1 / np.maximum(age[loc], 1)), 0.0)   # older: stiffer
                    X = stress(len(vs), prs, X0, X0.copy(), wt)
                    if st < 1 and old.sum() >= 3:
                        Q, t = fit_rotation(R[loc][old], X[old])
                        X = X @ Q + t
                R[loc] = X
                age[loc] += 1
            else:
                A = R[loc]
                if gname is not None:
                    gid = [sn.nodes[n].get(gname) for n in vs]
                    A = np.array([0.5 * R[uidx[n]] + 0.5 * home[v] if v in home else R[uidx[n]]
                                  for n, v in zip(vs, gid)])
                X = stress(len(vs), pairs(sn, idx), A, A)
            if not online and st < 1 and len(vs) >= 3:
                Q, t = fit_rotation(R[loc], X)
                X = X @ Q + t
            if ref is None:
                ref = X.mean(0)                           # online: the first state sets the center
            P = (X - ref) * unit + centre
            for n, (x, y) in zip(vs, P):
                v = sn.nodes[n]
                v["x"] = float(x) - (v.get("width", 0.0) or 0.0) / 2
                v["y"] = float(y) - (v.get("height", 0.0) or 0.0) / 2
            pos = dict(zip(vs, P))
            both = [n for n in vs if prev and n in prev]
            moved = round(float(np.mean([np.hypot(*(pos[n] - prev[n])) for n in both])), 1) if both else None
            rows.append({"state": key, "nodes": len(vs), "moved": moved})
            prev = pos
        return Rows(rows, to_format(session, "table"))

    def layout_each(keys, layout):
        """layoutStates(layout=...): the layout run in each state, seeded with the last positions."""
        from .outformats import Rows, to_format
        run = layout
        if isinstance(layout, str):
            run = session.ns.get(layout) or session.ns.get(layout + "Layout")
        if not callable(run):
            raise GuessError(f"layoutStates: layout= is a layout command or its name, not {layout!r}")
        saveState("_layoutStates_now")
        rows, prev = [], {}
        try:
            for k in keys:
                loadState(k)
                with _ShownOnly():
                    for n in g._nodes_list():
                        if n in prev:
                            n.x, n.y = prev[n]
                    run()
                    pos = {n: (n.x, n.y) for n in g._nodes_list()}
                saveState(k)
                both = [n for n in pos if n in prev]
                moved = (round(sum(math.hypot(pos[n][0] - prev[n][0], pos[n][1] - prev[n][1]) for n in both)
                               / len(both), 1) if both else None)
                rows.append({"state": k, "nodes": len(pos), "moved": moved})
                prev.update(pos)
        finally:
            loadState("_layoutStates_now")
            states.pop("_layoutStates_now", None)
        return Rows(rows, to_format(session, "table"))

    def states_order(names):
        if names is None:
            return [k for k in states if not str(k).startswith("slide:")]
        names = [names] if isinstance(names, (str, int, float)) else list(names)
        by = {str(k): k for k in states}
        missing = [x for x in names if str(x) not in by]
        if missing:
            raise GuessError(f"no saved state {', '.join(repr(x) for x in missing)} (saveState(name) saves one)")
        return [by[str(x)] for x in names]

    def getStates():
        """Names of the saved states."""
        return list(states)

    def _key(state):
        snap = lookup(state)                     # the error names the saved states
        return next(k for k, v in states.items() if v is snap)

    def deleteState(state):
        """Deletes a saved state (undo brings it back).

        Arguments:
            state  the state's name"""
        key = _key(state)
        del states[key]
        note(f"deleted state {key!r}")

    def renameState(state, name):
        """Renames a saved state, keeping its place in the list.

        Arguments:
            state  the state's name now
            name   its new name; a state already called that is replaced"""
        key, new = _key(state), state_name(name)
        if new == key:
            return
        items = [(new if k == key else k, v) for k, v in states.items() if k != new]
        states.clear()
        states.update(items)
        session.emit({"type": "stateRenamed", "old": str(key), "new": str(new), "code": f"loadState({new!r})"})
        note(f"renamed state {key!r} to {new!r}")

    def make_timing(key):
        def setter(v):
            timing[key] = max(0.0, min(1.0, float(v)))
        def getter():
            return timing[key]
        cap = key[0].upper() + key[1:]
        setter.__name__, getter.__name__ = f"set{cap}", f"get{cap}"
        setter.__doc__ = (f"Sets the fraction of a morph by which {key} takes effect.\n\n"
                          f"Arguments:\n    v  a fraction from 0 to 1 (values outside are clamped)")
        getter.__doc__ = f"The current {key} fraction (see set{cap})."
        return setter, getter

    class _Scratch:
        """`with scratch(): ...` — try something out; the graph goes back afterward."""

        def __enter__(self):
            gr = session.graph
            self.graph = gr
            self.snap = Snapshot(gr)
            self.fields = {(f.kind, name) for sch in (gr.node_schema, gr.edge_schema) for name, f in sch.items()}
            return self

        def __exit__(self, *exc):
            gr = self.graph
            if gr is not session.graph:
                return False                 # another graph is showing now: leave it be
            _restore_into(gr, self.snap)
            # fields made inside the block (risk, eff_distance, ...) go too: their values did
            for sch in (gr.node_schema, gr.edge_schema):
                for name, f in list(sch.items()):
                    if (f.kind, name) not in self.fields and not f.builtin and (f.kind, name) not in gr.lazy_fields:
                        del sch[name]
                        if gr.journal is not None:
                            gr.journal.ops.append(("unfield", sch, name, f))
                        gr._emit("on_field_removed", f)
            return False

    class _ShownOnly:
        """`with shownOnly(): ...` — analyses inside see only what is shown."""

        def __enter__(self):
            gr = session.graph
            self.graph = gr
            self.edges = [e for e in gr._edges_list() if not e.visible]
            self.nodes = [v for v in gr._nodes_list() if not v.visible]
            # edges at hidden nodes go with them, and must come back too
            self.edges += [e for v in self.nodes for e in v._inc.values() if e.visible]
            gr.remove(self.edges + self.nodes)
            return self

        def __exit__(self, *exc):
            gr = self.graph
            gr.add(self.nodes)
            gr.add(self.edges)
            return False

    def shownOnly():
        """with shownOnly(): ... runs the block as if hidden nodes and edges
        weren't there, then puts them back. Analyses (pagerank(),
        betweenness, louvainClusters(), graphStats() ...) normally count every
        node and edge, shown or not; inside the block they count only what
        is shown, as in a state made by makeSnapshots or revealUpTo. Results
        stored in fields stay (hidden nodes get the field's default).
        analyzeStates does this for every saved state."""
        return _ShownOnly()

    def analyzeStates(analysis, states=None):
        """Runs an analysis in every saved state, counting only what each state
        shows (shownOnly), and saves the fields it sets into that state: after
        analyzeStates(pagerank), pagerank[2000] reads a node's score in 2000,
        and plotTrajectory(v1, measure=pagerank) charts it across the states.
        The graph goes back to how it was afterward.

        Arguments:
            analysis  a command or computed field (pagerank, betweenness,
                      louvainClusters) or any function of no arguments
                      (lambda: louvainClusters(seed=1))
            states    a state name or list of names (default: all saved states
                      except slides)"""
        if isinstance(analysis, Field):                  # a computed field (pagerank): read it, so it is recomputed
            f = analysis
            run = lambda: [f.get(x) for x in (g._nodes_list() if f.kind == "node" else g._edges_list())]  # noqa: E731
            run.__name__ = f.name
            analysis = run
        if not callable(analysis):
            raise GuessError("analyzeStates(analysis): give a command or a function, e.g. analyzeStates(pagerank)")
        names = list(states) if isinstance(states, (list, tuple)) else (
            [k for k in g.states if not str(k).startswith("slide:")] if states is None else [states])
        if not names:
            raise GuessError("analyzeStates: no saved states yet (saveState, makeSnapshots)")
        saveState("_analyzeStates_now")
        try:
            for s in names:
                loadState(s)
                with _ShownOnly():
                    analysis()
                saveState(s)
        finally:
            loadState("_analyzeStates_now")
            states_dict = g.states
            states_dict.pop("_analyzeStates_now", None)
        print(f"{getattr(analysis, '__name__', 'analysis')} ran in {len(names)} states (shown nodes and edges only)")

    def scratch():
        """with scratch(): runs the block, then puts the graph back as it was
        (which nodes and edges exist, and every value): for trying things out,
        such as removing nodes and measuring the result. Fields made inside the
        block are removed too; print or keep in variables what you want to keep."""
        return _Scratch()

    def sideBySide(right=None, left=None):
        """Splits the display in two, a saved state beside the live graph (or
        another state), each drawn as it was saved (positions, colors, sizes,
        which nodes and edges exist). Pointing at a node or edge on one side
        highlights the same one on the other; clicking one on the right selects
        it in the live graph. Each side's menu switches it to another state.
        The right side marks what differs from the left: nodes only on the
        right get a green border, nodes only on the left show as faint red
        ghosts.

        Arguments:
            right  the state shown on the right (default: the latest saved
                   state); false closes the split
            left   the state shown on the left (default: the live graph)

        Example: sideBySide("before"); sideBySide("a", "b")"""
        if right is False:
            session.emit({"type": "split", "right": None})
            return
        if right is None:
            if not states:
                raise GuessError("sideBySide: no saved states yet (saveState(name) saves one)")
            right = list(states)[-1]
        for x in (right, left):
            if x is not None:
                lookup(x)
        session.flush()                  # the display has the live graph first: the right side marks changes from it
        session.emit({"type": "split", "right": str(right), "left": None if left is None else str(left)})

    for fn in (saveState, snapshot, loadState, morph, layoutStates, recenter, getStates, deleteState, renameState, scratch, shownOnly, analyzeStates,
               sideBySide):
        session.register_command(fn.__name__, fn)
    for key in timing:
        for fn in make_timing(key):
            session.register_command(fn.__name__, fn)


def field_in_state(field, state):
    snap = field.graph.state_lookup(state)
    return StateField(field, state, snap)


def element_in_state(elem, state):
    snap = elem._g.state_lookup(state)
    return ElementState(elem, state, snap)


__all__ = ["install", "field_in_state", "element_in_state", "GSet"]
