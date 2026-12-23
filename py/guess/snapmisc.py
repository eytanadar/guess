"""Shared-item groups (bipartite cores) and signed triads, ported from SNAP's
snap-exp/trawling and snap-exp/signnet (SNAP, BSD-3, Copyright (c) 2007-2019
Jure Leskovec):

- sharedItemGroups: complete bipartite cores K(s, t), s members that all link
  to the same t items, found as frequent itemsets (Apriori), as in Kumar,
  Raghavan, Rajagopalan and Tomkins, "Trawling the Web for emerging
  cyber-communities" (WWW 1999).
- signedTriads: the signed triad census with surprise values, and the 16
  contextualized links tested against balance and status theory, as in
  Leskovec, Huttenlocher and Kleinberg, "Signed networks in social media"
  (CHI 2010).
"""
import math
from collections import defaultdict

import numpy as np

from .model import INT, STRING, GSet, GuessError, NODE, as_field

MAX_ITEMSETS = 200_000      # frequent itemsets kept over all levels; a K(s, t) core alone has 2^t - 1


def find_cores(fans, min_members, min_items):
    """fans: {member: set of items}. Maximal complete bipartite cores as
    [(members, items)], each with >= min_members members sharing >= min_items
    items, largest first. Apriori over items (the members are transactions)."""
    fans = {a: set(s) for a, s in fans.items()}
    # prune: members with too few items, items with too few members, until stable
    while True:
        count = defaultdict(int)
        for s in fans.values():
            for i in s:
                count[i] += 1
        bad = {i for i, c in count.items() if c < min_members}
        drop = False
        for a in list(fans):
            fans[a] -= bad
            if len(fans[a]) < min_items:
                del fans[a]
                drop = True
        if not bad and not drop:
            break
    tids = defaultdict(set)          # item -> its members (vertical layout: support = len)
    for a, s in fans.items():
        for i in s:
            tids[i].add(a)
    order = {i: k for k, i in enumerate(sorted(tids, key=lambda i: getattr(i, "_id", 0)))}
    level = {(i,): frozenset(t) for i, t in sorted(tids.items(), key=lambda it: order[it[0]])}
    frequent, total = [], len(level)
    while level:
        if len(next(iter(level))) >= min_items:
            frequent.extend(level.values())
        groups = defaultdict(list)   # join itemsets sharing all but their last item
        for key, t in level.items():
            groups[key[:-1]].append((key, t))
        nxt = {}
        for same in groups.values():
            for x in range(len(same)):
                kx, tx = same[x]
                for y in range(x + 1, len(same)):
                    ky, ty = same[y]
                    t = tx & ty
                    if len(t) >= min_members:
                        nxt[kx + ky[-1:]] = t
        total += len(nxt)
        if total > MAX_ITEMSETS:
            # shortcut: plain Apriori enumerates every subset of a big core; switch to closed-itemset mining (LCM) if this bites
            raise GuessError(f"more than {MAX_ITEMSETS} shared-item sets; raise minMembers or minItems")
        level = nxt
    # each member set's closure (all items its members share) is a maximal core; closed pairs never nest
    cores = {}
    for t in set(frequent):
        items = frozenset.intersection(*(frozenset(fans[a]) for a in t))
        cores[items] = t
    out = [(sorted(t, key=_key), sorted(i, key=_key)) for i, t in cores.items()]
    out.sort(key=lambda c: (-len(c[0]) * len(c[1]), -len(c[0]), [_key(x) for x in c[0]]))
    return out


def _key(n):
    return getattr(n, "_id", 0)


def sign_of(e, field):
    f = e._g.edge_schema.get(field)
    v = e._vals.get(field, f.default if f is not None else None)     # Edge.sign = 1 sets a default
    if isinstance(v, str):
        s = v.strip().lower()
        if s in ("+", "positive", "pos", "friend", "1", "+1"):
            return 1
        if s in ("-", "negative", "neg", "enemy", "-1", "−"):
            return -1
        raise GuessError(f"edge {e!r}: don't know the sign {v!r}")
    if v is None or v == 0:
        raise GuessError(f"edge {e!r} has no sign (field {field!r})")
    return 1 if v > 0 else -1


BALANCE = ("+++", "++-", "+--", "---")
BALANCED = {"+++": True, "++-": False, "+--": True, "---": False}


def triad_census(gr, field):
    """Undirected signed triangles: {type: [triangles as edge lists]}, the
    positive-edge fraction, the pair count. A pair joined by both a positive
    and a negative edge counts as negative."""
    sg, edges = {}, defaultdict(list)
    for e in gr._edges_list():
        if e._n1 is e._n2:
            continue
        key = frozenset((e._n1, e._n2))
        s = sign_of(e, field)
        sg[key] = min(sg.get(key, s), s)
        edges[key].append(e)
    nb = defaultdict(set)
    for key in sg:
        a, b = tuple(key)
        nb[a].add(b)
        nb[b].add(a)
    rank = {n: (len(nb[n]), n._id) for n in nb}
    out = {t: [] for t in BALANCE}
    for a in nb:
        hi = {b for b in nb[a] if rank[b] > rank[a]}
        for b in hi:
            for c in hi & nb[b]:
                if rank[c] > rank[b]:
                    pairs = (frozenset((a, b)), frozenset((b, c)), frozenset((a, c)))
                    neg = sum(sg[p] < 0 for p in pairs)
                    out[BALANCE[neg]].append([e for p in pairs for e in edges[p]])
    pos = sum(1 for s in sg.values() if s > 0)
    return out, (pos / len(sg) if sg else 0.0), sg


def _status(arrow_out, s):
    """Status of X's neighbor n relative to X from the edge between them:
    X +-> n or n --> X: n is higher (+1); X --> n or n +-> X: n is lower (-1)."""
    return s if arrow_out else -s


def contextual_links(gr, field):
    """Leskovec et al.'s 16 contextualized links: for each directed edge A -> B
    and each X linked to both, the type is the direction and sign of the A-X
    edge and of the X-B edge. Returns {type: [(edge A->B, edge A-X, edge X-B)]},
    the generative baseline (share of each node's out-links that are positive)
    and the receptive one (share of in-links)."""
    out, inn = defaultdict(list), defaultdict(list)   # node -> [(other, edge)] by direction
    gen, rec = defaultdict(list), defaultdict(list)
    directed = [e for e in gr._edges_list() if e._directed and e._n1 is not e._n2]
    for e in directed:
        s = sign_of(e, field)
        out[e._n1].append((e._n2, e))
        inn[e._n2].append((e._n1, e))
        gen[e._n1].append(s > 0)
        rec[e._n2].append(s > 0)
    pg = {n: sum(v) / len(v) for n, v in gen.items()}
    pr = {n: sum(v) / len(v) for n, v in rec.items()}
    types = defaultdict(list)
    for ab in directed:
        a, b = ab._n1, ab._n2
        ax = defaultdict(list)       # X -> [(A's edge goes out to X, edge)]
        for x, e in out[a]:
            ax[x].append((True, e))
        for x, e in inn[a]:
            ax[x].append((False, e))
        xb = defaultdict(list)       # X -> [(X's edge goes out to B, edge)]
        for x, e in inn[b]:
            xb[x].append((True, e))
        for x, e in out[b]:
            xb[x].append((False, e))
        for x in ax.keys() & xb.keys():
            if x is a or x is b:
                continue
            for d1, e1 in ax[x]:
                for d2, e2 in xb[x]:
                    types[(d1, sign_of(e1, field), d2, sign_of(e2, field))].append((ab, e1, e2))
    return types, pg, pr


def link_label(t):
    d1, s1, d2, s2 = t
    p1, p2 = "+" if s1 > 0 else "-", "+" if s2 > 0 else "-"
    return f"A {p1}> X" if d1 else f"A <{p1} X", f"X {p2}> B" if d2 else f"X <{p2} B"


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def g():
        return session.graph

    def table(rows):
        from .outformats import Formatted, to_format
        return Formatted(rows, to_format(session, "table"))

    def fname(f):
        return str(getattr(f, "name", f))

    @cmd
    def sharedItemGroups(field=None, members=None, items=None, minMembers=3, minItems=2, name="shared_group"):
        """Find groups of member nodes that ALL link to the same items:
        complete bipartite cores, such as three people sharing the same two
        phones, or (on the web) pages that all link to the same few sites.
        Only maximal groups are kept: adding a member or an item breaks them.
        Returns a table, biggest first; pointing at a cell shows the group.
        Apriori search (as SNAP's trawling): stops past 200,000 candidate
        item sets, so very large cores need higher minimums.

        Arguments:
            field       a node field splitting nodes into kinds (default: a
                        directed graph's sources are members of the nodes they
                        point to, Kumar et al.'s trawling, and an undirected
                        graph's nodes are members of their neighbors)
            members     the field value of the member nodes (default: the
                        first value when there are two)
            items       the field value(s) of the item nodes (default: every
                        other value)
            minMembers  the fewest members a group may have
            minItems    the fewest items they must all share
            name        the node field that gets each node's group (0 = the
                        biggest, -1 = none; a node in several keeps the
                        biggest); name_role gets "member" or "item"

        Example: sharedItemGroups(kind, "person", ["phone", "address"])"""
        gr = g()
        mm, mi = int(minMembers), int(minItems)
        if mm < 1 or mi < 1:
            raise GuessError("minMembers and minItems must be at least 1")
        fans = defaultdict(set)
        if field is not None:
            f = as_field(gr, field, "sharedItemGroups", (NODE,))
            kinds = sorted({f.get(x) for x in gr._nodes_list() if f.get(x) is not None}, key=str)
            if members is None:
                if len(kinds) != 2:
                    raise GuessError(f"field {f.name} has {len(kinds)} values; say which are members, "
                                     f"e.g. sharedItemGroups({f.name}, {str(kinds[0]) if kinds else 'x'!r})")
                members = kinds[0]
            if members not in kinds:
                raise GuessError(f"no node has {f.name} == {members!r} (values: {', '.join(map(repr, kinds[:12]))})")
            want = ({items} if isinstance(items, str) else set(items)) if items is not None else set(kinds) - {members}
            for e in gr._edges_list():
                for a, b in ((e._n1, e._n2), (e._n2, e._n1)):
                    if f.get(a) == members and f.get(b) in want and f.get(b) != members:
                        fans[a].add(b)
        else:
            directed = any(e._directed for e in gr._edges_list())
            for e in gr._edges_list():
                if e._n1 is e._n2:
                    continue
                fans[e._n1].add(e._n2)
                if not (directed and e._directed):
                    fans[e._n2].add(e._n1)
        cores = find_cores(fans, mm, mi)
        fc = gr.addNodeField(fname(name), INT, -1)
        fc.categorical = True
        fr = gr.addNodeField(fname(name) + "_role", STRING, "")
        for n in gr._nodes_list():
            fc.set(n, -1)
            fr.set(n, "")
        rows = []
        for k in range(len(cores) - 1, -1, -1):      # backwards, so the biggest group wins a shared node
            L, R = cores[k]
            for n in L:
                fc.set(n, k)
                fr.set(n, "member")
            for n in R:
                fc.set(n, k)
                fr.set(n, "item")
        for k, (L, R) in enumerate(cores):
            rset = set(R)
            between = [e for a in L for e in a._inc.values() if e.opposite(a) in rset]
            rows.append({"group": k, "members": len(L), "items": len(R),
                         "who": GSet(L, annotation=f"group {k} members"),
                         "shared": GSet(R, annotation=f"group {k} items"),
                         "_links": {"group": L + R + between, "members": L, "items": R}})
        print(f"{len(cores)} groups of >= {mm} members sharing >= {mi} items ({fc.name}, {fr.name})")
        return table(rows)

    @cmd
    def signedTriads(sign="sign", trials=0, seed=0, test="auto"):
        """Count the triangles of a signed network by their signs and say which
        are more or less common than chance (Leskovec, Huttenlocher &
        Kleinberg 2010). Pointing at a count shows the edges.

        Arguments:
            sign    the edge field of signs: +1/-1 or "+"/"-"
            trials  for test="balance", shuffle the signs this many times
                    instead of using the formula (0: the formula)
            seed    random seed for the shuffles
            test    "balance", "status" or "auto" (status for directed
                    graphs, balance otherwise); see below

        test="balance" counts +++, ++-, +-- and --- triangles and compares
        each with the count expected if the same share of positive edges were
        placed at random: surprise is that difference in standard deviations
        (above 2 or below -2 is unlikely by chance). Balance theory ("the
        enemy of my enemy is my friend") predicts +++ and +-- above chance,
        ++- and --- below.
        test="status" looks at each link A -> B in the context of every X
        linked to both (16 kinds of context: direction and sign of A-X and
        X-B). Status theory reads A +> X as "X is above A" and A -> X
        negative as "X is below A"; it predicts the sign of A -> B against
        A's usual share of positive links (generative surprise) and B's usual
        share of positive links received (receptive surprise). Each row says
        whether balance and status got that context right."""
        gr = g()
        field = fname(sign)
        if field not in gr.edge_schema:
            raise GuessError(f"there's no edge field {field!r}; signs go in an edge field of +1/-1 or \"+\"/\"-\"")
        test = str(test).lower()
        if test == "auto":
            test = "status" if any(e._directed for e in gr._edges_list()) else "balance"
        if test == "balance":
            return table(balance_rows(gr, field, int(trials), seed))
        if test == "status":
            return table(status_rows(gr, field))
        raise GuessError('test should be "balance", "status" or "auto"')

    def balance_rows(gr, field, trials, seed):
        tri, p, sg = triad_census(gr, field)
        n = sum(len(v) for v in tri.values())
        obs = np.array([len(tri[t]) for t in BALANCE], float)
        if trials > 0:
            # shuffle signs over the same pairs: the same triangles, random signs
            keys, signs = list(sg), np.array([sg[k] for k in sg])
            idx = {k: i for i, k in enumerate(keys)}
            tris = [[idx[frozenset((x._n1, x._n2))] for x in _pairs(es)] for t in BALANCE for es in tri[t]]
            T = np.array(tris, int).reshape(-1, 3)
            rng = np.random.default_rng(seed)
            sims = np.zeros((trials, 4))
            for r in range(trials):
                neg = (rng.permutation(signs)[T] < 0).sum(1) if len(T) else np.zeros(0, int)
                sims[r] = np.bincount(neg, minlength=4)[:4]
            exp, sd = sims.mean(0), sims.std(0)
        else:
            pk = np.array([math.comb(3, k) * p ** (3 - k) * (1 - p) ** k for k in range(4)])
            exp, sd = n * pk, np.sqrt(n * pk * (1 - pk))
        rows = []
        for k, t in enumerate(BALANCE):
            z = (obs[k] - exp[k]) / sd[k] if sd[k] > 0 else 0.0
            es = list({id(e): e for tr in tri[t] for e in tr}.values())
            rows.append({"triad": t, "count": int(obs[k]), "share": round(obs[k] / n, 4) if n else 0.0,
                         "expected": round(float(exp[k]), 2), "surprise": round(float(z), 2),
                         "balanced": BALANCED[t], "_links": {"triad": es, "count": es}})
        print(f"{n} triangles; {p:.1%} of linked pairs positive"
              + (f"; expected from {trials} shuffles" if trials > 0 else ""))
        return rows

    def status_rows(gr, field):
        types, pg, pr = contextual_links(gr, field)
        rows = []
        for t in sorted(types, key=lambda t: (not t[0], -t[1], not t[2], -t[3])):
            inst = types[t]
            pos = sum(sign_of(ab, field) > 0 for ab, _, _ in inst)
            g_exp = sum(pg[ab._n1] for ab, _, _ in inst)
            g_var = sum(pg[ab._n1] * (1 - pg[ab._n1]) for ab, _, _ in inst)
            r_exp = sum(pr[ab._n2] for ab, _, _ in inst)
            r_var = sum(pr[ab._n2] * (1 - pr[ab._n2]) for ab, _, _ in inst)
            sg_ = (pos - g_exp) / math.sqrt(g_var) if g_var > 0 else 0.0
            sr_ = (pos - r_exp) / math.sqrt(r_var) if r_var > 0 else 0.0
            d1, s1, d2, s2 = t
            st_b = _status(d2, s2)           # B relative to X: generative surprise should share its sign
            st_a = _status(not d1, s1)       # A relative to X: receptive surprise should have the opposite sign
            bal = s1 * s2
            ax, xb = link_label(t)
            abs_ = list({id(ab): ab for ab, _, _ in inst}.values())
            ctx = list({id(e): e for _, e1, e2 in inst for e in (e1, e2)}.values())
            rows.append({"A-X": ax, "X-B": xb, "count": len(inst), "positive": round(pos / len(inst), 3),
                         "generative": round(sg_, 2), "receptive": round(sr_, 2),
                         "status": (_agrees(sg_, st_b) and _agrees(sr_, -st_a)),
                         "balance": _agrees(sg_, bal),
                         "_links": {"A-X": ctx, "X-B": ctx, "count": abs_, "positive": [ab for ab in abs_ if sign_of(ab, field) > 0]}})
        n = sum(r["count"] for r in rows)
        print(f"{n} links A -> B in context; status right in {sum(r['status'] for r in rows)} of {len(rows)} contexts, "
              f"balance in {sum(r['balance'] for r in rows)}")
        return rows

    def _pairs(es):
        seen = {}
        for e in es:
            seen.setdefault(frozenset((e._n1, e._n2)), e)
        return list(seen.values())


def _agrees(surprise, predicted):
    return surprise * predicted > 0
