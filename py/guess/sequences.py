"""Event-log tools for networks whose edges are events in sequences: a pass
log, say, where the edge field possession groups passes into chains and seq
orders them.

    flowCentrality(chain)        share of chains each node takes part in (Duch, Waitzman & Amaral 2010)
    passMotifs(chain, order)     patterns of consecutive edges in each chain (Gyarmati, Kwak & Rodriguez 2014)
"""
from .model import DOUBLE, EDGE, GuessError, as_field


def _chains(g, chain):
    f = as_field(g, chain, "the chain field", (EDGE,))
    out = {}
    for e in g._edges_list():
        v = f.get(e)
        if v is not None:
            out.setdefault(v, []).append(e)
    return out


def _patterns(k):
    """Every first-appearance labeling of k + 1 nodes with no node passing to
    itself: k = 3 gives ABAB, ABAC, ABCA, ABCB, ABCD."""
    out = [[0]]
    for _ in range(k):
        out = [p + [x] for p in out for x in range(max(p) + 2) if x != p[-1]]
    return ["".join(chr(65 + x) for x in p) for p in out]


def install(session):
    g = session.graph

    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    @cmd
    def flowCentrality(chain, outcome=None, success=True, name="flow"):
        """Stores each node's share of the chains (edges grouped by an edge field,
        e.g. possession) it takes part in as passer or receiver (Duch, Waitzman &
        Amaral 2010), and returns the field.
            flowCentrality(possession)
            flowCentrality(possession, outcome=shot)              # chains ending in a shot
            flowCentrality(possession, outcome=result, success=["goal", "saved"])

        Arguments:
            chain    edge field whose values group edges into chains
            outcome  edge field: count only the chains in which some edge's
                     outcome matches success (default: all chains)
            success  the outcome that counts: true means any true-ish value, a
                     list any of its values, anything else that value
            name     node field to store the result in"""
        chains = list(_chains(g, chain).values())
        if outcome is not None:
            of = as_field(g, outcome, "outcome", (EDGE,))
            if success is True:
                hit = bool
            elif isinstance(success, (list, tuple, set, frozenset)):
                hit = lambda v: v in success
            else:
                hit = lambda v: v == success
            chains = [c for c in chains if any(hit(of.get(e)) for e in c)]
        share = dict.fromkeys(g._nodes_list(), 0.0)
        for c in chains:
            for v in {x for e in c for x in (e._n1, e._n2)}:
                share[v] += 1 / len(chains)
        f = g.addNodeField(str(getattr(name, "name", name)), DOUBLE, 0.0)
        for v, x in share.items():
            f.set(v, x)
        print(f"{len(chains)} chains")
        return f

    @cmd
    def passMotifs(chain, order, length=3, show=True):
        """Counts the patterns of consecutive edges inside each chain: the edges of a
        chain are put in order, and every run is labeled by who appears first: A
        passes to B, then for three passes B -> A -> B is ABAB, B -> A -> C ABAC,
        B -> C -> A ABCA, B -> C -> B ABCB and B -> C -> D ABCD (Gyarmati, Kwak &
        Rodriguez 2014). An edge whose source is not the previous edge's target
        breaks the run (the ball was lost or the log has a gap), so no pattern
        spans it. Returns {pattern: count}.

        Arguments:
            chain   edge field whose values group edges into chains, e.g.
                    possession
            order   edge field that puts a chain's edges in order, e.g. seq
            length  how many consecutive edges make a pattern
            show    true prints the counts and shares

        Example: passMotifs(possession, seq)"""
        k = int(length)
        if k < 1:
            raise GuessError("length should be at least 1")
        of = as_field(g, order, "the order field", (EDGE,))
        counts = dict.fromkeys(_patterns(k), 0)
        found = {p: [] for p in counts}
        for c in _chains(g, chain).values():
            c = sorted(c, key=lambda e: (of.get(e) is None, of.get(e)))   # unordered edges last
            run = c[:1]
            for e in c[1:] + [None]:
                if e is not None and e._n1 is run[-1]._n2:
                    run.append(e)
                    continue
                for i in range(len(run) - k + 1):
                    w = run[i:i + k]
                    label, path = {}, [w[0]._n1] + [x._n2 for x in w]
                    for v in path:
                        label.setdefault(v, chr(65 + len(label)))
                    p = "".join(label[v] for v in path)
                    counts[p] = counts.get(p, 0) + 1          # self-passes give patterns outside the list
                    found.setdefault(p, []).extend(w)
                run = [e]
        total = sum(counts.values())
        if show:
            session.say_table(["pattern", "count", "share"],
                              [[p, (str(n), found[p]), f"{n / total:.3f}" if total else "0"]
                               for p, n in counts.items()],
                              ann=f"{total} runs of {k} edges")
        return counts
