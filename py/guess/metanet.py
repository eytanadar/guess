"""Meta-networks as in CMU CASOS's ORA (Carley et al., ORA User's Guide): one
graph whose nodes belong to classes (agent, organization, knowledge,
resource, task, event, location, belief, or any other values), so that each
pair of classes is its own network (who knows what, who does which task,
which task needs what).

    metaNetwork(field)             declare the node field holding each node's class; overview of the blocks
    metaMatrix(rows, cols)         the matrix of ties between two classes (numpy), with its row and column nodes
    composeNetworks(a, b, c)               derived a-c ties through b: block a x b times block b x c
    addTwoMode(file, a, b)         add a CSV of ties between two classes to the current graph
    metaStyle(), metaLayout()      a color and shape per class with a legend; the classes in bands

The type of a tie is implied by its endpoints' classes; an edge field
`relation` (optional) tells apart several networks between the same classes.
makeSample("org") is a small made-up organization to try them on.

For measures built on top (Python): class_field(session), block(session, a, b)
and blocks(session) return the class field, one block, and ORA's standard
agent/task/knowledge/resource blocks.
"""
import numpy as np

from .builders import fresh_ident, read_pairs
from .model import DOUBLE, STRING, GuessError, scatter_position
from .twomode import weight_of

ORA_CLASSES = ("agent", "organization", "knowledge", "resource", "task", "event", "location", "belief")
DEFAULT_FIELD = "nodeclass"
DERIVED = "derived:"
# ORA's classes: a fixed color (Tableau 10) and shape (circle, square, diamond, triangle, hexagon,
# rounded square, octagon, pentagon) so they look the same in every graph
LOOK = {"agent": ("#4e79a7", 2), "organization": ("#f28e2b", 1), "knowledge": ("#59a14f", 12),
        "resource": ("#e15759", 11), "task": ("#76b7b2", 13), "event": ("#edc948", 3),
        "location": ("#b07aa1", 14), "belief": ("#ff9da7", 105)}


# ---- helpers (also for org-design measures) -------------------------------------

def class_field(session, cmd="this"):
    """The node field holding each node's class (declared by metaNetwork, default nodeclass)."""
    name = getattr(session.view, "meta", None) or DEFAULT_FIELD
    f = session.graph.node_schema.get(name)
    if f is None:
        raise GuessError(f"{cmd} needs a meta-network: a node field ({name!r}) giving each node's class "
                         "(agent, task, knowledge, ...); metaNetwork(field) names it, addTwoMode(...) makes it")
    return f


def class_order(values):
    """ORA's classes in ORA's order, then the others."""
    vals = {v for v in values if v is not None}
    return [c for c in ORA_CLASSES if c in vals] + sorted((v for v in vals if v not in ORA_CLASSES), key=str)


def members(session, cls, cmd="this"):
    """The nodes of class cls, in graph order."""
    f = class_field(session, cmd)
    out = [n for n in session.graph._nodes_list() if f.get(n) == cls]
    if not out:
        raise GuessError(f"no nodes of class {cls!r} (classes: {', '.join(map(repr, class_order(f.distinct)))})")
    return out


def _relation_test(gr, relation):
    """edge -> counts? relation=None: every tie but the derived ones (composeNetworks')."""
    f = gr.edge_schema.get("relation")
    if relation is None:
        return lambda e: f is None or not str(f.get(e) or "").startswith(DERIVED)
    if f is None:
        raise GuessError("relation= needs an edge field `relation`")
    return lambda e: f.get(e) == relation


def block(session, a, b, relation=None, weight=None):
    """(matrix, row nodes, column nodes): the ties from class a (rows) to class b
    (columns). Undirected ties count both ways, directed ones from source row to
    target column; repeated ties add up (weight= an edge field to add instead of 1)."""
    gr = session.graph
    R, C = members(session, a, "metaMatrix"), members(session, b, "metaMatrix")
    ri, ci = {n: i for i, n in enumerate(R)}, {n: j for j, n in enumerate(C)}
    w, keep = weight_of(gr, weight), _relation_test(gr, relation)
    M = np.zeros((len(R), len(C)))
    for e in gr._edges_list():
        if not keep(e):
            continue
        s, t = e._n1, e._n2
        if s in ri and t in ci:
            M[ri[s], ci[t]] += w(e)
        if not e._directed and t in ri and s in ci and s is not t:
            M[ri[t], ci[s]] += w(e)
    return M, R, C


def blocks(session, agent="agent", task="task", knowledge="knowledge", resource="resource",
           relation=None, weight=None):
    """({"AA", "AT", "AK", "AR", "TT", "TK", "TR": matrix}, {"A", "T", "K", "R": nodes}):
    ORA's standard blocks, the class names configurable. A class with no nodes
    gives empty blocks (0 rows or columns). relation: the ties' relation value
    for every block, or by block, e.g. {"AA": "advice"}: only advice ties
    between agents, every tie in the other blocks."""
    names = {"A": agent, "T": task, "K": knowledge, "R": resource}
    if isinstance(relation, dict):
        bad = sorted(set(relation) - {"AA", "AT", "AK", "AR", "TT", "TK", "TR"})
        if bad:
            raise GuessError(f"relation={{...}} is by block: AA, AT, AK, AR, TT, TK, TR (A agent, T task, "
                             f"K knowledge, R resource), not {', '.join(bad)}")
    f = class_field(session)
    nodes = {k: [n for n in session.graph._nodes_list() if f.get(n) == c] for k, c in names.items()}
    out = {}
    for key in ("AA", "AT", "AK", "AR", "TT", "TK", "TR"):
        r, c = key
        if nodes[r] and nodes[c]:
            rel = relation.get(key) if isinstance(relation, dict) else relation
            out[key] = block(session, names[r], names[c], rel, weight)[0]
        else:
            out[key] = np.zeros((len(nodes[r]), len(nodes[c])))
    return out, nodes


def sample_org(nx):
    """makeSample("org"): a made-up organization, built by fixed rules: 12 agents,
    6 tasks, 8 kinds of knowledge, 5 resources."""
    A = ["Ann", "Ben", "Cal", "Dee", "Eli", "Fay", "Gus", "Hal", "Ivy", "Jon", "Kim", "Lou"]
    T = ["plan", "design", "build", "test", "deploy", "support"]
    K = ["python", "statistics", "networks", "ux", "security", "databases", "writing", "finance"]
    R = ["laptop", "server", "budget", "lab", "license"]
    G = nx.Graph()
    for cls, ns in (("agent", A), ("task", T), ("knowledge", K), ("resource", R)):
        G.add_nodes_from(ns, nodeclass=cls)
    for i, a in enumerate(A):
        G.add_edge(a, A[(i + 1) % 12])                  # a ring of colleagues
        if i % 2 == 0:
            G.add_edge(a, A[(i + 4) % 12])              # and some chords
        G.add_edge(a, T[i % 6])                         # everyone has a task
        if i % 3 == 0:
            G.add_edge(a, T[(i // 3 + 2) % 6])          # a few have two
        G.add_edge(a, K[i % 8])
        G.add_edge(a, K[(i + 3) % 8])
        if i % 2 == 0:
            G.add_edge(a, R[i % 5])
    for j, t in enumerate(T):
        G.add_edge(t, K[j])
        G.add_edge(t, K[(j + 2) % 8])
        G.add_edge(t, R[j % 5])
        if j < 5:
            G.add_edge(t, T[j + 1])                     # each task feeds the next
    return G


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    @cmd
    def metaNetwork(field="nodeclass"):
        """Treats the graph as an ORA meta-network: a node field says each node's
        class (any values; ORA's are agent, organization, knowledge, resource,
        task, event, location and belief). A tie's type follows from its ends'
        classes; an edge field `relation` tells apart several networks between the
        same classes. Prints and returns the classes with their node counts and
        each pair of classes (and relation) with its ties and density; the field
        is remembered (and saved with the session) for metaMatrix,
        composeNetworks, addTwoMode, metaStyle and metaLayout.

        Arguments:
            field  node field holding each node's class"""
        name = str(getattr(field, "name", field))
        f = session.graph.node_schema.get(name)
        if f is None:
            raise GuessError(f"no node field {name!r}: make one giving each node's class, e.g. "
                             f"addNodeField({name!r}, VARCHAR, 'agent'), or use addTwoMode(...)")
        want = None if name == DEFAULT_FIELD else name
        if session.view.meta != want:
            session.view.meta = want
            session.view.changed()
        gr = session.graph
        nodes = gr._nodes_list()
        classes = class_order(f.distinct)
        count = {c: sum(1 for n in nodes if f.get(n) == c) for c in classes}
        rank = {c: i for i, c in enumerate(classes)}
        rel = gr.edge_schema.get("relation")
        found = {}            # (class a, class b, relation) -> [edges, linked pairs, directed?]
        for e in gr._edges_list():
            ca, cb = f.get(e._n1), f.get(e._n2)
            if ca is None or cb is None:
                continue
            s, t = e._n1, e._n2
            if rank[ca] > rank[cb]:
                ca, cb, s, t = cb, ca, t, s
            r = rel.get(e) if rel is not None else None
            rec = found.setdefault((ca, cb, r), [[], set(), False])
            rec[0].append(e)
            directed = e._directed and ca == cb
            rec[1].add((s._id, t._id) if directed else frozenset((s._id, t._id)))
            rec[2] = rec[2] or directed
        out = {"field": name, "classes": count, "blocks": []}
        rows = []
        for (ca, cb, r), (es, pairs, directed) in sorted(found.items(), key=lambda kv: (rank[kv[0][0]], rank[kv[0][1]], str(kv[0][2]))):
            na, nb = count[ca], count[cb]
            possible = na * (na - 1) / (1 if directed else 2) if ca == cb else na * nb
            d = round(len(pairs) / possible, 4) if possible else 0.0
            out["blocks"].append({"rows": ca, "cols": cb, "relation": r, "ties": len(es), "density": d})
            rows.append([ca, cb] + ([r] if rel is not None else []) + [(str(len(es)), es), d])
        session.say_table(["class", "nodes"], [[c, (str(k), [n for n in nodes if f.get(n) == c])] for c, k in count.items()],
                          f"meta-network by {name}")
        if rows:
            session.say_table(["rows", "cols"] + (["relation"] if rel is not None else []) + ["ties", "density"], rows)
        return out

    @cmd
    def metaMatrix(rows, cols, relation=None, weight=None):
        """Returns (matrix, row nodes, column nodes): the ties between two classes of
        a meta-network (see metaNetwork) as a numpy matrix, a row per node of the
        first class and a column per node of the second, in graph order.
        Undirected ties count both ways, directed ones from the row's node to the
        column's.

        Arguments:
            rows      the class whose nodes are the rows, e.g. "agent"
            cols      the class whose nodes are the columns, e.g. "task"
            relation  count only ties with this `relation` (default: every tie
                      except the ones composeNetworks() derived)
            weight    edge field whose values add up in each cell (default: each
                      tie counts 1, so repeated ties add up)

        Example: M, agents, tasks = metaMatrix("agent", "task"); M.sum(axis=1) is each agent's number of tasks"""
        return block(session, rows, cols, relation, weight)

    @cmd
    def composeNetworks(a, b, c, relation=None, weight="count", tab=False, name=None):
        """Derives a-c ties through b, as ORA's matrix algebra does: block agent x
        task times block task x knowledge gives the knowledge each agent's tasks
        need. Each nonzero product becomes an edge with relation
        "derived:agent-task-knowledge" and a weight. Running it again replaces
        that set; undo() removes it. a == c (agent, task, agent: agents sharing
        tasks) gives ties between different nodes only.

        Arguments:
            a         the class the derived ties start from, e.g. "agent"
            b         the class they go through, e.g. "task"
            c         the class they end at, e.g. "knowledge"
            relation  use only ties with this relation (see metaMatrix)
            weight    "count": the product (how many b nodes link them);
                      "binary": every weight 1
            tab       true puts just the a and c nodes and the derived ties in a
                      new graph instead (use() goes back)
            name      name of that new graph (default: "a-c via b")

        Example: composeNetworks("agent", "task", "knowledge")"""
        if weight not in ("count", "binary"):
            raise GuessError('weight should be "count" or "binary"')
        AB, A, _ = block(session, a, b, relation)
        BC, _, C = block(session, b, c, relation)
        P = AB @ BC
        if weight == "binary":
            P = (P > 0).astype(float)
        label = f"{DERIVED}{a}-{b}-{c}"
        same = a == c
        sym = same and np.allclose(P, P.T)
        ties = [(A[i], C[j], float(P[i, j])) for i, j in zip(*np.nonzero(P))
                if not same or (i < j if sym else i != j)]
        gr = session.graph
        if tab:
            names = [(x._name, y._name, v) for x, y, v in ties]
            session.ns["subgraph"](list(dict.fromkeys(A + C)), name=name or f"{a}-{c} via {b}")
            gr = session.graph
            for e in list(gr._edges_list()):
                gr.removeEdge(e)
            ties = [(gr.getNodeByName(x), gr.getNodeByName(y), v) for x, y, v in names]
        if "relation" not in gr.edge_schema:
            gr.addEdgeField("relation", STRING, None)
        if "weight" not in gr.edge_schema:
            gr.addEdgeField("weight", DOUBLE, 1.0)
        old = [e for e in gr._edges_list() if gr.edge_schema["relation"].get(e) == label]
        for e in old:
            gr.removeEdge(e)
        add = gr.addDirectedEdge if same and not sym else gr.addUndirectedEdge
        out = [add(x, y, relation=label, weight=v) for x, y, v in ties]
        session.scene()
        print(f"{len(out)} derived {a}-{c} ties through {b} (relation {label!r})"
              + (f", replacing {len(old)}" if old else ""))
        return out

    @cmd
    def addTwoMode(filename, a, b, classes=("agent", "task"), weight=None, relation=None):
        """Adds a table of ties, one row per pair, to the current graph as one block
        of a meta-network. A value matches an existing node of its class by label
        or name; others become new nodes with their class set. Unlike
        makeFromTwoMode, which replaces the graph, this adds to it.

        Arguments:
            filename  the table (CSV) of ties
            a         column whose values are nodes of the first class
            b         column whose values are nodes of the second class
            classes   the two classes, (class of a, class of b)
            weight    a numeric column to use as the edge weight (repeated rows
                      add up) (default: none)
            relation  value for the edges' `relation` field (default: none)

        Example: addTwoMode("assignments.csv", "person", "task")"""
        if len(classes) != 2:
            raise GuessError('classes should name two classes, e.g. classes=("agent", "task")')
        a, b, pairs = read_pairs(filename, a, b, weight)
        gr = session.graph
        name = getattr(session.view, "meta", None) or DEFAULT_FIELD
        f = gr.node_schema.get(name) or gr.addNodeField(name, STRING, None)
        if "weight" not in gr.edge_schema:
            gr.addEdgeField("weight", DOUBLE, 1.0)
        if relation is not None and "relation" not in gr.edge_schema:
            gr.addEdgeField("relation", STRING, None)
        known = {}
        for n in gr._nodes_list():
            for key in (n._name, n.label):
                if key is not None:
                    known.setdefault((f.get(n), str(key)), n)
        made = 0

        def node(cls, col, value):
            nonlocal made
            if (cls, value) not in known:
                nm = fresh_ident(gr, col, value)
                x, y = scatter_position(nm)
                known[(cls, value)] = gr.addNode(nm, label=value, x=x, y=y, **{name: cls})
                made += 1
            return known[(cls, value)]

        edges = {}
        for va, vb, w in pairs:
            key = (node(classes[0], a, va), node(classes[1], b, vb))
            edges[key] = edges.get(key, 0.0) + w
        extra = {"relation": relation} if relation is not None else {}
        for (x, y), w in edges.items():
            gr.addUndirectedEdge(x, y, weight=w, **extra)
        session.scene()
        print(f"{len(edges)} {classes[0]}-{classes[1]} ties, {made} new nodes; metaNetwork() for the overview")

    @cmd
    def metaStyle():
        """metaStyle() colors and shapes the nodes by class (see metaNetwork):
        ORA's classes always get the same look (agent blue circles, task
        teal hexagons, knowledge green diamonds, resource red triangles, ...),
        other values the next distinct colors and polygons, with a legend."""
        f = class_field(session, "metaStyle")
        classes = class_order(f.distinct)
        extra = [c for c in classes if c not in LOOK]
        from .colors import distinctColors
        spare = distinctColors(len(LOOK) + len(extra))[len(LOOK):]   # shortcut: may resemble a fixed color
        look = {**LOOK, **{c: (spare[i], 106 + i % 10) for i, c in enumerate(extra)}}
        for n in session.graph._nodes_list():
            v = f.get(n)
            if v in look:
                n.color, n.style = look[v]
        return session.ns["legendFor"](f)

    @cmd
    def metaLayout():
        """metaLayout() places each class of a meta-network (see metaNetwork)
        in its own band, ordered to reduce crossings (multipartiteLayout by
        the class field, as rows)."""
        return session.ns["multipartiteLayout"](class_field(session, "metaLayout"), vertical=True)
