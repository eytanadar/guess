"""Every text parameter with a fixed set of options offers them (completion and
the last cell's live-value lists); free text (new names, files, URLs, titles,
colors, file columns) is exempt."""
import inspect

from guess.livecell import spots
from tests.test_small_batch import _s

# a parameter names something new, a place, or text: no list to offer
FREE = {"name", "filename", "title", "xlabel", "ylabel", "note", "url", "server", "endpoint", "database", "user",
        "separator", "lang", "sep", "end", "unassigned", "start", "middle", "unreachable", "count",
        "source", "target", "interaction", "chain", "features", "values", "table_name", "path", "network"}
# parameters that take a field object or a list (offered as fields when written unquoted) or depend on another argument
NOT_TEXT = {"expandLayers.order", "layerStats.order", "multiEdges.order", "showMatrix.order", "groupEdges.by",
            "setField.kind", "useModel.model", "makeFromCSV.interaction", "exportCSV.table_name",
            "joinGraphs.tag",                                  # a new field's name
            # columns of the file being read
            "makeFromGenealogy.person", "makeFromGenealogy.father", "makeFromGenealogy.mother",
            "egoData.egoID", "egoData.alterID"}


def test_every_option_parameter_offers_its_options():
    s = _s()
    missing = []
    for fname, fn in sorted(s.ns.items()):
        if not callable(fn) or not fname[:1].islower() or not getattr(fn, "__doc__", None):
            continue
        try:
            params = inspect.signature(fn).parameters.values()
        except (TypeError, ValueError):
            continue
        for p in params:
            key = f"{fname}.{p.name}"
            if not isinstance(p.default, str) or p.name in FREE or key in NOT_TEXT or p.name.endswith("name"):
                continue
            opts = s._choices(fname, p.name)
            if not opts:
                missing.append(key)
            elif opts and p.default not in opts and not callable(s.choices.get(key)):
                missing.append(f"{key} (default {p.default!r} not among {opts})")
    assert not missing, missing


def test_last_cell_offers_the_alternatives():
    s = _s()
    for code, want in [("nodeTrixLinks(mode='each')", "'bundled'"), ("nodeTrixLinks('each')", "'aggregate'"),
                       ('bundleEdges(method="fdeb")', '"mingle"'), ("similarTo(v1, method='role')", "'regular'"),
                       ("spanningTree(weight='weight')", "'weight'")]:
        sp = [x for x in spots(s, code) if x["kind"] == "choice"]
        assert any(want in x["options"] for x in sp), (code, sp)


def test_fields_offer_the_other_fields():
    s = _s()

    def opts(code):
        sp = [x for x in spots(s, code) if x["kind"] == "choice"]
        return sp[0]["options"] if sp else None

    assert "jobfun" in opts("colorize(dept)") and "freq" not in opts("colorize(dept)")   # text for text
    assert "jobfun" in opts("showMatrix(order=dept)")                                    # keyword arguments too
    num = opts("resize(betweenness)")                                                    # not computed yet
    assert {"degree", "pagerank", "closeness"} <= set(num) and "dept" not in num
    assert "weight" in opts("colorize(freq)")                                            # edge fields for an edge field
    assert s.run("betweenness = 3") and opts("resize(betweenness)") is None             # a variable, not the field


def test_state_names_offer_the_other_states():
    s = _s()
    assert s.run("saveState('kkLayout()')\nsaveState('forceAtlas2Layout()')")
    sp = [x for x in spots(s, "morph('forceAtlas2Layout()')") if x["kind"] == "choice"]
    assert sp and "'kkLayout()'" in sp[0]["options"], sp


def test_morph_links_carry_a_preview_state():
    from guess.outformats import run_link
    assert run_link("kk", "morph('kkLayout()')\ncenter()")["p"] == "kkLayout()"
    assert "p" not in run_link("main", "use('main')")
