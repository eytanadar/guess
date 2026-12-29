"""field.bin(...) and field >> channel(bins=...): numbers into ordered classes."""
import itertools
import random

from guess import binning
from tests.test_channels import fails, ok, session
from tests.test_persist import roundtrip


def ssd(groups):
    return sum(sum((v - sum(g) / len(g)) ** 2 for v in g) for g in groups if g)


def split(vals, cuts):
    out = [[] for _ in range(len(cuts) + 1)]
    for v in vals:
        out[sum(v >= c for c in cuts)].append(v)
    return out


def test_jenks_finds_the_best_split():
    rnd = random.Random(3)
    for _ in range(20):
        vals = sorted(rnd.choice([rnd.random() * 10, rnd.random() * 100]) for _ in range(12))
        cuts = binning.breaks(vals, 3, "jenks")
        best = min(ssd(split(vals, [vals[i], vals[j]])) for i, j in itertools.combinations(range(1, 12), 2))
        assert abs(ssd(split(vals, cuts)) - best) < 1e-9


def test_methods_cut_where_they_should():
    vals = list(range(1, 101))
    assert binning.breaks(vals, 4, "equal") == [25.75, 50.5, 75.25]
    assert binning.breaks(vals, 4, "quantile") == [25.75, 50.5, 75.25]
    assert [round(c, 3) for c in binning.breaks([1, 10, 100, 1000], 3, "log")] == [10, 100]
    assert binning.breaks(vals, 5, "pretty") == [20, 40, 60, 80]                       # 100 stays in the top bin
    assert binning.breaks([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], [3, 7, 50]) == [3, 7]       # cuts past the data dropped
    heavy = [1] * 80 + [10] * 15 + [100] * 4 + [1000]
    assert binning.breaks(heavy, 5, "headtail") == [16.3, 280.0]                       # mean 16.3, then the head's mean 280
    assert binning.breaks([5, 5, 5], 4) == []
    assert binning.range_labels([3, 10], 0, 57, True) == ["0–2", "3–9", "10–57"]
    assert binning.range_labels([0.5], 0.0, 2.25, False) == ["0–0.5", "0.5–2.25"]


def test_bins_are_ordered_classes_everywhere():
    s = session()
    ok(s, 'degree.bin([3, 10])')
    f = s.graph.node_schema["degree_bin"]
    assert f.order == ["0–2", "3–9", "10–19"] and f.categorical
    assert {n.degree_bin for n in s.graph._nodes_list() if n.degree == 3} == {"3–9"}
    ok(s, "degree_bin >> size(5, 25)")                              # sizes grow with the bins
    assert [min(n.size for n in s.graph._nodes_list() if n.degree_bin == b) for b in f.order] == [5, 15, 25]
    ok(s, "degree.bin(4, 'jenks') >> color(legend=true)")           # a ramp in bin order, and a legend in that order
    order = s.graph.node_schema["degree_bin"].order
    lum = [sum(int(x) for x in str(next(n.color for n in s.graph._nodes_list() if n.degree_bin == b)).split(",")[:3]) for b in order]
    assert lum == sorted(lum)
    legend = list(s.view.legends.values())[-1]
    assert [e["t"] for e in legend._entries] == order
    t = roundtrip(s)                                                # survives saving and reopening
    assert t.graph.node_schema["degree_bin"].order == order
    ok(s, 'freq >> width(bins=3, binning="equal")')                 # edges, through the channel shortcut
    assert len({e.width for e in s.graph._edges.values()}) == 3
    ok(s, "addNodeField('part', 'DOUBLE', 0.0)\nv1.part = None\nv2.part = 4.5\npart.bin(2)")
    assert s.ns["v1"].part_bin is None
    fails(s, "dept.bin(3)", "isn't numeric")
    fails(s, "degree.bin(3, 'odd')", "method=")
    fails(s, "degree.bin(3, 'log')", "above 0")
    fails(s, "degree >> color(binning='jenks')", "goes with bins=")


def test_right_closed_bins_with_labels():
    from tests.test_small_batch import _s, ev
    s = _s()
    vals = [1, 2, 2, 3, 4, 4, 5, 6, 6, 7, 9, 9]
    assert s.run("g.clear()\naddNodeField('v', DOUBLE, 0)\n" +
                 "\n".join(f"addNode('n{i}').v = {v}" for i, v in enumerate(vals))), s.rec.of("error")
    # R: table(cut(x, quantile(x, 0:3/3), include.lowest=TRUE, labels=c("low","mid","high"))) -> 4 5 3
    assert s.run('v.bin(3, right=true, labels=["low", "mid", "high"])'), s.rec.of("error")
    assert ev(s, "[len(v_bin == b) for b in ('low', 'mid', 'high')]") == [4, 5, 3]
    assert s.run('v.bin(3, name="left")')                          # the default: a 6 on the cut goes up
    assert ev(s, "sorted(set(n.left for n in g.nodes if n.v == 6))") == ["6–9"]
    assert not s.run('v.bin(3, labels=["a", "b"])')
