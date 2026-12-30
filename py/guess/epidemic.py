"""Epidemiology: outbreaks on contact networks, transmission trees and
travel networks. (spread(), the single simulated outbreak, is in extras and
shares the simulation here.)

    outbreaks(runs=200)              many simulated outbreaks: size, risk per node
    offspring()                      R, dispersion k and superspreading in a transmission tree
    effectiveDistance(origin)        Brockmann-Helbing distance through a travel network
    influenceMax(k)                  k seeds for the largest expected spread (Kempe et al.)
"""
import math
import random

import numpy as np

from .model import BOOL, DOUBLE, INT, NODE, Field, GSet, GuessError, Node, as_field, elements_of, progress_range

MODELS = ("si", "sir", "sis", "sirs", "seir", "cascade", "threshold")
MODEL_NAMES = '"SI", "SIR", "SIS", "SIRS", "SEIR", "cascade" or "threshold"'


class Counts(list):
    """[(step, S, I, R)] per step; .exposed lists E per step for SEIR."""


def edge_spells(gr):
    """{(node, neighbor): [(onset, terminus)]} from the edges' ranges, the way contacts()
    pairs them; pairs with an edge without ranges are left out (always on)."""
    out, always = {}, set()
    for e in gr._edges_list():
        pairs = [(e._n1, e._n2)] if e._directed else [(e._n1, e._n2), (e._n2, e._n1)]
        iv = gr.ranges.get(e)
        for k in pairs:
            if iv is None:
                always.add(k)
            else:
                out.setdefault(k, []).extend(iv)
    for k in always:
        out.pop(k, None)
    return out


def contacts(gr, beta, weight=None, follow_direction=True, rates=False):
    """({node: [(neighbor, chance per step)]}, {node: [nodes whose state it watches]}).
    The second is for the threshold model: on a directed edge a -> b, a watches
    b (a names b, so b's adoption exposes a, as netdiffuseR). With a weight field, an edge of weight w transmits with chance
    1 - (1 - beta)**w per step (beta per unit of weight: per minute, say);
    rates=True: beta is a rate and the edge's rate is beta * w."""
    out = {n: [] for n in gr._nodes_list()}
    inc = {n: [] for n in gr._nodes_list()}
    b = float(beta)
    for e in gr._edges_list():
        if e._n1 is e._n2:
            continue
        p = b
        if weight is not None:
            w = weight.get(e)
            w = float(w) if isinstance(w, (int, float)) and not isinstance(w, bool) else 0.0
            p = b * max(0.0, w) if rates else 1.0 - (1.0 - b) ** max(0.0, w)
        out[e._n1].append((e._n2, p))
        inc[e._n1].append(e._n2)
        if not (e._directed and follow_direction):
            out[e._n2].append((e._n1, p))
            inc[e._n2].append(e._n1)
    return out, inc


def node_thresholds(gr, threshold):
    """The threshold model's threshold: a number, or {node: number} from a
    node field (given or named) for thresholds that differ by node."""
    if isinstance(threshold, (int, float)) and not isinstance(threshold, bool):
        return float(threshold)
    f = as_field(gr, threshold, "threshold", (NODE,))
    th = {n: f.get(n) for n in gr._nodes_list()}
    bad = [n for n, v in th.items() if not isinstance(v, (int, float)) or isinstance(v, bool)]
    if bad:
        raise GuessError(f"threshold: {bad[0]._name} has no number in {f.name}")
    return th


def simulate(nodes, out, inc, start, model, gamma, threshold, steps, rng, immune=(), waning=0.0, sigma=0.5,
             duration=None, record=None, count=False, spells=None):
    """One outbreak. Returns ({node: S/E/I/R/V}, {node: step first reached or -1},
    Counts [(step, S, I, R)] with .exposed for SEIR). Immune nodes are V: never
    infected. SIS: infected nodes recover to S with probability gamma per step;
    SIRS: recovered nodes lose immunity with probability `waning` per step;
    SEIR: infected nodes are first Exposed (not yet infectious) and become
    infectious with probability `sigma` per step. duration=k: infectious for
    exactly k steps instead of recovering with probability gamma (then SIR is
    exactly bond percolation with T = 1 - (1 - beta)**k). counts.infected_steps
    gives each node's number of steps spent infectious; counts.infected_by the
    node that first infected each one (seeds, and the threshold model, none).
    threshold may be {node: threshold}, a share of the nodes it watches (in
    inc) or with count=True their number. spells, {(node, neighbor): [(onset,
    terminus)]} (a pair left out: always on), keeps step t to the contacts on at
    time t. record, a list, gets the set of
    infectious nodes at each step from step 0."""
    m = model
    state = {n: "S" for n in nodes}
    for n in immune:
        state[n] = "V"
    # the nodes in each state, walked in node order so the random draws come in the same order
    # as a scan of every node would make them (a step costs about the infected, not all nodes)
    order = {n: i for i, n in enumerate(nodes)}
    of = {"I": set(), "E": set(), "R": set()}

    def put(n, st):
        old = state[n]
        if old in of:
            of[old].discard(n)
        if st in of:
            of[st].add(n)
        state[n] = st

    def walk(st):
        return sorted(of[st], key=order.__getitem__)
    when = {n: -1 for n in nodes}
    for n in start:
        if state[n] == "S":
            put(n, "I")
            when[n] = 0
    fresh = [n for n in start if when[n] == 0]
    n_v = sum(1 for v in state.values() if v == "V")
    counts = Counts([(0, sum(1 for v in state.values() if v == "S"), len(fresh), 0)])
    counts.exposed = [0]
    since = {n: 0 for n in start if when[n] == 0}       # step each infectious node became infectious
    steps_in = {n: 0 for n in nodes}
    by, src = {}, {}
    dur = None if duration is None else max(1, int(duration))
    g_, w_, s_ig = float(gamma), float(waning), float(sigma)
    th = threshold if isinstance(threshold, dict) else dict.fromkeys(nodes, float(threshold))
    if record is not None:
        record.append(set(of["I"]))
    for t in range(1, int(steps) + 1):
        new, seen = [], set()
        if m == "threshold":
            for n in nodes:
                if state[n] == "S" and inc[n]:
                    if sum(1 for p in inc[n] if state[p] == "I") / (1 if count else len(inc[n])) >= th[n]:
                        new.append(n)
        else:
            sources = fresh if m == "cascade" else walk("I")
            for n in sources:
                for nb, p in out[n]:
                    if spells is not None and (n, nb) in spells and not any(a <= t < b for a, b in spells[n, nb]):
                        continue
                    if state[nb] == "S" and nb not in seen and rng.random() < p:
                        new.append(nb)
                        seen.add(nb)
                        src[nb] = n
        recovered, waned, onset = [], [], []
        infectious = walk("I")
        for n in infectious:
            steps_in[n] += 1
        if m in ("sir", "sis", "sirs", "seir"):
            if dur is not None:
                recovered = [n for n in infectious if t - since.get(n, 0) >= dur]
            else:
                recovered = [n for n in infectious if rng.random() < g_]
        if m == "sirs" and w_ > 0:
            waned = [n for n in walk("R") if rng.random() < w_]
        if m == "seir":
            onset = [n for n in walk("E") if rng.random() < s_ig]
        for n in new:
            put(n, "E" if m == "seir" else "I")
            if m != "seir":
                since[n] = t
            if when[n] < 0:
                when[n] = t
                if n in src:
                    by[n] = src[n]
        for n in onset:
            put(n, "I")
            since[n] = t
        for n in recovered:
            put(n, "S" if m == "sis" else "R")
        for n in waned:
            put(n, "S")
        fresh = new
        i_, e_ = len(of["I"]), len(of["E"])
        s_ = len(state) - i_ - e_ - len(of["R"]) - n_v
        counts.append((t, s_, i_, len(state) - s_ - i_ - e_ - n_v))
        counts.exposed.append(e_)
        if record is not None:
            record.append(set(of["I"]))
        if m in ("sir", "sis", "sirs", "seir"):
            if i_ == 0 and e_ == 0:
                break
        elif not new and (spells is None or m != "si"):     # over spells, an SI contact may come on later
            break
    counts.infected_steps = steps_in
    counts.infected_by = by
    return state, when, counts


def simulate_ct(nodes, out, start, model, gamma, until, rng, immune=(), waning=0.0, sigma=0.5):
    """One outbreak in continuous time (Gillespie's direct method): each infected
    node infects each susceptible neighbor at rate beta (the chances in `out`, read
    as rates), recovers at rate gamma; sigma and waning are rates too. Returns what
    simulate does, with times instead of steps: Counts [(time, S, I, R)] after each
    event, `when` the time a node was first reached, infected_steps the time spent
    infectious. Stops when nothing can change or after time `until`."""
    if model not in ("si", "sir", "sis", "sirs", "seir"):
        raise GuessError('continuous time is for "SI", "SIR", "SIS", "SIRS" and "SEIR"')
    n = len(nodes)
    ix = {v: i for i, v in enumerate(nodes)}
    nb = [[(ix[w], p) for w, p in out[v]] for v in nodes]
    inc = [[] for _ in nodes]
    for i, lst in enumerate(nb):
        for j, p in lst:
            inc[j].append((i, p))
    state = ["S"] * n
    for v in immune:
        state[ix[v]] = "V"
    pressure = np.zeros(n)                      # infection rate on each susceptible node
    of = {"I": [], "E": [], "R": []}            # members, with O(1) random pick and removal
    pos = {}
    when = [-1.0] * n
    since, spent, by = {}, [0.0] * n, {}
    g_, s_ig, w_ = float(gamma), float(sigma), float(waning)
    t = 0.0

    def put(i, st):
        old = state[i]
        if old in of:
            lst, k = of[old], pos.pop(i)
            last = lst.pop()
            if last != i:
                lst[k] = last
                pos[last] = k
        if old == "I":
            spent[i] += t - since.pop(i)
            for j, p in nb[i]:
                if state[j] == "S":
                    pressure[j] -= p
                    if pressure[j] < 1e-12:      # rounding left over once its last infected neighbor is gone
                        pressure[j] = 0.0
        if st in of:
            pos[i] = len(of[st])
            of[st].append(i)
        state[i] = st
        if st == "S":
            pressure[i] = sum(p for j, p in inc[i] if state[j] == "I")
        else:
            pressure[i] = 0.0
        if st == "I":
            since[i] = t
            for j, p in nb[i]:
                if state[j] == "S":
                    pressure[j] += p
    for v in start:
        i = ix[v]
        if state[i] == "S":
            put(i, "I")
            when[i] = 0.0
    n_v = state.count("V")

    def row():
        i_, e_, r_ = len(of["I"]), len(of["E"]), len(of["R"])
        return (t, n - i_ - e_ - r_ - n_v, i_, r_)
    counts = Counts([row()])
    counts.exposed = [0]
    recovers = model != "si"
    while True:
        # shortcut: each event scans every node (O(n)); use a sum tree (O(log n)) if 100k+ node runs matter
        cs = np.cumsum(pressure)
        rates = (cs[-1] if n else 0.0, g_ * len(of["I"]) if recovers else 0.0, s_ig * len(of["E"]),
                 w_ * len(of["R"]) if model == "sirs" else 0.0)
        total = float(sum(rates))               # a plain float, so event times print as numbers
        if total <= 0:
            break
        dt = rng.expovariate(total)
        if t + dt > until:
            break
        t += dt
        u = rng.random() * total
        if u < rates[0]:
            j = min(int(np.searchsorted(cs, u, side="right")), n - 1)
            while pressure[j] <= 0:             # rounding at a boundary: step back to a real candidate
                j -= 1
            r = rng.random() * pressure[j]
            for i, p in inc[j]:
                if state[i] == "I":
                    r -= p
                    if r < 0:
                        break
            by[j] = i
            put(j, "E" if model == "seir" else "I")
            if when[j] < 0:
                when[j] = t
        elif u < rates[0] + rates[1]:
            put(of["I"][rng.randrange(len(of["I"]))], "S" if model == "sis" else "R")
        elif u < rates[0] + rates[1] + rates[2]:
            put(of["E"][rng.randrange(len(of["E"]))], "I")
        else:
            put(of["R"][rng.randrange(len(of["R"]))], "S")
        counts.append(row())
        counts.exposed.append(len(of["E"]))
    for i in list(since):
        spent[i] += t - since[i]
    counts.infected_steps = {nodes[i]: spent[i] for i in range(n)}
    counts.infected_by = {nodes[j]: nodes[i] for j, i in by.items()}
    return ({nodes[i]: state[i] for i in range(n)}, {nodes[i]: when[i] for i in range(n)}, counts)


def infected_curves(runs, until=None, points=101, low=0.1, high=0.9):
    """Median and quantile band of the infected count over time across runs (each a
    Counts of (time, S, I, R)), read on an even grid of times as a step function (a
    run stays as it ended): {"time", "median", "low", "high"}."""
    end = max(c[-1][0] for c in runs) if until is None else float(until)
    grid = np.linspace(0.0, end, int(points))
    ys = []
    for c in runs:
        ts = np.array([r[0] for r in c], float)
        ii = np.array([r[2] for r in c], float)
        k = np.searchsorted(ts, grid, side="right") - 1
        ys.append(ii[k])                        # a finished run stays as it ended
    ys = np.array(ys)
    return {"time": grid.tolist(), "median": np.median(ys, 0).tolist(),
            "low": np.quantile(ys, low, 0).tolist(), "high": np.quantile(ys, high, 0).tolist()}


class OutbreakSizes(list):
    """The final size of each simulated outbreak (nodes reached, seeds included),
    with a summary: .mean, .median, .large (share of runs reaching more than
    `large` of the nodes) and .meanLarge (mean size of those)."""

    def __init__(self, sizes, n, large):
        super().__init__(sizes)
        object.__setattr__(self, "n", n)
        a = np.array(sizes, dtype=float) if sizes else np.zeros(1)
        big = a[a > large * n]
        object.__setattr__(self, "mean", float(a.mean()))
        object.__setattr__(self, "median", float(np.median(a)))
        object.__setattr__(self, "large", float(len(big) / len(a)))
        object.__setattr__(self, "meanLarge", float(big.mean()) if len(big) else 0.0)

    def __repr__(self):
        return (f"<{len(self)} outbreaks: mean size {self.mean:.1f} of {self.n}, "
                f"{self.large:.0%} large (mean {self.meanLarge:.1f})>")


class Offspring(dict):
    """{case: number it infected}, with .R (mean), .k (dispersion), .zero (share
    infecting no one) and .top20 (share of transmissions from the most
    infectious 20% of cases)."""

    def __repr__(self):
        return (f"<{len(self)} cases: R = {self.R:.2f}, k = {self.k:.2f}, "
                f"{self.zero:.0%} infected no one, the top 20% caused {self.top20:.0%}>")


def rr_sampler(gr, nodes, model, beta, wf, rng):
    """The reverse-reachable set sampler of influenceMax (Borgs et al. 2014): a function giving
    a random node's index and the indices of everyone who could have passed it on to it."""
    n = len(nodes)
    idx = {x: i for i, x in enumerate(nodes)}
    out, _ = contacts(gr, beta, wf)
    rev = [[] for _ in nodes]               # who can pass it to node i, with the chance (cascade) or weight (linear)
    for u, lst in out.items():
        for v, p in lst:
            if model == "cascade":
                rev[idx[v]].append((idx[u], p))
    if model == "linear":
        for e in gr._edges_list():
            if e._n1 is e._n2:
                continue
            w = wf.get(e) if wf is not None else 1.0
            w = float(w) if isinstance(w, (int, float)) and not isinstance(w, bool) and w > 0 else 0.0
            a, b = idx[e._n1], idx[e._n2]
            rev[b].append((a, w))
            if not e._directed:
                rev[a].append((b, w))
        for i, lst in enumerate(rev):      # each node follows one in-neighbor, chosen by weight
            tot = sum(w for _, w in lst)
            rev[i] = [(u, w / tot) for u, w in lst] if tot > 0 else []

    def rr_set():
        """A random node and everyone who could have passed it on to it."""
        v = rng.randrange(n)
        rr_set.root = v
        seen = {v}
        if model == "cascade":
            todo = [v]
            while todo:
                x = todo.pop()
                for u, p in rev[x]:
                    if u not in seen and rng.random() < p:
                        seen.add(u)
                        todo.append(u)
        else:
            x = v
            while rev[x]:
                r, u = rng.random(), None
                for cand, p in rev[x]:
                    r -= p
                    if r < 0:
                        u = cand
                        break
                if u is None or u in seen:
                    break
                seen.add(u)
                x = u
        return seen

    return rr_set


def nb_dispersion(xs):
    """Maximum-likelihood dispersion k of a negative binomial with the sample's mean."""
    xs = [int(x) for x in xs]
    mu = sum(xs) / len(xs) if xs else 0.0
    if mu <= 0:
        return float("inf")

    def ll(k):
        return sum(math.lgamma(x + k) - math.lgamma(k) - math.lgamma(x + 1)
                   + k * math.log(k / (k + mu)) + x * math.log(mu / (k + mu)) for x in xs)

    lo, hi = math.log(1e-3), math.log(1e3)            # golden-section search on log k
    r = (math.sqrt(5) - 1) / 2
    a, b = hi - r * (hi - lo), lo + r * (hi - lo)
    fa, fb = ll(math.exp(a)), ll(math.exp(b))
    for _ in range(80):
        if fa > fb:
            hi, b, fb = b, a, fa
            a = hi - r * (hi - lo)
            fa = ll(math.exp(a))
        else:
            lo, a, fa = a, b, fb
            b = lo + r * (hi - lo)
            fb = ll(math.exp(b))
    k = math.exp((lo + hi) / 2)
    return float("inf") if k > 999 else k


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def g():
        return session.graph

    def node_list(seq, what):
        out = [x for x in elements_of(seq) if isinstance(x, Node)]
        if not out:
            raise GuessError(f"{what} needs nodes")
        return out

    def weight_field(weight):
        if weight is None:
            return None
        if isinstance(weight, str):
            f = g().edge_schema.get(weight)
            if f is None:
                raise GuessError(f"there's no edge field '{weight}'")
            return f
        if isinstance(weight, Field):
            return weight
        raise GuessError("weight should be an edge field, e.g. weight")

    @cmd
    def influenceMax(k, model="cascade", beta=0.1, weight=None, samples=20000, seed=0, name="influencer"):
        """Picks the k seed nodes that together reach the most nodes, on average,
        when something spreads from them (Kempe, Kleinberg and Tardos 2003): who
        to give free samples, or whom to brief first. Picks are greedy, each
        adding the most expected reach, which is within 63% of the best possible
        set; reach is estimated from reverse-reachable sets (Borgs et al. 2014):
        random nodes and everyone who could have reached each. Directed edges are
        followed in their direction. Stores `influence` (a node's own expected
        reach, itself included) and the pick order, prints the expected reach as
        seeds are added (estimated again on fresh samples, since the picks look
        best on the samples they were chosen with), and returns the seeds in the
        order chosen.

        Arguments:
            k        how many seed nodes to pick
            model    "cascade" (independent cascade, as spread(model="cascade")):
                     each newly reached node gets one chance, beta, to pass it to
                     each neighbor; "linear" (linear threshold): each node has a
                     random threshold and is reached when the reached share of
                     its neighbors (by weight) passes it
            beta     the chance of passing it along an edge, for "cascade"
                     (default 0.1)
            weight   an edge field of contact weights: an edge of weight w passes
                     it with chance 1 - (1 - beta)**w (default: every edge 1)
            samples  how many reverse-reachable sets estimate reach (default 20000)
            seed     random seed
            name     the node field for the pick order (1 for the first pick, 2
                     for the next; 0 for the rest; default influencer)

        Example: influenceMax(5)"""
        k = int(k)
        if model not in ("cascade", "linear"):
            raise GuessError('model should be "cascade" or "linear"')
        gr = g()
        nodes = gr._nodes_list()
        n = len(nodes)
        if not 0 < k <= n:
            raise GuessError(f"k should be between 1 and the number of nodes ({n})")
        wf = weight_field(weight)
        rng = random.Random(int(seed))
        rr_set = rr_sampler(gr, nodes, model, beta, wf, rng)
        theta = int(samples)
        sets = [list(rr_set()) for _ in range(theta)]
        member = [[] for _ in nodes]            # node -> the sets it is in
        for t, rs in enumerate(sets):
            for x in rs:
                member[x].append(t)
        gain = np.array([len(m) for m in member])
        f_inf = gr.addNodeField("influence", DOUBLE, 0.0)
        for i, x in enumerate(nodes):
            f_inf.set(x, round(n * gain[i] / theta, 3))
        covered = np.zeros(theta, bool)
        picks = []
        for _ in range(k):
            best = int(np.argmax(gain))
            picks.append(best)
            for t in member[best]:
                if not covered[t]:
                    covered[t] = True
                    for x in sets[t]:
                        gain[x] -= 1
            gain[best] = -1
        # the reach of the picks, from fresh sets: the ones they were chosen on flatter them
        order = {x: r for r, x in enumerate(picks)}
        first = np.array([min((order[x] for x in rr_set() if x in order), default=k) for _ in range(theta)])
        reach = [n * float((first <= r).mean()) for r in range(k)]
        label = str(getattr(name, "name", name))
        f = gr.addNodeField(label, INT, 0)
        for x in nodes:
            f.set(x, 0)
        for r, i in enumerate(picks):
            f.set(nodes[i], r + 1)
        print(f"influenceMax ({model}{f', beta {beta}' if model == 'cascade' else ''}): expected reach "
              + ", ".join(f"{r:.1f}" for r in reach) + f" of {n} nodes with 1..{k} seeds")
        return GSet([nodes[i] for i in picks], f"{k} seeds chosen by influenceMax")

    @cmd
    def outbreaks(runs=200, seeds=1, model="SIR", beta=0.3, gamma=0.1, threshold=0.5, immune=None,
                  weight=None, steps=1000, large=0.1, seed=0, name="risk", show=True, waning=0.05, sigma=0.5,
                  duration=None, continuous=False, curves=False, exposure="share"):
        """Repeats spread() many times, because one simulated outbreak is an
        anecdote. Charts the final sizes (hover a bar to see where those
        outbreaks started), and returns them (.mean, .median, .large = share of
        runs reaching more than `large` of the nodes; with curves=true also
        .curves, the median infected count over time).

        Arguments:
            runs       how many outbreaks to simulate (default 200)
            seeds      where each run starts: a number of random nodes, or the
                       given nodes
            model      "SI", "SIR", "SIS", "SIRS", "SEIR", "cascade" or
                       "threshold", as in spread
            beta       the chance per step of infecting a neighbor, as in spread
            gamma      the chance per step of recovering, as in spread
            threshold  for "threshold": the share of neighbors that must be
                       active, or a node field of each node's share, as in
                       spread
            immune     nodes (vaccinated, isolated) that can't be infected or
                       start an outbreak
            weight     an edge field that makes long contacts riskier (see spread)
            steps      the most steps a run may take (default 1000)
            large      the share of the nodes an outbreak must pass to count as
                       large (default 0.1)
            seed       random seed
            name       the node field for each node's share of runs it was
                       reached in (default risk)
            show       true charts the final sizes
            waning     for "SIRS": the chance per step that immunity wears off
            sigma      for "SEIR": the chance per step that an exposed node
                       becomes infectious
            duration   make every infection last exactly this many steps instead
                       of recovering with chance gamma (default: use gamma)
            continuous  true runs in continuous time, as spread(continuous=true):
                       beta, gamma, sigma and waning are rates and steps is
                       the latest time
            curves     true charts the median number infected over time
                       across the runs, with the 10% and 90% quantiles
                       dashed (igraph's plot of sir), instead of the sizes;
                       they are in .curves: time, median, low, high
            exposure   for "threshold": "share" (default) or "count", as in
                       spread

        Example: outbreaks(500)"""
        gr = g()
        m = str(model).lower()
        if m not in MODELS:
            raise GuessError(f"model should be {MODEL_NAMES}")
        nodes = gr._nodes_list()
        out, inc = contacts(gr, beta, weight_field(weight), rates=continuous)
        if continuous and duration is not None:
            raise GuessError("outbreaks: duration= is for steps (leave out continuous=true)")
        imm = set(node_list(immune, "immune")) if immune is not None else set()
        th = node_thresholds(gr, threshold)
        if exposure not in ("share", "count"):
            raise GuessError('outbreaks: exposure should be "share" or "count"')
        pool = [n for n in nodes if n not in imm]
        fixed = None if isinstance(seeds, (int, float)) and not isinstance(seeds, bool) else node_list(seeds, "seeds")
        if fixed is None and not pool:
            raise GuessError("every node is immune")
        rng = random.Random(seed)
        hits = {n: 0 for n in nodes}
        sizes, starts, kept = [], [], []
        runs = max(1, int(runs))
        for _ in progress_range(runs, "runs"):
            start = fixed if fixed is not None else rng.sample(pool, min(len(pool), max(1, int(seeds))))
            if continuous:
                _st, when, c = simulate_ct(nodes, out, start, m, gamma, float(steps), rng, imm,
                                           waning=waning, sigma=sigma)
            else:
                _st, when, c = simulate(nodes, out, inc, start, m, gamma, th, steps, rng, imm,
                                        waning=waning, sigma=sigma, duration=duration, count=exposure == "count")
            if curves:
                kept.append(c)
            reached = [n for n, t in when.items() if t >= 0]
            for n in reached:
                hits[n] += 1
            sizes.append(len(reached))
            starts.append(start)
        f = gr.addNodeField(str(name), DOUBLE, 0.0)
        for n in nodes:
            f.set(n, hits[n] / runs)
        res = OutbreakSizes(sizes, len(nodes), float(large))
        if curves:
            cv = infected_curves(kept)
            object.__setattr__(res, "curves", cv)
            if show:
                line = lambda key: [[t, y] for t, y in zip(cv["time"], cv[key])]      # noqa: E731
                session.chart_out({"type": "chart", "id": "chart:line:outbreaks", "kind": "line",
                                   "title": f"Infected over time ({model}, {runs} runs)",
                                   "xlabel": "time" if continuous else "step", "ylabel": "infected", "items": [],
                                   "series": [{"name": "median", "color": 0xd7191c, "points": line("median")},
                                              {"name": "10%", "color": 0xd7191c, "points": line("low"), "dash": True},
                                              {"name": "90%", "color": 0xd7191c, "points": line("high"),
                                               "dash": True}]})
        if show:
            print(f"{runs} outbreaks ({model}): mean size {res.mean:.1f} of {len(nodes)} "
                  f"({res.mean / max(1, len(nodes)):.0%}); {res.large:.0%} reached more than {float(large):.0%}")
        if show and not curves:
            bins = 10
            width = max(1.0, len(nodes) / bins)
            counts = [0] * bins
            seeds = [dict() for _ in range(bins)]     # bar -> the people those runs started from
            for x, st in zip(sizes, starts):
                b = min(bins - 1, int(x / width))
                counts[b] += 1
                for n in st:
                    seeds[b][n._id] = None
            items = [{"label": f"{round(i * width)}–{round((i + 1) * width)}", "value": c, "color": 0xd7191c,
                      "ids": [["n", i_] for i_ in seeds[i]]} for i, c in enumerate(counts)]
            session.chart_out({"type": "chart", "id": "chart:bar:outbreaks", "kind": "bar", "title": "Outbreak sizes",
                          "xlabel": "nodes reached", "ylabel": "runs", "items": items})
        return res

    @cmd
    def offspring(cases=None, show=True, name="offspring_count"):
        """Reads a transmission tree (directed edges from infector to infected) and
        counts how many each case infected (its outdegree). Returns them with R
        (the mean), the dispersion k of a negative binomial fitted to them (small
        k, below 1: a few superspreaders cause most transmission), the share who
        infected no one, and the share of transmissions caused by the top 20% of
        cases.

        Arguments:
            cases  only these cases, e.g. offspring(onset < 28); their infections
                   count wherever they lead (default: all nodes)
            show   true prints the numbers and charts the counts
            name   the node field for each node's count (default offspring_count)"""
        gr = g()
        if not any(e._directed for e in gr._edges_list()):
            raise GuessError("offspring() needs a directed transmission tree (infector -> infected)")
        nodes = gr._nodes_list() if cases is None else node_list(cases, "offspring")
        kids = {n: 0 for n in gr._nodes_list()}
        for e in gr._edges_list():
            if e._directed and e._n1 is not e._n2:
                kids[e._n1] += 1
        f = gr.addNodeField(str(getattr(name, "name", name)), INT, 0)
        for n, c in kids.items():
            f.set(n, c)
        res = Offspring((n, kids[n]) for n in nodes)
        xs = sorted(res.values(), reverse=True)
        total = sum(xs)
        res.R = total / len(xs) if xs else 0.0
        res.k = nb_dispersion(xs)
        res.zero = sum(1 for x in xs if x == 0) / len(xs) if xs else 0.0
        top = xs[:max(1, round(0.2 * len(xs)))]
        res.top20 = sum(top) / total if total else 0.0
        if show:
            print(repr(res)[1:-1])
            hi = max(xs) if xs else 0
            items = [{"label": str(c), "value": sum(1 for x in xs if x == c), "color": 0xd7191c,
                      "ids": [n._id for n in nodes if kids[n] == c]} for c in range(hi + 1)]
            session.chart_out({"type": "chart", "id": "chart:bar:offspring", "kind": "bar", "title": "Offspring",
                          "xlabel": "people infected", "ylabel": "cases", "items": items})
        return res

    @cmd
    def effectiveDistance(node, weight="weight", name="eff_distance"):
        """Measures how 'close' every node is to the given one through a travel
        network, as an epidemic would see it (Brockmann and Helbing, Science
        2013). From node m, the share of m's traffic (weight) that goes to n is
        P; the step m -> n costs 1 - ln P, so busy routes are short and a route
        among many is long. Marks the edges of the shortest-path tree in the edge
        field `eff_tree`. Arrival times of real epidemics grow almost linearly
        with it. Returns the field.

        Arguments:
            node    where the epidemic starts
            weight  the edge field of traffic (None: every edge 1)
            name    the node field for the shortest total (unreachable nodes get
                    None; default eff_distance)"""
        gr = g()
        src = node_list(node, "effectiveDistance")[0]
        wf = weight_field(weight) if weight is not None else None
        out = {n: [] for n in gr._nodes_list()}
        for e in gr._edges_list():
            if e._n1 is e._n2:
                continue
            w = wf.get(e) if wf is not None else 1.0
            w = float(w) if isinstance(w, (int, float)) and not isinstance(w, bool) and w > 0 else 0.0
            if w <= 0:
                continue
            out[e._n1].append((e._n2, w, e))
            if not e._directed:
                out[e._n2].append((e._n1, w, e))
        cost = {}
        for m, lst in out.items():
            tot = sum(w for _n, w, _e in lst)
            cost[m] = [(n, 1.0 - math.log(w / tot), e) for n, w, e in lst]
        import heapq
        dist, via = {src: 0.0}, {}
        heap, k = [(0.0, 0, src)], 1
        done = set()
        while heap:
            d, _k, m = heapq.heappop(heap)
            if m in done:
                continue
            done.add(m)
            for n, c, e in cost[m]:
                if n not in dist or d + c < dist[n] - 1e-12:
                    dist[n], via[n] = d + c, e
                    heapq.heappush(heap, (d + c, k, n))
                    k += 1
        f = gr.addNodeField(str(name), DOUBLE, None)
        for n in gr._nodes_list():
            f.set(n, round(dist[n], 4) if n in dist else None)
        t = gr.addEdgeField("eff_tree", BOOL, False)
        tree = {id(e) for e in via.values()}
        for e in gr._edges_list():
            t.set(e, id(e) in tree)
        return f
