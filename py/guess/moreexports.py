"""Exports for formats GUESS already reads: TGF, SIF, NNF, XGMML, UCINET DL,
NetDraw VNA, Tulip TLP, Pajek permutations (.per) and clusters (.cls), Excel
and RDF (N-Triples). Each writes what the matching makeFrom... reads back.

    exportTGF("g.tgf")      exportSIF("g.sif")      exportNNF("g.nnf")
    exportXGMML("g.xgmml")  exportDL("g.dl")        exportVNA("g.vna")
    exportTLP("g.tlp")      exportExcel("g.xlsx")   exportRDF("g.nt")
    exportPermutation(degree)       exportCluster(degree > 3)
"""
import io
import os
import urllib.parse
import zipfile
from xml.sax.saxutils import escape, quoteattr

from . import colors
from .cyformats import _SHAPES_OUT, _hex
from .formats import pajek_order, write_pajek, write_pajek_values
from .model import BOOL, DOUBLE, INT, NODE, Field, GuessError, Node, elements_of, note
from .webexport import _offer_bytes, _offer_text


def _fields(schema):
    """The user's own fields (not built-in or computed ones)."""
    return [f for f in schema.values() if not f.builtin and f.compute is None]


def _label(n):
    return str(n.label if n.label not in (None, "") else n._name)


def _both_ways(graph):
    """(source, target, edge) per tie: an undirected edge both ways, for formats whose ties are directed."""
    for e in graph._edges_list():
        yield e._n1, e._n2, e
        if not e._directed and e._n1 is not e._n2:
            yield e._n2, e._n1, e


def _interaction(graph, e):
    for k in ("interaction", "relation", "predicate"):
        v = getattr(e, k, None) if k in graph.edge_schema else None
        if v not in (None, ""):
            return str(v)
    return str(e.label) if e.label not in (None, "") else "interacts with"


def write_tgf(graph):
    out = [f"{n._name} {_label(n)}" for n in graph._nodes_list()] + ["#"]
    out += [f"{e._n1._name} {e._n2._name}" + (f" {e.label}" if e.label not in (None, "") else "")
            for e in graph._edges_list()]
    return "\n".join(out) + "\n"


def write_sif(graph):
    linked = {n for e in graph._edges_list() for n in (e._n1, e._n2)}
    out = [f"{e._n1._name}\t{_interaction(graph, e)}\t{e._n2._name}" for e in graph._edges_list()]
    out += [n._name for n in graph._nodes_list() if n not in linked]
    return "\n".join(out) + "\n"


def write_nnf(graph, network="graph"):
    linked = {n for e in graph._edges_list() for n in (e._n1, e._n2)}
    has_net = "network" in graph.edge_schema
    out = [f"{(e.network if has_net and e.network else network)}\t{e._n1._name}\t{_interaction(graph, e)}\t{e._n2._name}"
           for e in graph._edges_list()]
    out += [f"{network}\t{n._name}" for n in graph._nodes_list() if n not in linked]
    return "\n".join(out) + "\n"


_XG_TYPE = {INT: "integer", DOUBLE: "real", BOOL: "boolean"}


def _att(f, x):
    v = f.out(x)
    if v is None:
        return ""
    t = _XG_TYPE.get(f.type, "string")
    v = ("1" if v else "0") if t == "boolean" else str(v)
    return f"<att name={quoteattr(f.name)} type=\"{t}\" value={quoteattr(v)}/>"


def write_xgmml(graph, title="GUESS"):
    directed = any(e._directed for e in graph._edges_list())
    nf, ef = _fields(graph.node_schema), _fields(graph.edge_schema)
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           f'<graph label={quoteattr(title)} directed="{int(directed)}" xmlns="http://www.cs.rpi.edu/XGMML">']
    for n in graph._nodes_list():
        shape = _SHAPES_OUT.get(int(n.style or 2), "ellipse").upper().replace("-", "_")
        out.append(f'<node id="n{n._id}" label={quoteattr(_label(n))}>'
                   f'<att name="name" type="string" value={quoteattr(n._name)}/>' + "".join(_att(f, n) for f in nf)
                   + f'<graphics type="{shape}" x="{n.x:g}" y="{n.y:g}" w="{n.width:g}" h="{n.height:g}" '
                   f'fill="{_hex(n.color)}" outline="{_hex(n.strokecolor)}"/></node>')
    for e in graph._edges_list():
        lab = f" label={quoteattr(str(e.label))}" if e.label not in (None, "") else ""
        out.append(f'<edge id="e{e._id}" source="n{e._n1._id}" target="n{e._n2._id}" directed="{int(e._directed)}"{lab}>'
                   + f'<att name="weight" type="real" value="{e.weight if e.weight is not None else 1:g}"/>'
                   + "".join(_att(f, e) for f in ef)
                   + f'<graphics fill="{_hex(e.color)}" width="{e.width:g}"/></edge>')
    return "\n".join(out + ["</graph>"]) + "\n"


def write_dl(graph):
    nodes = graph._nodes_list()
    out = [f"dl n={len(nodes)} format=edgelist1", "labels:", ",".join(n._name for n in nodes), "data:"]
    out += [f"{a._name} {b._name} {e.weight if e.weight is not None else 1:g}" for a, b, e in _both_ways(graph)]
    return "\n".join(out) + "\n"


def _vq(v):
    """A VNA value: quoted when it has spaces (no quotes inside)."""
    s = "" if v is None else ("TRUE" if v is True else "FALSE" if v is False else str(v))
    s = s.replace('"', "'")
    return f'"{s}"' if not s or any(c.isspace() for c in s) else s


def write_vna(graph):
    nf = [f for f in _fields(graph.node_schema)]
    ef = [f for f in _fields(graph.edge_schema) if f.type not in (INT, DOUBLE)]   # one number per tie: its weight
    out = ["*Node data", " ".join(["ID"] + [_vq(f.name) for f in nf])]
    out += [" ".join([_vq(n._name)] + [_vq(f.out(n)) for f in nf]) for n in graph._nodes_list()]
    out += ["*Node properties", "ID x y color size shortlabel active"]
    for n in graph._nodes_list():
        r, g, b, _a = colors.parse(n.color, (100, 149, 237, 255))
        bgr = r | (g << 8) | (b << 16)
        out.append(" ".join([_vq(n._name), f"{n.x:g}", f"{n.y:g}", str(bgr), f"{n.size:g}", _vq(_label(n)),
                             "TRUE" if n.visible is not False else "FALSE"]))
    out += ["*Tie data", " ".join(["from", "to", "weight"] + [_vq(f.name) for f in ef])]
    out += [" ".join([_vq(a._name), _vq(b._name), f"{e.weight if e.weight is not None else 1:g}"]
                     + [_vq(f.out(e)) for f in ef]) for a, b, e in _both_ways(graph)]
    return "\n".join(out) + "\n"


def _tq(v):
    return '"' + str(v).replace("\\", "\\\\").replace('"', '\\"') + '"'


_TLP_TYPE = {INT: "int", DOUBLE: "double", BOOL: "bool"}


def write_tlp(graph):
    nodes = graph._nodes_list()
    num = {n: i for i, n in enumerate(nodes)}
    edges = [(e._n1, e._n2, e) for e in graph._edges_list()]   # once each: "directed" below says which way
    out = ['(tlp "2.3"', f"(nb_nodes {len(nodes)})", f"(nodes 0..{len(nodes) - 1})" if nodes else "(nodes)"]
    out += [f"(edge {k} {num[a]} {num[b]})" for k, (a, b, _e) in enumerate(edges)]

    def prop(ptype, name, default, node_vals, edge_vals=()):
        out.append(f"(property 0 {ptype} {_tq(name)}")
        out.append(f"  (default {_tq(default)} {_tq(default)})")
        out.extend(f"  (node {i} {_tq(v)})" for i, v in node_vals)
        out.extend(f"  (edge {i} {_tq(v)})" for i, v in edge_vals)
        out.append(")")

    def rgba(c):
        return "({},{},{},{})".format(*colors.parse(c, (100, 149, 237, 255)))

    prop("string", "name", "", [(num[n], n._name) for n in nodes])        # read back as the node names
    if any(not e._directed for e in graph._edges_list()):   # Tulip's edges all have a direction
        prop("bool", "directed", "true", (), [(k, "false") for k, (_a, _b, e) in enumerate(edges) if not e._directed])
    prop("string", "viewLabel", "", [(num[n], _label(n)) for n in nodes])
    prop("layout", "viewLayout", "(0,0,0)", [(num[n], f"({n.x / 50:g},{-n.y / 50:g},0)") for n in nodes])
    prop("color", "viewColor", "(0,0,0,255)", [(num[n], rgba(n.color)) for n in nodes],
         [(k, rgba(e.color)) for k, (_a, _b, e) in enumerate(edges)])
    prop("double", "weight", "1", (), [(k, f"{e.weight if e.weight is not None else 1:g}") for k, (_a, _b, e) in enumerate(edges)])
    prop("size", "viewSize", "(1,1,1)", [(num[n], f"({n.size / 10:g},{n.size / 10:g},{n.size / 10:g})") for n in nodes])

    def tv(f, v):
        return ("true" if v else "false") if f.type == BOOL else v

    for f in _fields(graph.node_schema):
        prop(_TLP_TYPE.get(f.type, "string"), f.name, "", [(num[n], tv(f, f.out(n))) for n in nodes if f.get(n) is not None])
    for f in _fields(graph.edge_schema):
        if f.name not in graph.node_schema:      # one property per name in Tulip
            prop(_TLP_TYPE.get(f.type, "string"), f.name, "", (),
                 [(k, tv(f, f.out(e))) for k, (_a, _b, e) in enumerate(edges) if f.get(e) is not None])
    return "\n".join(out + [")"]) + "\n"


def write_permutation(graph, field):
    if field.kind != NODE:
        raise GuessError(f"a Pajek permutation needs a node field; {field.name} is an edge field")
    nodes = pajek_order(graph)
    order = sorted(range(len(nodes)), key=lambda i: (field.get(nodes[i]) is None, _key(field.get(nodes[i])), i))
    place = [0] * len(nodes)
    for rank, i in enumerate(order, 1):
        place[i] = rank
    return f"*Vertices {len(nodes)}\n" + "".join(f"{p}\n" for p in place)


def _key(v):
    return (0, v, "") if isinstance(v, (int, float)) else (1, 0, str(v))


def write_cluster(graph, members):
    nodes = pajek_order(graph)
    num = {n: i for i, n in enumerate(nodes, 1)}
    picked = sorted(num[n] for n in set(members))
    return f"*Vertices {len(picked)}\n" + "".join(f"{i}\n" for i in picked)


def _col(k):
    s = ""
    k += 1
    while k:
        k, r = divmod(k - 1, 26)
        s = chr(65 + r) + s
    return s


def write_xlsx(sheets):
    """A minimal .xlsx: {sheet name: rows}; text inline, numbers and booleans typed."""
    def cell(ref, v):
        if v is None or v == "":
            return ""
        if isinstance(v, bool):
            return f'<c r="{ref}" t="b"><v>{int(v)}</v></c>'
        if isinstance(v, (int, float)):
            return f'<c r="{ref}"><v>{v!r}</v></c>'
        return f'<c r="{ref}" t="inlineStr"><is><t xml:space="preserve">{escape(str(v))}</t></is></c>'
    main = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        names = list(sheets)
        z.writestr("[Content_Types].xml",
                   '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="xml" ContentType="application/xml"/>'
                   '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
                   + "".join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/'
                             'vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' for i in range(1, len(names) + 1))
                   + "</Types>")
        z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   f'<Relationship Id="rId1" Type="{rel}/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr("xl/workbook.xml", f'<?xml version="1.0" encoding="UTF-8"?><workbook xmlns="{main}" xmlns:r="{rel}"><sheets>'
                   + "".join(f'<sheet name={quoteattr(n[:31])} sheetId="{i}" r:id="rId{i}"/>' for i, n in enumerate(names, 1))
                   + "</sheets></workbook>")
        z.writestr("xl/_rels/workbook.xml.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   + "".join(f'<Relationship Id="rId{i}" Type="{rel}/worksheet" Target="worksheets/sheet{i}.xml"/>'
                             for i in range(1, len(names) + 1)) + "</Relationships>")
        for i, n in enumerate(names, 1):
            rows = "".join(f'<row r="{r}">' + "".join(cell(f"{_col(k)}{r}", v) for k, v in enumerate(row)) + "</row>"
                           for r, row in enumerate(sheets[n], 1))
            z.writestr(f"xl/worksheets/sheet{i}.xml", f'<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="{main}"><sheetData>{rows}</sheetData></worksheet>')
    return buf.getvalue()


def excel_sheets(graph):
    """Gephi-style tables, as exportCSV writes them, with typed values."""
    nf = [f for f in graph.node_schema.values() if f.name not in ("name", "label")]
    ef = [f for f in graph.edge_schema.values() if f.name not in ("node1", "node2", "directed", "weight", "label")]
    edges = [["Source", "Target", "Type", "Weight", "Label"] + [f.name for f in ef]]
    edges += [[e._n1._name, e._n2._name, "Directed" if e._directed else "Undirected", e.weight, e.label or ""]
              + [f.out(e) for f in ef] for e in graph._edges_list()]
    nodes = [["Id", "Label"] + [f.name for f in nf]]
    nodes += [[n._name, n.label if n.label is not None else ""] + [f.out(n) for f in nf] for n in graph._nodes_list()]
    return {"Edges": edges, "Nodes": nodes}


_XSD = "http://www.w3.org/2001/XMLSchema#"
_BASE = "urn:guess:"


def _iri(s):
    return "<" + "".join(c if c > " " and c not in '<>"{}|^`\\' else urllib.parse.quote(c) for c in s) + ">"


def _lit(v):
    if isinstance(v, bool):
        return f'"{str(v).lower()}"^^<{_XSD}boolean>'
    if isinstance(v, int):
        return f'"{v}"^^<{_XSD}integer>'
    if isinstance(v, float):
        return f'"{v!r}"^^<{_XSD}double>'
    s = str(v).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "\\r")
    return f'"{s}"'


def write_rdf(graph):
    """N-Triples (also valid Turtle): a node is its `uri` field or urn:guess:node:<name>."""
    has_uri = "uri" in graph.node_schema
    iri = {n: _iri(n.uri if has_uri and n.uri else f"{_BASE}node:{n._name}") for n in graph._nodes_list()}
    nf = [f for f in _fields(graph.node_schema) if f.name != "uri"]
    out = []
    for n in graph._nodes_list():
        out.append(f'{iri[n]} <http://www.w3.org/2000/01/rdf-schema#label> {_lit(_label(n))} .')
        out += [f"{iri[n]} {_iri(_BASE + 'field:' + f.name)} {_lit(f.out(n))} ." for f in nf if f.get(n) is not None]
    has_pred = "predicate" in graph.edge_schema
    for e in graph._edges_list():
        p = e.predicate if has_pred and e.predicate else None
        p = p if p and ":" in p else f"{_BASE}link:{p or (e.label if e.label not in (None, '') else 'linksTo')}"
        out.append(f"{iri[e._n1]} {_iri(p)} {iri[e._n2]} .")
    return "\n".join(out) + "\n"


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def text(filename, body, ext="", bom=False):
        _offer_text(session, filename, body, ext, bom)
        note(f"wrote {os.path.basename(filename)}")

    @cmd
    def exportTGF(filename="graph.tgf", bom=False):
        """Writes the graph as Trivial Graph Format (yEd): node names and labels,
        then edges with their labels. makeFromTGF reads it back (as directed
        edges). Offered as a download.

        Arguments:
            filename  the name to save under (default "graph.tgf")
            bom       true starts the file with a UTF-8 byte-order mark (Excel needs one to
                      read accented or non-Latin text; default false)"""
        text(filename, write_tgf(session.graph), ".tgf", bom=bom)

    @cmd
    def exportSIF(filename="graph.sif", bom=False):
        """Writes the graph as Cytoscape's SIF: one line per edge (source,
        interaction, target; the interaction from the edge field `interaction`,
        `relation` or `predicate`, or the label) and each unconnected node on
        its own. Names only: no fields or positions. Offered as a download.

        Arguments:
            filename  the name to save under (default "graph.sif")
            bom       true starts the file with a UTF-8 byte-order mark (Excel needs one to
                      read accented or non-Latin text; default false)"""
        text(filename, write_sif(session.graph), ".sif", bom=bom)

    @cmd
    def exportNNF(filename="graph.nnf", network="graph", bom=False):
        """Writes the graph as Cytoscape's nested network format: each edge in its
        network with its interaction. Offered as a download.

        Arguments:
            filename  the name to save under (default "graph.nnf")
            network   the network name for unconnected nodes and for edges with
                      no `network` field value (default "graph")
            bom       true starts the file with a UTF-8 byte-order mark (Excel needs one to
                      read accented or non-Latin text; default false)"""
        text(filename, write_nnf(session.graph, network), ".nnf", bom=bom)

    @cmd
    def exportXGMML(filename="graph.xgmml", bom=False):
        """Writes the graph as XGMML (Cytoscape): names, labels, every user field,
        positions, sizes, shapes, colors and edge widths. makeFromXGMML reads it
        back. Offered as a download.

        Arguments:
            filename  the name to save under (default "graph.xgmml"); its stem
                      also becomes the graph's title
            bom       true starts the file with a UTF-8 byte-order mark (Excel needs one to
                      read accented or non-Latin text; default false)"""
        title = os.path.splitext(os.path.basename(filename))[0]
        text(filename, write_xgmml(session.graph, title), ".xgmml", bom=bom)

    @cmd
    def exportDL(filename="graph.dl", bom=False):
        """Writes the graph as UCINET DL (an edge list with weights). UCINET ties
        are directed, so an undirected edge is written both ways. Offered as a
        download.

        Arguments:
            filename  the name to save under (default "graph.dl")
            bom       true starts the file with a UTF-8 byte-order mark (Excel needs one to
                      read accented or non-Latin text; default false)"""
        text(filename, write_dl(session.graph), ".dl", bom=bom)

    @cmd
    def exportVNA(filename="graph.vna", bom=False):
        """Writes the graph as NetDraw VNA: node fields, positions, colors, sizes,
        labels and hidden nodes, and ties with their weight and text fields
        (number edge fields are left out: VNA reads a tie's only number as its
        weight). Ties are directed, so an undirected edge is written both ways.
        Offered as a download.

        Arguments:
            filename  the name to save under (default "graph.vna")
            bom       true starts the file with a UTF-8 byte-order mark (Excel needs one to
                      read accented or non-Latin text; default false)"""
        text(filename, write_vna(session.graph), ".vna", bom=bom)

    @cmd
    def exportTLP(filename="graph.tlp", bom=False):
        """Writes the graph as a Tulip TLP file: labels, positions, colors, sizes
        and every user field as properties. Tulip edges are directed, so an
        undirected edge is written both ways. Offered as a download.

        Arguments:
            filename  the name to save under (default "graph.tlp")
            bom       true starts the file with a UTF-8 byte-order mark (Excel needs one to
                      read accented or non-Latin text; default false)"""
        text(filename, write_tlp(session.graph), ".tlp", bom=bom)

    def node_field(field):
        if isinstance(field, str):
            field = session.graph.node_schema.get(field)
        if not isinstance(field, Field):
            raise GuessError("give a node field, e.g. exportPermutation(degree)")
        return field

    @cmd
    def exportPermutation(field, filename=None, bom=False):
        """Writes a Pajek permutation: each vertex's place, 1 to n, when the nodes
        are sorted by a field (smallest first), in the vertex order exportPajek
        uses. readPermutation reads it back. Offered as a download.

        Arguments:
            field     the node field to sort by
            filename  the name to save under (default: the field's name plus
                      ".per", e.g. degree.per)
            bom       true starts the file with a UTF-8 byte-order mark (Excel needs one to
                      read accented or non-Latin text; default false)

        Example: exportPermutation(degree)"""
        f = node_field(field)
        text(filename or f"{f.name}.per", write_permutation(session.graph, f), bom=bom)

    @cmd
    def exportCluster(nodes, filename="cluster.cls", bom=False):
        """Writes a Pajek cluster (.cls): the vertex numbers of some nodes, in the
        vertex order exportPajek uses. readCluster reads it back. Offered as a
        download.

        Arguments:
            nodes     the nodes: a set, a list, or a true/false node field (its
                      true nodes)
            filename  the name to save under (default "cluster.cls")
            bom       true starts the file with a UTF-8 byte-order mark (Excel needs one to
                      read accented or non-Latin text; default false)

        Example: exportCluster(degree > 3)"""
        g = session.graph
        if isinstance(nodes, str) and nodes in g.node_schema:
            nodes = g.node_schema[nodes]
        if isinstance(nodes, Field):
            if nodes.kind != NODE:
                raise GuessError(f"{nodes.name} is an edge field; a cluster is a set of nodes")
            members = [n for n in g._nodes_list() if nodes.get(n)]
        else:
            members = [x for x in elements_of(nodes) if isinstance(x, Node)]
        text(filename, write_cluster(g, members), ".cls", bom=bom)

    @cmd
    def exportPajekZip(filename="graph.zip", partitions=None, vectors=None, clusters=None, permutations=None, bom=False):
        """Writes a zip of Pajek files: the network (graph.net), a project with
        everything in it (graph.paj, which Pajek opens in one go), and a file
        per node field. By default every field is written: a partition (.clu)
        for whole numbers and for text that groups nodes (fewer distinct values
        than half the nodes), a vector (.vec) for decimals, a cluster (.cls) for
        true/false fields. Giving any of the field arguments writes just those
        instead. Offered as a download.

        Arguments:
            filename      the name to save under (default "graph.zip")
            partitions    node field(s) to write as partitions (.clu)
            vectors       node field(s) to write as vectors (.vec)
            clusters      true/false node field(s) to write as clusters (.cls)
            permutations  node field(s) to write as permutations (.per)
            bom           true starts the file with a UTF-8 byte-order mark (Excel needs one
                          to read accented or non-Latin text; default false)

        Example: exportPajekZip("g.zip", partitions=[dept], vectors=pagerank)"""
        g = session.graph

        def pick(v):
            if v is None:
                return None
            return [node_field(f) for f in (v if isinstance(v, (list, tuple)) else [v])]
        parts, vecs, clus, pers = pick(partitions), pick(vectors), pick(clusters), pick(permutations)
        if all(x is None for x in (parts, vecs, clus, pers)):
            parts, vecs, clus, pers = [], [], [], []
            nodes = g._nodes_list()
            for f in _fields(g.node_schema):
                if f.type == BOOL:
                    clus.append(f)
                elif f.type == INT:
                    parts.append(f)
                elif f.type == DOUBLE:
                    vecs.append(f)
                elif len({f.get(n) for n in nodes} - {None}) < max(2, len(nodes) / 2):
                    parts.append(f)
        parts, vecs, clus, pers = parts or [], vecs or [], clus or [], pers or []
        stem = os.path.splitext(os.path.basename(filename))[0] or "graph"
        files = {f"{stem}.net": write_pajek(g, (), (), stem), f"{stem}.paj": write_pajek(g, parts, vecs, stem)}
        files.update({f"{f.name}.clu": write_pajek_values(g, f, "partition") for f in parts})
        files.update({f"{f.name}.vec": write_pajek_values(g, f, "vector") for f in vecs})
        files.update({f"{f.name}.cls": write_cluster(g, [n for n in g._nodes_list() if f.get(n)]) for f in clus})
        files.update({f"{f.name}.per": write_permutation(g, f) for f in pers})
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for name, body in files.items():
                z.writestr(f"{stem}/{name}", "\ufeff" + body if bom else body)
        _offer_bytes(session, filename, buf.getvalue())
        note(f"wrote {os.path.basename(filename)}: " + ", ".join(files))

    @cmd
    def exportExcel(filename="graph.xlsx"):
        """Writes an Excel workbook with an Edges sheet (Source, Target, Type,
        Weight, Label, edge fields) and a Nodes sheet (Id, Label, node fields),
        as exportCSV writes them; makeFromExcel reads it back. Offered as a
        download.

        Arguments:
            filename  the name to save under (default "graph.xlsx")"""
        _offer_bytes(session, filename, write_xlsx(excel_sheets(session.graph)), ".xlsx")
        note(f"wrote {os.path.basename(filename)}")

    @cmd
    def exportRDF(filename="graph.nt", bom=False):
        """Writes the graph as RDF N-Triples (also valid Turtle): each node is a
        resource (its `uri` field, or urn:guess:node:<name>) with an rdfs:label
        and its fields as typed values; each edge a triple whose property is the
        edge's `predicate` (or its label). Edge fields aren't written.
        makeFromRDF reads it back. Offered as a download.

        Arguments:
            filename  the name to save under (default "graph.nt"; "graph.ttl"
                      works too)
            bom       true starts the file with a UTF-8 byte-order mark (Excel needs one to
                      read accented or non-Latin text; default false)"""
        text(filename, write_rdf(session.graph), ".nt", bom=bom)

