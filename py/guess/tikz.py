"""The graph as a TikZ picture for LaTeX, drawn from the node and edge fields
(position, size, shape, colours, labels, line style, arrows, arcs). Screen-only
effects (bundled edges, hulls, label nudging) are not included."""

from . import colors

# style number -> TikZ shape options (4-6 are 1-3 with the label inside)
_SHAPES = {1: "rectangle", 2: "circle", 3: "rectangle, rounded corners=1pt",
           11: "regular polygon, regular polygon sides=3", 12: "diamond",
           13: "regular polygon, regular polygon sides=6", 14: "regular polygon, regular polygon sides=8"}
_ANCHOR = {"right": "right", "left": "left", "above": "above", "below": "below", "outside": "right"}
_LINES = {"dashed": "dashed", "dotted": "dotted"}
_TEX = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_",
        "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}


def _tex(s):
    return "".join(_TEX.get(c, c) for c in str(s))


def _f(v):
    return f"{v:.3f}".rstrip("0").rstrip(".")


def write_tikz(graph, width=8.0):
    """A tikzpicture `width` cm wide; y is flipped so the picture matches the screen."""
    nodes = [n for n in graph._nodes_list() if n.visible]
    if not nodes:
        return "\\begin{tikzpicture}\n\\end{tikzpicture}\n"
    x0 = min(n.x for n in nodes)
    x1 = max(n.x + float(n.width) for n in nodes)
    y1 = max(n.y + float(n.height) for n in nodes)
    k = width / max(x1 - x0, 1e-9)              # cm per GUESS unit
    names, defs, body = {}, [], []

    def color(value, default):
        r, g, b, a = colors.parse(value, default)
        key = f"{r:02x}{g:02x}{b:02x}"
        if key not in names:
            names[key] = f"g{key}"
            defs.append(f"\\definecolor{{g{key}}}{{RGB}}{{{r},{g},{b}}}")
        return names[key] + (f", opacity={_f(a / 255)}" if a < 255 else "")

    for n in nodes:
        style = int(n.style or 2)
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
        body.append(f"  \\node[{', '.join(opts)}] (n{n._id}) at ({_f(cx)},{_f(cy)}) {{{text}}};")

    shown = {n._id for n in nodes}
    for e in graph._edges_list():
        if not e.visible or e._n1._id not in shown or e._n2._id not in shown:
            continue
        opts = [f"draw={color(e.color, (255, 210, 0, 255))}", f"line width={_f(float(e.width) * k * 28.45)}pt"]
        if e._directed and e.arrowhead != "none":
            opts.append("-{Stealth}")
        if e.linestyle in _LINES:
            opts.append(_LINES[e.linestyle])
        end = "--"
        if e._n1 is e._n2:
            end = "to[loop above]"
        elif float(e.arc or 0):
            end = f"to[bend left={_f(float(e.arc))}]"
        label = f" node[midway, sloped, above, font=\\scriptsize] {{{_tex(e.label)}}}" if e.labelvisible and e.label else ""
        body.append(f"  \\draw[{', '.join(opts)}] (n{e._n1._id}) {end}{label} (n{e._n2._id});")

    head = ["% GUESS exportTikZ. Preamble: \\usepackage{tikz}",
            "% \\usetikzlibrary{shapes.geometric, arrows.meta, backgrounds}",
            "\\begin{tikzpicture}"]
    # nodes must exist before edges name them; the edges go underneath
    edges = body[len(nodes):]
    if edges:
        body = body[:len(nodes)] + ["  \\begin{scope}[on background layer]"] + edges + ["  \\end{scope}"]
    return "\n".join(head + defs + body + ["\\end{tikzpicture}"]) + "\n"
