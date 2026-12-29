"""Model formulas as objects (docs/MODEL_DSL_PLAN.md): a Term (name, args,
keywords) and a Formula (terms joined by + and -). ergm("edges + nodematch(club)")
and ergm(edges + nodematch(club)) give the same Formula: strings are read by
ergm.read_formula into these objects, and the compiler turns a model call's
formula argument into calls of gterm below (term position: the term; argument
position: ordinary code, so nodematch(degree) is the degree field)."""
import builtins
import math

from .model import Field, GuessError

# command name -> {argument name: (position or None, "terms" or "constraints")}; set by takes_formula
FORMULA_COMMANDS = {}

TERGM_OPS = ("Form", "Persist", "Diss", "Cross", "Change")      # tergm's operators: their argument is a formula
FILTER_OPS = ("==", "!=", "<", ">", "<=", ">=", "not")          # F(term, filter): a term compared with a number


def takes_formula(**spec):
    """Marks a command's arguments that hold a model formula, e.g.
    @takes_formula(formula="terms", constraints="constraints"); the compiler reads
    them from here, so a call's formula arguments are scoped as formulas."""
    def mark(fn):
        import inspect
        params = list(inspect.signature(fn).parameters)
        fn.formula_args = {a: (params.index(a) if a in params else None, kind) for a, kind in spec.items()}
        FORMULA_COMMANDS[fn.__name__] = fn.formula_args
        return fn
    return mark


def names(kind="terms"):
    """The term names a formula of this kind knows (and the wrappers offset, B, Dyads)."""
    from . import ergm
    if kind == "saom":                          # saom(...): RSiena's effects, a catalogue of their own
        from .saom import EFFECT_DOCS
        return EFFECT_DOCS
    if kind == "latent":                        # ergmm: ergm's terms and the latent ones
        from .ergmm import LATENT_DOCS
        return {**ergm.TERM_DOCS, **LATENT_DOCS}
    if kind == "btergm":                        # btergm: ergm's terms and its temporal ones
        from .btergm import BTERGM_DOCS
        return {**ergm.TERM_DOCS, **BTERGM_DOCS}
    return ergm.CONSTRAINT_DOCS if kind == "constraints" else ergm.TERM_DOCS


def term_wrappers(kind="terms"):
    """Terms whose arguments are formulas: name -> which ("*" the positional ones, a number one of them)."""
    if kind == "constraints":
        return {"Dyads": ("*", "fix", "vary")}
    if kind == "saom":
        return {"fix": (0,), "test": (0,), "timeDummy": (0,), "creation": ("*",), "maintenance": ("*",), "rate": ("*",), "Behaviour": (1,), "Network": (1,)}
    return {"offset": ("*",), "B": ("*", "form"), "F": ("*",), "S": (0,), "Symmetrize": (0,), "Sum": (0,), "Prod": (0,), "L": (0,), "N": (0,),
            **{op: ("*",) for op in TERGM_OPS}}


class Ref(str):
    """A bare name in a formula (a field, a variable, a stored graph): written without quotes."""
    __slots__ = ()

    def __repr__(self):
        return str(self)


class Expr(Ref):
    """An expression of node fields as a term's argument, statnet's nodecov(~wealth^2) or
    S(edges, group == "Turks"): worked out node by node when the model runs (^ is a power)."""
    __slots__ = ()


def strip_tilde(node):
    """node (an ast expression, changed in place) without R's ~ in front: the ~ on its leftmost
    operand, nodecov(~wealth^2); an inner one stays, layer logic's advice & ~friends (not)."""
    import ast
    while isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Invert):
        node = node.operand
    cur = node
    while True:
        attr = "left" if isinstance(cur, (ast.BinOp, ast.Compare)) else None
        if attr is None:
            return node
        while isinstance(getattr(cur, attr), ast.UnaryOp) and isinstance(getattr(cur, attr).op, ast.Invert):
            setattr(cur, attr, getattr(cur, attr).operand)
        cur = getattr(cur, attr)


def undot(node, known):
    """node (an ast term, changed in place) with a dotted term name (ergm.rank's
    rank.deference, which Python reads as an attribute) as one name."""
    import ast

    def dotted(x):
        if isinstance(x, ast.Name):
            return x.id
        base = isinstance(x, ast.Attribute) and dotted(x.value)
        return f"{base}.{x.attr}" if base else None
    if isinstance(node, ast.Attribute) and dotted(node) in known:
        return ast.copy_location(ast.Name(dotted(node), ast.Load()), node)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and dotted(node.func) in known:
        node.func = ast.copy_location(ast.Name(dotted(node.func), ast.Load()), node.func)
    return node


_WORDS = {"true": True, "false": False, "True": True, "False": False, "inf": math.inf, "Inf": math.inf}


def _norm(v):
    if isinstance(v, Field):
        return Ref(v.name)
    if isinstance(v, Ref):
        return _WORDS.get(v, v)
    if isinstance(v, (list, tuple)):
        return [_norm(x) for x in v]
    return v


def _fmt(v):
    """v as a formula writes it, or None when it can't be written (a matrix, say)."""
    if isinstance(v, Ref) or isinstance(v, (Term, Formula)):
        return repr(v)
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float, str)) or v is None:
        return f'"{v}"' if isinstance(v, str) and '"' not in v and "\\" not in v else repr(v)
    if isinstance(v, list):
        parts = [_fmt(x) for x in v]
        return None if None in parts else "[" + ", ".join(parts) + "]"
    return None


class Term:
    """One term of a model formula: ergm.gwesp is the term, ergm.gwesp(0.5) the term with its decay."""

    def __init__(self, name, args=(), kw=None, src=None):
        self.name, self.args, self.kw = name, [_norm(a) for a in args], {k: _norm(v) for k, v in (kw or {}).items()}
        self.src = src          # the code it was written as, for arguments that can't be written back

    kind = None             # "saom" for saom.<effect>; else an ERGM term or constraint

    def __call__(self, *args, **kw):
        if self.args or self.kw:
            raise GuessError(f"{self!r} already has its arguments")
        return checked(Term(self.name, args, kw), self.kind or ("terms" if self.name in names("terms") else "constraints"))

    def __repr__(self):
        if self.name == ":":
            return ":".join(map(repr, self.args))
        if self.name == "not":
            return f"not {self.args[0]!r}"
        if self.name in FILTER_OPS:
            return f"{self.args[0]!r} {self.name} {_fmt(self.args[1])}"
        parts = [_fmt(a) for a in self.args] + [None if _fmt(v) is None else f"{k}={_fmt(v)}" for k, v in self.kw.items()]
        if None in parts:
            return self.src or f"{self.name}(...)"
        return f"{self.name}({', '.join(parts)})" if parts else self.name

    def __eq__(self, other):
        return isinstance(other, Term) and repr(self) == repr(other)

    def __hash__(self):
        return hash(repr(self))

    def __add__(self, other):
        return Formula([self]) + other

    def __radd__(self, other):
        return as_formula(other) + Formula([self])

    def __sub__(self, other):
        return Formula([self]) - other

    def __mul__(self, other):
        return Formula([self]) * other

    def __pow__(self, other):                   # a:b (the compiler and the string reader write : as **)
        return Formula([self]) ** other


class Formula:
    """Terms joined by +: ergm(f.model + nodecov(age)) adds one, f.model - mutual drops one
    (as R's update()). Prints as the formula string, which reads back the same."""

    def __init__(self, terms):
        self.terms = list(terms)

    def __add__(self, other):
        return Formula(self.terms + as_formula(other).terms)

    def __radd__(self, other):
        return as_formula(other) + self

    def __sub__(self, other):
        drop = as_formula(other).terms
        for t in drop:
            if t not in self.terms:
                raise GuessError(f"{t!r} isn't a term of {self!r} (terms are joined with +; - drops one)")
        return Formula([t for t in self.terms if t not in drop])

    def __pow__(self, other):
        """statnet's a:b, the interaction (one term for each pair)."""
        return Formula([Term(":", [a, b]) for a in self.terms for b in as_formula(other).terms])

    def __mul__(self, other):
        """statnet's a*b: a + b + a:b."""
        return self + other + self ** other

    def __eq__(self, other):
        return isinstance(other, Formula) and self.terms == other.terms

    __hash__ = None

    def __iter__(self):
        return iter(self.terms)

    def __len__(self):
        return len(self.terms)

    def __repr__(self):
        return " + ".join(map(repr, self.terms))


def as_formula(x):
    """A Formula from a Formula, a Term or a formula string."""
    if isinstance(x, Formula):
        return x
    if isinstance(x, Term):
        return Formula([x])
    if isinstance(x, str):
        from .ergm import read_formula
        return read_formula(x)
    raise GuessError(f"a model is a formula, e.g. edges + nodematch(dept) + gwesp(0.5), not {type(x).__name__}")


def _close(name, known):
    import difflib
    near = difflib.get_close_matches(name, list(known), n=1)
    return f"; did you mean {near[0]}?" if near else ""


# an ERGM term and the SAOM effect nearest to it, for the error when one is written in the other's model
ERGM_TO_SAOM = {"mutual": "recip", "edges": "outdegree", "density": "outdegree", "ttriple": "transTrip",
                "triangle": "transTrip", "transitive": "transTrip", "ctriple": "cycle3", "transitiveties": "transTies",
                "cyclicalties": "cycle3", "gwesp": "gwespFF", "nodematch": "sameX", "nodeocov": "egoX",
                "nodeicov": "altX", "absdiff": "simX", "edgecov": "X", "dyadcov": "X", "gwidegree": "inPop",
                "gwodegree": "outAct", "offset": "fix"}
SAOM_TO_ERGM = {"recip": "mutual", "outdegree": "edges", "transTrip": "ttriple", "cycle3": "ctriple",
                "transTies": "transitiveties", "gwespFF": 'gwesp(type="OTP")', "sameX": "nodematch",
                "egoX": "nodeocov", "altX": "nodeicov", "simX": "absdiff", "X": "edgecov", "fix": "offset"}


def unknown(name, kind):
    """The error for a name that isn't a term of this kind of model (an ERGM term in a SAOM, or the reverse)."""
    if kind == "saom" and name in names("terms"):
        use = ERGM_TO_SAOM.get(name)
        return GuessError(f"{name} is an ERGM term; " + (f"in a SAOM use {use}" if use else
                          "a SAOM takes RSiena's effects (outdegree, recip, transTrip, ...)"))
    if kind != "saom" and name in names("saom"):
        use = SAOM_TO_ERGM.get(name)
        return GuessError(f"{name} is a SAOM effect (saom(...)); " + (f"in an ERGM use {use}" if use else
                          "it has no ERGM term of the same meaning"))
    what = {"constraints": "constraint", "saom": "SAOM effect"}.get(kind, "term")
    return GuessError(f"unknown {what} {name!r}" + _close(name, names(kind)))


def checked(term, kind):
    """The term, after checking its name and keyword options (fields are checked when the model runs)."""
    from . import ergm
    known = names(kind)
    if term.name not in known:
        raise unknown(term.name, kind)
    allowed = ergm.term_options(term.name, kind)
    for k in term.kw:
        if allowed is not None and k not in allowed:
            raise GuessError(f"{term.name} has no option {k}=" + (f"; options: {', '.join(allowed)}" if allowed
                                                                   else "; it takes no options"))
    return term


_NOTED = set()      # shortcut: once per process, not per session; move to the session if notes must repeat


def gterm(kind, name, value, src, *args, **kw):
    """A name or call in term position of a model call (the compiler writes these).
    value() gives what the name means outside the model, or raises NameError; src is
    the call's code (None for a bare name)."""
    known = names(kind)
    try:
        v = value()
    except NameError:
        v = None
    if name in known:
        if src is None and isinstance(v, (Formula, Term)):
            return v                                     # base = model(edges); ergm(base + mutual)
        if v is not None and name not in _NOTED and getattr(builtins, name, None) is not v:
            _NOTED.add(name)
            what = (f"the command {name}()" if callable(v) and getattr(v, "_guess_command", False)
                    else f"the field {name}" if isinstance(v, Field) else f"your {name}")
            role = {"constraints": "constraint", "saom": "SAOM effect"}.get(kind, "ERGM term")
            print(f"note: inside a model {name} is the {role} {name}, not {what} (which it stays everywhere else)")
        if name in term_wrappers(kind) or src is not None:
            return checked(Term(name, args, kw, src), kind)
        return checked(Term(name), kind)
    if v is None or (kind == "saom" and name in names("terms") and not isinstance(v, (Formula, Term))):
        raise unknown(name, kind)
    return v(*args, **kw) if src is not None else v       # a variable (a formula, a fit) or a function giving one


def garg(name, value):
    """A bare name as a term's argument: its value (a field, a variable), or the name itself
    when nothing has it (another graph's name, type=OTP), as in a formula string."""
    try:
        return value()
    except NameError:
        return Ref(name)


def gcmp(op, term, value=None):
    """A comparison in term position (the compiler writes these), F's filter:
    nodefactor(group) == 2, not nodematch(group)."""
    if isinstance(term, Formula) and len(term) == 1:
        term = term.terms[0]
    if not isinstance(term, Term):
        raise GuessError(f"a filter compares one term with a number, e.g. F(edges, absdiff(grade) < 1), not {term!r}")
    return Term(op, [term] if op == "not" else [term, value])


def gexpr(src, value, *names):
    """An expression as a term's argument (the compiler writes these): an Expr when it reads
    a node field (or a name nothing has), as nodecov(wealth^2); otherwise its value. No value: R's ~ was
    written, always an Expr."""
    if value is None:
        return Expr(src)
    for name, get in names:
        try:
            v = get()
        except NameError:
            return Expr(src)
        if isinstance(v, Field):
            return Expr(src)
    return value()
