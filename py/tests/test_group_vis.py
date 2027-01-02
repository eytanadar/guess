"""Map regions and LineSets around groups, and colorize(..., adjacent=true)."""
import numpy as np

from guess import colors
from tests.test_small_batch import _s


def test_map_and_line_are_live_group_shapes():
    s = _s()
    assert s.run("hs = encircleBy(dept, 'map')\nl = encircle(dept == 'dept1', 'line')"), s.rec.of("error")
    assert {h.record()["sh"] for h in s.ns["hs"]} == {"map"}
    assert s.ns["l"].record()["sh"] == "line" and repr(s.ns["l"]).startswith("<line ")
    assert s.run("l.shape = 'map'") and s.ns["l"].shape == "map"
    assert s.run("removeConvexHulls()") and not s.view.hulls
    assert not s.run("encircle(dept == 'dept1', 'country')")
    assert '"map" or "line"' in s.rec.of("error")[-1]["summary"]


def _lab(c):
    rgb = colors.to_rgba_int(c)[0]
    return colors._rgb_to_lab(np.array([[(rgb >> k & 255) / 255 for k in (16, 8, 0)]]))[0]


def test_adjacent_gives_tied_groups_far_apart_colors():
    s = _s()
    code = ["remove(g.nodes)"]
    sizes = {"a": 4, "b": 3, "c": 2, "d": 1}
    for grp, k in sizes.items():
        code += [f"addNode('{grp}{i}')" for i in range(k)]
    code += ["Node.grp = ''"] + [f"{grp}{i}.grp = '{grp}'" for grp, k in sizes.items() for i in range(k)]
    code += [f"addEdge(a{i}, d0)" for i in range(4)]            # a and d are tied; b and c have no ties
    assert s.run("\n".join(code)), s.rec.of("error")
    pal = colors.distinctColors(4)
    assert s.run("colorize(grp)")
    assert colors.to_rgba_int(s.ns["d0"].color) == colors.to_rgba_int(pal[3])     # by size: the smallest gets the last
    assert s.run("colorize(grp, adjacent=true)"), s.rec.of("error")
    got = {grp: s.ns[f"{grp}0"].color for grp in sizes}
    far = max(pal[1:], key=lambda c: np.linalg.norm(_lab(c) - _lab(pal[0])))
    assert colors.to_rgba_int(got["a"]) == colors.to_rgba_int(pal[0])
    assert colors.to_rgba_int(got["d"]) == colors.to_rgba_int(far)
    assert len({colors.to_rgba_int(c) for c in got.values()}) == 4       # still one color each
    assert s.run("colorize(grp, 'Set2', adjacent=true)"), s.rec.of("error")
    assert not s.run("colorize(freq, palette='distinct', adjacent=true)")


def test_new_shapes_say_the_old_ones_are_still_there():
    s = _s()
    assert s.run("dept >> hull\ndept >> hull('blob')"), s.rec.of("error")     # restyling: no note
    links = lambda: [g for r in s.rec.of("out") for g in r.get("segs", []) if isinstance(g, dict) and "r" in g]
    assert not links()
    assert s.run("encircle(dept == 'dept1', 'line')"), s.rec.of("error")
    old = len(s.view.hulls) - 1
    link = links()[-1]
    assert link["g"] == ["Remove them"] and link["r"].startswith("removeConvexHulls([")
    assert s.run(link["r"]), s.rec.of("error")
    assert [h.record()["sh"] for h in s.view.hulls.values()] == ["line"] and old > 1
    assert not s.view.hull_groups                                   # dept's live shapes are over
    assert s.run("encircle(dept == 'dept2');"), s.rec.of("error")  # ; keeps it quiet
    assert len(links()) == 1
