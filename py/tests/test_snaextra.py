"""sna leftovers (STATNET_PLAN step 7) against sna 2.8. Reference numbers come
from R on the graphs below (rgraph draws with set.seed, written out here)."""
import numpy as np
import pytest

from guess import Session
from guess.model import STRING
from tests.test_gython import Recorder

# set.seed(3); d <- rgraph(9, tprob=0.3); u <- rgraph(9, tprob=0.35, mode="graph")
D = [(0, 2), (1, 2), (1, 5), (2, 1), (2, 4), (2, 5), (3, 1), (3, 2), (3, 6), (3, 7), (4, 2), (6, 2),
     (6, 3), (7, 0), (7, 5), (7, 6), (8, 3), (8, 4), (8, 7)]
U = [(0, 4), (0, 6), (0, 7), (0, 8), (1, 2), (1, 4), (1, 5), (1, 8), (2, 4), (2, 6), (3, 4), (3, 6),
     (3, 7), (3, 8), (4, 7)]
# set.seed(11): a strongly connected rgraph(8, tprob=0.35)
S = [(0, 2), (0, 6), (1, 0), (1, 2), (1, 5), (1, 6), (2, 0), (3, 4), (4, 1), (4, 2), (5, 3), (5, 7),
     (6, 2), (6, 7), (7, 3), (7, 4), (7, 6)]
# set.seed(5): rgraph(8, tprob=0.4) with values 1..4
V = [(0, 1, 3), (0, 5, 1), (0, 7, 3), (1, 2, 3), (1, 5, 2), (1, 7, 4), (2, 6, 2), (3, 1, 2), (3, 2, 4),
     (3, 5, 4), (4, 1, 4), (4, 2, 3), (4, 3, 2), (4, 5, 2), (4, 6, 1), (4, 7, 1), (5, 0, 4), (5, 3, 2),
     (5, 6, 2), (5, 7, 4), (6, 0, 1), (6, 4, 1), (7, 0, 2), (7, 2, 3), (7, 5, 4)]
# six observers' reports of a 6-node digraph (css.rds: rgraph(6, .4) seen with accuracy .95 .. .6)
CSS = [
    [(0, 4), (0, 5), (1, 0), (1, 2), (1, 4), (1, 5), (2, 0), (2, 3), (3, 0), (3, 4), (3, 5), (4, 0), (4, 1), (4, 2), (5, 0), (5, 1), (5, 3)],
    [(0, 4), (0, 5), (1, 0), (1, 2), (1, 4), (1, 5), (2, 0), (2, 3), (3, 0), (3, 4), (3, 5), (4, 0), (4, 2), (5, 0), (5, 1), (5, 3)],
    [(0, 4), (0, 5), (1, 0), (1, 2), (1, 3), (1, 4), (1, 5), (2, 3), (2, 4), (3, 0), (3, 2), (3, 4), (3, 5), (4, 1), (4, 2), (5, 0), (5, 1), (5, 2), (5, 3)],
    [(0, 2), (0, 5), (1, 0), (1, 2), (1, 4), (1, 5), (2, 0), (3, 0), (3, 2), (3, 4), (4, 0), (4, 1), (4, 2), (5, 0), (5, 3), (5, 4)],
    [(0, 2), (0, 4), (1, 3), (1, 5), (2, 0), (2, 1), (2, 4), (2, 5), (3, 0), (3, 5), (4, 0), (4, 2), (4, 3), (5, 0), (5, 1), (5, 3)],
    [(0, 2), (0, 3), (0, 5), (1, 0), (1, 4), (2, 1), (2, 3), (2, 4), (2, 5), (3, 4), (3, 5), (4, 2), (4, 3), (4, 5), (5, 0), (5, 1), (5, 2), (5, 3)],
]


def graph(edges, n, directed=True, reports=None):
    s = Session(Recorder())
    gr = s.graph
    nodes = [gr.addNode(str(i)) for i in range(n)]
    if reports is not None:
        f = gr.addEdgeField("reporter", STRING, None)
        for k, es in enumerate(reports):
            for a, b in es:
                f.set(gr.addEdge(nodes[a], nodes[b], directed), str(k))
        return s
    for e in edges:
        x = gr.addEdge(nodes[e[0]], nodes[e[1]], directed)
        if len(e) > 2:
            x.weight = e[2]
    return s


def val(s, expr):
    assert s.run(f"__v = {expr}"), s.ns.get("__err")
    return s.ns["__v"]


def field(s, name):
    return np.array([getattr(v, name) for v in s.graph._nodes_list()], float)


def matrix(s, fieldname, n):
    M = np.zeros((n, n))
    for e in s.graph._edges_list():
        a, b = int(e._n1._name), int(e._n2._name)
        M[a, b] = e._vals[fieldname]
        if not e._directed:
            M[b, a] = M[a, b]
    return M


def close(a, b, tol=1e-8):
    assert np.abs(np.asarray(a, float) - np.asarray(b, float)).max() < tol, (a, b)


def test_gilschmidt():
    s = graph(D, 9)
    val(s, "gilSchmidt()")
    close(field(s, "gilschmidt"), [0.625, 0.8333333333, 1, 0.7857142857, 0.6666666667, 0, 0.619047619, 0.6666666667, 0.6875])
    val(s, "gilSchmidt(normalize=false, name='gs')")
    close(field(s, "gs"), [2.5, 2.5, 3, 5.5, 2, 0, 4.333333333, 4.666666667, 5.5])
    s = graph(U, 9, directed=False)
    val(s, "gilSchmidt()")
    close(field(s, "gilschmidt"), [0.7291666667, 0.75, 0.6875, 0.7291666667, 0.8125, 0.4791666667, 0.6666666667, 0.6666666667, 0.6875])


def test_prestige():
    s = graph(D, 9)
    for m, ref in [("indegree", [1, 2, 5, 2, 2, 3, 2, 2, 0]),
                   ("indegree.rownorm", [0.3333333333, 0.5833333333, 3.25, 0.8333333333, 0.6666666667, 1.166666667, 0.5833333333, 0.5833333333, 0]),
                   ("domain", [4, 7, 7, 3, 7, 8, 3, 3, 0])]:
        close(val(s, f"prestige({m!r})") and field(s, "prestige_" + m.replace(".", "_")), ref)
    s = graph(S, 8)
    for m, ref in [("eigenvector", [0.422880508, 0.1301318087, 0.6613619932, 0.1829593341, 0.2435641228, 0.06952701993, 0.4412765912, 0.2729129275]),
                   ("eigenvector.rownorm", [0.6257175028, 0.07471253764, 0.6070393684, 0.07938207125, 0.1494250753, 0.01867813441, 0.4015798898, 0.2101290121]),
                   ("eigenvector.colnorm", [0.3535533906] * 8),   # sna's sign is -
                   ("domain.proximity", [0.4375, 0.35, 0.6363636364, 0.4375, 0.4375, 0.2916666667, 0.5833333333, 0.4375])]:
        val(s, f"prestige({m!r}, name='p')")
        close(field(s, "p"), ref)


def test_infocent_is_information():
    s = graph(U, 9, directed=False)
    close(field(s, "information"),
          [1.655571635, 1.643153527, 1.494339623, 1.655571635, 1.848473968, 0.7213114754, 1.467084639, 1.439194856, 1.511894273])


def test_flowbet():
    for edges, directed, ref in [
            (D, True, {"raw": [4, 5, 19, 11, 2, 0, 6, 10, 0],
                       "norm": [0.06779661017, 0.09615384615, 0.387755102, 0.2244897959, 0.03571428571, 0, 0.1153846154, 0.1923076923, 0],
                       "frac": [1.583333333, 1.75, 13.5, 6.166666667, 0.6666666667, 0, 3.083333333, 5.75, 0]}),
            (U, False, {"raw": [15, 18, 11, 15, 16, 0, 9, 3, 9],
                        "norm": [0.2112676056, 0.2465753425, 0.1506849315, 0.2112676056, 0.2253521127, 0, 0.1232876712, 0.04109589041, 0.1232876712],
                        "frac": [5, 10.66666667, 3.666666667, 5, 5.25, 0, 2.75, 0.75, 2.75]})]:
        s = graph(edges, 9, directed)
        for m, r in ref.items():
            val(s, f"flowBetweenness({m!r})")
            close(field(s, "flowbet"), r)


def test_loadcent():
    s = graph(D, 9)
    val(s, "loadCentrality()")
    close(field(s, "load"), [10.5, 11.33333333, 22.58333333, 15.75, 11.5, 9, 13.5, 15.83333333, 9])
    s = graph(U, 9, directed=False)
    val(s, "loadCentrality()")
    close(field(s, "load"), [21.33333333, 33.66666667, 21.66666667, 21.33333333, 29.5, 17, 19.5, 17.5, 21.5])


def test_structure_statistics():
    close(val(graph(D, 9), "structureStatistics()"),
          [0.1111111111, 0.3456790123, 0.5925925926] + [0.6296296296] * 6)
    close(val(graph(U, 9, False), "structureStatistics()"), [0.1111111111, 0.4814814815, 0.9012345679] + [1] * 6)


def test_gtrans():
    s, su, sv = graph(D, 9), graph(U, 9, False), graph(V, 8)
    for m, rd, ru in [("weak", 0.2352941176, 0.225), ("strong", 0.7003968254, 0.496031746),
                      ("weakcensus", 8, 18), ("strongcensus", 353, 250), ("correlation", -0.0446203224, -0.434659144)]:
        close(val(s, f"transitivity(measure={m!r})"), rd)
        close(val(su, f"transitivity(measure={m!r})"), ru)
    close(val(s, "transitivity(directed=true)"), 0.2352941176)
    close(val(sv, "transitivity(measure='rank')"), 0.2903225806)
    close(val(sv, "transitivity(measure='weak')"), 0.4193548387)
    close(val(sv, "transitivity(measure='correlation')"), 0.0469627534)


def test_hierarchy_is_there():
    s = graph(D, 9)
    close(1 - val(s, "reciprocity(method='dyadic')"), 0.3611111111)
    close(val(s, "krackhardt()")["hierarchy"], 0.8333333333)


def test_uman():
    s = graph([], 0)
    val(s, "makeUMAN(12, 10, 20, 36, exact=true, seed=4)")
    assert val(s, "dyadCensus()") == {"mutual": 10, "asymmetric": 20, "null": 36}
    val(s, "makeUMAN(60, 0.1, 0.3, 0.6, seed=1)")
    c = val(s, "dyadCensus()")
    assert abs(c["mutual"] / 1770 - 0.1) < 0.03 and abs(c["asymmetric"] / 1770 - 0.3) < 0.04


CONS = {
    "central.graph": [[0, 0, 1, 0, 1, 1], [1, 0, 1, 0, 1, 1], [1, 0, 0, 1, 1, 0], [1, 0, 0, 0, 1, 1], [1, 1, 1, 0, 0, 0], [1, 1, 0, 1, 0, 0]],
    "single.reweight": [[0, 0, 0.3231956, 0.0729809, 0.7758609, 0.9009435], [0.9009435, 0, 0.8279626, 0.2877994, 0.9009435, 0.9270191],
                        [0.7382762, 0.1720374, 0, 0.7497853, 0.3607803, 0.1720374], [0.9270191, 0, 0.3399011, 0, 0.9009435, 0.8488417],
                        [0.7382762, 0.5827108, 1, 0.1720374, 0, 0.0729809], [1, 0.8488417, 0.2617238, 1, 0.1511582, 0]],
    "PCA.reweight": [[0, 0, 0.4951228, 0.01729765, 1.6579437, 1.98321361], [1.983214, 0, 1.9659160, 0.51552289, 1.9832136, 2.05084237],
                     [1.620246, 0.1022241, 0, 1.59031490, 0.5328205, 0.10222406], [2.050842, 0, 0.8234952, 0, 1.9832136, 1.67524131],
                     [1.620246, 1.4031603, 2.0681400, 0.10222406, 0, 0.01729765], [2.068140, 1.6752413, 0.4478941, 2.06814002, 0.3928987, 0]],
    "LAS.intersection": [[0, 0, 0, 0, 1, 1], [1, 0, 1, 0, 0, 0], [0, 0, 0, 0, 1, 0], [1, 0, 1, 0, 0, 0], [1, 0, 1, 0, 0, 0], [1, 1, 1, 1, 0, 0]],
    "LAS.union": [[0, 0, 0, 0, 1, 1], [1, 0, 1, 0, 1, 1], [1, 0, 0, 1, 1, 1], [1, 0, 1, 0, 1, 1], [1, 0, 1, 1, 0, 1], [1, 1, 1, 1, 0, 0]],
    "OR.row": [[0, 0, 0, 0, 1, 1], [1, 0, 1, 0, 1, 1], [0, 0, 0, 1, 1, 0], [1, 0, 1, 0, 1, 0], [1, 0, 1, 1, 0, 0], [1, 1, 1, 1, 0, 0]],
    "OR.col": [[0, 0, 0, 0, 1, 1], [1, 0, 1, 0, 0, 0], [1, 0, 0, 0, 1, 1], [1, 0, 1, 0, 0, 1], [1, 0, 1, 0, 0, 1], [1, 1, 1, 1, 0, 0]],
}


@pytest.mark.parametrize("method", list(CONS))
def test_consensus(method):
    s = graph(None, 6, reports=CSS)
    val(s, f"consensus(reporter, {method!r})")
    close(matrix(s, "consensus", 6), CONS[method], 1e-6)


def test_bbnam_fixed():
    s = graph(None, 6, reports=CSS)
    val(s, "bbnam(reporter, 'fixed', nprior=0.4, em=0.2, ep=0.1, threshold=0)")
    a, b, c, d, e, f = 0.00008028, 0.78928606, 0.00288193, 0.99263882, 0.99979405, 0.09424325
    one = 0.99999428
    ref = [[a, a, b, c, d, e], [e, a, d, f, e, e], [d, f, a, d, b, f], [e, a, f, a, e, e], [d, b, one, f, a, c], [one, e, f, one, c, a]]
    P = matrix(s, "probability", 6)
    np.fill_diagonal(P, a)
    close(P, ref, 1e-7)


def test_bbnam_actor_and_pooled():
    # sna: 4 chains x 5000 draws; posterior means agree within Monte Carlo error
    s = graph(None, 6, reports=CSS)
    r = val(s, "bbnam(reporter, draws=3000, burnin=300, seed=1)")
    close([r["em"][str(k)] for k in range(6)], [0.03629, 0.06174, 0.10439, 0.17393, 0.269, 0.26879], 0.02)
    close([r["ep"][str(k)] for k in range(6)], [0.05069, 0.04061, 0.20783, 0.16814, 0.27711, 0.35513], 0.02)
    P = matrix(s, "probability", 6)
    assert P[4, 1] == pytest.approx(0.7348, abs=0.04) and P[0, 2] == 0
    s = graph(None, 6, reports=CSS)
    r = val(s, "bbnam(reporter, 'pooled', draws=2000, burnin=300, seed=1)")
    assert r["em"] == pytest.approx(0.19505, abs=0.01) and r["ep"] == pytest.approx(0.26720, abs=0.01)


def test_bbnam_undirected():
    rep = [[(0, 4), (1, 4), (0, 5), (1, 5), (3, 5)], [(0, 4), (0, 5), (1, 5), (3, 5)],
           [(2, 3), (1, 4), (2, 4), (0, 5), (1, 5), (3, 5)], [(0, 2), (1, 4), (0, 5)],
           [(0, 2), (0, 4), (2, 4), (1, 5), (3, 5)], [(2, 4), (3, 4), (0, 5), (2, 5), (3, 5)]]
    s = graph(None, 6, directed=False, reports=rep)
    r = val(s, "bbnam(reporter, draws=3000, burnin=300, seed=2)")
    close([r["em"][str(k)] for k in range(6)], [0.0868, 0.12976, 0.11361, 0.25146, 0.16105, 0.21344], 0.03)
    close([r["ep"][str(k)] for k in range(6)], [0.06275, 0.05115, 0.12691, 0.09969, 0.11833, 0.16217], 0.03)
