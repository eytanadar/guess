"""Every text parameter with a fixed set of options offers them (completion and
the last cell's live-value lists); free text (new names, files, URLs, titles,
colors, file columns) is exempt."""
import inspect
import re

from guess import docargs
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


# required or None-default parameters whose description quotes words that aren't their options:
# another argument's values, examples of free values (relation names, terms), or numbers' modes
QUOTED_FREE = {
    # model formulas, terms and patterns
    "btergm.formula", "ergm.formula", "findPattern.pattern", "latentSpace.covariates", "relationalEvents.covariates",
    # relation values, data columns, fields, file names
    "congruence.relation", "exclusivity.relation", "keyEntities.relation", "potentialErrors.relation",
    "taskCompletion.relation", "workload.relation", "qapCorrelation.x", "plotLine.data", "makeFromCSV.id",
    "readSets.where", "greedyRoute.by", "reciprocity.by", "exportEmbed.sliders", "exportHTML.sliders",
    "plotBest.baseline",                     # a method name from the table given
    "dbscanClusters.fields", "colaLayout.alignment", "colaLayout.gapInequalities",
    # quoting another argument's values
    "bbnam.rounds", "changePoints.h", "classifyNodes.alpha", "cugTest.field", "degreeDistribution.bins",
    "interactionModel.size", "networkRegression.errors", "nodeRegression.predict", "sampleGraph.seeds",
    "sampleGraph.edges", "sampleGraph.jump", "spectrum.k"}


def test_options_without_a_text_default_offer_them():
    """Required, None-default and tuple parameters escape the test above: catch them by their
    description quoting two or more names (cugTest("transitivity", models=("density", "degrees")))."""
    s = _s()
    missing = []
    for fname, fn in sorted(s.ns.items()):
        if not callable(fn) or not fname[:1].islower() or not getattr(fn, "__doc__", None):
            continue
        try:
            sig = inspect.signature(fn).parameters
        except (TypeError, ValueError):
            continue
        for a, desc in docargs.split(inspect.getdoc(fn) or "")[1]:
            p, key = sig.get(a), f"{fname}.{a}"
            if p is None or isinstance(p.default, (str, bool, int, float)) or key in QUOTED_FREE:
                continue
            opts = s._choices(fname, a)
            if isinstance(p.default, (tuple, list)) and p.default and all(isinstance(x, str) for x in p.default):
                if not opts or not set(p.default) <= set(opts):
                    missing.append(f"{key} (default {p.default!r})")
            elif not opts and len(set(re.findall(r'"([A-Za-z][\w.\- ]{0,25})"', desc))) >= 2:
                missing.append(key)
    assert not missing, missing


def test_items_of_a_tuple_argument_offer_the_options():
    s = _s()
    for code in ['cugTest("transitivity", models=("density", "degrees"))', 'robustness(orders=["random", "degree"])']:
        sp = [x for x in spots(s, code) if x["kind"] == "choice"]
        assert len(sp) >= 2 and all('"gnp"' in x["options"] or '"pagerank"' in x["options"] for x in sp[-2:]), (code, sp)
    sp = [x for x in spots(s, 'cugTest("kstar(2)")') if x["kind"] == "choice"]
    assert sp and sp[0]["options"][:2] == ['"kstar(2)"', '"transitivity"'], sp   # a value of its own stays
    assert not [x for x in spots(s, 'x = ("a", "b")') if x["kind"] == "choice"]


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
