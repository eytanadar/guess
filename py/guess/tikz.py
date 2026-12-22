"""The graph as a TikZ picture for LaTeX, drawn from the node and edge fields
(position, size, shape, colors, labels, line style, arrows, arcs), with pies,
collapsed groups' representations and NodeTrix matrices. Screen-only effects (bundled edges, hulls, label nudging) are not included."""

import math

from . import colors

# style number -> TikZ shape options (4-6 are 1-3 with the label inside)
_SHAPES = {1: "rectangle", 2: "circle", 3: "rectangle, rounded corners=1pt",
           11: "regular polygon, regular polygon sides=3", 12: "diamond",
           13: "regular polygon, regular polygon sides=6", 14: "regular polygon, regular polygon sides=8"}
_ANCHOR = {"right": "right", "left": "left", "above": "above", "below": "below", "outside": "right"}
_LINES = {"dashed": "dashed", "dotted": "dotted"}
_TEX = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_",
        "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}


# edgemark glyphs in the edge's own frame (x along it, y across), in half-sizes, as markPrims in edgestyles.ts:
# ("fill", points) a filled polygon, ("hollow", points) outlined on white, ("line", points) a stroke, ("dot"/"ring", r)
_SQ = [(-0.7, -0.7), (0.7, -0.7), (0.7, 0.7), (-0.7, 0.7)]
def _ticks(n, lean):
    return [("line", [((i - (n - 1) / 2) * 0.55 - lean, -0.9), ((i - (n - 1) / 2) * 0.55 + lean, 0.9)]) for i in range(n)]
_MARKS = {
    "dot": [("dot", 0.75)], "circle": [("ring", 0.75)],
    "square": [("fill", _SQ)], "box": [("hollow", _SQ)],
    "diamond": [("fill", [(-1, 0), (0, -0.75), (1, 0), (0, 0.75)])],
    "triangle": [("fill", [(0.9, 0), (-0.7, -0.8), (-0.7, 0.8)])],
    "arrow": [("fill", [(1, 0), (-0.8, -0.9), (-0.3, 0), (-0.8, 0.9)])],
    "reverse": [("fill", [(-1, 0), (0.8, -0.9), (0.3, 0), (0.8, 0.9)])],
    "chevron": [("line", [(-0.5, -0.85), (0.5, 0), (-0.5, 0.85)])],
    "chevron2": [("line", [(-0.8, -0.85), (0.2, 0), (-0.8, 0.85)]), ("line", [(-0.2, -0.85), (0.8, 0), (-0.2, 0.85)])],
    "tick": _ticks(1, 0), "ticks2": _ticks(2, 0), "ticks3": _ticks(3, 0),
    "slash": _ticks(1, 0.35), "slash2": _ticks(2, 0.35),
    "cross": [("line", [(-0.7, -0.7), (0.7, 0.7)]), ("line", [(-0.7, 0.7), (0.7, -0.7)])],
    "bar": [("fill", [(-0.2, -1), (0.2, -1), (0.2, 1), (-0.2, 1)])],
}


def _mark(kind, h, col, lw):
    """The TikZ drawing for one edgemark (h: half-size in cm), for a markings decoration."""
    out = []
    for op, arg in _MARKS.get(kind, []):
        if op in ("dot", "ring"):
            style = f"fill={col}" if op == "dot" else f"draw={col}, fill=white, line width={_f(lw)}pt"
            out.append(f"\\path[{style}] (0,0) circle ({_f(arg * h)});")
            continue
        path = " -- ".join(f"({_f(x * h)},{_f(y * h)})" for x, y in arg)
        if op == "line":
            out.append(f"\\draw[{col}, line width={_f(lw)}pt, line cap=round, line join=round] {path};")
        else:
            style = f"fill={col}" if op == "fill" else f"draw={col}, fill=white, line width={_f(lw)}pt"
            out.append(f"\\path[{style}] {path} -- cycle;")
    return " ".join(out)


def _tex(s):
    return "".join(_TEX.get(c, c) for c in str(s))


def _f(v):
    t = f"{v:.3f}".rstrip("0").rstrip(".")
    return "0" if t == "-0" else t          # -0.0001 rounds to "-0"


def _port(box, k, ox, oy):
    """Where an edge meets matrix member k (cm, y up): its row on the side facing
    (ox, oy), or its column; and that side's direction."""
    cx, cy, w, h, size = box
    dx, dy = ox - cx, oy - cy
    if abs(dx) * h >= abs(dy) * w:
        return (cx + w / 2 if dx > 0 else cx - w / 2), cy + h / 2 - (k + 0.5) * h / size, (1 if dx > 0 else -1), 0
    return cx - w / 2 + (k + 0.5) * w / size, (cy + h / 2 if dy > 0 else cy - h / 2), 0, (1 if dy > 0 else -1)


def write_tikz(graph, width=8.0, session=None):
    """A tikzpicture `width` cm wide; y is flipped so the picture matches the screen."""
    nodes = [n for n in graph._nodes_list() if n.visible]
    if not nodes:
        return "\\begin{tikzpicture}\n\\end{tikzpicture}\n"
    x0 = min(n.x for n in nodes)
    x1 = max(n.x + float(n.width) for n in nodes)
    y1 = max(n.y + float(n.height) for n in nodes)
    k = width / max(x1 - x0, 1e-9)              # cm per GUESS unit
    names, defs, body, centre = {}, [], [], {}

    def color(value, default):
        r, g, b, a = colors.parse(value, default)
        key = f"{r:02x}{g:02x}{b:02x}"
        if key not in names:
            names[key] = f"g{key}"
            defs.append(f"\\definecolor{{g{key}}}{{RGB}}{{{r},{g},{b}}}")
        return names[key] + (f", opacity={_f(a / 255)}" if a < 255 else "")

    def rgb(c):
        return color(f"{(c >> 16) & 255},{(c >> 8) & 255},{c & 255}", (0, 0, 0, 255))

    def marks(gl, cx, cy, w, h):
        """grouprep.Glyph marks in the node's box (0..1 across and down; y flipped here)."""
        u, left, top = min(w, h), cx - w / 2, cy + h / 2
        X, Y = (lambda x: left + x * w), (lambda y: top - y * h)
        out = []
        for m in gl["m"]:
            if m[0] == "w":
                r, a0, a1 = u / 2, 90 - 360 * m[1], 90 - 360 * m[2]
                arc = f"arc[start angle={_f(a0)}, end angle={_f(a1)}, radius={_f(r)}]"
                at = f"shift={{({_f(cx)},{_f(cy)})}}"
                if m[4]:
                    ri = r * m[4]
                    out.append(f"  \\fill[{rgb(m[3])}, {at}] ({_f(a0)}:{_f(r)}) {arc} -- ({_f(a1)}:{_f(ri)}) "
                               f"arc[start angle={_f(a1)}, end angle={_f(a0)}, radius={_f(ri)}] -- cycle;")
                elif m[2] - m[1] >= 0.9999:
                    out.append(f"  \\fill[{rgb(m[3])}] ({_f(cx)},{_f(cy)}) circle[radius={_f(r)}];")
                else:
                    out.append(f"  \\fill[{rgb(m[3])}, {at}] (0,0) -- ({_f(a0)}:{_f(r)}) {arc} -- cycle;")
            elif m[0] == "r":
                out.append(f"  \\fill[{rgb(m[5])}] ({_f(X(m[1]))},{_f(Y(m[2] + m[4]))}) rectangle ({_f(X(m[1] + m[3]))},{_f(Y(m[2]))});")
            elif m[0] == "l":
                out.append(f"  \\draw[{rgb(m[5])}, line width={_f(m[6] * u * 28.45)}pt] ({_f(X(m[1]))},{_f(Y(m[2]))}) -- ({_f(X(m[3]))},{_f(Y(m[4]))});")
            elif m[0] == "c":
                out.append(f"  \\fill[{rgb(m[4])}] ({_f(X(m[1]))},{_f(Y(m[2]))}) circle[radius={_f(m[3] * u)}];")
            elif m[0] == "p":
                pts = " -- ".join(f"({_f(X(m[1][k]))},{_f(Y(m[1][k + 1]))})" for k in range(0, len(m[1]) - 1, 2))
                out.append(f"  \\fill[white] {pts} -- cycle;")
                out.append(f"  \\filldraw[{rgb(m[2])}, fill opacity={_f(m[3])}] {pts} -- cycle;")
        return out

    def matrix(n, mx, cx, cy, w, h):
        """NodeTrix: grid, a filled cell per edge, the members' names (rows left, columns above)."""
        k = len(mx["o"]) or 1
        cw, ch, left, top = w / k, h / k, cx - w / 2, cy + h / 2
        fill = color(n.color, (100, 149, 237, 255))
        out = []
        for i in range(1, k):
            out.append(f"  \\draw[{fill}, opacity=0.3, line width={_f(min(cw, ch) * 0.04 * 28.45)}pt] "
                       f"({_f(left)},{_f(top - i * ch)}) -- ++({_f(w)},0) ({_f(left + i * cw)},{_f(top)}) -- ++(0,{_f(-h)});")
        c = mx["c"]
        for q in range(0, len(c) - 1, 2):
            x, y = left + c[q + 1] * cw, top - c[q] * ch
            out.append(f"  \\fill[{fill}] ({_f(x)},{_f(y - ch)}) rectangle ({_f(x + cw)},{_f(y)});")
        pt = min(cw, ch) * 0.8 * 28.45
        font = f"\\fontsize{{{_f(pt)}}}{{{_f(pt * 1.2)}}}\\selectfont"
        for i, name in enumerate(mx["o"]):
            out.append(f"  \\node[anchor=east, inner sep=1pt, font={font}] at ({_f(left)},{_f(top - (i + 0.5) * ch)}) {{{_tex(name)}}};")
            out.append(f"  \\node[anchor=west, rotate=90, inner sep=1pt, font={font}] at ({_f(left + (i + 0.5) * cw)},{_f(top)}) {{{_tex(name)}}};")
        return out

    extra = []                                   # drawn over the nodes: glyphs and matrices
    under = []                                   # hull groups: over the edges (background layer), under the nodes
    boxes = {}                                   # matrix node id -> (center x, y, w, h, members) in cm
    for n in nodes:
        gl = mx = None
        if session is not None:
            gl = session._glyph(n)
            if (getattr(session, "groups", {}).get(n._id) or {}).get("matrix"):
                mx = session.node_record(n).get("mx")
        style = int(n.style or 2)
        if mx:
            style = 1
        elif gl and gl.get("s") is not None:
            style = int(gl["s"])
        shape = _SHAPES.get(style if style < 4 or style > 6 else style - 3,
                            f"regular polygon, regular polygon sides={style - 100}" if 103 <= style <= 164 else "circle")
        w, h = float(n.width) * k, float(n.height) * k
        fill = colors.parse(n.color, (100, 149, 237, 255))
        stroke = n.strokecolor or tuple(int(c * 0.7) for c in fill[:3])
        opts = [shape, "inner sep=0pt", f"minimum width={_f(w)}cm", f"minimum height={_f(h)}cm",
                f"fill={color(n.color, (100, 149, 237, 255))}", f"draw={color(stroke, (0, 0, 0, 255))}",
                f"line width={_f(float(n.strokewidth) or 0.75)}pt"]
        if shape.startswith(("circle", "regular", "diamond")):
            opts[2:4] = [f"minimum size={_f(min(w, h))}cm"]
        text = ""
        if n.labelvisible:
            label = _tex(n.label if n.label is not None else n._name)
            font = "\\footnotesize" if float(n.labelsize) == 1 else f"\\fontsize{{{_f(8 * float(n.labelsize))}}}{{{_f(9.6 * float(n.labelsize))}}}\\selectfont"
            if 4 <= style <= 6 or n.labelpos == "inside":
                text = f"{font} {label}"
                if n.labelcolor:
                    opts.append(f"text={color(n.labelcolor, (0, 0, 0, 255))}")
            else:
                lc = f", text={color(n.labelcolor, (0, 0, 0, 255))}" if n.labelcolor else ""
                opts.append(f"label={{[font={font}{lc}]{_ANCHOR.get(n.labelpos, 'right')}:{{{label}}}}}")
        cx = (n.x + float(n.width) / 2 - x0) * k
        cy = (y1 - n.y - float(n.height) / 2) * k
        centre[n._id] = (cx, cy)
        if mx or (gl and gl.get("f") == 0):
            opts[4] = "fill=white"
        if gl and gl.get("b"):                  # a hull: drawn by its marks only
            opts = [o for o in opts if not o.startswith(("fill=", "draw="))] + ["draw=none", "fill=none"]
        if mx:
            opts, text = [o for o in opts if not o.startswith("label=")], ""
        body.append(f"  \\node[{', '.join(opts)}] (n{n._id}) at ({_f(cx)},{_f(cy)}) {{{text}}};")
        if mx:
            boxes[n._id] = (cx, cy, w, h, len(mx["o"]) or 1)
        if gl or mx:
            (under if gl and gl.get("b") else extra).extend(matrix(n, mx, cx, cy, w, h) if mx else marks(gl, cx, cy, w, h))
            # the outline again, over the marks
            keep = [o for o in opts if not o.startswith(("fill=", "label="))]
            if not (gl and gl.get("b")):
                extra.append(f"  \\node[{', '.join(keep)}, fill=none] at ({_f(cx)},{_f(cy)}) {{}};")

    shown = {n._id for n in nodes}
    for e in graph._edges_list():
        if not e.visible or e._n1._id not in shown or e._n2._id not in shown:
            continue
        opts = [f"draw={color(e.color, (255, 210, 0, 255))}", f"line width={_f(float(e.width) * k * 28.45)}pt"]
        if e._directed and e.arrowhead != "none":
            opts.append("-{Stealth}")
        if e.linestyle in _LINES:
            opts.append(_LINES[e.linestyle])
        if e.edgemark not in (None, "none"):
            h = max(4.0, float(e.width) * 2) * float(e.marksize or 1) * k
            col = color(e.markcolor or e.color, (255, 210, 0, 255))
            at = min(max(float(e.markat if e.markat is not None else 0.5), 0.0), 1.0)
            draw = _mark(e.edgemark, h, col, max(1.2, float(e.width) * 0.9) * k * 28.45)
            opts.append(f"postaction={{decorate, decoration={{markings, mark=at position {_f(at)} with {{{draw}}}}}}}")
        if boxes and e._n1 is not e._n2 and (e._n1._id in boxes or e._n2._id in boxes):
            # NodeTrix: from the member's row or column, leaving square to the side, then curving (as on screen)
            rec = session.edge_record(e)
            ends = []
            for me, other, key in ((e._n1, e._n2, "pa"), (e._n2, e._n1, "pb")):
                ox, oy = (boxes[other._id][:2] if other._id in boxes else centre[other._id])
                ends.append(_port(boxes[me._id], rec[key], ox, oy) if me._id in boxes and key in rec else (*centre[me._id], 0, 0))
            (x1, y1, u1, v1), (x2, y2, u2, v2) = ends
            d = math.hypot(x2 - x1, y2 - y1) * 0.35
            body.append(f"  \\draw[{', '.join(opts)}] ({_f(x1)},{_f(y1)}) .. controls ({_f(x1 + u1 * d)},{_f(y1 + v1 * d)})"
                        f" and ({_f(x2 + u2 * d)},{_f(y2 + v2 * d)}) .. ({_f(x2)},{_f(y2)});")
            continue
        end = "--"
        if e._n1 is e._n2:
            end = "to[loop above]"
        elif float(e.arc or 0):
            end = f"to[bend left={_f(float(e.arc))}]"
        label = f" node[midway, sloped, above, font=\\scriptsize] {{{_tex(e.label)}}}" if e.labelvisible and e.label else ""
        body.append(f"  \\draw[{', '.join(opts)}] (n{e._n1._id}) {end}{label} (n{e._n2._id});")

    head = ["% GUESS exportTikZ. Preamble: \\usepackage{tikz}",
            "% \\usetikzlibrary{shapes.geometric, arrows.meta, backgrounds, decorations.markings}",
            "\\begin{tikzpicture}"]
    # nodes must exist before edges name them; the edges go underneath
    edges = body[len(nodes):]
    if edges:
        body = body[:len(nodes)] + ["  \\begin{scope}[on background layer]"] + edges + ["  \\end{scope}"]
    return "\n".join(head + defs + under + body + extra + ["\\end{tikzpicture}"]) + "\n"
