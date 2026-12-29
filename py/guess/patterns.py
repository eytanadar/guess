"""Patterns and paths, in the spirit of Cypher and Gremlin.

    match("(a)-[r]-(b)-(c)", a=dept == 'dept4', r=freq > 100, c=dept == 'dept9')
    match("(a)-(b)-(c)", without="(a)-(c)")              open triads
    countPattern("(n)-(m)", m=dept == 'dept9')           a field: matches per node
    paths(v1, v40)                                       all shortest paths
    paths(v1, dept == 'dept9', length=(2, 4), via=freq > 50, avoid=dept == 'dept1')

A pattern is ASCII art as in Cypher: nodes in parentheses, (a) or () for
any node; edges between them, - (any direction), -> or <- (directed), with
a name in brackets to refer to them, -[r]-, -[r]->. Commas join several
chains: "(a)-(b), (a)-(c)". The same name twice is the same node, so
"(a)-(b)-(c)-(a)" is a triangle. Conditions are GUESS queries passed by name.
"""
import heapq
import re
from itertools import count as _count

from .model import Edge, Field, GSet, GuessError, Node, _flatten

NODE_RE = re.compile(r"\(\s*(\w*)\s*\)")
EDGE_RE = re.compile(r"(<)?-(?:\[\s*(\w*)\s*\])?-?(>)?")


def parse(pattern):
    """'(a)-[r]->(b), (a)-(c)' -> (node names in order, [(u, v, direction, edge name)]),
    direction "any", "out" (u -> v) or "in" (u <- v). Unnamed parts get names
    starting with '_'."""
    if not isinstance(pattern, str) or not pattern.strip():
        raise GuessError('a pattern is text such as "(a)-(b)" or "(a)-[r]->(b)"')
    names, rels, anon = [], [], _count(1)

    def node_name(n):
        n = n or f"_n{next(anon)}"
        if n not in names:
            names.append(n)
        return n
    for chain in pattern.split(","):
        text = chain.strip()
        m = NODE_RE.match(text)
        if not m:
            raise GuessError(f"a pattern starts with a node in parentheses, like (a): {chain.strip()!r}")
        prev, pos = node_name(m.group(1)), m.end()
        while pos < len(text):
            rest = text[pos:].lstrip()
            pos = len(text) - len(rest)
            e = EDGE_RE.match(rest)
            if not e or not e.group(0):
                raise GuessError(f"expected an edge such as -, ->, <- or -[r]- at {rest!r}")
            rest2 = rest[e.end():].lstrip()
            n = NODE_RE.match(rest2)
            if not n:
                raise GuessError(f"an edge must end at a node in parentheses: {rest!r}")
            left, ename, right = e.group(1), e.group(2), e.group(3)
            direction = "any" if bool(left) == bool(right) else ("out" if right else "in")
            nxt = node_name(n.group(1))
            rels.append((prev, nxt, direction, ename or f"_e{next(anon)}"))
            prev = nxt
            pos = len(text) - len(rest2) + n.end()
    return names, rels


def _test(cond, kind, role):
    """A predicate element -> bool for a condition: a set, an element, or a function."""
    if cond is None:
        return None
    if isinstance(cond, (Node, Edge)):
        cond = [cond]
    if callable(cond) and not isinstance(cond, (list, tuple, set, frozenset, GSet, Field)):
        return cond
    if isinstance(cond, Field):
        raise GuessError(f"{role}= needs a query such as {cond.name} > 3, not the field itself")
    ids = {id(x) for x in _flatten(cond) if isinstance(x, kind)}
    return lambda x: id(x) in ids


def _edge_ok(e, x, y, direction):
    if direction == "any" or not e._directed:
        return direction == "any"
    return (e._n1 is x and e._n2 is y) if direction == "out" else (e._n1 is y and e._n2 is x)


class Match(GSet):
    """One match: its nodes and edges, with each pattern name as an attribute
    (row.a is a node; row.r the edge, or edges, bound to r)."""

    def __getattr__(self, name):
        roles = self.__dict__.get("_roles", {})
        if name in roles:
            return roles[name]
        return GSet.__getattr__(self, name)


class Matches(GSet):
    """Every match of a pattern, each a Match; m.a is everything bound to a."""

    def __getattr__(self, name):
        if name in self.__dict__.get("_role_names", ()):
            out, seen = [], set()
            for row in self:
                for x in _flatten([row._roles[name]]):
                    if id(x) not in seen:
                        seen.add(id(x))
                        out.append(x)
            return GSet(out, f"{name} in {self.__dict__.get('_pattern')}")
        return GSet.__getattr__(self, name)


class Path(GSet):
    """A path: its nodes and edges in walking order; .length (edges) and .cost."""


class Paths(GSet):
    """Paths found by paths(); each a Path. .shortest() keeps the cheapest."""

    def shortest(self):
        if not len(self):
            return Paths([], "no paths")
        best = min(p.cost for p in self)
        return Paths([p for p in self if p.cost <= best + 1e-9], f"shortest of {self.annotation}")


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def g():
        return session.graph

    def nodes_of(x, what):
        if isinstance(x, str):
            n = g()._nodes.get(x)
            if n is None:
                raise GuessError(f"no node named {x!r}")
            return [n]
        if isinstance(x, Node):
            return [x]
        if isinstance(x, Edge):
            return [x._n1, x._n2]
        try:
            return list(GSet(x).nodes)
        except TypeError:
            raise GuessError(f"{what} should be a node, a name or a set of nodes") from None

    # ---- match -------------------------------------------------------------
    def search(pattern, without, conds, limit, distinct):
        names, rels = parse(pattern)
        wnames, wrels = parse(without) if without else ([], [])
        if without:
            extra = [n for n in wnames if n not in names]
            if extra:
                raise GuessError(f"without= may only use names from the pattern ({', '.join(extra)} isn't one)")
        edge_names = {r[3] for r in rels} | {r[3] for r in wrels}
        roles = [n for n in names if not n.startswith("_")] + sorted(e for e in edge_names if not e.startswith("_"))
        for k in conds:
            if k not in roles:
                raise GuessError(f"no {k!r} in the pattern (its names: {', '.join(roles) or 'none'})")
        for r in roles:
            if hasattr(GSet, r):
                raise GuessError(f"{r!r} can't name part of a pattern (it's a method of sets); pick another name")
        ntest = {n: _test(conds.get(n), Node, n) for n in names}
        etest = {e: _test(conds.get(e), Edge, e) for e in edge_names}
        allnodes = g()._nodes_list()
        cand = {n: [x for x in allnodes if ntest[n] is None or ntest[n](x)] for n in names}

        def links(x, y, direction, ename):
            out = []
            for e in x._inc.values():
                if (e._n2 if e._n1 is x else e._n1) is y and e._n1 is not e._n2 and _edge_ok(e, x, y, direction):
                    if etest[ename] is None or etest[ename](e):
                        out.append(e)
            return out
        # order: smallest candidate list first, then always a name joined to one already placed
        order, placed = [], set()
        while len(order) < len(names):
            joined = [n for n in names if n not in placed and any((u in placed and v == n) or (v in placed and u == n)
                                                                  for u, v, _d, _e in rels)]
            pool = joined or [n for n in names if n not in placed]
            nxt = min(pool, key=lambda n: len(cand[n]))
            order.append(nxt)
            placed.add(nxt)
        rows, seen, full = [], set(), False
        bind = {}

        def extend(i):
            nonlocal full
            if full:
                return
            if i == len(order):
                found = {}
                for u, v, d, en in rels:
                    found.setdefault(en, []).extend(links(bind[u], bind[v], d, en))
                for u, v, d, en in wrels:
                    if links(bind[u], bind[v], d, en):
                        return
                elems = list(bind.values()) + [e for es in found.values() for e in es]
                key = frozenset(map(id, elems))
                if distinct and key in seen:
                    return
                seen.add(key)
                rows.append((dict(bind), found))
                if len(rows) >= limit:
                    full = True
                return
            n = order[i]
            anchor = next(((u, v) for u, v, _d, _e in rels if (u == n and v in bind) or (v == n and u in bind)), None)
            if anchor is None:
                pool = cand[n]
            else:
                other = bind[anchor[1] if anchor[0] == n else anchor[0]]
                ok = {id(x) for x in cand[n]} if ntest[n] is not None else None
                pool, s2 = [], set()
                for e in other._inc.values():
                    y = e._n2 if e._n1 is other else e._n1
                    if id(y) not in s2 and (ok is None or id(y) in ok):
                        s2.add(id(y))
                        pool.append(y)
            used = {id(x) for x in bind.values()}
            for x in pool:
                if id(x) in used:
                    continue
                if all(links(bind[u] if u != n else x, bind[v] if v != n else x, d, en)
                       for u, v, d, en in rels if (u == n and (v in bind or v == n)) or (v == n and u in bind)):
                    bind[n] = x
                    extend(i + 1)
                    del bind[n]
        extend(0)
        return names, rels, roles, rows, full

    @cmd
    def match(pattern, without=None, limit=10000, distinct=True, **conditions):
        """Finds every place a pattern occurs, as in Cypher's MATCH. Each name in
        the pattern can take a condition, given as name=condition after the other
        arguments: a set (dept == 'dept4', freq > 100, v1) or a function of the
        element. Different names are different nodes. Returns the matches (each
        a set of its nodes and edges, with the names as attributes: m[0].a); m.a
        is everything bound to a, so m.a.color = red.
          match("(a)-[r]-(b)", a=dept == 'dept4', b=dept == 'dept9', r=freq > 100)
          match("(a)-(b)-(c)-(a)")                       triangles
          match("(a)-(b)-(c)", without="(a)-(c)")        open triads

        Arguments:
            pattern   ASCII art: nodes in parentheses, (a) or (), joined by -
                      (any direction), -> or <-, with a name in brackets for an
                      edge you want to refer to: -[r]-, -[r]->. Commas join
                      chains, "(a)-(b), (a)-(c)"; a name used twice is the same
                      node
            without   a pattern over the same names that must not also occur
            limit     the most matches to return (default 10000)
            distinct  true counts the same nodes and edges matched in another
                      order once; false keeps both"""
        names, rels, roles, rows, full = search(pattern, without, conditions, int(limit), distinct)
        out = []
        for bind, found in rows:
            elems = list(bind.values()) + [e for en in found for e in found[en]]
            row = Match(dict.fromkeys(elems), f"match of {pattern}")
            r = {n: bind[n] for n in names if not n.startswith("_")}
            for en, es in found.items():
                if not en.startswith("_"):
                    r[en] = es[0] if len(es) == 1 else GSet(es, en)
            row.__dict__["_roles"] = r
            out.append(row)
        res = Matches(out, f"{len(out)} match{'es' if len(out) != 1 else ''} of {pattern}")
        res.__dict__["_role_names"] = roles
        res.__dict__["_pattern"] = pattern
        if full:
            print(f"stopped at {limit} matches (limit= for more)")
        return res

    @cmd
    def countPattern(pattern, at=None, name="pattern_count", without=None, **conditions):
        """Counts, for every node, the matches of a pattern it takes part in, and
        stores the count in a field, as Cypher's COUNT { } does. Conditions are
        given as name=condition, as in match(). Returns the field.
          countPattern("(n)-(m)", m=dept == 'dept9', name="dept9_ties")
          countPattern("(n)-(a)-(b)-(n)", name="triangles")

        Arguments:
            pattern  the pattern, as in match()
            at       the name in the pattern whose node gets the count (default:
                     the pattern's first named node)
            name     the node field for the count (default pattern_count)
            without  a pattern that must not also occur, as in match()"""
        names, rels = parse(pattern)
        named = [n for n in names if not n.startswith("_")]
        anchor = at if at is not None else (named[0] if named else None)
        if anchor not in names:
            raise GuessError(f"at= should name a node of the pattern ({', '.join(named) or 'name one, e.g. (n)'})")
        _n, _r, _roles, rows, full = search(pattern, without, conditions, 10_000_000, False)
        per = {}
        for bind, found in rows:
            key = frozenset(map(id, list(bind.values()) + [e for es in found.values() for e in es]))
            per.setdefault(id(bind[anchor]), set()).add(key)
        f = g().addNodeField(str(getattr(name, "name", name)), "INTEGER", 0)
        total = 0
        for x in g()._nodes_list():
            c = len(per.get(id(x), ()))
            f.set(x, c)
            total += c
        if full:
            print("stopped early: the counts are incomplete")
        print(f"{sum(1 for v in per.values() if v)} nodes take part, {total} matches counted (field {f.name})")
        return f

    # ---- paths -------------------------------------------------------------
    @cmd
    def paths(source, target=None, length=None, via=None, avoid=None, direction="out", k=None,
              weight=None, limit=1000):
        """Finds paths between nodes or sets of nodes, as Cypher's variable-length
        patterns and Gremlin's repeat() do. Between two sets, the shortest are
        the shortest between any pair. Returns the paths, each a set of its nodes
        and edges in order with .length (edges) and .cost; so paths(v1,
        v40).color = red, p.shortest(), p.where(lambda p: ...), p.length.
          paths(v1, v40)                          all shortest paths
          paths(v1, dept == 'dept9', length=(2, 4))   every simple path of 2 to 4 edges
          paths(v1, length=3)                     every path of 3 edges from v1
          paths(v1, v40, k=5)                     the 5 shortest (k shortest paths)

        Arguments:
            source     the node or set of nodes paths start from
            target     the node or set of nodes they end at (default: anywhere,
                       which needs length)
            length     a number of edges, or (shortest, longest), e.g. (2, 4):
                       every simple path of that length (default: the shortest
                       paths)
            via        only use these edges: a set (freq > 50) or a function of
                       the edge
            avoid      keep these nodes off the path's inside (dept == 'dept1')
            direction  "out" follows directed edges forward only (as
                       networkx; undirected edges always count), "both"
                       either way
            k          return the k shortest paths
            weight     an edge field read as each edge's length, for the shortest
                       and k shortest (default: each edge 1)
            limit      the most paths to return (default 1000)"""
        if direction not in ("both", "out"):
            raise GuessError('direction should be "both" or "out"')
        S = nodes_of(source, "source")
        T = None if target is None else nodes_of(target, "target")
        eok = _test(via, Edge, "via")
        nbad = _test(avoid, Node, "avoid")
        wname = None if weight is None else str(getattr(weight, "name", weight))
        if wname is not None and wname not in g().edge_schema:
            raise GuessError(f"no edge field {wname!r} to use as weight")
        wf = g().edge_schema.get(wname) if wname else None

        def w(e):
            if wf is None:
                return 1.0
            v = wf.get(e)
            if not isinstance(v, (int, float)) or v < 0:
                raise GuessError(f"weight {wname} should be a number 0 or more on every edge used")
            return float(v)

        def steps(x):
            best = {}
            for e in x._inc.values():
                if e._n1 is e._n2 or (eok is not None and not eok(e)):
                    continue
                if direction == "out" and e._directed and e._n1 is not x:
                    continue
                y = e._n2 if e._n1 is x else e._n1
                if id(y) not in best or w(e) < w(best[id(y)][1]):
                    best[id(y)] = (y, e)
            return list(best.values())
        tset = None if T is None else {id(t) for t in T}
        sset = {id(s) for s in S}

        def inside_ok(y):
            return nbad is None or not nbad(y) or (tset is not None and id(y) in tset)

        def make(seq):
            elems, cost = [seq[0][0]], 0.0
            for y, e in seq[1:]:
                elems += [e, y]
                cost += w(e)
            p = Path(elems, f"path of {len(seq) - 1}")
            object.__setattr__(p, "length", len(seq) - 1)
            object.__setattr__(p, "cost", round(cost, 9))
            return p
        found, full = [], False
        if length is not None:
            lo, hi = (length, length) if isinstance(length, int) else tuple(length)
            if not (isinstance(lo, int) and isinstance(hi, int) and 0 < lo <= hi):
                raise GuessError("length should be a number of edges, or (shortest, longest), e.g. (2, 4)")
            for s in S:
                stack = [[(s, None)]]
                while stack and not full:
                    seq = stack.pop()
                    x = seq[-1][0]
                    n = len(seq) - 1
                    if n >= lo and (tset is None or id(x) in tset) and x is not s:
                        found.append(make(seq))
                        if len(found) >= limit:
                            full = True
                    if n == hi:
                        continue
                    on = {id(y) for y, _e in seq}
                    for y, e in reversed(steps(x)):
                        if id(y) not in on and inside_ok(y):
                            stack.append(seq + [(y, e)])
        else:
            if T is None:
                raise GuessError("paths(source, target) needs a target for shortest paths; "
                                 "or give length=, e.g. paths(v1, length=3)")
            if k is not None:
                from .algorithms import _nx
                nx = _nx()
                H = nx.DiGraph()
                ends = sset | tset
                for x in g()._nodes_list():
                    if id(x) in ends or inside_ok(x):
                        for y, e in steps(x):
                            if id(y) in ends or inside_ok(y):
                                H.add_edge(id(x), id(y), w=w(e), e=e)
                byid = {id(x): x for x in g()._nodes_list()}
                for s in S:
                    for t in T:
                        if s is t or id(s) not in H or id(t) not in H:
                            continue
                        try:
                            gen = nx.shortest_simple_paths(H, id(s), id(t), weight="w" if wf is not None else None)
                            for i, ids in enumerate(gen):
                                if i >= int(k):
                                    break
                                found.append(make([(byid[ids[0]], None)] +
                                                  [(byid[b], H.edges[a, b]["e"]) for a, b in zip(ids, ids[1:])]))
                        except nx.NetworkXNoPath:
                            pass
                found.sort(key=lambda p: p.cost)
                found = found[:int(k)] if len(S) * len(T) > 1 else found
            else:
                # Dijkstra from all sources at once, keeping every predecessor on a shortest route
                dist, preds, heap, tie = {}, {}, [], _count()
                for s in S:
                    dist[id(s)] = 0.0
                    preds[id(s)] = []
                    heapq.heappush(heap, (0.0, next(tie), s))
                done, best_t = set(), None
                while heap:
                    d, _t, x = heapq.heappop(heap)
                    if id(x) in done or d > dist[id(x)] + 1e-12:
                        continue
                    if best_t is not None and d > best_t + 1e-9:
                        break
                    done.add(id(x))
                    if id(x) in tset and id(x) not in sset:
                        best_t = d if best_t is None else best_t
                        continue
                    for y, e in steps(x):
                        if not inside_ok(y) or id(y) in sset:
                            continue
                        nd = d + w(e)
                        if id(y) not in dist or nd < dist[id(y)] - 1e-12:
                            dist[id(y)], preds[id(y)] = nd, [(x, e)]
                            heapq.heappush(heap, (nd, next(tie), y))
                        elif abs(nd - dist[id(y)]) <= 1e-12:
                            preds[id(y)].append((x, e))
                if best_t is not None:
                    ends = [t for t in T if id(t) in done and abs(dist[id(t)] - best_t) <= 1e-9 and id(t) not in sset]

                    def back(y, tail):
                        nonlocal full
                        if full:
                            return
                        if not preds[id(y)]:
                            found.append(make([(y, None)] + tail))
                            if len(found) >= limit:
                                full = True
                            return
                        for x, e in preds[id(y)]:
                            back(x, [(y, e)] + tail)
                    for t in ends:
                        back(t, [])
        if full:
            print(f"stopped at {limit} paths (limit= for more)")
        return Paths(found, f"{len(found)} path{'s' if len(found) != 1 else ''}")
