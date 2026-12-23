"""temporalPath kind= (foremost, fastest, shortest) and maxWait= on all three
commands, checked against every time-respecting walk on small random graphs."""
import random

from guess.temporalpaths import chain, events_of, journeys
from tests.test_temporalpaths import _contacts
from tests.test_twomode import _s, val

INF = float("inf")


def brute(ev, s, t0, t1, wait):
    """{node: (earliest arrival, least duration, fewest hops)} over every walk."""
    best = {}

    def go(v, dep, at, hops, i):
        if v != s:
            a, d, h = best.get(v, (INF, INF, INF))
            best[v] = (min(a, at), min(d, at - dep), min(h, hops))
        for k in range(i, len(ev)):
            t, u, w, _e = ev[k]
            if u == v and t > at and (wait is None or t - at <= wait) and (t1 is None or t <= t1):
                go(w, dep, t, hops + 1, k + 1)

    for k, (t, u, w, _e) in enumerate(ev):
        if u == s and t >= t0 and (t1 is None or t <= t1):
            go(w, t, t, 1, k + 1)
    return best


def valid(lab, ev, s, t0, wait):
    """The journey a label describes really is one, with the times and hops it claims."""
    labs = chain(lab)
    at, node = None, s
    for x in labs:
        t, v, e = x[0], x[3], x[4]
        assert any(y == (t, node, v, e) for y in ev)
        assert (t >= t0) if at is None else (t > at and (wait is None or t - at <= wait))
        at, node = t, v
    assert lab[1] == labs[0][0] and lab[2] == len(labs)


def random_events(rng):
    n = rng.randint(3, 6)
    ev = []
    for k in range(rng.randint(4, 13)):
        a, b = rng.sample(range(n), 2)
        t = rng.randint(0, 8)
        ev.append((t, a, b, k))
        if rng.random() < 0.5:
            ev.append((t, b, a, k))
    ev.sort(key=lambda x: x[0])
    return n, ev


def test_every_kind_and_wait_against_brute_force():
    rng = random.Random(1)
    for _ in range(300):
        n, ev = random_events(rng)
        t0, t1 = rng.choice([0, 0, 2]), rng.choice([None, None, 6])
        for wait in (None, 0, 1, 2, 3):
            for s in range(n):
                want = brute(ev, s, t0, t1, wait)
                for kind, j in (("foremost", 0), ("fastest", 1), ("shortest", 2)):
                    got = journeys(ev, s, t0, t1, wait, kind)
                    assert set(got) == set(want)
                    for v, lab in got.items():
                        valid(lab, ev, s, t0, wait)
                        assert (lab[0], lab[0] - lab[1], lab[2])[j] == want[v][j]


def test_hand_example_each_kind():
    s = _s()
    # a reaches d three ways:
    #   a-b at 1, b-p at 2, p-d at 5   arrives first (5), takes 4
    #   a-c at 6, c-q at 6.5, q-d at 7 takes least (1)
    #   a-r at 3, r-d at 10            fewest hops (2)
    _contacts(s, [("a", "b", 1), ("b", "p", 2), ("a", "r", 3), ("p", "d", 5), ("a", "c", 6),
                  ("c", "q", 6.5), ("q", "d", 7), ("r", "d", 10)])
    via = "[e.node2.name for e in temporalPath(a, d, t{})]"
    assert val(s, via.format("")) == ["b", "p", "d"]
    assert val(s, via.format(", kind='foremost'")) == ["b", "p", "d"]
    assert val(s, via.format(", kind='fastest'")) == ["c", "q", "d"]
    assert val(s, via.format(", kind='shortest'")) == ["r", "d"]
    assert val(s, "temporalPath(a, d, t, kind='fastest').annotation") == \
        "fastest journey a -> d: leaves 6.0, arrives 7.0, takes 1, 3 hops"
    assert val(s, "temporalPath(a, d, t).annotation") == \
        "foremost journey a -> d: leaves 1.0, arrives 5.0, takes 4, 3 hops"
    # waiting at p from 2 to 5 is too long with maxWait=2: the foremost is now via c
    assert val(s, via.format(", maxWait=2")) == ["c", "q", "d"]
    assert val(s, "[n.name for n in temporalReach(a, t, maxWait=0.5)]") == ["b", "r", "c", "q", "d"]
    assert val(s, "d.arrival") == 7.0 and val(s, "d.reached_by") == "q" and val(s, "p.arrival") is None
    assert val(s, "len(temporalPath(a, d, t, kind='shortest', maxWait=6))") == 3


def test_wait_needs_the_loop():
    s = _s()
    # b->d at 4 is 3 after reaching b at 1; going round b->c->b brings b's news up to 3
    _contacts(s, [("a", "b", 1), ("b", "c", 2), ("c", "b", 3), ("b", "d", 4)], directed=True)
    assert val(s, "[n.name for n in temporalReach(a, t, maxWait=1)]") == ["b", "c", "d"]
    assert val(s, "len(temporalPath(a, d, t, maxWait=1))") == 4
    assert val(s, "len(temporalPath(a, d, t, maxWait=0.5))") == 0


def test_dates_wait_in_days_or_lengths():
    s = _s()
    s.run("addEdgeField('when', VARCHAR, None)")
    for n in "abc":
        s.run(f"addNode({n!r})")
    s.run("e = addEdge(a, b); e.when = '2026-03-15 09:00'")
    s.run("e = addEdge(b, c); e.when = '2026-03-15 15:00'")
    assert val(s, "len(temporalReach(a, when, maxWait='5h'))") == 1
    assert val(s, "len(temporalReach(a, when, maxWait='6h'))") == 2
    assert val(s, "len(temporalReach(a, when, maxWait=0.25))") == 2      # days: 0.25 is 6h, and waiting exactly 6h is allowed
    assert val(s, "len(temporalReach(a, when, maxWait=0.2))") == 1
    assert "takes 6h, 2 hops" in val(s, "temporalPath(a, c, when, kind='fastest').annotation")


def test_centrality_kinds_match_brute_force():
    rng = random.Random(7)
    for _ in range(15):
        n, ev = random_events(rng)
        s = _s()
        s.run("addEdgeField('t', DOUBLE, None)")
        for k in range(n):
            s.run(f"addNode('n{k}')")
        seen = set()
        for t, a, b, k in ev:
            if k not in seen:
                seen.add(k)
                both = sum(1 for x in ev if x[3] == k) == 2
                s.run(f"e = add{'' if both else 'Directed'}Edge(n{a}, n{b}); e.t = {t}")
        evs, _ = events_of(s.graph, s.graph.edge_schema["t"], None)
        span = evs[-1][0] - evs[0][0]
        for kind, wait in (("fastest", None), ("shortest", 2), ("foremost", 1)):
            s.run(f"temporalCentrality(t, kind={kind!r}, maxWait={wait})")
            for k in range(n):
                b = brute(evs, k, evs[0][0], None, wait)
                score = {"foremost": lambda x: 1 - (x[0] - evs[0][0]) / span if span else 1.0,
                         "fastest": lambda x: 1 - x[1] / span if span else 1.0,
                         "shortest": lambda x: 1 / x[2]}[kind]
                assert val(s, f"n{k}.temporal_reach") == len(b)
                assert abs(val(s, f"n{k}.temporal_closeness") - round(sum(map(score, b.values())) / (n - 1), 4)) < 1e-9


def test_default_path_is_the_old_foremost_tree():
    from guess.temporalpaths import foremost
    rng = random.Random(3)
    for _ in range(200):
        n, ev = random_events(rng)
        for s in range(n):
            arr, pred = foremost(ev, s, 0)
            got = journeys(ev, s, 0)
            assert set(got) == set(pred)
            for v, lab in got.items():
                old, k = [], v
                while k in pred:
                    k, e = pred[k]
                    old.append(e)
                assert [x[4] for x in chain(lab)] == old[::-1] and lab[0] == arr[v]
