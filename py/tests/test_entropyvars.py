"""Entropy analysis of network data (guess.entropyvars) against R's netropy 0.2 on a small
made-up network:
  a <- c(0,1,1,0,1,0,0,1,1,0,1,1); b <- c(0,1,2,2,1,0,1,2,0,0,1,2); c3 <- c(1,1,0,0,1,0,1,1,0,0,1,0)
  X[EX] <- 1 (directed); Y[EY] <- 1 (symmetric)
  nv <- data.frame(a=a, b=b, c=c3); entropy_bivar(nv); joint_entropy(nv)$matrix; entropy_trivar(nv)
  div_gof(nv, var1="a", var2="b", var_cond="c"); div_gof(nv, var_uniform="b")
  dv <- data.frame(a=get_dyad_var(a,"att")$var, b=get_dyad_var(b,"att")$var, x=get_dyad_var(X,"tie")$var,
                   y=get_dyad_var(Y,"tie")$var); diag(entropy_bivar(dv)); div_gof(dv, var1="x", var2="y", var_cond="a")
  tv <- data.frame(a=get_triad_var(a,"att")$var, x=get_triad_var(X,"tie")$var, y=get_triad_var(Y,"tie")$var)"""
import pytest

from tests.test_small_batch import _s, ev

A = [0, 1, 1, 0, 1, 0, 0, 1, 1, 0, 1, 1]
B = [0, 1, 2, 2, 1, 0, 1, 2, 0, 0, 1, 2]
C = [1, 1, 0, 0, 1, 0, 1, 1, 0, 0, 1, 0]
EX = [(1, 2), (2, 1), (2, 3), (3, 4), (4, 1), (5, 6), (6, 5), (7, 8), (8, 9), (9, 7), (10, 11), (11, 12), (12, 10),
      (1, 5), (3, 9), (6, 12)]
EY = [(1, 3), (2, 4), (5, 7), (6, 8), (9, 11), (10, 12), (1, 2)]


@pytest.fixture(scope="module")
def s():
    s = _s()
    assert s.run("newGraph('e')\nNode.a = 0\nNode.b = 0\nNode.c = 0\nEdge.relation = ''"), s.rec.of("error")
    g = s.graph
    nodes = []
    for k in range(12):
        v = g.addNode(f"n{k + 1}")
        v.a, v.b, v.c = A[k], B[k], C[k]
        nodes.append(v)
    for i, j in EX:
        g.addEdge(nodes[i - 1], nodes[j - 1], True, relation="x")
    for i, j in EY:
        g.addEdge(nodes[i - 1], nodes[j - 1], False, relation="y")
    return s


def diag(rows):
    return [r[r["variable"]] for r in rows]


def test_node_entropies(s):
    rows = ev(s, "entropies([a, b, c])").value
    assert diag(rows) == pytest.approx([0.98, 1.585, 1.0], abs=1e-3)
    assert (rows[0]["b"], rows[0]["c"], rows[1]["c"]) == pytest.approx((2.396, 1.959, 2.126), abs=1e-3)
    assert rows[1]["a"] is None
    j = ev(s, "entropies([a, b, c], measure='joint')").value
    assert (j[0]["b"], j[0]["c"], j[1]["c"]) == pytest.approx((0.169, 0.021, 0.459), abs=1e-3)
    t = ev(s, "entropies([a, b, c], measure='trivariate')").value
    assert len(t) == 1 and t[0]["H(X,Y,Z)"] == pytest.approx(2.855, abs=1e-3)
    p = ev(s, "predictionPower(a, [b, c])").value               # EH(a|b) = H(a,b) - H(b); EH(a|b,c) = H(a,b,c) - H(b,c)
    assert p[0]["b"] == pytest.approx(2.396 - 1.585, abs=1e-3) and p[0]["c"] == pytest.approx(2.855 - 2.126, abs=1e-3)


def test_divergence_tests(s):
    r = ev(s, "divergenceTest(a, b, given=c)").value[0]
    assert (r["D"], r["chi2"], r["df"], r["critical"]) == pytest.approx((0.23, 3.819, 4, 9.657), abs=2e-3)
    assert r["decision"] == "cannot reject"
    r = ev(s, "divergenceTest(b)").value[0]
    assert (r["D"], r["df"], r["critical"]) == pytest.approx((0, 2, 6), abs=1e-3)


def test_dyad_and_triad_variables(s):
    assert s.run("d = dyadVariables([a, b], ties=relation)"), s.rec.of("error")
    d = s.ns["d"].value
    assert len(d) == 66 and d[0]["a"] == "0,1" and d[0]["x"] == 3 and d[0]["y"] == 1     # n1 <-> n2 both ways
    H = {r["variable"]: r[r["variable"]] for r in ev(s, "entropies(data=d)").value}
    assert [H[k] for k in "abxy"] == pytest.approx([1.928, 3.155, 1.019, 0.488], abs=1e-3)
    r = ev(s, 'divergenceTest("x", "y", given="a", data=d)').value[0]
    assert (r["D"], r["chi2"], r["df"]) == pytest.approx((0.082, 7.475, 12), abs=2e-3)
    assert s.run("t = triadVariables([a], ties=relation)"), s.rec.of("error")
    H = {r["variable"]: r[r["variable"]] for r in ev(s, "entropies(data=t)").value}
    assert len(s.ns["t"].value) == 220 and [H[k] for k in "axy"] == pytest.approx([2.846, 2.735, 1.349], abs=1e-3)


def test_redundancy_and_association_graph(s):
    s.rec.clear()
    assert s.run("Node.twin = 0\nfor v in g.nodes: v.twin = 1 - v.a\nentropies([a, b, twin])"), s.rec.of("error")
    out = str(s.rec.msgs)
    assert "a-twin" in out and "twin-a" in out
    assert s.run("associationGraph([a, b, c], cutoff=0.1)"), s.rec.of("error")
    g = s.graph
    assert sorted(v.label for v in g._nodes_list()) == ["a", "b", "c"] and len(g._edges) == 2   # J: .169, .459 (not .021)
    assert s.run("use('e')")
