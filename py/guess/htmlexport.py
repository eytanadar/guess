"""exportHTML() and exportEmbed(): the graph in a web page without Python.

The viewer is one dependency-free script (SCRIPT) that defines a
<guess-graph> element: pan, zoom, search, hover tooltips, click for a node's
neighbors and fields, legend entries that hide and show their color, sliders
on numeric fields, and saved states played back as animation. exportHTML
inlines it with the data into one page; exportEmbed writes the data as JSON
plus guess-view.js, for pages with several graphs or their own layout.
"""
import html
import json
import os

from . import colors

from .model import GuessError, note

# fields left out of the tooltip: they are drawn, not read
_PLUMBING = {"x", "y", "visible", "color", "strokecolor", "strokewidth", "labelcolor", "fixed", "style", "width", "height", "degree",
             "image", "label", "labelvisible", "labelsize", "labelpos", "labelrotation", "labelzoom", "minzoom", "maxzoom", "node1", "node2", "source",
             "destination", "directed", "edgemark", "markat", "marksize", "markcolor"}


def _jsonable(v):
    if v is None or isinstance(v, (bool, int, str)):
        return v
    if isinstance(v, float):
        return v if v == v and v not in (float("inf"), float("-inf")) else None
    return str(v)


def _slider_specs(g, sliders):
    """[(field, kind)] for slider field names: node fields first, then edge fields."""
    out = []
    for name in sliders or ():
        for kind, schema in (("n", g.node_schema), ("e", g.edge_schema)):
            f = schema.get(str(name))
            if f is not None:
                if f.type not in ("INTEGER", "DOUBLE"):
                    raise GuessError(f"a slider needs a number field; {name} holds {f.type}")
                out.append((f.name, kind))
                break
        else:
            raise GuessError(f"no node or edge field named {name!r} for a slider")
    return out


def _state_values(g, snap, nodes, edges):
    """One saved state as the viewer animates it: per node [x, y, w, h, color, alpha,
    visible] and per edge [color, alpha, width, visible], None where it is absent."""
    nd, ed = g.node_schema, g.edge_schema

    def node(vals):
        def val(k):
            return vals.get(k, nd[k].default)
        c, a = colors.to_rgba_int(val("color"), (100, 149, 237, 255))
        return [val("x"), val("y"), val("width"), val("height"), c, a, 1 if val("visible") else 0]

    def edge(vals):
        def val(k):
            return vals.get(k, ed[k].default)
        c, a = colors.to_rgba_int(val("color"), (252, 216, 112, 255))
        return [c, a, val("width"), 1 if val("visible") else 0]

    return {"n": [node(snap.nodes[n]) if n in snap.nodes else None for n in nodes],
            "e": [edge(snap.edges[e]) if e in snap.edges else None for e in edges]}


def page_data(session, visible_only=True, fields=True, states=None, sliders=None, title=None):
    """The viewer's data: node and edge records as the renderer gets them, plus
    each element's data fields for the tooltip, legends, images, slider ranges
    and saved states (a list of names, or True for all of them)."""
    g = session.graph
    if states is True:
        states = list(getattr(g, "states", {}))
    states = [states] if isinstance(states, (str, int, float)) else list(states or ())
    specs = _slider_specs(g, sliders)
    if states:
        visible_only = False          # an element hidden now may appear in a state
    nodes, edges, nobj, eobj = [], [], [], []
    undirected = not any(e._directed for e in g._edges_list())
    nf = [n for n in g.node_schema if n not in _PLUMBING and not (undirected and n in ("indegree", "outdegree"))] if fields else []
    ef = [n for n in g.edge_schema if n not in _PLUMBING] if fields else []
    nf += [f for f, k in specs if k == "n" and f not in nf]
    ef += [f for f, k in specs if k == "e" and f not in ef]
    keep = set()
    for n in g._nodes_list():
        r = session.node_record(n)
        if visible_only and not r["v"]:
            continue
        keep.add(n._id)
        r["f"] = {k: _jsonable(g.node_schema[k].out(n)) for k in nf}
        nodes.append(r)
        nobj.append(n)
    for e in g._edges_list():
        r = session.edge_record(e)
        if r["s"] not in keep or r["t"] not in keep or (visible_only and not r["v"]):
            continue
        r["n"] = repr(e)
        r["f"] = {k: _jsonable(g.edge_schema[k].out(e)) for k in ef}
        edges.append(r)
        eobj.append(e)
    images = {}
    if any(r.get("img") for r in nodes):
        from .visuals import image_url
        for source, key in session._images.items():
            images[key] = image_url(source)
    legends = []
    for lg in session.view.legends.values():
        rec = lg.record()
        legends.append({"entries": [{"k": x.get("k"), "c": x.get("c"), "t": x.get("t")}
                                    for x in rec.get("entries", []) if not x.get("more")]})
    bg = session.view.background
    if bg is not None:
        bg = colors.to_rgba_int(bg, (255, 255, 255, 255))[0]
    hulls = []
    for h in session.view.hulls.values():
        rec = h.record()
        members = [i for i in rec["nodes"] if i in keep]
        if h._look.get("visible", True) and members:
            hulls.append({k: v for k, v in dict(rec, nodes=members).items() if k in ("nodes", "c", "a", "sc", "sa", "pad", "lb", "lc")})
    out = {"nodes": nodes, "edges": edges, "images": images, "legends": legends, "hulls": hulls, "background": bg,
           "curvature": session.view.curvature, "directed": session.view.directed}
    used = {r["mk"] for r in edges if "mk" in r}
    if used:            # the glyphs, from the TikZ table (the page draws them as the app does)
        from .tikz import _MARKS
        out["marks"] = {k: _MARKS[k] for k in used if k in _MARKS}
    if title:
        out["title"] = str(title)
    if specs:
        rng = []
        for f, k in specs:
            vals = [r["f"][f] for r in (nodes if k == "n" else edges) if isinstance(r["f"][f], (int, float))]
            rng.append({"field": f, "kind": k, "min": min(vals, default=0), "max": max(vals, default=0),
                        "int": all(isinstance(v, int) for v in vals)})
        out["sliders"] = rng
    if states:
        out["states"] = [{"name": str(st), **_state_values(g, g.state_lookup(st), nobj, eobj)} for st in states]
    return out


def _blob(data):
    return json.dumps(data, separators=(",", ":")).replace("</", "<\\/")


def render(data, title):
    """One standalone page: the viewer script and the data, filling the window."""
    data = dict(data, title=data.get("title", title))
    return "".join([PAGE_HEAD.replace("__TITLE__", html.escape(title)),
                    '<guess-graph fullpage><script id="data" type="application/json">', _blob(data),
                    "</script></guess-graph>\n<script>\n", SCRIPT, "</script>\n</body>\n</html>\n"])


def install(session):
    from .persist import _write_and_offer

    def _data(title, hidden, fields, states, sliders):
        g = session.graph
        if not g._nodes:
            raise GuessError("the graph is empty: nothing to export")
        return page_data(session, visible_only=not hidden, fields=bool(fields), states=states,
                         sliders=sliders, title=title)

    def exportHTML(filename="graph.html", title=None, hidden=False, fields=True, states=None, sliders=None, bom=False):
        """Writes the graph as one self-contained web page: open it in any browser, from disk or a web server, with nothing
        else to install. It shows the graph as drawn here (colors, sizes,
        shapes, labels, legends, images) and lets the reader pan and zoom,
        search by name, hover for a node's fields, click to see its neighbors
        and click a legend entry to hide or show that color.

        Arguments:
            filename  the page's file name
            title     the page's title (default: the graph's name, else "Graph")
            hidden    true includes hidden nodes and edges
            fields    false leaves the data fields out (a smaller, more private
                      page)
            states    a list of states saved with saveState, e.g. [1999, 2000],
                      or true for every saved state: adds a player that
                      animates between them (positions, sizes, colors and
                      which elements are visible)
            sliders   a list of number fields, e.g. ["degree", "weight"]: adds
                      a slider per field that hides nodes or edges below it
            bom       true starts the file with a UTF-8 byte-order mark (Excel needs one to
                      read accented or non-Latin text; default false)

        Example: exportHTML("graph.html", sliders=["degree"])"""
        name = title or getattr(session.graph, "name", None) or "Graph"
        text = render(_data(str(name), hidden, fields, states, sliders), str(name))
        _write_and_offer(session, str(filename), text, ".html", bom=bom)
        n = sum(1 for _ in session.graph._nodes_list())
        note(f"wrote {filename}: a standalone page of {n} nodes")

    def exportEmbed(filename="graph.json", title=None, hidden=False, fields=True, states=None, sliders=None,
                    script=True, bom=False):
        """Writes the graph for embedding in your own web page: the data as JSON
        and, next to it, guess-view.js. The element does everything
        exportHTML's page does, and several can share a page.

        Arguments:
            filename  the JSON file's name
            title     a title shown above the graph (default: none)
            hidden    true includes hidden nodes and edges
            fields    false leaves the data fields out (a smaller, more private
                      page)
            states    a list of states saved with saveState, e.g. [1999, 2000],
                      or true for every saved state: adds a player that
                      animates between them (positions, sizes, colors and
                      which elements are visible)
            sliders   a list of number fields, e.g. ["degree", "weight"]: adds
                      a slider per field that hides nodes or edges below it
            script    false skips writing guess-view.js, when you already have it
            bom       true starts the file with a UTF-8 byte-order mark (Excel needs one to
                      read accented or non-Latin text; default false)

        In the page:
            <script src="guess-view.js"></script>
            <guess-graph src="graph.json" style="height:500px"></guess-graph>
        From the page's own script: el.select("bob"), el.highlight(["bob",
        "alice"]) (null clears), el.zoomTo(["bob", "alice"]) (center and zoom on
        them), el.fit(), el.camera / el.setCamera({x, y, zoom}), el.showState(2);
        the element fires "nodeselect" and "nodehover" events (event.detail has
        the node's name, label and fields, or is null).

        Example: exportEmbed("graph.json")"""
        filename = str(filename)
        _write_and_offer(session, filename, _blob(_data(title, hidden, fields, states, sliders)), ".json", bom=bom)
        if script:
            _write_and_offer(session, os.path.join(os.path.dirname(filename), "guess-view.js"), SCRIPT, bom=bom)
        print(f"wrote {filename}" + (" and guess-view.js" if script else "") + ". In your page:\n"
              f'  <script src="guess-view.js"></script>\n'
              f'  <guess-graph src="{os.path.basename(filename)}" style="height:500px"></guess-graph>')

    session.register_command("exportHTML", exportHTML)
    session.register_command("exportEmbed", exportEmbed)


PAGE_HEAD = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="generator" content="GUESS exportHTML">
<title>__TITLE__</title>
<style>html, body { margin: 0; height: 100%; overflow: hidden; }</style>
</head>
<body>
"""

# The <guess-graph> element (guess-view.js). Data comes from a child
# <script type="application/json">, the src= attribute (a URL) or el.data = {...}.
SCRIPT = r"""/* guess-view.js: the <guess-graph> element, written by GUESS (exportEmbed / exportHTML). No dependencies. */
(() => {
"use strict";
if (customElements.get("guess-graph")) return;
const CSS = `
:host { --bg: #ffffff; --fg: #1d1d1f; --muted: #6b6b70; --panel: rgba(255,255,255,0.94); --border: #d8d8dc; --hl: #ff1f6b;
  display: block; position: relative; height: 480px; overflow: hidden; background: var(--bg); color: var(--fg);
  font: 14px/1.4 system-ui, -apple-system, "Segoe UI", sans-serif; outline: none; }
@media (prefers-color-scheme: dark) {
  :host { --bg: #18181b; --fg: #ececf0; --muted: #a0a0a8; --panel: rgba(32,32,36,0.94); --border: #3a3a40; }
}
:host([fullpage]) { position: fixed; inset: 0; height: auto; }
* { box-sizing: border-box; }
canvas { display: block; width: 100%; height: 100%; touch-action: none; cursor: grab; }
canvas.dragging { cursor: grabbing; }
.bar { position: absolute; top: 12px; left: 12px; right: 12px; display: flex; gap: 8px; align-items: center; pointer-events: none; }
.bar > * { pointer-events: auto; }
h1 { font-size: 15px; margin: 0; padding: 6px 10px; background: var(--panel); border: 1px solid var(--border); border-radius: 8px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 40%; }
h1:empty { display: none; }
input[type=search] { font: inherit; color: inherit; background: var(--panel); border: 1px solid var(--border); border-radius: 8px; padding: 6px 10px; width: min(260px, 50%); }
button { font: inherit; color: inherit; background: var(--panel); border: 1px solid var(--border); border-radius: 8px; padding: 4px 10px; cursor: pointer; }
.tip, .info, .side, .states { position: absolute; background: var(--panel); border: 1px solid var(--border); border-radius: 8px; padding: 8px 10px; font-size: 12.5px; }
.tip { pointer-events: none; max-width: 320px; display: none; z-index: 2; }
.info { right: 12px; top: 60px; width: min(300px, calc(100% - 24px)); max-height: calc(100% - 140px); overflow: auto; display: none; }
.side { left: 12px; bottom: 12px; max-height: 45%; max-width: 45%; overflow: auto; display: none; }
.states { left: 12px; right: 12px; bottom: 12px; display: none; align-items: center; gap: 6px; white-space: nowrap; }
.states input { flex: 1; min-width: 60px; }
.states span { max-width: 40%; overflow: hidden; text-overflow: ellipsis; }
.t { font-weight: 600; margin-bottom: 4px; }
.row { display: flex; gap: 6px; } .row b { font-weight: 500; color: var(--muted); }
.sw { display: inline-block; width: 11px; height: 11px; border-radius: 50%; margin-right: 6px; vertical-align: -1px; }
.le { cursor: pointer; user-select: none; } .le.off { opacity: .4; text-decoration: line-through; }
.sl { display: grid; grid-template-columns: auto 1fr auto; gap: 6px; align-items: center; margin-top: 4px; }
.sl b { font-weight: 500; color: var(--muted); white-space: nowrap; } .sl span { min-width: 3em; text-align: right; font-variant-numeric: tabular-nums; }
.legend + .sliders:not(:empty) { margin-top: 8px; }
.info a { color: inherit; cursor: pointer; text-decoration: underline; text-decoration-color: var(--border); }
.info .x { position: absolute; top: 4px; right: 4px; border: 0; background: none; padding: 2px 8px; font-size: 16px; line-height: 1; color: var(--muted); }
.ctl[aria-pressed=true] { opacity: .6; }
.foot { position: absolute; right: 12px; bottom: 10px; font-size: 11px; color: var(--muted); pointer-events: none; }
`;
const hex = (c, a = 1) => `rgba(${(c >> 16) & 255},${(c >> 8) & 255},${c & 255},${a})`;
const lerp = (a, b, t) => a + (b - a) * t;
const mixc = (p, q, t) => { if (p === q) return p; let o = 0; for (const s of [16, 8, 0]) o |= Math.round(lerp((p >> s) & 255, (q >> s) & 255, t)) << s; return o; };
const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const dark = () => matchMedia("(prefers-color-scheme: dark)").matches;

function mount(host, root, D) {
  const $ = s => root.querySelector(s);
  const cv = $("canvas"), ctx = cv.getContext("2d"), tip = $(".tip"), info = $(".info");
  const full = host.hasAttribute("fullpage");
  $("h1").textContent = D.title || "";
  const byId = new Map(D.nodes.map(n => [n.i, n]));
  const adj = new Map(D.nodes.map(n => [n.i, []]));
  for (const e of D.edges) { adj.get(e.s)?.push(e); if (e.t !== e.s) adj.get(e.t)?.push(e); }
  // va: how visible (0..1) a state makes an element; without states everything exported is drawn
  for (const x of [...D.nodes, ...D.edges]) x.va = D.states ? (x.v ? 1 : 0) : 1;
  const imgs = {};
  for (const [k, url] of Object.entries(D.images || {})) { const im = new Image(); im.onload = () => draw(); im.src = url; imgs[k] = im; }
  let view = { x: 0, y: 0, k: 1 }, W = 0, H = 0, dpr = 1;
  let hover = null, focus = null, marked = null;

  // ---- filters: legend entries switched off, slider thresholds
  const off = new Set(), cut = {};
  const keyOf = (k, c) => (k === "e" ? "e" : "n") + c;
  const passes = (x, kind) => {
    if (off.has(keyOf(kind, x.c))) return false;
    for (const s of D.sliders || []) {
      if (s.kind !== kind || cut[s.field] == null || cut[s.field] <= s.min) continue;
      const v = x.f && x.f[s.field];
      if (typeof v !== "number" || v < cut[s.field]) return false;
    }
    return true;
  };
  // semantic zoom: Z is the zoom relative to the whole graph fitted; zf how much of an element shows at it (fading over 15% past minzoom / maxzoom)
  let Z = 1;
  const zf = x => {
    let f = 1;
    if (x.zn) f = Math.min(f, Math.max(0, Math.min(1, (Z - x.zn / 1.15) / (x.zn - x.zn / 1.15))));
    if (x.zx) f = Math.min(f, Math.max(0, Math.min(1, (x.zx * 1.15 - Z) / (x.zx * .15))));
    return f;
  };
  const shown = n => n.va * zf(n) > 0.01 && n.ok !== false;
  const edgeShown = e => { const a = byId.get(e.s), b = byId.get(e.t); return a && b && shown(a) && shown(b) && e.va * zf(e) > 0.01 && e.ok !== false; };
  function filter() {
    for (const n of D.nodes) n.ok = passes(n, "n");
    for (const e of D.edges) e.ok = passes(e, "e");
  }

  function resize() {
    dpr = window.devicePixelRatio || 1; W = host.clientWidth; H = host.clientHeight;
    cv.width = Math.max(1, W * dpr); cv.height = Math.max(1, H * dpr); draw();
  }
  /** The view that shows these nodes (all shown nodes when none are given). */
  function frame(list) {
    const ns = list && list.length ? list : D.nodes.filter(shown);
    if (!ns.length || !W) return null;
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (const n of ns) { x0 = Math.min(x0, n.x); y0 = Math.min(y0, n.y); x1 = Math.max(x1, n.x + n.w); y1 = Math.max(y1, n.y + n.h); }
    // keep clear of the search bar at the top and the state player at the bottom
    const pad = Math.min(40, W / 10, H / 10), top = Math.min(56, H / 6), bot = (D.states || []).length ? Math.min(64, H / 6) : 0;
    const k = Math.min((W - 2 * pad) / Math.max(x1 - x0, 1), (H - 2 * pad - top - bot) / Math.max(y1 - y0, 1), list && list.length < 3 ? 4 : 50);
    return { k, x: W / 2 - k * (x0 + x1) / 2, y: (H + top - bot) / 2 - k * (y0 + y1) / 2 };
  }
  // camera moves glide: the graph point at the center moves in a line while the zoom changes geometrically
  let camAnim = 0;
  function moveTo(target, ms = 0) {
    cancelAnimationFrame(camAnim);
    if (!target) return;
    if (!(ms > 0) || !W) { view = target; draw(); return; }
    const from = { ...view }, t0 = performance.now();
    const c0 = [(W / 2 - from.x) / from.k, (H / 2 - from.y) / from.k], c1 = [(W / 2 - target.x) / target.k, (H / 2 - target.y) / target.k];
    const step = now => {
      const t = Math.min(1, (now - t0) / ms), u = t * t * (3 - 2 * t);
      const k = from.k * Math.pow(target.k / from.k, u), cx = lerp(c0[0], c1[0], u), cy = lerp(c0[1], c1[1], u);
      view = { k, x: W / 2 - k * cx, y: H / 2 - k * cy }; draw();
      if (t < 1) camAnim = requestAnimationFrame(step);
    };
    camAnim = requestAnimationFrame(step);
  }
  const fit = (list, ms = 0) => moveTo(frame(list), ms);
  const sx = x => x * view.k + view.x, sy = y => y * view.k + view.y;
  function poly(n) {
    const { x, y, w, h } = n, cx = x + w / 2, cy = y + h / 2, s = n.s;
    if (s >= 103 && s <= 164) { const k = s - 100, o = []; for (let i = 0; i < k; i++) { const t = -Math.PI / 2 + i * 2 * Math.PI / k; o.push(cx + w / 2 * Math.cos(t), cy + h / 2 * Math.sin(t)); } return o; }
    switch (s) {
      case 11: return [cx, y, x + w, y + h, x, y + h];
      case 12: return [cx, y, x + w, cy, cx, y + h, x, cy];
      case 13: return [x + w * .25, y, x + w * .75, y, x + w, cy, x + w * .75, y + h, x + w * .25, y + h, x, cy];
      case 14: { const kx = w * .29, ky = h * .29; return [x + kx, y, x + w - kx, y, x + w, y + ky, x + w, y + h - ky, x + w - kx, y + h, x + kx, y + h, x, y + h - ky, x, y + ky]; }
    }
    return null;
  }
  function shapePath(n) {
    ctx.beginPath();
    const p = poly(n);
    if (p) { ctx.moveTo(p[0], p[1]); for (let i = 2; i < p.length; i += 2) ctx.lineTo(p[i], p[i + 1]); ctx.closePath(); }
    else if (n.s === 2 || n.s === 5 || n.s === 9) ctx.ellipse(n.x + n.w / 2, n.y + n.h / 2, n.w / 2, n.h / 2, 0, 0, Math.PI * 2);
    else if ((n.s === 3 || n.s === 6 || n.s === 10) && ctx.roundRect) ctx.roundRect(n.x, n.y, n.w, n.h, Math.min(n.w, n.h) * .25);
    else ctx.rect(n.x, n.y, n.w, n.h);
  }
  const outline = (n, alpha, px) => { ctx.strokeStyle = n.sc >= 0 ? hex(n.sc, alpha) : `rgba(0,0,0,${.35 * alpha})`; ctx.lineWidth = 1.5 * px; ctx.stroke(); };
  // a pie or a collapsed group's representation: its shape, the marks (grouprep.Glyph), the outline
  function drawGlyph(n, alpha, bg, px) {
    const box = n.gl.s === undefined ? n : { ...n, s: n.gl.s };
    if (!n.gl.b) { shapePath(box); ctx.fillStyle = n.gl.f === 0 ? bg : hex(n.c, alpha); ctx.fill(); }
    const u = Math.min(n.w, n.h), X = x => n.x + x * n.w, Y = y => n.y + y * n.h, cx = n.x + n.w / 2, cy = n.y + n.h / 2;
    for (const m of n.gl.m) {
      ctx.beginPath();
      if (m[0] === "w") {
        const r = u / 2, a0 = m[1] * 2 * Math.PI - Math.PI / 2, a1 = m[2] * 2 * Math.PI - Math.PI / 2;
        if (m[4] > 0) { ctx.arc(cx, cy, r, a0, a1); ctx.arc(cx, cy, r * m[4], a1, a0, true); ctx.closePath(); }
        else { ctx.moveTo(cx, cy); ctx.arc(cx, cy, r, a0, a1); ctx.closePath(); }
        ctx.fillStyle = hex(m[3], alpha); ctx.fill();
      } else if (m[0] === "r") { ctx.rect(X(m[1]), Y(m[2]), m[3] * n.w, m[4] * n.h); ctx.fillStyle = hex(m[5], alpha); ctx.fill(); }
      else if (m[0] === "l") { ctx.moveTo(X(m[1]), Y(m[2])); ctx.lineTo(X(m[3]), Y(m[4])); ctx.strokeStyle = hex(m[5], alpha); ctx.lineWidth = m[6] * u; ctx.stroke(); }
      else if (m[0] === "c") { ctx.arc(X(m[1]), Y(m[2]), m[3] * u, 0, Math.PI * 2); ctx.fillStyle = hex(m[4], alpha); ctx.fill(); }
      else if (m[0] === "p") {
        m[1].forEach((v, k) => { if (k % 2) (k === 1 ? ctx.moveTo : ctx.lineTo).call(ctx, X(m[1][k - 1]), Y(v)); });
        ctx.closePath(); ctx.globalAlpha = alpha; ctx.fillStyle = bg; ctx.fill(); ctx.globalAlpha = 1;   // the canvas first: edges don't show through
        ctx.fillStyle = hex(m[2], alpha * m[3]); ctx.fill();
        ctx.strokeStyle = hex(m[2], Math.min(1, alpha * (m[3] + .4))); ctx.lineWidth = px; ctx.stroke();
      }
    }
    if (!n.gl.b) { shapePath(box); outline(n, alpha, px); }
  }
  // NodeTrix: the grid, a filled cell per edge, the members' names (rows left, columns above)
  function drawMatrix(n, alpha, bg, px) {
    const o = n.mx.o, k = o.length || 1, cw = n.w / k, ch = n.h / k;
    ctx.fillStyle = bg; ctx.fillRect(n.x, n.y, n.w, n.h);
    ctx.beginPath();
    for (let i = 1; i < k; i++) { ctx.moveTo(n.x, n.y + i * ch); ctx.lineTo(n.x + n.w, n.y + i * ch); ctx.moveTo(n.x + i * cw, n.y); ctx.lineTo(n.x + i * cw, n.y + n.h); }
    ctx.strokeStyle = hex(n.c, alpha * .3); ctx.lineWidth = Math.min(cw, ch) * .04; ctx.stroke();
    ctx.fillStyle = hex(n.c, alpha);
    for (let q = 0; q + 1 < n.mx.c.length; q += 2) ctx.fillRect(n.x + n.mx.c[q + 1] * cw, n.y + n.mx.c[q] * ch, cw, ch);
    ctx.beginPath(); ctx.rect(n.x, n.y, n.w, n.h); outline(n, alpha, px);
    ctx.save(); ctx.font = `${Math.min(cw, ch) * .8}px sans-serif`; ctx.fillStyle = getComputedStyle(host).color; ctx.globalAlpha = alpha; ctx.textBaseline = "middle";
    o.forEach((name, i) => {
      ctx.textAlign = "right"; ctx.fillText(name, n.x - 2, n.y + (i + .5) * ch);
      ctx.save(); ctx.translate(n.x + (i + .5) * cw, n.y - 2); ctx.rotate(-Math.PI / 2); ctx.textAlign = "left"; ctx.fillText(name, 0, 0); ctx.restore();
    });
    ctx.restore();
  }
  const center = n => [n.x + n.w / 2, n.y + n.h / 2];
  // NodeTrix: where an edge meets member k's row (left or right) or column (top or bottom), whichever faces (ox, oy); and that side's direction
  function port(n, k, ox, oy) {
    const size = n.mx.o.length || 1, dx = ox - (n.x + n.w / 2), dy = oy - (n.y + n.h / 2);
    if (Math.abs(dx) * n.h >= Math.abs(dy) * n.w) return [dx > 0 ? n.x + n.w : n.x, n.y + (k + .5) * n.h / size, dx > 0 ? 1 : -1, 0];
    return [n.x + (k + .5) * n.w / size, dy > 0 ? n.y + n.h : n.y, 0, dy > 0 ? 1 : -1];
  }
  // a hull: the convex hull of its shown members' corners, pushed out by its padding
  function drawHull(h, px) {
    let pts = [];
    for (const i of h.nodes) { const n = byId.get(i); if (n && shown(n)) pts.push([n.x, n.y], [n.x + n.w, n.y], [n.x, n.y + n.h], [n.x + n.w, n.y + n.h]); }
    if (!pts.length) return;
    pts.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
    const lo = [], up = [];
    for (const p of pts) { while (lo.length > 1 && cross(lo[lo.length - 2], lo[lo.length - 1], p) <= 0) lo.pop(); lo.push(p); }
    for (const p of pts.reverse()) { while (up.length > 1 && cross(up[up.length - 2], up[up.length - 1], p) <= 0) up.pop(); up.push(p); }
    pts = lo.slice(0, -1).concat(up.slice(0, -1));
    const cx = pts.reduce((s, p) => s + p[0], 0) / pts.length, cy = pts.reduce((s, p) => s + p[1], 0) / pts.length, pad = h.pad ?? 6;
    pts = pts.map(([x, y]) => { const d = Math.hypot(x - cx, y - cy) || 1; return [x + (x - cx) / d * pad, y + (y - cy) / d * pad]; });
    ctx.beginPath(); pts.forEach(([x, y], i) => i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)); ctx.closePath();
    ctx.lineJoin = "round"; ctx.fillStyle = hex(h.c, h.a); ctx.fill();
    ctx.strokeStyle = h.sc != null ? hex(h.sc, h.sa ?? 1) : hex(h.c, Math.min(1, h.a * 2)); ctx.lineWidth = 1.2 * px; ctx.stroke();
    if (h.lb) {
      const top = pts.reduce((a, b) => (b[1] < a[1] ? b : a));
      ctx.fillStyle = h.lc != null ? hex(h.lc) : hex(h.c, 1); ctx.font = `600 ${12 * px}px system-ui, sans-serif`;
      ctx.textAlign = "center"; ctx.fillText(h.lb, top[0], top[1] - 4 * px); ctx.textAlign = "start";
    }
  }
  function lit() {
    const t = focus ?? hover;
    if (t == null) return marked;
    const s = new Set([t]), es = new Set();
    for (const e of adj.get(t) || []) if (edgeShown(e)) { s.add(e.s); s.add(e.t); es.add(e); }
    return { nodes: s, edges: es };
  }
  function draw() {
    if (!W) return;
    filter();
    const home = frame(D.nodes);
    Z = home ? view.k / home.k : 1;
    const bg = D.background != null ? hex(D.background) : getComputedStyle(host).backgroundColor;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.fillStyle = bg; ctx.fillRect(0, 0, W, H);
    ctx.setTransform(dpr * view.k, 0, 0, dpr * view.k, dpr * view.x, dpr * view.y);
    const L = lit(), px = 1 / view.k;
    for (const h of D.hulls || []) drawHull(h, px);
    for (const e of D.edges) {
      if (!edgeShown(e)) continue;
      const a = byId.get(e.s), b = byId.get(e.t);
      const on = !L || L.edges.has(e), fade = Math.min(a.va * zf(a), b.va * zf(b), e.va * zf(e));
      const [ax, ay] = center(a), [bx, by] = center(b);
      ctx.strokeStyle = on && L ? (dark() ? "#ffd1e0" : "#c2185b") : hex(e.c, e.a * fade * (on ? 1 : .12));
      ctx.lineWidth = Math.max(e.w, .6 * px);
      if (a !== b && ((e.pa !== undefined && a.mx) || (e.pb !== undefined && b.mx))) {
        // as in the app: leave the matrix square to its side, then curve to the other end
        const [x1, y1, u1, v1] = e.pa !== undefined && a.mx ? port(a, e.pa, bx, by) : [ax, ay, 0, 0];
        const [x2, y2, u2, v2] = e.pb !== undefined && b.mx ? port(b, e.pb, ax, ay) : [bx, by, 0, 0];
        const d = Math.hypot(x2 - x1, y2 - y1) * .35;
        ctx.beginPath(); ctx.moveTo(x1, y1); ctx.bezierCurveTo(x1 + u1 * d, y1 + v1 * d, x2 + u2 * d, y2 + v2 * d, x2, y2); ctx.stroke();
        continue;
      }
      if (e.d && a !== b && D.directed !== "arrow" && !(e.b && e.b.length) && !(D.curvature > 0)) {
        // directed edges as in the app: tapered (wide at the source, a point at the target) or dark to light
        const len = Math.hypot(bx - ax, by - ay) || 1, nx = -(by - ay) / len, ny = (bx - ax) / len;
        if (D.directed === "fade") {
          const gr = ctx.createLinearGradient(ax, ay, bx, by);
          gr.addColorStop(0, ctx.strokeStyle); gr.addColorStop(1, dark() ? "rgba(255,255,255,.08)" : "rgba(255,255,255,.9)");
          ctx.strokeStyle = gr; ctx.lineWidth = Math.max(e.w, 1.5); ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(bx, by); ctx.stroke();
        } else {
          const h = Math.max(e.w * 2.4, 3) / 2;
          ctx.fillStyle = ctx.strokeStyle; ctx.beginPath();
          ctx.moveTo(ax + nx * h, ay + ny * h); ctx.lineTo(bx, by); ctx.lineTo(ax - nx * h, ay - ny * h); ctx.fill();
        }
        continue;
      }
      ctx.beginPath(); ctx.moveTo(ax, ay);
      if (e.b && e.b.length) for (let i = 0; i < e.b.length; i += 2) ctx.lineTo(e.b[i], e.b[i + 1]);
      if (a === b) { const r = Math.max(a.w, a.h) * .6; ctx.moveTo(ax + r, a.y - r * .6); ctx.arc(ax, a.y - r * .6, r, 0, Math.PI * 2); }
      else if (e.k && !(e.b && e.b.length)) {
        // a circular-ish arc leaving each end at angle k from the chord (the app's arc field)
        const t = Math.tan(Math.min(Math.abs(e.k), 1.4)) / 2 * (e.k < 0 ? 1 : -1);
        ctx.quadraticCurveTo((ax + bx) / 2 + (by - ay) * t, (ay + by) / 2 - (bx - ax) * t, bx, by);
      } else if (D.curvature > 0 && !(e.b && e.b.length)) {
        const mx = (ax + bx) / 2, my = (ay + by) / 2, dx = bx - ax, dy = by - ay;
        ctx.quadraticCurveTo(mx + dy * D.curvature * .5, my - dx * D.curvature * .5, bx, by);
      } else ctx.lineTo(bx, by);
      ctx.stroke();
      if (e.d && a !== b) {
        const fx = e.b && e.b.length ? e.b[e.b.length - 2] : ax, fy = e.b && e.b.length ? e.b[e.b.length - 1] : ay;
        const len = Math.hypot(bx - fx, by - fy) || 1, ux = (bx - fx) / len, uy = (by - fy) / len;
        const r = Math.min(b.w, b.h) / 2, tx = bx - ux * r, ty = by - uy * r, s = Math.max(6, e.w * 3), hw = s * .45;
        ctx.fillStyle = ctx.strokeStyle; ctx.beginPath();
        ctx.moveTo(tx, ty); ctx.lineTo(tx - ux * s - uy * hw, ty - uy * s + ux * hw); ctx.lineTo(tx - ux * s + uy * hw, ty - uy * s - ux * hw); ctx.fill();
      }
    }
    for (const e of D.marks ? D.edges : []) {
      // edgemark: a glyph at markat along the edge (straight or bent; curves use the chord), clear of the ends
      if (!e.mk || !edgeShown(e) || !D.marks[e.mk]) continue;
      const a = byId.get(e.s), b = byId.get(e.t), [ax, ay] = center(a), [bx, by] = center(b);
      const on = !L || L.edges.has(e), fade = Math.min(a.va * zf(a), b.va * zf(b), e.va * zf(e));
      const h = Math.max(4, e.w * 2) * (e.mz ?? 1), lw = Math.max(1.2, e.w * .9);
      let x, y, ux = 1, uy = 0;
      if (a === b) { const r = Math.max(a.w, a.h) * .6; x = ax; y = a.y - r * 1.6; }
      else {
        const p = [ax, ay, ...(e.b || []), bx, by], seg = [];
        let tot = 0;
        for (let i = 0; i + 3 < p.length; i += 2) { const l = Math.hypot(p[i + 2] - p[i], p[i + 3] - p[i + 1]); seg.push(l); tot += l; }
        const s0 = Math.max(a.w, a.h) / 2 + h, s1 = Math.max(b.w, b.h) / 2 + h + (e.d ? Math.max(8, e.w * 4) : 0);
        let want = Math.min(Math.max((e.mt ?? .5) * tot, Math.min(s0, tot / 2)), Math.max(tot - s1, tot / 2)), i = 0;
        while (i < seg.length - 1 && want > seg[i]) want -= seg[i++];
        const dx = p[2 * i + 2] - p[2 * i], dy = p[2 * i + 3] - p[2 * i + 1], f = seg[i] ? Math.min(want / seg[i], 1) : 0;
        x = p[2 * i] + dx * f; y = p[2 * i + 1] + dy * f;
        if (seg[i]) { ux = dx / seg[i]; uy = dy / seg[i]; }
      }
      const col = hex(e.mc ?? e.c, fade * (on ? 1 : .12));
      ctx.save(); ctx.setTransform(dpr * view.k * ux, dpr * view.k * uy, -dpr * view.k * uy, dpr * view.k * ux, dpr * (view.x + view.k * x), dpr * (view.y + view.k * y));
      ctx.lineWidth = lw; ctx.lineCap = ctx.lineJoin = "round";
      for (const [op, arg] of D.marks[e.mk]) {
        ctx.beginPath();
        if (op === "dot" || op === "ring") ctx.arc(0, 0, arg * h, 0, Math.PI * 2);
        else arg.forEach(([px_, py_], k) => k ? ctx.lineTo(px_ * h, py_ * h) : ctx.moveTo(px_ * h, py_ * h));
        if (op !== "line" && op !== "dot" && op !== "ring") ctx.closePath();
        if (op === "dot" || op === "fill") { ctx.fillStyle = col; ctx.fill(); }
        else if (op === "line") { ctx.strokeStyle = col; ctx.stroke(); }
        else { ctx.fillStyle = bg; ctx.fill(); ctx.strokeStyle = col; ctx.stroke(); }
      }
      ctx.restore();
    }
    // hull groups first: they cover the edges but no node
    for (const n of [...D.nodes.filter(n => n.gl && n.gl.b), ...D.nodes.filter(n => !(n.gl && n.gl.b))]) {
      if (!shown(n)) continue;
      const on = !L || L.nodes.has(n.i);
      const alpha = n.a * n.va * zf(n) * (on ? 1 : .15);
      const im = n.img && n.s === 7 ? imgs[n.img] : null;
      if (im && im.complete && im.naturalWidth) { ctx.globalAlpha = n.va * (on ? 1 : .15); ctx.drawImage(im, n.x, n.y, n.w, n.h); ctx.globalAlpha = 1; continue; }
      if (n.mx) { drawMatrix(n, alpha, bg, px); continue; }
      if (n.gl) { drawGlyph(n, alpha, bg, px); continue; }
      shapePath(n);
      if (n.s === 4 || n.s === 5 || n.s === 6) { ctx.strokeStyle = hex(n.c, alpha); ctx.lineWidth = 1.5 * px; ctx.stroke(); }
      else { ctx.fillStyle = hex(n.c, alpha); ctx.fill(); ctx.strokeStyle = n.sc >= 0 ? hex(n.sc, alpha) : `rgba(0,0,0,${.35 * alpha})`; ctx.lineWidth = .75 * px; ctx.stroke(); }
      if (L && (n.i === (focus ?? hover) || (L === marked && L.nodes.has(n.i)))) { shapePath(n); ctx.strokeStyle = "#ff1f6b"; ctx.lineWidth = 2.5 * px; ctx.stroke(); }
    }
    // labels, at a constant screen size
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.textBaseline = "middle";
    const fg = getComputedStyle(host).color;
    for (const n of D.nodes) {
      if (!shown(n) || n.va * zf(n) < .5 || (n.lz && Z < n.lz)) continue;
      const show = n.lv || (L && L.nodes.has(n.i) && (L.nodes.size <= 40 || n.i === (focus ?? hover)));
      if (!show || !n.l) continue;
      if (L && !L.nodes.has(n.i)) continue;
      const size = 12 * (n.ls || 1);
      ctx.font = `${n.i === (focus ?? hover) ? 600 : 400} ${size}px system-ui, sans-serif`;
      const x = sx(n.x + n.w) + 4, y = sy(n.y + n.h / 2);
      ctx.lineWidth = 3; ctx.strokeStyle = bg; ctx.strokeText(n.l, x, y);
      ctx.fillStyle = n.lc >= 0 ? hex(n.lc) : fg; ctx.fillText(n.l, x, y);
    }
  }
  function hit(mx, my) {
    const x = (mx - view.x) / view.k, y = (my - view.y) / view.k, slop = 3 / view.k;
    for (let i = D.nodes.length - 1; i >= 0; i--) {
      const n = D.nodes[i];
      if (shown(n) && x >= n.x - slop && x <= n.x + n.w + slop && y >= n.y - slop && y <= n.y + n.h + slop) return n;
    }
    return null;
  }
  function fieldRows(f, title) {
    return Object.entries(f || {}).filter(([k, v]) => v !== null && v !== "" && !(k === "name" && String(v) === String(title))).map(([k, v]) =>
      `<div class="row"><b>${esc(k)}</b><span>${esc(typeof v === "number" && !Number.isInteger(v) ? v.toPrecision(4) : v)}</span></div>`).join("");
  }
  function showInfo(n) {
    if (!n) { info.style.display = "none"; return; }
    const nb = [...new Set((adj.get(n.i) || []).filter(edgeShown).map(e => e.s === n.i ? e.t : e.s))].map(i => byId.get(i)).filter(Boolean);
    nb.sort((a, b) => String(a.l).localeCompare(String(b.l)));
    info.innerHTML = `<button class="x" aria-label="Close" title="Close (Esc)">\u00d7</button>` +
      `<div class="t" style="padding-right:20px"><span class="sw" style="background:${hex(n.c)}"></span>${esc(n.l || n.name)}</div>${fieldRows(n.f, n.l || n.name)}` +
      `<div class="t" style="margin-top:8px">${nb.length} neighbor${nb.length === 1 ? "" : "s"}</div>` +
      nb.slice(0, 200).map(m => `<div><a data-i="${m.i}">${esc(m.l || m.name)}</a></div>`).join("") + (nb.length > 200 ? `<div>\u2026 ${nb.length - 200} more</div>` : "");
    info.style.display = "block";
  }
  info.addEventListener("click", ev => {
    if (ev.target.closest(".x")) return select(null);
    const a = ev.target.closest("a[data-i]"); if (a) select(byId.get(Number(a.dataset.i)), true);
  });
  const about = n => n ? { name: n.name, label: n.l, fields: n.f || {} } : null;
  const tell = (type, n) => host.dispatchEvent(new CustomEvent(type, { detail: about(n) }));
  function select(n, zoom) {
    const was = focus;
    focus = n ? n.i : null; showInfo(n);
    if (n && zoom) { const nb = [n, ...(adj.get(n.i) || []).filter(edgeShown).map(e => byId.get(e.s === n.i ? e.t : e.s))]; fit(nb, 500); } else draw();
    if (focus !== was) tell("nodeselect", n);
  }
  // pan, zoom, hover, click (coordinates relative to the element)
  const at = ev => { const r = cv.getBoundingClientRect(); return [ev.clientX - r.left, ev.clientY - r.top]; };
  let drag = null, moved = false;
  const pointers = new Map();
  cv.addEventListener("pointerdown", ev => {
    host.focus({ preventScroll: true }); cancelAnimationFrame(camAnim);
    cv.setPointerCapture(ev.pointerId); pointers.set(ev.pointerId, at(ev)); const [x, y] = at(ev);
    drag = { x, y, vx: view.x, vy: view.y }; moved = false;
  });
  cv.addEventListener("pointermove", ev => {
    const [mx, my] = at(ev);
    if (pointers.has(ev.pointerId)) {
      const prev = pointers.get(ev.pointerId);
      pointers.set(ev.pointerId, [mx, my]);
      if (pointers.size === 2) {
        const [p, q] = [...pointers.values()], other = p === pointers.get(ev.pointerId) ? q : p;
        const d0 = Math.hypot(prev[0] - other[0], prev[1] - other[1]), d1 = Math.hypot(mx - other[0], my - other[1]);
        if (d0 > 0) zoomAt((mx + other[0]) / 2, (my + other[1]) / 2, d1 / d0);
        moved = true; return;
      }
    }
    if (drag && pointers.size === 1) {
      const dx = mx - drag.x, dy = my - drag.y;
      if (Math.abs(dx) + Math.abs(dy) > 3) { moved = true; cv.classList.add("dragging"); }
      if (moved) { view.x = drag.vx + dx; view.y = drag.vy + dy; draw(); }
      return;
    }
    const n = hit(mx, my);
    if ((n ? n.i : null) !== hover) { hover = n ? n.i : null; draw(); tell("nodehover", n); }
    if (n) {
      tip.innerHTML = `<div class="t">${esc(n.l || n.name)}</div>${fieldRows(n.f, n.l || n.name)}`;
      tip.style.display = "block";
      const r = tip.getBoundingClientRect();
      tip.style.left = Math.max(4, Math.min(mx + 14, W - r.width - 8)) + "px";
      tip.style.top = (my + 16 + r.height > H ? Math.max(4, my - r.height - 10) : my + 16) + "px";
    } else tip.style.display = "none";
  });
  cv.addEventListener("pointerup", ev => {
    pointers.delete(ev.pointerId); cv.classList.remove("dragging");
    if (!moved && drag) select(hit(...at(ev)), false);
    drag = null;
  });
  cv.addEventListener("pointerleave", () => { if (hover != null) { hover = null; draw(); tell("nodehover", null); } tip.style.display = "none"; });
  function zoomAt(mx, my, f) {
    cancelAnimationFrame(camAnim);
    const k = Math.max(1e-4, Math.min(1e4, view.k * f));
    view.x = mx - (mx - view.x) * k / view.k; view.y = my - (my - view.y) * k / view.k; view.k = k; draw();
  }
  // in a page the wheel scrolls the page until the graph is clicked (or with Ctrl / pinch)
  cv.addEventListener("wheel", ev => {
    if (!full && !ev.ctrlKey && document.activeElement !== host) return;
    ev.preventDefault(); const [mx, my] = at(ev); zoomAt(mx, my, Math.exp(-ev.deltaY * (ev.ctrlKey ? .01 : .0015)));
  }, { passive: false });
  if (!full) $(".foot").textContent = "Drag to pan \u00b7 click, then wheel to zoom \u00b7 click a node";
  cv.addEventListener("dblclick", () => fit(null, 400));
  $(".fit").onclick = () => { select(null); fit(null, 400); };
  // the zoom relative to the whole graph fitted (labelzoom, minzoom and maxzoom use it)
  Object.defineProperty(host, "zoom", { get: () => Z, configurable: true });
  if (host._onkey) host.removeEventListener("keydown", host._onkey);
  host._onkey = ev => { if (ev.key === "Escape") select(null); };
  host.addEventListener("keydown", host._onkey);
  // search
  const names = $("datalist"), q = $("input[type=search]");
  const labelOf = n => String(n.l || n.name);
  if (D.nodes.length <= 5000) names.innerHTML = D.nodes.map(n => `<option value="${esc(labelOf(n))}">`).join("");
  const nodesOf = names => (names == null ? [] : Array.isArray(names) ? names : [names]).map(x => byId.get(x) || find(x)).filter(Boolean);
  const find = t => { t = String(t).trim().toLowerCase(); return t ? D.nodes.find(m => labelOf(m).toLowerCase() === t || String(m.name).toLowerCase() === t) || D.nodes.find(m => labelOf(m).toLowerCase().includes(t)) : null; };
  q.addEventListener("change", () => { const n = find(q.value); if (n) select(n, true); });

  // legend entries switch their color on and off; sliders hide what falls below them
  const side = $(".side"), lg = $(".legend"), sl = $(".sliders");
  const rows = (D.legends || []).flatMap(l => l.entries || []).filter(e => e.t);
  lg.innerHTML = rows.map(e => e.k === "x" ? `<div>${esc(e.t)}</div>` :
    `<div class="le" role="button" tabindex="0" title="Click to hide or show" data-key="${keyOf(e.k, e.c)}"><span class="sw" style="background:${hex(e.c)};${e.k === "e" ? "border-radius:2px;height:3px" : ""}"></span>${esc(e.t)}</div>`).join("");
  const toggle = el => { const k = el.dataset.key; off.has(k) ? off.delete(k) : off.add(k); el.classList.toggle("off", off.has(k)); el.setAttribute("aria-pressed", off.has(k)); draw(); };
  lg.addEventListener("click", ev => { const el = ev.target.closest(".le"); if (el) toggle(el); });
  lg.addEventListener("keydown", ev => { const el = ev.target.closest(".le"); if (el && (ev.key === "Enter" || ev.key === " ")) { ev.preventDefault(); toggle(el); } });
  const fmt = (s, v) => s.int ? String(Math.round(v)) : (+v).toPrecision(3);
  sl.innerHTML = (D.sliders || []).map((s, i) => {
    const step = s.int ? 1 : (s.max - s.min) / 100 || 1;
    return `<label class="sl"><b>${esc(s.field)} \u2265</b><input type="range" data-i="${i}" min="${s.min}" max="${s.max}" step="${step}" value="${s.min}" aria-label="Minimum ${esc(s.field)}"><span>${fmt(s, s.min)}</span></label>`;
  }).join("");
  sl.addEventListener("input", ev => {
    const s = D.sliders[ev.target.dataset.i]; cut[s.field] = +ev.target.value;
    ev.target.nextElementSibling.textContent = fmt(s, ev.target.value); draw();
  });
  const hasSide = rows.length || (D.sliders || []).length;
  if (hasSide) side.style.display = "block";

  // saved states: animate positions, sizes, colors and visibility from one to the next
  const S = D.states || [], st = $(".states");
  let at_ = 0, anim = 0, playing = 0;
  function showState(i, ms = 700) {
    if (!S.length) return;
    at_ = i = Math.max(0, Math.min(S.length - 1, Math.round(i)));
    st.querySelector("input").value = i; st.querySelector("span").textContent = S[i].name;
    const s = S[i];
    const from = D.nodes.map(n => [n.x, n.y, n.w, n.h, n.c, n.a, n.va]), ef = D.edges.map(e => [e.c, e.a, e.w, e.va]);
    const to = D.nodes.map((n, k) => s.n[k] || [n.x, n.y, n.w, n.h, n.c, n.a, 0]);
    const et = D.edges.map((e, k) => s.e[k] || [e.c, e.a, e.w, 0]);
    const t0 = performance.now();
    cancelAnimationFrame(anim);
    const step = now => {
      const t = ms > 0 ? Math.min(1, (now - t0) / ms) : 1, u = t * t * (3 - 2 * t);
      D.nodes.forEach((n, k) => { const a = from[k], b = to[k];
        n.x = lerp(a[0], b[0], u); n.y = lerp(a[1], b[1], u); n.w = lerp(a[2], b[2], u); n.h = lerp(a[3], b[3], u);
        n.c = mixc(a[4], b[4], u); n.a = lerp(a[5], b[5], u); n.va = lerp(a[6], b[6], u); });
      D.edges.forEach((e, k) => { const a = ef[k], b = et[k];
        e.c = mixc(a[0], b[0], u); e.a = lerp(a[1], b[1], u); e.w = lerp(a[2], b[2], u); e.va = lerp(a[3], b[3], u); });
      draw();
      if (t < 1) anim = requestAnimationFrame(step);
    };
    step(t0);
  }
  function stop() {
    clearTimeout(playing); playing = 0; st.querySelector(".play").textContent = "Play";
  }
  if (S.length) {
    st.innerHTML = `<button class="prev" aria-label="Previous state">\u25c0</button><button class="play">Play</button><button class="next" aria-label="Next state">\u25b6</button>` +
      `<input type="range" min="0" max="${S.length - 1}" step="1" value="0" aria-label="State"><span></span>`;
    st.style.display = "flex";
    side.style.bottom = "62px"; $(".foot").style.display = "none";      // the player takes the bottom row
    st.querySelector(".prev").onclick = () => { stop(); showState(at_ - 1); };
    st.querySelector(".next").onclick = () => { stop(); showState(at_ + 1); };
    st.querySelector("input").oninput = ev => { stop(); showState(+ev.target.value, 250); };
    st.querySelector(".play").onclick = () => {
      if (playing) return stop();
      if (at_ >= S.length - 1) showState(0, 0);
      st.querySelector(".play").textContent = "Pause";
      const tick = () => { if (at_ >= S.length - 1) return stop(); showState(at_ + 1); playing = setTimeout(tick, 1100); };
      playing = setTimeout(tick, 400);
    };
    showState(0, 0);
  }

  // the Controls button folds the legend, sliders and player out of the way
  const ctl = $(".ctl");
  function controls(show) {
    ctl.setAttribute("aria-pressed", String(!show));
    if (hasSide) side.style.display = show ? "block" : "none";
    if (S.length) st.style.display = show ? "flex" : "none";
  }
  if (hasSide || S.length) {
    ctl.style.display = "";
    ctl.onclick = () => controls(ctl.getAttribute("aria-pressed") === "true");
    if (host.hasAttribute("collapsed")) controls(false);
  }
  matchMedia("(prefers-color-scheme: dark)").addEventListener?.("change", draw);
  let first = true;
  host._ro?.disconnect();
  host._ro = new ResizeObserver(() => { resize(); if (first && W) { first = false; fit(S.length ? D.nodes : null); } });
  host._ro.observe(host);
  return {
    select: name => { const n = name == null ? null : byId.get(name) || find(name); select(n, !!n); },
    highlight: names => {
      const ns = names == null ? null : (Array.isArray(names) ? names : [names]).map(x => find(x)).filter(Boolean);
      marked = ns && ns.length ? { nodes: new Set(ns.map(n => n.i)), edges: new Set(D.edges.filter(e => ns.some(n => n.i === e.s) && ns.some(n => n.i === e.t))) } : null;
      draw();
    },
    showState: (i, ms) => showState(typeof i === "number" ? i : S.findIndex(s => s.name === String(i)), ms),
    fit: (ms = 600) => fit(null, ms),
    controls: show => controls(show !== false),
    zoomTo: (names, ms = 600) => { const ns = nodesOf(names); if (ns.length) fit(ns, ms); },
    camera: () => { const k = view.k; return { x: (W / 2 - view.x) / k, y: (H / 2 - view.y) / k, zoom: k }; },
    setCamera: (c, ms = 600) => {
      const k = c.zoom ?? view.k, x = c.x ?? (W / 2 - view.x) / view.k, y = c.y ?? (H / 2 - view.y) / view.k;
      moveTo({ k, x: W / 2 - k * x, y: H / 2 - k * y }, ms);
    },
  };
}

const TEMPLATE = `<style>${CSS}</style><canvas part="canvas" role="img" aria-label="Network diagram"></canvas>` +
  `<div class="bar"><h1></h1><input type="search" placeholder="Find a node\u2026" aria-label="Find a node" list="names"><datalist id="names"></datalist><button class="fit" title="Show the whole graph">Fit</button><button class="ctl" title="Hide or show the legend and controls" aria-pressed="false" style="display:none">Controls</button></div>` +
  `<div class="tip" role="tooltip"></div><div class="info" aria-live="polite"></div>` +
  `<div class="side"><div class="legend"></div><div class="sliders"></div></div><div class="states"></div>` +
  `<div class="foot">Drag to pan \u00b7 wheel or pinch to zoom \u00b7 click a node</div>`;

class GuessGraph extends HTMLElement {
  connectedCallback() {
    if (this.shadowRoot) return;
    const root = this.attachShadow({ mode: "open" });
    root.innerHTML = TEMPLATE;
    if (!this.hasAttribute("tabindex")) this.tabIndex = 0;
    const inline = this.querySelector('script[type="application/json"]'), src = this.getAttribute("src");
    if (this._pending) this.data = this._pending;
    else if (inline) this.data = JSON.parse(inline.textContent);
    else if (src) fetch(src).then(r => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json(); })
      .then(d => { this.data = d; })
      .catch(e => { root.querySelector(".foot").textContent = `Could not load ${src}: ${e.message}`; });
  }
  set data(d) {
    if (!this.shadowRoot) { this._pending = d; return; }
    this._pending = null; this._d = d;
    this.shadowRoot.innerHTML = TEMPLATE;          // a fresh canvas: no listeners left from earlier data
    this._api = mount(this, this.shadowRoot, d);
    this.dispatchEvent(new Event("load"));
  }
  get data() { return this._d; }
  select(name) { this._api?.select(name); }
  highlight(names) { this._api?.highlight(names); }
  showState(i, ms) { this._api?.showState(i, ms); }
  /** Show (true) or fold away (false) the legend, sliders and state player. */
  showControls(show) { this._api?.controls(show); }
  /** Show the whole graph (animated over ms). */
  fit(ms) { this._api?.fit(ms); }
  /** Centre and zoom on one node or several (names or labels). */
  zoomTo(names, ms) { this._api?.zoomTo(names, ms); }
  /** {x, y, zoom}: the graph point at the center and screen pixels per graph unit. */
  get camera() { return this._api?.camera() ?? null; }
  /** Move the camera; any of x, y, zoom left out stays as it is. */
  setCamera(c, ms) { this._api?.setCamera(c || {}, ms); }
}
customElements.define("guess-graph", GuessGraph);
})();
"""

__all__ = ["install", "page_data", "render", "SCRIPT"]
