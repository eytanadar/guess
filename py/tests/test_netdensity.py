"""networkDensity and networkK on lines and grids worked out by hand."""
import numpy as np
import pytest

from guess import netdensity
from tests.test_twomode import _s, val


def _net(s, coords, pairs):
    for n, (x, y) in coords.items():
        s.run(f"addNode({n!r}); {n}.x = {x}; {n}.y = {y}")
    for a, b in pairs:
        s.run(f"addEdge({a}, {b})")
    netdensity.install(s)
    return s


def _grid(k=10, step=100.0):
    coords = {f"n{i}_{j}": (i * step, j * step) for i in range(k) for j in range(k)}
    pairs = [(f"n{i}_{j}", f"n{i + 1}_{j}") for i in range(k - 1) for j in range(k)]
    pairs += [(f"n{i}_{j}", f"n{i}_{j + 1}") for i in range(k) for j in range(k - 1)]
    return _net(_s(), coords, pairs)


def _edge_density(s, a, b, name="kde"):
    return val(s, f"({a}-{b}).{name}")


def test_line_by_hand():
    # a --100-- b --100-- c, one event at x=95 (5 from b); triangle kernel, bandwidth 10
    s = _net(_s(), {"a": (0, 0), "b": (100, 0), "c": (200, 0)}, [("a", "b"), ("b", "c")])
    for method in ("equal", "simple"):
        s.run(f"networkDensity([(95, 3)], 10, kernel='triangle', method={method!r})")
        # mass on ab: 0.5 (left half) + H(0.5) = 0.5 + 0.375; the rest (0.125) crosses into bc
        assert _edge_density(s, "a", "b") == pytest.approx(0.875 / 100)
        assert _edge_density(s, "b", "c") == pytest.approx(0.125 / 100)
        assert val(s, "b.kde") == pytest.approx(0.5 / 10)     # k(0.5) / h
        assert val(s, "a.kde") == 0


def test_junction_equal_split_versus_simple():
    # a T: centre o with three arms of 100; event 5 from o on arm a
    s = _net(_s(), {"o": (0, 0), "a": (-100, 0), "b": (100, 0), "c": (0, 100)},
             [("o", "a"), ("o", "b"), ("o", "c")])
    s.run("networkDensity([(-5, 0)], 10, kernel='triangle')")
    assert _edge_density(s, "o", "b") == pytest.approx(0.0625 / 100)    # 0.125 split two ways
    assert _edge_density(s, "o", "c") == pytest.approx(0.0625 / 100)
    s.run("networkDensity([(-5, 0)], 10, kernel='triangle', method='simple', name='simple')")
    assert _edge_density(s, "o", "b", "simple") == pytest.approx(0.125 / 100)   # unsplit: over-counts


@pytest.mark.parametrize("kernel", list(netdensity.KERNELS))
def test_equal_split_conserves_mass_on_grid(kernel):
    s = _grid(8)
    rng = np.random.default_rng(1)
    pts = [tuple(map(float, p)) for p in rng.uniform(250, 450, size=(12, 2))]     # well inside: no dead ends anyway
    s.run(f"networkDensity({pts!r}, 230, kernel={kernel!r})")
    net = netdensity.Net(s.graph)
    dens = np.array([e._vals.get("kde", 0.0) for e in net.edges])
    assert float((dens * net.L).sum()) == pytest.approx(12.0)
    s.run(f"networkDensity({pts!r}, 230, kernel={kernel!r}, method='simple', name='sd')")
    simple = np.array([e._vals.get("sd", 0.0) for e in net.edges])
    assert float((simple * net.L).sum()) > 12.0


def test_dead_end_loses_mass_and_csv_events(tmp_path):
    s = _net(_s(), {"a": (0, 0), "b": (100, 0)}, [("a", "b")])
    f = tmp_path / "ev.csv"
    f.write_text("id,X,Y\n1,2,0\n2,50,0\n")
    rows = val(s, f"networkDensity({str(f)!r}, 10)").value
    assert rows[0]["events"] == 2
    # event at 2 loses the part of its kernel past the end a (one side beyond 2)
    assert _edge_density(s, "a", "b") * 100 == pytest.approx(1 + 0.5 + netdensity.KERNELS["quartic"][1](0.2))


def test_k_function_random_inside_clustered_above():
    s = _grid(10)
    net = netdensity.Net(s.graph)
    e, t = net.random_points(40, np.random.default_rng(7))
    a, b = net.xy[net.ends[e, 0]], net.xy[net.ends[e, 1]]
    pts = [tuple(map(float, p)) for p in a + (b - a) * (t / net.L[e])[:, None]]
    rows = val(s, f"networkK({pts!r}, [50, 100, 200, 400, 800], simulations=99, seed=3)").value
    assert [r["pattern"] for r in rows].count("random") >= 4
    assert all(r["low"] <= r["high"] for r in rows)
    rng = np.random.default_rng(2)
    hot = [(300 + float(dx), 300) for dx in rng.uniform(-40, 40, 20)] + [(600, 600 + float(dy)) for dy in rng.uniform(-40, 40, 20)]
    rows = val(s, f"networkK({hot!r}, [50, 100, 200], simulations=49, seed=3)").value
    assert all(r["pattern"] == "clustered" and r["K"] > r["high"] for r in rows)
    assert len(val(s, f"networkK({hot!r}, simulations=5)").value) == 10


def test_errors():
    s = _net(_s(), {"a": (0, 0), "b": (100, 0)}, [("a", "b")])
    assert not s.run("networkDensity([(1, 0)], 10, kernel='gauss')")
    assert not s.run("networkDensity([(1, 0)], 0)")
    assert not s.run("networkK([(1, 0)])")
