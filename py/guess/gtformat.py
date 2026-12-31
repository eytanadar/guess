"""graph-tool's binary .gt format (read only), written from the published description
("The gt file format" in graph-tool's documentation), not from graph-tool's code.

Layout: magic, version (1-3), byte order, comment; directed flag, N, each vertex's out-neighbours
(indices 1, 2, 4 or 8 bytes wide, the smallest that holds N); then property maps (graph, vertex
or edge; name; value type; one value per graph, vertex or edge in that order)."""
import re

import numpy as np

from .formats import _fit_box, _ident
from .model import BOOL, DOUBLE, INT, STRING, GuessError, file_column

MAGIC = b"\xe2\x9b\xbe gt"
_SCALAR = {0: ("u1", BOOL), 1: ("i2", INT), 2: ("i4", INT), 3: ("i8", INT), 4: ("f8", DOUBLE)}
_VECTOR = {7: "u1", 8: "i2", 9: "i4", 10: "i8", 11: "f8"}


class _Reader:
    def __init__(self, data, order="<"):
        self.b, self.i, self.o = data, 0, order

    def take(self, n):
        if self.i + n > len(self.b):
            raise GuessError("this .gt file ends early (damaged or cut off)")
        s = self.b[self.i:self.i + n]
        self.i += n
        return s

    def array(self, dtype, n):
        dt = np.dtype(self.o + dtype)
        return np.frombuffer(self.take(dt.itemsize * n), dt)

    def u8(self):
        return self.take(1)[0]

    def u64(self):
        return int(self.array("u8", 1)[0])

    def string(self):
        return self.take(self.u64()).decode("utf-8-sig", "replace")


def read_gt(graph, data):
    """Fill `graph` from the bytes of a .gt file; returns (nodes, edges)."""
    if data[:6] != MAGIC:
        raise GuessError("not a graph-tool .gt file (it doesn't start with '⛾ gt')")
    if data[6] not in (1, 2, 3):
        raise GuessError(f".gt format version {data[6]} is newer than this reader (1-3)")
    if data[7] not in (0, 1):
        raise GuessError("this .gt file's byte order flag is damaged")
    r = _Reader(data, "<" if data[7] == 0 else ">")
    r.i = 8
    r.string()                                        # the comment
    directed = r.u8() == 1
    n = r.u64()
    width = "u1" if n <= 0xFF else "u2" if n <= 0xFFFF else "u4" if n <= 0xFFFFFFFF else "u8"
    src, dst = [], []
    for v in range(n):
        k = r.u64()
        if k:
            dst.append(r.array(width, k))
            src.append(np.full(k, v, np.int64))
    src = np.concatenate(src) if src else np.zeros(0, np.int64)
    dst = np.concatenate(dst).astype(np.int64) if dst else np.zeros(0, np.int64)
    if len(dst) and dst.max() >= n:
        raise GuessError("this .gt file has an edge to a vertex it doesn't have (damaged)")
    m = len(src)

    maps, skipped = [], []
    for _ in range(r.u64()):
        key, name, vt = r.u8(), r.string(), r.u8()
        count = 1 if key == 0 else n if key == 1 else m
        if key not in (0, 1, 2):
            raise GuessError(f"this .gt file has a property map of unknown kind {key} (damaged)")
        if vt in _SCALAR:
            vals = r.array(_SCALAR[vt][0], count)
            ftype = _SCALAR[vt][1]
            vals = [bool(x) for x in vals] if ftype == BOOL else vals.tolist()
        elif vt == 6:
            vals, ftype = [r.string() for _ in range(count)], STRING
        elif vt in _VECTOR:
            vals = [r.array(_VECTOR[vt], r.u64()).tolist() for _ in range(count)]
            ftype = "vector"
        elif vt == 13:
            vals = [", ".join(r.string() for _ in range(r.u64())) for _ in range(count)]
            ftype = STRING
        elif vt in (5, 12, 14):
            # long double (16 bytes, platform-dependent before version 3) and pickled Python
            # objects (unpickling runs code): skipped. shortcut: no long double maps, until a file needs them
            for _ in range(count):
                r.take(16 if vt == 5 else (16 * r.u64() if vt == 12 else r.u64()))
            skipped.append(name)
            continue
        else:
            raise GuessError(f"this .gt file has a value type {vt} this reader doesn't know")
        if key != 0 and not name.startswith("_Graph__"):       # graph-tool's own settings (filters, ...)
            maps.append((key, name, ftype, vals))

    # names: a vertex "name" map when every vertex has a different one; else n0, n1, ...
    vnames = next((v for k, nm, t, v in maps if k == 1 and nm == "name" and t == STRING), None)
    use = vnames is not None and all(vnames) and len(set(vnames)) == n
    names = vnames if use else [f"n{i}" for i in range(n)]
    nodes = [graph.addNode(nm) for nm in names]
    if use:
        for node, nm in zip(nodes, names):
            node.label = nm
    edges = [graph.addEdge(nodes[a], nodes[b], directed) for a, b in zip(src.tolist(), dst.tolist())]

    has_xy = False
    for key, name, ftype, vals in maps:
        elems = nodes if key == 1 else edges
        if key == 1 and name == "name" and use:
            continue
        if key == 1 and name == "_pos" and ftype == "vector" and all(len(p) == 2 for p in vals):
            for node, (x, y) in zip(nodes, _fit_box(dict(enumerate(map(tuple, vals)))).values()):
                node.x, node.y = x, y
            has_xy = True
            continue
        if ftype == "vector":
            vals, ftype = [", ".join(f"{x:g}" if isinstance(x, float) else str(x) for x in v) for v in vals], STRING
        schema = graph.node_schema if key == 1 else graph.edge_schema
        field = file_column(schema, _ident(re.sub(r"\W", "_", name)))
        if field in ("width", "height"):
            field += "_"                              # pokemon's height is data, not a node size
        f = schema.get(field)
        if f is None:
            f = (graph.addNodeField if key == 1 else graph.addEdgeField)(field, ftype, None)
        elif f.readonly:
            continue
        for el, v in zip(elems, vals):
            try:
                f.set(el, v)
            except (GuessError, TypeError, ValueError):
                pass
    if skipped:
        print(f"note: skipped {', '.join(skipped)} (Python objects and long doubles aren't read)")
    if not has_xy:
        from .model import scatter_position
        for node in nodes:
            node.x, node.y = scatter_position(node._name)
    return n, m
