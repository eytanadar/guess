"""ungroup, showGroupsAs("matrix") and back, and what group nodes tell the page (m, gk)."""
from tests.test_small_batch import _s, ev



def test_ungroup_opens_nested_groups_and_expand_one_level():
    s = _s()
    n0 = len(s.graph.nodes)
    inner = ev(s, "collapse(dept == 'dept1', 'inner')")
    outer = ev(s, "collapse([inner] + list(dept == 'dept2'), 'outer')")
    assert s._group_keys(outer)["m"] == 2 and s._group_keys(inner)["m"] == 1
    back = ev(s, "ungroup(outer)")
    assert len(s.graph.nodes) == n0 and len(back) == len([n for n in s.graph.nodes if n.dept in ("dept1", "dept2")])
    assert ev(s, "[n for n in g.nodes if isGroup(n)]") == []


def test_show_an_existing_group_as_a_matrix_and_back():
    s = _s()
    grp = ev(s, "collapse(dept == 'dept1', 'team')")
    assert s.run('showGroupsAs("matrix", groups=team)'), s.rec.of("error")
    team = s.graph._nodes["team"]
    assert s.groups[team._id].get("matrix")
    assert s.run('showGroupsAs("pie", groups=team, by=dept)'), s.rec.of("error")
    team = s.graph._nodes["team"]
    assert not s.groups[team._id].get("matrix") and s._group_keys(team).get("gk") == "pie"
    assert s.run('undo()') and s.groups[s.graph._nodes["team"]._id].get("matrix")


def test_without_groups_matrices_keep_their_matrix():
    s = _s()
    ev(s, "matrixGroup(dept == 'dept1', 'm1')")
    ev(s, "collapse(dept == 'dept2', 'c2')")
    assert s.run('showGroupsAs("thumbnail")'), s.rec.of("error")
    assert s.groups[s.graph._nodes["m1"]._id].get("matrix")
    assert s._group_keys(s.graph._nodes["c2"]).get("gk") == "thumbnail"
