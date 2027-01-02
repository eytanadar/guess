"""The last console cell's editable values ("live values").

spots(session, code) lists the values in a cell that the console can offer a
widget for: colors (a picker), numbers (a slider), strings and field names with
known alternatives (a list), true/false (a toggle), and comparison and edge
operators (a list). Each spot is {from, to, kind, text, ...} with character
offsets into `code`. The widget's bounds come from where the value sits:

    (freq < 100)              a field's smallest and largest value
    (freq < 100).size = 3     a range for the property (PROP_RANGES)
    kCore(3), beta=0.3        Session.value_ranges, else a guess from the default
    dept == 'dept4'           the field's values
    style='fan'               Session.choices (as completion uses)
    colorize(freq)            the other fields of the same kind
"""
import ast
import heapq
import inspect
import io
import keyword
import math
import tokenize

from . import channels

COMPARE = ["<", "<=", ">", ">=", "==", "!="]
EQUALITY = ["==", "!="]                  # for text: dept == 'dept4'
EDGE_OPS = ["->", "<-", "<->", "-", "?"]     # - : undirected edges between (v1 - v2)
PIPES = [">>", ">/>"]                     # dept >> color, dept >/> color (reset)
# property -> (low, high) for `x.prop = number`
PROP_RANGES = {"size": (1, 50), "width": (0.5, 20), "height": (1, 100), "labelsize": (4, 48),
               "strokewidth": (0, 10), "arc": (-1, 1), "x": (-1000, 1000), "y": (-1000, 1000)}
# words that end live editing: re-running them repeats something undo can't take back
_ONCE = {"setApiKey", "every", "everyPaced", "after", "streamFrom", "undo", "redo", "download", "sql",
         "playMessages", "demo", "newGraph", "switchGraph", "log", "stopLog", "ask", "writeToNeo4j", "neo4jLogin"}
_ONCE_PREFIX = ("save", "export", "makeFrom", "load", "import", "startMovie", "stopMovie")
_SKIP_FIELDS = {"name", "image", "node1", "node2"}


def _prop_choices():
    from .model import ARROWHEADS, LABEL_POSITIONS, LINE_STYLES, STYLE_NAMES
    first = {}
    for name, v in STYLE_NAMES.items():
        first.setdefault(v, name)
    return {"style": list(first.values()), "linestyle": list(LINE_STYLES),
            "arrowhead": list(ARROWHEADS), "labelpos": list(LABEL_POSITIONS)}


def replayable(code):
    """False if re-running the code would repeat an effect undo doesn't reverse."""
    try:
        toks = list(tokenize.generate_tokens(io.StringIO(code).readline))
    except (tokenize.TokenError, SyntaxError, IndentationError):
        return False
    return not any(t.type == tokenize.NAME and (t.string in _ONCE or t.string.startswith(_ONCE_PREFIX))
                   for t in toks)


def spots(session, code, more_args=True):
    try:
        toks = [t for t in tokenize.generate_tokens(io.StringIO(code).readline)
                if t.type not in (tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT,
                                  tokenize.DEDENT, tokenize.ENDMARKER)]
    except (tokenize.TokenError, SyntaxError, IndentationError):
        return []
    starts = [0]
    for line in code.splitlines(keepends=True):
        starts.append(starts[-1] + len(line))
    off = lambda rc: starts[rc[0] - 1] + rc[1]   # noqa: E731
    out, more = [], []                      # the `…` spots go last
    i, n = 0, len(toks)
    s = lambda k: toks[k].string if 0 <= k < n else None   # noqa: E731
    while i < n:
        t = toks[i]
        a, b = off(t.start), off(t.end)
        # +> <+ <+> /> </ </> change the graph: no widget on their < or > (as the compiler reads them)
        adj = lambda k: k < n and toks[k].start == toks[k - 1].end   # noqa: E731
        # field >> channel and field >/> channel: switch between showing and resetting
        reset = t.string == ">" and s(i + 1) == "/" and adj(i + 1) and s(i + 2) == ">" and adj(i + 2)
        if reset or t.string == ">>":
            j = i + (3 if reset else 1)
            if j < n and toks[j].type == tokenize.NAME and (toks[j].string in channels.NAMES or toks[j].string in channels.FIELD_CHANNELS):
                out.append(_choice(a, off(toks[j - 1].end), ">/>" if reset else ">>", PIPES, "op"))
            i = j
            continue
        if t.string in "+/" and s(i + 1) == ">" and adj(i + 1):
            i += 2
            continue
        if t.string == "<" and s(i + 1) in ("+", "/") and adj(i + 1) and \
                (s(i + 2) == ">" and adj(i + 2) or not (i + 2 < n and toks[i + 2].type == tokenize.NUMBER)):
            i += 3 if s(i + 2) == ">" and adj(i + 2) else 2
            continue
        # edge operators: ->, <-, <->, ? (as the compiler reads them)
        if t.string == "<" and i + 1 < n and toks[i + 1].start == t.end and s(i + 1) in ("->", "-") \
                and not (s(i + 1) == "-" and i + 2 < n and toks[i + 2].type == tokenize.NUMBER):
            out.append(_choice(a, off(toks[i + 1].end), "<" + toks[i + 1].string, EDGE_OPS, "op"))
            i += 2
            continue
        if t.string in ("->", "?") and not code[starts[t.start[0] - 1]:].lstrip().startswith("def "):
            out.append(_choice(a, b, t.string, EDGE_OPS, "op"))
        elif t.string == "-" and 0 < i < n - 1 and _group_end(session, toks[i - 1]) and _group_start(session, toks[i + 1]):
            out.append(_choice(a, b, "-", EDGE_OPS, "op"))
        elif t.type == tokenize.OP and t.string in COMPARE:
            sides = [toks[k] for k in (i - 1, i + 1) if 0 <= k < n]
            out.append(_choice(a, b, t.string, EQUALITY if any(_categorical(session, x) for x in sides) else COMPARE, "op"))
        elif t.type == tokenize.NUMBER:
            neg = s(i - 1) == "-" and not _ends_operand(toks[i - 2] if i >= 2 else None)
            if neg:
                a = off(toks[i - 1].start)
            sp = _number(session, code, toks, i, a, b)
            if sp:
                out.append(sp)
        elif t.type == tokenize.STRING:
            sp = _string(session, code, toks, i, a, b)
            if sp:
                out.append(sp)
        elif t.type == tokenize.NAME:
            sp = _name(session, code, toks, i, a, b)
            if sp:
                out.append(sp)
            piped = s(i - 1) == ">>" or (s(i - 1) == "." and s(i - 2) in ("Node", "Edge") and s(i - 3) == ">>")
            if more_args and s(i + 1) == "(" and (s(i - 1) != "." or piped):
                sp = _more(session, toks, i, off, code, piped)
                if sp:
                    more.append(sp)
        i += 1
    return out + more


def _gython(v):
    """A default as Gython source, or None when it has no literal form."""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, str):
        return '"' + v + '"' if '"' not in v and "\\" not in v and "\n" not in v else repr(v)
    t = repr(v)
    try:
        return t if ast.literal_eval(t) == v else None
    except (ValueError, SyntaxError):
        return None


def _args(toks, i, off, code):
    """The arguments of the call whose name is toks[i]: (from, to, texts, given,
    npos, pos), or None if it isn't closed or spreads *args/**kwargs. pos: per
    argument (start, end, keyword name or None, where its value starts)."""
    depth, k, pieces, start = 0, i + 2, [], i + 2   # pieces: (first token, last token) of each argument
    while k < len(toks):
        t = toks[k].string
        if t in "([{" and toks[k].type == tokenize.OP:
            depth += 1
        elif t in ")]}" and toks[k].type == tokenize.OP:
            if depth == 0:
                break
            depth -= 1
        elif t == "," and depth == 0:
            pieces.append((start, k - 1))
            start = k + 1
        k += 1
    if k >= len(toks):
        return None
    if start <= k - 1:
        pieces.append((start, k - 1))
    a, b = off(toks[i + 1].end), off(toks[k].start)
    texts = [code[off(toks[x].start):off(toks[y].end)] for x, y in pieces]
    given, npos, pos = {}, 0, []
    for (x, y), text in zip(pieces, texts):
        if toks[x].string in ("*", "**"):
            return None
        if toks[x].type == tokenize.NAME and x + 1 < len(toks) and toks[x + 1].string == "=":
            given[toks[x].string] = text
            pos.append((off(toks[x].start), off(toks[y].end), toks[x].string,
                        off(toks[x + 2].start) if x + 2 <= y else off(toks[y].end)))
        else:
            npos += 1
            pos.append((off(toks[x].start), off(toks[y].end), None, off(toks[x].start)))
    return a, b, texts, given, npos, pos


# what a channel's option starts at when picked from its `…` (most have no default:
# the field decides), as Gython; the live values then change it
_CHANNEL_START = {
    "color": {"start": "white", "middle": "yellow", "end": "red", "palette": '"plasma_mid"',
              "transform": '"linear"', "midpoint": "0"},
    "size": {"start": "5", "end": "40", "transform": '"linear"'},
    "labelsize": {"start": "0.8", "end": "2.0", "transform": '"linear"'},
    "shape": {"levels": "5", "transform": '"linear"'},
    **{z: {"start": "4.0", "end": "0.0", "transform": '"linear"'} for z in ("labelzoom", "minzoom", "maxzoom")},
}
_CHANNEL_DESC = {"start": "the setting for the lowest value", "middle": "the color for the middle value",
                 "end": "the setting for the highest value", "palette": "a named color scale",
                 "transform": "how values map to the range (linear, log, sqrt, rank)",
                 "midpoint": "the value that gets the middle color", "levels": "how many shapes",
                 "legend": "show a legend", "title": "the legend's title",
                 "bins": "show the values in this many bins", "binning": "how bins= splits the values"}


def _more_channel(session, toks, i, off, code):
    """The `…` in ``x >> color(…)``: the channel's options not given, each at a
    starting value (channels have no fixed defaults; the field decides)."""
    from . import channels
    name = toks[i].string
    obj = session.ns.get(name)
    ch = channels.as_channel(obj) if obj is not None else None
    if ch is None and obj is None and name in channels.NAMES:
        ch = channels.Channel(name)
    if ch is None or isinstance(ch, channels._NotChannel) or ch.name not in _CHANNEL_START:
        return None
    got = _args(toks, i, off, code)
    if got is None:
        return None
    a, b, _, given, npos, pos = got
    order = ("start", "end", "middle") if ch.name == "color" and npos == 2 else channels.OPTIONS[ch.name]
    shown = set(order[:npos]) | set(given)
    start = dict(_CHANNEL_START[ch.name])
    if ch.name not in channels.ZOOM_LIMITS:
        start.update({"legend": "false", "title": '"Legend"', "bins": "5", "binning": '"quantile"'})
    hidden = [(n, v) for n, v in start.items() if n not in shown]
    if "bins" not in shown:
        hidden = [(n, v) for n, v in hidden if n != "binning"]   # binning= goes with bins=
    if not hidden and not given:
        return None
    inner = code[a:b].strip()
    join = lambda extra: ", ".join(([inner] if inner else []) + extra)   # noqa: E731
    order = [(n, v) for n, v in start.items() if n in given or (n, v) in hidden]
    order += [(n, "") for n in given if n not in start]
    descs = {n: _CHANNEL_DESC.get(n, "") for n, _ in order}
    # options that only work together: adding one adds the other (start= needs end=)
    pairs = {"start": ["end"], "end": ["start"], "middle": ["start", "end"]}
    return {"from": a, "to": b, "kind": "more", "text": code[a:b],
            "options": [join([f"{n}={v}"]) for n, v in hidden],
            "labels": [f"{n} = {v}" for n, v in hidden],
            "descs": [descs[n] for n, _ in hidden], "pairs": pairs,
            **_rows(session, code, a, b, pos, order, descs)}


def _more(session, toks, i, off, code, piped=False):
    """The `…` inside a command's parentheses: a list of the arguments not given,
    each with its default, as new texts for everything between the parentheses
    (one argument, all of them, or the given ones without those at their default).
    After >>, the piped value is the first argument, or the call is a channel."""
    from . import channels, docargs
    name = toks[i].string
    fn = session.system.get(name)
    if piped and name in channels.BY_COMMAND and (not fn or fn[1] != "command"):
        fn = (session.ns.get(channels.BY_COMMAND[name]), "command")   # dept >> border(…) is borderBy(dept, …)
    if not fn or fn[1] != "command" or not callable(fn[0]):
        return _more_channel(session, toks, i, off, code) if piped else None
    fn = fn[0]
    try:
        params = list(inspect.signature(fn).parameters.values())
    except (TypeError, ValueError):
        return None
    got = _args(toks, i, off, code)
    if got is None:
        return None
    a, b, texts, given, npos, pos = got
    npos += piped
    named = [p for p in params if p.kind in (p.POSITIONAL_OR_KEYWORD, p.KEYWORD_ONLY)]
    if any(p.kind == p.VAR_POSITIONAL for p in params[:npos + 1]):
        return None
    shown = {p.name for p in named[:npos]} | set(given)
    _, docs, _ = docargs.split(inspect.getdoc(fn) or "")
    docs = dict(docs)
    hidden = []
    for p in named:
        if p.name in shown or p.default is inspect.Parameter.empty:
            continue
        v = _gython(p.default)
        if v is not None:
            hidden.append((p.name, v))
    at_default = [n for n, text in given.items() if (p := next((q for q in named if q.name == n), None))
                  and p.default is not inspect.Parameter.empty and _same(text.split("=", 1)[1], p.default)]
    if not hidden and not given:
        return None
    inner = code[a:b].strip()
    join = lambda extra: ", ".join(([inner] if inner else []) + extra)   # noqa: E731
    options, labels, descs = [], [], []
    for n, v in hidden:
        options.append(join([f"{n}={v}"]))
        labels.append(f"{n} = {v}")
        descs.append(docs.get(n, "").split("\n")[0])
    if len(hidden) > 1:
        options.append(join([f"{n}={v}" for n, v in hidden]))
        labels.append("all of them")
        descs.append("")
    if at_default:
        keep = [t for t in texts if not any(t.startswith(n) and t[len(n):].lstrip().startswith("=") for n in at_default)]
        options.append(", ".join(keep))
        labels.append("hide defaults")
        descs.append("remove " + ", ".join(at_default))
    order = [(p.name, dict(hidden).get(p.name, "")) for p in named if p.name in given or p.name in dict(hidden)]
    return {"from": a, "to": b, "kind": "more", "text": code[a:b], "options": options,
            "labels": labels, "descs": descs,
            **_rows(session, code, a, b, pos, order, {n: docs.get(n, "").split("\n")[0] for n, _ in order})}


def _rows(session, code, a, b, pos, order, descs):
    """The `…` panel's rows: each argument in `order` ((name, default as code))
    that is given by keyword (its current value) or left out (its default),
    with the widget its value gets (the value's own spot, positions relative to
    the value; None: a plain box). `at`: where a new argument goes."""
    at = a + len(code[a:b].rstrip())
    sep = ", " if code[a:b].strip() else ""
    have = {n: (v0, e) for (_s, e, n, v0) in pos if n}
    live = None
    rows = []
    for n, v in order:
        if n in have:                     # given: its value as written, and that value's widget
            v0, e = have[n]
            v = code[v0:e]
            if live is None:
                live = spots(session, code, more_args=False)
            sp = next((p for p in live if p["from"] == v0 and p["to"] == e), None)
        else:                             # left out: the widget it would get once written in
            start = at + len(sep) + len(n) + 1
            sp = next((p for p in spots(session, code[:at] + sep + n + "=" + v + code[at:], more_args=False)
                       if p["from"] == start and p["to"] == start + len(v)), None)
        if sp is not None:
            sp = {**sp, "from": 0, "to": len(v)}
        rows.append({"name": n, "text": v, "desc": descs.get(n, ""), "spot": sp, "given": n in have})
    return {"at": at, "sep": sep, "args": rows}


def set_arg(session, code, at, name, value):
    """`code` with keyword argument `name` of the call whose parentheses open
    at `at` set to `value` (code text; added after the others when missing), or
    removed when value is None (the `…` panel's edits)."""
    toks = [t for t in tokenize.generate_tokens(io.StringIO(code).readline)
            if t.type not in (tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT,
                              tokenize.DEDENT, tokenize.ENDMARKER)]
    starts = [0]
    for line in code.splitlines(keepends=True):
        starts.append(starts[-1] + len(line))
    off = lambda rc: starts[rc[0] - 1] + rc[1]   # noqa: E731
    i = next((k for k in range(len(toks) - 1) if toks[k + 1].string == "(" and off(toks[k + 1].end) == at), None)
    got = _args(toks, i, off, code) if i is not None else None
    if got is None:
        return code
    a, b, _, _, _, pos = got
    k = next((k for k, p in enumerate(pos) if p[2] == name), None)
    if k is None:
        if value is None:
            return code
        end = a + len(code[a:b].rstrip())
        return code[:end] + (", " if code[a:b].strip() else "") + f"{name}={value}" + code[end:]
    s0, e, _, v0 = pos[k]
    if value is not None:
        return code[:v0] + value + code[e:]
    if k > 0:                             # ", name=value" after the one before it
        return code[:pos[k - 1][1]] + code[e:]
    if len(pos) > 1:                      # the first: up to the next one
        return code[:s0] + code[pos[1][0]:]
    return code[:a] + code[b:]


def _same(text, default):
    t = text.strip()
    t = {"true": "True", "false": "False"}.get(t, t)
    try:
        return ast.literal_eval(t) == default
    except (ValueError, SyntaxError):
        return False


def _group_end(session, t):
    """A node name or a closing bracket: what `-` joins when it means edges (v1 - v2)."""
    return t.string == ")" or (t.type == tokenize.NAME and session.is_protected(t.string) == "node")


def _group_start(session, t):
    return t.string == "(" or (t.type == tokenize.NAME and session.is_protected(t.string) == "node")


def _categorical(session, t):
    """A string, or a field whose values aren't numbers: only == and != make sense."""
    if t.type == tokenize.STRING:
        return True
    if t.type != tokenize.NAME:
        return False
    f = _field(session, t.string)
    if f is None:
        return False
    vals = _values(session, f)[:200]
    return bool(vals) and not _numeric(vals)


def _ends_operand(t):
    return t is not None and (t.type in (tokenize.NAME, tokenize.NUMBER, tokenize.STRING) or t.string in ")]}")


def _choice(a, b, text, options, kind="choice"):
    return {"from": a, "to": b, "kind": kind, "text": text, "options": list(options)}


def _field(session, name, prefer=None):
    """The node or edge field called `name` (the one the name is bound to first)."""
    from .model import NODE
    bound = session.system.get(name)
    if bound and bound[1] == "field" and prefer is None:
        return bound[0]
    g = session.graph
    schemas = [g.node_schema, g.edge_schema]
    if prefer is not None and prefer != NODE:
        schemas.reverse()
    for sch in schemas:
        if name in sch:
            return sch[name]
    return None


def _values(session, f):
    g = session.graph
    from .model import NODE
    elems = g._nodes_list() if f.kind == NODE else g._edges_list()
    return [v for v in (f.get(x) for x in elems[:20000]) if v is not None]


def _numeric(vals):
    return [float(v) for v in vals if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))]


def _compared_field(session, toks, i, ops):
    """The field compared with the value at toks[i] (`freq < 100`, `100 > freq`), or None."""
    n = len(toks)
    if i + 2 < n and toks[i + 1].string in ops and toks[i + 2].type == tokenize.NAME:
        return _field(session, toks[i + 2].string)
    j = i - 1
    if j >= 0 and toks[j].string == "-":
        j -= 1
    if j >= 1 and toks[j].string in ops and toks[j - 1].type == tokenize.NAME:
        return _field(session, toks[j - 1].string)
    return None


_FLIP = {"<": ">", "<=": ">=", ">": "<", ">=": "<=", "==": "==", "!=": "!="}


def _compare_op(toks, i):
    """The comparison at toks[i] written field-first (`100 > freq` is freq < 100)."""
    if i + 1 < len(toks) and toks[i + 1].string in _FLIP:
        return _FLIP[toks[i + 1].string]
    j = i - 1 if i >= 1 and toks[i - 1].string != "-" else i - 2
    return toks[j].string


def _assigned_prop(toks, i):
    """`prop` in `x.prop = <value at i>` (or `x.prop = -<value>`), else None."""
    j = i - 1
    if j >= 0 and toks[j].string == "-":
        j -= 1
    if j >= 2 and toks[j].string == "=" and toks[j - 1].type == tokenize.NAME and toks[j - 2].string == ".":
        return toks[j - 1].string
    return None


def _open_literal(text):
    """Where the innermost still-open ( or [ starts, when it opens a tuple or list
    literal (not a call or an index), else None."""
    stack, prev = [], None
    try:
        for t in tokenize.generate_tokens(io.StringIO(text).readline):
            if t.type == tokenize.OP and t.string in "([{":
                stack.append((t, prev))
            elif t.type == tokenize.OP and t.string in ")]}" and stack:
                stack.pop()
            prev = t
    except (tokenize.TokenError, IndentationError):
        pass                              # the brackets still open at the end
    if not stack:
        return None
    t, before = stack[-1]
    if t.string == "{" or before is None or (before.type == tokenize.NAME and not keyword.iskeyword(before.string)) \
            or before.string in (")", "]") or before.type == tokenize.STRING:
        return None
    lines = text.splitlines(keepends=True)
    return sum(len(x) for x in lines[:t.start[0] - 1]) + t.start[1]


def _call_param(session, code, a):
    """(function name, parameter name, function) for an argument starting at offset a."""
    from .session import _call_context, _positional_name
    import re
    ctx = _call_context(code[:a])
    if not ctx:
        lit = _open_literal(code[:a])     # an item of a tuple or list argument: models=("density", "degrees")
        return _call_param(session, code, lit) if lit is not None else None
    func, arg, k = ctx[:3]
    fn = session.ns.get(func)
    from . import channels
    if isinstance(fn, channels.Channel) and func in channels.BY_COMMAND:   # club >> hull("…") is encircleBy(club, "…")
        func, k = channels.BY_COMMAND[func], k + 1
        fn = session.ns.get(func)
    m = re.match(r"\s*([A-Za-z_]\w*)\s*=(?!=)", arg)
    if m:
        return func, m.group(1), fn
    if arg.strip():                   # inside an expression in the argument, not the whole argument
        return None
    return func, _positional_name(fn, k), fn


def _nice_step(lo, hi, integer):
    if integer:
        return 1
    span = hi - lo
    if span <= 0:
        return 0.1
    return 10 ** math.floor(math.log10(span / 100))


def _number(session, code, toks, i, a, b):
    text = code[a:b]
    try:
        v = float(ast.literal_eval(text.replace(" ", "")))
    except (ValueError, SyntaxError, TypeError):
        return None                       # complex, etc.
    integer = not any(c in text.lower() for c in ".e") or text.lower().startswith("0x")
    lo = hi = None
    dist = None
    f = _compared_field(session, toks, i, COMPARE)
    if f is not None:
        nums = _numeric(_values(session, f))
        if nums:
            lo, hi = min(nums), max(nums)
            integer = integer and all(x.is_integer() for x in nums)
            # the field's values, for the histogram over the slider (shortcut: skipped past 50k values)
            if len(nums) <= 50000:
                dist = {"values": sorted(nums), "op": _compare_op(toks, i)}
    if lo is None:
        prop = _assigned_prop(toks, i)
        if prop in PROP_RANGES:
            lo, hi = PROP_RANGES[prop]
            f = _field(session, prop)
            nums = _numeric(_values(session, f)) if f is not None else []
            if nums:
                lo, hi = min(lo, min(nums)), max(hi, max(nums))
    if lo is None:
        cp = _call_param(session, code, a)
        if cp and cp[1]:
            func, param, fn = cp
            r = session.value_ranges.get(f"{func}.{param}", session.value_ranges.get(param))
            if r:
                lo, hi = r
            else:
                d = _default(fn, param)
                if isinstance(d, float) and 0 < d <= 1 and 0 <= v <= 1:
                    lo, hi = 0, 1
                elif isinstance(d, (int, float)) and not isinstance(d, bool) and d:
                    lo, hi = (0, max(10, 4 * abs(d), 2 * abs(v))) if d > 0 and v >= 0 else (-4 * abs(d), 4 * abs(d))
    if lo is None:                        # a guess around the value itself
        m = max(10, 2 * abs(v)) if v else 10
        lo, hi = (0, m) if v >= 0 else (-m, m)
    lo, hi = min(lo, v), max(hi, v)
    if integer:
        lo, hi = math.floor(lo), math.ceil(hi)
    spot = {"from": a, "to": b, "kind": "number", "text": text, "value": v, "min": lo, "max": hi,
            "step": _nice_step(lo, hi, integer), "integer": integer}
    if dist:
        spot["dist"] = dist
    return spot


def _default(fn, param):
    from .session import _signature
    sig = _signature(fn) if callable(fn) else None
    p = sig.parameters.get(param) if sig else None
    return None if p is None or p.default is inspect.Parameter.empty else p.default


def _is_color(text):
    import re
    from . import colors as colors_mod
    # a color name, '#rrggbb' or 'r,g,b' (parse() also reads other strings)
    t = text.strip()
    return t.lower() in colors_mod.COLORS or bool(re.fullmatch(r"#[0-9a-fA-F]{6}|\d{1,3}(,\s*\d{1,3}){2,3}", t))


def _string(session, code, toks, i, a, b):
    text = code[a:b]
    if text[:1] not in "'\"" or text[:3] in ('"""', "'''"):
        return None                       # prefixed (f, b, r) or triple-quoted strings stay as they are
    try:
        v = ast.literal_eval(text)
    except (ValueError, SyntaxError):
        return None
    q = text[0]
    lit = lambda x: q + str(x).replace("\\", "\\\\").replace(q, "\\" + q) + q   # noqa: E731
    cp = _call_param(session, code, a)
    if cp and cp[1]:
        opts = session._choices(cp[0], cp[1])
        if opts:
            # a value of its own (cugTest("kstar(2)")) stays in the list, as the current one
            spot = _choice(a, b, text, [lit(o) for o in ([] if v in opts else [v]) + opts])
            if (cp[0], cp[1]) == ("labelFont", "family"):
                spot["font"] = True               # the list shows each name in its own font
            return spot
    # a palette name anywhere (colorize(dept, "Set2") passes it positionally): the palettes
    from . import scales
    if isinstance(v, str) and not _is_color(v) and scales.find(v) is not None:
        names = session._choices(None, "palette") or []
        if v not in names:
            names = [v] + names
        return _choice(a, b, text, [lit(o) for o in names])
    prop = _assigned_prop(toks, i)
    pc = _prop_choices()
    if prop in pc:
        return _choice(a, b, text, [lit(o) for o in pc[prop]])
    f = _compared_field(session, toks, i, ("==", "!="))
    if f is not None:
        freq = {}
        for x in _values(session, f):
            if isinstance(x, str):
                freq[x] = freq.get(x, 0) + 1
        top = sorted(freq, key=lambda x: (-freq[x], x))[:50]
        if v not in top:
            top.insert(0, v)
        return _choice(a, b, text, [lit(o) for o in top])
    if v and _is_color(v) and (prop is None or "color" in prop):
        return {"from": a, "to": b, "kind": "color", "text": text, "quote": q}
    if isinstance(v, str) and "\n" not in v:
        return {"from": a, "to": b, "kind": "text", "text": text, "quote": q, "string": v}   # any other text: a box
    return None


def _name(session, code, toks, i, a, b):
    from .ai import _VISUAL
    from .model import EDGE, NODE, Field, field_ref
    name = toks[i].string
    prev = toks[i - 1].string if i > 0 else None
    said = None                           # Edge / Node when written Edge.betweenness
    if prev == ".":
        if not (i >= 2 and toks[i - 2].string in ("Edge", "Node") and (i < 3 or toks[i - 3].string != ".")):
            return None                   # an attribute: x.size
        said = EDGE if toks[i - 2].string == "Edge" else NODE
        a = code.rfind(toks[i - 2].string, 0, a)
        i -= 2                            # the reference starts at Edge
        prev = toks[i - 1].string if i > 0 else None
    if name in ("true", "false", "True", "False"):
        return {"from": a, "to": b, "kind": "bool", "text": name}
    kind = session.is_protected(name)
    if kind == "color" and said is None:
        return {"from": a, "to": b, "kind": "color", "text": name, "quote": '"'}
    nxt = toks[i + 3 if said else i + 1].string if (i + 3 if said else i + 1) < len(toks) else None
    # a whole argument: f(dept), f(x, dept) or f(order=dept)
    whole = prev in ("(", ",") or (prev == "=" and i > 1 and toks[i - 2].type == tokenize.NAME
                                   and i > 2 and toks[i - 3].string in ("(", ","))
    g = session.graph
    if kind == "node" and said is None and whole and nxt in (")", ",") and _call_param(session, code, a):
        # heatMap(Valjean): pick another node; the list starts with the best connected, typing searches them all
        named = [v for v in g._nodes_list() if session.is_protected(v._name) == "node"]
        opts = sorted(v._name for v in heapq.nlargest(30, named, key=lambda v: v.degree))
        if name not in opts:
            opts.insert(0, name)
        return {**_choice(a, b, name, opts), "search": "node"} if len(opts) > 1 else None
    lazy_names = {n for (k, n) in g.lazy_fields if said is None or k == said}
    known = name in (g.edge_schema if said == EDGE else g.node_schema) if said else kind == "field"
    if (known or name in lazy_names) and whole and nxt in (")", ",") and _call_param(session, code, a):
        if said is None:
            bound = session.ns.get(name)
            if bound is not None and not isinstance(bound, Field):
                return None               # the user's own variable of that name, not the field
        f = _field(session, name, prefer=said)
        if f is None and name not in lazy_names:
            return None
        fkind = said or (f.kind if f is not None else next(k for (k, n) in g.lazy_fields if n == name))
        sch = g.node_schema if fkind == NODE else g.edge_schema
        num = f is None or bool(_numeric(_values(session, f)[:200]))   # measures computed on demand are numbers
        opts = []
        for other in sch.values():
            if other.name in _SKIP_FIELDS or (other.name in _VISUAL and other.name != name):
                continue
            if bool(_numeric(_values(session, other)[:200])) == num:
                opts.append(other.name)
        if num:
            # measures not computed yet (betweenness, pagerank, ...): picking one computes it
            opts += sorted(n for (k, n) in g.lazy_fields if k == fkind and n not in sch and n not in opts)
        # written as the code must name them: Edge.betweenness when a node field has the name
        opts = [field_ref(g, fkind, o) for o in opts]
        text = code[a:b]
        if text not in opts:
            opts.insert(0, text)
        if len(opts) > 1:
            return _choice(a, b, text, opts)
    return None
