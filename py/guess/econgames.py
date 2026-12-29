"""Network games from economics, written from the papers:

    pairwiseStability()       which links players would add or cut, the efficient
                              network and the price of anarchy (Jackson & Wolinsky 1996)
    myersonValue()            each node's fair share of what the network produces:
                              the Shapley value of the graph-restricted game (Myerson 1977)
    publicGoodsEquilibrium()  who invests and who free-rides in local public goods
                              (Bramoulle & Kranton 2007)
    diffusionCentrality()     how often news starting at a node is heard
                              (Banerjee, Chandrasekhar, Duflo & Jackson 2013)
    oneSidedLinks()           Nash networks when one side pays for each link
                              (Bala & Goyal 2000)
    evolveGame(game)          a 2 x 2 game (prisoner's dilemma, ...) played with the
                              neighbours; strategies spread by imitation or best response
    nashEquilibria(game)      every pure Nash equilibrium of a game on the network

Direction, parallel edges and self-loops are ignored except by
diffusionCentrality and oneSidedLinks. Pure Python and numpy: meant for up to a few hundred nodes
(myersonValue's exact count, up to 16).
"""
import math
import random

import numpy as np

from .dynamics import History
from .model import DOUBLE, NODE, STRING, GuessError, Node, as_field, check_time, progress

MODELS = ("connections", "coauthor", "rnd")
BRUTE = 6           # pairwiseStability(model="rnd") finds the efficient network by brute force up to this n
VALUES = ("pairs", "size")
EXACT = 16          # myersonValue enumerates every coalition up to this many nodes
EPS = 1e-12
GAME_RULES = ("fermi", "imitate", "best", "logit")
ACTIONS = "CD"      # evolveGame and nashEquilibria: action 0 is C (row and column 0 of the game), 1 is D


def simple(gr):
    """Nodes and a list of neighbour sets (undirected, no loops or parallels)."""
    nodes = gr._nodes_list()
    idx = {v: i for i, v in enumerate(nodes)}
    adj = [set() for _ in nodes]
    for e in gr._edges_list():
        a, b = idx[e._n1], idx[e._n2]
        if a != b:
            adj[a].add(b)
            adj[b].add(a)
    return nodes, adj


def bfs(adj, s):
    dist = np.full(len(adj), np.inf)
    dist[s] = 0
    frontier, d = [s], 0
    while frontier:
        d += 1
        nxt = []
        for v in frontier:
            for w in adj[v]:
                if dist[w] == np.inf:
                    dist[w] = d
                    nxt.append(w)
        frontier = nxt
    return dist


def utility(model, adj, i, delta, cost):
    """Jackson & Wolinsky's payoffs. connections: sum over reachable j of
    delta^d(i,j) minus cost per link; coauthor: sum over neighbours j of
    1/n_i + 1/n_j + 1/(n_i n_j) minus cost per link (n = degree). rnd (Goyal
    & Joshi 2003): delta is (alpha, c0, gamma); marginal cost c_i = c0 -
    gamma deg(i), Cournot quantity q_i = (alpha - n c_i + sum_j!=i c_j)/(n+1),
    profit q_i^2 minus cost per link."""
    ni = len(adj[i])
    if model == "rnd":
        alpha, c0, gamma = delta
        n = len(adj)
        q = (alpha - c0 + (n + 1) * gamma * ni - gamma * sum(map(len, adj))) / (n + 1)
        return q * q - cost * ni
    if model == "connections":
        d = bfs(adj, i)
        d[i] = np.inf
        return float(np.sum(delta ** d)) - cost * ni
    if ni == 0:
        return 0.0
    return sum(1 / ni + 1 / len(adj[j]) + 1 / (ni * len(adj[j])) for j in adj[i]) - cost * ni


def moves(model, adj, delta, cost):
    """(utilities, cuts [(i, j): i gains by cutting ij], adds [(i, j)])."""
    n = len(adj)
    u = np.array([utility(model, adj, i, delta, cost) for i in range(n)])
    cuts = []
    for i in range(n):
        for j in [j for j in adj[i] if j > i]:
            adj[i].discard(j), adj[j].discard(i)
            gi, gj = utility(model, adj, i, delta, cost) - u[i], utility(model, adj, j, delta, cost) - u[j]
            adj[i].add(j), adj[j].add(i)
            cuts += [(i, j)] if gi > EPS else []
            cuts += [(j, i)] if gj > EPS else []
    if model == "connections":
        D = np.array([bfs(adj, i) for i in range(n)]) if n else np.zeros((0, 0))
        gain = np.zeros((n, n))           # gain[i, j]: i's gain from adding ij; d'(i,k) = min(d(i,k), 1 + d(j,k))
        for i in range(n):
            E = delta ** np.minimum(D[i][None, :], 1 + D)
            E[:, i] = 0
            gain[i] = E.sum(1) - (u[i] + cost * len(adj[i])) - cost
    adds = []
    for i in range(n):
        for j in range(i + 1, n):
            if j in adj[i]:
                continue
            if model == "connections":
                gi, gj = gain[i, j], gain[j, i]
            else:
                adj[i].add(j), adj[j].add(i)
                gi, gj = utility(model, adj, i, delta, cost) - u[i], utility(model, adj, j, delta, cost) - u[j]
                adj[i].discard(j), adj[j].discard(i)
            if gi >= -EPS and gj >= -EPS and max(gi, gj) > EPS:
                adds.append((i, j))
    return u, cuts, adds


def efficient(model, n, delta, cost):
    """(value, shape) of the efficient network. connections: complete, star or
    empty (Jackson & Wolinsky, Proposition 1), whichever is worth most;
    coauthor: separate pairs (one path of three when n is odd) or empty."""
    if model == "connections":
        options = [(0.0, "empty")]
        if n >= 2:
            options += [(2 * (n - 1) * (delta - cost) + (n - 1) * (n - 2) * delta ** 2, "star"),
                        (n * (n - 1) * (delta - cost), "complete")]
    else:
        options = [(0.0, "empty")]
        if n >= 2:
            options.append(((n - 1 if n % 2 else n) * (3 - cost), "pairs"))
        if n >= 3 and n % 2:
            options.append(((n - 3) * (3 - cost) + 8 - 4 * cost, "pairs"))
    return max(options, key=lambda o: o[0])


def shape_of(adj):
    """A name for an undirected network's shape."""
    n = len(adj)
    deg = sorted(map(len, adj), reverse=True)
    if not deg[0]:
        return "empty"
    if deg[0] == n - 1 and sum(deg) == 2 * (n - 1):
        return "complete" if n == 2 else "star"
    k = sum(d > 0 for d in deg)
    if all(d in (0, k - 1) for d in deg):
        return "complete" if k == n else "dominant group + isolates"
    return "other"


def efficient_brute(model, n, delta, cost):
    """(value, shape) of the most valuable network on n nodes, trying them all."""
    pairs = [(i, j) for i in range(n) for j in range(i + 1, n)]
    best = (-math.inf, "empty")
    for bits in range(1 << len(pairs)):
        adj = [set() for _ in range(n)]
        for k, (i, j) in enumerate(pairs):
            if bits >> k & 1:
                adj[i].add(j), adj[j].add(i)
        v = sum(utility(model, adj, i, delta, cost) for i in range(n))
        if v > best[0] + EPS:
            best = (v, shape_of(adj))
    return best


class Stability:
    """pairwiseStability's result."""

    def __init__(self, **kw):
        self.__dict__.update(kw)

    def __repr__(self):
        lines = [f"{'pairwise stable' if self.stable else 'not pairwise stable'} ({self.model} model): "
                 f"{len(self.cut)} links someone wants to cut, {len(self.add)} pairs that would add a link",
                 f"value {self.value:.4g}; " + (f"efficient {self.efficient:.4g} ({self.efficientShape})"
                                                 if self.efficient is not None else
                                                 f"efficient network not computed (only up to {BRUTE} nodes)")
                 + (f"; price of anarchy {self.priceOfAnarchy:.4g}" if self.priceOfAnarchy is not None else "")]
        if self.steps:
            lines.append(f"{self.steps} improving steps, ended {'stable' if self.stable else 'not yet stable'}")
        return "\n".join(lines)


class Shares(dict):
    """myersonValue's result: {node: value}, highest first, with .exact,
    .samples and .total (what the whole network produces)."""


class PublicGoods:
    """publicGoodsEquilibrium's result."""

    def __init__(self, **kw):
        self.__dict__.update(kw)

    def __repr__(self):
        s = (f"total effort {self.total:.4g}; {self.investing} of {self.n} invest, "
             f"{self.freeRiding:.0%} free-ride; {'a' if self.nash else 'not a'} Nash equilibrium")
        if self.method == "dynamics":
            s += f"; {'settled' if self.converged else 'did not settle'} after {self.rounds} rounds"
        if self.distinct is not None:
            s += (f"\n{self.distinct} distinct equilibria in {self.trials} random orders, "
                  f"total effort {self.effortRange[0]:.4g} to {self.effortRange[1]:.4g}")
        return s


def shapley_exact(n, nbmask, comp_value):
    """Myerson values by the Shapley formula over all 2^n coalitions."""
    cache = {}
    V = np.zeros(1 << n)
    for mask in range(1, 1 << n):
        rest, total = mask, 0.0
        while rest:
            comp = frontier = rest & -rest
            while frontier:
                b = frontier & -frontier
                frontier ^= b
                new = nbmask[b.bit_length() - 1] & rest & ~comp
                comp |= new
                frontier |= new
            rest &= ~comp
            if comp not in cache:
                cache[comp] = comp_value(comp)
            total += cache[comp]
        V[mask] = total
    masks = np.arange(1 << n)
    pc = np.zeros(1 << n, dtype=int)
    for i in range(n):
        pc += (masks >> i) & 1
    w = np.array([math.factorial(s) * math.factorial(n - s - 1) / math.factorial(n) for s in range(n)])
    phi = np.zeros(n)
    for i in range(n):
        out = masks[((masks >> i) & 1) == 0]
        phi[i] = np.sum(w[pc[out]] * (V[out | (1 << i)] - V[out]))
    return phi, float(V[-1])


def shapley_sampled(n, adj, members_value, samples, seed):
    """Myerson values averaged over random orders of arrival (union-find components)."""
    rng = random.Random(seed)
    phi = np.zeros(n)
    order = list(range(n))
    for t in range(samples):
        if t % 50 == 0:
            check_time()
            progress(t, samples, "samples")
        rng.shuffle(order)
        parent, members, val = {}, {}, {}

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        for i in order:
            roots = {find(j) for j in adj[i] if j in parent}
            parent[i] = i
            group = [i]
            before = 0.0
            for r in roots:
                parent[r] = i
                group += members.pop(r)
                before += val.pop(r)
            members[i], val[i] = group, members_value(group)
            phi[i] += val[i] - before
    return phi / samples


ONE_SIDED_EXACT = 12    # oneSidedLinks finds exact best responses (every subset of links) up to this many nodes


def sponsored_reach(links, i, flow):
    """How many other nodes i gets information from. links[v]: the set v sponsors.
    two-way: along links either way; one-way: from a sponsor to whom it links."""
    n = len(links)
    if flow == "two-way":
        adj = [set(ts) for ts in links]
        for v, ts in enumerate(links):
            for t in ts:
                adj[t].add(v)
    else:
        adj = links
    seen, queue = {i}, [i]
    for v in queue:
        for w in adj[v]:
            if w not in seen:
                seen.add(w)
                queue.append(w)
    return len(seen) - 1


def best_responses(links, i, flow, cost, exact):
    """(best payoff, the link sets reaching it). Exact: every subset of the
    others; otherwise single additions or drops, repeated while they help."""
    n = len(links)
    mine = links[i]

    def pay(S):
        links[i] = S
        return sponsored_reach(links, i, flow) - cost * len(S)
    others = [j for j in range(n) if j != i]
    try:
        if exact:
            best, sets = -math.inf, []
            for bits in range(1 << len(others)):
                S = frozenset(others[k] for k in range(len(others)) if bits >> k & 1)
                v = pay(S)
                if v > best + EPS:
                    best, sets = v, [S]
                elif v > best - EPS:
                    sets.append(S)
            return best, sets
        S, best = frozenset(mine), pay(frozenset(mine))
        while True:
            v, T = max((pay(S ^ {j}), S ^ {j}) for j in others)
            if v <= best + EPS:
                return best, [S]
            S, best = frozenset(T), v
    finally:
        links[i] = mine


def sponsor_shape(links):
    """empty, center-sponsored star, periphery-sponsored star, star, wheel or other."""
    n = len(links)
    pairs = [(v, t) for v, ts in enumerate(links) for t in ts]
    if not pairs:
        return "empty"
    und = {frozenset(p) for p in pairs}
    if len(und) == len(pairs) == n - 1:
        for c in range(n):
            if all(c in p for p in und):
                if all(v == c for v, _ in pairs):
                    return "center-sponsored star"
                if all(t == c for _, t in pairs):
                    return "periphery-sponsored star"
                return "star"
    if len(pairs) == n and all(len(ts) == 1 for ts in links):
        v, seen = 0, set()
        while v not in seen:
            seen.add(v)
            v = next(iter(links[v]))
        if len(seen) == n:
            return "wheel"
    return "other"


class OneSided:
    """oneSidedLinks' result."""

    def __init__(self, **kw):
        self.__dict__.update(kw)

    def __repr__(self):
        s = (f"{('a strict Nash network' if self.strict else 'a Nash network') if self.nash else 'not a Nash network'}"
             f" ({self.flow} flow, cost {self.cost:g}; "
             f"{'exact best responses' if self.exact else 'single-link changes only'}): {self.shape}")
        if self.steps:
            s += f"\n{self.steps} best-response steps, {self.changes} of them changed someone's links"
        return s


class Equilibria(list):
    """nashEquilibria's result: a list of {node: action}."""

    def __repr__(self):
        head = f"{len(self)} pure Nash equilibri{'um' if len(self) == 1 else 'a'}"
        rows = [", ".join(f"{v._name} {a}" for v, a in eq.items()) for eq in self[:10]]
        return "\n".join([head] + rows + (["..."] if len(self) > 10 else []))

    def __guess_segment__(self):
        return {"g": [repr(self)]}


def game_matrix(game, what):
    try:
        M = [[float(game[a][b]) for b in (0, 1)] for a in (0, 1)]
    except (TypeError, ValueError, IndexError, KeyError):
        raise GuessError(f"{what}: game should be a 2 x 2 payoff table, [[R, S], [T, P]] (C first, then D)") from None
    if len(game) != 2 or any(len(r) != 2 for r in game):
        raise GuessError(f"{what}: game should be a 2 x 2 payoff table, [[R, S], [T, P]] (C first, then D)")
    return M


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def store(nodes, values, name):
        f = session.graph.addNodeField(str(getattr(name, "name", name)), DOUBLE, 0.0)
        for v, x in zip(nodes, values):
            f.set(v, float(x))
        return f

    @cmd
    def pairwiseStability(model="connections", delta=0.5, cost=0.2, steps=0, seed=0, show=True, alpha=None,
                          gamma=1.0, c0=None):
        """Checks whether anyone wants to change the network, as in Jackson &
        Wolinsky's (1996) strategic network formation: a network is pairwise
        stable when no node gains by cutting one of its links and no two
        unlinked nodes would both like a link between them (one strictly, the
        other at least weakly). Also gives the network's total value, the most
        valuable (efficient) network for this many nodes, and the price of
        anarchy (efficient / actual value). Stores each node's payoff in the
        node field utility. With steps, players act: each step makes one
        improving cut or addition chosen at random (a change undo() takes back)
        until the network is stable or the steps run out. "rnd" is Goyal &
        Joshi's (2003) R&D network among Cournot firms: with free links the
        complete network is the only stable one; with moderate costs a
        dominant group forms and the rest stay isolated. Its efficient network
        is found by trying every network, so only up to 6 firms (None above).
            pairwiseStability()
            pairwiseStability(delta=0.6, cost=0.1, steps=200)
            pairwiseStability(model="coauthor", cost=0)

        Arguments:
            model  the payoffs: "connections", a node gets delta^d from each node
                   d steps away and pays cost for each of its links;
                   "coauthor", a node gets 1/n_i + 1/n_j + 1/(n_i n_j) from each
                   coauthor j (n = number of coauthors) and pays cost per link;
                   "rnd", firms whose links are R&D collaborations: each link
                   cuts a firm's marginal cost by gamma, c_i = c0 - gamma
                   deg(i); they compete in quantities (Cournot) facing price
                   alpha - total quantity, so q_i = (alpha - n c_i + sum of the
                   others' c_j) / (n + 1); profit is q_i^2 minus cost per link
            delta  for "connections": how much a link's value survives each
                   step, between 0 and 1 (default 0.5)
            cost   the cost of each link to each of its ends (default 0.2)
            steps  the most improving changes to make (default 0: only check)
            seed   random seed for the changes
            show   true prints the summary
            alpha  for "rnd": the demand intercept (default c0 + gamma n^2;
                   it must exceed c0 + gamma (n-1)(n-2) so that every firm
                   produces in every network)
            gamma  for "rnd": the cost cut per collaboration (default 1)
            c0     for "rnd": a firm's marginal cost with no collaborations
                   (default gamma (n-1), so costs never go below 0)"""
        model = str(model).lower()
        if model not in MODELS:
            raise GuessError('model should be "connections", "coauthor" or "rnd"')
        delta, cost = float(delta), float(cost)
        if model == "connections" and not 0 < delta < 1:
            raise GuessError("delta should be between 0 and 1")
        gr = session.graph
        nodes, adj = simple(gr)
        n = len(nodes)
        if n < 2:
            raise GuessError("pairwiseStability needs at least two nodes")
        if n > 1000:
            # shortcut: every pair is checked with full BFS; incremental distances would scale further
            raise GuessError(f"pairwiseStability handles up to 1,000 nodes (this graph has {n})")
        if model == "rnd":
            gamma = float(gamma)
            c0 = gamma * (n - 1) if c0 is None else float(c0)
            alpha = c0 + gamma * n * n if alpha is None else float(alpha)
            if c0 < gamma * (n - 1):
                raise GuessError(f"c0 should be at least gamma (n-1) = {gamma * (n - 1):g}, or costs go below 0")
            if alpha <= c0 + gamma * (n - 1) * (n - 2):
                raise GuessError(f"alpha should exceed c0 + gamma (n-1)(n-2) = {c0 + gamma * (n - 1) * (n - 2):g}, "
                                 "or some firm stops producing")
            delta = (alpha, c0, gamma)          # the rnd payoffs' parameters travel in delta
        before = {(i, j) for i in range(n) for j in adj[i] if i < j}
        rng = random.Random(seed)
        taken = 0
        u, cuts, adds = moves(model, adj, delta, cost)
        while taken < int(steps) and (cuts or adds):
            check_time()
            pick = rng.randrange(len(cuts) + len(adds))
            if pick < len(cuts):
                i, j = cuts[pick]
                adj[i].discard(j), adj[j].discard(i)
            else:
                i, j = adds[pick - len(cuts)]
                adj[i].add(j), adj[j].add(i)
            taken += 1
            u, cuts, adds = moves(model, adj, delta, cost)
        if taken:
            after = {(i, j) for i in range(n) for j in adj[i] if i < j}
            idx, gone = {v: i for i, v in enumerate(nodes)}, before - after
            gr.remove([e for e in gr._edges_list() if e._n1 is not e._n2 and
                       tuple(sorted((idx[e._n1], idx[e._n2]))) in gone])
            for i, j in sorted(after - before):
                gr.addEdge(nodes[i], nodes[j], False)
        edge = {}
        for e in gr._edges_list():
            edge.setdefault(frozenset((e._n1, e._n2)), e)
        store(nodes, u, "utility")
        value = float(u.sum())
        if model != "rnd":
            best, shape = efficient(model, n, delta, cost)
        else:
            best, shape = efficient_brute(model, n, delta, cost) if n <= BRUTE else (None, None)
        out = Stability(model=model, stable=not cuts and not adds,
                        cut=[(nodes[i], edge[frozenset((nodes[i], nodes[j]))]) for i, j in cuts],
                        add=[(nodes[i], nodes[j]) for i, j in adds], value=value,
                        efficient=None if best is None else float(best), efficientShape=shape,
                        priceOfAnarchy=best / value if best is not None and value > EPS else None, steps=taken,
                        shape=shape_of(adj))
        if show:
            print(repr(out))
        return out

    @cmd
    def myersonValue(value="pairs", samples=None, seed=0, name="myerson"):
        """Shares out what the network produces fairly, by Myerson's (1977)
        value: a group of nodes produces the sum of v(C) over the connected
        pieces C it forms using only links among themselves, and each node gets
        its Shapley value in that game: its average extra contribution over
        every order in which the nodes could arrive. Nodes that hold the
        network together get more. Exact (every coalition) up to 16 nodes,
        estimated from random orders above that. Stores the node field and
        returns {node: value}, highest first, with .exact and .total (the values
        add up to it).
            myersonValue()
            myersonValue("size")
            myersonValue(lambda c: len(c) ** 1.5, samples=5000)

        Arguments:
            value    what a connected piece C produces: "pairs", its connected
                     pairs |C|(|C|-1)/2; "size", |C|^2; or a function given the
                     list of C's nodes that returns a number
            samples  the random orders to average over (default 2000); given,
                     they are used even for 16 nodes or fewer
            seed     random seed for the orders
            name     the node field for the result"""
        if callable(value):
            fn = value
        elif str(value) in VALUES:
            fn = None
            size_value = (lambda s: s * (s - 1) / 2) if value == "pairs" else (lambda s: float(s * s))
        else:
            raise GuessError('value should be "pairs", "size" or a function of a list of nodes')
        nodes, adj = simple(session.graph)
        n = len(nodes)
        if not n:
            raise GuessError("the graph has no nodes")

        def members_value(group):
            return size_value(len(group)) if fn is None else float(fn([nodes[i] for i in group]))
        exact = samples is None and n <= EXACT
        if exact:
            nbmask = [sum(1 << j for j in a) for a in adj]
            phi, total = shapley_exact(n, nbmask, lambda m: size_value(m.bit_count()) if fn is None else
                                       float(fn([nodes[i] for i in range(n) if m >> i & 1])))
            how = f"exact over all {2 ** n:,} coalitions"
        else:
            k = int(samples) if samples is not None else 2000
            if k < 1:
                raise GuessError("samples should be at least 1")
            phi = shapley_sampled(n, adj, members_value, k, seed)
            seen, total = set(), 0.0
            for s in range(n):
                if s not in seen:
                    comp = [s]
                    seen.add(s)
                    for v in comp:
                        comp += [w for w in adj[v] if w not in seen and not seen.add(w)]
                    total += members_value(comp)
            how = f"estimated from {k:,} random orders"
        store(nodes, phi, name)
        out = Shares(sorted(((nodes[i], float(phi[i])) for i in range(n)), key=lambda p: -p[1]))
        out.exact, out.samples, out.total = exact, None if exact else k, total
        print(f"Myerson value ({how}); the network produces {total:.4g}")
        return out

    @cmd
    def publicGoodsEquilibrium(method="specialized", order="degree", start=None, delta=1.0, trials=0, seed=0,
                               name="invests"):
        """Who invests and who free-rides when effort benefits the neighbours, as
        in Bramoulle & Kranton's (2007) local public goods: each node wants
        one unit in total from its own effort plus delta times its neighbours',
        so its best effort is max(0, 1 - delta x (sum of neighbours' efforts)).
        "specialized" builds an equilibrium where some invest fully and the rest
        free-ride: the investors are a maximal independent set (no two
        neighbours, everyone else next to one), which is a Nash equilibrium
        when delta is 1. "dynamics" lets each node in turn play its best
        response until no one changes. Stores each node's effort and returns
        the total effort, how many invest and the share free-riding.
            publicGoodsEquilibrium()
            publicGoodsEquilibrium(order="random", trials=200)
            publicGoodsEquilibrium("dynamics", delta=0.5)

        Arguments:
            method  "specialized" (investors 1, others 0) or "dynamics" (best
                    responses in turn)
            order   the order nodes are taken in: "degree", lowest degree first
                    (ties by position), or "random"
            start   for "dynamics": a node field of starting efforts (default 0)
            delta   how much a neighbour's effort substitutes for one's own
                    (default 1)
            trials  for "specialized": also try this many random orders and
                    count the distinct equilibria found and their range of
                    total effort
            seed    random seed for "random" orders and trials
            name    the node field for the efforts"""
        method, order = str(method).lower(), str(order).lower()
        if method not in ("specialized", "dynamics"):
            raise GuessError('method should be "specialized" or "dynamics"')
        if order not in ("degree", "random"):
            raise GuessError('order should be "degree" or "random"')
        delta = float(delta)
        gr = session.graph
        nodes, adj = simple(gr)
        n = len(nodes)
        if not n:
            raise GuessError("the graph has no nodes")
        rng = random.Random(seed)

        def sequence(how):
            seq = list(range(n))
            if how == "random":
                rng.shuffle(seq)
            else:
                seq.sort(key=lambda i: (len(adj[i]), i))
            return seq

        def mis(seq):
            x = np.zeros(n)
            blocked = [False] * n
            for i in seq:
                if not blocked[i]:
                    x[i] = 1.0
                    blocked[i] = True
                    for j in adj[i]:
                        blocked[j] = True
            return x
        converged, rounds, distinct, span = True, 0, None, None
        if method == "specialized":
            x = mis(sequence(order))
            if int(trials) > 0:
                found = {tuple(np.flatnonzero(mis(sequence("random")))) for _ in range(int(trials))}
                distinct, span = len(found), (min(map(len, found)), max(map(len, found)))
        else:
            x = np.zeros(n)
            if start is not None:
                f = as_field(gr, start, "publicGoodsEquilibrium", (NODE,))
                x = np.array([float(f.get(v) or 0) for v in nodes])
            seq, converged = sequence(order), False
            for rounds in range(1, 10001):
                moved = 0.0
                for i in seq:
                    b = max(0.0, 1 - delta * sum(x[j] for j in adj[i]))
                    moved, x[i] = max(moved, abs(b - x[i])), b
                if moved < 1e-10:
                    converged = True
                    break
        best = np.array([max(0.0, 1 - delta * sum(x[j] for j in adj[i])) for i in range(n)])
        store(nodes, x, name)
        out = PublicGoods(method=method, n=n, total=float(x.sum()), investing=int((x > 1e-9).sum()),
                          freeRiding=float((x <= 1e-9).mean()), nash=bool(np.abs(best - x).max() < 1e-6),
                          converged=converged, rounds=rounds, trials=int(trials), distinct=distinct,
                          effortRange=span)
        print(repr(out))
        return out

    @cmd
    def diffusionCentrality(p=None, T=None, name="diffusion"):
        """How many times, in expectation, the network hears a piece of news that
        starts at a node, when each informed node tells each neighbour with
        probability p in each of T rounds (Banerjee, Chandrasekhar, Duflo &
        Jackson 2013): DC = sum over t = 1..T of (pA)^t 1. Directed edges carry
        the news from source to target. As T grows, with p below 1/lambda1 (the
        largest eigenvalue of A) it approaches Katz-Bonacich centrality
        (up to scale); with p above 1/lambda1 it becomes proportional to
        eigenvector centrality. Stores the node field and returns {node: value},
        highest first.
            diffusionCentrality()
            diffusionCentrality(p=0.2, T=3)

        Arguments:
            p     the chance a node passes the news to each neighbour per round
                  (default 1/lambda1, the paper's critical value)
            T     the number of rounds (default: the diameter, the longest
                  shortest path following direction; on more than 2,000 nodes,
                  the longest found from 50 starting nodes)
            name  the node field for the result"""
        gr = session.graph
        nodes = gr._nodes_list()
        n = len(nodes)
        if not n:
            raise GuessError("the graph has no nodes")
        idx = {v: i for i, v in enumerate(nodes)}
        pairs = set()
        for e in gr._edges_list():
            a, b = idx[e._n1], idx[e._n2]
            if a != b:
                pairs.add((a, b))
                if not e._directed:
                    pairs.add((b, a))
        src = np.array([a for a, _ in pairs], dtype=int)
        dst = np.array([b for _, b in pairs], dtype=int)

        def times(v):                  # (A v)_i = sum over i -> j of v_j
            out = np.zeros(n)
            np.add.at(out, src, v[dst])
            return out
        if p is None:
            # power iteration on A + I: its top eigenvalue is lambda1 + 1 for any nonnegative A
            v, lam = np.ones(n) / n, 0.0
            for _ in range(10000):
                w = times(v) + v
                s = w.sum()
                if s <= 0:
                    break
                w /= s
                done = np.abs(w - v).max() < 1e-12
                v, lam = w, s - 1
                if done:
                    break
            p = 1 / lam if lam > EPS else 1.0
        p = float(p)
        if T is None:
            out_adj = [[] for _ in range(n)]
            for a, b in pairs:
                out_adj[a].append(b)
            starts = range(n) if n <= 2000 else range(0, n, max(1, n // 50))
            T = 1
            for s in starts:
                d = bfs(out_adj, s)
                T = max(T, int(d[np.isfinite(d)].max()))
        T = int(T)
        if T < 1:
            raise GuessError("T should be at least 1")
        v, dc = np.ones(n), np.zeros(n)
        for _ in range(T):
            v = p * times(v)
            dc += v
        store(nodes, dc, name)
        out = dict(sorted(((nodes[i], float(dc[i])) for i in range(n)), key=lambda q: -q[1]))
        print(f"diffusion centrality with p = {p:.4g}, T = {T}")
        return out

    @cmd
    def oneSidedLinks(flow="two-way", cost=0.5, steps=200, seed=0, show=True):
        """Networks formed by one-sided links, as in Bala & Goyal (2000): a
        directed edge i -> j means i formed the link and pays cost for it,
        and each node gets one unit from every other node it gets information
        from. Reports whether the network is a Nash network (no node can do
        better by changing its whole set of links) and a strict one (each
        node's links are its only best response), and each node's payoff in
        the node field payoff. With steps, nodes take turns: each step one
        random node switches to a best response, picked at random when there
        are several (so play can leave a Nash network that is not strict),
        until the network is a strict Nash network (a change undo() takes
        back). Known results for costs
        between 0 and 1: two-way flow settles in a center-sponsored star, one-
        way flow in a wheel. Exact best responses try every set of links, up
        to 12 nodes; above that only single additions and drops are tried.
        Undirected edges count as sponsored by their first node.
            oneSidedLinks(steps=0)
            oneSidedLinks("one-way", cost=0.5, steps=500)

        Arguments:
            flow   "two-way": information flows both ways along a link,
                   whoever paid; "one-way": only to the node that formed it (i
                   gets j's information through a path i -> ... -> j)
            cost   the cost of each link to the node forming it (default 0.5)
            steps  how many turns to take; 0 only checks (default 200). Stops
                   early at a strict Nash network (above 12 nodes, at a Nash
                   network)
            seed   random seed for whose turn it is and for ties
            show   true prints the summary"""
        flow = str(flow).lower()
        if flow not in ("two-way", "one-way"):
            raise GuessError('flow should be "two-way" or "one-way"')
        cost = float(cost)
        gr = session.graph
        nodes = gr._nodes_list()
        n = len(nodes)
        if n < 2:
            raise GuessError("oneSidedLinks needs at least two nodes")
        idx = {v: i for i, v in enumerate(nodes)}
        links = [set() for _ in nodes]
        for e in gr._edges_list():
            if e._n1 is not e._n2:
                links[idx[e._n1]].add(idx[e._n2])
        links = [frozenset(ts) for ts in links]
        before = [set(ts) for ts in links]
        exact = n <= ONE_SIDED_EXACT
        rng = random.Random(seed)

        def payoff(i):
            return sponsored_reach(links, i, flow) - cost * len(links[i])

        def check():
            """(Nash, strict Nash: each node's links its only best response; None if not exact)."""
            res = [best_responses(links, i, flow, cost, exact) for i in range(n)]
            nash = all(b <= payoff(i) + EPS for i, (b, _) in enumerate(res))
            return nash, (nash and all(sets == [links[i]] for i, (_, sets) in enumerate(res))) if exact else None
        nash, strict = check()
        taken = changes = 0
        while not (strict or (nash and not exact)) and taken < int(steps):
            check_time()
            i = rng.randrange(n)
            best, sets = best_responses(links, i, flow, cost, exact)
            taken += 1
            # a node not at a best response takes one; one among tied best responses picks one at random
            # (Bala & Goyal's dynamics: how play leaves Nash networks that are not strict)
            new = rng.choice(sets) if payoff(i) < best - EPS or (exact and len(sets) > 1) else links[i]
            if new != links[i]:
                links[i] = new
                changes += 1
                nash, strict = check()
        if changes:
            gr.remove([e for e in gr._edges_list() if e._n1 is not e._n2 and idx[e._n2] not in links[idx[e._n1]]])
            for v in range(n):
                for t in sorted(links[v] - before[v]):
                    gr.addEdge(nodes[v], nodes[t], True)
        store(nodes, [payoff(i) for i in range(n)], "payoff")
        out = OneSided(flow=flow, cost=cost, nash=nash, strict=strict, exact=exact, steps=taken, changes=changes,
                       shape=sponsor_shape(links), value=float(sum(payoff(i) for i in range(n))))
        if show:
            print(repr(out))
        return out

    @cmd
    def evolveGame(game, rule="fermi", beta=1.0, payoff="sum", start=0.5, steps=100, sync="random", seed=0,
                   name="strategy", show=True):
        """Evolutionary game theory on the network: every node plays a 2 x 2
        game (a prisoner's dilemma, snowdrift, stag hunt, ...) with each of
        its neighbours, cooperating (C) or defecting (D), and its payoff is
        the sum (or mean) of what it gets. Nodes then revise their strategy:
        "fermi" copies a random neighbour with probability 1 / (1 + exp(-beta
        (neighbour's payoff - own))); "imitate" copies the best-paid of itself
        and its neighbours (Nowak and May's spatial games, with sync=true);
        "best" plays the best response to what the neighbours play now (ties
        keep the current strategy); "logit" picks D with probability 1 / (1 +
        exp(-beta (gain from D over C))). It stops early when one strategy is
        left ("fermi", "imitate") or no one would change ("best", "imitate").
        Edge directions and weights are ignored. Stores the strategies in a
        node field, charts the share of nodes playing each at each step and
        returns the history: h[t] is {node: "C" or "D"} after t steps.
            evolveGame([[1, -1], [2, 0]])                 # donation game, b = 2, c = 1
            makeLattice([50, 50], neighbors=8)
            evolveGame([[1, 0], [1.8, 0]], "imitate", sync=true)   # weak PD

        Arguments:
            game     the payoffs [[R, S], [T, P]]: what a player playing C gets
                     against C and against D, then what D gets against C and
                     against D
            rule     how nodes revise: "fermi", "imitate", "best" or "logit"
            beta     how strongly "fermi" and "logit" follow payoff
                     differences (0: coin flips)
            payoff   "sum" over the neighbours, or "mean" (divided by degree)
            start    the share of nodes that start with C (placed at random),
                     or a node field or {node: "C" or "D"}
            steps    the most steps to run
            sync     "random" (a step is N updates of nodes picked at
                     random), false (every node once per step, in a random
                     order) or true (every node at once from the last step)
            seed     random seed
            name     the node field for the strategies
            show     false skips the summary line and the chart

        Example: h = evolveGame([[1, -1], [2, 0]]); h.counts()"""
        M = game_matrix(game, "evolveGame")
        rule, payoff = str(rule).lower(), str(payoff).lower()
        if rule not in GAME_RULES:
            raise GuessError('evolveGame: rule should be "fermi", "imitate", "best" or "logit"')
        if payoff not in ("sum", "mean"):
            raise GuessError('evolveGame: payoff should be "sum" or "mean"')
        if isinstance(sync, str) and sync != "random":
            raise GuessError('evolveGame: sync should be true, false or "random"')
        gr = session.graph
        nodes, adj = simple(gr)
        n = len(nodes)
        if not n:
            raise GuessError("evolveGame needs a graph with nodes")
        adj = [sorted(a) for a in adj]
        rng, b = random.Random(seed), float(beta)
        if isinstance(start, (int, float)) and not isinstance(start, bool):
            if not 0 <= start <= 1:
                raise GuessError("evolveGame: start should be a share from 0 to 1, or a field of C and D")
            k = round(float(start) * n)
            s = [0] * k + [1] * (n - k)
            rng.shuffle(s)
        else:
            if isinstance(start, dict):
                given = {(v if isinstance(v, Node) else gr._nodes.get(str(v))): a for v, a in start.items()}
            else:
                f = as_field(gr, start, "evolveGame", (NODE,))
                given = {v: f.get(v) for v in nodes}
            bad = next((v for v in nodes if given.get(v) not in ("C", "D")), None)
            if bad is not None:
                raise GuessError(f'evolveGame: every node should start with "C" or "D" ({bad._name} has {given.get(bad)!r})')
            s = [ACTIONS.index(given[v]) for v in nodes]

        def utility(i, a):
            u = sum(M[a][s[j]] for j in adj[i])
            return u / len(adj[i]) if payoff == "mean" and adj[i] else u

        def logistic(x):
            return 1 / (1 + math.exp(max(-700.0, min(700.0, -x))))

        def revise(i, pay):
            """Node i's next strategy, from the strategies s and the payoffs pay(j)."""
            if rule == "best" or rule == "logit":
                u0, u1 = utility(i, 0), utility(i, 1)
                if rule == "logit":
                    return 1 if rng.random() < logistic(b * (u1 - u0)) else 0
                return s[i] if abs(u1 - u0) <= EPS else int(u1 > u0)
            if not adj[i]:
                return s[i]
            if rule == "fermi":
                j = rng.choice(adj[i])
                return s[j] if rng.random() < logistic(b * (pay(j) - pay(i))) else s[i]
            mine = pay(i)                       # imitate: the best-paid neighbour, unless i does as well
            j = max(adj[i], key=pay)
            return s[j] if pay(j) > mine + EPS else s[i]

        def own(j):
            return utility(j, s[j])

        def settled():
            if rule in ("fermi", "imitate") and len(set(s)) == 1:
                return True
            return rule in ("best", "imitate") and all(revise(i, own) == s[i] for i in range(n))

        hist = History({v: ACTIONS[a] for v, a in zip(nodes, s)}, "evolveGame")
        while True:
            if settled():
                hist.stopped = True
                break
            if hist.steps >= int(steps):
                break
            check_time()
            if sync is True:
                pay = [own(j) for j in range(n)]
                s[:] = [revise(i, pay.__getitem__) for i in range(n)]
            else:
                order = [rng.randrange(n) for _ in range(n)] if sync == "random" else rng.sample(range(n), n)
                for i in order:
                    s[i] = revise(i, own)
            hist.append({v: ACTIONS[a] for v, a in zip(nodes, s)})
        f = gr.addNodeField(str(getattr(name, "name", name)), STRING, None)
        f.type = STRING                         # a field left by an earlier run may hold another type
        for v, a in zip(nodes, s):
            f.set(v, ACTIONS[a])
        if show:
            print(f"evolveGame ({rule}): {'settled' if hist.stopped else 'ran'} after {hist.steps} steps; "
                  f"{s.count(0) / n:.1%} cooperate at the end")
            session.ns["plotLine"]({a: [(t, sum(1 for x in st.values() if x == a) / n) for t, st in enumerate(hist)]
                                    for a in ACTIONS}, title="evolveGame", xlabel="step",
                                   ylabel="share of nodes", yrange=(0, 1))
        return hist

    @cmd
    def nashEquilibria(game):
        """Every pure Nash equilibrium of a game played on the network: each
        node picks C or D, and no node gains by switching alone. In a 2 x 2
        game played with each neighbour (as in evolveGame) a node's payoff
        is the sum of what it gets from each; a graphical game gives any
        payoff that depends on a node's action and its neighbours' (Kearns,
        Littman and Singh 2001). Searches node by node, checking a node as
        soon as it and its neighbours have picked, so sparse graphs of a few
        dozen nodes are quick; the number of equilibria itself can grow
        exponentially. Edge directions are ignored. Returns the equilibria,
        a list of {node: "C" or "D"}.
            nashEquilibria([[0, 1], [1, 0]])       # anti-coordination: the 2-colourings
            def pay(n, a, around):                 # a graphical game: a is "C" or "D",
                return table[n][a, around]         # around is {neighbour: "C" or "D"}

        Arguments:
            game  the payoffs [[R, S], [T, P]] (as in evolveGame), or a
                  function payoff(n, a, around) of a node, its action and
                  {neighbour: action}

        Example: makeLattice(4); nashEquilibria([[2, 0], [1, 1]])"""
        gr = session.graph
        nodes, adj = simple(gr)
        n = len(nodes)
        if not n:
            raise GuessError("nashEquilibria needs a graph with nodes")
        if callable(game):
            def gain(i, a, s):                  # what i gets for a, against the neighbours' current actions
                return float(game(nodes[i], ACTIONS[a], {nodes[j]: ACTIONS[s[j]] for j in adj[i]}))
        else:
            M = game_matrix(game, "nashEquilibria")

            def gain(i, a, s):
                return sum(M[a][s[j]] for j in adj[i])
        order, seen = [], set()                 # breadth first, so a node's neighbours pick soon after it
        for r in range(n):
            if r not in seen:
                seen.add(r)
                q = [r]
                for v in q:
                    order.append(v)
                    q += [w for w in sorted(adj[v]) if w not in seen and not seen.add(w)]
        pos = {v: k for k, v in enumerate(order)}
        ready = [[] for _ in range(n)]          # ready[k]: nodes whose neighbourhood is complete at order[k]
        for i in range(n):
            ready[max([pos[i]] + [pos[j] for j in adj[i]])].append(i)
        s, out = [0] * n, Equilibria()

        def search(k):
            if k == n:
                out.append({nodes[i]: ACTIONS[s[i]] for i in range(n)})
                return
            check_time()
            for a in (0, 1):
                s[order[k]] = a
                if all(gain(i, s[i], s) >= gain(i, 1 - s[i], s) - EPS for i in ready[k]):
                    search(k + 1)
        search(0)
        print(repr(out).split("\n")[0])
        return out

    return (pairwiseStability, myersonValue, publicGoodsEquilibrium, diffusionCentrality, oneSidedLinks,
            evolveGame, nashEquilibria)
