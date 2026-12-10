"""Mermaid flowcharts (https://mermaid.js.org/syntax/flowchart.html): read and write.

    flowchart LR
        A[Start] --> B{Is it?}
        B -->|Yes| C(Rounded)
        B -. no .-> D[(Database)]
        subgraph one [Group one]
            C & D --> E((Circle))
        end
        style A fill:#f9f,stroke:#333
        classDef hot fill:#f96
        class E hot

The reader handles the flowchart/graph header and direction, node shapes,
chains (A --> B --> C) and & groups, every link form (-->, ---, -.->, ==>,
--o, --x, <-->, with |text| or -- text --> labels, longer variants), subgraphs
(a `cluster` node field, as DOT import uses), style, classDef, class and :::class colours, and
%% comments. Other Mermaid diagram types are refused. The writer is the
reverse: shapes from `style` (or the `shape` field a read left), labels,
directed and undirected links, dashed and thick lines, colours as classDef
classes and subgraphs from a node field.
"""
import re

from .model import GuessError

DIRECTIONS = ("TB", "TD", "BT", "LR", "RL")
# Mermaid's own default look, so an imported chart looks like Mermaid's
NODE_FILL, NODE_STROKE, EDGE_COLOR = "236,236,255", "147,112,219", "51,51,51"

# (open, close, mermaid shape name, GUESS style), longest openers first
_SHAPES = [("(((", ")))", "dbl-circ", 2), ("((", "))", "circle", 2), ("([", "])", "stadium", 3),
           ("[[", "]]", "subroutine", 1), ("[(", ")]", "cylinder", 1), ("{{", "}}", "hexagon", 13),
           ("[/", "/]", "lean-r", 1), ("[\\", "\\]", "lean-l", 1), ("[/", "\\]", "trap-b", 1),
           ("[\\", "/]", "trap-t", 1), (">", "]", "odd", 1), ("(", ")", "rounded", 3),
           ("[", "]", "rect", 1), ("{", "}", "diamond", 12)]
_OUT_SHAPE = {name: (o, c) for o, c, name, _ in _SHAPES}
_STYLE_SHAPE = {1: "rect", 2: "circle", 3: "rounded", 12: "diamond", 13: "hexagon"}

_ID = r"[^\s\[\]\(\)\{\}<>&|;:\"'=.~@-][^\s\[\]\(\)\{\}<>&|;:\"'=~@]*?"
_LINK = re.compile(r"""\s*(?:
    (?P<a1>[<ox]?)--\s+(?P<t1>[^\n]+?)\s+-{2,}(?P<b1>[>ox]?)(?=[\s\w"])
  | (?P<a2>[<ox]?)==\s+(?P<t2>[^\n]+?)\s+={2,}(?P<b2>[>ox]?)(?=[\s\w"])
  | (?P<a3>[<ox]?)-\.\s+(?P<t3>[^\n]+?)\s+\.+-(?P<b3>[>ox]?)(?=[\s\w"])
  | (?P<a4>[<ox]?)(?P<body>-{2,}|={2,}|-\.+-|~{3,})(?P<b4>[>ox]?)(?:\s*\|(?P<t4>[^|]*)\|)?
)\s*""", re.X)


def _unquote(s):
    s = s.strip()
    if len(s) >= 2 and s[0] == s[-1] == '"':
        s = s[1:-1]
    if len(s) >= 2 and s[0] == s[-1] == "`":
        s = s[1:-1]
    return s.replace("#quot;", '"').replace("<br>", "\n").replace("<br/>", "\n")


def _color(css):
    """'#f9f', '#ff99ff', 'red' or 'rgb(1,2,3)' as a GUESS colour."""
    css = css.strip()
    m = re.fullmatch(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})", css)
    if m:
        h = m.group(1)
        h = "".join(c * 2 for c in h) if len(h) == 3 else h
        return ",".join(str(int(h[i:i + 2], 16)) for i in (0, 2, 4))
    m = re.fullmatch(r"rgba?\(([^)]*)\)", css)
    if m:
        return ",".join(p.strip() for p in m.group(1).split(",")[:3])
    return css.lower()


def _css(text):
    """'fill:#f9f,stroke:#333,stroke-width:4px' -> {'fill': '#f9f', ...}"""
    out = {}
    for part in re.split(r"[,;](?![^(]*\))", text):
        if ":" in part:
            k, v = part.split(":", 1)
            out[k.strip().lower()] = v.strip()
    return out


def _statements(text):
    """Lines without comments and front matter, split on ; outside quotes."""
    text = re.sub(r"\A\s*---\n.*?\n---\s*\n", "", text, flags=re.S)
    out = []
    for line in text.splitlines():
        line = re.sub(r"%%.*", "", line).strip()
        part, quoted = "", False
        for ch in line:
            if ch == '"':
                quoted = not quoted
            if ch == ";" and not quoted:
                out.append(part.strip())
                part = ""
            else:
                part += ch
        out.append(part.strip())
    return [s for s in out if s]


class _Reader:
    def __init__(self, graph):
        self.g = graph
        self.nodes = {}
        self.classes = {}
        self.node_class = {}
        self.subgraphs = []          # stack of titles
        self.member = {}             # node name -> innermost subgraph title
        self.edges = 0

    def node(self, ident, shape=None, label=None):
        n = self.nodes.get(ident)
        if n is None:
            n = self.g.addNode(ident)
            n.label, n.labelvisible, n.labelpos = ident, True, "inside"
            n.color, n.strokecolor, n.labelcolor = NODE_FILL, NODE_STROKE, "0,0,0"
            n.style, n.shape = 1, "rect"
            self.nodes[ident] = n
            self._size(n)
        if shape:
            n.style = shape[3]
            n.shape = shape[2]
        if label is not None:
            n.label = label
            self._size(n)
        if self.subgraphs and ident not in self.member:
            self.member[ident] = self.subgraphs[-1]
        return n

    @staticmethod
    def _size(n):
        lines = str(n.label).split("\n")
        n.width = max(40.0, 7.0 * max(len(x) for x in lines) + 18)
        n.height = 18.0 * len(lines) + 14
        if int(n.style or 1) in (2, 12, 13):
            n.width = n.height = max(n.width, n.height)

    def group(self, s, i):
        """Nodes joined by & from position i: ([nodes], next position)."""
        out = []
        while True:
            m = re.compile(r"\s*(" + _ID + r")(?=[\s\[\(\{>&:;@]|$|-|=|~|<)").match(s, i)
            if not m:
                raise GuessError(f"Mermaid: expected a node at {s[i:i + 30]!r}")
            ident, i = m.group(1), m.end()
            shape, label = None, None
            for o, c, name, style in _SHAPES:
                if s.startswith(o, i):
                    end = self._close(s, i + len(o), c)
                    if end is not None:
                        shape, label, i = (o, c, name, style), _unquote(s[i + len(o):end]), end + len(c)
                        break
            m2 = re.compile(r"@\{([^}]*)\}").match(s, i)
            if m2:                                   # A@{ shape: rect, label: "x" }
                opts = {k.strip(): _unquote(v) for k, v in (p.split(":", 1) for p in m2.group(1).split(",") if ":" in p)}
                if "label" in opts:
                    label = opts["label"]
                if "shape" in opts:
                    shape = next((x for x in _SHAPES if x[2] == opts["shape"]), (None, None, opts["shape"], 1))
                i = m2.end()
            m3 = re.compile(r":::([\w-]+)").match(s, i)
            if m3:
                self.node_class.setdefault(ident, []).append(m3.group(1))
                i = m3.end()
            out.append(self.node(ident, shape, label))
            m4 = re.compile(r"\s*&\s*").match(s, i)
            if not m4:
                return out, i
            i = m4.end()

    @staticmethod
    def _close(s, i, c):
        """Where the closing bracket c is, skipping a quoted label."""
        j = i
        if s[j:j + 1] == '"':
            q = s.find('"', j + 1)
            if q < 0:
                return None
            j = q + 1
        k = s.find(c, j)
        return k if k >= 0 else None

    def statement(self, s):
        word = s.split(None, 1)[0]
        rest = s[len(word):].strip()
        if word == "subgraph":
            m = re.match(r"(\S+)\s*\[(.*)\]\s*$", rest)
            self.subgraphs.append(_unquote(m.group(2)) if m else _unquote(rest) or f"subgraph{len(self.subgraphs)}")
            return
        if word == "end" and not rest:
            if self.subgraphs:
                self.subgraphs.pop()
            return
        if word in ("direction", "linkStyle", "click", "accTitle", "accDescr", "title"):
            return
        if word == "classDef":
            name, _, css = rest.partition(" ")
            for n in name.split(","):
                self.classes[n.strip()] = _css(css)
            return
        if word == "class":
            ids, _, name = rest.rpartition(" ")
            for ident in ids.split(","):
                self.node_class.setdefault(ident.strip(), []).append(name.strip())
            return
        if word == "style":
            ident, _, css = rest.partition(" ")
            self.node_class.setdefault(ident, []).append(_css(css))
            return
        left, i = self.group(s, 0)
        while i < len(s):
            m = _LINK.match(s, i)
            if not m:
                raise GuessError(f"Mermaid: cannot read {s[i:i + 40]!r}")
            right, i = self.group(s, m.end())
            self.link(left, right, m)
            left = right

    def link(self, left, right, m):
        k = next(k for k in "1234" if m.group(f"b{k}") is not None)
        head, tail, text = m.group(f"b{k}"), m.group(f"a{k}"), m.group(f"t{k}")
        body = m.group("body") or {"1": "--", "2": "==", "3": "-.-"}[k]
        if body.startswith("~"):
            return                                   # an invisible link only spaces the layout
        directed = bool(head) and not tail
        for a in left:
            for b in right:
                e = self.g.addEdge(a, b, directed)
                e.color, e.width = EDGE_COLOR, 3.0 if body.startswith("=") else 1.5
                if body.startswith("-.") or k == "3":
                    e.linestyle = "dotted"
                if head in ("o", "x"):
                    e.arrowhead = "circle" if head == "o" else "tee"
                if text:
                    e.label, e.labelvisible = _unquote(text), True
                self.edges += 1

    def finish(self):
        for ident, entries in self.node_class.items():
            n = self.nodes.get(ident)
            if n is None:
                continue
            for entry in entries:
                css = entry if isinstance(entry, dict) else self.classes.get(entry, {})
                if "fill" in css:
                    n.color = _color(css["fill"])
                if "stroke" in css:
                    n.strokecolor = _color(css["stroke"])
                if "color" in css:
                    n.labelcolor = _color(css["color"])


def read_mermaid(graph, text):
    """Read a Mermaid flowchart into graph: (nodes, edges, direction, {subgraph: [nodes]})."""
    stmts = _statements(text)
    if not stmts:
        raise GuessError("Mermaid: the file is empty")
    head = stmts[0].split()
    if head[0] not in ("flowchart", "graph", "flowchart-elk"):
        raise GuessError(f"Mermaid: only flowcharts (flowchart / graph) are graphs; this is a {head[0]}")
    direction = head[1].upper() if len(head) > 1 and head[1].upper() in DIRECTIONS else "TB"
    first = stmts[0][len(head[0]):].strip()
    if len(head) > 1 and head[1].upper() in DIRECTIONS:
        first = first[len(head[1]):].strip()
    for f, t in (("shape", "VARCHAR"),):
        if f not in graph.node_schema:
            graph.addNodeField(f, t, None)
    r = _Reader(graph)
    for s in ([first] if first else []) + stmts[1:]:
        r.statement(s)
    r.finish()
    groups = {}
    if r.member:
        if "cluster" not in graph.node_schema:
            graph.addNodeField("cluster", "VARCHAR", None)
        for ident, title in r.member.items():
            r.nodes[ident].cluster = title
            groups.setdefault(title, []).append(r.nodes[ident])
    return len(r.nodes), r.edges, direction, groups


def _hex(color):
    from . import colors
    rgb = colors.to_rgba_int(color)[0]
    return f"#{rgb:06x}"


def _label(s):
    return '"' + str(s).replace('"', "#quot;").replace("\n", "<br>") + '"'


def write_mermaid(graph, direction="LR", clusters="cluster"):
    """The graph as a Mermaid flowchart."""
    direction = str(direction).upper()
    if direction not in DIRECTIONS:
        raise GuessError(f"direction is one of {', '.join(DIRECTIONS)}")
    nodes = [n for n in graph._nodes_list() if n.visible]
    ids, used = {}, set()
    for n in nodes:
        base = re.sub(r"\W", "_", str(n._name)) or "n"
        if base[0].isdigit() or base in ("end", "graph", "subgraph", "style", "class", "classDef", "click"):
            base = "n_" + base
        ident, k = base, 2
        while ident in used:
            ident, k = f"{base}_{k}", k + 1
        used.add(ident)
        ids[n._id] = ident
    has_shape = "shape" in graph.node_schema

    def node(n):
        shape = (n.shape if has_shape else None) or _STYLE_SHAPE.get(int(n.style or 2) % 100 if int(n.style or 2) < 100 else 13, "rect")
        o, c = _OUT_SHAPE.get(shape, ("[", "]"))
        label = n.label if n.label is not None else n._name
        return f"{ids[n._id]}{o}{_label(label)}{c}"

    out = [f"flowchart {direction}"]
    cf = graph.node_schema.get(clusters) if clusters else None
    if cf is not None:
        groups = {}
        for n in nodes:
            groups.setdefault(cf.get(n), []).append(n)
        for i, (val, members) in enumerate(groups.items()):
            if val is None or val == "":
                continue
            title = f"{clusters} {val}" if isinstance(val, (int, float)) else val     # "louvain_class 3", not "3"
            out.append(f"    subgraph sg{i} [{_label(title)}]")
            out += [f"        {node(n)}" for n in members]
            out.append("    end")
        out += [f"    {node(n)}" for n in groups.get(None, []) + groups.get("", [])]
    else:
        out += [f"    {node(n)}" for n in nodes]
    shown = set(ids)
    for e in graph._edges_list():
        if not e.visible or e._n1._id not in shown or e._n2._id not in shown:
            continue
        thick, dotted = float(e.width or 0) >= 3, e.linestyle in ("dotted", "dashed")
        body = "-.-" if dotted else "===" if thick else "---"
        if e._directed:
            head = {"circle": "o", "tee": "x"}.get(e.arrowhead, ">")
            body = ("-.-" if dotted else "==" if thick else "--") + head
        text = f"|{_label(e.label)}|" if e.label else ""
        out.append(f"    {ids[e._n1._id]} {body}{text} {ids[e._n2._id]}")
    # colours as classes: one classDef per distinct look
    looks = {}
    for n in nodes:
        css = [f"fill:{_hex(n.color)}"]
        if n.strokecolor:
            css.append(f"stroke:{_hex(n.strokecolor)}")
        if n.labelcolor:
            css.append(f"color:{_hex(n.labelcolor)}")
        looks.setdefault(",".join(css), []).append(ids[n._id])
    for i, (css, members) in enumerate(looks.items()):
        out.append(f"    classDef c{i} {css}")
        out.append(f"    class {','.join(members)} c{i}")
    return "\n".join(out) + "\n"
