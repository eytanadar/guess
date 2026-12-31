"""Discrete-state dynamics on a network (Menczer, Fortunato and Davis,
A First Course in Network Science, chapter 7).

    voter(4)                           random opinions A-D, copied from neighbors until all agree
    voter(4, sync=false, unfriend=true)  ... and ties between disagreeing nodes are cut
    ising(0.2)                         Glauber dynamics of the Ising model: spins +1/-1 follow their neighbors
    schelling(2, empty=0.2)            Schelling's segregation: unhappy agents move to empty nodes
    simulateStates(start, rule)        any rule: a node's next state from its own and its neighbors'
    degroot(0.35, noise=0.15)          noisy linear diffusion (DeGroot averaging) of numbers
    saveRuns(runs, "runs.csv")         runs' histories as a time-series table, for makeFromTimeSeries
"""
import csv
import inspect
import math
import random
from collections import Counter

import numpy as np

from .model import BOOL, DOUBLE, INT, NODE, STRING, GuessError, Node, as_field


class History(list):
    """The states at each step: h[t] is {node: state} after t steps (h[0] is
    the start). h.steps is how many steps ran, h.stopped whether the stop
    condition (consensus, for the voter model) was met, h.counts(t) how many
    nodes are in each state at step t (default: the last)."""

    def __init__(self, start, title):
        super().__init__([dict(start)])
        self.title = title
        self.stopped = False

    @property
    def steps(self):
        return len(self) - 1

    def counts(self, step=-1):
        return Counter(self[step].values())

    def __repr__(self):
        c = ", ".join(f"{k}: {v}" for k, v in sorted(self.counts().items(), key=lambda kv: str(kv[0])))
        return f"<{self.title}: {self.steps} steps{', stopped' if self.stopped else ''}; at the end {c}>"

    def __guess_segment__(self):
        return {"g": [repr(self)]}       # the console would otherwise link every node of every step


def _ftype(values):
    if all(isinstance(v, bool) for v in values):
        return BOOL
    if all(isinstance(v, int) and not isinstance(v, bool) for v in values):
        return INT
    if all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in values):
        return DOUBLE
    return STRING


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def g():
        return session.graph

    def start_states(gr, start, what):
        nodes = gr._nodes_list()
        if not nodes:
            raise GuessError(f"{what} needs a graph with nodes")
        if isinstance(start, dict):
            st = {(k if isinstance(k, Node) else gr._nodes.get(str(k))): v for k, v in start.items()}
        else:
            f = as_field(gr, start, what, (NODE,))
            st = {n: f.get(n) for n in nodes}
        missing = [n for n in nodes if st.get(n) is None]
        if missing:
            raise GuessError(f"{what}: every node needs a starting state ({missing[0]._name} has none)")
        return {n: st[n] for n in nodes}

    def put_states(gr, name, st):
        t = _ftype(list(st.values()))
        f = gr.addNodeField(str(getattr(name, "name", name)), t, None)
        f.type = t                       # a field left by an earlier run may hold another type
        for n, v in st.items():
            f.set(n, v)
        return f

    def update_mode(sync, what):
        if isinstance(sync, str):
            if sync != "random":
                raise GuessError(f'{what}: sync should be true, false or "random"')
            return sync
        return bool(sync)

    def order_of(nodes, mode, rng):
        """Who updates, one at a time, in a step: a random order, or N random picks."""
        if mode == "random":
            return [rng.choice(nodes) for _ in nodes]
        order = nodes[:]
        rng.shuffle(order)
        return order

    def neighbor_lists(gr, nodes):
        """{node: [distinct neighbors]}, directions ignored, self-loops left out."""
        adj = {n: set() for n in nodes}
        for e in gr._edges_list():
            if e._n1 is not e._n2:
                adj[e._n1].add(e._n2)
                adj[e._n2].add(e._n1)
        return {n: sorted(adj[n], key=lambda m: m._id) for n in nodes}

    def chart(hist, title):
        n = max(1, len(hist[0]))
        counts = [Counter(s.values()) for s in hist]
        # shortcut: one line per state; for many states (numbers) plot a summary instead
        labels = sorted({k for c in counts for k in c}, key=str)
        session.ns["plotLine"]({str(k): [(t, c[k] / n) for t, c in enumerate(counts)] for k in labels},
                               title=title, xlabel="step", ylabel="share of nodes", yrange=(0, 1))

    @cmd
    def voter(opinions=4, sync=True, steps=100, unfriend=False, noise=0, seed=0, name="opinion", show=True):
        """The voter model: at each step every node copies the opinion of a
        neighbor picked at random, until everyone agrees (consensus) or
        `steps` steps have run. Edge directions are ignored; nodes with no
        neighbors keep their opinion. Stores the final opinions in a node
        field, charts the share of nodes holding each opinion at each step
        and returns the history: h[t] is {node: opinion} after t steps,
        h.steps how many ran, h.stopped whether they reached consensus.
        With unfriend=true (the adaptive voter model) a node, after copying,
        looks at another random neighbor and cuts its ties to it if they
        disagree; this removes edges from the graph (saveState first, or
        undo). With noise (the noisy voter model) a node sometimes ignores
        its neighbors and picks one of the starting opinions at random;
        consensus then never lasts, so all `steps` steps run.

        Arguments:
            opinions  how many opinions to hand out at random ("A", "B", ...),
                      or a node field or {node: opinion} of starting opinions
            sync      true updates every node at once from the last step's
                      opinions; false updates them one at a time in a random
                      order, each seeing the changes made before it; "random"
                      makes a step N updates of a node picked at random (one
                      listener at a time, so some nodes get two turns and
                      some none)
            steps     the most steps to run
            unfriend  true cuts ties between disagreeing neighbors (needs
                      sync=false or "random")
            noise     the chance per update that a node picks a random
                      opinion instead of copying a neighbor
            seed      random seed
            name      the node field for the opinions
            show      false skips the summary line and the chart

        Example: h = voter(4); h.steps"""
        gr = g()
        nodes = gr._nodes_list()
        if not nodes:
            raise GuessError("voter needs a graph with nodes")
        mode = update_mode(sync, "voter")
        if unfriend and mode is True:
            raise GuessError("voter: unfriend=true updates one node at a time; add sync=false")
        rng = random.Random(seed)
        if isinstance(opinions, int) and not isinstance(opinions, bool):
            if not 1 <= opinions <= 26:
                raise GuessError("voter: opinions should be from 1 to 26, or a field of starting opinions")
            st = {n: rng.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ"[:opinions]) for n in nodes}
        else:
            st = start_states(gr, opinions, "voter")
        adj = {n: {} for n in nodes}
        for e in gr._edges_list():
            a, b = e._n1, e._n2
            if a is not b:
                adj[a].setdefault(b, []).append(e)
                adj[b].setdefault(a, []).append(e)
        pool, noise = sorted(set(st.values()), key=str), float(noise)

        def listen(n, src):
            if noise and rng.random() < noise:
                return rng.choice(pool)
            return src[rng.choice(list(adj[n]))] if adj[n] else src[n]

        hist, cut = History(st, "voter"), 0
        while (noise or len(set(st.values())) > 1) and hist.steps < int(steps):
            if mode is True:
                st = {n: listen(n, st) for n in nodes}
            else:
                for n in order_of(nodes, mode, rng):
                    st[n] = listen(n, st)
                    if unfriend and adj[n]:
                        m = rng.choice(list(adj[n]))
                        if st[m] != st[n]:
                            for e in adj[n].pop(m):
                                gr.removeEdge(e)
                                cut += 1
                            del adj[m][n]
            hist.append(dict(st))
        hist.stopped = not noise and len(set(st.values())) <= 1
        put_states(gr, name, st)
        if show:
            end = (f"consensus on {next(iter(st.values()))} after {hist.steps} steps" if hist.stopped else
                   f"ran {hist.steps} steps; {len(set(st.values()))} opinions held at the end" if noise else
                   f"no consensus after {hist.steps} steps; {len(set(st.values()))} opinions left")
            print(f"voter: {end}" + (f"; {cut} edges cut" if unfriend else ""))
            chart(hist, "Voter model")
        return hist

    @cmd
    def ising(beta=0.2, steps=100, start=None, sync="random", seed=0, name="spin", show=True):
        """The Ising model under Glauber (heat-bath) dynamics: every node
        holds a spin, +1 or -1. A node that updates adds up its neighbors'
        spins (h) and picks +1 with probability 1 / (1 + exp(-2 beta h)), so
        it tends to agree with them, more so the larger beta (the inverse
        temperature). A step is a sweep of N updates of nodes picked at
        random. Edge directions and weights are ignored. Stores the final
        spins in a node field, charts the share of nodes at each spin per
        step and returns the history: h[t] is {node: spin} after t steps.

        Arguments:
            beta   the inverse temperature: 0 ignores the neighbors, large
                   values make neighbors agree
            steps  how many steps (sweeps) to run
            start  the starting spins: a node field or {node: spin} of +1 and
                   -1 (default: random)
            sync   "random" (N random picks per step, as Glauber dynamics),
                   false (every node once per step, in a random order) or
                   true (every node at once from the last step's spins)
            seed   random seed
            name   the node field for the spins
            show   false skips the summary line and the chart

        Example: h = ising(0.2, steps=300)"""
        gr = g()
        nodes = gr._nodes_list()
        if not nodes:
            raise GuessError("ising needs a graph with nodes")
        mode = update_mode(sync, "ising")
        rng = random.Random(seed)
        st = {n: rng.choice((-1, 1)) for n in nodes} if start is None else start_states(gr, start, "ising")
        if any(v not in (-1, 1) for v in st.values()):
            raise GuessError("ising: spins should be +1 or -1")
        adj, b = neighbor_lists(gr, nodes), float(beta)

        def flip(n, src):
            h = sum(src[m] for m in adj[n])
            return 1 if rng.random() < 1 / (1 + math.exp(max(-700.0, min(700.0, -2 * b * h)))) else -1

        hist = History(st, "ising")
        while hist.steps < int(steps):
            if mode is True:
                st = {n: flip(n, st) for n in nodes}
            else:
                for n in order_of(nodes, mode, rng):
                    st[n] = flip(n, st)
            hist.append(dict(st))
        put_states(gr, name, st)
        if show:
            print(f"ising: {hist.steps} steps at beta {b:g}; mean spin at the end "
                  f"{sum(st.values()) / len(st):+.3f}")
            chart(hist, "Ising model")
        return hist

    @cmd
    def schelling(groups=2, empty=0.2, tolerance=0.5, steps=50, ignoreEmpty=False, seed=0, name="group", show=True):
        """Schelling's segregation model on the network (cells are nodes,
        neighbors are linked nodes; makeLattice([50, 50]) gives the classic
        grid). Each node is empty (0) or holds an agent of a group (1, 2,
        ...). An agent is unhappy when the share of its neighbors in its own
        group is below `tolerance`. At each step every unhappy agent, in a
        random order, moves to a random empty node, as long as empty nodes
        last. It stops when everyone is happy. Edge directions are ignored.
        Stores the groups in a node field, charts the share of nodes in each
        group at each step, prints the mean share of an agent's neighbors in
        its own group and returns the history: h[t] is {node: group} after
        t steps.

        Arguments:
            groups       how many groups to deal out at random, in equal
                         numbers, or a node field or {node: group} of the
                         starting groups (0 = empty)
            empty        the share of nodes left empty when groups is a number
            tolerance    the least share of like neighbors an agent accepts
            steps        the most steps to run
            ignoreEmpty  true counts only occupied neighbors in that share
                         (an agent with none is happy); false counts empty
                         ones too
            seed         random seed
            name         the node field for the groups
            show         false skips the summary line and the chart

        Example: makeLattice([30, 30]); h = schelling(2, tolerance=0.5)"""
        gr = g()
        nodes = gr._nodes_list()
        if not nodes:
            raise GuessError("schelling needs a graph with nodes")
        rng = random.Random(seed)
        if isinstance(groups, int) and not isinstance(groups, bool):
            if groups < 1:
                raise GuessError("schelling: groups should be at least 1, or a field of starting groups")
            free = int(len(nodes) * float(empty))
            agents = len(nodes) - free
            cells = [0] * free + [1 + i * groups // agents for i in range(agents)] if agents else [0] * free
            rng.shuffle(cells)
            st = dict(zip(nodes, cells))
        else:
            st = start_states(gr, groups, "schelling")
        adj, tol = neighbor_lists(gr, nodes), float(tolerance)

        def happy(n):
            if not adj[n]:
                return True
            around = [st[m] for m in adj[n]]
            total = sum(1 for v in around if v != 0) if ignoreEmpty else len(around)
            return total == 0 or sum(1 for v in around if v == st[n]) / total >= tol

        def like():
            shares = [sum(1 for m in adj[n] if st[m] == st[n]) / len(adj[n]) for n in nodes if st[n] != 0 and adj[n]]
            return sum(shares) / len(shares) if shares else 0.0

        hist = History(st, "schelling")
        while hist.steps < int(steps):
            unhappy = [n for n in nodes if st[n] != 0 and not happy(n)]
            if not unhappy:
                hist.stopped = True
                break
            free = [n for n in nodes if st[n] == 0]
            rng.shuffle(unhappy)
            rng.shuffle(free)
            for a, c in zip(unhappy, free):
                st[c], st[a] = st[a], 0
            hist.append(dict(st))
        put_states(gr, name, st)
        if show:
            print(f"schelling: {'everyone happy' if hist.stopped else 'stopped'} after {hist.steps} steps; "
                  f"an agent's neighbors are in its group {like():.1%} of the time")
            chart(hist, "Schelling model")
        return hist

    @cmd
    def degroot(alpha=0.35, noise=0.15, steps=200, start=None, seed=0, name="value", show=True):
        """Noisy linear diffusion (DeGroot averaging): every node holds a
        number, and at each step all at once move alpha of the way to their
        neighbors' average and get a normal shock of sd noise,
        x(t+1) = (1 - alpha) x(t) + alpha W x(t) + noise e, W the
        adjacency divided by degree (a node without neighbors only decays).
        Without noise the numbers settle on a consensus; with it they keep
        moving together along the edges, which makeFromTimeSeries can read
        back. Edge directions and weights are ignored. Stores the last
        values in a node field, charts their mean and sd per step and
        returns the history (h[t] is {node: value} after t steps).

        Arguments:
            alpha  the share of the way to the neighbors' average per step
            noise  the sd of each node's shock per step
            steps  how many steps to run
            start  the starting values: a node field or {node: value}
                   (default: random normal, sd 1)
            seed   random seed
            name   the node field for the values
            show   false skips the summary line and the chart

        Example: runs = [degroot(seed=s, show=false) for s in range(5)]; saveRuns(runs, "runs.csv")"""
        gr = g()
        nodes = gr._nodes_list()
        if not nodes:
            raise GuessError("degroot needs a graph with nodes")
        rng = np.random.default_rng(seed)
        x = rng.normal(size=len(nodes)) if start is None else \
            np.array([float(v) for v in start_states(gr, start, "degroot").values()])
        idx = {n: i for i, n in enumerate(nodes)}
        A = np.zeros((len(nodes), len(nodes)))      # shortcut: dense, fine to a few thousand nodes; sparse beyond
        for n, nbs in neighbor_lists(gr, nodes).items():
            A[idx[n], [idx[m] for m in nbs]] = 1
        W = A / np.maximum(A.sum(1), 1)[:, None]
        a, sd = float(alpha), float(noise)
        hist, xs = History(zip(nodes, x.tolist()), "degroot"), [x]
        for _ in range(int(steps)):
            x = (1 - a) * x + a * (W @ x) + sd * rng.normal(size=len(nodes))
            hist.append(dict(zip(nodes, x.tolist())))
            xs.append(x)
        put_states(gr, name, hist[-1])
        if show:
            print(f"degroot: {hist.steps} steps, alpha {a:g}, noise {sd:g}; at the end mean {x.mean():+.3f}, "
                  f"sd {x.std():.3f}")
            session.ns["plotLine"]({"mean": [(t, float(v.mean())) for t, v in enumerate(xs)],
                                    "sd": [(t, float(v.std())) for t, v in enumerate(xs)]},
                                   title="DeGroot diffusion", xlabel="step", ylabel="value")
        return hist

    @cmd
    def saveRuns(runs, filename, bom=False):
        """Writes simulation runs as a time-series table, one row per step
        of each run: columns run, step and one per node (its name), the
        table makeFromTimeSeries(filename, day="run", beep="step") reads to
        guess the network back from the dynamics. Numbers are written as
        they are, true/false as 1/0, spread's infected nodes as 1 (others
        0) and other states (voter's "A", "B", ...) as their place in
        sorted order, which it prints.

        Arguments:
            runs      a history (from voter, ising, degroot, simulateStates,
                      schelling) or a spread result, or a list of them
            filename  the CSV file to write
            bom       true starts the file with a UTF-8 byte-order mark (Excel needs one to
                      read accented or non-Latin text; default false)

        Example: saveRuns([ising(0.3, seed=s, show=false) for s in range(10)], "spins.csv")"""
        runs = runs if isinstance(runs, (list, tuple)) and not isinstance(runs, History) and \
            not hasattr(runs, "infected") else [runs]
        tables = []
        for r in runs:
            if hasattr(r, "infected"):
                tables.append([{n: int(n in on) for n in g()._nodes_list()} for on in r.infected])
            elif isinstance(r, History):
                tables.append(r)
            else:
                raise GuessError("saveRuns needs histories (from voter, ising, degroot, ...) or spread results")
        nodes = list(tables[0][0])
        if not nodes:
            raise GuessError("saveRuns: the runs have no nodes")
        values = {v for t in tables for st in t for v in st.values()}
        text = sorted({v for v in values if not isinstance(v, (int, float))}, key=str)
        code = {v: i for i, v in enumerate(text)}
        if text:
            print("states written as " + ", ".join(f"{v} = {i}" for v, i in code.items()))
        with open(filename, "w", newline="", encoding="utf-8-sig" if bom else "utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["run", "step"] + [n._name for n in nodes])
            for k, t in enumerate(tables):
                for step, st in enumerate(t):
                    w.writerow([k, step] + [code[v] if v in code else int(v) if isinstance(v, bool) else v
                                            for v in (st.get(n) for n in nodes)])
        print(f"wrote {len(tables)} run{'s' if len(tables) != 1 else ''}, {sum(len(t) for t in tables)} rows, "
              f"{len(nodes)} nodes to {filename}")

    @cmd
    def simulateStates(start, rule, stop=None, steps=100, sync=True, seed=0, name="state", show=True):
        """Runs any discrete-state dynamics on the network, as the course's
        Simulation class: every node holds a state (in the node field
        `name`), and at each step `rule` gives a node's next state from its
        own and its neighbors'. Returns the history (h[t] is {node: state}
        after t steps, h.steps, h.stopped, h.counts(t)) and charts the share
        of nodes in each state at each step.
            def rule(n, around):                     # SIS
                if n.state == "I":
                    return "S" if random.random() < 0.1 else None
                if any(s == "I" and random.random() < 0.1 for s in around):
                    return "I"
            Node.start = "S"; v1.start = "I"
            h = simulateStates(start, rule, steps=50)

        Arguments:
            start  the starting states: a node field or {node: state}; every
                   node needs one
            rule   a function of a node, rule(n), or of a node and the list
                   of its neighbors' states, rule(n, around), that returns
                   the node's next state (None keeps it). It reads states
                   from the field `name` (n.state); edge directions are
                   ignored. It may use random, which seed= seeds
            stop   a function of {node: state} that returns true to stop
                   early, checked before each step, e.g. lambda s:
                   len(set(s.values())) == 1
            steps  the most steps to run
            sync   true computes every node's next state from the last step
                   before changing any; false updates them one at a time in
                   a random order, each seeing the changes made before it
            seed   seeds Python's random (None leaves it alone)
            name   the node field that holds the states
            show   false skips the summary line and the chart

        Example: simulateStates(start, rule, stop=lambda s: len(set(s.values())) == 1)"""
        gr = g()
        st = start_states(gr, start, "simulateStates")
        f = put_states(gr, name, st)
        try:
            req = [p for p in inspect.signature(rule).parameters.values()
                   if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD) and p.default is p.empty]
        except (TypeError, ValueError):
            req = []
        if len(req) >= 2:
            call = lambda n: rule(n, [f.get(m) for m in n.getNeighbors() if m is not n])
        else:
            call = rule
        if seed is not None:
            random.seed(seed)
        hist = History(st, "simulateStates")
        while True:
            if stop is not None and stop(hist[-1]):
                hist.stopped = True
                break
            if hist.steps >= int(steps):
                break
            nodes = gr._nodes_list()
            if sync:
                for n, v in [(n, call(n)) for n in nodes]:
                    if v is not None:
                        f.set(n, v)
            else:
                random.shuffle(nodes)
                for n in nodes:
                    v = call(n)
                    if v is not None:
                        f.set(n, v)
            hist.append({n: f.get(n) for n in gr._nodes_list()})
        if show:
            print(f"simulateStates: {'stopped' if hist.stopped else 'ran'} after {hist.steps} steps; "
                  + ", ".join(f"{k}: {v}" for k, v in sorted(hist.counts().items(), key=lambda kv: str(kv[0]))))
            chart(hist, "simulateStates")
        return hist
