"""Gython -> Python 3 compiler.

Stage 1 (tokens): the Gython infix operators are rewritten into a chained
``is`` comparison around a marker name, e.g. ``a->b`` becomes
``a is __gop_dir__ is b``. Python's own parser then gives them comparison
precedence, which is where the original grammar (python.jjt) put them.
The edge-editing operators +> <+ <+> (add) and /> </ </> (remove), and >/> (reset a channel),
are rewritten the same
way (``__gop__('add_dir', a, b)``, ...); ``x <+ 1`` and ``x </ 2`` (a number after) are left alone.

Stage 2 (AST):
  * marker comparisons      -> ``__gop__('dir', a, b)``
  * attribute load / store  -> ``__ggetattr__`` / ``__gsetattr__`` (broadcast over tuples/lists)
  * ``a & b``, ``a | b``    -> ``__gand__`` / ``__gor__`` (set algebra on tuples of nodes)
  * ``a - b``               -> ``__gsub__`` (undirected edges between, as in the original)
  * ``a >> b``              -> ``__gpipe__`` (a value shown in an output format: x >> table,
                               or a field on a visual channel: dept >> color); ``a >> f(…)``
                               -> ``__gpipe__(a, __gchan__(f, …))``
  * ``3 < degree < 6``      -> ``__gchain__`` (query sets intersect; plain values compare as usual)
  * ``degree in (1, 2)``    -> ``__gin__`` (a membership query when the left side is a field)
  * f-strings               -> ``__gfstr__`` (the same text, remembering the nodes and
    edges in it, so print() can link them)
  * ``a and b``, ``a or b``, ``not a`` used as values -> ``__gbool__`` / ``__gnot__``
    (on query sets: intersection, union, complement; ``~a`` -> ``__ginv__``, the complement
    of a set, Python's ~ on anything else). In the test of an if, while,
    conditional expression, assert or comprehension filter they stay plain Python.
  * bare-name statement     -> ``__autocall__(name)`` (``randomLayout`` without parens)
  * top-level expressions   -> ``__display__(value)`` (interactive echo);
                               ``x.field`` -> ``__display_attr__(x, "field")``
  * rebinding a protected name (``g = 5``) at module scope is a compile error
  * the formula arguments of model commands (formula.takes_formula): a name or call in
    term position -> ``__gterm__(kind, name, lambda: name, src, *args)`` (the term, unless
    the name holds a formula); a bare name as a term's argument -> ``__garg__``
"""
import ast
import io
import keyword
import tokenize

MARKERS = {
    "__gop_dir__": "dir",          # ->
    "__gop_rdir__": "rdir",        # <-
    "__gop_bi__": "bi",            # <->
    "__gop_any__": "any",          # ?
    "__gop_add_dir__": "add_dir",      # +>   (add edges)
    "__gop_add_rdir__": "add_rdir",    # <+
    "__gop_add_bi__": "add_bi",        # <+>
    "__gop_rm_dir__": "rm_dir",        # />   (remove what -> finds)
    "__gop_rm_rdir__": "rm_rdir",      # </
    "__gop_rm_bi__": "rm_bi",          # </>
    "__gop_reset__": "reset",          # >/>  (undo field >> channel)
    "__gop_like__": "like",
    "__gop_roverlaps__": "roverlaps",
    "__gop_rcontains__": "rcontains",
    "__gop_rexact__": "rexact",
    "__gop_rcontained__": "rcontained",
}
_MARKER_FOR = {v: k for k, v in MARKERS.items()}
EDIT_OPS = {"add_dir", "add_rdir", "add_bi", "rm_dir", "rm_rdir", "rm_bi", "reset"}   # they change the graph (or its look)
WORD_OPS = {"like", "roverlaps", "rcontains", "rexact", "rcontained", "roverlap"}

_OPEN = "([{"
_CLOSE = ")]}"


class GythonSyntaxError(SyntaxError):
    pass


class ProtectedNameError(GythonSyntaxError):
    pass


# --------------------------------------------------------------------------
# Stage 1: token rewrite
# --------------------------------------------------------------------------

def _ends_operand(tok):
    if tok is None:
        return False
    if tok.type == tokenize.NAME:
        return not keyword.iskeyword(tok.string) or tok.string in ("None", "True", "False")
    if tok.type in (tokenize.NUMBER, tokenize.STRING):
        return True
    if tok.type == tokenize.OP and tok.string in _CLOSE:
        return True
    return getattr(tokenize, "FSTRING_END", -1) == tok.type or getattr(tokenize, "TSTRING_END", -1) == tok.type


def _starts_operand(tok):
    if tok is None:
        return False
    if tok.type == tokenize.NAME:
        return tok.string not in ("and", "or", "if", "else", "for", "in", "is") or tok.string == "not"
    if tok.type in (tokenize.NUMBER, tokenize.STRING):
        return True
    if tok.type == tokenize.OP and tok.string in "([{-+~":
        return True
    return getattr(tokenize, "FSTRING_START", -1) == tok.type or getattr(tokenize, "TSTRING_START", -1) == tok.type


def quiet_rows(source):
    """Rows that end with a semicolon: `louvainClusters();` doesn't echo its result."""
    rows = set()
    try:
        toks = [t for t in tokenize.generate_tokens(io.StringIO(source).readline)
                if t.type not in (tokenize.COMMENT, tokenize.NL)]
    except (tokenize.TokenError, SyntaxError, IndentationError):
        return rows
    for t, nxt in zip(toks, toks[1:]):
        if t.type == tokenize.OP and t.string == ";" and nxt.type in (tokenize.NEWLINE, tokenize.ENDMARKER):
            rows.add(t.start[0])
    return rows


def rewrite_tokens(source):
    """Return source with Gython operators replaced by marker comparisons."""
    try:
        toks = [t for t in tokenize.generate_tokens(io.StringIO(source).readline)
                if t.type not in (tokenize.COMMENT, tokenize.NL)]
    except (tokenize.TokenError, SyntaxError, IndentationError):
        return source  # let the parser report the problem
    from .formula import FORMULA_COMMANDS
    edits = []  # (start(row,col), end(row,col), text)
    depth = 0
    model = []      # per open bracket: inside a model call's parentheses, where a:b is statnet's interaction
    in_def = False
    i = 0
    n = len(toks)
    while i < n:
        t = toks[i]
        prev = toks[i - 1] if i > 0 else None
        nxt = toks[i + 1] if i + 1 < n else None
        if t.type == tokenize.NAME and t.string == "def":
            in_def = True
        elif t.type == tokenize.OP:
            s = t.string
            if s in _OPEN:
                depth += 1
                model.append(s == "(" and (bool(model) and model[-1] or prev is not None and
                                           prev.type == tokenize.NAME and prev.string in FORMULA_COMMANDS))
            elif s in _CLOSE:
                depth = max(0, depth - 1)
                model = model[:-1]
            elif s == ":" and model and model[-1]:
                edits.append((t.start, t.end, "inter"))
            elif s == ":" and depth == 0:
                in_def = False
            elif s == "->" and not in_def:
                edits.append((t.start, t.end, "dir"))
            elif (s == ">" and nxt is not None and nxt.string == "/" and nxt.start == t.end
                  and i + 2 < n and toks[i + 2].string == ">" and toks[i + 2].start == nxt.end):
                edits.append((t.start, toks[i + 2].end, "reset"))  # dept >/> color (before /> would take its tail)
                i += 3
                continue
            elif s in "+/" and nxt is not None and nxt.string == ">" and nxt.start == t.end:
                edits.append((t.start, nxt.end, "add_dir" if s == "+" else "rm_dir"))
                i += 2
                continue
            elif s == "<" and nxt is not None and nxt.type == tokenize.OP and nxt.start == t.end:
                after = toks[i + 2] if i + 2 < n else None
                if nxt.string in "+/":
                    kind = "add" if nxt.string == "+" else "rm"
                    if after is not None and after.string == ">" and after.start == nxt.end:
                        edits.append((t.start, after.end, kind + "_bi"))
                        i += 3
                        continue
                    if not (after is not None and after.type == tokenize.NUMBER):   # x <+ 1 stays a comparison
                        edits.append((t.start, nxt.end, kind + "_rdir"))
                        i += 2
                        continue
                if nxt.string == "->":
                    edits.append((t.start, nxt.end, "bi"))
                    i += 2
                    continue
                if nxt.string == "-" and not (after is not None and after.type == tokenize.NUMBER):
                    edits.append((t.start, nxt.end, "rdir"))
                    i += 2
                    continue
            elif s == "?":
                edits.append((t.start, t.end, "any"))
        elif t.type == tokenize.NAME and t.string == "lambda" and model:
            model[-1] = False
        elif t.type == tokenize.NAME and t.string in WORD_OPS:
            if _ends_operand(prev) and _starts_operand(nxt):
                op = "roverlaps" if t.string == "roverlap" else t.string
                edits.append((t.start, t.end, op))
        i += 1
    if not edits:
        return source
    lines = source.splitlines(keepends=True)
    for (srow, scol), (erow, ecol), op in reversed(edits):
        assert srow == erow
        line = lines[srow - 1]
        lines[srow - 1] = line[:scol] + (" ** " if op == "inter" else f" is {_MARKER_FOR[op]} is ") + line[ecol:]
    return "".join(lines)


def edits_graph(source):
    """Whether source uses an operator that adds or removes edges (+> <+ <+> /> </ </>) or
    resets a channel (>/>):
    code run to show what it means (hover, peek) must not run these."""
    out = rewrite_tokens(source)
    return out is not source and any(_MARKER_FOR[op] in out for op in EDIT_OPS)


# --------------------------------------------------------------------------
# Stage 2: AST transform
# --------------------------------------------------------------------------

def _call(name, *args):
    return ast.Call(func=ast.Name(id=name, ctx=ast.Load()), args=list(args), keywords=[])


def _is_marker(node):
    return isinstance(node, ast.Name) and node.id in MARKERS


_CMP = {ast.Eq: "==", ast.NotEq: "!=", ast.Lt: "<", ast.Gt: ">", ast.LtE: "<=", ast.GtE: ">="}


def _copy(node):
    import copy
    return copy.deepcopy(node)


_NO_THUNK = (ast.NamedExpr, ast.Yield, ast.YieldFrom, ast.Await)


def _thunkable(*nodes):
    """Whether these expressions can be wrapped in ``lambda: ...`` unchanged."""
    return not any(isinstance(n, _NO_THUNK) for x in nodes for n in ast.walk(x))


def _thunk(expr):
    args = ast.arguments(posonlyargs=[], args=[], vararg=None, kwonlyargs=[], kw_defaults=[], kwarg=None,
                         defaults=[])
    return ast.Lambda(args=args, body=expr)


_WHAT = {
    "command": "'{n}' is the GUESS command {n}(); call yours something else ({n}_, say), "
               "or import your own explicitly (from module import {n})",
    "color": "'{n}' is a GUESS color; call yours something else ({n}_, say)",
    "field": "'{n}' is a field of this graph (n.{n} on a node, Node.{n} for the field); "
             "call yours something else",
    "node": "'{n}' is a node of this graph (write {n}.color = red to change it); call yours something else",
    "graph": "'{n}' is the graph; call yours something else",
}


# names that are output formats after >> (x >> table); whether the value after
# >> really is a format is decided when the code runs (count = 3 makes it a number)
FORMAT_NAMES = {"table", "summary", "count", "plain", "folded", "list", "inline"}


def _is_format(e):
    """Whether e, after >>, could be an output format: anything but a literal
    number (or None/True/False). Which it is is decided at run time."""
    return not (isinstance(e, ast.Constant) and not isinstance(e.value, str))


def _is_number(e):
    if isinstance(e, ast.UnaryOp) and isinstance(e.op, (ast.USub, ast.UAdd, ast.Invert)):
        e = e.operand
    return isinstance(e, ast.Constant) and isinstance(e.value, (int, float, complex))


def _is_lifted(e):
    return (isinstance(e, ast.Call) and isinstance(e.func, ast.Name) and e.func.id == "__glift__"
            and len(e.args) == 2)


def _split_pipe(e):
    """The tail of a query: ``Y >> F >> G ...`` gives (Y, F, [G, ...]): F goes over
    the whole query, then G and the rest over what it gives; an inner query already
    lifted (``__glift__(__gmark__(), inner)``) gives (inner, None, [])."""
    rest = []
    while isinstance(e, ast.BinOp) and isinstance(e.op, ast.RShift) and _is_format(e.right):
        if not (isinstance(e.left, ast.BinOp) and isinstance(e.left.op, ast.RShift) and _is_format(e.left.right)):
            return e.left, e.right, rest
        rest.insert(0, e.right)
        e = e.left
    if _is_lifted(e):
        return e.args[1], None, []
    return None


class _LiftPipe(ast.NodeTransformer):
    """``dept == 'dept1' >> table`` means ``(dept == 'dept1') >> table``: a
    trailing ``>> format`` applies to the whole query, though Python's >> binds
    tighter than ==, and, or, not, & and |.

    Whether the value after >> is a format is only known at run time
    (``count = 3; 1 | 16 >> count`` is a shift), so the query becomes
    ``__glift__(__gmark__(), C[__ghole__(Y, F)])``: everything is evaluated in
    Python's order; the hole gives Y >> F when F is not a format, or Y (and
    notes F) when it is, and __glift__ then shows the whole value in F."""

    def _lift(self, node, sp, others):
        y, f, self._rest = sp
        if f is None:
            hole = y                               # an inner query, already lifted
        elif all(_is_number(o) for o in others + [y]):
            self._rest = []
            return None                            # 1 | 16 >> 2: plain numbers, a shift
        else:
            if isinstance(f, ast.Call):            # dept == 'dept1' >> collapse(show='hull'): as in a plain pipe
                f = ast.copy_location(ast.Call(func=ast.Name("__gchan__", ast.Load()), args=[f.func] + f.args,
                                               keywords=f.keywords), f)
            hole = _call("__ghole__", y, f)
        return hole

    def _wrap(self, node):
        out = ast.copy_location(_call("__glift__", _call("__gmark__"), node), node)
        for f in self._rest:                       # dept == 'd1' >> table >> collapse: the rest pipe what the first gives
            out = ast.copy_location(ast.BinOp(left=out, op=ast.RShift(), right=f), node)
        self._rest = []
        return out

    def visit_Compare(self, node):
        node = self.generic_visit(node)
        sp = _split_pipe(node.comparators[-1])
        if sp:
            hole = self._lift(node, sp, [node.left] + node.comparators[:-1])
            if hole is not None:
                node.comparators[-1] = hole
                return self._wrap(node)
        return node

    def visit_BoolOp(self, node):
        node = self.generic_visit(node)
        sp = _split_pipe(node.values[-1])
        if sp:
            hole = self._lift(node, sp, node.values[:-1])
            if hole is not None:
                node.values[-1] = hole
                return self._wrap(node)
        return node

    def visit_BinOp(self, node):
        node = self.generic_visit(node)
        if isinstance(node.op, (ast.BitAnd, ast.BitOr, ast.BitXor)):
            sp = _split_pipe(node.right)
            if sp:
                hole = self._lift(node, sp, [node.left])
                if hole is not None:
                    node.right = hole
                    return self._wrap(node)
        return node

    def visit_UnaryOp(self, node):
        node = self.generic_visit(node)
        if isinstance(node.op, ast.Not):
            sp = _split_pipe(node.operand)
            if sp:
                hole = self._lift(node, sp, [])
                if hole is not None:
                    node.operand = hole
                    return self._wrap(node)
        return node


class _Transformer(ast.NodeTransformer):
    def __init__(self, is_protected, interactive, imports=None):
        self.is_protected = is_protected or (lambda name: False)
        self.interactive = interactive
        self.imports = imports           # protected names an import takes over (filled in)
        self.loop_target = False
        self.scope = 0                 # >0 inside function/class/lambda bodies
        self.globals_stack = [set()]   # names declared `global` in the current function

    # ---- protected names -------------------------------------------------
    def _check_store(self, name, node):
        at_module = self.scope == 0 or name in self.globals_stack[-1]
        kind = self.is_protected(name) if at_module else None
        if kind and self.loop_target and kind == "node":
            return          # for n in g.nodes: is fine even with a node called n (for this cell)
        if kind:
            text = _WHAT.get(kind if isinstance(kind, str) else "", "'{n}' is a GUESS system name "
                             "(graph, node, field or color) and cannot be reassigned").format(n=name)
            err = ProtectedNameError(text)
            err.lineno = getattr(node, "lineno", None)
            err.offset = getattr(node, "col_offset", 0) + 1
            raise err

    def visit_Name(self, node):
        if isinstance(node.ctx, (ast.Store, ast.Del)):
            self._check_store(node.id, node)
        elif _is_marker(node):
            raise GythonSyntaxError("misplaced graph operator")
        return node

    def _enter_function(self, node):
        declared = set()
        for stmt in ast.walk(node):
            if isinstance(stmt, ast.Global):
                declared.update(stmt.names)
        self.globals_stack.append(declared)
        self.scope += 1

    def _leave_function(self):
        self.globals_stack.pop()
        self.scope -= 1

    def visit_FunctionDef(self, node):
        self._check_store(node.name, node)
        for d in node.decorator_list:
            self.visit(d)
        self.visit(node.args)
        self._enter_function(node)
        node.body = [self.visit(s) for s in node.body]
        node.body = _flatten_stmts(node.body)
        self._leave_function()
        return node

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_ClassDef(self, node):
        self._check_store(node.name, node)
        node.bases = [self.visit(b) for b in node.bases]
        node.decorator_list = [self.visit(d) for d in node.decorator_list]
        self.scope += 1
        self.globals_stack.append(set())
        node.body = _flatten_stmts([self.visit(s) for s in node.body])
        self.globals_stack.pop()
        self.scope -= 1
        return node

    def visit_Lambda(self, node):
        self.visit(node.args)
        self.scope += 1
        self.globals_stack.append(set())
        node.body = self.visit(node.body)
        self.globals_stack.pop()
        self.scope -= 1
        return node

    def _visit_comp(self, node):
        self.scope += 1
        self.globals_stack.append(set())
        node = self.generic_visit(node)
        self.globals_stack.pop()
        self.scope -= 1
        return node

    visit_ListComp = visit_SetComp = visit_DictComp = visit_GeneratorExp = _visit_comp

    def visit_alias(self, node):
        name = node.asname or node.name.split(".")[0]
        if name != "*":
            at_module = self.scope == 0 or name in self.globals_stack[-1]
            kind = self.is_protected(name) if at_module else None
            if kind and kind != "graph" and self.imports is not None:
                self.imports.add(name)       # an explicit import wins (the session says so)
            else:
                self._check_store(name, node)
        return node

    def visit_For(self, node):
        self.loop_target = True
        node.target = self.visit(node.target)
        self.loop_target = False
        node.iter = self.visit(node.iter)
        node.body = _flatten_stmts([self.visit(s) for s in node.body])
        node.orelse = _flatten_stmts([self.visit(s) for s in node.orelse])
        return node

    visit_AsyncFor = visit_For

    # ---- graph operators -----------------------------------------------
    def visit_Compare(self, node):
        node = self.generic_visit_compare(node)
        operands = [node.left] + list(node.comparators)
        ops = list(node.ops)
        if not any(_is_marker(o) for o in operands):
            return self._plain_compare(node)
        i = 0
        while i < len(ops):
            if i + 1 < len(operands) and _is_marker(operands[i + 1]):
                if not (i + 2 < len(operands) and isinstance(ops[i], ast.Is)
                        and isinstance(ops[i + 1], ast.Is)):
                    raise GythonSyntaxError("malformed graph operator expression")
                call = _call("__gop__", ast.Constant(MARKERS[operands[i + 1].id]),
                             operands[i], operands[i + 2])
                operands[i:i + 3] = [call]
                ops[i:i + 2] = []
                continue
            i += 1
        if len(operands) == 1:
            return ast.copy_location(operands[0], node)
        return ast.copy_location(ast.Compare(left=operands[0], ops=ops, comparators=operands[1:]), node)

    def _plain_compare(self, node):
        ops = node.ops
        if len(ops) == 1 and isinstance(ops[0], (ast.In, ast.NotIn)):
            return ast.copy_location(_call("__gin__", node.left, node.comparators[0],
                                           ast.Constant(isinstance(ops[0], ast.NotIn))), node)
        if len(ops) > 1 and _thunkable(*node.comparators):
            pairs = [ast.Tuple(elts=[ast.Constant(type(op).__name__), _thunk(c)], ctx=ast.Load())
                     for op, c in zip(ops, node.comparators)]
            return ast.copy_location(_call("__gchain__", node.left, *pairs), node)
        return node

    # ---- f-strings ------------------------------------------------------------
    def _field_read(self, expr):
        """``n.dept`` as an argument of print() or in an f-string: the value,
        remembering the element and field it was read from, so the printed
        value links to every element sharing it."""
        if isinstance(expr, ast.Attribute) and isinstance(expr.ctx, ast.Load) and not expr.attr.startswith("_"):
            return ast.copy_location(_call("__gfield__", self.visit(expr.value), ast.Constant(expr.attr)), expr)
        return self.visit(expr)

    # ---- model formulas (docs/MODEL_DSL_PLAN.md) ------------------------------------
    def _formula_call(self, node, spec):
        node.func = self.visit(node.func)
        kinds = {pos: kind for pos, kind in spec.values() if pos is not None}
        node.args = [self._formula(a, kinds[i]) if i in kinds and not isinstance(a, ast.Starred) else self.visit(a)
                     for i, a in enumerate(node.args)]
        for k in node.keywords:
            k.value = self._formula(k.value, spec[k.arg][1]) if k.arg in spec else self.visit(k.value)
        return node

    def _formula(self, e, kind):
        """e in term position: terms become __gterm__ calls; anything else is ordinary code."""
        from .formula import names, term_wrappers
        from .formula import undot
        e = undot(e, names(kind))
        if isinstance(e, ast.BinOp) and isinstance(e.op, (ast.Add, ast.Sub, ast.Mult, ast.Pow)):   # a*b, a:b
            return ast.copy_location(ast.BinOp(left=self._formula(e.left, kind), op=e.op,
                                               right=self._formula(e.right, kind)), e)
        if isinstance(e, ast.UnaryOp) and isinstance(e.op, ast.Invert):        # R's ~
            return self._formula(e.operand, kind)
        if isinstance(e, ast.List):                                            # Sum([edges, triangle]): formulas
            return ast.copy_location(ast.List([self._formula(x, kind) for x in e.elts], ast.Load()), e)
        if kind == "terms" and isinstance(e, ast.UnaryOp) and isinstance(e.op, ast.Not):     # F's filter
            return ast.copy_location(_call("__gcmp__", ast.Constant("not"), self._formula(e.operand, kind)), e)
        if kind == "terms" and isinstance(e, ast.Compare) and len(e.ops) == 1 and type(e.ops[0]) in _CMP:
            return ast.copy_location(_call("__gcmp__", ast.Constant(_CMP[type(e.ops[0])]),
                                           self._formula(e.left, kind), self.visit(e.comparators[0])), e)
        if isinstance(e, ast.Name) and isinstance(e.ctx, ast.Load) and not _is_marker(e):
            return ast.copy_location(_call("__gterm__", ast.Constant(kind), ast.Constant(e.id),
                                           _thunk(ast.Name(e.id, ast.Load())), ast.Constant(None)), e)
        from .formula import FORMULA_COMMANDS
        if not (isinstance(e, ast.Call) and isinstance(e.func, ast.Name)) or e.func.id in FORMULA_COMMANDS:
            return self.visit(e)                           # ordinary code; model(...) inside has its own rule
        name, src, known = e.func.id, ast.unparse(e), names(kind)
        inner = term_wrappers(kind).get(name, ())          # offset(term), B(terms), Dyads(fix=terms)
        sub = "saom" if kind == "saom" else "terms"        # creation(recip): a SAOM wrapper holds SAOM effects
        args = [self._formula(a, sub) if "*" in inner or i in inner else self._arg(a) if name in known
                else self.visit(a) for i, a in enumerate(e.args)]
        kws = []
        for k in e.keywords:
            if name in known and k.arg is not None:
                self._check_option(name, kind, k)
            v = (self._formula(k.value, sub) if k.arg in inner else self._arg(k.value) if name in known
                 else self.visit(k.value))
            kws.append(ast.keyword(arg=k.arg, value=v))
        call = _call("__gterm__", ast.Constant(kind), ast.Constant(name), _thunk(ast.Name(name, ast.Load())),
                     ast.Constant(src), *args)
        call.keywords = kws
        return ast.copy_location(call, e)

    def _arg(self, a):
        if isinstance(a, ast.Name) and isinstance(a.ctx, ast.Load) and not _is_marker(a):
            return ast.copy_location(_call("__garg__", ast.Constant(a.id), _thunk(ast.Name(a.id, ast.Load()))), a)
        names = sorted({n.id for n in ast.walk(a) if isinstance(n, ast.Name) and not _is_marker(n)})
        if isinstance(a, (ast.BinOp, ast.Compare, ast.UnaryOp, ast.BoolOp)) and names and _thunkable(a):
            # nodecov(wealth^2): an expression of fields is worked out node by node; of variables, it's code
            from .formula import strip_tilde        # R's ~ before a covariate expression is only a marker
            src = ast.unparse(strip_tilde(_copy(a)))
            if src != ast.unparse(a):                # a leading ~ asks for the model's reading, never the session's n
                return ast.copy_location(_call("__gexpr__", ast.Constant(src), ast.Constant(None)), a)
            pairs = [ast.Tuple(elts=[ast.Constant(n), _thunk(ast.Name(n, ast.Load()))], ctx=ast.Load()) for n in names]
            return ast.copy_location(_call("__gexpr__", ast.Constant(src), _thunk(self.visit(a)), *pairs), a)
        if isinstance(a, ast.List):                  # L(edges, [advice, friends]): each name as an argument
            return ast.copy_location(ast.List([self._arg(x) for x in a.elts], ast.Load()), a)
        return self.visit(a)

    def _check_option(self, name, kind, k):
        from .formula import term_wrappers
        from .ergm import term_options
        allowed = term_options(name, kind)
        if k.arg not in allowed and k.arg not in term_wrappers(kind).get(name, ()):
            err = GythonSyntaxError(f"{name} has no option {k.arg}=" + (f"; options: {', '.join(allowed)}"
                                                                         if allowed else "; it takes no options"))
            err.lineno, err.offset = getattr(k, "lineno", None), getattr(k, "col_offset", 0) + 1
            raise err

    def visit_Call(self, node):
        from .formula import FORMULA_COMMANDS
        spec = isinstance(node.func, ast.Name) and FORMULA_COMMANDS.get(node.func.id)
        if spec:
            return self._formula_call(node, spec)
        if isinstance(node.func, ast.Name) and node.func.id == "print":
            node.args = [self._field_read(a) for a in node.args]
            node.keywords = [self.visit(k) for k in node.keywords]
            return node
        return self.generic_visit(node)

    def visit_JoinedStr(self, node):
        parts = []
        for v in node.values:
            if isinstance(v, ast.FormattedValue):
                spec = self.visit(v.format_spec) if v.format_spec is not None else ast.Constant(None)
                parts.append(ast.Tuple(elts=[self._field_read(v.value), ast.Constant(v.conversion), spec],
                                       ctx=ast.Load()))
            else:
                parts.append(v)
        return ast.copy_location(_call("__gfstr__", *parts), node)

    # ---- and / or / not ----------------------------------------------------
    def _visit_test(self, expr):
        """The boolean skeleton of a test stays plain Python (``if s and t:``)."""
        if isinstance(expr, ast.BoolOp):
            expr.values = [self._visit_test(v) for v in expr.values]
            return expr
        if isinstance(expr, ast.UnaryOp) and isinstance(expr.op, ast.Not):
            expr.operand = self._visit_test(expr.operand)
            return expr
        return self.visit(expr)

    def visit_BoolOp(self, node):
        node.values = [self.visit(v) for v in node.values]
        if not _thunkable(*node.values[1:]):
            return node
        op = "and" if isinstance(node.op, ast.And) else "or"
        return ast.copy_location(_call("__gbool__", ast.Constant(op), node.values[0],
                                       *[_thunk(v) for v in node.values[1:]]), node)

    def visit_UnaryOp(self, node):
        node.operand = self.visit(node.operand)
        if isinstance(node.op, ast.Not):
            return ast.copy_location(_call("__gnot__", node.operand), node)
        if isinstance(node.op, ast.Invert):              # ~s: the complement too (numbers: Python's ~)
            return ast.copy_location(_call("__ginv__", node.operand), node)
        return node

    def visit_If(self, node):
        node.test = self._visit_test(node.test)
        node.body = _flatten_stmts([self.visit(s) for s in node.body])
        node.orelse = _flatten_stmts([self.visit(s) for s in node.orelse])
        return node

    visit_While = visit_If

    def visit_IfExp(self, node):
        node.test = self._visit_test(node.test)
        node.body = self.visit(node.body)
        node.orelse = self.visit(node.orelse)
        return node

    def visit_Assert(self, node):
        node.test = self._visit_test(node.test)
        if node.msg is not None:
            node.msg = self.visit(node.msg)
        return node

    def visit_comprehension(self, node):
        node.target = self.visit(node.target)
        node.iter = self.visit(node.iter)
        node.ifs = [self._visit_test(t) for t in node.ifs]
        return node

    def generic_visit_compare(self, node):
        node.left = self._visit_operand(node.left)
        node.comparators = [self._visit_operand(c) for c in node.comparators]
        return node

    def _visit_operand(self, n):
        return n if _is_marker(n) else self.visit(n)

    def visit_BinOp(self, node):
        node = self.generic_visit(node)
        if isinstance(node.op, ast.BitAnd):
            return ast.copy_location(_call("__gand__", node.left, node.right), node)
        if isinstance(node.op, ast.BitOr):
            return ast.copy_location(_call("__gor__", node.left, node.right), node)
        if isinstance(node.op, ast.Sub):
            return ast.copy_location(_call("__gsub__", node.left, node.right), node)
        if isinstance(node.op, ast.RShift):
            right = node.right
            if isinstance(right, ast.Call):        # x >> size(5, 40): options for a channel (channels.py)
                right = ast.copy_location(ast.Call(func=ast.Name("__gchan__", ast.Load()), args=[right.func] + right.args,
                                                   keywords=right.keywords), right)
            return ast.copy_location(_call("__gpipe__", node.left, right), node)
        return node

    # ---- attribute broadcast -------------------------------------------
    def visit_Attribute(self, node):
        node.value = self.visit(node.value)
        if isinstance(node.ctx, ast.Load):
            return ast.copy_location(_call("__ggetattr__", node.value, ast.Constant(node.attr)), node)
        return node

    def visit_Assign(self, node):
        node.value = self.visit(node.value)
        if not any(isinstance(t, ast.Attribute) for t in node.targets):
            node.targets = [self.visit(t) for t in node.targets]
            return node
        out = []
        if len(node.targets) == 1:
            value = node.value
        else:
            out.append(ast.Assign(targets=[ast.Name(id="__gtmp__", ctx=ast.Store())], value=node.value))
            value = ast.Name(id="__gtmp__", ctx=ast.Load())
        for t in node.targets:
            if isinstance(t, ast.Attribute):
                out.append(ast.Expr(_call("__gsetattr__", self.visit(t.value), ast.Constant(t.attr), value)))
            else:
                out.append(ast.Assign(targets=[self.visit(t)], value=value))
        for s in out:
            ast.copy_location(s, node)
        return out

    def visit_AugAssign(self, node):
        node.value = self.visit(node.value)
        if isinstance(node.target, ast.Attribute):
            op = type(node.op).__name__
            return ast.copy_location(ast.Expr(_call(
                "__gaugattr__", self.visit(node.target.value), ast.Constant(node.target.attr),
                ast.Constant(op), node.value)), node)
        if isinstance(node.op, ast.Sub) and isinstance(node.target, ast.Name):
            # s -= t means s = s - t, as `-` does (edges between node sets)
            target = self.visit(node.target)
            load = ast.Name(id=target.id, ctx=ast.Load())
            return ast.copy_location(ast.Assign(targets=[target], value=_call("__gisub__", load, node.value)), node)
        node.target = self.visit(node.target)
        return node

    # ---- statements -------------------------------------------------------
    def visit_Expr(self, node):
        value = node.value
        if isinstance(value, ast.Name):
            node.value = _call("__autocall__", value)
        else:
            node.value = self.visit(value)
        return node

    def visit_Module(self, node):
        body = []
        quiet = getattr(self, "quiet", set())
        for stmt in node.body:
            hush = stmt.end_lineno in quiet          # `a(); b();` hides both values
            new = self.visit(stmt)
            if self.interactive and isinstance(stmt, ast.Expr) and isinstance(new, ast.Expr) and not hush:
                v = new.value
                if (isinstance(v, ast.Call) and isinstance(v.func, ast.Name) and v.func.id == "__ggetattr__"
                        and len(v.args) == 2 and not v.keywords):
                    # v4.dept: shown linked to every element with the same value
                    new.value = _call("__display_attr__", *v.args)
                else:
                    origin = _origin(v)
                    new.value = (_call("__display__", v, ast.Constant(origin)) if origin
                                 else _call("__display__", v))
            body.extend(new if isinstance(new, list) else [new])
        node.body = body
        return node


def _origin(v):
    """The command a displayed value came from (louvainClusters() ->
    "louvainClusters"), so its output format can be chosen by command."""
    while isinstance(v, ast.Call) and isinstance(v.func, ast.Name) and v.func.id == "__gpipe__" and v.args:
        v = v.args[0]
    if isinstance(v, ast.Call) and isinstance(v.func, ast.Name):
        if v.func.id == "__autocall__" and v.args and isinstance(v.args[0], ast.Name):
            return v.args[0].id
        if not v.func.id.startswith("__"):
            return v.func.id
    return None


def _flatten_stmts(stmts):
    out = []
    for s in stmts:
        if isinstance(s, list):
            out.extend(s)
        elif s is not None:
            out.append(s)
    return out


def as_script(source):
    """A markdown cell (first line `%md`) as # comment lines, which run as nothing (and keep
    scripts made from the history running); other code unchanged."""
    if source.partition("\n")[0].strip() != "%md":
        return source
    return "\n".join("# " + line if line.strip() else "#" for line in source.split("\n"))


def transform(source, *, is_protected=None, interactive=True, filename="<console>", imports=None):
    source = as_script(source)
    rewritten = rewrite_tokens(source)
    tree = ast.parse(rewritten, filename=filename, mode="exec")
    tree = _LiftPipe().visit(tree)
    tr = _Transformer(is_protected, interactive, imports)
    tr.quiet = quiet_rows(source)
    tree = tr.visit(tree)
    hush(tree, tr.quiet)
    ast.fix_missing_locations(tree)
    return tree


def hush(tree, rows):
    """Run each simple statement on a row that ends in `;` (rows) inside `with __quiet__():`,
    so the commands it runs print no routine notes (model.note), also in a loop's body."""
    if not rows:
        return
    for node in ast.walk(tree):
        for field in ("body", "orelse", "finalbody"):
            stmts = getattr(node, field, None)
            if not isinstance(stmts, list):
                continue
            for i, s in enumerate(stmts):
                if (isinstance(s, ast.stmt) and not hasattr(s, "body") and s.end_lineno in rows
                        and any(isinstance(n, ast.Call) for n in ast.walk(s))):
                    stmts[i] = ast.copy_location(
                        ast.With(items=[ast.withitem(context_expr=_call("__quiet__"))], body=[s]), s)


def compile_gython(source, *, is_protected=None, interactive=True, filename="<console>", names=None,
                   imports=None, markers=False):
    """Compile Gython to a code object. If `names` is a set, the bare names the
    code reads are added to it (so computed fields can be prepared first). If
    `imports` is a set, protected names that the code imports are added to it
    (and allowed); otherwise importing one is an error. markers: put __at__(line)
    calls in for the console's progress ring (see add_markers)."""
    tree = transform(source, is_protected=is_protected, interactive=interactive, filename=filename,
                     imports=imports)
    if names is not None:
        read = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
        names.update(read - _module_stores(tree))     # hits = State(): the code's own variable, not a field
    if markers:
        add_markers(tree, lambda name: is_protected is not None and is_protected(name) == "command")
    return compile(tree, filename, "exec")


def _marker(stmt, *args):
    """__at__(line, ...) with the statement's own line, so tracebacks and line numbers don't change."""
    call = ast.Expr(_call("__at__", ast.Constant(stmt.lineno), *map(ast.Constant, args)))
    for n in ast.walk(call):
        n.lineno = n.end_lineno = stmt.lineno
        n.col_offset = n.end_col_offset = stmt.col_offset
    return call


def add_markers(tree, is_command):
    """__at__(k) before each top-level statement (k: its first line), and __at__(k, 1)
    before the statements that use a GUESS command in a top-level loop's body of two or
    more statements. Commands take far longer than the marker; a one-statement body is the
    loop's own line, and plain Python (x = abs(i)) gets none, so tight loops stay as fast."""
    body = []
    for stmt in tree.body:
        if isinstance(stmt, ast.ImportFrom) and stmt.module == "__future__":
            body.append(stmt)               # must come first
            continue
        if isinstance(stmt, (ast.For, ast.While)) and len(stmt.body) > 1:
            inner = []
            for s in stmt.body:
                if any(isinstance(n, ast.Name) and is_command(n.id) for n in ast.walk(s)):
                    inner.append(_marker(s, 1))
                inner.append(s)
            stmt.body = inner
        body += [_marker(stmt), stmt]
    tree.body = body


def _module_stores(tree):
    """Names the code assigns at module level (outside functions and classes)."""
    out = set()

    def walk(node):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)):
                continue
            if isinstance(child, ast.Name) and isinstance(child.ctx, ast.Store):
                out.add(child.id)
            walk(child)
    walk(tree)
    return out


def to_python(source, **kw):
    """Debug helper: show the Python 3 the Gython source compiles to."""
    return ast.unparse(transform(source, **kw))
