"""The shape-of-the-Internet story: each step shows its own level of detail or lights its own route, and
the claims fixed in its text hold for the made-up network."""
import re

import pytest

from tests.test_explainer_stories import enter, story_of
from tests.test_explainers import App


@pytest.fixture(scope="module")
def a():
    return App("ch02-internet-tiers-story")


def test_steps_set_their_state(a):
    assert len(story_of(a)._children) == 8
    for title, level in (("tiers", "Everything"), ("routers", "Routers only (no end users)"),
                         ("subnets", "Class C subnets"), ("domains", "Domains"), ("as", "Autonomous systems"),
                         ("yours", "Everything")):
        enter(a, title)
        assert a["level"] == level and a.ev("shown()") == a["SEEN"][level], title
        assert a["cur"]["path"] is None
    for title, path in (("far", "FAR"), ("near", "NEAR"), ("far", "FAR")):
        enter(a, "as")
        enter(a, title)
        p = a[path]
        assert a["level"] == "Everything" and a["cur"]["path"] == p and a["cur"]["k"] == len(p) - 1
        for u, v in zip(p, p[1:]):
            assert a.ev(f"edgeBetween({u!r}, {v!r})[0].width") == 4
        assert a.node(p[0]).color == a["YELLOW"]


def test_leaving_mid_glide_is_safe(a):
    enter(a, "tiers")
    enter(a, "far", ticks=2)
    assert a["cur"]["k"] < len(a["FAR"]) - 1
    enter(a, "domains", ticks=50)
    assert a["level"] == "Domains" and a["cur"]["path"] is None
    enter(a, "near", ticks=2)
    enter(a, "far", ticks=200)
    assert a["cur"]["path"] == a["FAR"] and a["cur"]["k"] == len(a["FAR"]) - 1


def test_claims_match_the_numbers(a):
    G, users, DIST = a["G"], a["users"], a["DIST"]
    tier = lambda v: G.nodes[v]["tier"]
    # tiers: "most of the nodes" are end users
    assert a["COUNT"]["end user"] / a["N"] > 0.5
    # far: no pair of end users is farther apart; it crosses the backbone
    far = a["FAR"]
    assert len(far) - 1 == max(DIST[u][v] for u in users for v in users)
    assert "backbone" in [tier(v) for v in far]
    # far: regional ISPs are linked to one another only within their own region
    for u, v in G.edges:
        if tier(u) == tier(v) == "regional ISP":
            assert u[:4] == v[:4]
    # near: different local ISPs, the same regional router, never near the backbone
    near = a["NEAR"]
    assert a["home"][near[0]] != a["home"][near[-1]]
    assert [tier(v) for v in near] == ["end user", "local ISP", "regional ISP", "local ISP", "end user"]
    assert a["TOP"] == 2
    # subnets: the organisations with two blocks appear as two nodes; domains: once each
    orgs = {}
    for v in users:
        orgs.setdefault(G.nodes[v]["domain"], set()).add(G.nodes[v]["subnet"])
    assert len(orgs) == a["ORGS_"] and sum(len(s) == 2 for s in orgs.values()) == a["BLOCKS"] - a["ORGS_"]
    assert max(len(s) for s in orgs.values()) == 2
    # each level is coarser than the last
    S = a["SEEN"]
    sizes = [S[k][0] for k in ("Everything", "Class C subnets", "Domains", "Autonomous systems")]
    assert sizes == sorted(sizes, reverse=True)
    assert S["Autonomous systems"][0] == 3 + 6 + 20          # every ISP one system; three backbone providers


def test_no_line_reads_as_a_numbered_list(a):
    for t in story_of(a)._children:
        for w in t._children:
            text = str(w._state.get("text", ""))
            assert not re.search(r"^\d+\. ", text, re.M), text
