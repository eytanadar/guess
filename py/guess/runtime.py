"""Runtime helpers that compiled Gython code calls (see compiler.py)."""
import operator

from . import formula
from .model import _OPSYM, Edge, Field, GSet, GuessError, Node, ValueList, _like_regex, _side, elements_of

_AUG = {
    "Add": operator.add, "Sub": operator.sub, "Mult": operator.mul, "Div": operator.truediv,
    "FloorDiv": operator.floordiv, "Mod": operator.mod, "Pow": operator.pow,
    "BitAnd": operator.and_, "BitOr": operator.or_, "BitXor": operator.xor,
    "LShift": operator.lshift, "RShift": operator.rshift, "MatMult": operator.matmul,
}


def command(fn):
    """Mark a function as a GUESS command (callable without parentheses)."""
    fn._guess_command = True
    return fn


def _is_plain_seq(o):
    return isinstance(o, (tuple, list)) and not isinstance(o, GSet)


def _graph_of(*objs):
    for o in objs:
        for e in elements_of(o):
            return e._g
    return None


def gop(op, a, b):
    if op in ("dir", "rdir", "bi", "any"):
        r = _edge_step(_OPSYM[op], a, b)
        if r is not None:
            return r
        g = _graph_of(a, b)
        if g is None:
            if not list(elements_of(a)) or not list(elements_of(b)):
                return GSet()
            raise GuessError(f"graph operator needs nodes on both sides, got {a!r} and {b!r}")
        return g.select_edges(op, a, b)
    if op in _EDIT_SYM:
        if any(isinstance(x, EdgeFilter) or _edges_only(x) for x in (a, b)):
            raise GuessError(f"{_EDIT_SYM[op]} joins nodes, not edges: select the nodes first, "
                             f"or filter with a -(freq > 100)- b")
        return gedit(op, a, b)
    if op == "like":
        if isinstance(a, Field):
            return a.like(b)
        if isinstance(a, str):
            return bool(_like_regex(str(b)).fullmatch(a))
        raise GuessError("'like' needs a field or string on the left")
    if op in ("roverlaps", "rcontains", "rexact", "rcontained"):
        from .ranges import query
        return query(a, op, b)
    raise GuessError(f"unknown operator {op!r}")


class EdgeFilter:
    """Half of ``a -(freq > 100)- b``: a node side and an edge set, waiting for the operator
    that names the other side."""

    def __init__(self, nodes, edges, sym, left):
        self.nodes, self.edges, self.sym, self.left = nodes, edges, sym, left

    def _dangling(self, *_):
        raise GuessError("an edge set between edge operators keeps the edges between two node sides that are "
                         "in it, as in a -(freq > 100)- b, a -(freq > 100)-> b or a <-(freq > 100)- b; "
                         "this one is missing a side (for edges and nodes together, use & or |)")

    __repr__ = __iter__ = __len__ = __bool__ = __and__ = __rand__ = __or__ = __ror__ = _dangling


# what a SYM (edges) SYM b means, as the pattern "<left sym>X<right sym>"
_FILTER_OPS = {"-X-": "bi", "-X->": "dir", "<-X-": "rdir", "<-X->": "bi", "-X?": "any"}


def _edges_only(x):
    if not _graphish(x):
        return False
    els = list(elements_of(x))
    return bool(els) and all(isinstance(e, Edge) for e in els)


def _edge_step(sym, a, b):
    """``a SYM b`` when a side is an edge set or a half-made filter: the filter, its result,
    or None when neither side is edges."""
    if isinstance(a, EdgeFilter) and a.left and not isinstance(b, EdgeFilter):
        return _finish(a.sym + "X" + sym, a.nodes, b, a.edges)
    if isinstance(b, EdgeFilter) and not b.left and not isinstance(a, EdgeFilter):
        return _finish(sym + "X" + b.sym, a, b.nodes, b.edges)
    for x in (a, b):
        if isinstance(x, EdgeFilter):
            x._dangling()
    ea, eb = _edges_only(a), _edges_only(b)
    if eb and not ea and _graphish(a) and sym in ("-", "<-"):
        return EdgeFilter(a, b, sym, True)
    if ea and not eb and _graphish(b) and sym == "-":
        return EdgeFilter(b, a, sym, False)
    if ea or eb:
        EdgeFilter(a, b, sym, True)._dangling()
    return None


def _finish(pattern, a, b, edges):
    op = _FILTER_OPS.get(pattern)
    if op is None or _edges_only(a) or _edges_only(b):
        raise GuessError(f"a {pattern.replace('X', '(edges)')} b is not an edge filter; use a -(edges)- b, "
                         f"a -(edges)-> b, a <-(edges)- b or a -(edges)? b, with nodes for a and b")
    out = gop(op, a, b)
    keep = {id(e) for e in elements_of(edges)}
    if isinstance(out, Edge):
        return out if id(out) in keep else GSet()
    res = GSet((e for e in out if id(e) in keep),
               annotation=f"{_side(a)} {pattern.replace('X', _side(edges))} {_side(b)}")
    return res[0] if isinstance(a, Node) and isinstance(b, Node) and len(res) == 1 else res


_EDIT_SYM = {"add_dir": "+>", "add_rdir": "<+", "add_bi": "<+>", "rm_dir": "/>", "rm_rdir": "</", "rm_bi": "</>"}


def gedit(op, a, b):
    """``a +> b``, ``a <+ b``, ``a <+> b`` add edges (directed, reversed, undirected) between
    every node of a and every node of b; ``a /> b``, ``a </ b``, ``a </> b`` remove what
    ``a -> b``, ``a <- b``, ``a <-> b`` find. Gives the new or removed edges (one edge for two
    nodes); with sets, notes how many."""
    from .model import note
    sym = _EDIT_SYM[op]
    left = [x for x in elements_of(a) if isinstance(x, Node)]
    right = [x for x in elements_of(b) if isinstance(x, Node)]
    if not left and not isinstance(a, (tuple, list)) or not right and not isinstance(b, (tuple, list)):
        hint = " (for a comparison, put a space after <: x < +y)" if sym == "<+" else ""
        raise GuessError(f"{sym} needs nodes or sets of nodes on both sides, got {a!r} and {b!r}{hint}")
    g = (left + right)[0]._g if left or right else None
    single = isinstance(a, Node) and isinstance(b, Node)
    if op.startswith("rm_"):
        out = g.remove(g.select_edges(op[3:], a, b)) if g else GSet()
    else:
        out, seen = GSet(), set()
        for n1 in left:
            for n2 in right:
                pair = (n1._id, n2._id) if op != "add_bi" else frozenset((n1._id, n2._id))
                if n1 is n2 and not single or pair in seen:     # sets: no self-loops, one edge per pair
                    continue
                seen.add(pair)
                out.append(g.addEdge(n2, n1, True) if op == "add_rdir" else g.addEdge(n1, n2, op == "add_dir"))
    if single and len(out) == 1:
        return out[0]
    word = "removed" if op.startswith("rm_") else "added"
    out.annotation = word
    if not single:
        note(f"{word} {len(out)} edge{'s' * (len(out) != 1)}")
    return out


def ggetattr(o, name):
    try:
        return getattr(o, name)
    except AttributeError:
        if _is_plain_seq(o) and o:
            from .model import Values
            return Values(ggetattr(x, name) for x in o)
        raise


def gsetattr(o, name, value):
    if _is_plain_seq(o):
        for x in o:
            gsetattr(x, name, value)
    else:
        setattr(o, name, value)


def gaugattr(o, name, opname, value):
    op = _AUG[opname]
    if _is_plain_seq(o):
        for x in o:
            gaugattr(x, name, opname, value)
    elif isinstance(o, GSet):
        for x in o:
            gaugattr(x, name, opname, value)
    else:
        setattr(o, name, op(getattr(o, name), value))


def _graphish(o):
    if isinstance(o, (Node, Edge, GSet)):
        return True
    if isinstance(o, (tuple, list)):
        return any(isinstance(x, (Node, Edge, GSet, tuple, list)) for x in o)
    return False


def _precedence_hint(a, b, sym):
    """`dept == "x" & degree > 3` parses as dept == ("x" & degree) > 3."""
    if isinstance(a, Field) or isinstance(b, Field):
        f = a if isinstance(a, Field) else b
        raise GuessError(f"'{sym}' binds tighter than comparisons: put each query in parentheses, "
                         f"e.g. ({f.name} == ...) {sym} (...)")


def _label(a, b, sym):
    la, lb = getattr(a, "annotation", None), getattr(b, "annotation", None)
    if la and lb:
        return f"({la}) {sym} ({lb})"
    return None


def _bare_value_hint(a, b, sym):
    """``dept == "dept1" or "dept2"`` is (dept == "dept1") or "dept2": the
    second value is never compared. Say so, rather than give just dept1."""
    import re
    for q, v in ((a, b), (b, a)):
        if not isinstance(q, GSet) or isinstance(v, bool) or not isinstance(v, (str, int, float)):
            continue
        ann = q.__dict__.get("annotation") if isinstance(q.__dict__.get("annotation"), str) else None
        if not ann or not re.search(r" (==|!=|<=|>=|<|>|in|like) ", ann):
            continue            # a set that isn't a query (sel or "none") is left alone
        m = re.match(r"^([A-Za-z_]\w*) (==|!=|<=|>=|<|>|in|like) ([^()]*)$", ann)
        if m and m.group(2) == "==":
            word = "or" if sym in ("or", "|") else "and"
            first = m.group(3)
            if word == "or":
                hint = f"did you mean {m.group(1)} in ({first}, {v!r})?"
            else:
                hint = f"did you mean ({m.group(1)} == {first}) {sym} ({m.group(1)} == {v!r})?"
        elif m:
            hint = f"did you mean ({ann}) {sym} ({m.group(1)} {m.group(2)} {v!r})?"
        else:
            hint = f"did you mean ({ann}) {sym} (field == {v!r})? Compare a field with each value"
        raise GuessError(f"'{sym}' between a query and the bare value {v!r} doesn't compare {v!r} "
                         f"with anything: {hint}")


def _no_formatted(a, b):
    from .model import _no_formatted as check
    check("…", a)
    check("…", b)


def gand(a, b):
    _no_formatted(a, b)
    _bare_value_hint(a, b, "&")
    if _graphish(a) and _graphish(b):
        return GSet(GSet(elements_of(a)) & GSet(elements_of(b)), annotation=_label(a, b, "&"))
    _precedence_hint(a, b, "&")
    return a & b


def gor(a, b):
    _no_formatted(a, b)
    _bare_value_hint(a, b, "|")
    if _graphish(a) and _graphish(b):
        return GSet(GSet(elements_of(a)) | GSet(elements_of(b)), annotation=_label(a, b, "|"))
    _precedence_hint(a, b, "|")
    return a | b


_CMP = {
    "Eq": operator.eq, "NotEq": operator.ne, "Lt": operator.lt, "LtE": operator.le,
    "Gt": operator.gt, "GtE": operator.ge, "Is": operator.is_, "IsNot": operator.is_not,
    "In": lambda a, b: gin(a, b, False), "NotIn": lambda a, b: gin(a, b, True),
}


def gchain(first, *pairs):
    """``3 < degree < 6``: Python would compute ``(3 < degree) and (degree < 6)``,
    which for query sets is just the second set. Query sets intersect instead;
    plain values compare (and short-circuit) as usual."""
    prev, acc, r = first, None, True
    for opname, thunk in pairs:
        b = thunk()
        r = _CMP[opname](prev, b)
        if isinstance(r, GSet):
            acc = r if acc is None else gand(acc, r)
        elif not r:
            return GSet() if acc is not None else r
        prev = b
    return acc if acc is not None else r


def gin(a, b, negate=False):
    """``degree in (1, 2)``: the elements whose value is one of those."""
    if isinstance(a, Field):
        q = a.isin(b)
        if negate:
            keep = set(map(id, q))
            q = GSet((e for e in a.elements() if id(e) not in keep),
                     annotation=f"{a.name} not in {list(b) if not isinstance(b, str) else b!r}")
        return q
    return (a not in b) if negate else (a in b)


def gbool(op, first, *thunks):
    """``a and b`` / ``a or b`` used as a value: on two query sets, their
    intersection / union (Python would give one of the two sets)."""
    v = first
    for t in thunks:
        if isinstance(v, GSet):
            w = t()
            _bare_value_hint(v, w, op)
            if isinstance(w, GSet):
                v = gand(v, w) if op == "and" else gor(v, w)
            elif op == "and":
                v = w if v else v
            else:
                v = v if v else w
            continue
        if (op == "and" and not v) or (op == "or" and v):
            return v
        v = t()
    return v


def gsub(a, b):
    """``a - b`` on nodes is the original GUESS edge operator: the undirected
    edges between a and b (same as ``a <-> b``). Use ``.difference()`` or
    ``not`` for sets."""
    r = _edge_step("-", a, b)
    if r is not None:
        return r
    if _graphish(a) and _graphish(b):
        out = gop("bi", a, b)
        if isinstance(out, GSet) and not isinstance(a, (Node, Edge)):     # a single edge stays itself
            out.annotation = "edges between (a - b is a <-> b; for a set difference: a.difference(b))"
        return out
    return a - b


def gisub(a, b):
    """``a -= b``: as ``a = a - b`` between node sets, otherwise Python's ``-=``."""
    if _graphish(a) and _graphish(b):
        return gsub(a, b)
    a -= b
    return a


class FieldRead:
    """A field value read off a node or edge inside print() or an f-string
    (print(n.dept)): prints as the value, and links to the elements sharing it."""
    __slots__ = ("obj", "name", "value")

    def __init__(self, obj, name, value):
        self.obj, self.name, self.value = obj, name, value

    def __str__(self):
        return str(self.value)

    def __repr__(self):
        return repr(self.value)

    def __format__(self, spec):
        return format(self.value, spec)


def gfield(o, name):
    """``n.dept`` inside print() or an f-string: a FieldRead when it is a
    plain field value of one node or edge, otherwise just the value."""
    v = ggetattr(o, name)
    if isinstance(o, (Node, Edge)) and isinstance(v, (str, int, float, ValueList)) and not isinstance(v, bool):
        return FieldRead(o, name, v)
    return v


def autocall(x):
    if callable(x) and getattr(x, "_guess_command", False):
        return x()
    return x


HELPERS = {
    "__gop__": gop,
    "__ggetattr__": ggetattr,
    "__gsetattr__": gsetattr,
    "__gaugattr__": gaugattr,
    "__gand__": gand,
    "__gor__": gor,
    "__gchain__": gchain,
    "__gin__": gin,
    "__gbool__": gbool,
    "__gsub__": gsub,
    "__gisub__": gisub,
    "__autocall__": autocall,
    "__gfield__": gfield,
    "__gterm__": formula.gterm,
    "__garg__": formula.garg,
    "__gcmp__": formula.gcmp,
    "__gexpr__": formula.gexpr,
}
