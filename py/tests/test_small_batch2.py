"""Statnet workshop gaps, second small batch (2026-12-25): Prod and Sum with weight
matrices, B(terms, form), valued simulation at chosen coefficients with monitor=,
two-mode ERGM generating processes, spell-table and wave loaders, box and density
charts. R numbers: ergm 4.12, ergm.count 4.1.3, ergmgp, networkDynamic 0.12 on the
repo's sampson.gdf and southern-women.gdf (exported to R as edge lists)."""
import math
from pathlib import Path

import numpy as np
import pytest

from tests.test_small_batch import _s, ev

DATA = Path(__file__).resolve().parents[2] / "cookbooks" / "data"   # absolute: other tests change the directory


def _load(name):
    s = _s()
    assert s.run(f"makeFromGDF({str(DATA / name)!r})"), s.rec.of("error")
    return s


@pytest.fixture(scope="module")
def samp():
    return _load("sampson.gdf")


def test_sum_and_prod_match_r(samp):
    st = ev(samp, """ergmStats('Sum([edges + mutual, triangle + asymmetric], "ab") '
                   '+ Sum(edges + mutual + triangle, "m", weights=[[1, 0, 3], [2, 1, 1]]) '
                   '+ Sum(edges + mutual + triangle, "mm", weights="mean") '
                   '+ Sum([edges + mutual, triangle + asymmetric], "w", weights=[2, [1, 3]]) '
                   '+ Prod([edges + mutual, triangle + asymmetric], "pp") '
                   '+ Prod(edges + mutual + triangle, "pm", powers=[[1, 0, 2], [0.5, 1, 0]]) '
                   '+ Prod(edges + mutual + triangle, "g", powers="geomean") '
                   '+ Prod([edges + mutual], "sq", powers=[2]) + Sum([edges, triangle], ["x"])')""")
    assert st == pytest.approx({"Sum~ab1": 281, "Sum~ab2": 60, "Sum~m1": 667, "Sum~m2": 397, "Sum~mm": 103,
                                "Sum~w1": 369, "Sum~w2": 152, "Prod~pp1": 16984, "Prod~pp2": 896,
                                "Prod~pm1": 3277912.0611, "Prod~pm2": 262.6633, "Prod~g": 78.05475,
                                "Prod~sq1": 7744, "Prod~sq2": 784, "Sum~x": 281}, rel=1e-6)
    assert ev(samp, "ergmStats(Sum(edges + mutual, 'EdgesAndMutual'))") == {"Sum~EdgesAndMutual": 116}   # as before
    assert not samp.run("ergmStats(Sum([edges + mutual, triangle], 'x'))")          # 2 statistics against 1
    assert "different numbers" in samp.rec.of("error")[-1]["summary"]


def test_prod_fit_matches_r(samp):
    # R: ergm(samplike ~ edges + Prod("geomean" ~ mutual + edges)): -2.498 (0.360), 2.620 (0.533)
    f = ev(samp, 'ergm(\'edges + Prod(mutual + edges, "g", powers="geomean")\', seed=1)')
    for nm, (est, se) in {"edges": (-2.498172, 0.3596), "Prod~g": (2.620223, 0.5333)}.items():
        assert abs(f.coef[nm] - est) < 2 * se, (nm, f.coef[nm])


def test_b_forms_match_r(samp):
    st = ev(samp, """ergmStats("B(edges + mutual + triangle, atleast(2)) + B(edges, ininterval(1, 3)) "
                    "+ B(edges + mutual, 'nonzero') + B(nodematch(group), 'sum') + atleast(2)", response="nominations")""")
    assert st == {"B(atleast(2))~edges": 50, "B(atleast(2))~mutual": 13, "B(atleast(2))~triangle": 33,
                  "B(ininterval(1, 3))~edges": 20, "B(nonzero)~edges": 88, "B(nonzero)~mutual": 28,
                  "B(sum)~nodematch.group": 128, "atleast.2": 50}
    assert ev(samp, 'ergmStats("B(~edges, form=~atleast(2))", response="nominations")') == {"B(atleast(2))~edges": 50}
    assert not samp.run('ergmStats("B(edges, atmost(2))", response="nominations")')      # atmost counts 0 values
    # dyad-independent thresholds with a uniform reference: the exact fit gives the value shares
    # (R's MCMC: -1.758 (0.181), -0.657 (0.271), 0.431 (0.265))
    f = ev(samp, 'ergm("B(edges, atleast(1)) + B(edges, atleast(2)) + B(edges, atleast(3))", '
                 'response="nominations", reference="DiscUnif(0, 3)")')
    n = [306 - 88, 88 - 50, 50 - 30, 30]                    # dyads valued 0, 1, 2, 3
    assert list(f.coef.values()) == pytest.approx([math.log(n[k + 1] / n[k]) for k in range(3)], abs=1e-6)
    assert f.coef["B(atleast(2))~edges"] == pytest.approx(-0.6565434, abs=2 * 0.27)
    assert ev(samp, 'ergm("sum + B(edges)", response="nominations")').coef["sum"] > 0     # was an AttributeError


def _table(s, code):
    rows = ev(s, code).value
    keys = [k for k in rows[0] if k != "draw"]
    return keys, np.array([[r[k] for k in keys] for r in rows], float)


def test_valued_simulation_at_chosen_coefficients_matches_r(samp):
    # R: simulate(samplk ~ sum + nonzero + mutual(form="min"), coef=c(0.3, -1, 0.2), response="nominations",
    # reference=~Poisson, monitor=~transitiveweights, nsim=2000, output="stats"): means and sds
    keys, X = _table(samp, 'simulateERGM("sum + nonzero + mutual(form=\'min\')", coef=[0.3, -1, 0.2], '
                           'response="nominations", count=1000, monitor="transitiveweights", seed=1)')
    assert keys == ["sum", "nonzero", "mutual.min", "transitiveweights.min.max.min"]
    mean, sd = np.array([312.8845, 168.2925, 68.5925, 247.861]), np.array([21.22, 8.92, 9.17, 21.89])
    # draws are correlated (lag-1 about 0.7): about one in seven counts
    assert np.all(np.abs(X.mean(0) - mean) < 4 * sd / math.sqrt(1000 / 7)), X.mean(0)
    keys, X = _table(samp, 'simulateERGM("sum + B(edges + mutual, atleast(2))", coef=[-0.5, 0.5, 0.3], '
                           'response="nominations", reference="Binomial(3)", count=1000, seed=1)')
    mean, sd = np.array([416.792, 144.112, 36.714]), np.array([16.24, 9.24, 5.32])
    assert np.all(np.abs(X.mean(0) - mean) < 4 * sd / math.sqrt(1000 / 7)), X.mean(0)
    assert X.max() <= 3 * 306
    assert not samp.run('simulateERGM("sum", coef=[0.1], reference="Poisson")')     # reference= needs response=
    assert "response=" in samp.rec.of("error")[-1]["summary"]


def test_monitor_on_binary_simulation(samp):
    keys, X = _table(samp, "simulateERGM(edges + mutual, coef=[-2, 1], count=20, monitor=triangle + asymmetric)")
    assert keys == ["edges", "mutual", "triangle", "asymmetric"]
    assert np.all(X[:, 0] == 2 * X[:, 1] + X[:, 3])          # edges = 2 mutual + asymmetric, draw by draw


def test_bipartite_processes_keep_ties_between_sides():
    s = _load("southern-women.gdf")
    # ergmgp's EGPHazard over the between-mode dyads (it also lists within-mode pairs, which can't form here)
    for code, total, picks in [
            ('egpHazard("edges + b1star(2) + gwb2degree(0.5, fixed=true)", coef=[-1, 0.1, 0.3], bipartite="kind")',
             115.54216198436075, {("Evelyn", "E1"): -0.574384703172415, ("Myra", "E6"): -1.03737667575124}),
            ('egpHazard("edges + kstar(2)", coef=[-2, 0.05], process="CTERGM", bipartite=kind)',
             402.81802833222764, {("Laura", "E1"): 1.6, ("Myra", "E6"): -1.4})]:
        rows = ev(s, code).value
        assert len(rows) == 252 and sum(r["formation"] for r in rows) == 163
        assert sum(math.exp(r["logHazard"]) for r in rows) == pytest.approx(total, rel=1e-6)
        got = {frozenset((r["from"].name, r["to"].name)): r["logHazard"] for r in rows}
        for (a, b), lh in picks.items():
            assert got[frozenset((a, b))] == pytest.approx(lh, abs=1e-6)
    rows = ev(s, 'simulateEGP("edges + b1star(2)", coef=[-1, 0.1], time=30, checkpoints=3, bipartite="kind", '
                 'ranges=true, seed=2)').value
    assert rows[-1]["events"] > 1000
    g = s.graph
    assert not [e for e in g._edges_list() if g.ranges.get(e) and e._n1.kind == e._n2.kind]
    for k in (1, 2, 3):
        assert s.run(f'loadState("sim{k}")')
        assert all(e._n1.kind != e._n2.kind for e in g._edges_list())


def test_waves_and_spell_tables_match_networkdynamic(samp, tmp_path):
    s = _load("sampson.gdf")
    assert s.run('saveState("all")\nfor k in (1, 2, 3):\n    loadState("all")\n    remove(eval(f"like{k}") == false)\n'
                 '    saveState(f"w{k}")\nmakeFromWaves(["w1", "w2", "w3"])'), s.rec.of("error")
    out = tmp_path / "spells.csv"
    rows = ev(s, f"spellTable(filename={str(out)!r})").value
    # R: as.data.frame(networkDynamic(network.list=list(w1, w2, w3))): 93 spells
    assert len(rows) == 93
    assert sorted({d: sum(r["duration"] == d for r in rows) for d in (1, 2, 3)}.items()) == [(1, 48), (2, 15), (3, 30)]
    assert [sum(r["onset"] == t for r in rows) for t in (0, 1, 2)] == [55, 22, 16]
    head = out.read_text().splitlines()[0]
    assert head == "onset,terminus,tail,head,onset.censored,terminus.censored,duration,edge.id"

    def key(rs):
        return sorted((r["onset"], r["terminus"], r["from"].name, r["to"].name, r["duration"],
                       r["onset_censored"], r["terminus_censored"]) for r in rs)
    assert s.run(f"makeFromSpells({str(out)!r}, directed=true)"), s.rec.of("error")
    assert key(ev(s, "spellTable()").value) == key(rows)
    assert len(s.graph._edges_list()) == 88 and len(s.graph._nodes_list()) == 18
    # node spells and an extra column (a time-varying value)
    (tmp_path / "e.tsv").write_text("onset\tterminus\ttail\thead\tweight\n0\t2\ta\tb\t1\n2\t5\ta\tb\t3\n1\tInf\tb\tc\t2\n")
    (tmp_path / "v.csv").write_text("onset,terminus,vertex.id,status\n0,5,a,in\n1,3,c,new\n4,6,c,old\n")
    s.rec.clear()
    assert s.run(f"makeFromSpells({str(tmp_path / 'e.tsv')!r}, {str(tmp_path / 'v.csv')!r})"), s.rec.of("error")
    assert "3 edge spells (2 once overlapping and touching spells merge)" in str(s.rec.msgs)
    g = s.graph
    ab = [e for e in g._edges_list() if {e._n1.name, e._n2.name} == {"a", "b"}]
    assert len(ab) == 1 and g.ranges[ab[0]] == [(0, 5)]
    assert s.ns["getTimed"](ab[0], "weight", 3) == 3 and s.ns["getTimed"](ab[0], "weight", 1) == 1
    assert g.ranges[g._nodes["c"]] == [(1, 3), (4, 6)] and g._nodes["b"] not in g.ranges
    assert ev(s, "getTimed(c, 'status', 5)") == "old"
    # files as waves
    for k, edges in enumerate(["a,b\nb,c", "b,c\nc,d", "a,b"]):
        (tmp_path / f"w{k}.csv").write_text("Source,Target\n" + edges + "\n")
    assert s.run("makeFromWaves([" + ", ".join(repr(str(tmp_path / f"w{k}.csv")) for k in range(3)) + "], start=1)")
    sp = {tuple(sorted((r["from"].name, r["to"].name))): (r["onset"], r["terminus"]) for r in ev(s, "spellTable()").value
          if r["onset"] != 3}
    assert sp == {("a", "b"): (1, 2), ("b", "c"): (1, 3), ("c", "d"): (2, 3)}
    assert g.ranges[g._nodes["d"]] == [(2, 3)]           # d is only in the second wave


def test_box_and_density_charts(samp):
    s = samp
    assert s.run('t = simulateEGP("edges + mutual", coef=[-2, 0.5], events=60, checkpoints=3, runs=4, save=false)\n'
                 'plotBox(t, ["edges", "mutual"], by="events", observed=ergmStats("edges + mutual"))'), s.rec.of("error")
    spec = s.rec.of("vega")[-1]["spec"]
    assert spec["facet"]["field"] == "panel" and spec["spec"]["layer"][0]["mark"]["type"] == "boxplot"
    vals = spec["data"]["values"]
    assert len([v for v in vals if "value" in v]) == 2 * 4 * 4        # 2 panels x 4 checkpoints x 4 runs
    assert {v["observed"] for v in vals if "observed" in v} == {88, 28}
    assert s.run('plotBox({"a": [1, 2, 3], "b": [2, 5, 9]}, observed=3)')
    assert "facet" not in s.rec.of("vega")[-1]["spec"]
    # R: density(c(1, 2, 2, 3, 5, 8, 13)) at 2, 5, 10: 0.1149282, 0.0778034, 0.0283209 (bw.nrd0 2.048)
    assert s.run("plotDensity([1, 2, 2, 3, 5, 8, 13], observed=4)")
    lay = s.rec.of("vega")[-1]["spec"]["layer"]
    pts = lay[0]["data"]["values"]
    xs, ys = [p["x"] for p in pts], [p["density"] for p in pts]
    assert np.interp([2, 5, 10], xs, ys) == pytest.approx([0.1149282, 0.0778034, 0.0283209], rel=2e-3)
    assert lay[1]["data"]["values"] == [{"series": "observed", "observed": 4.0}]
    assert not s.run('plotBox([1, 2], column="x")')
