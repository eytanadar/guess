"""Graphviz layouts (WebAssembly build of Graphviz in the page).

    dotLayout(rankdir="LR", clusters=dept)   layered drawing; clusters kept together, edges routed
    neatoLayout()                            stress majorization: distances follow the graph
    sfdpLayout()                             multilevel force layout for large graphs
    fdpLayout(clusters=dept); circoLayout(); twopiLayout(v1); osageLayout(dept)
    prismLayout()                            remove node overlaps, keeping the layout's shape
    routeEdges("ortho")                      reroute edges around the nodes, nodes kept in place
    graphvizLayout("neato", mode="sgd")      any engine with any Graphviz graph attributes

The page loads Graphviz (about 1 MB) in the background after start-up, like
igraph. Positions come back in points; GUESS uses 1 unit = 3 points, the same
scale exportDOT and makeFromDOT use, so node sizes and spacing agree.
"""
import json
import math

import numpy as np

from .dot import PT, _q
from .model import Field, GuessError, Node

_RUNNER = [None]          # set by tests / tools: fn(dot, engine, nop) -> json text


def runner():
    """A function (dot, engine, nop) -> Graphviz json text, or None."""
    if _RUNNER[0] is not None:
        return _RUNNER[0]
    try:
        from js import guessGraphvizLayout       # the page's worker (Pyodide)
    except ImportError:
        return None
    try:
        if guessGraphvizLayout is None or not callable(guessGraphvizLayout):
            return None
    except Exception:  # noqa: BLE001 - a JsProxy for undefined
        return None
    return lambda dot, engine, nop: str(guessGraphvizLayout(dot, engine, int(nop)))


def need():
    r = runner()
    if r is None:
        try:
            import js  # noqa: F401 - only the browser page has it
        except ImportError:
            raise GuessError("Graphviz layouts run in the GUESS page; this session has no Graphviz") from None
        raise GuessError("Graphviz loads in the background a few seconds after GUESS starts; "
                         "try again in a moment")
    return r


def node_runner(web_dir):
    """A runner that calls the same WebAssembly Graphviz through Node (for the
    Python tests and the manual's example checker). None if unavailable."""
    import pathlib
    import shutil
    import subprocess
    mod = pathlib.Path(web_dir).resolve() / "node_modules" / "@hpcc-js" / "wasm-graphviz" / "dist" / "index.js"
    node = shutil.which("node")
    if not node or not mod.exists():
        return None
    script = (f"import {{ Graphviz }} from {json.dumps(mod.as_uri())};"
              "const chunks=[];for await (const c of process.stdin) chunks.push(c);"
              "const a=JSON.parse(Buffer.concat(chunks).toString());"
              "const gv=await Graphviz.load();"
              "process.stdout.write(gv.layout(a.dot,'json',a.engine,a.nop?{nop:a.nop}:undefined));")

    def run(dot, engine, nop):
        p = subprocess.run([node, "--input-type=module", "-e", script], input=json.dumps(
            {"dot": dot, "engine": engine, "nop": int(nop)}), capture_output=True, text=True, timeout=120)
        if p.returncode != 0:
            raise GuessError(f"Graphviz: {p.stderr.strip().splitlines()[-1] if p.stderr.strip() else 'failed'}")
        return p.stdout
    return run


_SHAPES = {1: "box", 2: "ellipse", 3: "box", 4: "box", 5: "ellipse", 6: "box",
           11: "triangle", 12: "diamond", 13: "hexagon", 14: "octagon"}


def build_dot(snap, edges, *, directed, graph_attrs, clusters=None, with_pos=False, len_field=None, boxes=False):
    """DOT text for laying out the snapshot's nodes: sizes and shapes, no
    labels (so labels don't change node sizes), pinned nodes for engines that
    honor `pin`, optional cluster subgraphs and edge lengths. boxes: every node a
    box (edge routing: far fewer corners than Graphviz's ellipses, so much faster)."""
    out = [f"{'digraph' if directed else 'graph'} {{"]
    for k, v in graph_attrs.items():
        if v is not None:
            out.append(f"  {k}={_q(v)};")
    out.append('  node [label="", fixedsize=true];')
    sizes = snap.size

    def line(i, n):
        w, h = float(sizes[i, 0]), float(sizes[i, 1])
        attrs = [f"width={_q(f'{max(w, 1) * PT / 72:.4f}')}", f"height={_q(f'{max(h, 1) * PT / 72:.4f}')}",
                 f"shape={_q('box' if boxes else _SHAPES.get(int(n.style or 2), 'polygon' if 103 <= int(n.style or 2) <= 164 else 'ellipse'))}"]
        if not boxes and 103 <= int(n.style or 2) <= 164:
            attrs.append(f"sides={int(n.style) - 100}")
        if with_pos or snap.fixed[i]:
            cx, cy = float(snap.pos[i, 0]) + w / 2, float(snap.pos[i, 1]) + h / 2
            attrs.append(f"pos={_q(f'{cx * PT:.3f},{-cy * PT:.3f}' + ('!' if snap.fixed[i] else ''))}")
            if snap.fixed[i]:
                attrs.append('pin="true"')
        return f"{_q(n._id)} [{', '.join(attrs)}];"

    if clusters is not None:
        groups = {}
        for i, n in enumerate(snap.nodes):
            groups.setdefault(clusters.get(n), []).append(i)
        for k, (val, members) in enumerate(groups.items()):
            if val is None:
                out += [f"  {line(i, snap.nodes[i])}" for i in members]
                continue
            out.append(f"  subgraph {_q(f'cluster_{k}')} {{")
            out += [f"    {line(i, snap.nodes[i])}" for i in members]
            out.append("  }")
    else:
        out += [f"  {line(i, n)}" for i, n in enumerate(snap.nodes)]
    arrow = "->" if directed else "--"
    for e in edges:
        attrs = [f"id={_q('e' + str(e._id))}"]
        if directed and not e._directed:
            attrs.append('dir="none"')
        if len_field is not None:
            v = len_field.get(e)
            if v is not None and isinstance(v, (int, float)) and v > 0:
                attrs.append(f"len={_q(f'{float(v) * PT / 72:.4f}')}")
        out.append(f"  {_q(e._n1._id)} {arrow} {_q(e._n2._id)} [{', '.join(attrs)}];")
    out.append("}")
    return "\n".join(out) + "\n"


def parse(text):
    try:
        return json.loads(text)
    except ValueError:
        raise GuessError("Graphviz returned no layout") from None


def positions(result, snap):
    """Node top-left positions (GUESS units) from a Graphviz json result, in snapshot
    order; nodes Graphviz didn't place stay where they are."""
    P = np.array(snap.pos, float, copy=True)
    index = {str(n._id): i for i, n in enumerate(snap.nodes)}
    for o in result.get("objects", []):
        i = index.get(str(o.get("name")))
        if i is None or "pos" not in o:
            continue
        x, y = (float(v) for v in o["pos"].split(",")[:2])
        P[i, 0] = x / PT - snap.size[i, 0] / 2
        P[i, 1] = -y / PT - snap.size[i, 1] / 2
    return P


def _bezier(points, steps=4):
    """Points along a cubic B-spline given as Graphviz control points (3n+1)."""
    out = []
    for k in range(0, len(points) - 3, 3):
        p0, p1, p2, p3 = points[k:k + 4]
        for s in range(1 if k else 0, steps + 1):
            t = s / steps
            a, b, c, d = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3
            out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0],
                        a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out


def routes(result, polyline=False):
    """{edge id: [bend points in GUESS center coordinates]} from the edges'
    spline control points (the ends are dropped: edges run from node centers).
    polyline: straight pieces (ortho, polyline), so only the pieces' ends, kept exactly."""
    out = {}
    for e in result.get("edges", []):
        pos, eid = e.get("pos"), str(e.get("id", ""))
        if not pos or not eid.startswith("e"):
            continue
        ctrl = []
        for part in pos.split():
            if part.startswith(("e,", "s,")):
                continue
            x, y = part.split(",")[:2]
            ctrl.append((float(x), float(y)))
        if len(ctrl) < 4:
            continue
        pts = ctrl[::3] if polyline else _bezier(ctrl)[1:-1]
        out[int(eid[1:])] = [(x / PT, -y / PT) for x, y in pts]
    return out


def _bent(got, edges):
    """Whether any route leaves the straight line between its nodes' centres."""
    for e in edges:
        pts = got.get(e._id)
        if not pts:
            continue
        c = [(n.x + n.width / 2, n.y + n.height / 2) for n in (e._n1, e._n2)]
        (ax, ay), (bx, by) = c
        L = math.hypot(bx - ax, by - ay) or 1.0
        if any(abs((bx - ax) * (ay - py) - (ax - px) * (by - ay)) / L > 0.5 for px, py in pts):
            return True
    return False


def crowding(snap, window):
    """Pairs of shown nodes whose boxes overlap, and the smallest gap between the
    others closer than window (inf if none), by a sweep along x."""
    x0, y0 = snap.pos[:, 0], snap.pos[:, 1]
    x1, y1 = x0 + snap.size[:, 0], y0 + snap.size[:, 1]
    order = np.argsort(x0, kind="stable")
    overlaps, gap = [], float("inf")
    for k, i in enumerate(order):
        for j in order[k + 1:]:
            if x0[j] - x1[i] >= window and x0[j] >= x1[i]:
                break
            d = max(x0[j] - x1[i], y0[j] - y1[i], y0[i] - y1[j])
            if d < 0:
                overlaps.append((snap.nodes[i], snap.nodes[j]))
            else:
                gap = min(gap, float(d))
    return overlaps, gap


NEATO_SPARSE = 1000    # above this, neatoLayout's stress is GUESS's sparse stress


def install(session):
    from .layouts import _Layouts
    lay = _Layouts(session)

    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def g():
        return session.graph

    def field(f, kind_ok=("node",)):
        return _field_of(f, kind_ok)

    def _field_of(f, kind_ok=("node",)):
        if f is None:
            return None
        from .model import as_field
        return as_field(g(), f, "this", tuple(kind_ok))

    def prism_pass(s, P, sep=4):
        """Our PRISM on top-left positions P: no two nodes within `sep` points of each other.
        Pinned nodes go back where they were."""
        from .prism import remove_overlaps
        half = s.size / 2 + float(sep) / PT / 2
        Q = remove_overlaps(P + s.size / 2, half, s.pairs) - s.size / 2
        Q[s.fixed] = P[s.fixed]
        return Q

    def sep_points(attrs):
        try:
            return float(str(attrs.get("sep", "+4")).lstrip("+"))
        except ValueError:
            return 4.0

    def run_layout(engine, attrs, *, clusters=None, with_pos=False, nop=0, len_field=None,
                   route=False, align=False):
        run = need()
        s = lay.snap()
        if s.n == 0:
            return
        edges = [e for e in g()._edges_list() if e._n1._id in s.index and e._n2._id in s.index]
        directed = any(e._directed for e in edges)
        attrs = dict(attrs)
        # wasm Graphviz has no GTS, so its "prism" is a slow all-pairs Voronoi pass (and fdp's
        # default, 9:prism, a slow force pass): ours runs after instead
        ours = engine in ("neato", "fdp", "sfdp") and (
            str(attrs.get("overlap", "")).lower() == "prism" or (engine == "fdp" and "overlap" not in attrs))
        if ours:
            attrs["overlap"] = "true"
        text = build_dot(s, edges, directed=directed, graph_attrs=attrs, clusters=clusters,
                         with_pos=with_pos, len_field=len_field)
        result = parse(run(text, engine, nop))
        P = positions(result, s)
        if ours:
            P = prism_pass(s, P, sep_points(attrs))
        if align:     # keep the drawing where it was (overlap removal shifts and grows it)
            keep = ~s.fixed
            if keep.any():
                P[keep] += (s.pos[keep].mean(0) - P[keep].mean(0))
        lay.apply(s, P)
        if route:
            by_id = {e._id: e for e in edges}
            for eid, pts in routes(result).items():
                e = by_id.get(eid)
                if e is not None and e._n1 is not e._n2:
                    g().set_bends(e, pts)

    def cluster_arg(c):
        f = field(c) if c is not None else None
        if f is not None and f.kind != "node":
            raise GuessError("clusters should be a node field, e.g. clusters=dept")
        return f

    ROUTES = {"curved": "true", "ortho": "ortho", "polyline": "polyline"}
    LIVE_LIMIT = 300

    def reroute(edges, method, padding):
        """Route these edges with Graphviz around every shown node, the nodes staying put.
        Returns (edges routed, the padding used)."""
        run = need()
        from types import SimpleNamespace
        from .layouts import _Snapshot
        full = _Snapshot(g())
        keep = [i for i, n in enumerate(full.nodes) if n.visible]
        s = SimpleNamespace(nodes=[full.nodes[i] for i in keep], pos=full.pos[keep].copy(), size=full.size[keep].copy(),
                            fixed=full.fixed[keep], n=len(keep))
        # obstacles are boxes (fast); a node of another shape (circle, polygon) gets the square inside
        # it, so nodes that don't overlap (as prismLayout leaves them) never have overlapping obstacles
        round_ = np.array([_SHAPES.get(int(n.style or 2)) != "box" for n in s.nodes], bool)
        if round_.any():
            shrink = s.size[round_] * (1 - 0.5 ** 0.5)
            s.pos[round_] += shrink / 2
            s.size[round_] -= shrink
        s.index = {n._id: i for i, n in enumerate(s.nodes)}
        edges = [e for e in edges if e._n1 is not e._n2 and e._n1._id in s.index and e._n2._id in s.index]
        if not edges:
            return 0, padding
        # Graphviz draws every edge straight if any two nodes overlap, or come closer than the padding
        overlaps, gap = crowding(s, 2 * float(padding or 0))
        if overlaps:
            a, b = overlaps[0]
            raise GuessError(f"routeEdges: {len(overlaps)} pair{'s' * (len(overlaps) != 1)} of nodes overlap "
                             f"({a._name} and {b._name}{', …' if len(overlaps) > 1 else ''}), and edges can't go "
                             "between them; prismLayout() moves nodes apart, keeping the layout's shape")
        if padding and gap < 2 * padding:
            padding = round(gap * 0.45, 2)
        # Graphviz also gives up (every edge straight) when nodes are close for the padding, with
        # more room needed than its docs say: try less padding when nothing bent
        for pad in ([padding, round(padding / 4, 2), 0] if padding and method != "ortho" else [padding]):
            attrs = {"splines": ROUTES[method]}
            if pad is not None:     # 0 too: Graphviz's own default is 3 points
                attrs.update(esep=f"+{float(pad) * PT:g}", sep=f"+{float(pad) * PT * 1.25:g}")
            text = build_dot(s, edges, directed=any(e._directed for e in edges), graph_attrs=attrs, with_pos=True, boxes=True)
            result = parse(run(text, "neato", 2))
            # Graphviz moves the whole drawing to start at the origin: move the routes back by the nodes' shift
            dx, dy = (positions(result, s) - s.pos).mean(0)
            got = {k: [(x - dx, y - dy) for x, y in pts] for k, pts in routes(result, polyline=method != "curved").items()}
            if _bent(got, edges):
                break
        padding = pad
        for e in edges:
            g().set_bends(e, got.get(e._id))
        return len(got), padding

    def live_reroute():
        """After nodes move (a drag ends): route the routed edges again (routeEdges(live=true))."""
        rt = session.view.routing
        if not rt or not rt.get("live") or runner() is None:
            return
        ids = set(rt["edges"])
        # only the routes a move can spoil: edges at a moved node, and routes crossing a moved node's
        # new box (Graphviz routes each edge around the nodes on its own, so the rest stay valid)
        gr = g()
        moved = [gr.node_by_id(i) for i in gr.moved_nodes]
        pad = float(rt["padding"] or 0)
        boxes = [(float(n.x) - pad, float(n.y) - pad, float(n.x) + float(n.width) + pad, float(n.y) + float(n.height) + pad)
                 for n in moved if n is not None]
        movedset = set(gr.moved_nodes)

        def crosses(p, q, box):
            """Does segment p-q meet the box? (Liang-Barsky clipping)"""
            x0, y0, x1, y1 = box
            lo, hi = 0.0, 1.0
            for d, a, b in ((q[0] - p[0], p[0] - x0, x1 - p[0]), (q[1] - p[1], p[1] - y0, y1 - p[1])):
                if d == 0:
                    if a < 0 or b < 0:
                        return False
                    continue
                t0, t1 = sorted((-a / d, b / d))
                lo, hi = max(lo, t0), min(hi, t1)
                if lo > hi:
                    return False
            return True

        def spoilt(e):
            if e._n1._id in movedset or e._n2._id in movedset:
                return True
            mid = lambda n: (float(n.x) + float(n.width) / 2, float(n.y) + float(n.height) / 2)
            pts = [mid(e._n1), *(gr.bends.get(e) or ()), mid(e._n2)]
            return any(crosses(p, q, box) for p, q in zip(pts, pts[1:]) for box in boxes)
        try:
            reroute([e for e in gr._edges_list() if e._id in ids and spoilt(e)], rt["method"], rt["padding"])
        except GuessError:
            pass                    # dropped onto another node: the old routes stay until it moves off
    session._live_reroute = live_reroute
    session.choices["routeEdges.method"] = lambda: list(ROUTES)

    @cmd
    def routeEdges(method="curved", padding=4, edges=None, live=None, force=False):
        """Reroutes edges around the nodes in their way, leaving the nodes where they
        are. Every node is still in the way, and nodes must not overlap
        (prismLayout() moves them apart). A layout, bundleEdges or straightenEdges
        stops live rerouting; straightenEdges() makes the edges straight again.
        g.edges >> routeEdges("ortho") and (dept == 'dept1') >> routeEdges do the
        same as passing edges=.

        Arguments:
            method   "curved" (smooth curves), "ortho" (horizontal and vertical
                     pieces with right-angle turns, as in circuit and architecture
                     diagrams) or "polyline" (straight pieces)
            padding  how far edges keep from nodes (0 or more)
            edges    route only some: edges, or nodes (the edges among them)
                     (default: all edges)
            live     true routes the edges again when you drag a node (default:
                     true under 300 edges)
            force    true routes even very many edges (over 1000, or 3000 for
                     "ortho"), which may take a while"""
        import time
        from .model import Edge, GSet
        if not isinstance(method, str):       # g.edges >> routeEdges("ortho"): what's piped in comes first
            if isinstance(method, Field):
                raise GuessError("routeEdges takes edges or nodes, not a field: g.edges >> routeEdges")
            if isinstance(padding, str):
                method, padding, edges = padding, 4, method
            else:
                method, edges = "curved", method
        method = method.lower()
        if method not in ROUTES:
            raise GuessError('routeEdges: method is "curved", "ortho" or "polyline"')
        if padding is not None and (not isinstance(padding, (int, float)) or padding < 0):
            raise GuessError("routeEdges: padding is a distance, 0 or more")
        chosen = g()._edges_list() if edges is None else _edges_among(edges)
        limit = 3000 if method == "ortho" else 1000      # curves: about 4 s for 600 edges among 400 nodes
        if len(chosen) > limit and not force:
            raise GuessError(f"routing {len(chosen)} edges may take a while; route fewer (edges=…) "
                             f"or say force=true")
        t0 = time.perf_counter()
        n, used = reroute(chosen, method, padding)
        if live is None:
            live = len(g()._edges_list()) < LIVE_LIMIT
        session.view.routing = {"method": method, "padding": padding, "live": bool(live),
                                "edges": [e._id for e in chosen]}
        session.view.changed()
        took = time.perf_counter() - t0
        print(f"routed {n} edge{'s' if n != 1 else ''} in {took:.1f} s"
              + (f"; nodes are close together, so they keep {used:g} apart, not {padding:g}" if padding and used != padding else "")
              + ("; dragging a node routes them again" if live else ""))

    routeEdges.pipe_target = True

    def _edges_among(what):
        from .model import Edge, GSet
        items = list(what) if isinstance(what, (GSet, list, tuple, set, frozenset)) else [what]
        if items and all(isinstance(x, Edge) for x in items):
            return items
        if items and all(isinstance(x, Node) for x in items):
            ids = {n._id for n in items}
            return [e for e in g()._edges_list() if e._n1._id in ids and e._n2._id in ids]
        if not items:
            return []
        raise GuessError("routeEdges takes edges or nodes (the edges among them), e.g. g.edges >> routeEdges")

    @cmd
    def graphvizLayout(engine="dot", **attrs):
        """Lays the graph out with any Graphviz engine. Other keyword arguments
        become Graphviz graph attributes. Pinned (fixed) nodes stay put in neato
        and fdp.

        Arguments:
            engine  "dot", "neato", "fdp", "sfdp", "circo", "twopi", "osage" or
                    "patchwork"

        Example: graphvizLayout("neato", mode="sgd", overlap="prism") or graphvizLayout("dot", rankdir="LR", ranksep=1)"""
        engine = str(engine).lower()
        if engine not in ("dot", "neato", "fdp", "sfdp", "circo", "twopi", "osage", "patchwork"):
            raise GuessError("engine should be dot, neato, fdp, sfdp, circo, twopi, osage or patchwork")
        run_layout(engine, {k: str(v).lower() if isinstance(v, bool) else v for k, v in attrs.items()})

    @cmd
    def dotLayout(rankdir="TB", clusters=None, nodesep=0.25, ranksep=0.5, route=True):
        """Draws the graph in layers with Graphviz's dot: edges point one way,
        crossings are minimized and long edges are routed around nodes as smooth
        bends. Best for hierarchies, dependency and citation graphs.

        Arguments:
            rankdir   which way edges point: "TB" (down), "LR" (left to right),
                      "BT" or "RL"
            clusters  node field whose values' nodes are kept together in a box,
                      e.g. dept (default: none)
            nodesep   space between nodes in a layer, in inches
            ranksep   space between layers, in inches
            route     true routes long edges as smooth bends; false draws them
                      straight"""
        rd = str(rankdir).upper()
        if rd not in ("TB", "LR", "BT", "RL"):
            raise GuessError('rankdir should be "TB", "LR", "BT" or "RL"')
        run_layout("dot", {"rankdir": rd, "nodesep": nodesep, "ranksep": ranksep, "splines": "true"},
                   clusters=cluster_arg(clusters), route=bool(route))

    def sparse_neato(s, lf=None, overlap="prism"):
        """GUESS's sparse stress on snapshot s (each piece, packed), then our PRISM unless
        overlap is "true". lf: an edge field of preferred lengths."""
        from .circolayout import pieces
        from .layouts import _binpack_positions
        from .sparsestress import sparse_stress
        lens = np.ones(len(s.pairs))
        if lf is not None:
            by = {}
            for e in g()._edges_list():
                v = lf.get(e)
                if isinstance(v, (int, float)) and v > 0 and e._n1._id in s.index and e._n2._id in s.index:
                    by[(s.index[e._n1._id], s.index[e._n2._id])] = float(v)
                    by[(s.index[e._n2._id], s.index[e._n1._id])] = float(v)
            lens = np.array([by.get((int(a), int(b)), 1.0) for a, b in s.pairs])
            lens /= np.median(lens)
        lens *= 72 / PT                              # neato's default edge: an inch
        P = s.pos + s.size / 2
        local = np.full(s.n, -1, np.intp)
        for comp in pieces(s.n, s.pairs):
            c = np.asarray(comp, np.intp)
            local[c] = np.arange(len(c))
            inside = (local[s.pairs[:, 0]] >= 0) & (local[s.pairs[:, 1]] >= 0)
            pr = local[s.pairs[inside]]
            P[c] = sparse_stress(len(c), pr[:, 0], pr[:, 1], lens[inside]) if len(c) > 1 else 0.0
            local[c] = -1
        P -= s.size / 2
        if str(overlap).lower() != "true":
            P = prism_pass(s, P)
        keep, s.pos = s.pos, P
        P = _binpack_positions(s, False)
        s.pos = keep
        lay.apply(s, P)

    session._sparse_stress_layout = sparse_neato

    @cmd
    def neatoLayout(mode="major", model="shortpath", field=None, overlap="prism"):
        """Places nodes so their distances on screen follow their distances in the
        graph (stress majorization: the best-quality layout up to a few thousand
        nodes).

        Arguments:
            mode     "major" (stress majorization), "sgd" (faster) or "KK"
                     (Kamada-Kawai)
            model    how graph distance is measured: "shortpath", or "circuit"
                     for resistance distance
            field    an edge field giving each edge's preferred length, e.g. weight
                     (default: all the same)
            overlap  a Graphviz overlap setting: "prism" removes node overlaps
                      afterwards, "true" leaves them (also "false", "scale",
                      "voronoi", "compress")

        Over 1000 nodes, mode "major" with model "shortpath" runs GUESS's sparse
        stress (pivots plus sampled pairs: seconds where Graphviz takes minutes)
        unless a node is pinned."""
        lf = _field_of(field, ("edge",)) if field is not None else None
        s = lay.snap()
        if (s.n > NEATO_SPARSE and str(mode).lower() == "major" and str(model).lower() == "shortpath"
                and not s.fixed.any() and str(overlap).lower() in ("prism", "true", "false")):
            return sparse_neato(s, lf, overlap)
        run_layout("neato", {"mode": mode, "model": model, "overlap": overlap, "sep": "+4"}, len_field=lf)

    @cmd
    def sfdpLayout(overlap="prism", K=None):
        """Graphviz's multilevel force layout: fast on large graphs (thousands to
        tens of thousands of nodes) with good global structure.

        Arguments:
            overlap  a Graphviz overlap setting: "prism" removes node overlaps
                      afterwards, "true" leaves them (also "false", "scale",
                      "voronoi", "compress")
            K        ideal edge length in inches (default: Graphviz's)"""
        run_layout("sfdp", {"overlap": overlap, "K": K, "sep": "+4"})

    @cmd
    def fdpLayout(clusters=None, overlap="prism"):
        """A force layout that can keep clusters together.

        Arguments:
            clusters  node field whose values each get their own box, e.g.
                      louvain_class (default: none)
            overlap   a Graphviz overlap setting: "prism" removes node overlaps
                       afterwards, "true" leaves them (also "false", "scale",
                       "voronoi", "compress")

        Example: fdpLayout(clusters=louvain_class)"""
        run_layout("fdp", {"overlap": overlap, "sep": "+4"}, clusters=cluster_arg(clusters))

    @cmd
    def circoLayout(mindist=0.5, leafRows=1, root=None, oneBlock=False):
        """Puts the biconnected parts of the graph on circles, chained together:
        shows rings and cycles (pathways, loops). Each circle is ordered to cut
        edge crossings. GUESS's own version of Graphviz's circo: it runs without
        Graphviz and on thousands of nodes; graphvizLayout("circo") runs
        Graphviz's.

        Arguments:
            mindist   space between neighbors on a circle, in inches (0.5: edges
                      about as long as frLayout's; Graphviz's own default, 1,
                      spreads the drawing about twice as wide)
            leafRows  rows for a node's leaves (neighbours tied to nothing else):
                      1 puts them all on one arc, as circo does; 2 or 3 stagger
                      big fans of leaves over that many rows, for tighter fans
            root      a node: the circle holding it goes in the middle (default:
                      the biggest circle)
            oneBlock  true puts every node on one circle, ordered to cut
                      crossings, instead of one circle per biconnected part

        Example: circoLayout(leafRows=2)"""
        from .circolayout import circo_positions
        from .layouts import _binpack_positions
        s = lay.snap()
        if s.n == 0:
            return
        gap = float(mindist) * 72 / PT                  # inches to GUESS units
        r0 = _root_index(s, root, "circoLayout")
        big = s.size.max(1)
        P = s.pos + s.size / 2
        local = np.full(s.n, -1, np.intp)
        pairs = s.pairs
        for comp in s.components:
            c = np.asarray(comp, np.intp)
            local[c] = np.arange(len(c))
            inside = (local[pairs[:, 0]] >= 0) & (local[pairs[:, 1]] >= 0)
            here = int(local[r0]) if r0 is not None and local[r0] >= 0 else None
            P[c] = circo_positions(len(c), local[pairs[inside]], big[c], gap, max(1, int(leafRows)), here,
                                   bool(oneBlock))
            local[c] = -1
        keep, s.pos = s.pos, P - s.size / 2
        P = _binpack_positions(s, False)
        s.pos = keep
        lay.apply(s, P)

    def _root_index(s, root, what):
        """Snapshot index of a node given as a node or its name (None: None)."""
        if root is None:
            return None
        node = root if isinstance(root, Node) else g().getNodeByName(str(root))
        if node is None:
            raise GuessError(f"{what}: no node {root!r}")
        return s.index.get(node._id)

    @cmd
    def twopiLayout(root=None, ranksep=1):
        """Places nodes on rings by their distance from a root, each node's
        subtree in its own wedge. Like Graphviz's twopi, but GUESS's own (no
        Graphviz needed): each ring is only as big as its nodes need, so the
        rings stay circles without nodes overlapping; graphvizLayout("twopi")
        runs Graphviz's.

        Edges whose weight is 0 are left out of the rings (as in twopi); a
        piece of the graph they split off is drawn on its own.

        Arguments:
            root     the center node, a node or its name, or a list with one
                     node for each separate piece of the graph (default: the
                     middle of a longest path)
            ranksep  least gap between rings, in inches (default 1); a list
                     gives the gap ring by ring, e.g. [1, 2, 0.5], the last
                     one repeating outward

        Example: twopiLayout(v1)"""
        from .circolayout import pieces, ring_positions
        from .layouts import _binpack_positions
        s = lay.snap()
        if s.n == 0:
            return
        roots = root if isinstance(root, (list, tuple, set)) else ([] if root is None else [root])
        ridx = [_root_index(s, x, "twopiLayout") for x in roots]
        seps = [float(x) for x in (ranksep if isinstance(ranksep, (list, tuple)) else [ranksep])]
        if not seps or min(seps) <= 0:
            raise GuessError("twopiLayout: ranksep should be a positive number or a list of them")
        sep = np.array(seps) * 72 / PT
        big = s.size.max(1)
        P = s.pos + s.size / 2
        # the rings follow edges with a nonzero weight (twopi's weight=0 leaves an edge out)
        keep = (s.src != s.dst) & (s.weight != 0)
        a, b = np.minimum(s.src[keep], s.dst[keep]), np.maximum(s.src[keep], s.dst[keep])
        key = np.unique(a.astype(np.int64) * s.n + b)
        pairs = np.stack([key // s.n, key % s.n], 1).astype(np.intp) if len(key) else np.zeros((0, 2), np.intp)
        comps = pieces(s.n, pairs)
        local = np.full(s.n, -1, np.intp)
        for comp in comps:
            c = np.asarray(comp, np.intp)
            local[c] = np.arange(len(c))
            inside = (local[pairs[:, 0]] >= 0) & (local[pairs[:, 1]] >= 0)
            mine = [int(local[i]) for i in ridx if i is not None and local[i] >= 0]
            P[c] = ring_positions(len(c), local[pairs[inside]], big[c], sep, mine[0] if mine else None)
            local[c] = -1
        keep, s.pos = s.pos, P - s.size / 2
        s.__dict__["components"] = comps      # pack the pieces the rings were drawn in
        P = _binpack_positions(s, False)
        s.pos = keep
        lay.apply(s, P)

    @cmd
    def osageLayout(clusters):
        """Packs each value's nodes into a rectangle and packs the rectangles
        together: a compact overview of the groups.

        Arguments:
            clusters  node field whose values define the groups, e.g. dept

        Example: osageLayout(dept)"""
        run_layout("osage", {"pack": "8"}, clusters=cluster_arg(clusters))

    @cmd
    def prismLayout(method="prism", sep=4):
        """Moves nodes apart until none overlap, keeping the shape of the current
        layout. Works after any layout. "prism" is GUESS's own version of
        Graphviz's PRISM (no Graphviz needed; seconds on 10,000 nodes); the
        other methods run Graphviz's.

        Arguments:
            method  "prism", "voronoi", "scale" (spread evenly), "scalexy",
                    "compress", "vpsc" or "ortho"
            sep     extra margin around nodes, in points"""
        m = str(method).lower()
        if m not in ("prism", "voronoi", "scale", "scalexy", "compress", "vpsc", "ortho"):
            raise GuessError('method should be "prism", "voronoi", "scale", "compress", "vpsc" or "ortho"')
        if m == "prism":                                 # ours: no Graphviz needed
            s = lay.snap()
            if s.n:
                P = prism_pass(s, s.pos.copy(), float(sep))
                free = ~s.fixed
                if free.any():                           # stays where it was
                    P[free] += s.pos[free].mean(0) - P[free].mean(0)
                lay.apply(s, P)
            return
        run_layout("neato", {"overlap": m, "sep": f"+{float(sep):g}"}, with_pos=True, nop=1, align=True)

