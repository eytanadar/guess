"""Global GUESS commands (the equivalents of scripts/Main.py wrappers)."""
import inspect
import math
import os
import random

from . import colors, formats, gdf, gexf
from .model import DEADLINE, EDGE, NODE, Edge, Field, GSet, GuessError, Node, TimeLimitReached, as_field, elements_of, encoded, group_by, natural_key, order_key, ordered_groups, sort_by, note


def install(session):
    g = session.graph

    def _field(f):
        """A field, or a field's name: resize(degree) and resize("degree") both work."""
        return as_field(session.graph, f)

    def cmd(fn, name=None):
        session.register_command(name or fn.__name__, fn)
        return fn

    # ---- loading / saving ------------------------------------------------
    def _unpacked(filename):
        from .connectors import unpack      # a .gz, .bz2, .xz, .zst or .zip: the file inside it
        return unpack(str(filename)) or filename

    def _load(filename, reader, label, id=None):  # noqa: A002
        with open(_unpacked(filename), encoding="utf-8-sig", errors="replace") as fh:
            text = fh.read()
        g.clear()
        nn, ne = reader(g, text)
        if id is not None:
            g.tidy_names(id)
        session.scene()
        note(f"loaded {nn} nodes, {ne} edges from {os.path.basename(filename)} ({label})")

    @cmd
    def freshStart(execute=False):
        """Does what Settings → Start fresh does: forgets what GUESS saved in this
        browser (the autosaved session, the command history, settings and panel
        sizes, uploaded files) and reloads the page with the sample graph. Only
        freshStart(execute=true) does it; without it, nothing happens.

        Arguments:
            execute  true to clear everything and reload (default false)

        Example: freshStart(execute=true)"""
        if execute is not True:
            note("freshStart() did nothing. freshStart(execute=true) forgets the saved session, "
                 "history, settings and uploads, and reloads with the sample graph.")
            return
        session.emit({"type": "freshStart"})

    @cmd
    def freeMemory():
        """Forgets what GUESS keeps only for undoing and previewing: the undo
        and redo history (which holds a whole graph after a load, so the load
        can be undone) and what hovering best* table rows previews. Then
        Python's garbage collector runs. The graph, saved states, other graph
        tabs and your variables stay. In the browser, Python reuses the freed
        memory, but the page doesn't shrink until it's reloaded.

        Example: freeMemory()"""
        import gc
        stacks = session.undo_stack + session.redo_stack
        values = sum(e["journal"].size() for e in stacks if e.get("journal") is not None)
        session.undo_stack.clear()
        session.redo_stack.clear()
        session._live = None
        previews = getattr(session, "row_previews", {})
        for k in previews:            # keys stay taken: older rows' keys mustn't point at new previews
            previews[k] = None
        session.ns.pop("_", None)
        gc.collect()
        note(f"freeMemory: forgot {len(stacks)} undo step{'s' * (len(stacks) != 1)} "
             f"({values:,} recorded values) and {len(previews)} row preview{'s' * (len(previews) != 1)}; "
             "undo starts again from here")

    @cmd
    def makeFromGDF(filename):
        """Replace the current graph with the contents of a GDF file.

        Arguments:
            filename  path of the .gdf file to read"""
        _load(filename, gdf.read, "GDF")

    @cmd
    def makeFromVNA(filename, id=None):  # noqa: A002
        """Replace the current graph with a NetDraw VNA
        file: node attributes become node fields, each relation column of the
        ties an edge field (ties are directed, unless every tie has its reverse
        with the same values: then one undirected edge per pair; a row with every
        relation 0 is no tie), and the node and tie properties (x, y, color, size, shortlabel,
        active) set positions, colors, sizes, labels and what's visible.

        Arguments:
            filename  path of the .vna file to read
            id        the node field to name the nodes by, e.g. id="label"
                      (default: the VNA node ids)

        Example: makeFromVNA("net.vna")"""
        _load(filename, formats.read_vna, "VNA", id)

    @cmd
    def makeFromTLP(filename, id=None):  # noqa: A002
        """Replace the current graph with a Tulip TLP
        file: its nodes and edges (directed, except those exportTLP marked
        undirected; node names too, from exportTLP's "name" property), labels, positions, colors and sizes
        (viewLabel, viewLayout, viewColor, viewSize), its other properties as
        fields, and each node's subgraph (cluster) in the node field `subgraph`.

        Arguments:
            filename  path of the .tlp file to read
            id        the node field to name the nodes by, e.g. id="label"
                      (default: n0, n1, ... from the Tulip node numbers)

        Example: makeFromTLP("graph.tlp")"""
        _load(filename, formats.read_tlp, "Tulip", id)

    @cmd
    def makeFromGephi(filename, id=None):  # noqa: A002
        """Replace the current graph with the
        graph in a Gephi project: nodes and edges, their columns as fields,
        positions, colors and sizes, edge weights, edge types (the edge field
        `relation`) and time intervals (as ranges, see showTime). Columns that
        change over time become text ("3 [1920, 1925]; 5 [1925, 1930]").

        Arguments:
            filename  path of the .gephi project file to read
            id        the node field to name the nodes by, e.g. id="label"
                      (default: the Gephi node ids)

        Example: makeFromGephi("project.gephi")"""
        from . import gephi
        with open(filename, "rb") as fh:
            data = fh.read()
        g.clear()
        nn, ne = gephi.read_gephi(g, data)
        if id is not None:
            g.tidy_names(id)
        session.scene()
        note(f"loaded {nn} nodes, {ne} edges from {os.path.basename(filename)} (Gephi)")

    @cmd
    def makeFromGT(filename, id=None):  # noqa: A002
        """Replace the current graph with a graph-tool .gt file (as Netzschleuder
        offers its networks, often compressed: .gt.zst): vertex and edge
        property maps become fields, a vertex "name" names the nodes and _pos
        places them. Pickled Python objects aren't read (unpickling runs code).

        Arguments:
            filename  path of the .gt file to read
            id        the node field to name the nodes by, e.g. id="label"
                      (default: the name property when every vertex has a
                      different one; else n0, n1, ...)

        Example: makeFromGT("network.gt.zst")"""
        from .gtformat import read_gt
        with open(_unpacked(filename), "rb") as fh:
            data = fh.read()
        g.clear()
        nn, ne = read_gt(g, data)
        if id is not None:
            g.tidy_names(id)
        session.scene()
        note(f"loaded {nn} nodes, {ne} edges from {os.path.basename(filename)} (graph-tool)")

    @cmd
    def makeFromRData(filename, name=None, directed=None, edges=False):
        """Replace the current graph with a network saved by R (save() or
        saveRDS(): .rda, .RData, .rds), without R: an igraph object (the
        vertex attribute name as node names, other attributes as fields), a
        statnet network object (vertex.names as node names, vertex and edge
        attributes as fields, bipartite as the node field kind), networkDynamic's spells
        as ranges and its time-varying attributes as timed fields (showTime,
        makeSnapshots), a list of networks side by side with the node field
        network naming each one's network (for ergm(..., networks=network);
        names become "network:name"), or a square matrix as an adjacency
        matrix (sna's; values other than 1 in weight). A data frame, or a matrix that
        isn't square (RSiena's s50a), is returned as a table instead (the graph stays), unless edges=true.
        Lists the file's objects.

        Arguments:
            filename  path of the R data file
            name      which object to read (default: the first network, else
                      the first list of networks, else the first square
                      matrix, else the first data frame)
            directed  for a matrix: true reads it as directed, false as
                      undirected (a tie when either cell is nonzero, as
                      igraph's mode="max"); default: directed unless
                      the matrix is symmetric; for edges=true, true makes
                      the edges directed
            edges     true reads a data frame (or a matrix that isn't
                      square) as an edge list, as makeFromCSV reads one:
                      the first two columns named from/to, V1/V2, ego/alter,
                      ... (or columns Source and Target) hold the edges,
                      the others become edge fields

        Example: makeFromRData("flo.rda", "flomarriage")
        Example: makeFromRData("Ecoli.data.rda", "regDB.adj", directed=False)"""
        from . import rdata
        if not os.path.isfile(str(filename)):
            raise GuessError(f"no file named {filename!r}")
        with open(filename, "rb") as fh:
            objs = rdata.unserialize(fh.read())
        base = os.path.basename(filename)
        if len(objs) > 1 or None not in objs:
            print(f"{base}: " + "; ".join(f"{k}: {rdata.what(v)}" for k, v in objs.items()))

        def kind(v):
            if not isinstance(v, rdata.RObj):
                return None
            dim = v.attr("dim")
            return ("network" if "network" in v.classes or "igraph" in v.classes else "networks" if rdata.network_list(v)
                    else "frame" if "data.frame" in v.classes or dim and len(dim) == 2 and dim[0] != dim[1]
                    else "matrix" if dim and len(dim) == 2 and dim[0] == dim[1] and
                    v.kind in ("integer", "double", "logical") else None)
        if name is None:
            found = [(k, v) for want in ("network", "networks", "matrix", "frame") for k, v in objs.items()
                     if kind(v) == want]
            if not found:
                raise GuessError(f"{base} holds no network, square matrix or data frame")
            name, obj = found[0]
        elif name not in objs:
            raise GuessError(f"{base} has no object {name!r} (it has {', '.join(map(str, objs))})")
        else:
            obj = objs[name]
        what = kind(obj)
        if what == "frame":
            from .outformats import Rows, to_format
            rows = rdata.table_rows(obj) if "data.frame" in obj.classes else rdata.matrix_rows(obj)
            if not edges:
                return Rows(rows, to_format(session, "table"))
            head = [c for c in (rows[0] if rows else {}) if c != "row"]
            cell = lambda v: "" if v is None else str(int(v)) if isinstance(v, float) and v.is_integer() else str(v)  # noqa: E731
            table = [head] + [[cell(r[c]) for c in head] for r in rows]
            if gexf.rows_kind(table)[0] != "edges":
                raise GuessError(f"{name}: name the edge columns from and to (or Source and Target) to read it as "
                                 f"edges (columns: {', '.join(head)})")
            g.clear()
            _k, _nn, ne = gexf.read_csv(g, None, bool(directed), rows=table)
            session.scene()
            print(f"loaded {len(g._nodes)} nodes, {ne} edges from {name} in {base} (R data frame)")
            return
        if what is None:
            raise GuessError(f"{name} is {rdata.what(obj)}: makeFromRData reads networks, lists of networks, square matrices and data frames")
        g.clear()
        if what == "network":
            nn, ne, notes = (rdata.build_igraph if "igraph" in obj.classes else rdata.build_network)(g, obj)
        elif what == "networks":
            nn, ne, notes = rdata.build_network(g, None, rdata.network_list(obj))
        else:
            (nn, ne), notes = rdata.build_matrix(g, obj, directed), []
        from .model import scatter_position
        for n in g._nodes_list():       # R objects carry no coordinates: start unplaced, so loading lays them out
            n.x, n.y = scatter_position(n._name)
        session.scene()
        label = f"{name} in {base}" if name else base
        print(f"loaded {nn} nodes, {ne} edges from {label} (R)" + "".join(f"; {x}" for x in notes))

    @cmd
    def makeFromPajek(filename, network=None, id=None):  # noqa: A002
        """Replace the current graph with a Pajek
        network; nodes are named pajek1, pajek2, ... with the file's labels.
        Arcs are directed, edges undirected, line values become `weight`.
        Relation numbers (*Arcs :2 "friend") go into the edge field `relation`;
        a two-mode network (*Vertices 30 10) gets a node field `kind` (1 for the
        first 10 vertices, 2 for the rest), ready for project(kind, 1); time
        intervals like [5-10,12-*] become ranges for showTime and rcontains.
        A Pajek project (.paj) loads one network and each partition (INTEGER
        field), vector (DOUBLE field), permutation (INTEGER field) and cluster
        (BOOLEAN field) that fits its vertices.

        Arguments:
            filename  path of the Pajek file (.net, or a .paj project)
            network   for a .paj project, which network to load: its number
                      (1, 2, ...) or its name (default: the first)
            id        the node field to name the nodes by, e.g. id="label"
                      (default: pajek1, pajek2, ...)

        Example: makeFromPajek("file.net")"""
        _load(filename, lambda gr, text: formats.read_pajek(gr, text, network), "Pajek", id)

    def _pajek_fields(fields):
        if fields is None:
            return []
        return [_field(f) for f in (fields if isinstance(fields, (list, tuple)) else [fields])]

    @cmd
    def exportPajek(filename=None, partitions=None, vectors=None, bom=False):
        """Write the graph for Pajek: vertices with labels and positions,
        directed edges as *Arcs and undirected ones as *Edges with their
        weights (and time ranges). Offered as a download.

        Arguments:
            filename    file to write (default: graph.net, or graph.paj when
                        partitions or vectors are given); a name ending in
                        .zip writes a zip of Pajek files (as exportPajekZip)
            partitions  node fields (one, or a list) to write as Pajek
                        partitions; giving any makes a Pajek project (.paj).
                        A text field is numbered 1, 2, ... in sorted order
            vectors     number node fields (one, or a list) to write as Pajek
                        vectors in the project
            bom         true starts the file with a UTF-8 byte-order mark (Excel needs one
                        to read accented or non-Latin text; default false)

        Example: exportPajek("graph.net")
        Example: exportPajek("g.paj", partitions=[cluster], vectors=pagerank)"""
        if str(filename).lower().endswith(".zip"):     # a zip is binary: the zip writer makes it
            return session.ns["exportPajekZip"](filename, partitions=partitions, vectors=vectors)
        parts, vecs = _pajek_fields(partitions), _pajek_fields(vectors)
        if filename is None:
            filename = "graph.paj" if parts or vecs else "graph.net"
        name = os.path.splitext(os.path.basename(filename))[0]
        _offer(filename, formats.write_pajek(g, parts, vecs, name), ".paj" if parts or vecs else ".net", bom=bom)

    def _read_text(filename):
        if not os.path.isfile(str(filename)):
            raise GuessError(f"no file named {filename!r}")
        with open(_unpacked(filename), encoding="utf-8-sig", errors="replace") as fh:
            return fh.read()

    def _read_values(filename, name, ftype, order=False):
        text = _read_text(filename)
        name = name or os.path.splitext(os.path.basename(filename))[0]
        f = formats.read_pajek_values(g, text, name, ftype, order)
        note(f"added node field {f.name} from {os.path.basename(filename)}")
        return f

    @cmd
    def readPartition(filename, name=None):
        """Add a Pajek partition as an INTEGER node field, one value per vertex
        in Pajek order (pajek1, pajek2, ... for a graph from makeFromPajek).

        Arguments:
            filename  path of the .clu file to read
            name      name of the new field (default: the file's name)

        Example: readPartition("groups.clu")"""
        return _read_values(filename, name, "INTEGER")

    @cmd
    def readVector(filename, name=None):
        """Add a Pajek vector as a DOUBLE node field, one value per vertex in
        Pajek order.

        Arguments:
            filename  path of the .vec file to read
            name      name of the new field (default: the file's name)

        Example: readVector("sizes.vec")"""
        return _read_values(filename, name, "DOUBLE")

    @cmd
    def readPermutation(filename, name=None):
        """Add a Pajek permutation as an INTEGER node field: each vertex's place
        in an order (1 to n, each once), in Pajek vertex order, e.g. for
        sortBy(order) or circleLayout(order).

        Arguments:
            filename  path of the .per file to read
            name      name of the new field (default: the file's name)

        Example: readPermutation("order.per")"""
        return _read_values(filename, name, "INTEGER", order=True)

    @cmd
    def readCluster(filename, name=None):
        """Read a Pajek cluster, a list of vertex numbers, as a BOOLEAN node
        field (true for its vertices) and return those nodes.

        Arguments:
            filename  path of the .cls file to read
            name      name of the new field (default: the file's name)

        Example: readCluster("core.cls")"""
        text = _read_text(filename)
        f, nodes = formats.read_pajek_cluster(g, text, name or os.path.splitext(os.path.basename(filename))[0])
        note(f"added node field {f.name} from {os.path.basename(filename)}: {len(nodes)} nodes")
        return GSet(nodes, f.name)

    @cmd
    def exportPartition(field, filename=None, bom=False):
        """Write a node field as a Pajek partition, in the vertex order
        exportPajek uses. A text field is numbered 1, 2, ... in sorted order;
        no value is 0. Offered as a download.

        Arguments:
            field     the node field to write (a field or its name)
            filename  file to write (default: the field's name + .clu)
            bom       true starts the file with a UTF-8 byte-order mark (Excel needs one to
                      read accented or non-Latin text; default false)

        Example: exportPartition(cluster)"""
        f = _field(field)
        _offer(filename or f"{f.name}.clu", formats.write_pajek_values(g, f, "partition"), ".clu", bom=bom)

    @cmd
    def exportVector(field, filename=None, bom=False):
        """Write a number node field as a Pajek vector, in the vertex order
        exportPajek uses. Offered as a download.

        Arguments:
            field     the number node field to write (a field or its name)
            filename  file to write (default: the field's name + .vec)
            bom       true starts the file with a UTF-8 byte-order mark (Excel needs one to
                      read accented or non-Latin text; default false)

        Example: exportVector(pagerank)"""
        f = _field(field)
        _offer(filename or f"{f.name}.vec", formats.write_pajek_values(g, f, "vector"), ".vec", bom=bom)

    @cmd
    def makeFromGML(filename, id=None):  # noqa: A002
        """Replace the current graph with a GML file (Graph Modeling Language, as
        written by networkx, igraph, yEd and Cytoscape: labels, graphics x/y,
        fill color, size and shape, and every other attribute as a field). For
        compatibility with GUESS 2006, a GraphML (XML) file works too.

        Arguments:
            filename  path of the .gml (or GraphML) file to read
            id        the node field to name the nodes by, e.g. id="label"
                      (default: a name attribute, else labels, when every
                      node has a different one; else the GML ids)"""
        with open(_unpacked(filename), encoding="utf-8-sig", errors="replace") as fh:
            xml = fh.read(4096).lstrip().startswith("<")
        if xml:
            _load(filename, formats.read_graphml, "GraphML", id)
        else:
            _load(filename, formats.read_gml, "GML", id)

    @cmd
    def makeFromGraphML(filename, id=None):  # noqa: A002
        """Replace the current graph with a GraphML file.

        Arguments:
            filename  path of the .graphml file to read
            id        the node field to name the nodes by, e.g. id="label"
                      (default: a name attribute when every node has one; else the GraphML ids)"""
        _load(filename, formats.read_graphml, "GraphML", id)

    @cmd
    def makeFromDOT(filename, id=None):  # noqa: A002
        """Replace the current graph with a Graphviz DOT file (.dot, .gv): node
        and edge statements, subgraphs (cluster_* members get a `cluster` field),
        default attributes; pos, color/fillcolor, label, width/height, shape,
        penwidth and weight map to GUESS, other attributes become fields.

        Arguments:
            filename  path of the .dot or .gv file to read
            id        the node field to name the nodes by, e.g. id="label"
                      (default: the DOT node ids)"""
        from . import dot
        _load(filename, dot.read_dot, "DOT", id)

    @cmd
    def makeFromMermaid(filename, layout=True):
        """Replace the current graph with a Mermaid
        flowchart (flowchart/graph TD, LR, ...): node shapes and labels, every link
        form (-->, ---, -.->, ==>, --o, <-->, with labels), chains and & groups,
        subgraphs (a `cluster` field, drawn as labeled hulls), style, classDef
        and class colors.

        Arguments:
            filename  path of the Mermaid file (.mmd) to read
            layout    true lays the chart out in layers in its own direction
                      (Mermaid has no positions); false scatters the nodes

        Example: makeFromMermaid("chart.mmd")"""
        from . import mermaid
        from .model import scatter_position
        with open(filename, encoding="utf-8-sig", errors="replace") as fh:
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
        note(f"loaded {nn} nodes, {ne} edges from {os.path.basename(filename)} (Mermaid {direction})")

    @cmd
    def makeFromDL(filename):
        """Replace the current graph with a UCINET DL file (fullmatrix, edgelist1, nodelist1).
        Ties are directed, unless every tie has its reverse with the same weight
        (a symmetric network): then one undirected edge per pair.

        Arguments:
            filename  path of the DL file to read"""
        _load(filename, formats.read_dl, "DL")

    @cmd
    def makeFromGEXF(filename, id=None):  # noqa: A002
        """Replace the current graph with a GEXF file (Gephi's format): attributes,
        colors, positions, sizes, edge weights and thickness.

        Arguments:
            filename  path of the .gexf file to read
            id        the node field to name the nodes by, e.g. id="label"
                      (default: the GEXF node ids)"""
        _load(filename, gexf.read_gexf, "GEXF", id)

    @cmd
    def makeFromCSV(filename, nodes=None, directed=None, source=None, target=None, interaction=None,
                    weight=None, header=True, id=None, delimiter=None):  # noqa: A002
        """Replace the graph with a spreadsheet table as Gephi reads it: an
        edge table (Source, Target[, Type, Weight, Label, ...]), an adjacency
        matrix, a two-mode incidence matrix (names down and other names
        across, numbers inside, as people by groups: kind = "row" or
        "column") or an adjacency list. Opening just a node table adds its columns
        to the current graph's nodes (matched by Id). Other columns become
        fields. As in Cytoscape, any columns can hold the edges (source=,
        target=). A node table needs an Id column (or id=); a name column
        becomes the label when there is no Label column. A first column with
        an empty header holding 1, 2, 3, ... (R's write.csv row names) is
        skipped.

        Arguments:
            filename     path of the CSV/TSV file (an .xlsx is passed to
                         makeFromExcel); a SAS transport file (.xpt) is read
                         as a table too, with N1/N2, from/to or ego/alter
                         as its first two columns taken as source and target
            nodes        path of a node table (Id[, Label, ...]) to read too
            directed     true makes edges without a Type column directed;
                         false leaves them undirected (the default, but an
                         adjacency matrix that isn't symmetric is directed
                         unless directed=false). "NA" cells of a matrix
                         are no tie; a node whose row is all NA gets
                         respondent = false (for imputeTies)
            source       column holding each edge's source, by header or
                         number from 0
            target       column holding each edge's target, as for source
            interaction  column holding the type of interaction (stored in
                         the edge field `interaction`)
            weight       column holding the edge weight
            header       false reads a table without a header row, edge or
                         node table (columns col0, col1, ... numbered as
                         source=0, target=1 pick them; a node table's names
                         in col0 unless id= says otherwise)
            id           in a node table, the column (header or number) that
                         holds the nodes' names; "Tri-R Pueblo" also matches
                         the node Tri_R_Pueblo; "row": row 1 is node 1, row 2
                         node 2, ... (when the edges number the table's rows)
            delimiter    what separates the file's columns, when guessing
                         goes wrong: " " (spaces, as R's write.table and
                         pandas' sep=" " write), "\t", ";", "|", ...

        Example: makeFromCSV("edges.csv", "nodes.csv")
        Example: makeFromCSV("ppi.tsv", source="gene_a", target="gene_b", interaction="type")
        Example: makeFromCSV("sites.csv", id="Site")
        Example: makeFromCSV("nodes.xpt", id="NID")
        Example: makeFromCSV("s_nodes.xpt", id="row")
        Example: makeFromCSV("languages.txt", source="Meaning", target="Word", delimiter=" ")"""
        cols = dict(source=source, target=target, interaction=interaction, weight=weight)
        chosen = any(v is not None for v in cols.values()) or (not header and id is None)
        if str(filename).lower().endswith((".xlsx", ".xlsm")):
            return session.system["makeFromExcel"][0](filename, nodes=nodes, directed=directed,
                                                      **({**cols, "header": header} if chosen else {}))

        def read(name, node_table=False):
            if str(name).lower().endswith(".xpt"):
                text = xpt_text(name)
            else:
                with open(_unpacked(name), encoding="utf-8-sig", errors="replace") as fh:
                    text = fh.read()
                    text = drop_row_names(split_by(text) if delimiter is not None and name == filename else text)
            if node_table and not header and (name == nodes or id is not None):
                text = numbered_header(text)
            key = id
            if node_table and key is None and name == nodes and gexf.table_kind(text)[0] != "nodes":
                key = 0         # a node table without an Id column (R's write.csv): the first column names the nodes
            return with_id(text, key) if node_table and key is not None else text

        def split_by(text):
            # the columns as delimiter= splits them, written back as plain CSV for the rest to read
            import csv as _csv
            import io as _io
            out = _io.StringIO()
            _csv.writer(out).writerows(_csv.reader((ln.strip() for ln in text.splitlines()), delimiter=str(delimiter),
                                                   skipinitialspace=delimiter == " "))
            return out.getvalue()

        def numbered_header(text):
            # header=false: the first row is data; columns col0, col1, ... (as source=0 numbers them)
            import csv as _csv
            import io as _io
            rows = gexf._rows(text)
            out = _io.StringIO()
            _csv.writer(out).writerows([[f"col{k}" for k in range(max(map(len, rows), default=0))]] + rows)
            return out.getvalue()

        def drop_row_names(text):
            # R's write.csv: a first column headed "" holding row numbers 1, 2, ... is row names, not data
            # (unless the header repeats them: an adjacency matrix with nodes named 1, 2, ...)
            import csv as _csv
            import io as _io
            rows = gexf._rows(text)
            if len(rows) < 2 or not rows[0] or rows[0][0].strip() or len(rows[0]) < 2:
                return text
            first = [r[0].strip() if r else "" for r in rows[1:]]
            if first != [str(i) for i in range(1, len(rows))] or [h.strip() for h in rows[0][1:]] == first:
                return text
            out = _io.StringIO()
            _csv.writer(out).writerows(r[1:] for r in rows)
            return out.getvalue()

        def xpt_text(name):
            # a SAS transport file becomes the CSV text the rest of makeFromCSV reads
            import csv as _csv
            import io as _io
            from . import xport
            if not os.path.exists(name):
                raise GuessError(f"no file named {name!r}")
            columns, rows, datasets = xport.read_xport(name)
            if len(datasets) > 1:
                print(f"{os.path.basename(name)} holds {len(datasets)} datasets ({', '.join(datasets)}); "
                      f"reading the first, {datasets[0]}")
            out = _io.StringIO()
            _csv.writer(out, quoting=_csv.QUOTE_ALL).writerows(
                [columns] + [[xport.cell_text(v) for v in r] for r in rows])
            return out.getvalue()

        def with_id(text, id):  # noqa: A002
            # the id= column becomes Id (a column already called Id keeps its values as Id_)
            import csv as _csv
            import io as _io
            rows = gexf._rows(text)
            if not rows:
                return text
            low = [h.lower() for h in rows[0]]
            if str(id).lower() == "row" and "row" not in low:
                # node i is the table's i-th row (Moody's SAS files: edges N1, N2 number the node table's rows)
                head = ["Id_" if h.lower() == "id" else h for h in rows[0]]
                out = _io.StringIO()
                _csv.writer(out).writerows([["Id"] + head] + [[str(i)] + r for i, r in enumerate(rows[1:], 1)])
                return out.getvalue()
            k = int(id) if isinstance(id, int) else low.index(str(id).lower()) if str(id).lower() in low else None
            if k is None or k >= len(rows[0]):
                raise GuessError(f"makeFromCSV: no column {id!r} (columns: {', '.join(rows[0])})")
            head = ["Id_" if h.lower() == "id" and i != k else h for i, h in enumerate(rows[0])]
            head[k] = "Id"
            out = _io.StringIO()
            _csv.writer(out).writerows([head] + rows[1:])
            return out.getvalue()
        text = read(filename, node_table=nodes is None)
        if str(filename).lower().endswith(".xpt") and not chosen and id is None:
            # SAS has no Source/Target convention: N1/N2, from/to, ego/alter lead an edge list
            from . import xport
            head = gexf._rows(text)[0] if text.strip() else []
            pair = xport.edge_pair(head)
            if pair:
                cols.update(source=pair[0], target=pair[1])
                chosen = True
            elif gexf.table_kind(text)[0] not in ("edges", "nodes"):
                raise GuessError(f"makeFromCSV: say which columns hold the edges with source= and "
                                 f"target=, or the node names with id= (columns: {', '.join(head)})")
        if chosen:
            rows = gexf.choose_columns(gexf._rows(text), header=header, **cols)
            g.clear()
            _kind, _nn, ne = gexf.read_csv(g, None, bool(directed), rows=rows)
            if nodes is not None:
                gexf.read_csv(g, read(nodes, True))
            session.scene()
            note(f"loaded {len(g._nodes)} nodes, {ne} edges from {os.path.basename(filename)} (CSV edge table)")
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
        kind, nn, ne = gexf.read_csv(g, text, directed if directed is None else bool(directed))
        if nodes is not None:
            _k, more, _ = gexf.read_csv(g, read(nodes, True))
            nn += more
        session.scene()
        na = sum(c.strip().upper() == "NA" for r in _rows[1:] for c in r[1:]) if kind == "matrix" else 0
        silent = sum(v._vals.get("respondent") is False for v in g._nodes_list()) if na else 0
        note(f"loaded {len(g._nodes)} nodes, {ne} edges from {os.path.basename(filename)} "
              f"(CSV {'edge table' if kind == 'edges' else 'adjacency ' + kind if kind in ('matrix', 'list') else kind})"
              + ("; directed, as the matrix isn't symmetric" if kind == "matrix" and directed is None
                 and any(e._directed for e in g._edges_list()) else "")
              + (f"; {na} NA cells read as no tie" + (f", {silent} all-NA rows have respondent = false" if silent else "")
                 if na else "")
              + ("; two-mode, kind is \"row\" or \"column\": try project(kind, \"row\")" if kind == "incidence" else ""))

    def _split_lines(filename, comments, delimiter):
        # as networkx reads them: a comment runs to the end of its line; no delimiter splits on spaces and tabs
        if isinstance(filename, dict):                   # networkx's dict of lists
            return [[str(k)] + [str(x) for x in v] for k, v in filename.items()]
        if not isinstance(filename, str):                # a list of edges, as nx.from_edgelist takes
            return [[str(c) for c in (r if isinstance(r, (list, tuple)) else [r])] for r in filename]
        rows = []
        for ln in _read_text(filename).split("\n"):     # not splitlines(): U+2029 and friends can be in names
            if comments and comments in ln:
                ln = ln[:ln.index(comments)]
            r = [c.strip() for c in ln.strip().split(delimiter)] if delimiter else ln.split()
            if any(r):
                rows.append(r)
        return rows

    @cmd
    def makeFromEdgeList(filename, directed=False, comments="#", delimiter=None):
        """Replace the graph with an edge list, one edge per line, in the format
        networkx's read_edgelist reads: a source and a target, then optionally
        a weight or networkx's data dict ({} or {'weight': 2}; its keys become
        edge fields). Lines with fewer than two names are skipped. Compressed
        files (.gz, .bz2, .xz, .zst) are unpacked. Unlike networkx's Graph, every
        line is an edge: a repeated or reciprocal line is a parallel edge
        (the load says how many); simplify("last", loops=false) then merges
        them as networkx does, the last line winning.

        Arguments:
            filename   path of the edge list (.edges, .edgelist, .txt, ...),
                       or the edges themselves: a list of (source, target)
                       or (source, target, weight or data dict)
            directed   true makes the edges directed
            comments   text that starts a comment, to the end of the line
            delimiter  text between the columns (default: spaces or tabs;
                       commas when no line has a space or tab between names)

        Example: makeFromEdgeList("openflights_usa.edges.gz")
        Example: makeFromEdgeList([(0, 1), (1, 2), (2, 0)])
        Example: makeFromEdgeList("email-Enron.edges.gz", directed=true)"""
        rows = [r for r in _split_lines(filename, comments, delimiter) if len(r) >= 2]
        commas = not rows and delimiter is None and isinstance(filename, str)
        if commas:
            from .xport import edge_pair
            rows = [r for r in _split_lines(filename, comments, ",") if len(r) >= 2]
            if rows and (edge_pair(rows[0]) or {"source", "target"} <= {c.lower() for c in rows[0]}):
                rows = rows[1:]                          # a header line
        width = max((len(r) for r in rows), default=2)
        table = (gexf.edge_list(rows) if width > 2 else None) or (
            [["Source", "Target"] + [f"col{k}" for k in range(2, width)]] + rows)
        g.clear()
        _kind, _nn, ne = gexf.read_csv(g, None, bool(directed), rows=table)
        session.scene()
        es = g._edges_list()
        extra = len(es) - len({(e._n1._id, e._n2._id) if e._directed else frozenset((e._n1._id, e._n2._id)) for e in es})
        where = os.path.basename(filename) if isinstance(filename, str) else "a list"
        note(f"loaded {len(g._nodes)} nodes, {ne} edges from {where} (edge list"
             + (", split by commas" if commas and rows else "") + ")"
             + (f"; {extra} repeat a pair (parallel edges; simplify(\"last\", loops=false) merges them as networkx)"
                if extra else ""))

    @cmd
    def makeFromAdjList(filename, directed=False, comments="#", delimiter=None):
        """Replace the graph with an adjacency list, as networkx's read_adjlist
        reads it: each line is a node followed by its neighbours (a line with
        one name is a node without edges here). Compressed files (.gz, .bz2, .xz,
        .zst) are unpacked.

        Arguments:
            filename   path of the adjacency list (.adjlist, .txt, ...), or a
                       dict of lists ({node: [its neighbours]}) or a list
                       of lists (each a node, then its neighbours)
            directed   true makes the edges directed, from each line's first node
            comments   text that starts a comment, to the end of the line
            delimiter  text between the names (default: spaces or tabs)

        Example: makeFromAdjList("friends.adjlist")
        Example: makeFromAdjList({0: [1, 2], 1: [2], 3: []})"""
        rows = _split_lines(filename, comments, delimiter)
        g.clear()
        _kind, _nn, ne = gexf.read_csv(g, None, bool(directed), rows=rows, kind="list")
        session.scene()
        where = os.path.basename(filename) if isinstance(filename, str) else "a dict" if isinstance(filename, dict) else "a list"
        note(f"loaded {len(g._nodes)} nodes, {ne} edges from {where} (adjacency list)")

    def _load_edges(filename, kind, head, rows, directed, names):
        """Replace the graph with edge rows under head, plus the nodes in names (isolates too)."""
        g.clear()
        _k, _nn, ne = gexf.read_csv(g, None, bool(directed), rows=[head] + rows, kind="edges")
        for nm in names:
            if nm not in g._nodes:
                g.addNode(nm).label = nm
        session.scene()
        note(f"loaded {len(g._nodes)} nodes, {ne} edges from {os.path.basename(str(filename))} ({kind})")

    @cmd
    def makeFromLGL(filename):
        """Replace the graph with a Large Graph Layout (.lgl) file: a line
        "# name" starts a node, and each line under it names a neighbour,
        optionally with a weight. Edges are undirected.

        Arguments:
            filename  path of the .lgl file

        Example: makeFromLGL("graph.lgl")"""
        rows, names, at, weighted = [], [], None, False
        for ln in _read_text(filename).splitlines():
            r = ln.split()
            if r[:1] == ["#"] and len(r) > 1:
                at = r[1]
                names.append(at)
            elif r and at is not None:
                rows.append([at, r[0], r[1] if len(r) > 1 else "1"])
                names.append(r[0])
                weighted = weighted or len(r) > 1
        _load_edges(filename, "LGL", ["Source", "Target", "Weight"] if weighted else ["Source", "Target"],
                    rows if weighted else [r[:2] for r in rows], False, names)

    @cmd
    def makeFromDIMACS(filename, directed=True):
        """Replace the graph with a DIMACS file: "p max n m" (or "p edge",
        "p sp") gives n nodes named 1 to n, "a u v capacity" and "e u v" lines
        are edges (capacity becomes an edge field), "n id s" and "n id t" mark
        a flow problem's source and target in the node field `terminal`;
        "c" lines are comments.

        Arguments:
            filename  path of the DIMACS file (.dimacs, .max, .col, ...)
            directed  false makes the edges undirected (R's read_graph also
                      reads them directed)

        Example: makeFromDIMACS("flow.dimacs")"""
        rows, names, ends, cap = [], [], {}, False
        for ln in _read_text(filename).splitlines():
            r = ln.split()
            if not r or r[0] == "c":
                continue
            if r[0] == "p" and len(r) >= 3:
                names = [str(i) for i in range(1, int(r[2]) + 1)]
            elif r[0] in ("a", "e") and len(r) >= 3:
                rows.append(r[1:4] if r[0] == "a" else r[1:3])
                cap = cap or (r[0] == "a" and len(r) > 3)
            elif r[0] == "n" and len(r) >= 3:
                ends[r[1]] = r[2]
        _load_edges(filename, "DIMACS", ["Source", "Target", "capacity"] if cap else ["Source", "Target"],
                    [(x + ["1"])[:3] if cap else x[:2] for x in rows], directed, names)
        if ends:
            f = g.addNodeField("terminal", "VARCHAR", "")
            for nm, v in ends.items():
                if nm in g._nodes:
                    f.set(g._nodes[nm], v)

    @cmd
    def makeFromGraphDB(filename, directed=True):
        """Replace the graph with a binary GraphDB file (the graph-matching
        benchmark database's format): 16-bit little-endian words, the node
        count, then for each node its number of out-edges and their targets.
        Nodes are named 0 to n - 1.

        Arguments:
            filename  path of the file
            directed  false makes the edges undirected

        Example: makeFromGraphDB("si2_b03_m200.A00")"""
        import struct
        if not os.path.isfile(str(filename)):
            raise GuessError(f"no file named {filename!r}")
        with open(_unpacked(filename), "rb") as fh:
            raw = fh.read()
        words = struct.unpack(f"<{len(raw) // 2}H", raw[:len(raw) // 2 * 2])
        if not words:
            raise GuessError(f"{os.path.basename(str(filename))} is empty")
        n, at, rows = words[0], 1, []
        for i in range(n):
            if at >= len(words) or at + 1 + words[at] > len(words) or any(t >= n for t in words[at + 1:at + 1 + words[at]]):
                raise GuessError(f"{os.path.basename(str(filename))} isn't a GraphDB file (it ends early or names a node past {n - 1})")
            rows += [[str(i), str(t)] for t in words[at + 1:at + 1 + words[at]]]
            at += 1 + words[at]
        _load_edges(filename, "GraphDB", ["Source", "Target"], rows, directed, [str(i) for i in range(n)])

    def _offer(filename, text, ext="", bom=False):
        from .webexport import _offer_text      # a name ending in .zip gets a zip
        _offer_text(session, filename, text, ext, bom)

    @cmd
    def exportGEXF(filename="graph.gexf", bom=False):
        """Write the graph as GEXF 1.3 for Gephi (offered as a download).

        Arguments:
            filename  file to write
            bom       true starts the file with a UTF-8 byte-order mark (Excel needs one to
                      read accented or non-Latin text; default false)"""
        _offer(filename, gexf.write_gexf(g), ".gexf", bom=bom)

    @cmd
    def exportCSV(filename="edges.csv", table="edges", bom=False):
        """Write the edge table (Source, Target, Type, Weight, Label and edge
        fields) or the node table as CSV. Offered as a download.

        Arguments:
            filename  file to write
            table     "edges" or "nodes"
            bom       true starts the file with a UTF-8 byte-order mark (Excel needs one to
                      read accented or non-Latin text; default false)

        Example: exportCSV("nodes.csv", "nodes")"""
        if table not in ("edges", "nodes"):
            raise GuessError('table is "edges" or "nodes"')
        _offer(filename, gexf.write_csv(g, table), ".csv", bom=bom)

    @cmd
    def exportGML(filename, bom=False):
        """Write the graph as GML (networkx, igraph, yEd, Cytoscape and Gephi read
        it): fields, positions, colors and sizes. Offered as a download.

        Arguments:
            filename  file to write
            bom       true starts the file with a UTF-8 byte-order mark (Excel needs one to
                      read accented or non-Latin text; default false)"""
        text = formats.write_gml(g)
        _offer(filename, text, ".gml", bom=bom)

    @cmd
    def exportDOT(filename="graph.dot", clusters="cluster", layout=True, bom=False):
        """Write the graph for Graphviz: positions (fixed nodes pinned with !),
        sizes, shapes, colors, labels, hidden elements and every user field.
        makeFromDOT reads it back. Offered as a download.

        Arguments:
            filename  file to write
            clusters  name of the node field that groups nodes into cluster
                      subgraphs, e.g. "louvain_class"
            layout    false leaves positions out so Graphviz lays the graph
                      out itself
            bom       true starts the file with a UTF-8 byte-order mark (Excel needs one to
                      read accented or non-Latin text; default false)

        Example: exportDOT("graph.dot", clusters="louvain_class")"""
        from . import dot
        text = dot.write_dot(g, clusters=clusters, layout=layout)
        _offer(filename, text, ".dot", bom=bom)

    @cmd
    def exportTikZ(filename="graph.tex", width=8, bom=False):
        """Write the graph as a TikZ picture for LaTeX, from the node and
        edge fields: positions, sizes, shapes,
        colors, visible labels, line styles, arrows and arcs (hidden elements are
        left out). Include it with `\\input{fig.tex}` after `\\usepackage{tikz}` and
        `\\usetikzlibrary{shapes.geometric, arrows.meta, backgrounds, decorations.markings}`.
        Screen-only effects (bundled edges, hulls) and annotations (drawText and other
        drawings, legends) are not drawn; use the SVG export for those.
        Offered as a download.

        Arguments:
            filename  file to write
            width     width of the picture in cm
            bom       true starts the file with a UTF-8 byte-order mark (Excel needs one to
                      read accented or non-Latin text; default false)

        Example: exportTikZ("fig.tex")"""
        from . import tikz
        _offer(filename, tikz.write_tikz(g, width=float(width), session=session), ".tex", bom=bom)

    @cmd
    def exportMermaid(filename="graph.mmd", direction="LR", clusters="cluster", bom=False):
        """Write the graph as a Mermaid flowchart, to paste into Markdown
        (GitHub, GitLab, Notion, Obsidian) or the Mermaid live editor: node
        labels and shapes, directed (-->) and undirected (---) links with
        labels, dotted and thick lines, and colors as classDef classes.
        Mermaid lays the chart out itself, so positions are not kept. Hidden
        elements are left out. Offered as a download.

        Arguments:
            filename   file to write
            direction  flow direction: "TB", "BT", "LR" or "RL"
            clusters   name of the node field that groups nodes into subgraphs
            bom        true starts the file with a UTF-8 byte-order mark (Excel needs one to
                       read accented or non-Latin text; default false)

        Example: exportMermaid("graph.mmd")"""
        from . import mermaid
        _offer(filename, mermaid.write_mermaid(g, direction=direction, clusters=clusters), ".mmd", bom=bom)

    @cmd
    def exportGraphML(filename, bom=False):
        """Write the graph as GraphML (offered as a download in the browser).

        Arguments:
            filename  file to write
            bom       true starts the file with a UTF-8 byte-order mark (Excel needs one to
                      read accented or non-Latin text; default false)"""
        text = formats.write_graphml(g)
        _offer(filename, text, ".graphml", bom=bom)

    @cmd
    def exportGDF(filename, bom=False):
        """Write the graph to a GDF file (offered as a download in the browser).

        Arguments:
            filename  file to write
            bom       true starts the file with a UTF-8 byte-order mark (Excel needs one to
                      read accented or non-Latin text; default false)"""
        text = gdf.write(g)
        _offer(filename, text, ".gdf", bom=bom)

    @cmd
    def execfile(filename):
        """Run a Gython script file in the current namespace. A GUESS extension
        file is offered for installation instead.

        Arguments:
            filename  path of the script to run"""
        with open(filename, encoding="utf-8-sig") as fh:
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
        """Add a node (or return the existing one with that name). Extra
        keyword arguments set its fields, e.g. addNode("a", color=red); a
        field that doesn't exist yet is made, typed by the value.

        Arguments:
            name  the new node's name, or a removed node to put back with its
                  field values

        Example: addNode("zed", website="zed.org")"""
        from .model import _infer_type, _keyword_field
        for k, v in attrs.items():
            if k != "size" and k not in g.node_schema and (NODE, k) not in g.lazy_fields \
                    and _keyword_field(g.node_schema, k) is None:
                g.addNodeField(k, _infer_type(v), None)
        if isinstance(name, Node):
            if g._nodes.get(name._name) is not name:
                g.add([name])
            for k, v in attrs.items():
                setattr(name, k, v)
            return name
        return g.addNode(name, **attrs)

    def _end(x):
        # a name with no node yet makes the node, as networkx's add_edge does
        return g.addNode(x) if not isinstance(x, Node) and str(x) not in g._nodes else x

    @cmd
    def addEdge(source, target, **attrs):
        """Add an undirected edge between two nodes. Extra keyword arguments
        set its fields. A name with no node yet adds the node.

        Arguments:
            source  one end: a node or a node's name
            target  the other end: a node or a node's name

        Example: addEdge(v1, v2, weight=3)"""
        return g.addEdge(_end(source), _end(target), False, **attrs)

    @cmd
    def addUndirectedEdge(source, target, **attrs):
        """Add an undirected edge between two nodes, as addEdge does. Extra
        keyword arguments set its fields. A name with no node yet adds the
        node.

        Arguments:
            source  one end: a node or a node's name
            target  the other end: a node or a node's name"""
        return g.addEdge(_end(source), _end(target), False, **attrs)

    @cmd
    def addDirectedEdge(source, target, **attrs):
        """Add a directed edge from source to target. Extra keyword arguments
        set its fields. A name with no node yet adds the node.

        Arguments:
            source  the node the edge starts at (a node or its name)
            target  the node the edge points to (a node or its name)"""
        return g.addEdge(_end(source), _end(target), True, **attrs)

    @cmd
    def addPath(nodes, directed=False, **attrs):
        """Add edges along a list of nodes: the first to the second, the
        second to the third, and so on (networkx's add_path). Names with no
        node yet add the nodes. Extra keyword arguments set the edges'
        fields. Returns the new edges.

        Arguments:
            nodes     the nodes in order (nodes or names)
            directed  true points each edge to the next node

        Example: addPath(["a", "b", "c", "d"])"""
        ns = [_end(x) for x in nodes]
        return GSet((g.addEdge(a, b, bool(directed), **attrs) for a, b in zip(ns, ns[1:])), "path")

    @cmd
    def addCycle(nodes, directed=False, **attrs):
        """Add edges around a list of nodes, as addPath does, and one more from
        the last back to the first (networkx's add_cycle). Returns the new
        edges.

        Arguments:
            nodes     the nodes in order (nodes or names)
            directed  true points each edge to the next node

        Example: addCycle([0, 1, 2, 3])"""
        ns = [_end(x) for x in nodes]
        return GSet((g.addEdge(a, b, bool(directed), **attrs) for a, b in zip(ns, ns[1:] + ns[:1])), "cycle")

    @cmd
    def remove(seq):
        """Remove nodes and/or edges (a node takes its edges). Undo with add(...).
        As in the original, a removed node's name still refers to it, so
        add(name) or addNode(name) puts it back.

        Arguments:
            seq  a node, an edge, or a set or list of them"""
        g._keep_names = True
        try:
            return g.remove(seq)
        finally:
            g._keep_names = False

    @cmd
    def removeComplete(seq):
        """Remove nodes and/or edges permanently (they cannot be re-added).

        Arguments:
            seq  a node, an edge, or a set or list of them"""
        return g.remove(seq, keep=False)

    @cmd
    def add(seq):
        """Re-add removed nodes/edges.

        Arguments:
            seq  the removed node, edge, or set or list of them

        Example: add(g.deleted)"""
        return g.add(seq)

    @cmd
    def removeNode(node):
        """Remove one node and its edges (undo with add(g.deleted) or undo()).
        Its name still refers to it, so addNode(n) puts it back.

        Arguments:
            node  the node to remove"""
        g._keep_names = True
        try:
            return g.removeNode(node)
        finally:
            g._keep_names = False

    @cmd
    def removeEdge(e, b=None):
        """Remove one edge, a set of edges, or the edges joining two nodes.

        Arguments:
            e  the edge to remove, a set of edges (edgeBetween(a, b)), or with
               b a node (or name)
            b  the other node: removes every edge joining e and b

        Example: removeEdge("Alice", "Bob")"""
        if b is not None:
            a, b = g._resolve(e), g._resolve(b)
            e = [x for x in a._inc.values() if x.opposite(a) is b]
            if not e:
                raise GuessError(f"no edge joins {a._name} and {b._name}")
        if isinstance(e, Edge):
            return g.removeEdge(e)
        if not isinstance(e, (list, tuple, set, GSet)) or not all(isinstance(x, Edge) for x in e):
            raise GuessError("removeEdge takes an edge, a set of edges, or two nodes; remove() takes nodes")
        return remove(e)

    @cmd
    def addNodeField(name, type="VARCHAR", default=None):
        """Create a node field (or return the one already there).

        Arguments:
            name     the field's name (a valid identifier)
            type     VARCHAR (text), INTEGER, DOUBLE, BOOLEAN or LIST
            default  value for nodes that have not set it

        Example: addNodeField("score", DOUBLE, 0)"""
        return g.addNodeField(name, type, default)

    @cmd
    def labelCluster(nodes, value, field="cluster", relabel=True):
        """Put a value in a node field for each of the given nodes, making the
        field if needed: INTEGER for a whole number, DOUBLE for a decimal,
        VARCHAR for text; nodes not labeled hold None. The Cluster tool writes
        one of these per selection. Returns the nodes labeled.

        Arguments:
            nodes    a node, a set of nodes, or a list of nodes or node names
            value    the cluster label to store (a number or text)
            field    name of the node field to write
            relabel  false leaves nodes that already have a value alone

        Example: labelCluster(selected, 2)"""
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
        """Create an edge field (or return the one already there).

        Arguments:
            name     the field's name (a valid identifier)
            type     VARCHAR (text), INTEGER, DOUBLE, BOOLEAN or LIST
            default  value for edges that have not set it

        Example: addEdgeField("kind", VARCHAR, "")"""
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
        """Everything not in seq: nodes if seq has nodes, edges if it has edges.

        Arguments:
            seq  a node, an edge, or a set or list of them"""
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
        """All nodes not in seq.

        Arguments:
            seq  a node or a set or list of nodes"""
        ids = {id(x) for x in elements_of(seq)}
        return GSet((n for n in g._nodes_list() if id(n) not in ids), "node inverse")

    @cmd
    def einverse(seq):
        """All edges not in seq.

        Arguments:
            seq  an edge or a set or list of edges"""
        ids = {id(x) for x in elements_of(seq)}
        return GSet((e for e in g._edges_list() if id(e) not in ids), "edge inverse")

    @cmd
    def distance(source, target):
        """The straight-line distance between two nodes' positions on screen.

        Arguments:
            source  the first node
            target  the second node"""
        return math.hypot(source.x - target.x, source.y - target.y)

    @cmd
    def renameNode(node, name):
        """Give a node another name: the variable bob becomes robert, and a
        label that was the name follows it. Refused when another node or a
        command already has that name. Undo puts it back. In Edit mode, the
        name field in Properties runs it.

        Arguments:
            node  the node to rename, or its current name
            name  its new name

        Example: renameNode(bob, "robert")"""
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
        """Move one end of an edge to another node, keeping its direction and
        fields (it is a new edge; the old one is removed). Returns the new
        edge. In Edit mode, dragging an edge's end runs it.

        Arguments:
            edge  the edge to change
            end   the end to move: one of the edge's nodes (or its name)
            node  the node to move it to (or its name)

        Example: reconnectEdge(e, bob, jane)"""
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
        """Create a node with all field values copied from another. Extra
        keyword arguments set fields on the new node.

        Arguments:
            template  the node to copy
            name      the new node's name"""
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
        """Copy nodes, every field, with the edges among them, and return the
        copies. A copy of bob is bob_2 (or bob_3, ...); a label that was the
        name becomes the new name, one set by hand is kept. Edges to nodes
        outside items are not copied. Edit mode's Ctrl/Cmd+D runs it on the
        selection.

        Arguments:
            items  the nodes to copy (a node, or a set or list; edges in it
                   are ignored)
            dx     how far to the right of each original its copy goes
            dy     how far below each original its copy goes"""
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
        """Color edges the average of their endpoint colors.

        Arguments:
            edges  the edges to color (default: all edges)"""
        for e in elements_of(g.edges if edges is None else edges):
            if isinstance(e, Edge):
                e.color = colors.averageColor(e._n1.color, e._n2.color)

    @cmd
    def skitter(field):
        """Place nodes around a circle ordered by a field; nodes with more
        outgoing edges sit nearer the middle.

        Arguments:
            field  the node field to order by (a field or its name)"""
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
        """Like range() but for floats: a list from a up to (not including) b.

        Arguments:
            a    the first value
            b    the end (not included)
            inc  the step between values"""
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
        """Sort elements by a field, smallest first: sortBy(field) sorts all
        nodes (or edges, for an edge field); sortBy(seq, field) sorts seq.

        Arguments:
            descending  true sorts largest first

        Example: sortBy(degree, descending=true)"""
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
        """The nodes (or edges, for an edge field) with the largest values of
        a field, largest first. Elements without a value are left out.

        Arguments:
            field  the field to rank by (a field or its name)
            count  how many to return
            seq    the elements to choose from (default: all nodes, or all
                   edges for an edge field)

        Example: highest(degree, 5)"""
        return _extreme(field, count, seq, True)

    @cmd
    def lowest(field, count=10, seq=None):
        """The nodes (or edges, for an edge field) with the smallest values of
        a field, smallest first (see highest).

        Arguments:
            field  the field to rank by (a field or its name)
            count  how many to return
            seq    the elements to choose from (default: all nodes, or all
                   edges for an edge field)

        Example: lowest(degree, 5)"""
        return _extreme(field, count, seq, False)

    # ---- visual mapping ---------------------------------------------------------
    def _spread(field, groups, cols):
        """cols reordered so groups tied by many edges get colors far apart (CIE Lab): groups
        with the most ties choose first, each the color least like those of its tied groups,
        weighted by the ties (sum of weight / (distance + 1)); unused colors first."""
        import numpy as np
        if field.kind != NODE:
            raise GuessError("colorize(..., adjacent=true) needs a node field (groups of nodes tied by edges)")
        at = {n._id: k for k, grp in enumerate(groups) for n in grp}
        W = np.zeros((len(groups), len(groups)))
        for e in session.graph.edges:
            a, b = at.get(e._n1._id), at.get(e._n2._id)
            if a is not None and b is not None and a != b:
                W[a, b] += 1
                W[b, a] += 1
        uniq = list(dict.fromkeys(cols))
        rgb = [colors.to_rgba_int(u)[0] for u in uniq]
        lab = colors._rgb_to_lab(np.array([[(c >> sh & 255) / 255 for sh in (16, 8, 0)] for c in rgb]))
        near = 1 / (np.sqrt(((lab[:, None] - lab[None]) ** 2).sum(2)) + 1)
        got = np.full(len(groups), -1)
        free = np.ones(len(uniq), bool)
        for g in sorted(range(len(groups)), key=lambda g: -W[g].sum()):     # stable: ties keep size order
            done = got >= 0
            cost = near[:, got[done]] @ W[g, done] + np.where(free, 0, 1e9 if free.any() else 0)
            got[g] = int(np.argmin(cost))                    # ties: the palette's earlier color
            free[got[g]] = False
        return [uniq[c] for c in got]

    @cmd
    def colorize(field, *cs, palette=None, transform=None, order=None, adjacent=False):
        """Pick colors to suit a field: each value its own clearly different
        color for text, true/false and group ids (louvain_class and the like;
        the largest group first, see distinctColors), a gradient for numbers
        (plasma_mid, the middle half of plasma, which shows on light and dark
        backgrounds; diverging around 0 when the values cross it, and a sqrt or
        log transform when they are skewed). colorize(field, start, end) or
        colorize(field, start, middle, end) makes a gradient over the sorted
        values. colorize(field, {"dept1": red, "dept2": blue}) colors the
        listed values (as field >> color({...}) does); the rest keep their
        color. Classes take colors in the field's order (dept.order =
        ["dept3", "dept1"], "value", "text", "rank"; the largest group first
        when it has none).

        Arguments:
            field      the node or edge field to color by
            palette    a palette name (see palettes): a categorical one
                       ("Set2", "tableau10") gives the largest group its first
                       color; a sequential or diverging one ("Blues",
                       "viridis", "RdBu") runs over the sorted values;
                       "distinct" treats any field, numbers included, as
                       classes, each value its own color.
                       colorize(field, "Set2") is the same
            transform  for numbers: "linear", "log", "sqrt" or "rank"
                       (default: chosen from the values)
            order      the class order for this call, as for the field's
                       order: a list of values, "value", "text" or "rank"
                       (sorted, the palette's colors from its first; with
                       "pajek", whole-number classes otherwise get the color
                       of their number)
            adjacent   true: for classes of a node field, groups tied by
                       more edges get more different colors (the same
                       palette, handed out by ties between groups instead
                       of by size), so neighbouring communities stand apart

        With "pajek", whole-number classes get Pajek's color for their number,
        as Pajek draws a partition (class 0 cyan, 1 yellow, 2 lime green, ...),
        whichever classes there are; order="rank" gives the smallest class
        the first color instead.

        Example: colorize(dept, "pajek", order="value")"""
        field = _field(field)
        if order is not None:
            from .model import check_order
            check_order(field, order)
        if isinstance(palette, dict) and not cs:
            cs, palette = (palette,), None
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
            cs = ("plasma_mid",)     # ordered classes (bins): in their order, as for numbers
        if len(cs) == 1:
            from . import scales
            sc = scales.get(cs[0])
            vals = {field.get(e) for e in field.elements()} - {None}
            spec = order if order is not None else getattr(field, "order", None)
            listed = isinstance(spec, (list, tuple)) or spec == "rank"      # in the given or sorted order, from the first color
            if sc.name == "pajek" and not listed and vals and all(
                    isinstance(v, (int, float)) and not isinstance(v, bool) and v == int(v) for v in vals):
                # Pajek colors a partition by class number, whichever classes there are:
                # class 0 cyan, 1 yellow, 2 lime green ... (its table of 40, repeating)
                for grp in group_by(field.elements(), field):
                    v = field.get(grp[0])
                    if v is not None:
                        grp.color = sc.colors()[int(v) % len(sc.stops)]
                return
            if sc.categorical:
                groups = ordered_groups(field, order)
                if len(groups) > len(sc.stops):
                    print(f"note: {len(groups)} values but {sc.name} has {len(sc.stops)} colors; "
                          f"they repeat ({field.name} >> color(palette=\"distinct\") gives each its own)")
            else:
                groups = sorted(group_by(field.elements(), field), key=lambda grp: order_key(field)(field.get(grp[0])))   # dept2 before dept10; bins in order
            cols = sc.colors(len(groups))
            if adjacent and sc.categorical:
                cols = _spread(field, groups, cols)
            for grp, c in zip(groups, cols):
                grp.color = c
            return
        if not cs:
            kind, t = ("categorical", None) if distinct else _infer(field, transform)
            if kind != "categorical":
                # numbers: a gradient over the values (diverging around 0 when they cross it)
                # plasma_mid: plasma's middle half, visible on light and dark backgrounds
                pal = "RdBu_r" if kind == "diverging" else "plasma_mid"
                colorBy(field, palette=pal, transform=t, midpoint=0 if kind == "diverging" else None)
                print(f"colorize({field.name}): numbers, so a {pal} gradient ({t}); legendFor({field.name}) "
                      f"explains it; {field.name} >> color(transform=..., palette=...) changes it")
                return
            groups = ordered_groups(field, order)
            if len(groups) > colors._DISTINCT_MAX:
                print(f"note: {len(groups)} values but only {colors._DISTINCT_MAX} distinct colors; "
                      f"they repeat from value {colors._DISTINCT_MAX + 1} on (the largest groups come first)")
            cols = colors.distinctColors(len(groups))
            for grp, c in zip(groups, _spread(field, groups, cols) if adjacent else cols):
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
        """Give each distinct value of a field a random size (or edge width,
        for an edge field).

        Arguments:
            field     the node or edge field whose values to size by
            smallest  the smallest size a value can get
            largest   the largest size a value can get"""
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
        """Size nodes (or edge widths, for an edge field) by a field, choosing
        what suits it:
          the scale      numbers in proportion to their value, with a sqrt or
                         log transform when they are skewed (degree, pagerank);
                         text, true/false and group ids evenly by rank
          the sizes      from the layout: nodes between about a fifth and two
                         thirds of the typical spacing between them, edges
                         from 0.5 to a few units wide
        Override any of it with the arguments.

        Arguments:
            field      the node or edge field to size by
            smallest   the smallest size (default: from the layout)
            largest    the largest size (default: from the layout)
            transform  "linear", "log", "sqrt" or "rank" (evenly spaced distinct values)
                       (default: chosen from the values)
            which      "width" or "height" sizes only that side of the nodes
                       (as degree >> width); default: both

        Example: resize(degree, 5, 40)
        Example: resize(pagerank, transform="log")"""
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
        """Scale labels (of nodes, or of edges for an edge field) in proportion
        to a numeric field, setting the labelsize field (1 is the normal size).

        Arguments:
            field      the number field to scale by
            smallest   label scale for the lowest value
            largest    label scale for the highest value
            transform  "linear", "log", "sqrt" or "rank" (evenly spaced distinct values)

        Example: labelSizeBy(degree, 0.8, 2)"""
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
        """Set a zoom limit for each node (or edge, for an edge field) from a
        numeric field: the lowest value gets start, the highest end, the rest
        in between. Zoom is relative to the whole graph in view (1).
        degree >> labelzoom(4, 0) is the same as zoomLimitBy(degree, 4, 0).

        Arguments:
            field      the number field to set limits by
            start      zoom for the lowest value (with labelzoom 4: its label
                       shows from 4x zoom in)
            end        zoom for the highest value (0: always shown)
            limit      which limit to set: "labelzoom", "minzoom" or "maxzoom"
            transform  "linear", "log", "sqrt" or "rank" (evenly spaced distinct values)

        Example: zoomLimitBy(degree, 4, 0)"""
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
        """Put each node's label inside it (labelpos = "inside") and resize the
        node to fit the label, as in a flowchart or a Graphviz drawing. Labels
        with line breaks (`\\n`) make taller nodes.

        Arguments:
            seq      the nodes to fit (default: all nodes)
            padding  the space around the text

        Example: fitNodesToLabels(dept == 'dept3')"""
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
        """Color elements around a color wheel by a cyclic value such as an
        oscillator's phase or an angle, so values a whole period apart get the
        same color and nearby values similar ones (unlike colorBy, whose ends
        differ).

        Arguments:
            field       the number field holding the cyclic value
            period      the length of one cycle (default: 2*pi; 360 for
                        degrees, 24 for hours)
            saturation  color saturation, 0 to 1
            lightness   color lightness, 0 to 1

        Example: colorByPhase(phase)"""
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
        """Color elements along a gradient in proportion to a numeric field's
        value. Compare colorize, which spaces distinct values evenly.

        Arguments:
            field      the number field to color by
            start      color for the lowest value, or a palette name (then
                       leave end out): colorBy(field, "viridis")
            end        color for the highest value
            middle     a color for the middle of the gradient
            palette    a palette name instead of start and end (see
                       palettes), e.g. "viridis", or "RdBu" with midpoint=0
                       for diverging data
            transform  "linear", "log", "sqrt" or "rank" (evenly spaced distinct values)
            midpoint   a value that gets the middle color (white unless
                       given), with the ends equally far from it, so equal
                       changes up and down look equally strong (linear
                       transform only)

        Example: colorBy(lfc, blue, red, midpoint=0)"""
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
        """Stop sending changes to the graph view while you work on a large
        graph: layouts stop animating (they run faster and send nothing until
        they finish), and coloring, sizing and filtering update nothing on
        screen. The console works as usual. View → Pause display toggles it.

        Arguments:
            on  true pauses; false (or the Resume button over the view) sends
                everything that changed in one go and fits the view if a
                layout asked to"""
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
        """Open the help browser (searchable commands and examples; also F1 or
        Cmd/Ctrl+K for the command palette). Outside the app (a Python
        kernel), the documentation is printed.

        Arguments:
            obj      a command or its name (its documentation is shown) or a
                     field (its type and default are printed); default: open
                     the help browser
            console  true also prints a command's documentation in the
                     console

        Example: help(colorize)"""
        import sys
        if isinstance(obj, str):                            # help("colorize") as help(colorize)
            if obj not in session.ns:
                raise GuessError(f"no command or field named {obj!r}")
            obj = session.ns[obj]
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
        """Show the Python code of a GUESS command, or the code that computes a
        computed field, with the file and line it comes from, in a window with
        a Copy button (to start your own version). A short wrapper is followed
        into the helpers it calls. Many measures hand the work to igraph or
        networkx when they can: the code shows where, and a note says which
        library ran.

        Arguments:
            obj   a command, a computed field (pagerank, betweenness), or
                  either's name
            show  false prints the code in the console instead of a window

        Example: showSource(pagerank)"""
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
            if len(lines) - len((getattr(f, "__doc__", None) or "").split("\n")) <= 6:   # a wrapper such as lambda g: _hits(g)[0] (docstring not counted): show what it calls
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
        """Stop any console run that takes longer than a time limit, as if you
        had pressed Stop. Layouts stop where they are and keep their
        positions. Calls into compiled code (igraph, numpy, Graphviz) only
        notice the stop when they return. For one command, use
        `with timeLimit(10):` instead. This session only.

        Arguments:
            seconds  the limit in seconds; 0 removes it

        Example: setTimeLimit(30)"""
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
        """Used with `with`, run a block for at most a given time, then carry
        on after it: a layout keeps the positions it reached, a simulation or
        an ERGM fit stops where it is. Works in scripts too. Long-running
        commands notice the limit when they report progress, so a single call
        into compiled code (igraph, numpy, Graphviz) runs to its end first.
        setTimeLimit(s) limits every console run instead.

        Arguments:
            seconds  the most time the block may take, in seconds (more than 0)

        Example: with timeLimit(10): forceLayout()"""
        if float(seconds) <= 0:
            raise GuessError("timeLimit: seconds should be more than 0")
        return _TimeLimit(seconds)

    @cmd
    def overviewMap(on=True):
        """Show a small map of the whole graph in the bottom-right corner, with
        a box around the part in view: click or drag in it to move there,
        scroll over it to zoom. The browser remembers the choice (also View →
        Overview map).

        Arguments:
            on  true shows the map, false hides it"""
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
