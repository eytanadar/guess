"""Language-model settings from Gython: setApiKey, useModel and settings().

The page keeps the provider, model and key (web/src/llm.ts); Python only
passes them on and never stores a key. Code that sets a key is recorded with
the key blanked out (redact), in logs and cell summaries as in the console."""
import re

from .model import GuessError

PROVIDERS = ("anthropic", "openai", "ollama", "lmstudio", "custom")
_KEY_CALL = re.compile(r"""(setApiKey\(\s*(?:key\s*=\s*)?)(["'])[^"'\n]*\2""")
_PASSWORD = re.compile(r"""(\bpassword\s*=\s*)(["'])[^"'\n]*\2""")
# shortcut: a triple-quoted or escaped-quote query hides the fourth argument from this; password= always works
_CYPHER_PW = re.compile(r"""(makeFromCypher\(\s*(?:(["'])(?:(?!\2)[^\n])*\2\s*,\s*){3})(["'])[^"'\n]*\3""")


def redact(code):
    """Code with the key in any setApiKey("...") call and any password
    (password="...", makeFromCypher's fourth argument) blanked out."""
    code = _PASSWORD.sub(r"\1\2…\2", _KEY_CALL.sub(r"\1\2…\2", code))
    return _CYPHER_PW.sub(r"\1\3…\3", code)


def _provider(name):
    if name is None:
        return None
    p = str(name).lower().replace(" ", "").replace("-", "")
    if p not in PROVIDERS:
        raise GuessError(f"the provider is one of {', '.join(PROVIDERS)} (custom: any OpenAI-compatible server)")
    return p


def install(session):
    reg = session.register_command

    def emit(**kw):
        session.emit({"type": "llm", **kw})

    def setApiKey(key=None, provider=None, remember=False):
        """Set the key for the language model GUESS uses to help write code.
        The key stays in this page and is blanked out wherever the code is
        shown or kept. On the dev server, a key in .env (ANTHROPIC_API_KEY,
        OPENAI_API_KEY) is used without setting one.

        Arguments:
            key       the API key (default: open Edit → Settings to type it
                      there instead)
            provider  switch provider too: "anthropic", "openai", "ollama",
                      "lmstudio" or "custom"
            remember  true keeps the key in this browser, not just this page

        Example: setApiKey("…")"""
        if key is None:
            emit(do="open")
            return
        if not isinstance(key, str):
            raise GuessError("setApiKey takes the key as text")
        emit(do="key", key=key.strip(), remember=bool(remember), **({"provider": _provider(provider)} if provider else {}))

    def useModel(provider, model=None, url=None):
        """Pick the language model GUESS uses to help write code.

        Arguments:
            provider  "anthropic", "openai", "ollama", "lmstudio" or "custom"
                      (any OpenAI-compatible server)
            model     the model's name (default: the provider's first one,
                      if it has one we can name)
            url       the server's address, for "custom", e.g.
                      "http://localhost:8080/v1"

        Example: useModel("ollama", "llama3.2")"""
        emit(do="model", provider=_provider(provider), **({"model": str(model)} if model else {}),
             **({"url": str(url)} if url else {}))

    def settings():
        """settings() opens Edit → Settings (the language model and other preferences)."""
        emit(do="open")

    for f in (setApiKey, useModel, settings):
        reg(f.__name__, f)


# ---- asking a model for code ---------------------------------------------------------
# The request has three layers (see web/src/aiask.ts):
#   system  - the same every time, so providers can cache it: how to answer, the
#             Gython rules, and an index of every command (names only when compact,
#             for small local models);
#   context - this graph's fields and sizes, the user's variables, recent cells
#             and the last error;
#   docs    - the full help of the few commands and examples that best match.

RULES = """\
You write Gython for GUESS, a graph exploration system. Gython is Python 3 with these differences:
- Every node is a variable named after it (v1, alice). g is the graph; g.nodes and g.edges are all nodes/edges.
- A field (node or edge property) is a bare name: `dept`, `freq`. `v1.dept` reads one value.
- Comparing a field gives a set (a query): `dept == 'dept3'`, `freq > 100`, `name like 'v1%'`,
  `dept in ('a', 'b')`, `3 < totaldegree <= 6`. Combine with & | (parenthesize each comparison) or
  and/or/not; `s.difference(t)`.
- Setting a field on a set sets it on every member: `(dept == 'dept3').color = orange`. Several at once:
  `x.set(color=red, size=3)` on a node, edge or set (gives x back). Reading a
  field from a set gives a list with .avg .sum .min .max .median .distinct.
- Fields have statistics: freq.min, freq.max, freq.avg, dept.distinct. highest(field, k), lowest(field, k).
- Edges between nodes or sets: `a -> b` (directed a to b), `a <- b`, `a <-> b` or `a - b` (either), `a ? b` (any).
  `.nodes` on edges gives endpoints; `.edges` on nodes gives touching edges.
  Add edges: `a +> b`, `a <+ b` (directed), `a <+> b` (undirected), every pair between sets; remove what
  -> <- <-> find: `a /> b`, `a </ b`, `a </> b`. Both give the edges: `(a +> b).weight = 3`.
- Node methods: getNeighbors(), getIncidentEdges(), getInEdges(), getOutEdges(); edges have node1, node2, opposite(n).
  `a, b = e` unpacks an edge's ends; `n in e` tests an end. g.nodes['name'] finds a node by name;
  edgeBetween(a, b) and pathEdges([a, b, c]) give edges (names or nodes).
- One value per element, no loop: `g.nodes.size = lambda n: 4 + n.degree`, `g.nodes.size = 4 + 2 * g.nodes.degree`
  (lists of values compute element-wise), `g.nodes.label = dept` (copy a field),
  `g.nodes.color = tier.map({'gold': orange}, default=gray)`. Use size, not width and height, for round nodes.
- Show a field on a visual channel with >>: `dept >> color`, `betweenness >> size(5, 40)`, `dept >> shape`,
  `freq >> width` (edges), `pagerank >> labelsize`; options: two or three colors, palette=, transform=,
  legend=true. `louvainClusters() >> table` shows a value as a table; steps chain (`louvainClusters() >> table >> color`).
- Multiplex layers: layerStats(kind) prints overlap/degree correlation and adds node fields participation, layercount and edge field multiplexity. Edge curvature fields (computed on use): ricci (Ollivier-Ricci; bridges negative), forman. ricciLayout() spreads communities apart (edge field ricciflow). centralityRange(betweenness) gives betweenness_low/_high/_top under random edge loss
- Dates: showTime("2021-03-04", date, window=7) works on a field of date text (window in days or "12h"/"2w"/"3mo"); the timeline plays date fields. groupEdges(by=kind, amount="sum", day="min") folds parallel edges (field count)
- Parallel edges (drawing only): multiEdges("fan"|"lanes"|"merge"|"stripes"|"badge"|"ticks", order=kind, at=date, expand="click"|"hover"); multiEdges() resets
- State shared by callbacks: `sim = State(t=0)` then `sim.t += 1`. Animation: PlayButton(step, every=0.5)
  in a Panel runs step() until it returns False (paced=True, slow=, fast= for slow-fast-slow); every(s, fn, name='x') / stopTimers('x') for named timers.
- Names GUESS already uses can't be assigned (x = ..., for d in ...): every field (name, x, y, color, size, label, dept, ...),
  every node name, every command (colorize, center, ...), every color (red, gray, ...), g, true, false. Pick other names
  for variables and loop variables: xs, val, node_, k, n, e, row (function parameters and comprehension variables are fine).
- true/false are True/False. Colors are names (red, lightgray), "r,g,b" or "r,g,b,alpha" strings, or '#RRGGBB'.
- Visual fields on nodes: x, y, color, size (sets width and height), width, height, label, labelvisible,
  labelcolor, labelsize, strokecolor, strokewidth, style, visible. On edges: color, width, visible, label.
- Computed node fields work like stored ones: degree, indegree, outdegree, totaldegree, pagerank, betweenness, ...
- addNodeField(name, type, default) / addEdgeField(...); types INTEGER, DOUBLE, VARCHAR (text), BOOLEAN.
- Use only commands from the index below, or Python itself. Never invent a command or a keyword argument.

Answer with one fenced ```python block of Gython and nothing else. Keep it short and runnable in the
console as it is now; prefer one clear command over a long script. Put any explanation in brief # comments.
If the request is a question, answer in # comments and include code that shows the answer.
If the request is partial code, complete or fix it."""


def _first_sentence(doc):
    d = " ".join((doc or "").split())
    for end in (". ", ".\n"):
        i = d.find(end)
        if 0 < i < 220:
            return d[:i + 1]
    return d[:220]


def system_prompt(session, compact=False):
    """The fixed part of every request (cached per session)."""
    cache = session.__dict__.setdefault("_ai_system", {})
    if compact not in cache:
        idx = session.help_index()
        groups = {}
        for c in idx["commands"]:
            groups.setdefault(c["group"], []).append(c)
        lines = [RULES, "", "# Commands" + (" (names; the full help of relevant ones comes with each request)" if compact else "")]
        for title in idx["groups"]:
            cs = groups.get(title, [])
            if not cs:
                continue
            if compact:
                lines.append(f"{title}: " + ", ".join(c["name"] for c in cs))
            else:
                lines.append(f"\n## {title}")
                lines += [f"{c['sig']} — {_first_sentence(c['doc'])}" for c in cs]
        cache[compact] = "\n".join(lines)
    return cache[compact]


_STOP = set("the a an and or of to in on for with by from that this these those is are be it its as at all each "
            "every make show me my can how what which into than then them they there their please want would "
            "like using use do does give get".split())


# everyday words for what the docs call by another name
_SYNONYMS = {
    "colour": "color", "colours": "color", "colored": "color", "coloured": "color", "shade": "color",
    "bigger": "size resize", "larger": "size resize", "smaller": "size resize", "big": "size", "scale": "size resize",
    "busiest": "degree", "busy": "degree", "popular": "degree", "connected": "degree", "important": "centrality pagerank",
    "central": "centrality betweenness", "influential": "centrality pagerank", "hub": "degree highest",
    "community": "cluster louvain", "communities": "cluster louvain", "group": "cluster groupby",
    "link": "edge", "links": "edge", "tie": "edge", "ties": "edge", "connection": "edge", "vertex": "node",
    "people": "node", "person": "node", "arrange": "layout", "position": "layout", "spread": "layout",
    "hide": "visible filter", "filter": "visible showonly", "route": "path shortest", "label": "label labelvisible",
    "delete": "remove", "count": "len", "average": "avg", "chart": "plot", "histogram": "plot histogram",
}


def _words(text):
    import re as _re
    out = set()
    for w in _re.findall(r"[A-Za-z][A-Za-z0-9_]*", text or ""):
        for part in _re.sub(r"([a-z])([A-Z])", r"\1 \2", w).replace("_", " ").split():
            p = part.lower()
            if len(p) > 2 and p not in _STOP:
                for q in [p, *_SYNONYMS.get(p, "").split()]:
                    out.add(q[:-1] if q.endswith("s") and len(q) > 4 else q)
    return out


from .channels import COMMANDS as CHANNEL_COMMANDS, FIELD_CHANNELS, NAMES


def _piped(code):
    """The commands behind the channels code pipes to: dept >> color is colorize."""
    chans = __import__("re").findall(r">>\s*(?:Node\.|Edge\.)?([a-z]+)", code)
    return [c for c in (CHANNEL_COMMANDS.get(NAMES.get(ch) or FIELD_CHANNELS.get(ch, "")) for ch in chans) if c]


def _relevant(session, text, k_cmds=8, k_examples=6):
    idx = session.help_index()
    want = _words(text)
    named = {w for w in __import__("re").findall(r"[A-Za-z_][A-Za-z0-9_]*", text or "")}
    exs = []
    for e in idx["examples"]:
        s = len(want & _words(e["title"] + " " + e["tags"] + " " + e["code"] + " " + " ".join(_piped(e["code"]))))
        if s:
            exs.append((s, e["title"], e))
    exs.sort(key=lambda t: (-t[0], t[1]))
    exs = exs[:k_examples]
    # commands the matching examples use are likely what's wanted
    in_examples = {}
    for s_, _t, e in exs:
        for w in __import__("re").findall(r"([A-Za-z_][A-Za-z0-9_]*)\(", e["code"]):
            in_examples[w] = in_examples.get(w, 0) + s_
        for w in _piped(e["code"]):
            in_examples[w] = in_examples.get(w, 0) + s_
    scored = []
    for c in idx["commands"]:
        name_w = _words(c["name"])
        s = (3 * len(want & name_w) + len(want & _words(c["doc"][:600])) + (10 if c["name"] in named else 0)
             + 2 * in_examples.get(c["name"], 0))
        if s:
            scored.append((s, c["name"], c))
    scored.sort(key=lambda t: (-t[0], t[1]))
    return [c for _s, _n, c in scored[:k_cmds]], [e for _s, _t, e in exs]


def _fields(schema, elems, skip):
    out = []
    for name, f in schema.items():
        if name in skip or name.startswith("_") or getattr(f, "builtin", False):
            continue
        vals, seen = [], set()
        for x in elems[:3000]:
            v = x._vals.get(name, f.default)
            if v in (None, "") or repr(v) in seen:
                continue
            seen.add(repr(v))
            vals.append(v)
            if len(vals) >= 4:
                break
        sample = ", ".join(repr(v)[:30] for v in vals)
        out.append(f"  {name} ({str(f.type).lower()}){': ' + sample if sample else ''}")
    return out


_VISUAL = {"x", "y", "visible", "color", "strokecolor", "strokewidth", "labelcolor", "fixed", "style", "width",
           "height", "label", "labelvisible", "labelpos", "labelrotation", "labelzoom", "minzoom", "maxzoom", "labelsize", "image", "size", "linestyle", "arrowhead", "arc",
           "edgemark", "markat", "marksize", "markcolor"}


def context(session, recent=(), error=None):
    """What the model needs to know about this session now."""
    g = session.graph
    nodes, edges = g._nodes_list(), g._edges_list()
    directed = sum(1 for e in edges[:5000] if e._directed)
    lines = [f"The graph: {len(nodes)} nodes, {len(edges)} edges"
             + (f" ({'all' if directed == len(edges[:5000]) else 'some'} directed)" if directed else " (undirected)") + "."]
    nf = _fields(g.node_schema, nodes, _VISUAL | {"name"})
    ef = _fields(g.edge_schema, edges, _VISUAL | {"node1", "node2", "directed"})
    if nf:
        lines += ["Node fields (type: sample values):"] + nf
    if ef:
        lines += ["Edge fields:"] + ef
    if nodes:
        lines.append("Some node names: " + ", ".join(n._name for n in nodes[:8]))
        # short node names are the ones a loop variable or temporary is most likely to hit
        short = sorted((n._name for n in nodes if len(n._name) <= 3 and n._name.isidentifier()), key=len)[:40]
        if short:
            lines.append("Short node names (taken: don't use them as variable names): " + ", ".join(short))
    try:
        mine = [f"{v['name']} ({v['type']})" for v in session.workspace().get("vars", [])][:30]
    except Exception:  # noqa: BLE001 - context is best-effort
        mine = []
    if mine:
        lines.append("The user's variables: " + ", ".join(mine))
    if recent:
        lines += ["Recent console cells:"] + [f"  {redact(c)[:300]}" for c in recent[-4:]]
    if error:
        lines.append(f"The last error: {str(error)[:400]}")
    return "\n".join(lines)


def ask(session, request, recent=(), error=None, compact=False):
    """The prompt for one request: {"system", "user"}."""
    cmds, exs = _relevant(session, request)
    parts = [context(session, recent, error)]
    if cmds:
        parts.append("Help for commands that may be relevant:\n" + "\n\n".join(
            f"{c['sig']}\n{c['doc'][:1500]}" for c in cmds))
    if exs:
        parts.append("Examples:\n" + "\n".join(f"# {e['title']}\n{e['code']}" for e in exs))
    parts.append(f"The request:\n{request.strip()}")
    return {"system": system_prompt(session, compact), "user": "\n\n".join(parts)}


def check(session, code):
    """Does the code compile, and does it only use names that exist? {"ok", "problems"}."""
    import ast
    import builtins
    from . import compiler
    names = set()
    try:
        # is_protected: assigning a field, node, command or color name (x = ..., for d in ...) is an error
        compiler.compile_gython(code, is_protected=session.is_protected, interactive=False, names=names)
        tree = ast.parse(compiler.to_python(code))
    except SyntaxError as e:
        return {"ok": False, "problems": [f"syntax error on line {e.lineno}: {e.msg}"]}
    except Exception as e:  # noqa: BLE001 - reported to the model, not raised
        return {"ok": False, "problems": [str(e)]}
    defined = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)):
            defined.add(n.id)
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            defined.add(n.name)
        elif isinstance(n, ast.arg):
            defined.add(n.arg)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            defined.update((a.asname or a.name).split(".")[0] for a in n.names)
        elif isinstance(n, ast.ExceptHandler) and n.name:
            defined.add(n.name)
    unknown = sorted(n for n in names if n not in session.ns and n not in defined
                     and not hasattr(builtins, n) and not n.startswith("__"))
    if unknown:
        return {"ok": False, "problems": [f"unknown name{'s' * (len(unknown) > 1)}: {', '.join(unknown)} "
                                          "(not a command, field, node or variable here)"]}
    return {"ok": True, "problems": []}


def request(session, args):
    """The page's entry point: args["do"] is "ask" or "check"."""
    if args.get("do") == "check":
        return check(session, args.get("code", ""))
    return ask(session, args.get("request", ""), args.get("recent") or (), args.get("error"), bool(args.get("compact")))
