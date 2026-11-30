"""Small shortcuts that replace common hand-written loops:

    edgeBetween("a", "b")       the edges joining two nodes (names or nodes)
    pathEdges(path)             the edges along a path of nodes
    sim = State(t=0, on=set())  a namespace for state shared by callbacks: sim.t += 1
"""
from .model import GSet, GuessError, Node


class State:
    """State(t=0, timer=None): values that functions (button handlers, timer
    steps) share and change, read and set as attributes: sim.t += 1. Any
    attribute can be added later (sim.best = v1)."""

    def __init__(self, **values):
        self.__dict__.update(values)

    def update(self, **values):
        """sim.update(t=0, trace=[]): set several values at once."""
        self.__dict__.update(values)
        return self

    def __repr__(self):
        inner = ", ".join(f"{k}={v!r}" for k, v in self.__dict__.items())
        return f"State({inner})"


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def node(x, what):
        if isinstance(x, Node):
            return x
        try:
            return session.graph._resolve(x)
        except GuessError:
            raise GuessError(f"{what}: no node called {x!r}") from None

    def joining(a, b):
        return [e for e in a._inc.values() if e.opposite(a) is b]

    @cmd
    def edgeBetween(a, b):
        """edgeBetween("Alice", "Bob") is the set of edges joining two nodes
        (given by name or as nodes), in either direction; usually one edge,
        empty when they aren't linked. edgeBetween(a, b).color = red styles it;
        edgeBetween(a, b)[0] is the edge itself."""
        a, b = node(a, "edgeBetween"), node(b, "edgeBetween")
        return GSet(joining(a, b), annotation=f"{a._name} - {b._name}")

    @cmd
    def pathEdges(path):
        """pathEdges(path) is the set of edges along a path given as a list of
        nodes (or names), e.g. pathEdges(["a", "b", "c"]).width = 4. For each
        step a -> b: the edges that go that way (undirected ones, or directed
        a -> b; parallel edges included), or, if there are none, any edge
        joining the two. A step with no edge is skipped."""
        nodes = [node(x, "pathEdges") for x in path if isinstance(x, (Node, str))]
        out = []
        for a, b in zip(nodes, nodes[1:]):
            es = joining(a, b)
            forward = [e for e in es if not e._directed or e._n1 is a]
            out.extend(forward or es)
        return GSet(out, annotation="path edges")

    session._bind("State", State, kind="command")
