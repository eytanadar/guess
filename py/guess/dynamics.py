"""Discrete-state dynamics on a network (Menczer, Fortunato and Davis,
A First Course in Network Science, chapter 7).

    voter(4)                           random opinions A-D, copied from neighbors until all agree
    voter(4, sync=false, unfriend=true)  ... and ties between disagreeing nodes are cut
    simulateStates(start, rule)        any rule: a node's next state from its own and its neighbors'
"""
import inspect
import random
from collections import Counter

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

    def chart(hist, title):
        n = max(1, len(hist[0]))
        counts = [Counter(s.values()) for s in hist]
        # shortcut: one line per state; for many states (numbers) plot a summary instead
        labels = sorted({k for c in counts for k in c}, key=str)
        session.ns["plotLine"]({str(k): [(t, c[k] / n) for t, c in enumerate(counts)] for k in labels},
                               title=title, xlabel="step", ylabel="share of nodes", yrange=(0, 1))

    @cmd
    def voter(opinions=4, sync=True, steps=100, unfriend=False, seed=0, name="opinion", show=True):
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
        undo).

        Arguments:
            opinions  how many opinions to hand out at random ("A", "B", ...),
                      or a node field or {node: opinion} of starting opinions
            sync      true updates every node at once from the last step's
                      opinions; false updates them one at a time in a random
                      order, each seeing the changes made before it
            steps     the most steps to run
            unfriend  true cuts ties between disagreeing neighbors (needs
                      sync=false)
            seed      random seed
            name      the node field for the opinions
            show      false skips the summary line and the chart

        Example: h = voter(4); h.steps"""
        gr = g()
        nodes = gr._nodes_list()
        if not nodes:
            raise GuessError("voter needs a graph with nodes")
        if unfriend and sync:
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
        hist, cut = History(st, "voter"), 0
        while len(set(st.values())) > 1 and hist.steps < int(steps):
            if sync:
                st = {n: st[rng.choice(list(adj[n]))] if adj[n] else st[n] for n in nodes}
            else:
                order = nodes[:]
                rng.shuffle(order)
                for n in order:
                    if adj[n]:
                        st[n] = st[rng.choice(list(adj[n]))]
                        if unfriend:
                            m = rng.choice(list(adj[n]))
                            if st[m] != st[n]:
                                for e in adj[n].pop(m):
                                    gr.removeEdge(e)
                                    cut += 1
                                del adj[m][n]
            hist.append(dict(st))
        hist.stopped = len(set(st.values())) <= 1
        put_states(gr, name, st)
        if show:
            end = (f"consensus on {next(iter(st.values()))} after {hist.steps} steps" if hist.stopped else
                   f"no consensus after {hist.steps} steps; {len(set(st.values()))} opinions left")
            print(f"voter: {end}" + (f"; {cut} edges cut" if unfriend else ""))
            chart(hist, "Voter model")
        return hist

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
