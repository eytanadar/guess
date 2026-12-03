"""BigCLAM, CESNA and CoDA: overlapping communities with membership strengths."""
from guess import bigclam
from tests.test_gython import Recorder, ev, s  # noqa: F401  (fixture)
from tests.test_small_batch import _s


def build(sess, nodes, edges, directed=False):
    code = ["newGraph('planted')"] + [f"addNode('{x}')" for x in nodes]
    add = "addDirectedEdge" if directed else "addEdge"
    code += [f"{add}({a}, {b})" for a, b in edges]
    assert sess.run("\n".join(code)), sess.rec.of("error")
    bigclam.install(sess)


def cliques(*groups):
    return [(g[i], g[j]) for g in groups for i in range(len(g)) for j in range(i + 1, len(g))]


A = [f"n{i}" for i in range(0, 8)]
B = [f"n{i}" for i in range(6, 14)]
C = [f"n{i}" for i in range(12, 20)]


def three_cliques(sess):
    """Cliques n0-n7, n6-n13, n12-n19: n6, n7 in A and B, n12, n13 in B and C."""
    build(sess, [f"n{i}" for i in range(20)], sorted(set(cliques(A, B, C))))


def field(sess, name):
    return {n._name: n._vals.get(name) for n in sess.graph._nodes_list()}


def test_bigclam_recovers_three_overlapping_cliques(s):
    three_cliques(s)
    out = ev(s, "bigclamClusters(count=3)")
    assert sorted(sorted(x._name for x in c) for c in out) == sorted(sorted(g) for g in (A, B, C))
    cl, cnt = field(s, "bigclam_classes"), field(s, "bigclam_count")
    for x in ("n6", "n7", "n12", "n13"):
        assert cnt[x] == 2 and len(cl[x].split(";")) == 2
    assert all(cnt[f"n{i}"] == 1 for i in (0, 9, 19))
    # raw strengths: members strong, outsiders zero
    comm = int(cl["n0"])
    st = field(s, f"bigclam{comm}")
    assert st["n0"] > 0.5 and st["n19"] == 0
    # drawn as pies by the existing showOverlaps
    s.rec.clear()
    assert s.run("showOverlaps(bigclam_classes)"), s.rec.of("error")
    assert len(s.view.pie["labels"]) == 3
    assert set(s.view.pie["members"]) == {"n6", "n7", "n12", "n13"}
    assert s.run("showOverlaps(bigclamClusters(count=3))"), s.rec.of("error")
    assert len(ev(s, "bigclamClusters(count=3, minStrength=1000)")) == 0


def test_bigclam_count_by_cross_validation_and_seed(s):
    groups = [[f"g{k}_{i}" for i in range(10)] for k in range(6)]
    for k in range(6):                      # neighbouring groups share two members
        groups[k][:2] = groups[k - 1][-2:] if k else groups[k][:2]
    nodes = sorted({x for g in groups for x in g})
    build(s, nodes, sorted(set(cliques(*groups))))
    out = ev(s, "bigclamClusters()")
    assert 5 <= len(out) <= 7
    first = field(s, "bigclam_classes")
    ev(s, "bigclamClusters()")
    assert field(s, "bigclam_classes") == first           # seeded: repeatable


def test_cesna_names_the_planted_attribute(s):
    three_cliques(s)
    code = [f"addNodeField('team', VARCHAR, 'none')", "addNodeField('tall', BOOLEAN, false)"]
    code += [f"{x}.team = 'red'" for x in A] + [f"{x}.team = 'blue'" for x in C]
    code += [f"{x}.tall = true" for x in ("n1", "n9", "n15", "n18")]     # unrelated noise
    assert s.run("\n".join(code)), s.rec.of("error")
    out = ev(s, "cesnaClusters([team, tall], count=3)")
    assert len(out) == 3
    by_member = {frozenset(x._name for x in c): c.annotation for c in out}
    assert "team=red" in by_member[frozenset(A)].split(": ")[1].split(", ")[0]
    assert "team=blue" in by_member[frozenset(C)].split(": ")[1].split(", ")[0]
    assert field(s, "cesna_count")["n7"] == 2


def test_coda_finds_senders_and_receivers(s):
    snd, rcv, grp = ([f"{p}{i}" for i in range(6)] for p in "src")
    arcs = [(a, b) for a in snd for b in rcv] + [(a, b) for a in grp for b in grp if a != b]
    build(s, snd + rcv + grp, arcs + [("s0", "c0")], directed=True)
    out = ev(s, "codaClusters(count=2)")
    labels = sorted(c.annotation for c in out)
    assert any("2-mode: 6 senders, 6 receivers" in x for x in labels), labels
    assert any("cohesive" in x for x in labels), labels
    two = next(c for c in out if "2-mode" in c.annotation)
    k = field(s, "coda_classes")["s0"].split(";")[0]
    assert sorted(x._name for x in two) == sorted(snd + rcv)
    out_s, in_s = field(s, f"coda_out{k}"), field(s, f"coda_in{k}")
    assert all(out_s[x] > 0.5 and in_s[x] < 0.1 for x in snd)
    assert all(in_s[x] > 0.5 and out_s[x] < 0.1 for x in rcv)


def test_sample_graph_runs_and_is_deterministic():
    sess = _s()
    bigclam.install(sess)
    from tests.test_small_batch import ev as ev2
    a = ev2(sess, "bigclamClusters(count=12)")
    first = field(sess, "bigclam_classes")
    b = ev2(sess, "bigclamClusters(count=12)")
    assert [len(c) for c in a] == [len(c) for c in b] and field(sess, "bigclam_classes") == first
    c = ev2(sess, "cesnaClusters(dept, count=12)")
    assert len(c) > 3 and any("dept=" in x.annotation for x in c)
    assert len(ev2(sess, "codaClusters(count=12)")) > 3
    assert sess.run("showOverlaps(cesna_classes)"), sess.rec.of("error")
