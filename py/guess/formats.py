"""Pajek (.net, .paj, .clu, .vec) reader and writer; readers for GraphML, GML
and UCINET DL, and a GraphML writer.

Pajek handling follows com/hp/hpl/guess/pajek/GuessPajekReader.java
(node names are "pajek<id>", label from the quoted name, coordinates scaled
by 1000, ``ic``/``lc``/``x_fact``/``y_fact``/shape honored).
"""
import html
import re
import shlex
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape, quoteattr

from . import ranges
from .model import scatter_position, NODE, BOOL, DOUBLE, INT, LIST, STRING, GuessError, coerce, file_column

# --------------------------------------------------------------------------
# Pajek
# --------------------------------------------------------------------------

_PAJEK_SHAPES = {"box", "ellipse", "triangle", "diamond", "circle"}
_PAJEK_HEADER = re.compile(r"\*(\w+)\s*(?::\s*(\d+))?\s*(.*)")


def _pajek_tokens(line):
    if '"' not in line and "'" not in line and "\\" not in line:   # shlex is slow; most lines need no quoting
        return line.split()
    try:
        return shlex.split(line, posix=True)
    except ValueError:
        return line.split()


def _pajek_time(toks, line):
    """(toks without [5-10,12-14] activity intervals, the intervals as a GUESS
    range list or None); "*" (no end) becomes inf."""
    spans = [t[1:-1] for t in toks if t.startswith("[") and t.endswith("]")]
    rest = [t for t in toks if not (t.startswith("[") and t.endswith("]"))]
    try:
        return rest, ranges.parse(",".join(spans).replace("*", "inf")) if spans else None
    except GuessError:
        raise GuessError(f"bad Pajek time interval in line: {line}") from None


def _pajek_field(graph, name, ftype):
    """A new node field for a partition/vector, renamed if it would clash with a built-in."""
    name = _ident(name)
    while name in graph.node_schema and graph.node_schema[name].builtin:
        name += "_"
    f = graph.addNodeField(name, ftype, False if ftype == BOOL else 0 if ftype == INT else 0.0)
    f.categorical = ftype == INT      # a partition's numbers are class labels: field >> color gives distinct colors
    return f


def _pajek_value(v, ftype, where):
    try:
        return int(float(v)) if ftype == INT else float(v)
    except ValueError:
        raise GuessError(f"{where}: {v!r} is not a number") from None


def read_pajek(graph, text, network=None):
    """Read a Pajek network (.net) or project (.paj); returns (nodes, edges).

    Handles *Vertices (2-mode "*Vertices n m" adds an INTEGER `kind` 1/2),
    *Arcs/*Edges/*Arcslist/*Edgeslist/*Matrix (":k "label"" relation numbers
    go into an edge field `relation`), [time intervals] (as ranges), and in a
    project the first *Network (network= a number from 1, or a name) plus
    every *Partition / *Permutation (INTEGER field), *Vector (DOUBLE field) and
    *Cluster (BOOLEAN field) that fits it."""
    mode = None
    reading, found, nets = True, False, 0
    n = first = row = edges = 0
    rel = None
    rel_labels = {}
    extras = []                  # (name, type, values) from *Partition / *Vector
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("%"):
            continue
        if line.startswith("*"):
            m = _PAJEK_HEADER.match(line)
            word, k, rest = (m.group(1).lower(), m.group(2), m.group(3).strip()) if m else ("", None, "")
            rest_name = (_pajek_tokens(rest) or [""])[0] if rest.startswith('"') else rest
            if word == "network":
                nets += 1
                reading = not found and (network is None or str(network) in (str(nets), rest_name))
                found = found or reading
                mode = None
            elif word == "vertices" and mode in ("partition", "vector", "permutation", "cluster"):
                pass                 # the length line of a partition/vector/...
            elif word in ("partition", "vector", "permutation", "cluster"):
                mode = word
                base = re.sub(r"\.(clu|vec|per|cls)$", "", rest_name, flags=re.I) or word
                extras.append((base, word, []))
            elif not reading:
                mode = None
            elif word == "vertices":
                sizes = [int(t) for t in rest.split()[:2] if t.isdigit()]
                n = sizes[0] if sizes else 0
                first = sizes[1] if len(sizes) > 1 else 0
                mode = "vert"
            elif word in ("arcs", "edges", "arcslist", "edgeslist", "matrix"):
                mode, row = word, 0
                rel = None
                if k is not None:
                    rel = rel_labels[k] = rest_name or k
            else:
                mode = None          # hierarchies: skipped
            continue
        if mode in ("partition", "vector", "permutation", "cluster"):
            extras[-1][2].extend(line.split())
            continue
        if mode is None:
            continue
        toks = _pajek_tokens(line)
        line_rel = rel
        if mode != "vert" and toks and toks[0].endswith(":") and toks[0][:-1].isdigit():
            line_rel = rel_labels.get(toks[0][:-1], toks[0][:-1])   # "2: 1 3" = relation 2
            toks = toks[1:]
        toks, iv = _pajek_time(toks, line)
        made = []
        if mode == "vert":
            if iv:
                graph.ranges[_pajek_vertex(graph, toks)] = iv
            else:
                _pajek_vertex(graph, toks)
        elif mode in ("edges", "arcs"):
            e = _pajek_edge(graph, toks, mode == "arcs")
            if e is not None:
                made.append(e)
                if iv:
                    graph.ranges[e] = iv
        elif mode in ("edgeslist", "arcslist"):
            for t in toks[1:]:
                made.append(graph.addEdge(_pajek_node(graph, toks[0]), _pajek_node(graph, t), mode == "arcslist"))
        elif mode == "matrix":
            row += 1
            for j, v in enumerate(toks, 1):
                w = _pajek_value(v, DOUBLE, "Pajek matrix")
                if w:
                    col = j + first if first else j
                    made.append(graph.addEdge(_pajek_node(graph, str(row)), _pajek_node(graph, str(col)),
                                              not first, weight=w))
        edges += len(made)
        if line_rel is not None:
            graph.addEdgeField("relation", STRING, None)
            for e in made:
                e.relation = line_rel
    if network is not None and not found:
        raise GuessError(f"no network {network!r} in this Pajek project")
    for i in range(1, n + 1):            # vertices declared but never listed
        _pajek_node(graph, str(i))
    if first:
        graph.addNodeField("kind", INT, 0)
        for i in range(1, n + 1):
            graph.getNodeByName(f"pajek{i}").kind = 1 if i <= first else 2
    nodes = pajek_order(graph)
    for name, what, vals in extras:
        try:
            if what == "cluster":
                read_pajek_cluster(graph, "\n".join(vals), name)
            else:
                read_pajek_values(graph, "\n".join(vals), name, DOUBLE if what == "vector" else INT,
                                  order=what == "permutation")
        except GuessError as ex:
            print(f"skipped {name}: {ex}")
    return len(graph._nodes), edges


def _pajek_node(graph, ident):
    name = "pajek" + ident
    n = graph.getNodeByName(name)
    if n is None:
        n = graph.addNode(name)
        n.x, n.y = scatter_position(name)
        n.label = ident
    return n


def _pajek_vertex(graph, toks):
    ident = toks[0]
    label = toks[1] if len(toks) > 1 else ident
    rest = toks[2:]
    p = 0
    x, y = scatter_position("pajek" + ident)
    if len(rest) >= 2:
        try:
            x = 1000 * float(rest[0])
            y = 1000 * float(rest[1])
            p = 2
        except ValueError:
            pass
    if len(rest) > p:
        try:
            float(rest[p])  # z coordinate, ignored
            p += 1
        except ValueError:
            pass
    shape = "ellipse"
    if len(rest) > p and rest[p].lower() in _PAJEK_SHAPES:
        shape = rest[p].lower()
        p += 1
    x_fact = y_fact = 1.0
    rounded = False
    color = "cornflowerblue"
    labelcolor = None
    while p < len(rest) - 1:
        key, value = rest[p].lower(), rest[p + 1]
        if key == "x_fact":
            x_fact = _float(value, 1.0)
        elif key == "y_fact":
            y_fact = _float(value, 1.0)
        elif key == "s_size":
            x_fact = y_fact = _float(value, 1.0)
        elif key == "sh":
            shape = value.lower()
        elif key == "r":
            rounded = value != "0"
        elif key == "ic":
            color = value
        elif key == "lc":
            labelcolor = value
        p += 2
    style = {"triangle": 11, "diamond": 12}.get(shape, 2)
    if shape == "box":
        style = 3 if rounded else 1
    n = graph.addNode("pajek" + ident)
    n.style = style
    n.x, n.y = x, y
    n.width, n.height = 10 * x_fact, 10 * y_fact
    n.color = color if _valid_color(color) else "cornflowerblue"
    n.strokecolor = "cadetblue"
    n.label = label
    if labelcolor and _valid_color(labelcolor):
        n.labelcolor = labelcolor
    return n


def _pajek_edge(graph, toks, directed):
    if len(toks) < 2:
        return None
    s = _pajek_node(graph, toks[0])
    t = _pajek_node(graph, toks[1])
    e = graph.addEdge(s, t, directed)
    p = 2
    if len(toks) > p:
        try:
            e.weight = float(toks[p])
            p += 1
        except ValueError:
            pass
    while p < len(toks) - 1:
        key, value = toks[p].lower(), toks[p + 1]
        if key == "c" and _valid_color(value):
            e.color = value
        elif key == "w" or key == "width":
            e.width = _float(value, 2.0)
        elif key in ("l", "label"):
            e.label = value
        elif key == "lc" and _valid_color(value):
            e.labelcolor = value
        p += 2
    return e


def _float(v, default):
    try:
        return float(v)
    except ValueError:
        return default


def _valid_color(c):
    from . import colors
    return colors.parse(c) is not None


def _ident(s):
    s = re.sub(r"\W", "_", s)
    return s if s and not s[0].isdigit() else "_" + s


def pajek_order(graph):
    """Nodes in Pajek vertex order: by number for a graph read from Pajek
    (nodes pajek1, pajek2, ...), otherwise in the graph's own order."""
    nodes = graph._nodes_list()
    if all(x._name.startswith("pajek") and x._name[5:].isdigit() for x in nodes):
        nodes.sort(key=lambda x: int(x._name[5:]))
    return nodes


def _pajek_numbers(text):
    return [v for line in text.splitlines() if not line.strip().startswith(("*", "%")) for v in line.split()]


def read_pajek_values(graph, text, name, ftype, order=False):
    """Add a node field from a .clu (INTEGER) or .vec (DOUBLE) file, one value
    per vertex in Pajek order; returns the field. order=True: a .per permutation
    (each vertex's place in an order: INTEGER, but a rank, not a class)."""
    vals = _pajek_numbers(text)
    nodes = pajek_order(graph)
    if len(vals) != len(nodes):
        raise GuessError(f"the file has {len(vals)} values but the graph has {len(nodes)} nodes")
    if order and sorted(_pajek_value(v, INT, name) for v in vals) != list(range(1, len(vals) + 1)):
        raise GuessError(f"{name}: a permutation numbers the vertices 1 to {len(vals)}, each once")
    f = _pajek_field(graph, name, ftype)
    f.categorical = ftype == INT and not order
    for node, v in zip(nodes, vals):
        setattr(node, f.name, _pajek_value(v, ftype, name))
    return f


def read_pajek_cluster(graph, text, name):
    """A .cls cluster (vertex numbers, a *Vertices line before them) as a BOOLEAN
    node field, true for its vertices; returns (field, its nodes)."""
    nodes = pajek_order(graph)
    picked = []
    for v in _pajek_numbers(text):
        i = _pajek_value(v, INT, name)
        if not 1 <= i <= len(nodes):
            raise GuessError(f"{name}: vertex {i} isn't in the graph (it has {len(nodes)} vertices)")
        picked.append(nodes[i - 1])
    f = _pajek_field(graph, name, BOOL)
    for n in picked:
        setattr(n, f.name, True)
    return f, list(dict.fromkeys(picked))


def _pajek_partition(nodes, field):
    vals = [field.get(x) for x in nodes]
    if all(v is None or isinstance(v, (int, bool)) or (isinstance(v, float) and v.is_integer()) for v in vals):
        return [0 if v is None else int(v) for v in vals]
    codes = {v: i for i, v in enumerate(sorted({str(v) for v in vals if v is not None}), 1)}
    return [0 if v is None else codes[str(v)] for v in vals]   # text classes numbered 1, 2, ... in order


def _pajek_vector(nodes, field):
    try:
        return [0.0 if field.get(x) is None else float(field.get(x)) for x in nodes]
    except (TypeError, ValueError):
        raise GuessError(f"{field.name} isn't a number field, so it can't be a Pajek vector") from None


def write_pajek_values(graph, field, kind):
    """A .clu ("partition") or .vec ("vector") file for a node field."""
    if field.kind != NODE:
        raise GuessError(f"a Pajek {kind} needs a node field; {field.name} is an edge field")
    nodes = pajek_order(graph)
    vals = _pajek_partition(nodes, field) if kind == "partition" else _pajek_vector(nodes, field)
    return f"*Vertices {len(nodes)}\n" + "".join(f"{v:.10g}\n" if kind == "vector" else f"{v}\n" for v in vals)


def _pajek_when(graph, elem):
    iv = graph.ranges.get(elem)
    return f" [{ranges.fmt(iv).replace('inf', '*')}]" if iv else ""


def write_pajek(graph, partitions=(), vectors=(), name="graph"):
    """A Pajek .net network: vertices with labels and 0..1 coordinates, then
    *Arcs (directed) and *Edges (undirected) with weights and time ranges.
    Given partition/vector fields, a .paj project with those blocks too."""
    nodes = pajek_order(graph)
    num = {x: i for i, x in enumerate(nodes, 1)}
    xs = [x.x or 0.0 for x in nodes] or [0.0]
    ys = [x.y or 0.0 for x in nodes] or [0.0]
    x0, y0 = min(xs), min(ys)
    span = max(max(xs) - x0, max(ys) - y0) or 1.0
    out = [f"*Vertices {len(nodes)}"]
    for x in nodes:
        label = str(x.label if x.label is not None else x._name).replace('"', "'")
        px = 0.05 + 0.9 * ((x.x or 0.0) - x0) / span
        py = 0.05 + 0.9 * ((x.y or 0.0) - y0) / span
        out.append(f'{num[x]} "{label}" {px:.4f} {py:.4f} 0.5{_pajek_when(graph, x)}')
    for header, directed in (("*Arcs", True), ("*Edges", False)):
        lines = [f"{num[e._n1]} {num[e._n2]} {e.weight if e.weight is not None else 1:.10g}{_pajek_when(graph, e)}"
                 for e in graph._edges_list() if e._directed == directed]
        if lines:
            out += [header] + lines
    text = "\n".join(out) + "\n"
    if not partitions and not vectors:
        return text
    text = f"*Network {name}\n{text}"
    for kind, fields in (("Partition", partitions), ("Vector", vectors)):
        for f in fields:
            text += f"\n*{kind} {f.name}\n" + write_pajek_values(graph, f, kind.lower())
    return text



# --------------------------------------------------------------------------
# GraphML
# --------------------------------------------------------------------------

_GML_TYPES = {"boolean": BOOL, "int": INT, "long": INT, "float": DOUBLE, "double": DOUBLE, "string": STRING}


def _xy_pair(v):
    """'1.5, -2' (graph-tool's vector property as text) -> (1.5, -2.0); None for anything else."""
    parts = v.split(",") if isinstance(v, str) else ()
    try:
        return (float(parts[0]), float(parts[1])) if len(parts) == 2 else None
    except ValueError:
        return None


def _fit_box(pos):
    """{key: (x, y)} at any scale -> the same shape in a 1000-wide box (GUESS's layout size)."""
    xs, ys = [p[0] for p in pos.values()], [p[1] for p in pos.values()]
    x0, y0 = min(xs, default=0.0), min(ys, default=0.0)
    s = 1000.0 / (max(max(xs, default=0.0) - x0, max(ys, default=0.0) - y0) or 1.0)
    return {k: ((x - x0) * s, (y - y0) * s) for k, (x, y) in pos.items()}


def _local(tag):
    return tag.rsplit("}", 1)[-1]


def read_graphml(graph, text):
    root = ET.fromstring(text)
    gel = next((e for e in root.iter() if _local(e.tag) == "graph"), None)
    if gel is None:
        raise GuessError("no <graph> element in GraphML")
    # a node attribute "name" (igraph's vertex names) names the nodes when every node has a different one
    name_keys = {k.get("id") for k in root.iter() if _local(k.tag) == "key" and k.get("attr.name") == "name"
                 and k.get("for", "all") in ("node", "all")}
    ids = {}
    for el in gel:
        if _local(el.tag) == "node":
            ids[el.get("id")] = next((d.text for d in el if _local(d.tag) == "data" and d.get("key") in name_keys), None)
    if not name_keys or None in ids.values():
        ids, name_keys = {i: i for i in ids}, set()
    labels = dict(ids)
    if len(set(ids.values())) < len(ids):          # repeated names (miserables' two "Woman"): Woman, Woman_2
        taken, seen, repeats = set(ids.values()), {}, []
        for i, nm in ids.items():
            seen[nm] = seen.get(nm, 0) + 1
            if seen[nm] > 1:
                k = seen[nm]
                while f"{nm}_{k}" in taken:
                    k += 1
                ids[i] = f"{nm}_{k}"
                taken.add(ids[i])
                repeats.append(ids[i])
        print(f"note: {len(repeats)} repeated node name{'s' * (len(repeats) != 1)} made unique: "
              + ", ".join(repeats[:5]) + (" ..." if len(repeats) > 5 else "") + " (labels keep the names)")
    # the GraphML id (openflights' IATA code IND) stays as a field (one named id would hide Python's id())
    keep_id = any(i != v for i, v in ids.items())
    if keep_id:
        graph.addNodeField("graphml_id", STRING, None)
    missing = {"NA"} if "<!-- Created by igraph -->" in text[:2000] else set()   # igraph writes R's NA as "NA"
    # Netzschleuder's (graph-tool's) layout: _pos "x, y", used when there are no x and y keys
    nkeys = [k for k in root.iter() if _local(k.tag) == "key" and k.get("for", "all") in ("node", "all")]
    pos_keys = set() if {"x", "y"} <= {k.get("attr.name") for k in nkeys} else \
        {k.get("id") for k in nkeys if k.get("attr.name") == "_pos"}
    pos = {}
    for el in gel:
        if pos_keys and _local(el.tag) == "node":
            p = next((_xy_pair(d.text) for d in el if _local(d.tag) == "data" and d.get("key") in pos_keys), None)
            if p is None:
                pos_keys = set()                 # some node without one: keep _pos as a field
                break
            pos[el.get("id")] = p
    pos = _fit_box(pos)                          # graph-tool's units are about one edge long
    keys = {}
    for k in root.iter():
        if _local(k.tag) != "key" or (k.get("id") in name_keys | pos_keys and k.get("for", "all") == "node"):
            continue
        kind = k.get("for", "all")
        name = _ident(k.get("attr.name") or k.get("id"))
        name = file_column(graph.edge_schema if kind == "edge" else graph.node_schema, name)   # degree -> degree_
        if name in ("width", "height") and k.get("id") not in (f"n_{name}", f"e_{name}"):
            name += "_"                          # pokemon's height is data; only GUESS's own files (n_height) size with it
        ftype = _GML_TYPES.get((k.get("attr.type") or "string").lower(), STRING)
        default = None
        for d in k:
            if _local(d.tag) == "default":
                default = d.text
        keys[k.get("id")] = (name, kind, ftype, default)
        targets = ["node", "edge"] if kind == "all" else [kind]
        for t in targets:
            if t == "node" and name not in graph.node_schema:
                graph.addNodeField(name, ftype, coerce(ftype, default))
            elif t == "edge" and name not in graph.edge_schema:
                graph.addEdgeField(name, ftype, coerce(ftype, default))
    default_directed = gel.get("edgedefault", "undirected") == "directed"
    nodes = edges = 0
    has_xy = False
    for el in gel:
        tag = _local(el.tag)
        if tag == "node":
            n = graph.addNode(ids[el.get("id")])
            n.label = labels[el.get("id")]
            if keep_id:
                n.graphml_id = el.get("id")
            if pos_keys:
                n.x, n.y = pos[el.get("id")]
                has_xy = True
            for d in el:
                if _local(d.tag) == "data" and d.get("key") in keys and d.get("key") not in name_keys:
                    name = keys[d.get("key")][0]
                    if name in ("x", "y"):
                        has_xy = True
                    _set_data(n, graph.node_schema.get(name), d.text, missing)
            nodes += 1
    for el in gel:
        if _local(el.tag) != "edge":
            continue
        directed = el.get("directed")
        directed = default_directed if directed is None else directed == "true"
        e = graph.addEdge(ids.get(el.get("source"), el.get("source")), ids.get(el.get("target"), el.get("target")), directed)
        for d in el:
            if _local(d.tag) == "data" and d.get("key") in keys:
                _set_data(e, graph.edge_schema.get(keys[d.get("key")][0]), d.text, missing)
        edges += 1
    if not has_xy:
        for n in graph._nodes_list():
            n.x, n.y = scatter_position(n._name)
    return nodes, edges


def _set_data(elem, field, text, missing=()):
    if field is None or field.readonly or text is None or text in missing:
        return
    try:
        # text keeps its spaces (fblog's " PS"), unless it is only layout whitespace
        field.set(elem, text if field.type == STRING and text.strip() else text.strip())
    except GuessError:
        pass


_GML_OUT = {STRING: "string", INT: "int", DOUBLE: "double", BOOL: "boolean", LIST: "string"}   # lists as "a,b"


def write_graphml(graph):
    nf = [f for f in graph.node_schema.values() if f.compute is None]
    ef = [f for f in graph.edge_schema.values() if f.compute is None]
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<graphml xmlns="http://graphml.graphdrawing.org/xmlns">']
    for f in nf:
        out.append(f'  <key id="n_{f.name}" for="node" attr.name="{f.name}" attr.type="{_GML_OUT[f.type]}"/>')
    for f in ef:
        out.append(f'  <key id="e_{f.name}" for="edge" attr.name="{f.name}" attr.type="{_GML_OUT[f.type]}"/>')
    out.append('  <graph edgedefault="undirected">')
    for n in graph._nodes_list():
        out.append(f"    <node id={quoteattr(n._name)}>")
        for f in nf:
            v = f.out(n)
            if v is not None:
                out.append(f'      <data key="n_{f.name}">{escape(_xml_val(v))}</data>')
        out.append("    </node>")
    for e in graph._edges_list():
        d = ' directed="true"' if e._directed else ""
        out.append(f"    <edge source={quoteattr(e._n1._name)} target={quoteattr(e._n2._name)}{d}>")
        for f in ef:
            v = f.out(e)
            if v is not None:
                out.append(f'      <data key="e_{f.name}">{escape(_xml_val(v))}</data>')
        out.append("    </edge>")
    out += ["  </graph>", "</graphml>"]
    return "\n".join(out) + "\n"


def _xml_val(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    return ",".join(map(str, v)) if isinstance(v, list) else str(v)


# --------------------------------------------------------------------------
# GML (Graph Modeling Language: networkx, igraph, yEd, Cytoscape, Gephi)
#   graph [ directed 1  node [ id 1 label "a" graphics [ x 0 y 0 fill "#ff0000" ] ]
#           edge [ source 1 target 2 weight 3 ] ]
# --------------------------------------------------------------------------

_GML_TOKEN = re.compile(r'\s+|#[^\n]*|"((?:[^"\\]|\\.)*)"|(\[)|(\])|([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)(?![\w.])|([A-Za-z_][\w.]*)|(\S)')


def _gml_parse(text):
    """GML text → nested lists of (key, value); a value is a number, a string
    or such a list. Tolerant: duplicate keys, comments, any key names."""
    stack = [[]]
    key = None
    for m in _GML_TOKEN.finditer(text):
        string, opn, close, number, word, other = m.groups()
        if string is None and not (opn or close or number or word or other):
            continue        # whitespace or a # comment
        if word is not None and key is None:
            key = word
            continue
        if other is not None:
            raise GuessError(f"GML: unexpected {other!r} near {text[max(0, m.start() - 20):m.start() + 20]!r}")
        if close:
            if len(stack) == 1:
                raise GuessError("GML: unbalanced ']'")
            done = stack.pop()
            stack[-1][-1] = (stack[-1][-1][0], done)
            continue
        if key is None:
            raise GuessError(f"GML: a value without a key near {text[max(0, m.start() - 20):m.start() + 20]!r}")
        if opn:
            stack[-1].append((key, None))
            stack.append([])
        elif string is not None:
            stack[-1].append((key, html.unescape(string.replace('\\"', '"'))))
        elif number is not None:
            stack[-1].append((key, float(number) if re.search(r"[.eE]", number) else int(number)))
        else:
            stack[-1].append((key, word))      # a bare word as a value
        key = None
    if len(stack) != 1:
        raise GuessError("GML: missing ']'")
    return stack[0]


_GML_SHAPES = {"ellipse": 2, "oval": 2, "circle": 2, "rectangle": 1, "rect": 1, "box": 1,
               "roundrectangle": 3, "triangle": 11, "diamond": 12, "hexagon": 13, "octagon": 14}


def _gml_type(values):
    vals = [v for v in values if v is not None]
    if vals and all(isinstance(v, int) for v in vals):
        return INT
    if vals and all(isinstance(v, (int, float)) for v in vals):
        return DOUBLE
    return STRING


def read_gml(graph, text):
    top = _gml_parse(text)
    gl = next((v for k, v in top if k.lower() == "graph" and isinstance(v, list)), None)
    if gl is None:
        raise GuessError("not a GML file (no 'graph [ ... ]')")
    directed = any(k.lower() == "directed" and v == 1 for k, v in gl)
    nodes = [dict(_flat(v)) for k, v in gl if k.lower() == "node" and isinstance(v, list)]
    edges = [dict(_flat(v)) for k, v in gl if k.lower() == "edge" and isinstance(v, list)]
    if not nodes and not edges:
        raise GuessError("GML: no nodes or edges")
    # names: a name attribute (igraph's and graph-tool's vertex names), else labels, when every node has a
    # different one; else the ids ("n" + a numeric id). shortcut: repeats fall back to ids, as GraphML's don't
    def unique(key):
        vals = [n.get(key) for n in nodes]
        return all(isinstance(v, str) and v for v in vals) and len(set(vals)) == len(vals)
    key = "name" if unique("name") else "label" if unique("label") else None
    def name_of(n):
        if key:
            return n[key]
        i = n.get("id")
        return f"n{i}" if isinstance(i, (int, float)) else str(i)
    by_id = {}
    STRUCT_N = {"id", "label", "graphics.x", "graphics.y", "graphics.w", "graphics.h", "graphics.fill",
                "graphics.type", "graphics.outline"}
    # Netzschleuder's (graph-tool's) layout: _pos "x, y", used when there are no graphics coordinates
    pos = {} if any("graphics.x" in n for n in nodes) else \
        {i: p for i, n in enumerate(nodes) if (p := _xy_pair(n.get("_pos"))) is not None}
    if key == "name":
        STRUCT_N = STRUCT_N | {"name"}            # it names the nodes (and labels them, below)
    if len(pos) < len(nodes):
        pos = {}                                 # some nodes without one: the file has no usable layout
    else:
        STRUCT_N = STRUCT_N | {"_pos"}
        pos = _fit_box(pos)                      # graph-tool's units are about one edge long
    STRUCT_E = {"source", "target", "id", "graphics.fill", "graphics.width"}
    _fields(graph, graph.node_schema, graph.addNodeField, nodes, STRUCT_N)
    _fields(graph, graph.edge_schema, graph.addEdgeField, edges, STRUCT_E)
    has_xy = False
    for i, rec in enumerate(nodes):
        n = graph.addNode(name_of(rec))
        by_id[rec.get("id")] = n
        if isinstance(rec.get("label"), str):
            n.label = rec["label"]
        elif key == "name":
            n.label = rec["name"]
        if isinstance(rec.get("graphics.x"), (int, float)) and isinstance(rec.get("graphics.y"), (int, float)):
            n.x, n.y = float(rec["graphics.x"]), float(rec["graphics.y"])
            has_xy = True
        elif i in pos:
            n.x, n.y = pos[i]
            has_xy = True
        for k, attr in (("graphics.w", "width"), ("graphics.h", "height")):
            if isinstance(rec.get(k), (int, float)) and rec[k] > 0:
                setattr(n, attr, float(rec[k]))
        if isinstance(rec.get("graphics.fill"), str) and _valid_color(rec["graphics.fill"]):
            n.color = rec["graphics.fill"]
        shape = _GML_SHAPES.get(str(rec.get("graphics.type", "")).lower())
        if shape:
            n.style = shape
        _set_fields(graph.node_schema, n, rec, STRUCT_N)
    count_e = 0
    for rec in edges:
        a, b = by_id.get(rec.get("source")), by_id.get(rec.get("target"))
        if a is None or b is None:
            continue
        e = graph.addEdge(a._name, b._name, directed)
        if isinstance(rec.get("graphics.fill"), str) and _valid_color(rec["graphics.fill"]):
            e.color = rec["graphics.fill"]
        if isinstance(rec.get("graphics.width"), (int, float)) and rec["graphics.width"] > 0:
            e.width = float(rec["graphics.width"])
        _set_fields(graph.edge_schema, e, rec, STRUCT_E)
        count_e += 1
    if not has_xy:
        for n in graph._nodes_list():
            n.x, n.y = scatter_position(n._name)
    return len(nodes), count_e


def _flat(items, prefix=""):
    """Node/edge attributes, with nested lists one level deep as "graphics.x"."""
    for k, v in items:
        if isinstance(v, list):
            if not prefix:
                yield from _flat(v, k + ".")
        else:
            yield prefix + k, v


def _gml_field_name(key):
    return _ident(key.replace(".", "_"))


def _gml_col(schema, key):
    """The field for a GML attribute: degree -> degree_; a plain width or height is data
    (pokemon's height), since GML sizes nodes with graphics [ w h ]."""
    name = file_column(schema, _gml_field_name(key))
    return name + "_" if name in ("width", "height") else name


def _fields(graph, schema, add, recs, skip):
    keys = {}
    for r in recs:
        for k, v in r.items():
            if k not in skip:
                keys.setdefault(k, []).append(v)
    for k, vals in keys.items():
        name = _gml_col(schema, k)
        if name not in schema:
            ftype = _gml_type(vals)
            add(name, ftype, coerce(ftype, None))


def _set_fields(schema, elem, rec, skip):
    for k, v in rec.items():
        if k in skip:
            continue
        f = schema.get(_gml_col(schema, k))
        if f is None or f.readonly:
            continue
        try:
            f.set(elem, v)
        except (GuessError, TypeError, ValueError):
            pass


def write_gml(graph):
    """The graph as GML (networkx/igraph/yEd/Cytoscape read it)."""
    def val(v):
        if isinstance(v, bool):
            return "1" if v else "0"
        if isinstance(v, (int, float)):
            return repr(v)
        return '"' + html.escape(str(v), quote=True) + '"'
    nf = [f for f in graph.node_schema.values() if f.compute is None and f.name not in ("name", "x", "y", "width", "height", "color", "label")]
    ef = [f for f in graph.edge_schema.values() if f.compute is None and f.name not in ("node1", "node2", "source", "destination", "directed", "color", "width")]
    from . import colors
    directed = any(e._directed for e in graph._edges_list())
    out = ["graph [", f"  directed {1 if directed else 0}"]
    ids = {}
    for i, n in enumerate(graph._nodes_list()):
        ids[n] = i
        out += ["  node [", f"    id {i}", f"    label {val(n.label or n._name)}"]
        for f in nf:
            v = f.out(n)
            if v is not None and not (isinstance(v, float) and v != v):
                out.append(f"    {_gml_field_name(f.name)} {val(v)}")
        rgb, _a = colors.to_rgba_int(n.color)
        out += ["    graphics [", f"      x {n.x!r}", f"      y {n.y!r}", f"      w {float(n.width)!r}",
                f"      h {float(n.height)!r}", f'      fill "#{rgb:06x}"', "    ]", "  ]"]
    for e in graph._edges_list():
        out += ["  edge [", f"    source {ids[e._n1]}", f"    target {ids[e._n2]}"]
        for f in ef:
            v = f.out(e)
            if v is not None and not (isinstance(v, float) and v != v):
                out.append(f"    {_gml_field_name(f.name)} {val(v)}")
        rgb, _a = colors.to_rgba_int(e.color)
        out += ["    graphics [", f'      fill "#{rgb:06x}"', f"      width {float(e.width)!r}", "    ]", "  ]"]
    out.append("]")
    return "\n".join(out) + "\n"


# --------------------------------------------------------------------------
# UCINET DL (fullmatrix, edgelist1, nodelist1)
# --------------------------------------------------------------------------

def _symmetric_to_undirected(graph):
    """UCINET and NetDraw have only directed ties, and draw an undirected network as a symmetric
    one: when every tie has its reverse with the same values, keep one undirected edge per pair
    (so a network written both ways comes back as it was). Returns the edge count."""
    edges = graph._edges_list()
    pair = {}
    for e in edges:
        if not e._directed or (e._n1._id, e._n2._id) in pair:
            return len(edges)                          # already mixed, or parallel ties: leave as read
        pair[(e._n1._id, e._n2._id)] = e
    if not edges or any(pair.get((e._n2._id, e._n1._id)) is None
                        or pair[(e._n2._id, e._n1._id)]._vals != e._vals for e in edges):
        return len(edges)
    for e in edges:
        if e._n1._id <= e._n2._id:                     # keep a -> b, drop its b -> a
            back = pair[(e._n2._id, e._n1._id)]
            if back is not e:
                graph.removeEdge(back)
            object.__setattr__(e, "_directed", False)
            graph._n_directed -= 1
    graph._version += 1
    return len(graph._edges)


def read_dl(graph, text):
    m = re.search(r"\bdata\s*:", text, re.I)
    if not text.lstrip().lower().startswith("dl") or not m:
        raise GuessError("not a DL file (needs 'dl' header and 'data:' section)")
    head, body = text[:m.start()], text[m.end():]
    nm = re.search(r"\bn\s*=\s*(\d+)", head, re.I)
    if not nm:
        raise GuessError("DL file must declare n=")
    n = int(nm.group(1))
    fm = re.search(r"\bformat\s*=\s*(\w+)", head, re.I)
    fmt = fm.group(1).lower() if fm else "fullmatrix"
    lm = re.search(r"\blabels\s*:(.*)", head, re.I | re.S)
    labels = lm.group(1).replace(",", " ").split() if lm else []
    if len(labels) < n:
        labels = [f"n{k + 1}" for k in range(n)]
    nodes = []
    for lab in labels[:n]:
        nd = graph.addNode(_ident(lab))
        nd.label = lab
        nd.x, nd.y = scatter_position(nd._name)
        nodes.append(nd)
    by_label = dict(zip(labels, nodes))

    def node_for(tok):
        if tok in by_label:
            return by_label[tok]
        return nodes[int(tok) - 1]

    edges = 0
    if fmt == "fullmatrix":
        vals = body.replace(",", " ").split()
        for k, v in enumerate(vals[: n * n]):
            if float(v) != 0:
                graph.addEdge(nodes[k // n], nodes[k % n], True, weight=float(v))
                edges += 1
    elif fmt == "edgelist1":
        for line in body.splitlines():
            toks = line.replace(",", " ").split()
            if len(toks) >= 2:
                w = float(toks[2]) if len(toks) > 2 else 1.0
                graph.addEdge(node_for(toks[0]), node_for(toks[1]), True, weight=w)
                edges += 1
    elif fmt == "nodelist1":
        for line in body.splitlines():
            toks = line.replace(",", " ").split()
            for t in toks[1:]:
                graph.addEdge(node_for(toks[0]), node_for(t), True)
                edges += 1
    else:
        raise GuessError(f"unsupported DL format: {fmt}")
    return n, _symmetric_to_undirected(graph)


# ---- NetDraw VNA ---------------------------------------------------------------------

def _vna_value(v):
    return v[1:-1] if len(v) > 1 and v[0] == v[-1] == '"' else v


def read_vna(graph, text):
    """Read a NetDraw .vna file; returns (nodes, edges). Sections: *Node data (an
    ID column, then attributes: node fields), *Node properties (x, y, color as
    a Windows BGR number, size, shortlabel, active), *Tie data (from, to, then one
    column per relation: edge fields; a row whose relation values are all 0 is
    no tie) and *Tie properties (color, size, active). Ties are directed, unless
    every tie has its reverse with the same values (a symmetric network): then one
    undirected edge per pair. With one numeric relation its value is also the weight."""
    from .gexf import _infer
    sections, cur = {}, None
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("*"):
            cur = sections.setdefault(line[1:].strip().lower(), [])
            continue
        if cur is not None:
            try:
                cur.append([_vna_value(t) for t in shlex.split(line, posix=False)])
            except ValueError:
                cur.append(line.split())
    if "tie data" not in sections and "node data" not in sections:
        raise GuessError("not a VNA file: no *Node data or *Tie data section")

    def node(ident):
        n = graph.getNodeByName(ident)
        if n is None:
            n = graph.addNode(ident)
            n.label = ident
            n.x, n.y = scatter_position(ident)
        return n

    def table(key):
        rows = sections.get(key) or []
        return ([h.lower() for h in rows[0]], rows[0], rows[1:]) if rows else ([], [], [])

    def add_fields(add, schema, head, rows, skip):
        out = {}
        for k, h in enumerate(head):
            if h.lower() in skip:
                continue
            name = _ident(h)
            if name in schema and schema[name].builtin:
                name += "_"
            ftype = _infer([r[k] if k < len(r) else "" for r in rows])
            if name not in schema:
                add(name, ftype, None)
            out[k] = (name, ftype)
        return out

    def setv(x, name, ftype, v):
        if v != "":
            setattr(x, name, coerce(ftype, v))

    def bgr(v):
        try:
            c = int(float(v))
        except ValueError:
            return None
        return f"{c & 255},{(c >> 8) & 255},{(c >> 16) & 255}"

    low, head, rows = table("node data")
    fields = add_fields(graph.addNodeField, graph.node_schema, head, rows, {"id"})
    for r in rows:
        if r:
            n = node(r[0])
            for k, (name, ftype) in fields.items():
                if k < len(r):
                    setv(n, name, ftype, r[k])
    low, head, rows = table("node properties")
    for r in rows:
        if not r:
            continue
        n = node(r[0])
        p = dict(zip(low, r))
        try:
            if "x" in p and "y" in p:
                n.x, n.y = float(p["x"]), float(p["y"])
            if "size" in p:
                n.size = float(p["size"])
        except ValueError:
            pass
        if bgr(p.get("color", "")):
            n.color = bgr(p["color"])
        if p.get("shortlabel"):
            n.label = p["shortlabel"]
        if p.get("active", "").lower() == "false":
            n.visible = False
    low, head, rows = table("tie data")
    ne = 0
    ties = {}
    if rows:
        if len(head) < 2:
            raise GuessError("VNA *Tie data needs from and to columns")
        if "weight" not in graph.edge_schema:
            graph.addEdgeField("weight", DOUBLE, 1.0)
        fields = add_fields(graph.addEdgeField, graph.edge_schema, head[2:], rows and [r[2:] for r in rows], {"weight"})
        nums = [k for k, (_n, t) in fields.items() if t in (INT, DOUBLE)]
        wk = next((k for k, h in enumerate(low[2:]) if h == "weight"), None)   # a weight column: the weight
        if wk is not None:
            nums = [wk]
        for r in rows:
            if len(r) < 2:
                continue
            vals = r[2:]
            if nums and all(k < len(vals) and vals[k] not in ("",) and float(vals[k]) == 0 for k in nums):
                continue
            e = graph.addEdge(node(r[0]), node(r[1]), True)
            for k, (name, ftype) in fields.items():
                if k < len(vals):
                    setv(e, name, ftype, vals[k])
            if len(nums) == 1 and nums[0] < len(vals) and vals[nums[0]] != "":
                e.weight = float(vals[nums[0]])
            ties[(r[0], r[1])] = e
            ne += 1
    low, head, rows = table("tie properties")
    for r in rows:
        e = ties.get((r[0], r[1])) if len(r) > 1 else None
        if e is None:
            continue
        p = dict(zip(low, r))
        if bgr(p.get("color", "")):
            e.color = bgr(p["color"])
        if p.get("active", "").lower() == "false":
            e.visible = False
    return len(graph._nodes), _symmetric_to_undirected(graph)


# ---- Tulip TLP ---------------------------------------------------------------------

_TLP_TOKEN = re.compile(r'\s*(?:(\()|(\))|"((?:[^"\\]|\\.)*)"|([^\s()"]+))', re.S)


def _tlp_tree(text):
    """The TLP s-expression as nested lists; strings are (str,) tuples-free: plain str."""
    stack, cur, pos = [], [], 0
    text = re.sub(r";[^\n]*", "", text)           # ; comments
    while pos < len(text):
        m = _TLP_TOKEN.match(text, pos)
        if not m or m.end() == pos:
            break
        pos = m.end()
        if m.group(1):
            stack.append(cur)
            cur = []
        elif m.group(2):
            if not stack:
                raise GuessError("TLP: a ')' without its '('")
            done, cur = cur, stack.pop()
            cur.append(done)
        elif m.group(3) is not None:
            cur.append(re.sub(r"\\(.)", r"\1", m.group(3)))
        elif m.group(4):
            cur.append(m.group(4))
    if stack:
        raise GuessError("TLP: the file ends inside a '(' (cut short?)")
    return cur


def _tlp_ids(items):
    out = []
    for t in items:
        if isinstance(t, str) and ".." in t:
            a, b = t.split("..", 1)
            out.extend(range(int(a), int(b) + 1))
        elif isinstance(t, str):
            out.append(int(t))
    return out


def _tlp_tuple(v):
    return [float(x) for x in re.findall(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", v)]


def read_tlp(graph, text):
    """Read a Tulip .tlp file; returns (nodes, edges). Nodes and (directed) edges
    (a bool property "directed" marks undirected edges false; a unique string
    property "name" names the nodes, as exportTLP writes them);
    viewLabel, viewLayout (positions, y flipped), viewColor and viewSize set the
    label, position, color and size of the nodes (and edges) that give one;
    other properties become fields (bool, int, double/metric, string, others as
    text); a node in a subgraph (cluster) gets the innermost one's name in the
    node field `tlp_subgraph`."""
    top = _tlp_tree(text)
    if not top or not isinstance(top[0], list) or not top[0] or top[0][0] != "tlp":
        raise GuessError("not a Tulip TLP file: it should start with (tlp \"2.3\" ...")
    items = [x for x in top[0][1:] if isinstance(x, list) and x]
    nodes = {}

    def node(i):
        if i not in nodes:
            nodes[i] = graph.addNode(f"n{i}")
            nodes[i].label = str(i)
            nodes[i].x, nodes[i].y = scatter_position(f"n{i}")
        return nodes[i]

    edges = {}
    for it in items:
        if it[0] == "nodes":
            for i in _tlp_ids(it[1:]):
                node(i)
        elif it[0] == "nb_nodes":
            for i in range(int(it[1])):
                node(i)
        elif it[0] == "edge" and len(it) >= 4:
            edges[int(it[1])] = graph.addEdge(node(int(it[2])), node(int(it[3])), True)
    types = {"bool": BOOL, "int": INT, "double": DOUBLE, "metric": DOUBLE, "string": STRING}

    def subgraphs(item, owner):
        for x in item:
            if isinstance(x, list) and x and x[0] in ("cluster", "graph"):
                name = next((s for s in x[2:3] if isinstance(s, str)), None) or f"subgraph {x[1]}"
                for y in x:
                    if isinstance(y, list) and y and y[0] == "nodes":
                        for i in _tlp_ids(y[1:]):
                            if i in nodes:
                                owner[i] = name
                subgraphs(x, owner)
    owner = {}
    subgraphs(items, owner)
    if owner:
        graph.addNodeField("tlp_subgraph", STRING, None)
        for i, name in owner.items():
            nodes[i].tlp_subgraph = name
    for it in items:
        if it[0] != "property" or len(it) < 4:
            continue
        ptype, pname = str(it[2]).lower(), str(it[3])
        default = next((x for x in it if isinstance(x, list) and x and x[0] == "default"), None)
        vals = [(x[0], int(x[1]), x[2]) for x in it[4:]
                if isinstance(x, list) and len(x) >= 3 and x[0] in ("node", "edge")]
        if pname == "directed" and ptype == "bool":     # GUESS writes undirected edges as false
            d = default[2] if default and len(default) > 2 else "true"
            given = {i: v for k, i, v in vals if k == "edge"}
            for i, e in edges.items():
                if str(given.get(i, d)).lower() == "false" and e._directed:
                    object.__setattr__(e, "_directed", False)
                    graph._n_directed -= 1
            graph._version += 1
            continue
        if pname == "name" and ptype == "string":       # GUESS writes the node names: use them when unique
            names = {i: v for k, i, v in vals if k == "node" and i in nodes}
            if len(names) == len(nodes) and len(set(names.values())) == len(names) and all(names.values()):
                for i in names:                         # two passes: a name may be another node's n<i>
                    graph.renameNode(nodes[i], f"__tlp_{i}")
                for i, v in names.items():
                    graph.renameNode(nodes[i], v)
                continue
        view = {"viewLabel": "label", "viewLayout": "pos", "viewColor": "color", "viewSize": "size"}.get(pname)
        if view is None and pname.startswith("view"):
            continue                                  # Tulip's other drawing settings (shape, font, ...)
        if pname == "weight" and ptype in ("double", "int", "metric"):
            for k, i, v in vals:
                if k == "edge" and i in edges:
                    edges[i].weight = float(v)
            continue
        if view is None:
            ftype = types.get(ptype, STRING)
            name = _ident(pname)
            for kind, schema, add in (("node", graph.node_schema, graph.addNodeField),
                                      ("edge", graph.edge_schema, graph.addEdgeField)):
                d = default[1 if kind == "node" else 2] if default and len(default) > 2 else None
                if not any(k == kind for k, _i, _v in vals) and d in (None, "", "0", "false"):
                    continue
                nm = name + "_" if name in schema and schema[name].builtin else name
                if nm not in schema:
                    add(nm, ftype, coerce(ftype, d) if d not in (None, "") else None)
                elems = nodes if kind == "node" else edges
                for k, i, v in vals:
                    if k == kind and i in elems:
                        setattr(elems[i], nm, coerce(ftype, v))
            continue
        for k, i, v in vals:
            x = (nodes if k == "node" else edges).get(i)
            if x is None:
                continue
            if view == "label":
                x.label = v
            elif view == "pos" and k == "node":
                p = _tlp_tuple(v)
                if len(p) >= 2:
                    x.x, x.y = 50 * p[0], -50 * p[1]
            elif view == "color":
                c = [int(t) for t in _tlp_tuple(v)]
                if len(c) >= 3:
                    x.color = ",".join(map(str, c[:4]))
            elif view == "size" and k == "node":
                p = _tlp_tuple(v)
                if p:
                    x.size = 10 * max(p[:2])
    return len(nodes), len(edges)
