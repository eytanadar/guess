"""Bayesian stochastic block models: Peixoto's microcanonical description length, minimised by
his agglomerative merge-and-move heuristic (Phys. Rev. E 89, 012804, 2014), the nested model
(Phys. Rev. X 4, 011047, 2014; the priors of Phys. Rev. E 95, 012317, 2017), posterior sampling
of partitions by Metropolis-Hastings node moves with node marginals, and link prediction from
the fit ("Bayesian stochastic blockmodeling", 2019). Written from the papers. All lengths in nats.

A State holds a partition of a graph given as neighbour dicts {j: multiplicity} (no self-loops;
loops[i] counts node i's self-loops). kind: "dc" or "ndc" for the observed simple graph (level
0), "multi" for a level above: the multigraph of the blocks below, described as a uniform
multigraph given its own partition.
"""
import math
import random
from bisect import bisect_left
from math import lgamma, log

from .model import GuessError


LN2 = log(2)


def _lf(x):
    return lgamma(x + 1)


_LF = [0.0]       # ln x! for integers, grown as graphs need it


def _lf_table(m):
    while len(_LF) <= m:
        _LF.append(_LF[-1] + log(len(_LF)))
    return _LF


def _lb(a, b):
    return lgamma(a + 1) - lgamma(b + 1) - lgamma(a - b + 1)


def _lm(n, k):
    """ln ((n k)): k items from n kinds, repeats allowed."""
    return _lb(n + k - 1, k) if k > 0 else 0.0


# ---- ln q(m, n): partitions of m into at most n parts --------------------------------------
_QTAB = []          # exact ln q for m <= QMAX, rows m, columns n <= m
QMAX = 1000
_SZ = []            # Szekeres' v(u), tabulated as (u, v) pairs
_QCACHE = {}


def _li2(z):
    """The real dilogarithm, z <= 1."""
    if z == 1:
        return math.pi ** 2 / 6
    if z < 0:
        return -_li2(z / (z - 1)) - 0.5 * log(1 - z) ** 2
    if z > 0.5:
        return math.pi ** 2 / 6 - log(z) * log(1 - z) - _li2(1 - z)
    s, t, k = 0.0, z, 1
    while abs(t) > 1e-17 * k * k:
        s += t / (k * k)
        k += 1
        t *= z
    return s


def _tables():
    import numpy as np
    q = np.zeros((QMAX + 1, QMAX + 1))
    q[:, 0] = 0
    q[0, :] = 1
    col = np.zeros(QMAX + 1)
    col[0] = 1
    for n in range(1, QMAX + 1):             # q(m, n) = q(m, n - 1) + q(m - n, n): sums along residues mod n
        p = np.zeros(-(-(QMAX + 1) // n) * n)
        p[:QMAX + 1] = col
        col = p.reshape(-1, n).cumsum(0).ravel()[:QMAX + 1]
        q[:, n] = col
    _QTAB.append(np.log(np.maximum(q, 1e-300)).tolist())
    # Szekeres (1953) as Peixoto (2017) uses it: u(v) = v / sqrt(-v^2/2 - Li2(1 - e^v)), increasing
    vs = [10 ** (-4 + 6.5 * i / 6000) for i in range(6001)]
    _SZ.append(([v / math.sqrt(-v * v / 2 - _li2(1 - math.exp(v))) for v in vs], vs))


def lnq(m, n):
    m, n = int(m), int(n)
    if m <= 0:
        return 0.0
    n = min(n, m)
    if n <= 0:
        return -math.inf
    if not _QTAB:
        _tables()
    if m <= QMAX:
        return _QTAB[0][m][n]
    if n <= 2:
        return 0.0 if n == 1 else log(m // 2 + 1)
    key = (m, n)
    out = _QCACHE.get(key)
    if out is None:
        U, V = _SZ[0]
        u = n / math.sqrt(m)
        j = min(max(bisect_left(U, u), 1), len(U) - 1)
        v = V[j - 1] + (V[j] - V[j - 1]) * (u - U[j - 1]) / (U[j] - U[j - 1])
        ev = math.exp(-v)
        f = v / (2 ** 1.5 * math.pi * u) / math.sqrt(max(1 - (1 + u * u / 2) * ev, 1e-300))
        out = log(f) - log(m) + math.sqrt(m) * (2 * v / u - u * math.log1p(-ev))
        if len(_QCACHE) > 1_000_000:
            _QCACHE.clear()
        _QCACHE[key] = out
    return out


def _dterm(v):
    """The simple-graph adjacency term of a diagonal block with e_rr = v (twice its edges)."""
    m = v // 2
    return -(m * LN2 + _LF[m])


class State:
    def __init__(self, adj, b, kind, loops=None, k=None):
        self.adj, self.kind = adj, kind
        self.N = N = len(adj)
        self.loops = loops or [0] * N
        self.k = k or [sum(a.values()) + 2 * lp for a, lp in zip(adj, self.loops)]
        self.E = sum(self.k) // 2
        _lf_table(2 * self.E + 4)
        self.keys = [list(a) for a in adj]
        self.b = b = list(b)
        K = max(N, max(b) + 1 if b else 0)
        self.n, self.er = [0] * K, [0] * K
        self.e = [dict() for _ in range(K)]
        self.dc = kind == "dc"
        self.eta = [dict() for _ in range(K)] if self.dc else None
        for i in range(N):
            r = b[i]
            self.n[r] += 1
            self.er[r] += self.k[i]
            if self.dc:
                self.eta[r][self.k[i]] = self.eta[r].get(self.k[i], 0) + 1
            er = self.e[r]
            for j, w in adj[i].items():
                s = b[j]
                er[s] = er.get(s, 0) + w
            if self.loops[i]:
                er[r] = er.get(r, 0) + 2 * self.loops[i]
        self.B = sum(1 for x in self.n if x)
        self.free = [r for r in range(K) if not self.n[r]]
        self.edge_prior = True

    # -- terms
    def _grp(self, n, er):
        if n <= 0:
            return 0.0
        if self.kind == "dc":
            return _lf(er) + lnq(er, n)            # the partition's -ln n_r! cancels the degree prior's +ln n_r!
        if self.kind == "ndc":
            return -_lf(n) + (er * log(n) if er else 0.0)
        return -_lf(n)

    def _glob(self, B):
        S = _lb(self.N - 1, B - 1) if B >= 1 else 0.0
        return S + (_lm(B * (B + 1) / 2, self.E) if self.edge_prior else 0.0)

    def entropy(self):
        N = self.N
        S = _lf(N) + log(N) + self._glob(self.B)
        if self.dc:
            S -= sum(_lf(x) for x in self.k)
        n, e = self.n, self.e
        for r in range(len(n)):
            if not n[r]:
                continue
            S += self._grp(n[r], self.er[r])
            if self.dc:
                S -= sum(_lf(c) for c in self.eta[r].values())
            for s, v in e[r].items():
                if s == r:
                    S += _dterm(v) if self.kind != "multi" else _lm(n[r] * (n[r] + 1) / 2, v / 2)
                elif s > r:
                    S += -_lf(v) if self.kind != "multi" else _lm(n[r] * n[s], v)
        return S

    # -- node moves
    def counts(self, i):
        b, c = self.b, {}
        for j, w in self.adj[i].items():
            s = b[j]
            c[s] = c.get(s, 0) + w
        return c

    def delta(self, i, t, cnt):
        """The change in description length if node i moves to group t (cnt: self.counts(i))."""
        r = self.b[i]
        if r == t:
            return 0.0
        n, er, e = self.n, self.er, self.e
        ki, li = self.k[i], self.loops[i]
        nr, nt = n[r], n[t]
        d = (self._grp(nr - 1, er[r] - ki) + self._grp(nt + 1, er[t] + ki)
             - self._grp(nr, er[r]) - self._grp(nt, er[t]))
        if self.dc:
            a, c = self.eta[r][ki], self.eta[t].get(ki, 0)
            d += log(a) - log(c + 1)                 # -ln eta! for the two groups' degree counts
        dB = (nt == 0) - (nr == 1)
        if dB:
            d += self._glob(self.B + dB) - self._glob(self.B)
        Er, Et = e[r], e[t]
        cr, ct = cnt.get(r, 0), cnt.get(t, 0)
        vrt, vrr, vtt = Er.get(t, 0), Er.get(r, 0), Et.get(t, 0)
        vrt2, vrr2, vtt2 = vrt - ct + cr, vrr - 2 * cr - 2 * li, vtt + 2 * ct + 2 * li
        if self.kind != "multi":
            LF, g = _LF, Et.get
            for s, c in cnt.items():
                if s != r and s != t:
                    a, bb = Er[s], g(s, 0)
                    d += LF[a] - LF[a - c] + LF[bb] - LF[bb + c]
            return d + LF[vrt] - LF[vrt2] + _dterm(vrr2) - _dterm(vrr) + _dterm(vtt2) - _dterm(vtt)
        lm = _lm
        for s in set(Er) | set(Et) | set(cnt):
            if s != r and s != t:
                ns, a, bb, c = n[s], Er.get(s, 0), Et.get(s, 0), cnt.get(s, 0)
                d += lm((nr - 1) * ns, a - c) - lm(nr * ns, a) + lm((nt + 1) * ns, bb + c) - lm(nt * ns, bb)
        return (d + lm((nr - 1) * (nt + 1), vrt2) - lm(nr * nt, vrt)
                + lm((nr - 1) * nr / 2, vrr2 / 2) - lm(nr * (nr + 1) / 2, vrr / 2)
                + lm((nt + 1) * (nt + 2) / 2, vtt2 / 2) - lm(nt * (nt + 1) / 2, vtt / 2))

    def move(self, i, t, cnt):
        r = self.b[i]
        if r == t:
            return
        n, er, e = self.n, self.er, self.e
        ki, li = self.k[i], self.loops[i]
        if n[t] == 0:
            self.free.remove(t)
            self.B += 1
        n[r] -= 1
        n[t] += 1
        er[r] -= ki
        er[t] += ki
        if self.dc:
            er_, et_ = self.eta[r], self.eta[t]
            er_[ki] -= 1
            if not er_[ki]:
                del er_[ki]
            et_[ki] = et_.get(ki, 0) + 1

        def add(x, y, v):
            row = e[x]
            w = row.get(y, 0) + v
            if w:
                row[y] = w
            else:
                del row[y]
        for s, c in cnt.items():
            add(r, s, -c)
            add(s, r, -c)
            add(t, s, c)
            add(s, t, c)
        if li:
            add(r, r, -2 * li)
            add(t, t, 2 * li)
        self.b[i] = t
        if n[r] == 0:
            self.B -= 1
            self.free.append(r)

    # -- merges
    def merge_delta(self, r, t):
        n, er, e = self.n, self.er, self.e
        nr, nt = n[r], n[t]
        d = self._grp(nr + nt, er[r] + er[t]) - self._grp(nr, er[r]) - self._grp(nt, er[t])
        if self.dc:
            et_ = self.eta[t]
            for kk, c in self.eta[r].items():
                c2 = et_.get(kk, 0)
                d -= _lf(c + c2) - _lf(c) - _lf(c2)
        d += self._glob(self.B - 1) - self._glob(self.B)
        Er, Et = e[r], e[t]
        vrt, vrr, vtt = Er.get(t, 0), Er.get(r, 0), Et.get(t, 0)
        if self.kind != "multi":
            LF = _LF
            for s, a in Er.items():
                if s != r and s != t:
                    bb = Et.get(s, 0)
                    d += LF[a] + LF[bb] - LF[a + bb]
            return d + LF[vrt] + _dterm(vrr + vtt + 2 * vrt) - _dterm(vrr) - _dterm(vtt)
        lm, nn = _lm, nr + nt
        for s in set(Er) | set(Et):
            if s != r and s != t:
                ns, a, bb = n[s], Er.get(s, 0), Et.get(s, 0)
                d += lm(nn * ns, a + bb) - lm(nr * ns, a) - lm(nt * ns, bb)
        return (d + lm(nn * (nn + 1) / 2, (vrr + vtt + 2 * vrt) / 2) - lm(nr * (nr + 1) / 2, vrr / 2)
                - lm(nt * (nt + 1) / 2, vtt / 2) - lm(nr * nt, vrt))

    def groups(self):
        return [r for r in range(len(self.n)) if self.n[r]]

    def compact(self):
        """The partition with labels 0..B-1, in the order of block_graph's items."""
        lab = {r: j for j, r in enumerate(self.groups())}
        return [lab[r] for r in self.b]

    def block_graph(self):
        """The level above's input: (adj, loops) of the multigraph of this partition's blocks."""
        lab = {r: j for j, r in enumerate(self.groups())}
        adj = [dict() for _ in lab]
        loops = [0] * len(lab)
        for r, j in lab.items():
            for s, v in self.e[r].items():
                if s == r:
                    loops[j] = v // 2
                else:
                    adj[j][lab[s]] = v
        return adj, loops, lab


def _same(st, b):
    return State(st.adj, b, st.kind, st.loops, st.k)


ALL = 64       # up to this many groups, a sweep tries every group for every node


def sweep(st, rng, fixed=True, tries=10):
    """One greedy pass: each node, in random order, moves to the best of its neighbours' groups
    (up to `tries` of them; every group while there are at most ALL) and one random group, if
    that lowers the description length. fixed: no group empties. Returns the change."""
    order = list(range(st.N))
    rng.shuffle(order)
    total = 0.0
    b, n = st.b, st.n
    live = st.groups() if st.B <= ALL else ()
    for i in order:
        r = b[i]
        if fixed and n[r] == 1:
            continue
        cnt = st.counts(i)
        if st.B <= ALL:
            cands = set(live)
        elif len(cnt) <= tries:
            cands = set(cnt)
        else:
            cands = {b[j] for j in rng.choices(st.keys[i], k=tries)}
        cands.add(b[rng.randrange(st.N)])
        cands.discard(r)
        best, bt = -1e-9, None
        for t in cands:
            d = st.delta(i, t, cnt)
            if d < best:
                best, bt = d, t
        if bt is not None:
            st.move(i, bt, cnt)
            total += best
    return total


def relax(st, rng, sweeps=10):
    for _ in range(sweeps):
        if sweep(st, rng) > -0.5:
            break


def merge_to(st, B, rng, tries=10):
    """Peixoto's merge step: each group finds its best merge among groups its members link to
    (and a random one); the best merges are done until B groups are left. Returns a new State."""
    while st.B > B:
        b = st.b
        members = {}
        for i, r in enumerate(b):
            members.setdefault(r, []).append(i)
        live = list(members)
        best = []
        for r in live:
            cands = set()
            for _ in range(tries):
                i = rng.choice(members[r])
                ks = st.keys[i]
                s = b[rng.choice(ks)] if ks and rng.random() < 0.9 else rng.choice(live)
                if s != r:
                    cands.add(s)
            if not cands:
                cands.add(rng.choice(live))
                cands.discard(r)
            ds = [(st.merge_delta(r, t), r, t) for t in cands]
            if ds:
                best.append(min(ds))
        best.sort()
        parent = {}

        def find(x):
            while x in parent:
                x = parent[x]
            return x
        need = st.B - B
        for _d, r, t in best:
            r, t = find(r), find(t)
            if r != t:
                parent[r] = t
                need -= 1
                if not need:
                    break
        st = _same(st, [find(r) for r in b])
    return st


def minimize(adj, kind, rng, loops=None, score=None, log_to=None, start=None):
    """Peixoto's agglomerative heuristic: from every node alone, merge to half as many groups
    (then relax by node moves) while the description length falls, then a golden-section search
    on the number of groups, each try merged down from the nearest larger one. score(state)
    replaces the flat description length (the nested fit adds the levels above); start, a
    state to begin from instead. Returns (best state, {B: (description length, state)})."""
    score = score or State.entropy
    st = start or State(adj, range(len(adj)), kind, loops)
    N = st.B
    cache = {N: (score(st), st)}

    def fit(B):
        if B not in cache:
            src = cache[min(x for x in cache if x > B)][1]
            s = merge_to(_same(src, src.b), B, rng)
            relax(s, rng)
            cache[B] = (score(s), s)
            if log_to:
                log_to(B, cache[B][0])
        return cache[B][0]

    mid, hi = N, N + 1
    while mid > 1:
        nxt = max(1, mid // 2)
        if fit(nxt) > cache[mid][0]:
            lo = nxt
            break
        hi, mid = mid, nxt
    else:
        lo = 0
    while hi - lo > 2:
        if hi - mid > mid - lo:
            x = mid + max(1, round(0.382 * (hi - mid)))
        else:
            x = mid - max(1, round(0.382 * (mid - lo)))
        if x >= hi or x <= lo or x == mid:
            break
        if fit(x) < cache[mid][0]:
            lo, hi = (mid, hi) if x > mid else (lo, mid)
            mid = x
        else:
            lo, hi = (lo, x) if x > mid else (x, hi)
    return cache[mid][1], cache


# ---- nested -------------------------------------------------------------------------------

def level_dl(st):
    """A level's own share of the nested description length: everything but the prior on its
    block counts, which the level above describes."""
    st.edge_prior = False
    try:
        return st.entropy()
    finally:
        st.edge_prior = True


def hierarchy_above(st, rng):
    """The levels above st, each a flat fit of the block multigraph below, up to one group."""
    out = []
    while st.B > 1:
        adj, loops, _lab = st.block_graph()
        st, _ = minimize(adj, "multi", rng, loops)
        out.append(st)
    return out


def nested(adj, kind, rng, log_to=None):
    """Peixoto's nested SBM, bottom up: level 0's number of groups chosen by the whole
    hierarchy's description length, each level above fitted on the block graph below.
    Returns the list of level states (level 0 first, the last with one group)."""
    def score(s):
        s.ups = hierarchy_above(s, rng)
        return level_dl(s) + sum(level_dl(u) for u in s.ups)

    flat, cache = minimize(adj, kind, rng)
    # the hierarchy makes many groups cheaper than the flat prior does: search again, scoring each
    # try with the levels above, from the flat search's fit with at least 4 times as many groups
    top = min((B for B in cache if B >= 4 * flat.B), default=max(cache))
    st, _ = minimize(adj, kind, rng, score=score, log_to=log_to, start=_same(flat, cache[top][1].b))
    return [st] + st.ups if st.ups else [st, State([{}], [0], "multi", [st.E])]


# ---- posterior sampling ---------------------------------------------------------------------

def _propose_p(st, i, cnt, t, eps):
    """Peixoto's proposal probability of group t for node i: a random neighbour's group s,
    then t with probability (e_st + eps) / (e_s + eps B)."""
    ki = sum(cnt.values())
    if not ki:
        return 1 / st.B
    B, e, er = st.B, st.e, st.er
    return sum(c * (e[s].get(t, 0) + eps) / (er[s] + eps * B) for s, c in cnt.items()) / ki


def _propose(st, i, rng, eps, live):
    ks = st.keys[i]
    if not ks:
        return rng.choice(live)
    s = st.b[rng.choices(ks, weights=[st.adj[i][j] for j in ks])[0] if len(ks) > 1 else ks[0]]
    if rng.random() < eps * st.B / (st.er[s] + eps * st.B):
        return rng.choice(live)
    row = st.e[s]
    return rng.choices(list(row), weights=list(row.values()))[0]


def mcmc_sweep(st, rng, beta=1.0, eps=1.0, d_new=0.01):
    """One Metropolis-Hastings sweep of single-node moves, new groups proposed with
    probability d_new; the target is P(b | A), proportional to exp(-beta S). Returns the number
    of accepted moves."""
    acc = 0
    order = list(range(st.N))
    rng.shuffle(order)
    live, B = st.groups(), st.B
    for i in order:
        r = st.b[i]
        if st.B != B:
            live, B = st.groups(), st.B
        cnt = st.counts(i)
        if rng.random() < d_new:
            if st.n[r] == 1:
                continue
            t = st.free[-1] if st.free else None
            if t is None:
                continue
            pf = d_new
        else:
            t = _propose(st, i, rng, eps, live)
            if t == r:
                continue
            pf = (1 - d_new) * _propose_p(st, i, cnt, t, eps)
        dS = st.delta(i, t, cnt)
        st.move(i, t, cnt)
        pb = d_new if st.n[r] == 0 else (1 - d_new) * _propose_p(st, i, cnt, r, eps)
        a = -beta * dS + log(pb) - log(pf)
        if a >= 0 or rng.random() < math.exp(a):
            acc += 1
        else:
            st.move(i, r, cnt)
    return acc


def _softplus(x):
    return max(x, 0.0) + math.log1p(math.exp(-abs(x)))


GIBBS = 3       # restricted Gibbs sweeps before the one that makes a split proposal


def _split(st, nodes, r, t, beta, rng, forced=None):
    """Splits group r (all of nodes, nodes[0] staying in r) with empty group t as Peixoto (2020)
    proposes: a random split, GIBBS sweeps moving each node to the side that suits it with
    probability 1 / (1 + exp(beta dS)), then one more sweep whose choices make the proposal
    (or are forced: the set that must end in t). Returns (ln of the probability of that last
    sweep's choices, the change in description length)."""
    lp = dS = 0.0

    def step(i, last):
        nonlocal lp, dS
        cur = st.b[i]
        other = t if cur == r else r
        cnt = st.counts(i)
        d = st.delta(i, other, cnt)
        if last and forced is not None:
            go = (i in forced) != (cur == t)
        else:
            go = rng.random() * (1 + math.exp(min(beta * d, 700))) < 1
        if last:
            lp -= _softplus(beta * d) if go else _softplus(-beta * d)
        if go:
            st.move(i, other, cnt)
            dS += d
    rest = nodes[1:]
    for i in rest:
        if rng.random() < 0.5:
            cnt = st.counts(i)
            dS += st.delta(i, t, cnt)
            st.move(i, t, cnt)
    for k in range(GIBBS + 1):
        rng.shuffle(rest)
        for i in rest:
            step(i, k == GIBBS)
    return lp, dS


def _gather(st, src, t):
    dS = 0.0
    for i in [i for i, r in enumerate(st.b) if r == src]:
        cnt = st.counts(i)
        dS += st.delta(i, t, cnt)
        st.move(i, t, cnt)
    return dS


def merge_split(st, rng, beta=1.0):
    """One merge-split proposal (after Peixoto 2020): half the time a random group is split in
    two (_split), else two random groups are merged, with the probability of the split that
    would undo the merge replayed. Returns whether it was accepted."""
    live = st.groups()
    B = st.B
    if rng.random() < 0.5:
        r = rng.choice(live)
        nodes = [i for i, x in enumerate(st.b) if x == r]
        if len(nodes) < 2 or not st.free:
            return False
        rng.shuffle(nodes)
        t = st.free[-1]
        lp, dS = _split(st, nodes, r, t, beta, rng)
        if not st.n[t]:
            return False
        a = -beta * dS - log((B + 1) * B / 2) + log(B) - lp
        if a >= 0 or rng.random() < math.exp(a):
            return True
        _gather(st, t, r)
        return False
    if B < 2:
        return False
    r, t = rng.sample(live, 2)
    side = {i for i, x in enumerate(st.b) if x == t}
    dS = _gather(st, t, r)
    nodes = [i for i, x in enumerate(st.b) if x == r]
    rng.shuffle(nodes)
    goes = side if nodes[0] not in side else set(nodes) - side
    t2 = st.free[-1]
    lp, _ = _split(st, nodes, r, t2, beta, rng, goes)            # back to the start, labels aside
    a = -beta * dS + lp - log(B - 1) + log(B * (B - 1) / 2)
    if a >= 0 or rng.random() < math.exp(a):
        _gather(st, t2, r)
        return True
    return False


def align(lab, M):
    """Relabels partition lab (0..B-1) to agree best with the marginal counts M (list of
    {label: count} per node), greedily by overlap; labels with no match get new ones."""
    over = {}
    for i, x in enumerate(lab):
        for y, c in M[i].items():
            over[(x, y)] = over.get((x, y), 0) + c
    used, mp = set(), {}
    # shortcut: greedy matching by overlap, not the optimal (Hungarian) one; fine when the samples agree
    for (x, y), _c in sorted(over.items(), key=lambda kv: -kv[1]):
        if x not in mp and y not in used:
            mp[x] = y
            used.add(y)
    nxt = max([y for row in M for y in row] + [-1]) + 1
    for x in sorted(set(lab)):
        if x not in mp:
            mp[x] = nxt
            nxt += 1
    return [mp[x] for x in lab]


MS = 5          # merge-split proposals per sweep


def sample(st, rng, sweeps, every, burnin, record=None):
    """Runs the chain: burnin sweeps, then sweeps more, recording every `every`. Returns
    (marginal counts per node, the B of each sample, the description length of each sample)."""
    def step():
        mcmc_sweep(st, rng)
        for _ in range(MS):
            merge_split(st, rng)
    for _ in range(int(burnin)):
        step()
    M = [dict() for _ in range(st.N)]
    Bs, Ss = [], []
    for k in range(int(sweeps)):
        step()
        if (k + 1) % every == 0:
            lab = align(st.compact(), M)
            for i, x in enumerate(lab):
                M[i][x] = M[i].get(x, 0) + 1
            Bs.append(st.B)
            Ss.append(st.entropy())
            if record:
                record(st)
    return M, Bs, Ss


# ---- link prediction -------------------------------------------------------------------------

def edge_scores(st):
    """-dS of adding each possible edge (u, v) to the graph with the partition fixed, the
    partition's own prior left out (it doesn't change): an n x n array, higher = likelier.
    The degree-corrected change splits into a part for the pair of groups and a part for each
    end's degree count within its group."""
    import numpy as np
    groups = st.groups()
    ix = {r: j for j, r in enumerate(groups)}
    B, E = len(groups), st.E
    n, er, e = st.n, st.er, st.e
    F = np.zeros((B, B))
    base = _lm(st.B * (st.B + 1) / 2, E + 1) - _lm(st.B * (st.B + 1) / 2, E) if st.edge_prior else 0.0
    for r in groups:
        for s in groups:
            if ix[s] < ix[r]:
                continue
            v = e[r].get(s, 0)
            if r == s:
                d = _dterm(v + 2) - _dterm(v) + st._grp(n[r], er[r] + 2) - st._grp(n[r], er[r])
            else:
                d = (-_lf(v + 1) + _lf(v) + st._grp(n[r], er[r] + 1) - st._grp(n[r], er[r])
                     + st._grp(n[s], er[s] + 1) - st._grp(n[s], er[s]))
            F[ix[r], ix[s]] = F[ix[s], ix[r]] = d + base
    gi = np.array([ix[r] for r in st.b])
    D = F[gi][:, gi]
    if st.dc:
        h, ca, cb = np.zeros(st.N), np.zeros(st.N), np.zeros(st.N)
        for i in range(st.N):
            k, eta = st.k[i], st.eta[st.b[i]]
            a, b1 = eta[k], eta.get(k + 1, 0)
            h[i] = -log(k + 1) + log(a) - log(b1 + 1)
            # two ends in one group with equal or adjacent degrees change the same degree counts
            ca[i] = (log(a - 1) - log(a) if a > 1 else 0.0) - log(b1 + 2) + log(b1 + 1)
            cb[i] = log(b1 + 1) - log(b1) if b1 else 0.0
        K = np.array(st.k)
        same = gi[:, None] == gi[None, :]
        up = same & (K[None, :] == K[:, None] + 1)
        D += h[:, None] + h[None, :] + (same & (K[:, None] == K[None, :])) * ca[:, None]
        D += up * cb[:, None] + up.T * cb[None, :]
    return -D


def link_scores(nbrs, seed=0, sweeps=500, every=10, burnin=100):
    """{(a, b): score} for every unlinked pair a < b of the graph given as neighbour sets: the log
    of the posterior average of exp(-dS) for adding the edge, as Peixoto's link prediction, from
    the degree-corrected fit and the partitions sampled after it."""
    import numpy as np
    rng = random.Random(seed)
    st, _ = minimize([dict.fromkeys(ns, 1) for ns in nbrs], "dc", rng)
    acc = []

    def add(s):
        x = edge_scores(s)
        if acc:
            m = np.maximum(acc[0], x)
            acc[0] = m + np.log(np.exp(acc[0] - m) + np.exp(x - m))
            acc[1] += 1
        else:
            acc[:] = [x, 1]
    add(st)
    sample(st, rng, sweeps, every, burnin, add)
    S = acc[0] - log(acc[1])
    n = len(nbrs)
    return {(a, b): float(S[a, b]) for a in range(n) for b in range(a + 1, n) if b not in nbrs[a]}


def replicate_edges(edges, lab, dc, rng):
    """A replicate of an undirected simple graph (index pairs) from the microcanonical block model
    of the partition lab: the same edge count e_rs between every two groups and, with dc, every
    node's degree (Peixoto 2017's ensembles). Without dc, each pair of groups gets e_rs distinct
    pairs drawn uniformly; with dc, the observed edges are swapped 10 times per edge, only between
    edges joining the same two groups, so every replicate is simple and keeps the degrees exactly
    (matching stubs at random and dropping clashes, as graph-tool's sample_graph() followed by
    removing them, lost a third of the edges in dense groups)."""
    import numpy as np
    lab = np.asarray(lab)
    E = [(min(a, b), max(a, b)) for a, b in np.asarray(edges, np.int64).reshape(-1, 2).tolist() if a != b]
    E = sorted(set(E))
    cls = {}
    for k, (a, b) in enumerate(E):
        cls.setdefault(tuple(sorted((int(lab[a]), int(lab[b])))), []).append(k)
    if not dc:
        out = []
        for (r, s), ks in cls.items():
            A, B = np.flatnonzero(lab == r), np.flatnonzero(lab == s)
            out += _distinct_pairs(A, B, r == s, len(ks), rng)
        return sorted(out)
    taken = set(E)
    for ks in cls.values():
        m = len(ks)
        if m < 2:
            continue
        for x, y, flip in zip(rng.integers(m, size=10 * m).tolist(), rng.integers(m, size=10 * m).tolist(),
                              (rng.random(10 * m) < 0.5).tolist()):
            (a, b), (c, d) = E[ks[x]], E[ks[y]]
            if lab[a] != lab[c]:          # line the ends up by group: a with c, b with d
                c, d = d, c
            if flip and lab[a] == lab[b]:  # within one group either pairing keeps the groups
                c, d = d, c
            p, q = (min(a, d), max(a, d)), (min(c, b), max(c, b))
            if a == d or c == b or p == q or p in taken or q in taken:
                continue
            taken -= {E[ks[x]], E[ks[y]]}
            taken |= {p, q}
            E[ks[x]], E[ks[y]] = p, q
    return sorted(E)


def _distinct_pairs(A, B, same, k, rng):
    """k distinct pairs (no self-pairs) between node arrays A and B (within A when same), uniformly."""
    import numpy as np
    total = len(A) * (len(A) - 1) // 2 if same else len(A) * len(B)
    if k > total:
        raise GuessError(f"a block model replicate needs {k} edges where only {total} pairs exist")
    if total <= 2_000_000:
        idx = rng.choice(total, size=k, replace=False)
        if same:     # the idx-th pair (i < j) in row order
            i = (len(A) - 0.5 - np.sqrt((len(A) - 0.5) ** 2 - 2 * idx)).astype(np.int64)
            i -= (i * (2 * len(A) - i - 1) // 2 > idx)
            j = idx - i * (2 * len(A) - i - 1) // 2 + i + 1
            a, b = A[i], A[j]
        else:
            a, b = A[idx // len(B)], B[idx % len(B)]
        return [(min(x, y), max(x, y)) for x, y in zip(a.tolist(), b.tolist())]
    out = set()                # shortcut: rejection sampling for huge blocks; fine while k << total
    while len(out) < k:
        x, y = int(A[rng.integers(len(A))]), int((A if same else B)[rng.integers(len(A) if same else len(B))])
        if x != y:
            out.add((min(x, y), max(x, y)))
    return list(out)


# ---- commands --------------------------------------------------------------------------------

def _simple(gr):
    """Nodes and neighbour dicts of the graph as a simple undirected one: direction, repeated
    ties and self-loops ignored, as sbmClusters reads it."""
    nodes = gr._nodes_list()
    if not nodes:
        raise GuessError("the graph has no nodes")
    idx = {v: i for i, v in enumerate(nodes)}
    adj = [dict() for _ in nodes]
    for e in gr._edges_list():
        a, b = idx[e._n1], idx[e._n2]
        if a != b:
            adj[a][b] = adj[b][a] = 1
    return nodes, adj


def install(session):
    from .algorithms import store_partition

    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def store(nodes, lab, name):
        return store_partition(session.graph, [[nodes[i] for i in range(len(nodes)) if lab[i] == r]
                                               for r in range(max(lab) + 1)], name, "group")

    @cmd
    def sbmHierarchy(degreeCorrected=True, restarts=1, seed=0, name="sbm_level"):
        """Fits Peixoto's nested stochastic block model (2014): groups of
        nodes, groups of those groups, and so on up to a single group, each
        level a block model of the one below. Its description length (in
        nats, as graph-tool's NestedBlockState.entropy()) is lower than a
        flat fit's when the network has structure at several scales, and the
        hierarchy lets it find more, smaller groups at the bottom than a flat
        fit can afford. Level 0 is chosen by the whole hierarchy's
        description length; each level above is fitted on the one below.
        Each node's group at level l goes in the node field <name><l>
        (sbm_level0 is the finest; 0 = largest group). Returns the level-0
        groups, with the number of groups per level in .levels, each level's
        share of the description length in .dls and the total in .dl. Edge
        direction and self-loops are ignored.

        Arguments:
            degreeCorrected  as in sbmClusters: true lets hubs and small
                             nodes share a group
            restarts         how many fits to try, keeping the shortest
            seed             random seed
            name             the start of the node fields' names

        Example: sbmHierarchy()  then  colorize(sbm_level1)"""
        nodes, adj = _simple(session.graph)
        fits = []
        for j in range(max(1, int(restarts))):
            levels = nested(adj, "dc" if degreeCorrected else "ndc", random.Random(int(seed) + j))
            dls = [level_dl(s) for s in levels]
            fits.append((sum(dls), levels, dls))
        dl, levels, dls = min(fits, key=lambda f: f[0])
        base = str(getattr(name, "name", name))
        lab, out = list(range(len(nodes))), None
        for lv, st in enumerate(levels):
            if lv and st.B == 1 and levels[lv - 1].B == 1:
                break
            up = st.compact()
            lab = [up[x] for x in lab]
            res = store(nodes, lab, f"{base}{lv}")
            out = out if lv else res
        Bs = [s.B for s in levels]
        print(f"sbmHierarchy: groups by level {Bs}, description length {dl:.2f} nats (" +
              ", ".join(f"level {lv}: {x:.1f}" for lv, x in enumerate(dls)) + ")")
        object.__setattr__(out, "levels", Bs)
        object.__setattr__(out, "dls", [round(x, 4) for x in dls])
        object.__setattr__(out, "dl", round(dl, 4))
        return out

    @cmd
    def sbmPosterior(sweeps=1000, every=10, burnin=500, degreeCorrected=True, seed=0, name="sbm_class"):
        """Samples partitions from a stochastic block model's posterior,
        P(b | network) proportional to exp(-description length), instead of
        keeping only the best one: how sure the model is of each node's
        group, and how many groups the network supports. Starts from
        sbmClusters(count=None)'s fit and runs Metropolis-Hastings moves of
        one node at a time (Peixoto 2014), which may open or close groups.
        Each sample's labels are matched to the samples before it, so node
        marginals mean something. Stores the consensus partition (each
        node's most frequent group) in the node field <name> and that
        group's share of the samples in <name>_p. Returns the consensus
        groups, with each node's marginals in .marginals ({node: [p0, p1,
        ...]}), the share of samples with each number of groups in .B, the
        sampled description lengths in .dls and the mean-field entropy of the
        marginals (sum over nodes of -sum p ln p, in nats) in .entropy.

        Arguments:
            sweeps           how many sweeps (one proposed move per node) to
                             record over
            every            keep one sample every this many sweeps
            burnin           sweeps run first and not recorded
            degreeCorrected  as in sbmClusters
            seed             random seed
            name             the node field for the consensus groups

        Example: r = sbmPosterior()  then  r.B"""
        nodes, adj = _simple(session.graph)
        if int(every) < 1 or int(sweeps) < int(every):
            raise GuessError("sbmPosterior: every should be at least 1 and sweeps at least every")
        rng = random.Random(int(seed))
        st, _ = minimize(adj, "dc" if degreeCorrected else "ndc", rng)
        M, Bs, dls = sample(st, rng, int(sweeps), int(every), int(burnin))
        K = max(y for row in M for y in row) + 1
        P = [[row.get(y, 0) / len(Bs) for y in range(K)] for row in M]
        keep = sorted({max(range(K), key=lambda y: p[y]) for p in P})
        cons = [keep.index(max(range(K), key=lambda y: p[y])) for p in P]
        out = store(nodes, cons, name)
        fld = session.graph.node_schema[str(getattr(name, "name", name))]
        order = sorted(range(len(keep)), key=lambda r: fld.get(nodes[cons.index(r)]))      # stored order: 0 = largest
        cols = [keep[r] for r in order] + [y for y in range(K) if y not in keep]
        fp = session.graph.addNodeField(f"{fld.name}_p", "DOUBLE", None)
        for i, v in enumerate(nodes):
            fp.set(v, max(P[i]))
        H = -sum(p * log(p) for row in P for p in row if p > 0)
        share = {B: Bs.count(B) / len(Bs) for B in sorted(set(Bs))}
        print(f"sbmPosterior: {len(Bs)} samples; groups: " + ", ".join(f"{B}: {x:.0%}" for B, x in share.items()) +
              f"; consensus {len(keep)} group{'s' * (len(keep) != 1)}; mean-field entropy {H:.2f} nats")
        object.__setattr__(out, "marginals", {v: [P[i][y] for y in cols] for i, v in enumerate(nodes)})
        object.__setattr__(out, "B", share)
        object.__setattr__(out, "dls", [round(x, 4) for x in dls])
        object.__setattr__(out, "entropy", round(H, 4))
        return out
