"""Messages: small dots that travel from node to node along edges, animated
by the page with its own clock (play, pause, scrub, speed), so a broadcast,
a rumor or a packet route can be watched as it happens.

sendMessage records a message on the display (like drawings and hulls: undo
and saving keep them); the page draws each one moving along the edges' drawn
paths, curves included. Time is in seconds at speed 1."""
from . import colors
from .model import Edge, GSet, GuessError, Node, elements_of


class Message:
    """A message traveling along a path of edges. .nodes and .edges are its
    route; .start, .duration (per hop), .color and .size can be changed;
    removeMessage(m) takes it away. Hovering it in the console highlights
    its route."""

    def __init__(self, view, mid, nodes, edges, start, duration, color, size):
        object.__setattr__(self, "_view", view)
        object.__setattr__(self, "_id", mid)
        object.__setattr__(self, "_nodes", nodes)
        object.__setattr__(self, "_edges", edges)
        object.__setattr__(self, "_look", {})
        for k, v in (("start", start), ("duration", duration), ("color", color), ("size", size)):
            self._set(k, v)

    def _set(self, name, value):
        if name in ("start", "duration"):
            value = float(value)
            if name == "duration" and value <= 0:
                raise GuessError("a message's duration (time per edge) must be more than 0")
        elif name == "size":
            value = None if value is None else float(value)
        elif name == "color":
            value = None if value is None else colors.normalize(value)
        else:
            raise GuessError(f"messages have no setting '{name}' (start, duration, color, size)")
        self._look[name] = value

    def __getattr__(self, name):
        look = object.__getattribute__(self, "_look")
        if name in look:
            return look[name]
        raise AttributeError(name)

    def __setattr__(self, name, value):
        self._set(name, value)
        self._view.changed()

    @property
    def nodes(self):
        return GSet(self._nodes, f"message {self._id} route")

    @property
    def edges(self):
        return GSet(self._edges, f"message {self._id} edges")

    @property
    def end(self):
        """When it arrives."""
        return self._look["start"] + self._look["duration"] * len(self._edges)

    def __repr__(self):
        names = [n._name for n in self._nodes]
        route = " → ".join(names if len(names) <= 6 else names[:3] + ["…"] + names[-2:])
        return f"<message {self._id}: {route}, t {_num(self.start)}–{_num(self.end)}>"

    def record(self):
        L = self._look
        r = {"i": self._id, "n": [n._id for n in self._nodes], "e": [e._id for e in self._edges],
             "t": L["start"], "d": L["duration"]}
        if L["color"] is not None:
            r["c"], r["a"] = colors.to_rgba_int(L["color"])
        if L["size"] is not None:
            r["s"] = L["size"]
        return r


def _num(x):
    return f"{x:g}"


def route(session, items):
    """The nodes and edges a message travels, from what sendMessage was given:
    an edge (node1 to node2), edges joined end to end, nodes (each to the
    next, along an edge between them or else a shortest path), or a mix
    such as shortestPath(a, b)."""
    els = [x for x in elements_of(items) if isinstance(x, (Node, Edge))]
    if not els:
        raise GuessError("sendMessage needs nodes or edges to travel along")
    given = [x for x in els if isinstance(x, Edge)]
    stops = [x for x in els if isinstance(x, Node)]
    if not stops:                      # edges only: chain them end to end (a loop edge too)
        first = given[0]
        if len(given) == 1:
            return [first._n1, first._n2], [first]
        else:
            shared = {first._n1, first._n2} & {given[1]._n1, given[1]._n2}
            if not shared:
                raise GuessError(f"{given[0]!r} and {given[1]!r} don't meet: give the edges in order")
            here = first.opposite(next(iter(shared)))
            stops = [here]
            for e in given:
                if here not in (e._n1, e._n2):
                    raise GuessError(f"{e!r} doesn't start where the message is ({here._name}): give the edges in order")
                here = e.opposite(here)
                stops.append(here)
            return stops, list(given)
    stops = [n for i, n in enumerate(stops) if i == 0 or n is not stops[i - 1]]
    if len(stops) < 2:
        raise GuessError("a message needs somewhere to go: two nodes, or an edge")
    nodes, edges = [stops[0]], []
    for a, b in zip(stops, stops[1:]):
        e = _edge_between(a, b, given)
        if e is not None:
            nodes.append(b)
            edges.append(e)
            continue
        path = session.ns["shortestPath"](a, b)
        hop_nodes = [x for x in path if isinstance(x, Node)]
        hop_edges = [x for x in path if isinstance(x, Edge)]
        if not hop_edges:
            raise GuessError(f"no path from {a._name} to {b._name} for the message to follow")
        nodes += hop_nodes[1:]
        edges += hop_edges
    # a cycle (findCycles lists its nodes once): a given edge back to the start closes it
    back = next((e for e in given if e not in edges and {e._n1, e._n2} == {nodes[-1], nodes[0]}
                 and not (e._directed and e._n1 is not nodes[-1])), None)
    if back is not None:
        nodes.append(nodes[0])
        edges.append(back)
    return nodes, edges


def _edge_between(a, b, prefer):
    """An edge from a to b: one of `prefer` if given, else any (a directed
    edge only in its own direction)."""
    best = None
    for e in a._inc.values():
        if e.opposite(a) is not b or (e._directed and e._n1 is not a):
            continue
        if e in prefer:
            return e
        best = best or e
    return best


def install(session):
    view = session.view
    view.messages = {}
    reg = session.register_command

    def sendMessage(*path, at=0, duration=1, color=None, size=None):
        """Sends a message (a small dot) from one node to another along the edge
        between them, or along a shortest path if they aren't neighbors. The
        page plays the messages, with a bar to pause, scrub, change speed or
        loop; see also playMessages, pauseMessages, messageTime and
        clearMessages. Returns the message (.start, .duration, .color, .size;
        .end is when it arrives).

        The route is given as plain arguments: two nodes (sendMessage(a, b)), an
        edge (node1 to node2), several nodes or edges in order, or a path
        (sendMessage(shortestPath(v1, v9))).

        Arguments:
            at        when it leaves, in seconds (default 0)
            duration  seconds per edge (default 1)
            color     the dot's color (default: from the theme)
            size      the dot's size (default: from the nodes)

        Example: a broadcast, one hop a second:
            for n in v1.getNeighbors(): sendMessage(v1, n)"""
        nodes, edges = route(session, path)
        m = Message(view, view.next_id(), nodes, edges, at, duration, color, size)
        view.messages[m._id] = m
        view.changed()
        return m

    def removeMessage(*messages):
        """removeMessage(m) removes a message sent by sendMessage; it also
        takes several, or a list: removeMessage(getMessages()),
        removeMessage([m for m in getMessages() if m.start > 2])."""
        def each(x):
            if isinstance(x, Message):
                yield x
            elif isinstance(x, (list, tuple, set, frozenset)):
                for y in x:
                    yield from each(y)
            else:
                raise GuessError(f"removeMessage takes messages (from sendMessage or getMessages), not {x!r}")
        for m in [m for x in messages for m in each(x)]:
            view.messages.pop(m._id, None)
        view.changed()

    def clearMessages():
        """clearMessages() removes every message."""
        view.messages.clear()
        view.changed()

    def getMessages():
        """getMessages(): every message, in the order sent."""
        return list(view.messages.values())

    def _control(**kw):
        session.emit({"type": "messages", **kw})

    def playMessages(speed=None, loop=None, at=None):
        """Plays the messages, from where the clock is (from the start once
        they've all arrived).

        Arguments:
            speed  playback speed (2 is twice as fast; default: unchanged)
            loop   true starts over at the end, false stops there (default:
                   unchanged)
            at     a time in seconds to jump to first"""
        _control(do="play", **({"speed": float(speed)} if speed is not None else {}),
                 **({"loop": bool(loop)} if loop is not None else {}), **({"t": float(at)} if at is not None else {}))

    def pauseMessages():
        """pauseMessages() stops the messages where they are."""
        _control(do="pause")

    def messageTime(t):
        """Shows the messages as they are at a moment in time (paused).

        Arguments:
            t  the time, in seconds"""
        _control(do="seek", t=float(t))

    for f in (sendMessage, removeMessage, clearMessages, getMessages, playMessages, pauseMessages, messageTime):
        reg(f.__name__, f)
