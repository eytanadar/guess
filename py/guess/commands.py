"""Global GUESS commands (the equivalents of scripts/Main.py wrappers)."""
import inspect
import math
import os
import random

from . import colors, formats, gdf, gexf
from .model import DEADLINE, EDGE, NODE, Edge, Field, GSet, GuessError, Node, TimeLimitReached, as_field, elements_of, encoded, group_by, natural_key, order_key, ordered_groups, sort_by


def install(session):
    g = session.graph

    def _field(f):
        """A field, or a field's name: resize(degree) and resize("degree") both work."""
        return as_field(session.graph, f)

    def cmd(fn, name=None):
        session.register_command(name or fn.__name__, fn)
        return fn

    # ---- loading / saving ------------------------------------------------
    def _load(filename, reader, label):
        with open(filename, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        g.clear()
        nn, ne = reader(g, text)
        session.scene()
        print(f"loaded {nn} nodes, {ne} edges from {os.path.basename(filename)} ({label})")

    @cmd
    def makeFromGDF(filename):
        """Replace the current graph with the contents of a GDF file."""
        _load(filename, gdf.read, "GDF")

    @cmd
    def makeFromVNA(filename):
        """makeFromVNA("net.vna") replaces the current graph with a NetDraw VNA
        file: node attributes become node fields, each relation column of the
        ties an edge field (ties are directed; a row with every relation 0 is no
        tie), and the node and tie properties (x, y, color, size, shortlabel,
        active) set positions, colors, sizes, labels and what's visible."""
        _load(filename, formats.read_vna, "VNA")

    @cmd
    def makeFromTLP(filename):
        """makeFromTLP("graph.tlp") replaces the current graph with a Tulip TLP
        file: its nodes and (directed) edges, labels, positions, colors and sizes
        (viewLabel, viewLayout, viewColor, viewSize), its other properties as
        fields, and each node's subgraph (cluster) in the node field `subgraph`."""
        _load(filename, formats.read_tlp, "Tulip")

    @cmd
    def makeFromGephi(filename):
        """makeFromGephi("project.gephi") replaces the current graph with the
        graph in a Gephi project: nodes and edges, their columns as fields,
        positions, colors and sizes, edge weights, edge types (the edge field
        `relation`) and time intervals (as ranges, see showTime). Columns that
        change over time become text ("3 [1920, 1925]; 5 [1925, 1930]")."""
        from . import gephi
        with open(filename, "rb") as fh:
            data = fh.read()
        g.clear()
        nn, ne = gephi.read_gephi(g, data)
        session.scene()
        print(f"loaded {nn} nodes, {ne} edges from {os.path.basename(filename)} (Gephi)")

    @cmd
    def makeFromPajek(filename, network=None):
        """makeFromPajek("file.net") replaces the current graph with a Pajek
        network; nodes are named pajek1, pajek2, ... with the file's labels.
        Arcs are directed, edges undirected, line values become `weight`.
        Relation numbers (*Arcs :2 "friend") go into the edge field `relation`;
        a two-mode network (*Vertices 30 10) gets a node field `kind` (1 for the
        first 10 vertices, 2 for the rest), ready for project(kind, 1); time
        intervals like [5-10,12-*] become ranges for showTime and rcontains.
        A Pajek project (.paj) loads its first network (network=2 or
        network="name" picks another) and each partition (INTEGER field),
        vector (DOUBLE field), permutation (INTEGER field) and cluster (BOOLEAN
        field) that fits its vertices."""
        _load(filename, lambda gr, text: formats.read_pajek(gr, text, network), "Pajek")

    def _pajek_fields(fields):
        if fields is None:
            return []
        return [_field(f) for f in (fields if isinstance(fields, (list, tuple)) else [fields])]

    @cmd
    def exportPajek(filename=None, partitions=None, vectors=None):
        """exportPajek("graph.net") writes the graph for Pajek: vertices with
        labels and positions, directed edges as *Arcs and undirected ones as
        *Edges with their weights (and time ranges). partitions= and vectors=
        take node fields (one, or a list) and write a Pajek project (.paj)
        instead, e.g. exportPajek("g.paj", partitions=[cluster], vectors=pagerank).
        A text field is numbered 1, 2, ... in sorted order. Offered as a download."""
        parts, vecs = _pajek_fields(partitions), _pajek_fields(vectors)
        if filename is None:
            filename = "graph.paj" if parts or vecs else "graph.net"
        name = os.path.splitext(os.path.basename(filename))[0]
        _offer(filename, formats.write_pajek(g, parts, vecs, name))

    def _read_text(filename):
        if not os.path.isfile(str(filename)):
            raise GuessError(f"no file named {filename!r}")
        with open(filename, encoding="utf-8", errors="replace") as fh:
            return fh.read()

    def _read_values(filename, name, ftype, order=False):
        text = _read_text(filename)
        name = name or os.path.splitext(os.path.basename(filename))[0]
        f = formats.read_pajek_values(g, text, name, ftype, order)
        print(f"added node field {f.name} from {os.path.basename(filename)}")
        return f

    @cmd
    def readPartition(filename, name=None):
        """readPartition("groups.clu") adds a Pajek partition as an INTEGER node
        field, one value per vertex in Pajek order (pajek1, pajek2, ... for a
        graph from makeFromPajek). name= names the field (default: the file's name)."""
        return _read_values(filename, name, "INTEGER")

    @cmd
    def readVector(filename, name=None):
        """readVector("sizes.vec") adds a Pajek vector as a DOUBLE node field, one
        value per vertex in Pajek order. name= names the field (default: the file's name)."""
        return _read_values(filename, name, "DOUBLE")

    @cmd
    def readPermutation(filename, name=None):
        """readPermutation("order.per") adds a Pajek permutation as an INTEGER node
        field: each vertex's place in an order (1 to n, each once), in Pajek vertex
        order, e.g. for sortBy(order) or circleLayout(order). name= names the field
        (default: the file's name)."""
        return _read_values(filename, name, "INTEGER", order=True)

    @cmd
    def readCluster(filename, name=None):
        """readCluster("core.cls") reads a Pajek cluster, a list of vertex numbers,
        as a BOOLEAN node field (true for its vertices) and returns those nodes.
        name= names the field (default: the file's name)."""
        text = _read_text(filename)
        f, nodes = formats.read_pajek_cluster(g, text, name or os.path.splitext(os.path.basename(filename))[0])
        print(f"added node field {f.name} from {os.path.basename(filename)}: {len(nodes)} nodes")
        return GSet(nodes, f.name)

    @cmd
    def exportPartition(field, filename=None):
        """exportPartition(cluster) writes a node field as a Pajek partition
        (cluster.clu), in the vertex order exportPajek uses. A text field is
        numbered 1, 2, ... in sorted order; no value is 0. Offered as a download."""
        f = _field(field)
        _offer(filename or f"{f.name}.clu", formats.write_pajek_values(g, f, "partition"))

    @cmd
    def exportVector(field, filename=None):
        """exportVector(pagerank) writes a number node field as a Pajek vector
        (pagerank.vec), in the vertex order exportPajek uses. Offered as a download."""
        f = _field(field)
        _offer(filename or f"{f.name}.vec", formats.write_pajek_values(g, f, "vector"))

    @cmd
    def makeFromGML(filename):
        """Replace the current graph with a GML file (Graph Modeling Language, as
        written by networkx, igraph, yEd and Cytoscape: labels, graphics x/y,
        fill color, size and shape, and every other attribute as a field). For
        compatibility with GUESS 2006, a GraphML (XML) file works too."""
        with open(filename, encoding="utf-8", errors="replace") as fh:
            xml = fh.read(4096).lstrip().startswith("<")
        if xml:
            _load(filename, formats.read_graphml, "GraphML")
        else:
            _load(filename, formats.read_gml, "GML")

    @cmd
    def makeFromGraphML(filename):
        """Replace the current graph with a GraphML file."""
        _load(filename, formats.read_graphml, "GraphML")

    @cmd
    def makeFromDOT(filename):
        """Replace the current graph with a Graphviz DOT file (.dot, .gv): node
        and edge statements, subgraphs (cluster_* members get a `cluster` field),
        default attributes; pos, color/fillcolor, label, width/height, shape,
        penwidth and weight map to GUESS, other attributes become fields."""
        from . import dot
        _load(filename, dot.read_dot, "DOT")

    @cmd
    def makeFromMermaid(filename, layout=True):
        """makeFromMermaid("chart.mmd") replaces the current graph with a Mermaid
        flowchart (flowchart/graph TD, LR, ...): node shapes and labels, every link
        form (-->, ---, -.->, ==>, --o, <-->, with labels), chains and & groups,
        subgraphs (a `cluster` field, drawn as labeled hulls), style, classDef
        and class colors. Mermaid has no positions, so the chart is laid out in
        layers in its own direction (layout=false scatters the nodes instead)."""
        from . import mermaid
        from .model import scatter_position
        with open(filename, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        g.clear()
        nn, ne, direction, groups = mermaid.read_mermaid(g, text)
        nodes = g._nodes_list()
        for n in nodes:
            n.x, n.y = scatter_position(n._name)
        if layout and nodes:
            session.ns["sugiyamaLayout"]()
            if direction != "TB" and direction != "TD":
                # the layered layout runs top to bottom; turn it to the chart's direction
                for n in nodes:
                    x, y = n.x, n.y
                    n.x, n.y = {"BT": (x, -y), "LR": (y, x), "RL": (-y, x)}[direction]
        for title, members in groups.items():
            session.ns["encircle"](members, "hull").label = title
        session.scene()
        print(f"loaded {nn} nodes, {ne} edges from {os.path.basename(filename)} (Mermaid {direction})")

    @cmd
    def makeFromDL(filename):
        """Replace the current graph with a UCINET DL file (fullmatrix, edgelist1, nodelist1)."""
        _load(filename, formats.read_dl, "DL")

    @cmd
    def makeFromGEXF(filename):
        """Replace the current graph with a GEXF file (Gephi's format): attributes,
        colors, positions, sizes, edge weights and thickness."""
        _load(filename, gexf.read_gexf, "GEXF")

    @cmd
    def makeFromCSV(filename, nodes=None, directed=False, source=None, target=None, interaction=None,
                    weight=None, header=True, id=None):  # noqa: A002
        """makeFromCSV("edges.csv") replaces the graph with a spreadsheet table as
        Gephi reads it: an edge table (Source, Target[, Type, Weight, Label, ...]),
        an adjacency matrix or an adjacency list. makeFromCSV("edges.csv",
        "nodes.csv") also reads a node table (Id[, Label, ...]). Opening just a node
        table adds its columns to the current graph's nodes (matched by Id).
        Other columns become fields. Edges are undirected by default (directed=false)
        unless a Type column says otherwise; directed=true makes edges without a
        Type directed.

        As in Cytoscape, any columns can hold the edges: source= and target=
        name them (by header, or number from 0), interaction= the type of
        interaction (stored in the edge field `interaction`) and weight= the
        weight: makeFromCSV("ppi.tsv", source="gene_a", target="gene_b",
        interaction="type"). header=false reads a table without a header row
        (columns col1, col2, …; source=0, target=1 pick them).
        A node table needs an Id column, or id= names the column that holds
        the nodes' names (makeFromCSV("sites.csv", id="Site") adds a site
        table to a network already open, matching "Tri-R Pueblo" to the node
        Tri_R_Pueblo too). A name column becomes the label when there is no
        Label column."""
        cols = dict(source=source, target=target, interaction=interaction, weight=weight)
        chosen = any(v is not None for v in cols.values()) or not header
        if str(filename).lower().endswith((".xlsx", ".xlsm")):
            return session.system["makeFromExcel"][0](filename, nodes=nodes, directed=directed,
                                                      **({**cols, "header": header} if chosen else {}))

        def read(name, node_table=False):
            with open(name, encoding="utf-8", errors="replace") as fh:
                text = fh.read()
            return with_id(text) if node_table and id is not None else text

        def with_id(text):
            # the id= column becomes Id (a column already called Id keeps its values as Id_)
            import csv as _csv
            import io as _io
            rows = gexf._rows(text)
            if not rows:
                return text
            low = [h.lower() for h in rows[0]]
            k = int(id) if isinstance(id, int) else low.index(str(id).lower()) if str(id).lower() in low else None
            if k is None or k >= len(rows[0]):
                raise GuessError(f"makeFromCSV: no column {id!r} (columns: {', '.join(rows[0])})")
            head = ["Id_" if h.lower() == "id" and i != k else h for i, h in enumerate(rows[0])]
            head[k] = "Id"
            out = _io.StringIO()
            _csv.writer(out).writerows([head] + rows[1:])
            return out.getvalue()
        text = read(filename, node_table=nodes is None)
        if chosen:
            rows = gexf.choose_columns(gexf._rows(text), header=header, **cols)
            g.clear()
            _kind, _nn, ne = gexf.read_csv(g, None, bool(directed), rows=rows)
            if nodes is not None:
                gexf.read_csv(g, read(nodes, True))
            session.scene()
            print(f"loaded {len(g._nodes)} nodes, {ne} edges from {os.path.basename(filename)} (CSV edge table)")
            return
        kind, _rows = gexf.table_kind(text)
        if kind == "nodes" and nodes is None and len(g._nodes):
            before = set(g._node_ids)
            _k, added, _ne = gexf.read_csv(g, text)
            session.scene()
            new = [n for i, n in g._node_ids.items() if i not in before]
            session.say(f"node table {os.path.basename(filename)}: ", (f"{added} new nodes", new),
                        f", {len(g._nodes) - added} updated")
            return
        g.clear()
        kind, nn, ne = gexf.read_csv(g, text, bool(directed))
        if nodes is not None:
            _k, more, _ = gexf.read_csv(g, read(nodes, True))
            nn += more
        session.scene()
        print(f"loaded {len(g._nodes)} nodes, {ne} edges from {os.path.basename(filename)} "
              f"(CSV {'edge table' if kind == 'edges' else 'adjacency ' + kind if kind in ('matrix', 'list') else kind})")

    def _offer(filename, text):
        with open(filename, "w", encoding="utf-8") as fh:
            fh.write(text)
        session.emit({"type": "download", "name": os.path.basename(filename), "text": text})

    @cmd
    def exportGEXF(filename="graph.gexf"):
        """Write the graph as GEXF 1.3 for Gephi (offered as a download)."""
        _offer(filename, gexf.write_gexf(g))

    @cmd
    def exportCSV(filename="edges.csv", table="edges"):
        """exportCSV("edges.csv") writes the edge table (Source, Target, Type, Weight,
        Label and edge fields); exportCSV("nodes.csv", "nodes") the node table."""
        if table not in ("edges", "nodes"):
            raise GuessError('table is "edges" or "nodes"')
        _offer(filename, gexf.write_csv(g, table))

    @cmd
    def exportGML(filename):
        """Write the graph as GML (networkx, igraph, yEd, Cytoscape and Gephi read
        it): fields, positions, colors and sizes. Offered as a download."""
        text = formats.write_gml(g)
        with open(filename, "w", encoding="utf-8") as fh:
            fh.write(text)
        session.emit({"type": "download", "name": os.path.basename(filename), "text": text})

    @cmd
    def exportDOT(filename="graph.dot", clusters="cluster", layout=True):
        """exportDOT("graph.dot") writes the graph for Graphviz: positions (fixed
        nodes pinned with !), sizes, shapes, colors, labels, hidden elements and
        every user field; nodes are grouped into cluster subgraphs by the field
        named by clusters= (default `cluster`, e.g. clusters="louvain_class").
        layout=False leaves positions out so Graphviz lays the graph out itself.
        makeFromDOT reads it back. Offered as a download."""
        from . import dot
        text = dot.write_dot(g, clusters=clusters, layout=layout)
        with open(filename, "w", encoding="utf-8") as fh:
            fh.write(text)
        session.emit({"type": "download", "name": os.path.basename(filename), "text": text})

    @cmd
    def exportTikZ(filename="graph.tex", width=8):
        """exportTikZ("fig.tex") writes the graph as a TikZ picture for LaTeX,
        `width` cm wide, from the node and edge fields: positions, sizes, shapes,
        colors, visible labels, line styles, arrows and arcs (hidden elements are
        left out). Include it with `\\input{fig.tex}` after `\\usepackage{tikz}` and
        `\\usetikzlibrary{shapes.geometric, arrows.meta, backgrounds, decorations.markings}`.
        Screen-only effects (bundled edges, hulls) and annotations (drawText and other
        drawings, legends) are not drawn; use the SVG export for those.
        Offered as a download."""
        from . import tikz
        _offer(filename, tikz.write_tikz(g, width=float(width), session=session))

    @cmd
    def exportMermaid(filename="graph.mmd", direction="LR", clusters="cluster"):
        """exportMermaid("graph.mmd") writes the graph as a Mermaid flowchart, to
        paste into Markdown (GitHub, GitLab, Notion, Obsidian) or the Mermaid
        live editor: node labels and shapes, directed (-->) and undirected (---)
        links with labels, dotted and thick lines, and colors as classDef
        classes. direction= is TB, BT, LR or RL; nodes are grouped into
        subgraphs by the field named by clusters= (default `cluster`). Mermaid
        lays the chart out itself, so positions are not kept. Hidden elements
        are left out. Offered as a download."""
        from . import mermaid
        _offer(filename, mermaid.write_mermaid(g, direction=direction, clusters=clusters))

    @cmd
    def exportGraphML(filename):
        """Write the graph as GraphML (offered as a download in the browser)."""
        text = formats.write_graphml(g)
        with open(filename, "w", encoding="utf-8") as fh:
            fh.write(text)
        session.emit({"type": "download", "name": os.path.basename(filename), "text": text})

    @cmd
    def exportGDF(filename):
        """Write the graph to a GDF file (offered as a download in the browser)."""
        text = gdf.write(g)
        with open(filename, "w", encoding="utf-8") as fh:
            fh.write(text)
        session.emit({"type": "download", "name": os.path.basename(filename), "text": text})

    @cmd
    def execfile(filename):
        """Run a Gython script file in the current namespace."""
        with open(filename, encoding="utf-8") as fh:
            src = fh.read()
        from . import compiler, extensions
        try:
            extensions.parse(src, filename)
        except extensions.ExtensionError:
            pass
        else:                     # an extension (a dropped file, say): offer to install it instead
            return session.system["installExtension"][0](filename)
        names = set()
        code = compiler.compile_gython(src, is_protected=session.is_protected,
                                       interactive=False, filename=filename, names=names)
        session._prepare_fields(names)
        exec(code, session.ns)

    # ---- structure -----------------------------------------------------------
    @cmd
    def addNode(name, **attrs):
        """Add a node (or return the existing one with that name). addNode(vx)
        with a removed node puts it back, with its field values."""
        if isinstance(name, Node):
            if g._nodes.get(name._name) is not name:
                g.add([name])
            for k, v in attrs.items():
                setattr(name, k, v)
            return name
        return g.addNode(name, **attrs)

    @cmd
    def addEdge(source, target, **attrs):
        """addEdge(source, target) adds an undirected edge between two nodes (by
        node or name); field values may follow, addEdge(v1, v2, weight=3)."""
        return g.addEdge(source, target, False, **attrs)

    @cmd
    def addUndirectedEdge(source, target, **attrs):
        """addUndirectedEdge(source, target) adds an undirected edge between two
        nodes (by node or name), as addEdge does."""
        return g.addEdge(source, target, False, **attrs)

    @cmd
    def addDirectedEdge(source, target, **attrs):
        """addDirectedEdge(source, target) adds a directed edge from source to
        target (by node or name)."""
        return g.addEdge(source, target, True, **attrs)

    @cmd
    def remove(seq):
        """Remove nodes and/or edges (a node takes its edges). Undo with add(...).
        As in the original, a removed node's name still refers to it, so
        add(name) or addNode(name) puts it back."""
        g._keep_names = True
        try:
            return g.remove(seq)
        finally:
            g._keep_names = False

    @cmd
    def removeComplete(seq):
        """Remove nodes and/or edges permanently (they cannot be re-added)."""
        return g.remove(seq, keep=False)

    @cmd
    def add(seq):
        """Re-add removed nodes/edges, e.g. add(g.deleted)."""
        return g.add(seq)

    @cmd
    def removeNode(node):
        """Remove one node and its edges (undo with add(g.deleted) or undo()).
        Its name still refers to it, so addNode(n) puts it back."""
        g._keep_names = True
        try:
            return g.removeNode(node)
        finally:
            g._keep_names = False

    @cmd
    def removeEdge(e):
        """Remove one edge."""
        return g.removeEdge(e)

    @cmd
    def addNodeField(name, type="VARCHAR", default=None):
        """Create a node field, e.g. addNodeField("score", DOUBLE, 0)."""
        return g.addNodeField(name, type, default)

    @cmd
    def labelCluster(nodes, value, field="cluster", relabel=True):
        """labelCluster(nodes, value, field="cluster") puts `value` in `field` for
        each of the nodes (a set, or a list of node names), making the field if
        needed: INTEGER for a number, VARCHAR for text; nodes not labeled hold
        None. relabel=False leaves nodes that already have a value alone. The
        Cluster tool writes one of these per selection. Returns the nodes labeled."""
        if not str(field).isidentifier():
            raise GuessError(f"invalid field name: {field!r}")
        members = []
        for x in (nodes if isinstance(nodes, (list, tuple, set, frozenset, GSet)) else [nodes]):
            n = g._nodes.get(x) if isinstance(x, str) else x
            if isinstance(n, Node):
                members.append(n)
            elif isinstance(x, str):
                raise GuessError(f"no node named {x!r}")
        f = g.node_schema.get(field)
        if f is None:
            kind = "INTEGER" if isinstance(value, int) and not isinstance(value, bool) else \
                "DOUBLE" if isinstance(value, float) else "VARCHAR"
            g.addNodeField(field, kind, None)
        elif f.type in ("INTEGER", "DOUBLE") and isinstance(value, str):
            raise GuessError(f"{field} holds numbers; use a number for the cluster, or another field for names")
        done = []
        for n in members:
            if not relabel and n._vals.get(field) not in (None, ""):
                continue
            setattr(n, field, value)
            done.append(n)
        return GSet(done, f"{field} = {value!r}")

    @cmd
    def addEdgeField(name, type="VARCHAR", default=None):
        """Create an edge field, e.g. addEdgeField("kind", VARCHAR, "")."""
        return g.addEdgeField(name, type, default)

    @cmd
    def removeSelfLoops():
        """Remove (and return) all edges whose endpoints are the same node."""
        return g.remove(GSet((e for e in g._edges_list() if e._n1 is e._n2), "self loops"))

    @cmd
    def removeDisconnected():
        """Remove (and return) nodes with no edges other than self loops."""
        lonely = GSet((n for n in g._nodes_list()
                       if all(e._n1 is e._n2 for e in n._inc.values())), "disconnected")
        return g.remove(lonely)

    @cmd
    def hideDisconnected():
        """Hide nodes with no edges other than self loops."""
        for n in g._nodes_list():
            if all(e._n1 is e._n2 for e in n._inc.values()):
                n.visible = False

    @cmd
    def removeLeaves():
        """Repeatedly remove nodes of total degree <= 1. Returns what was
        removed: the nodes and their edges together."""
        out = GSet(annotation="leaves")
        while True:
            leaves = [n for n in g._nodes_list() if len(n._inc) <= 1]
            if not leaves:
                return out
            out.extend(g.remove(leaves))

    @cmd
    def shortcutNodes():
        """Repeatedly replace degree-2 nodes by an edge between their neighbors.
        If the neighbors are already joined the node just goes, which can
        leave new leaves. Returns [removed, added]; removed holds the nodes
        and their edges."""
        removed, added = GSet(annotation="removed"), GSet(annotation="added")
        while True:
            cands = [n for n in g._nodes_list() if len(n._inc) == 2]
            changed = False
            for z in cands:
                if g._nodes.get(z._name) is not z or len(z._inc) != 2:
                    continue
                nbrs = z.getNeighbors()
                if len(nbrs) == 2:
                    a, b = nbrs
                    if not _connected(a, b):
                        added.append(g.addEdge(a, b))
                    removed.extend(g.remove(z))
                    changed = True
            if not changed:
                break
        return GSet([_minus(removed, added), _minus(added, removed)])

    @cmd
    def condenseGraph():
        """removeDisconnected, removeSelfLoops, then alternate removeLeaves and
        shortcutNodes until nothing changes. Returns [removed, added]."""
        removed, added = GSet(), GSet()
        removed.extend(removeDisconnected())
        removed.extend(removeSelfLoops())
        while any(len(n._inc) <= 2 for n in g._nodes_list()):
            before = (len(g._nodes), len(g._edges))
            removed.extend(removeLeaves())
            r, a = shortcutNodes()
            removed.extend(r)
            added.extend(a)
            if (len(g._nodes), len(g._edges)) == before:
                break
        return GSet([_minus(removed, added), _minus(added, removed)])

    @cmd
    def complement(seq):
        """Everything (nodes if seq has nodes, edges if it has edges) not in seq."""
        items = list(elements_of(seq))
        ids = {id(x) for x in items}
        out = GSet(annotation="complement")
        if any(isinstance(x, Node) for x in items) or isinstance(seq, Node):
            out.extend(n for n in g._nodes_list() if id(n) not in ids)
        if any(isinstance(x, Edge) for x in items) or isinstance(seq, Edge):
            out.extend(e for e in g._edges_list() if id(e) not in ids)
        return out

    @cmd
    def ninverse(seq):
        """All nodes not in seq."""
        ids = {id(x) for x in elements_of(seq)}
        return GSet((n for n in g._nodes_list() if id(n) not in ids), "node inverse")

    @cmd
    def einverse(seq):
        """All edges not in seq."""
        ids = {id(x) for x in elements_of(seq)}
        return GSet((e for e in g._edges_list() if id(e) not in ids), "edge inverse")

    @cmd
    def distance(source, target):
        """distance(source, target): the straight-line distance between two
        nodes' positions on screen."""
        return math.hypot(source.x - target.x, source.y - target.y)

    @cmd
    def renameNode(node, name):
        """renameNode(bob, "robert") gives a node another name: the variable bob
        becomes robert, and a label that was the name follows it. Refused when
        another node or a command already has that name. Undo puts it back.
        In Edit mode, the name field in Properties runs it."""
        n = g.getNodeByName(node) if isinstance(node, str) else node
        if not isinstance(n, Node):
            raise GuessError(f"renameNode: no node {node!r}")
        name = str(name).strip()
        if session.is_protected(name) == "command":
            raise GuessError(f"renameNode: {name} is a command; pick another name")
        old = n._name
        relabel = n.label == old
        g.renameNode(n, name)
        if relabel:
            n.label = name
        return n

    @cmd
    def reconnectEdge(edge, end, node):
        """reconnectEdge(e, bob, jane) moves the end of edge e that is at bob over to
        jane, keeping its direction and fields (it is a new edge; e is removed).
        Returns the new edge. In Edit mode, dragging an edge's end runs it."""
        if not isinstance(edge, Edge):
            raise GuessError("reconnectEdge: the first argument is an edge, e.g. (bob - jane)")
        end = g.getNodeByName(end) if isinstance(end, str) else end
        node = g.getNodeByName(node) if isinstance(node, str) else node
        if not isinstance(node, Node) or end not in (edge._n1, edge._n2):
            raise GuessError("reconnectEdge(edge, end, node): end is one of the edge's nodes, node the one to move it to")
        a, b = (node, edge._n2) if end is edge._n1 else (edge._n1, node)
        new = g.addEdge(a, b, edge._directed)
        for f in g.edge_schema.values():
            if not f.readonly and f.compute is None:
                setattr(new, f.name, getattr(edge, f.name))
        g.removeEdge(edge)
        return new

    @cmd
    def copyNode(template, name, **extra):
        """Create node `name` with all field values copied from `template`."""
        if not isinstance(template, Node):
            raise TypeError("first argument must be a template node")
        n = g.addNode(name)
        for fname, f in g.node_schema.items():
            if fname != "name" and not f.readonly:
                setattr(n, fname, getattr(template, fname))
        for k, v in extra.items():
            setattr(n, k, v)
        return n

    @cmd
    def duplicate(items, dx=20, dy=20):
        """duplicate(items, dx=20, dy=20) copies the nodes in items, every field,
        dx and dy to the right and down, with the edges among them; it returns the
        copies. A copy of bob is bob_2 (or bob_3, ...); a label that was the name
        becomes the new name, one set by hand is kept. Edges to nodes outside items
        are not copied. Edit mode's Ctrl/Cmd+D runs it on the selection."""
        nodes = list(dict.fromkeys(x for x in elements_of(items) if isinstance(x, Node)))   # each once
        copy = {}
        for n in nodes:
            k = 2
            while g.getNodeByName(f"{n._name}_{k}") is not None:
                k += 1
            c = copyNode(n, f"{n._name}_{k}")
            c.x, c.y = n.x + dx, n.y + dy
            if n.label == n._name:
                c.label = c._name
            copy[n] = c
        fields = [f for f in g.edge_schema.values() if not f.readonly and f.compute is None]
        seen = set()
        for n in nodes:
            for e in n._inc.values():
                if e._id in seen or e._n1 not in copy or e._n2 not in copy:
                    continue
                seen.add(e._id)
                ce = g.addEdge(copy[e._n1], copy[e._n2], e._directed)
                for f in fields:
                    setattr(ce, f.name, getattr(e, f.name))
        return GSet(copy.values(), "copies")

    @cmd
    def averageEdgeColor(edges=None):
        """Color edges the average of their endpoint colors (all edges by default)."""
        for e in elements_of(g.edges if edges is None else edges):
            if isinstance(e, Edge):
                e.color = colors.averageColor(e._n1.color, e._n2.color)

    @cmd
    def skitter(field):
        """Nodes around a circle ordered by field; radius shrinks with outdegree."""
        order = sort_by(g.nodes, _field(field))
        if not order:
            return
        maxdeg = max(len(n.getOutEdges()) for n in order) + 1.0
        for i, n in enumerate(order):
            a = 2 * math.pi * i / len(order)
            r = (1 - math.log((len(n.getOutEdges()) + 1.0) / maxdeg)) * 500.0
            n.x = 500.0 + r * math.cos(a)
            n.y = 500.0 + r * math.sin(a)

    @cmd
    def floatRange(a, b, inc):
        """Like range() but for floats."""
        out = []
        x = float(a)
        while x < b:
            out.append(x)
            x += inc
        return out

    @cmd
    def getNodeSchema():
        """The node fields."""
        return list(g.node_schema.values())

    @cmd
    def getEdgeSchema():
        """The edge fields."""
        return list(g.edge_schema.values())

    @cmd
    def density():
        """The share of all possible node pairs that are linked: linked pairs
        divided by n(n-1)/2 (parallel edges count once, self-loops not at all).
        Direction counts: when any edge is directed, linked ordered pairs
        divided by n(n-1), an undirected edge linking both ways (so a -> b
        alone is 1/2 of the pair, a -> b plus b -> a all of it)."""
        from .model import density_of
        return density_of(g._edges_list(), len(g._nodes))

    # ---- grouping --------------------------------------------------------------
    def _seq_field(d, what):
        if len(d) == 1:
            f = d[0]
            return (g.nodes if f.kind == NODE else g.edges), f
        if len(d) == 2:
            return d[0], d[1]
        raise TypeError(f"{what}([seq,] field)")

    @cmd
    def groupBy(*d):
        """groupBy(field) or groupBy(seq, field): groups of elements sharing a value."""
        seq, f = _seq_field(d, "groupBy")
        return group_by(seq, _field(f))

    @cmd
    def groupAndSortBy(*d):
        """Like groupBy, with the groups ordered by value."""
        seq, f = _seq_field(d, "groupAndSortBy")
        return group_by(seq, _field(f), sort=True)

    @cmd
    def sortBy(*d, descending=False):
        """sortBy(field) or sortBy(seq, field), smallest first;
        descending=true for largest first."""
        seq, f = _seq_field(d, "sortBy")
        return sort_by(seq, _field(f), bool(descending))

    def _extreme(field, count, seq, largest):
        f = _field(field)
        pool = f.elements() if seq is None else list(elements_of(seq))
        pool = [x for x in pool if f.get(x) is not None]
        out = sort_by(pool, f, largest)[:max(0, int(count))]
        return GSet(out, annotation=f"{'highest' if largest else 'lowest'} {int(count)} by {f.name}")

    @cmd
    def highest(field, count=10, seq=None):
        """highest(degree) is the 10 nodes (or edges) with the largest degree,
        largest first; highest(degree, 5), or highest(degree, 5, seq) within a
        set. Elements without a value are left out."""
        return _extreme(field, count, seq, True)

    @cmd
    def lowest(field, count=10, seq=None):
        """lowest(degree, 5): the 5 with the smallest degree, smallest first
        (see highest)."""
        return _extreme(field, count, seq, False)

    # ---- visual mapping ---------------------------------------------------------
    @cmd
    def colorize(field, *cs, palette=None, transform=None, order=None):
        """colorize(field) picks colors to suit the field: each value its own
        clearly different color for text, true/false and group ids (louvain_class
        and the like; the largest group first, see distinctColors), a gradient
        for numbers (viridis; diverging around 0 when the values cross it, and
        a sqrt or log transform when they are skewed; transform= overrides it,
        "linear", "log", "sqrt" or "rank"). colorize(field, start, end) or
        colorize(field, start, middle, end) a gradient over the sorted values.
        colorize(field, palette="Set2") uses a palette (see palettes;
        colorize(field, "Set2") is the same): a categorical one ("Set2",
        "tableau10") gives the largest group its first color; a sequential or
        diverging one ("Blues", "viridis", "RdBu") runs over the sorted
        values. palette="distinct" treats any field, numbers included, as
        classes: each value its own clearly different color, as many as needed.
        colorize(field, {"dept1": red, "dept2": blue}) colors the listed values
        (as field >> color({...}) does); the rest keep their color. Classes
        take colors in the field's order (dept.order = ["dept3", "dept1"],
        "value", "text"; the largest group first when it has none); order=
        overrides it for this call: colorize(dept, "pajek", order="value")."""
        field = _field(field)
        if order is not None:
            from .model import check_order
            check_order(field, order)
        if len(cs) == 1 and isinstance(cs[0], dict) and palette is None and transform is None:
            from .channels import _by_map
            _by_map(session, field, "color", cs[0])
            return
        encoded(field, "color")
        if palette is not None:
            if cs:
                raise TypeError("colorize(field, palette=...) takes no other colors")
            cs = (palette,)
        distinct = cs == ("distinct",)
        if distinct:
            cs = ()
        elif not cs and field.ranked:
            from . import scales     # ordered classes (bins): viridis in their order, darkest quarter dropped as for numbers
            cs = (scales.ColorScale("viridis", "sequential", "d3", scales.SCALES["viridis"][2].split()[8:]),)
        if len(cs) == 1:
            from . import scales
            sc = scales.get(cs[0])
            if sc.categorical:
                groups = ordered_groups(field, order)
                if len(groups) > len(sc.stops):
                    print(f"note: {len(groups)} values but {sc.name} has {len(sc.stops)} colors; "
                          f"they repeat ({field.name} >> color(palette=\"distinct\") gives each its own)")
            else:
                groups = sorted(group_by(field.elements(), field), key=lambda grp: order_key(field)(field.get(grp[0])))   # dept2 before dept10; bins in order
            for grp, c in zip(groups, sc.colors(len(groups))):
                grp.color = c
            return
        if not cs:
            kind, t = ("categorical", None) if distinct else _infer(field, transform)
            if kind != "categorical":
                # numbers: a gradient over the values (diverging around 0 when they cross it)
                pal = "RdBu_r" if kind == "diverging" else "viridis"
                from . import scales
                # viridis without its darkest quarter: that end vanishes on a dark background
                sc = pal if kind == "diverging" else scales.ColorScale(
                    "viridis", "sequential", "d3", scales.SCALES["viridis"][2].split()[8:])
                colorBy(field, palette=sc, transform=t, midpoint=0 if kind == "diverging" else None)
                print(f"colorize({field.name}): numbers, so a {pal} gradient ({t}); legendFor({field.name}) "
                      f"explains it; {field.name} >> color(transform=..., palette=...) changes it")
                return
            groups = ordered_groups(field, order)
            for grp, c in zip(groups, colors.distinctColors(len(groups))):
                grp.color = c
            return
        if len(cs) not in (2, 3):
            raise TypeError("colorize(field[, start[, middle], end]) or colorize(field, palette=...)")
        groups = sorted(group_by(field.elements(), field), key=lambda grp: order_key(field)(field.get(grp[0])))   # dept2 before dept10; bins in order
        if not groups:
            print("No groupings")
            return
        palette = colors.generateColors(*cs, len(groups))
        for grp, c in zip(groups, palette):
            grp.color = c

    @cmd
    def resizeRandom(field, smallest, largest):
        """Give each distinct value of field a random size (or edge width) between smallest and largest."""
        field = _field(field)
        attr = "size" if field.kind == NODE else "width"
        for grp in group_by(field.elements(), field):
            size = smallest + random.random() * (largest - smallest)
            for e in grp:
                setattr(e, attr, size)

    def _numeric(field):
        vals = []
        for e in field.elements():
            v = field.get(e)
            if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v):
                vals.append((e, float(v)))
        if not vals:
            raise GuessError(f"field '{field.name}' has no numeric values")
        return vals

    def _scaler(vals, scale):
        """Map values to 0..1 with a linear, log, sqrt or rank transform."""
        scale = str(scale).lower()
        xs = [v for _, v in vals]
        if scale == "rank":
            order = sorted(set(xs))
            pos = {v: i for i, v in enumerate(order)}
            k = max(len(order) - 1, 1)
            return lambda v: pos[v] / k
        if scale in ("log", "sqrt"):
            lo = min(xs)
            shift = (1 - lo) if (scale == "log" and lo < 1) else (-lo if lo < 0 else 0)
            f = (lambda v: math.log(v + shift)) if scale == "log" else (lambda v: math.sqrt(v + shift))
        elif scale == "linear":
            f = float
        else:
            raise GuessError('transform is "linear", "log", "sqrt" or "rank"')
        a, b = f(min(xs)), f(max(xs))
        return (lambda v: 0.5) if b == a else (lambda v: (f(v) - a) / (b - a))

    @cmd
    def resize(field, smallest=None, largest=None, transform=None, which=None):
        """resize(field) sizes nodes (or edge widths, for an edge field) by a
        field, choosing what suits it:
          the scale      numbers in proportion to their value, with a sqrt or
                         log transform when they are skewed (degree, pagerank);
                         text, true/false and group ids evenly by rank
          the sizes      from the layout: nodes between about a fifth and two
                         thirds of the typical spacing between them, edges
                         from 0.5 to a few units wide
        Override any of it: resize(degree, 5, 40), resize(pagerank,
        transform="log"); transform is "linear", "log", "sqrt" or "rank"
        (evenly spaced distinct values). which="width" or "height" sizes only
        that side of the nodes (degree >> width)."""
        field = _field(field)
        encoded(field, "size")
        kind, t = _infer(field, transform)
        nodes = field.kind == NODE
        lo, hi = _default_sizes(nodes)
        lo = lo if smallest is None else float(smallest)
        hi = hi if largest is None else float(largest)
        if which not in (None, "width", "height"):
            raise GuessError('which= is "width" or "height" (or leave it out for both)')
        if which and not nodes:
            raise GuessError(f"which= is for node fields; {field.name} is an edge field")
        attr = (which or "size") if nodes else "width"
        if kind == "categorical" or t == "rank":
            groups = sorted(group_by(field.elements(), field), key=lambda grp: order_key(field)(field.get(grp[0])))   # dept2 before dept10; bins in order
            k = len(groups)
            for i, grp in enumerate(groups):
                v = lo if k == 1 else lo + (hi - lo) * i / (k - 1)
                for e in grp:
                    setattr(e, attr, v)
        else:
            vals = _numeric(field)
            f = _scaler(vals, t)
            for e, v in vals:
                setattr(e, attr, lo + (hi - lo) * f(v))
        if smallest is None or largest is None or transform is None:
            how = "by rank" if kind == "categorical" or t == "rank" else t
            print(f"resize({field.name}): {how}, {'sizes' if nodes else 'widths'} {lo:.3g} to {hi:.3g}"
                  f" ({field.name} >> {(which or 'size') if nodes else 'width'}(smallest, largest, transform=...) to choose)")

    def _default_sizes(nodes):
        """Sizes that suit the drawing: node sizes from the typical spacing
        between visible nodes (the layout's area over their number), edge
        widths from a hairline up to a few units."""
        pts = [(n.x + n.width / 2, n.y + n.height / 2) for n in g._nodes_list() if n.visible]
        if len(pts) >= 2:
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            area = max(max(xs) - min(xs), 1.0) * max(max(ys) - min(ys), 1.0)
            spacing = math.sqrt(area / len(pts))
        else:
            spacing = 40.0
        if nodes:
            hi = min(max(0.66 * spacing, 12.0), 80.0)
            return max(hi / 5, 3.0), hi
        return 0.5, min(max(0.1 * spacing, 3.0), 10.0)

    def _infer(field, transform=None):
        """("categorical" | "numeric" | "diverging", transform) for a field:
        text, true/false and group ids (fields written by clustering commands,
        or named *_class, *cluster*, *community*, *group*, *partition*) are categorical;
        numbers get "log" when positive and spanning three orders of magnitude,
        "sqrt" when skewed (the largest over ten times the median), else
        "linear". A transform given explicitly wins."""
        vals = [field.get(e) for e in field.elements()]
        vals = [v for v in vals if v is not None]
        name = field.name.lower()
        grouped = getattr(field, "categorical", False) or name.endswith("class") or \
            any(w in name for w in ("cluster", "community", "group", "partition"))
        nums = [float(v) for v in vals if isinstance(v, (int, float)) and not isinstance(v, bool)
                and math.isfinite(v)]
        if grouped or not vals or len(nums) < len(vals):
            return "categorical", transform or "rank"
        if transform is not None:
            t = str(transform).lower()
            if t not in ("linear", "log", "sqrt", "rank"):
                raise GuessError('transform is "linear", "log", "sqrt" or "rank"')
            return ("diverging" if min(nums) < 0 < max(nums) else "numeric"), t
        lo, hi = min(nums), max(nums)
        if lo < 0 < hi:
            return "diverging", "linear"
        med = sorted(nums)[len(nums) // 2]
        if lo > 0 and hi / lo >= 1000:
            return "numeric", "log"
        if lo >= 0 and hi > 10 * max(med, 1e-12):
            return "numeric", "sqrt"
        return "numeric", "linear"

    @cmd
    def labelSizeBy(field, smallest=0.8, largest=2.0, transform="linear"):
        """labelSizeBy(field, 0.8, 2) scales labels (of nodes, or of edges for an
        edge field) in proportion to a numeric field: 1 is the normal size. Sets
        the labelsize field; transform as in resize ("linear", "log", "sqrt", "rank")."""
        field = _field(field)
        vals = _numeric(field)
        t = _scaler(vals, transform)
        lo, hi = float(smallest), float(largest)
        if lo <= 0 or hi <= 0:
            raise GuessError("label sizes are scales and must be positive (1 = normal)")
        for e, v in vals:
            e.labelsize = lo + (hi - lo) * t(v)

    @cmd
    def zoomLimitBy(field, start=4.0, end=0.0, limit="labelzoom", transform="linear"):
        """zoomLimitBy(degree, 4, 0) sets each node's labelzoom from a numeric
        field: the lowest value gets 4 (its label shows from 4x zoom in), the
        highest 0 (always shown), the rest in between. limit= is "labelzoom",
        "minzoom" or "maxzoom" (edges too, for an edge field); zoom is
        relative to the whole graph in view. degree >> labelzoom(4, 0) is the
        same. transform as in resize ("linear", "log", "sqrt", "rank")."""
        if limit not in ("labelzoom", "minzoom", "maxzoom"):
            raise GuessError('limit= is "labelzoom", "minzoom" or "maxzoom"')
        field = _field(field)
        vals = _numeric(field)
        t = _scaler(vals, transform)
        lo, hi = float(start), float(end)
        if lo < 0 or hi < 0:
            raise GuessError("zoom limits are 0 (none) or more (1 = the whole graph in view)")
        for e, v in vals:
            setattr(e, limit, lo + (hi - lo) * t(v))

    @cmd
    def fitNodesToLabels(seq=None, padding=4):
        """fitNodesToLabels() puts each node's label inside it (labelpos =
        "inside") and resizes the node to fit the label, as in a flowchart or a
        Graphviz drawing; fitNodesToLabels(dept == 'dept3') does some nodes.
        padding is the space around the text. Labels with line breaks
        (`\\n`) make taller nodes."""
        from .textwidth import text_size
        nodes = [x for x in elements_of(seq if seq is not None else g.nodes) if isinstance(x, Node)]
        pad = float(padding)
        for n in nodes:
            text = n.label if n.label else n._name
            w, h = text_size(text, n.labelsize or 1.0)
            n.labelpos = "inside"
            n.width = w + 2 * pad + (0.25 * w if n.style in (2, 5, 11, 12, 13, 14) else 0)
            n.height = h + 2 * pad + (0.3 * h if n.style in (2, 5, 11, 12) else 0)

    @cmd
    def colorByPhase(field, period=None, saturation=0.75, lightness=0.55):
        """colorByPhase(phase) colors elements around a color wheel by a cyclic
        value such as an oscillator's phase or an angle, so values a whole
        period apart get the same color and nearby values similar ones (unlike
        colorBy, whose ends differ). period= is the length of one cycle (default
        2*pi; 360 for degrees, 24 for hours)."""
        import colorsys
        field = _field(field)
        encoded(field, "color")
        vals = _numeric(field)
        per = float(period) if period is not None else 2 * math.pi
        if per <= 0:
            raise GuessError("period should be greater than 0")
        for e, v in vals:
            h = (float(v) / per) % 1.0
            r, g_, b = colorsys.hls_to_rgb(h, float(lightness), float(saturation))
            e.color = f"{int(r * 255)},{int(g_ * 255)},{int(b * 255)}"

    @cmd
    def colorBy(field, start=None, end=None, middle=None, palette=None, transform="linear", midpoint=None):
        """colorBy(field, start, end) colors elements along a gradient in
        proportion to a numeric field's value; colorBy(field, palette="viridis")
        uses a palette instead (see palettes; colorBy(field, "viridis")
        is the same; "RdBu" with midpoint=0 for diverging data). transform may
        be "linear", "log", "sqrt" or "rank"; middle=color adds a midpoint
        color. midpoint=value makes a diverging gradient: that value gets the
        middle color (white unless given) and the ends are equally far from
        it, so equal changes up and down look equally strong, e.g.
        colorBy(lfc, blue, red, midpoint=0) for fold changes. Compare
        colorize, which spaces distinct values evenly."""
        field = _field(field)
        encoded(field, "color")
        from . import scales
        cscale = None
        if palette is not None:
            if start is not None or end is not None:
                raise GuessError("colorBy takes start and end colors or palette=, not both")
            start = palette
        if start is None:
            raise GuessError("colorBy(field, start, end) or colorBy(field, palette=...)")
        if end is None:
            cscale = scales.get(start, "color scale (or give colorBy(field, start, end))")
            if middle is not None:
                raise GuessError("colorBy with a color scale takes no middle= color")
        vals = _numeric(field)
        scale = transform
        if midpoint is not None:
            if scale != "linear":
                raise GuessError("midpoint= works with the linear transform only")
            c = float(midpoint)
            dev = max((abs(v - c) for _e, v in vals), default=0.0) or 1.0
            middle = "white" if middle is None and cscale is None else middle

            def t(v):
                return 0.5 + 0.5 * (v - c) / dev
        else:
            t = _scaler(vals, scale)
        if cscale is not None:
            stops = cscale.stops
        else:
            stops = [colors.parse(start, (255, 0, 0, 255))]
            if middle is not None:
                stops.append(colors.parse(middle, (0, 255, 0, 255)))
            stops.append(colors.parse(end, (0, 0, 255, 255)))
        for e, v in vals:
            e.color = colors.mix_stops(stops, t(v))

    session.register_command("randomColor", colors.randomColor)
    session.register_command("distinctColors", colors.distinctColors)
    session.register_command("generateColors", colors.generateColors)
    session.register_command("averageColor", colors.averageColor)

    # ---- view ---------------------------------------------------------------------
    @cmd
    def pauseDisplay(on=True):
        """pauseDisplay() stops sending changes to the graph view while you work
        on a large graph: layouts stop animating (they run faster and send
        nothing until they finish), and coloring, sizing and filtering update
        nothing on screen. The console works as usual. pauseDisplay(false), or
        the Resume button over the view, sends everything that changed in one
        go and fits the view if a layout asked to. View → Pause display
        toggles it."""
        session.pause_display(bool(on))

    @cmd
    def center(*d):
        """center() fits the whole graph; center(seq) zooms to the given elements."""
        if session.display_paused:
            session._center_pending = True         # done when the display is resumed
            return
        session.flush()     # the display must know about new nodes before it centers on them
        if not d:
            session.emit({"type": "center", "nodes": [], "edges": []})
            return
        items = list(elements_of(d[0] if len(d) == 1 else d))
        if not items:
            raise GuessError("nothing to center on")
        session.emit({"type": "center",
                      "nodes": [x._id for x in items if isinstance(x, Node)],
                      "edges": [x._id for x in items if isinstance(x, Edge)]})

    @cmd
    def lastClick():
        """lastClick() is where the display was last clicked, as (x, y) in graph
        coordinates, or None before the first click."""
        p = getattr(session, "last_click", None)
        return None if p is None else (float(p[0]), float(p[1]))

    # ---- help -------------------------------------------------------------------
    @cmd
    def help(obj=None, console=False):
        """help() opens the help browser (searchable commands and examples; also
        F1 or Cmd/Ctrl+K for the command palette); help(command) shows that
        command's documentation in it. console=true also prints it here.
        Outside the app (a Python kernel), it's printed."""
        import sys
        if obj is None:
            session.emit({"type": "help", "topic": None})
            print("Help is open beside the graph: search commands and examples, or "
                  "type help(name), e.g. help(colorize). Cmd/Ctrl+K searches everything.")
            return
        if callable(obj) and getattr(obj, "__name__", None) in session.system:
            session.emit({"type": "help", "topic": obj.__name__})
            if sys.platform == "emscripten" and not console:   # the app: the side panel shows it
                return
        if isinstance(obj, Field):
            print(f"{obj.kind} field '{obj.name}' ({obj.type}), default {obj.default!r}")
            if (obj.kind, obj.name) in g.lazy_fields:
                print(f"computed by GUESS: showSource({obj.name}) shows how")
            return
        try:
            sig = str(inspect.signature(obj))
        except (TypeError, ValueError):
            sig = "(...)"
        name = getattr(obj, "__name__", type(obj).__name__)
        print(f"{name}{sig}")
        doc = inspect.getdoc(obj)
        if doc:
            print(doc)

    _PLUMBING = {"_nx", "to_networkx", "_arrays", "_csr", "_weight"}   # helpers every measure uses

    @cmd
    def showSource(obj, show=True):
        """showSource(command) shows the Python code of a GUESS command, and
        showSource(field) the code that computes a computed field such as
        showSource(pagerank) or showSource(betweenness), with the file and line it
        comes from, in a window with a Copy button (to start your own version).
        A short wrapper is followed into the helpers it calls. Many measures
        hand the work to igraph or networkx when they can: the code shows where,
        and a note says which library ran. show=false prints the code instead."""
        target = obj.name if isinstance(obj, Field) else obj
        fn = None
        if isinstance(target, str):
            for kind in (NODE, EDGE):
                fn = fn or g.lazy_fields.get((kind, target))
            fn = fn or session.ns.get(target)
            if fn is None:
                raise GuessError(f"no command or computed field named {target!r}")
            if isinstance(fn, Field):
                raise GuessError(f"{target} is a field of the data, not computed by GUESS: it has no code")
        else:
            fn = target
        fn = inspect.unwrap(fn)
        if not callable(fn):
            raise GuessError(f"showSource() needs a command or a field, not {type(fn).__name__}")
        name = getattr(target, "__name__", target)
        parts, seen, todo = [], [], [fn]
        while todo and len(seen) < 4:
            f = todo.pop(0)
            if f in seen:
                continue
            seen.append(f)
            try:
                lines, start = inspect.getsourcelines(f)
                path = inspect.getsourcefile(f) or "?"
            except (OSError, TypeError):
                parts.append({"where": f"{getattr(f, '__name__', f)}: no Python source (built in or compiled)", "code": ""})
                continue
            code = inspect.cleandoc("".join(lines)) if lines[0][:1].isspace() else "".join(lines).rstrip()
            parts.append({"where": f"guess/{os.path.basename(path)}, line {start}", "code": code})
            if len(lines) <= 6:      # a wrapper such as lambda g: _hits(g)[0]: show what it calls
                mod = getattr(f, "__globals__", {})
                todo += [mod[n] for n in f.__code__.co_names if n not in _PLUMBING
                         and inspect.isfunction(mod.get(n)) and mod[n].__module__ == f.__module__]
        text = "\n".join(p["code"] for p in parts)
        libs = []
        if "igr." in text:
            from . import igr
            libs.append("igraph (loaded now)" if igr.module() else "igraph when it's loaded (not loaded now)")
        if "nx." in text or "networkx" in text:
            libs.append("networkx")
        note = f"The work may be done by {' or '.join(libs)}: see the calls in the code." if libs else ""
        if show:
            session.emit({"type": "source", "title": f"showSource({name})", "parts": parts, "note": note})
            print(f"source of {name}: {parts[0]['where']}"
                  + (f" and {len(parts) - 1} helper{'s' * (len(parts) > 2)}" if len(parts) > 1 else "")
                  + " (in the window; showSource(..., show=false) prints it here)")
        else:
            for p in parts:
                print(f"# {p['where']}\n{p['code']}")
            if note:
                print(f"# {note}")

    @cmd
    def setTimeLimit(seconds=0):
        """setTimeLimit(30) stops any console run that takes longer than 30
        seconds, as if you had pressed Stop; setTimeLimit(0) (or no argument)
        removes the limit. Layouts stop where they are and keep their
        positions. Calls into compiled code (igraph, numpy, Graphviz) only
        notice the stop when they return. For one command, use
        `with timeLimit(10):` instead. This session only."""
        s = float(seconds or 0)
        if s < 0:
            raise GuessError("setTimeLimit: seconds can't be negative")
        session.time_limit = s
        session.emit({"type": "timeLimit", "seconds": s})
        print(f"console runs stop after {s:g} s" if s else "no time limit")

    class _TimeLimit:
        def __init__(self, seconds):
            self.seconds = float(seconds)

        def __enter__(self):
            import time
            self.outer = DEADLINE[0]
            self.mine = (time.monotonic() + self.seconds, self.seconds)
            if self.outer is None or self.mine[0] < self.outer[0]:
                DEADLINE[0] = self.mine
            return self

        def __exit__(self, kind, err, tb):
            DEADLINE[0] = self.outer
            if isinstance(err, TimeLimitReached) and getattr(err, "limit", None) is self.mine:
                print(f"stopped after {self.seconds:g} s (timeLimit); carrying on")
                return True
            return False

    @cmd
    def timeLimit(seconds):
        """with timeLimit(10): forceLayout() runs the block for at most 10
        seconds, then carries on after it: a layout keeps the positions it
        reached, a simulation or an ERGM fit stops where it is. Works in
        scripts too. Long-running commands notice the limit when they report
        progress, so a single call into compiled code (igraph, numpy,
        Graphviz) runs to its end first. setTimeLimit(s) limits every
        console run instead."""
        if float(seconds) <= 0:
            raise GuessError("timeLimit: seconds should be more than 0")
        return _TimeLimit(seconds)

    @cmd
    def overviewMap(on=True):
        """overviewMap() shows a small map of the whole graph in the bottom-right
        corner, with a box around the part in view: click or drag in it to move
        there, scroll over it to zoom. overviewMap(false) hides it. The browser
        remembers the choice (also View → Overview map)."""
        session.emit({"type": "overviewMap", "on": bool(on)})

    # Java-style booleans used throughout the original GUESS scripts
    session._bind("true", True, kind="command")
    session._bind("false", False, kind="command")

    # type names for addNodeField(...)
    for tname in ("VARCHAR", "INTEGER", "INT", "DOUBLE", "FLOAT", "BOOLEAN", "LIST"):
        session.ns.setdefault(tname, tname)


def _connected(a, b):
    return any(e.opposite(a) is b for e in a._inc.values())


def _minus(a, b):
    drop = {id(x) for x in b}
    return GSet(x for x in a if id(x) not in drop)


def _field(f):
    return as_field(None, f)
