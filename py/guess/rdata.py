"""R's saved data (.rda / .RData from save(), .rds from saveRDS) read without R.

The unserializer follows the format in "R Internals" (section "Serialization
formats"): an optional gzip/bzip2/xz wrapper, "RDX2"/"RDX3" for save(), then the
XDR (big-endian) or native binary stream: a header, then items, each a flags
integer (type in the low byte; object, attributes and tag bits; levels above)
and its contents. It reads the types data uses (vectors, lists, pairlists,
symbols, attributes, references, environments, compact sequences); R functions
(bytecode) are refused.

statnet's network objects (and networkDynamic's spells and time-varying
attributes) and igraph objects become a GUESS graph; a numeric square matrix an adjacency matrix; a
data frame a table."""
import bz2
import gzip
import lzma
import math
import struct

import numpy as np

from .model import GuessError

NILVALUE, EMPTYENV, BASEENV, GLOBALENV, UNBOUND, MISSINGARG, BASENS = 254, 242, 241, 253, 252, 251, 250
REFSXP, PERSISTSXP, NAMESPACESXP, PACKAGESXP, ALTREP = 255, 247, 249, 248, 238
ATTRLANG, ATTRLIST = 240, 239
PAIRS = (2, 3, 5, 6, 17, ATTRLANG, ATTRLIST)     # pairlist, closure, promise, call, dots


class RObj:
    """An R vector or list: kind ("logical", "integer", "double", "complex",
    "character", "list", "raw", "pairlist", ...), values (a list, None for NA;
    a pairlist's are (tag, value) pairs) and attributes (name -> RObj)."""

    def __init__(self, kind, values, attrs=None):
        self.kind, self.values, self.attrs = kind, values, attrs or {}

    def attr(self, name):
        a = self.attrs.get(name)
        return None if a is None else a.values

    @property
    def classes(self):
        return self.attr("class") or []

    def __repr__(self):
        return f"RObj({self.kind}, {self.values[:5]!r}{'...' if len(self.values) > 5 else ''})"


class RSym(str):
    """An R symbol (a name)."""


class REnv:
    """An R environment (its frame is read but rarely needed)."""

    def __init__(self, name=None):
        self.name, self.vars = name, {}


_KINDS = {10: "logical", 13: "integer", 14: "double", 15: "complex", 16: "character", 19: "list",
          20: "expression", 24: "raw"}


class _Reader:
    def __init__(self, buf, big):
        self.b, self.p, self.refs = buf, 0, []
        self.e = ">" if big else "<"

    def int(self):
        v = struct.unpack_from(self.e + "i", self.b, self.p)[0]
        self.p += 4
        return v

    def length(self):
        n = self.int()
        if n == -1:                                     # a long vector: two more ints
            hi, lo = self.int(), self.int()
            n = (hi << 32) + (lo & 0xFFFFFFFF)
        return n

    def array(self, dtype, n):
        a = np.frombuffer(self.b, dtype=np.dtype(dtype).newbyteorder(self.e), count=n, offset=self.p)
        self.p += a.nbytes
        return a

    def string(self, n):
        s = bytes(self.b[self.p:self.p + n])
        self.p += n
        return s

    def item(self):
        return self.read(self.int())

    def attrs(self, flags):
        if not flags & 512:
            return {}
        a = self.item()
        return {str(k): v for k, v in a.values} if isinstance(a, RObj) else {}

    def read(self, flags):
        t = flags & 0xFF
        if t == NILVALUE:
            return None
        if t in (EMPTYENV, BASEENV, GLOBALENV, UNBOUND, MISSINGARG, BASENS):
            return REnv({EMPTYENV: "empty", BASEENV: "base", GLOBALENV: "global"}.get(t))
        if t == REFSXP:
            k = flags >> 8 or self.int()
            return self.refs[k - 1]
        if t == PERSISTSXP or t in (NAMESPACESXP, PACKAGESXP):
            self.int()                                  # 0
            names = [self.read(self.int()) for _ in range(self.int())]
            v = REnv(names)
            self.refs.append(v)
            return v
        if t == 1:                                      # symbol: its name, a CHARSXP
            v = RSym(self.item())
            self.refs.append(v)
            return v
        if t == 4:                                      # environment
            env = REnv()
            self.refs.append(env)
            self.int()                                  # locked
            self.item()                                 # enclosure
            frame, table = self.item(), self.item()
            for part in [frame] + (table.values if isinstance(table, RObj) else []):
                if isinstance(part, RObj) and part.kind == "pairlist":
                    env.vars.update((str(k), v) for k, v in part.values)
            self.item()                                 # attributes
            return env
        if t in PAIRS:
            return self.pairlist(flags)
        if t == 9:                                      # CHARSXP: a string, -1 for NA
            n = self.int()
            if n == -1:
                return None
            raw = self.string(n)
            return raw.decode("latin-1" if (flags >> 12) & 4 else "utf-8", errors="replace")
        if t in (10, 13):
            a = self.array("i4", self.length())
            vals = [None if x == -2147483648 else (bool(x) if t == 10 else int(x)) for x in a.tolist()]
            return RObj(_KINDS[t], vals, self.attrs(flags))
        if t == 14:
            a = self.array("f8", self.length())
            return RObj("double", _reals(a), self.attrs(flags))
        if t == 15:
            a = self.array("f8", 2 * self.length())
            return RObj("complex", [complex(x, y) for x, y in zip(a[::2], a[1::2])], self.attrs(flags))
        if t == 16:
            n = self.length()
            vals = [self.item() for _ in range(n)]
            return RObj("character", vals, self.attrs(flags))
        if t in (19, 20):
            n = self.length()
            vals = [self.item() for _ in range(n)]
            return RObj(_KINDS[t], vals, self.attrs(flags))
        if t == 24:
            return RObj("raw", list(self.string(self.length())), self.attrs(flags))
        if t == 25:                                     # S4 object: its attributes only
            return RObj("S4", [], self.attrs(flags))
        if t == ALTREP:
            info, state, attr = self.item(), self.item(), self.item()
            v = _altrep(info, state)
            if isinstance(attr, RObj):
                v.attrs = {str(k): x for k, x in attr.values}
            return v
        if t in (22, 23):                               # external pointer, weak reference
            v = RObj("pointer", [])
            self.refs.append(v)
            if t == 22:
                self.item(), self.item()
            v.attrs = self.attrs(flags)
            return v
        if t in (7, 8):                                 # a builtin function: its name
            return RObj("builtin", [self.string(self.int()).decode()])
        if t == 21:
            raise GuessError("this R file holds R functions (byte code), which GUESS can't read: save the data "
                             "objects alone, e.g. save(net, file=\"net.rda\")")
        raise GuessError(f"unknown R object type {t} in the file")

    def pairlist(self, flags):
        kind = {2: "pairlist", 6: "call", ATTRLANG: "call", ATTRLIST: "pairlist"}.get(flags & 0xFF, "closure")
        cells, attrs = [], None
        while True:                                     # the CDR chain, without recursing on each cell
            a = self.attrs(flags)
            if attrs is None:
                attrs = a
            tag = self.item() if flags & 1024 else None
            cells.append((tag, self.item()))
            flags = self.int()
            if (flags & 0xFF) not in (2, ATTRLIST):
                tail = self.read(flags)
                if tail is not None:
                    cells.append((None, tail))
                return RObj(kind, cells, attrs)


def _reals(a):
    """Doubles, with R's NA (a NaN whose low word is 1954) as None."""
    vals = a.astype(float).tolist()
    if not np.isnan(a).any():
        return vals
    low = a.astype(">f8").view(">u8") & 0xFFFFFFFF
    return [None if math.isnan(x) and lo == 1954 else x for x, lo in zip(vals, low.tolist())]


def _altrep(info, state):
    """A compact or wrapped vector (R 3.5's ALTREP) as an ordinary one."""
    cls = str(info.values[0][1]) if isinstance(info, RObj) else ""
    if cls in ("compact_intseq", "compact_realseq"):
        n, start, step = state.values[:3]
        vals = [start + k * step for k in range(int(n))]
        return RObj("integer" if cls == "compact_intseq" else "double",
                    [int(v) for v in vals] if cls == "compact_intseq" else vals)
    if cls.startswith("wrap_"):
        x = state.values[0]
        return RObj(x.kind, x.values, dict(x.attrs)) if isinstance(x, RObj) else RObj("list", [])
    if cls == "deferred_string":
        x = state.values[0][1] if state.kind == "pairlist" else state.values[0]
        return RObj("character", [None if v is None else _num_text(v) for v in x.values])
    raise GuessError(f"this R file uses a vector type GUESS can't read ({cls})")


def _num_text(v):
    if isinstance(v, float):
        return f"{v:.15g}"
    return str(v)


def unserialize(data):
    """The objects in an R data file's bytes: {name: object} for save()'s files, or
    {None: object} for saveRDS's."""
    if data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    elif data[:3] == b"BZh":
        data = bz2.decompress(data)
    elif data[:6] == b"\xfd7zXZ\x00":
        data = lzma.decompress(data)
    saved = data[:5] in (b"RDX2\n", b"RDX3\n")
    if data[:5] in (b"RDA2\n", b"RDA3\n") or data[:2] == b"A\n":
        raise GuessError("this R file was saved as text (ascii=TRUE): save it again with save(..., ascii=FALSE)")
    if saved:
        data = data[5:]
    if data[:2] not in (b"X\n", b"B\n"):
        raise GuessError("not an R data file (.rda, .RData or .rds)")
    r = _Reader(memoryview(data)[2:], data[:2] == b"X\n")
    version = r.int()
    r.int(), r.int()                                     # the writer's R version, the oldest that reads it
    if version == 3:
        r.string(r.int())                                # the native encoding
    obj = r.item()
    if not saved:
        return {None: obj}
    return {str(k): v for k, v in obj.values}


# ---- R objects to GUESS ------------------------------------------------------------

def values(obj):
    """An atomic vector's values, factors as their labels."""
    if not isinstance(obj, RObj):
        return []
    if "factor" in obj.classes:
        levels = obj.attr("levels") or []
        return [None if v is None else levels[v - 1] for v in obj.values]
    return obj.values


def what(obj):
    """A short description of an R object, for listing a file's contents."""
    if not isinstance(obj, RObj):
        return type(obj).__name__
    cls = obj.classes
    if "igraph" in cls:
        return f"igraph ({int(obj.values[0].values[0])} nodes)"
    if "network" in cls:
        n = obj.attr("names") or []
        gal = obj.values[n.index("gal")] if "gal" in n else None
        size = _named(gal).get("n")
        return f"{'networkDynamic' if 'networkDynamic' in cls else 'network'} ({int(values(size)[0]) if size else '?'} nodes)"
    nets = network_list(obj)
    if nets:
        return f"list of {len(nets)} networks"
    if "data.frame" in cls:
        return f"data frame ({len(obj.values)} columns)"
    dim = obj.attr("dim")
    if dim:
        return f"{' x '.join(map(str, dim))} {obj.kind} {'matrix' if len(dim) == 2 else 'array'}"
    if cls:
        return f"{cls[0]} ({obj.kind}, {len(obj.values)})"
    return f"{obj.kind} vector ({len(obj.values)})"


def _named(lst):
    """A named R list as a dict."""
    if not isinstance(lst, RObj):
        return {}
    names = lst.attr("names") or [None] * len(lst.values)
    return {k: v for k, v in zip(names, lst.values) if k is not None}


def _scalar(obj):
    v = values(obj)
    return v[0] if len(v) == 1 else (None if not v else list(v))


def _spells(m):
    """A two-column spell matrix (onset, terminus) as [(onset, terminus)]."""
    if not isinstance(m, RObj) or not m.values:
        return []
    v = [math.nan if x is None else float(x) for x in m.values]
    k = len(v) // 2
    return [(v[i], v[k + i]) for i in range(k)]


def table_rows(df):
    """A data frame as rows of {column: value}."""
    cols = df.attr("names") or []
    data = [values(c) for c in df.values]
    n = max((len(c) for c in data), default=0)
    rn = df.attr("row.names")
    names = rn if rn and not (len(rn) == 2 and rn[0] is None) and isinstance(rn[0], str) else None
    rows = []
    for i in range(n):
        row = {"row": names[i]} if names else {}
        row.update({c: (d[i] if i < len(d) else None) for c, d in zip(cols, data)})
        rows.append(row)
    return rows


def matrix_rows(m):
    """A matrix that isn't square as rows of {column: value} (columns V1, V2, ... unless named)."""
    nr, nc = m.attr("dim")
    dn = m.attr("dimnames")
    cols = values(dn[1]) if dn and len(dn) > 1 and isinstance(dn[1], RObj) else None
    cols = [str(c) for c in cols] if cols else [f"V{k + 1}" for k in range(nc)]
    return [{c: m.values[k * nr + i] for k, c in enumerate(cols)} for i in range(nr)]


def network_list(obj):
    """A list of statnet networks (ergm.multi's Goeyvaerts, networkDynamic's newcomb) as
    [(name, network)]: the list's names, else 1, 2, ...; NA elements (a missing panel) are
    left out. None for anything else."""
    if not isinstance(obj, RObj) or obj.kind != "list" or not set(obj.classes) <= {"list", "network.list"}:
        return None
    names = obj.attr("names") or [str(i + 1) for i in range(len(obj.values))]
    nets = [(str(k), v) for k, v in zip(names, obj.values) if isinstance(v, RObj) and "network" in v.classes]
    return nets if nets and len(nets) >= len(obj.values) // 2 else None


_GAL_STRUCTURE = {"n", "mnext", "directed", "hyper", "loops", "multiple", "bipartite"}


def build_network(graph, net, nets=None):
    """Fill the (cleared) graph from a statnet network object: vertices with their
    attributes (vertex.names as names), edges (mel's outl -> inl) with theirs, the
    networkDynamic spells ("active") as ranges and "x.active" values as timed fields.
    nets=[(name, network)] instead: all of them side by side, as ergm.multi joins them, each
    node with the field network (its network's name, for ergm(..., networks=network)), its
    name prefixed "name:", and its network's own one-value attributes as fields.
    Returns (nodes, edges, notes)."""
    from .gexf import _field_name
    from .model import _infer_type
    node_pairs, edges, notes, hyper, two_mode = [], [], [], 0, 0
    for label, one in (nets or [(None, net)]):
        parts = _named(one)
        gal_raw = _named(parts.get("gal"))
        gal = {k: _scalar(v) if isinstance(v, RObj) and v.kind != "list" else v for k, v in gal_raw.items()}
        n = int(gal.get("n") or 0)
        directed = bool(gal.get("directed", True))
        bip = gal.get("bipartite")
        vals = [_named(v) for v in (parts.get("val").values if isinstance(parts.get("val"), RObj) else [])]
        vals += [{}] * (n - len(vals))
        names = [str(_scalar(v.get("vertex.names")) if v.get("vertex.names") is not None else i + 1)
                 for i, v in enumerate(vals)]
        if len(set(names)) < len(names):
            names = [f"{nm}_{i + 1}" for i, nm in enumerate(names)]
        if label is not None:
            names = [f"{label}_{nm}" for nm in names]
            extra = {k: v for k, v in gal_raw.items() if k not in _GAL_STRUCTURE and isinstance(v, RObj)
                     and v.kind != "list" and len(v.values) == 1 and not v.attr("dim")}
            vals = [{**extra, **v, "network": RObj("character", [label])} for v in vals]
        nodes = [graph.addNode(nm) for nm in names]
        if isinstance(bip, (int, float)) and not isinstance(bip, bool) and 0 < bip < n:
            f = graph.addNodeField("kind", "INTEGER", None)
            for i, v in enumerate(nodes):
                f.set(v, 1 if i < bip else 2)
            two_mode = int(bip)
        for e in (parts.get("mel").values if isinstance(parts.get("mel"), RObj) else []):
            if not isinstance(e, RObj):
                continue                                    # a deleted edge
            d = _named(e)
            tails, heads = values(d.get("outl")), values(d.get("inl"))     # integers, or doubles in older files
            if len(tails) != 1 or len(heads) != 1:
                hyper += 1
                continue
            edges.append((graph.addEdge(nodes[int(tails[0]) - 1], nodes[int(heads[0]) - 1], directed), _named(d.get("atl"))))
        node_pairs += zip(nodes, vals)
    if nets:
        notes.append(f"{len(nets)} networks side by side, named in the node field network")
    if two_mode:
        notes.append(f"two-mode: node field kind (1 for the first {two_mode})" if not nets
                     else "two-mode: node field kind (1 for each network's first side)")
    if hyper:
        notes.append(f"{hyper} hyperedges left out")
    _attributes(graph, node_pairs, graph.addNodeField, graph.node_schema, _field_name, _infer_type)
    _attributes(graph, edges, graph.addEdgeField, graph.edge_schema, _field_name, _infer_type)
    if any(e in graph.ranges for e, _a in edges) or any(v in graph.ranges for v, _a in node_pairs):
        notes.append("spells as ranges (showTime, makeSnapshots)")
    return len(node_pairs), len(edges), notes


def _attributes(graph, pairs, add, schema, field_name, infer):
    """Each element's R attributes as fields; "active" as ranges, "x.active" as timed x."""
    cols = {}
    for elem, attrs in pairs:
        for k, v in attrs.items():
            if k in ("na", "vertex.names"):
                continue
            if k == "active":
                graph.ranges[elem] = [(a, b) for a, b in _spells(v) if not (math.isnan(a) or math.isnan(b))]
                continue
            if k.endswith(".active") and isinstance(v, RObj) and v.kind == "list" and len(v.values) == 2:
                vs, sp = v.values
                spells = [(a, b, _scalar(x) if isinstance(x, RObj) else x)
                          for (a, b), x in zip(_spells(sp), vs.values if isinstance(vs, RObj) else [])]
                cols.setdefault((k[:-7], True), []).append((elem, spells))
                continue
            cols.setdefault((k, False), []).append(
                (elem, _scalar(v) if isinstance(v, RObj) else v if isinstance(v, (str, int, float)) else None))
    for (k, timed), items in cols.items():
        name = "weight" if k == "weight" else field_name(k, schema)     # R's weights fill GUESS's own
        sample = [x for _e, v in items for x in ([s[2] for s in v] if timed else [v]) if x is not None]
        kinds = {type(x) for x in sample}
        ftype = "DOUBLE" if kinds == {int, float} else infer(sample[0]) if sample else "STRING"
        if ftype == "LIST":
            ftype = "STRING"
        f = add(name, ftype, None)
        for elem, v in items:
            if timed:
                graph.timed.setdefault(elem, {})[name] = sorted(
                    [(a, b, x if not isinstance(x, list) else str(x)) for a, b, x in v], key=lambda s: s[:2])
            elif v is not None:
                f.set(elem, str(v) if isinstance(v, list) else v)


def build_igraph(graph, obj):
    """Fill the (cleared) graph from an igraph object: a list of the node count, directed,
    the edges' 0-based tails and heads, ..., and as its 9th element the list (version,
    graph, vertex, edge attributes). The vertex attribute name names the nodes; the other
    attributes become fields. Returns (nodes, edges, notes)."""
    from .gexf import _field_name
    from .model import _infer_type
    v = obj.values
    n, directed = int(_scalar(v[0])), bool(_scalar(v[1]))
    _gattr, vattr, eattr = [_named(a) for a in v[8].values[1:4]]
    cols = {k: values(c) for k, c in vattr.items()}
    names = cols.pop("name", None)
    names = [str(i + 1) for i in range(n)] if not names or None in names else [str(x) for x in names]
    if len(set(names)) < n:
        names = [f"{nm}_{i + 1}" for i, nm in enumerate(names)]
    nodes = [graph.addNode(nm) for nm in names]
    edges = [graph.addEdge(nodes[int(a)], nodes[int(b)], directed) for a, b in zip(values(v[2]), values(v[3]))]
    for elems, table, add, schema in (
            (nodes, cols, graph.addNodeField, graph.node_schema),
            (edges, {k: values(c) for k, c in eattr.items()}, graph.addEdgeField, graph.edge_schema)):
        pairs = [(x, {k: c[i] for k, c in table.items() if i < len(c)}) for i, x in enumerate(elems)]
        _attributes(graph, pairs, add, schema, _field_name, _infer_type)
    return n, len(edges), []


def build_matrix(graph, m, directed=None):
    """A square numeric matrix as an adjacency matrix (sna's): a tie for each nonzero
    cell, directed unless the matrix is symmetric (directed=True/False forces it: false
    joins a[i,j] and a[j,i] as one edge, the larger value), values other than 1 in `weight`."""
    nr, nc = m.attr("dim")
    if nr != nc:
        raise GuessError(f"a {nr} x {nc} matrix isn't an adjacency matrix (it should be square)")
    a = np.array([0.0 if v is None else float(v) for v in m.values]).reshape(nc, nr).T
    dn = m.attr("dimnames")
    labels = values(dn[0]) if dn and isinstance(dn[0], RObj) else None
    names = [str(x) for x in labels] if labels else [str(i + 1) for i in range(nr)]
    nodes = [graph.addNode(nm) for nm in names]
    if directed is None:
        directed = not np.array_equal(a, a.T)
    elif not directed:
        a = np.maximum(a, a.T)
    weighted = bool(np.any((a != 0) & (a != 1)))
    f = graph.addEdgeField("weight", "DOUBLE", None) if weighted else None
    ne = 0
    for i, j in zip(*np.nonzero(a)):
        if not directed and j < i:
            continue
        e = graph.addEdge(nodes[i], nodes[j], directed)
        ne += 1
        if f is not None:
            f.set(e, float(a[i, j]))
    return len(nodes), ne
