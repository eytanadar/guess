"""adoptionCurve, adoptionThresholds, adoptionInfluence: observed diffusion."""
from tests.test_twomode import _s, val

TIMES = {"a": 1, "b": 2, "c": 2, "d": 4, "e": None}
TIES = [("a", "b"), ("a", "c"), ("b", "c"), ("c", "d"), ("d", "e"), ("a", "d")]


def _net(s, times=TIMES, ties=TIES, directed=False):
    s.run("addNodeField('adopted', DOUBLE, None)")
    for n, t in times.items():
        s.run(f"addNode({n!r})")
        if t is not None:
            s.run(f"{n}.adopted = {t!r}")
    for a, b in ties:
        s.run(f"add{'Directed' if directed else ''}Edge({a}, {b})")


def test_thresholds_by_hand():
    s = _s()
    _net(s)
    order = val(s, "[n.name for n in adoptionThresholds(adopted)]")
    assert order == ["a", "b", "c", "d"]
    th = {n: val(s, f"{n}.threshold") for n in "abcde"}
    # b: a of a, c (c at the same time); c: a of a, b, d; d: a and c of a, c, e
    assert th == {"a": 0.0, "b": 0.5, "c": 0.3333, "d": 0.6667, "e": None}
    types = {n: val(s, f"{n}.adopter_type") for n in "abcde"}
    assert types == {"a": "early, low threshold", "b": "early, high threshold", "c": "early, low threshold",
                     "d": "late, high threshold", "e": None}


def test_curve_by_hand():
    s = _s()
    _net(s)
    rows = val(s, "adoptionCurve(adopted)").value
    assert [(r["period"], r["adopters"], r["cumulative"], r["share"], r["atRisk"], r["hazard"]) for r in rows] == \
        [(1.0, 1, 1, 0.2, 5, 0.2), (2.0, 2, 3, 0.6, 4, 0.5), (4.0, 1, 4, 0.8, 2, 0.5)]
    # at the start of period 2: b 1/2, c 1/3, d 1/3, e 0; of period 4: d 2/3, e 0
    assert [r["exposure"] for r in rows] == [0.0, 0.2917, 0.3333]


def test_influence_by_hand():
    s = _s()
    _net(s)
    s.run("adoptionInfluence(adopted, window=3)")
    # d: earlier a (k=3), b (k=2), c (k=2); a and c are contacts -> (1/3 + 1/2) / (1/3 + 1/2 + 1/2)
    assert val(s, "d.susceptibility") == 0.625 and val(s, "d.infectiousness") is None
    # a: later b, c (k=1), d (k=3), all contacts; b: later d (k=2), not a contact
    assert val(s, "a.infectiousness") == 1.0 and val(s, "a.susceptibility") is None
    assert val(s, "b.infectiousness") == 0.0 and val(s, "e.infectiousness") is None
    s.run("adoptionInfluence(adopted, window=1)")
    assert val(s, "d.susceptibility") is None


def test_direction_weight_dates_and_errors():
    s = _s()
    _net(s, {"a": 2, "b": 1, "c": None}, [("a", "b"), ("a", "c")], directed=True)
    s.run("adoptionThresholds(adopted)")
    assert val(s, "a.threshold") == 0.5                     # a names b and c; b adopted first
    s.run("adoptionThresholds(adopted, direction='in')")
    assert val(s, "a.threshold") is None and val(s, "b.threshold") == 0.0
    s.run("addEdgeField('w', DOUBLE, 1.0)")
    s.run("e = addDirectedEdge(a, b); e.w = 2")              # a names b twice over: 3 of 4
    s.run("adoptionThresholds(adopted, weight=w)")
    assert val(s, "a.threshold") == 0.75
    s.run("addNodeField('when', VARCHAR, None); a.when = '2024-03-05'; b.when = '2024-03-01'")
    s.run("adoptionInfluence(when, window=7)")
    assert val(s, "b.infectiousness") == 1.0 and val(s, "a.susceptibility") == 1.0   # a names b, 4 days earlier
    s.run("adoptionInfluence(when, window=3)")
    assert val(s, "b.infectiousness") is None                                       # 4 days is outside the window
    s.run("adoptionInfluence(when, window=7, direction='in')")
    assert val(s, "b.infectiousness") == 0.0                                        # nobody points to a
    assert not s.run("adoptionInfluence(adopted, window=0)")
    assert not s.run("adoptionThresholds(adopted, direction='up')")


def test_regression_matches_netdiffusers_diffreg():
    from tests.test_course_dynamics import _s as karate
    s = karate()
    assert s.run("addNodeField('toa', DOUBLE, None); addNodeField('xx', DOUBLE, 0)\nfor i, n in enumerate(g.nodes):\n"
                 "    n.toa = None if (i + 1) % 5 == 0 else ((i + 1) * 7) % 11 + 1\n    n.xx = (i + 1) % 3")
    s.run("adoptionCurve(toa)")
    s.run('adoptionCurve(toa, exposure="count", periods="fixed", covariates=[xx])')
    said = [m["text"] for m in s.rec.msgs if "predicts" in m.get("text", "")]
    # netdiffuseR on this karate graph and toa: diffreg(d ~ exposure + per) exposure -0.65003 (z -0.62), N 201;
    # diffreg(d ~ exposure(normalized=FALSE, lags=1) + factor(per) + x) exposure 0.12442 (z 1.02), x 0.07625
    assert "odds ratio 0.522 from no contact" in said[0] and "z = -0.62" in said[0] and "201 node-periods" in said[0]
    assert "odds ratio 1.13 per adopted contact, z = 1.02" in said[1] and "xx 0.07625 (z = 0.28)" in said[1]
    assert not s.run('adoptionCurve(toa, exposure="counts")')
