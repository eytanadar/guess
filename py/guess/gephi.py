"""Gephi project files (.gephi).

A .gephi file is a zip. The graph is in Workspace_N_graphstore_bytes, written by
Gephi's graphstore library in its own binary format: a stream of values, each
starting with a one-byte type tag. This reader is written from that format's
description (graphstore's Serialization class, Apache 2.0); it decodes every
tag, keeps the nodes, edges, columns and visual properties, and skips the rest
(views, time indexes, the other workspace files).
"""
import io
import math
import re
import struct
import zipfile

from . import ranges
from .gexf import _field_name
from .model import BOOL, DOUBLE, INT, STRING, GuessError, scatter_position

_CONST = {0: None, 2: True, 3: False, 4: -1, 17: -1, 30: -(2 ** 63), 31: -1, 36: -1, 41: -1.0, 47: -1.0,
          57: -(2 ** 31), 101: "", **{t: t - 5 for t in range(5, 14)}, **{t: t - 18 for t in range(18, 27)},
          32: 0, 33: 1, 37: 0, 38: 1, 42: 0.0, 43: 1.0, 48: 0.0, 49: 1.0}
_SCALAR = {14: "B", 29: "B", 34: "B", 44: "B", 50: "B", 35: "h", 45: "h", 51: "h", 39: "b", 40: "H",
           46: "f", 52: "d", 127: "q"}
_ARRAY = {53: "d", 56: "f", 58: "h", 59: "?", 62: "h", 63: "i", 66: "h", 67: "i", 68: "q", 70: "H"}
# Gephi's own records that are just a fixed number of values in a row (tag: count)
_RECORD = {200: 4, 201: 8, 202: 4, 207: 2, 208: 3, 209: 13, 210: 2, 211: 4, 213: 2, 214: 7, 215: 2, 216: 6,
           219: 6, 221: 1, 222: 2, 223: 1, 224: 1, 225: 2, 226: 2, 227: 1, 228: 2, 232: 2}
NODE, EDGE, GRAPH_STORE = 200, 201, 206


class _Stream:
    def __init__(self, data):
        self.b, self.i = data, 0
        self.version: float = 0.5

    def take(self, fmt, n=1):
        size = struct.calcsize(">" + fmt) * n
        if self.i + size > len(self.b):
            raise GuessError("the Gephi file ends early: it may be damaged")
        v = struct.unpack_from(f">{n}{fmt}", self.b, self.i)
        self.i += size
        return v

    def pack(self):                      # unsigned varint, 7 bits a byte, low bits first
        out = shift = 0
        while True:
            (b,) = self.take("B")
            out |= (b & 0x7F) << shift
            if not b & 0x80:
                return out
            shift += 7

    def string(self):
        return "".join(chr(self.pack()) for _ in range(self.pack()))

    def read(self):
        (tag,) = self.take("B")
        if tag in _CONST:
            return _CONST[tag]
        if tag in _SCALAR:
            return self.take(_SCALAR[tag])[0]
        if tag in _ARRAY:
            v = list(self.take(_ARRAY[tag], self.pack()))
            return "".join(map(chr, v)) if tag == 70 else v
        if tag in (15, 27):
            return -self.pack()
        if tag in (16, 28):
            return self.pack()
        if tag == 60:
            return list(self.take("B", self.take("B")[0]))
        if tag in (61, 65, 71):
            return list(self.take("B", self.pack()))
        if tag in (64, 69):
            return [self.pack() for _ in range(self.pack())]
        if tag == 55:
            return int.from_bytes(bytes(self.take("B", self.pack())), "big", signed=True)
        if tag == 54:
            unscaled = int.from_bytes(bytes(self.take("B", self.pack())), "big", signed=True)
            return unscaled / 10 ** self.pack()
        if tag == 103:
            return self.string()
        if tag == 74:
            return [self.string() for _ in range(self.pack())]
        if tag == 73:
            return [self.read() for _ in range(self.pack())]
        if tag in (126, 203):            # a class name, a column origin
            return self.read()
        if tag in (212, 217):            # time representation, estimator: untagged strings
            return self.string()
        if tag in _RECORD:
            return (tag, [self.read() for _ in range(_RECORD[tag])])
        if tag == 205:                   # configuration; the last value is new in format 0.5
            return (tag, [self.read() for _ in range(6 if self.version >= 0.5 else 5)])
        if tag == 204:                   # a table: its element class, then its columns
            cls, n, cols = self.read(), self.read(), []
            for _ in range(n):
                cid = self.read()
                if cid is not None:      # id, title, origin, storeId, type, default, indexed, readOnly, estimator
                    cols.append([cid] + [self.read() for _ in range(8)])
            self.read()                  # free column slots
            return (tag, [cls, cols])
        if tag == 220:                   # interval index (rebuilt by Gephi on load)
            vals = [self.read(), self.read()]
            vals += [self.read() for _ in range(2 * self.read())]
            return (tag, vals + [self.read(), self.read()])
        if tag == 218:                   # graph attributes
            return (tag, {self.read(): self.read() for _ in range(self.read())})
        if tag in (229, 230, 231):       # list, set, map: a count then items, or a primitive array
            h = self.read()
            if isinstance(h, int) and not isinstance(h, bool):
                items = [self.read() for _ in range((2 if tag == 231 else 1) * h)]
                return dict(zip(items[::2], items[1::2])) if tag == 231 else items
            return dict(zip(h, self.read())) if tag == 231 else h  # type: ignore[arg-type]
        if tag == GRAPH_STORE:           # header records, a count, the nodes and edges (views after: not needed)
            head = [self.read() for _ in range(10)]
            return (tag, head + [[self.read() for _ in range(self.read())]])
        raise GuessError(f"unknown value (type {tag}) at byte {self.i - 1} of the Gephi graph data")


_TYPES = {"java.lang.String": STRING, "java.lang.Character": STRING, "java.lang.Boolean": BOOL,
          "java.lang.Integer": INT, "java.lang.Long": INT, "java.lang.Short": INT, "java.lang.Byte": INT,
          "java.math.BigInteger": INT, "java.lang.Double": DOUBLE, "java.lang.Float": DOUBLE,
          "java.math.BigDecimal": DOUBLE}


def _workspaces(data):
    """[(name, graph bytes), ...]: the workspace Gephi had open first, then the rest in order."""
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise GuessError("this .gephi file isn't a Gephi project (not a zip archive)") from None
    found = []
    for name in z.namelist():
        m = re.fullmatch(r"Workspace_(\d+)_graphstore_bytes", name)
        if m:
            k = m.group(1)
            meta = z.read(f"Workspace_{k}_xml").decode("utf-8-sig", "replace") if f"Workspace_{k}_xml" in z.namelist() else ""
            title = re.search(r'name="([^"]*)"', meta)
            found.append(('status="open"' not in meta, int(k), title.group(1) if title else f"Workspace {k}", name))
    if not found:
        raise GuessError("this Gephi project has no graph in it")
    return [(title, z.read(name)) for _, _, title, name in sorted(found)]


def _decode(raw):
    """The graph store's records: (edge types, node table, edge table, [nodes and edges])."""
    s = _Stream(raw)
    version = s.read()
    if not isinstance(version, float):
        raise GuessError("this Gephi project's graph data isn't in a format GUESS knows")
    if version > 0.5:
        raise GuessError(f"this Gephi project was saved in a newer format ({version}) than GUESS reads (0.5): "
                         "in Gephi, export it as GEXF instead")
    s.version = version
    s.read()                                  # configuration
    store = s.read()
    if not isinstance(store, tuple) or store[0] != GRAPH_STORE:
        raise GuessError("this Gephi project's graph data isn't in a format GUESS knows")
    _, (_cfg, _ver, etypes, ntable, etable, *_rest, elements) = store
    return etypes, ntable, etable, elements


def _color(rgba):
    a, r, g, b = (rgba >> 24) & 255, (rgba >> 16) & 255, (rgba >> 8) & 255, rgba & 255
    return f"{r},{g},{b}" if a in (0, 255) else f"{r},{g},{b},{a}"


def _plain(v):
    """A value GUESS can keep in a field: dynamic values (by time) become text."""
    if isinstance(v, tuple):         # (tag, [times, values]) of a value that changes over time
        tag, (times, vals) = v
        if tag == 226:
            return "; ".join(f"{_num(x)} [{_num(lo)}, {_num(hi)}]" for (lo, hi), x in zip(zip(times[::2], times[1::2]), vals))
        if tag == 225:
            return "; ".join(f"{_num(x)} [{_num(t)}]" for t, x in zip(times, vals))
        return str(vals)
    if isinstance(v, (list, dict)):
        return str(v)
    return v


def _num(x):
    return int(x) if isinstance(x, float) and x.is_integer() else x


def _intervals(v):
    """Existence ranges from a timeset: an IntervalSet (lo, hi pairs) or a TimestampSet."""
    if not isinstance(v, tuple) or not v[1]:
        return []
    tag, (pts,) = v
    pts = [p for p in pts if math.isfinite(p)] if tag == 223 else pts
    return list(zip(pts, pts)) if tag == 223 else list(zip(pts[::2], pts[1::2]))


def read_gephi(graph, data):
    """Read a Gephi project; returns (nodes, edges)."""
    spaces = _workspaces(data)
    for title, raw in spaces:                 # the open workspace, or else the first with a graph in it
        etypes, ntable, etable, elements = _decode(raw)
        if elements:
            break
    else:
        print("this Gephi project's graph is empty")
    if len(spaces) > 1:
        print(f"the project has {len(spaces)} workspaces; reading {title!r}")
    _, (_n, type_ids, type_labels, _g) = etypes
    relation = {i: lab for i, lab in zip(type_ids, type_labels)}

    def fields(table, schema, add, skip):
        out = {}
        for cid, title, _origin, sid, cls, default, *_ in table[1][1]:
            if cid in skip:
                out[sid] = cid
                continue
            ftype = _TYPES.get(cls, STRING)
            name = _field_name(title or cid, schema)
            if name not in schema:
                add(name, ftype, _plain(default) if ftype == STRING or not isinstance(default, tuple) else None)
            out[sid] = schema[name]
        return out

    nf = fields(ntable, graph.node_schema, graph.addNodeField, {"id", "label", "timeset"})
    ef = fields(etable, graph.edge_schema, graph.addEdgeField, {"id", "label", "timeset", "weight"})

    def apply(elem, attrs, cols):
        for sid, v in enumerate(attrs or []):
            f = cols.get(sid)                # a built-in column's id, or a Field (whose == makes a query)
            if f is None or v is None:
                continue
            if not isinstance(f, str):
                try:
                    f.set(elem, _plain(v))
                except (GuessError, ValueError, TypeError):
                    pass
            elif f == "label":
                elem.label = str(v)
            elif f == "timeset":
                iv = _intervals(v)
                if iv:
                    graph.ranges[elem] = ranges._merge(iv)
            elif f == "weight":
                if isinstance(v, (int, float)):
                    elem.weight = float(v)

    nodes, has_pos, ne = {}, False, 0
    if any(lab is not None for lab in relation.values()) and "relation" not in graph.edge_schema:
        graph.addEdgeField("relation", STRING, None)
    for tag, vals in elements:
        if tag == NODE:
            nid, sid, attrs, props = vals
            n = graph.addNode(str(nid))
            nodes[sid] = n
            n.label = str(nid)
            apply(n, attrs, nf)
            if props:
                x, y, _z, rgba, size, _fixed, _text = props[1]
                n.color = _color(rgba)
                if size and size > 0:
                    n.size = float(size)
                n.x, n.y = x - n.width / 2, -y - n.height / 2
                has_pos = has_pos or bool(x or y)
        elif tag == EDGE:
            _eid, src, tgt, etype, weight, directed, attrs, props = vals
            if src not in nodes or tgt not in nodes:
                raise GuessError("the Gephi project has an edge whose ends are missing: it may be damaged")
            e = graph.addEdge(nodes[src], nodes[tgt], bool(directed))
            e.weight = float(weight)
            if relation.get(etype) is not None:
                e.relation = str(relation[etype])
            apply(e, attrs, ef)
            if props and (props[1][0] >> 24) & 255:  # alpha 0: no color of its own
                e.color = _color(props[1][0])
            ne += 1
    if not has_pos:
        for n in nodes.values():
            n.x, n.y = scatter_position(n._name)
    return len(nodes), ne
