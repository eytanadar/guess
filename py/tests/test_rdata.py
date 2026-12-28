"""makeFromRData: R's saved data read without R (the serialization format of "R
Internals"). tests/data/statnet-objects.rda was written by R 4 (network 1.20,
networkDynamic 0.12) from cookbooks/data/florentine.gdf and sampson.gdf by
tests/data/make-statnet-objects.R; the numbers below are R's."""

import gzip
import lzma
from pathlib import Path

import pytest

from guess import rdata
from guess.model import GuessError
from tests.test_small_batch import _s, ev

RDA = Path(__file__).resolve().parent / "data" / "statnet-objects.rda"


def test_unserialize_lists_the_objects():
    objs = rdata.unserialize(RDA.read_bytes())
    assert {k: rdata.what(v) for k, v in objs.items()} == {
        "flo": "network (15 nodes)", "flo_m": "15 x 15 double matrix", "flo_df": "data frame (3 columns)",
        "samp": "networkDynamic (18 nodes)", "flo_nets": "list of 2 networks"}
    raw = gzip.decompress(RDA.read_bytes())                # the same stream packed with xz
    assert set(rdata.unserialize(lzma.compress(raw))) == set(objs)
    with pytest.raises(GuessError, match="not an R data file"):
        rdata.unserialize(b"hello")


def test_network_with_attributes():
    s = _s()
    assert s.run(f"makeFromRData({str(RDA)!r})"), s.rec.of("error")      # the first network: flo
    g = s.graph
    assert (len(g._nodes), len(g._edges)) == (15, 20)
    assert ev(s, "Medici.wealth") == 103 and not any(e._directed for e in g._edges_list())
    assert len(g._nodes["Medici"]._inc) == 6


def test_matrix_and_data_frame():
    s = _s()
    assert s.run(f"makeFromRData({str(RDA)!r}, 'flo_m')"), s.rec.of("error")
    assert (len(s.graph._nodes), len(s.graph._edges)) == (15, 20)
    rows = ev(s, f"makeFromRData({str(RDA)!r}, 'flo_df')")
    assert len(rows) == 15 and rows[0] == {"name": "Acciaiuoli", "wealth": 10, "rich": "no"}   # works as the list
    assert len(s.graph._nodes) == 15                    # a table leaves the graph alone
    assert not s.run(f"makeFromRData({str(RDA)!r}, 'nope')")


def test_network_dynamic_spells_and_timed_values():
    s = _s()
    assert s.run(f"makeFromRData({str(RDA)!r}, 'samp')"), s.rec.of("error")
    assert (len(s.graph._nodes), len(s.graph._edges)) == (18, 88)
    assert len(ev(s, "spellTable()").value) == 93           # R: nrow(as.data.frame(samp))
    names = [v._name for v in s.graph._nodes_list()][:5]
    assert names == ["John Bosco", "Gregory", "Basil", "Peter", "Bonaventure"]
    # R: get.vertex.attribute.active(samp, "nominated", at=2) and (onset=1, terminus=4, rule="latest")
    assert ev(s, "[getTimed(v, 'nominated', 2) for v in g.nodes][:5]") == [3, 4, 3, 3, 3]
    assert s.run("makeSnapshots(step=3, window=3, rule='latest', start=1, end=4)"), s.rec.of("error")
    assert ev(s, "[v.nominated for v in g.nodes][:5]") == [3, 3, 4, 3, 3]
    # R: network.edgecount(network.extract(samp, at=k)) is 55, 57, 56
    assert s.run("makeSnapshots(step=1)"), s.rec.of("error")
    assert [len(s.graph.state_lookup(k).shown_edges()) for k in (1, 2, 3)] == [55, 57, 56]


def test_opened_by_extension():
    s = _s()
    assert s.run(f"makeFromFile({str(RDA)!r})"), s.rec.of("error")
    assert len(s.graph._nodes) == 15


IG = Path(__file__).resolve().parent / "data" / "igraph-objects.rda"     # make-igraph-objects.R


def test_igraph_objects():
    # R: vcount(zach), ecount(zach), sum(E(zach)$weight) are 34, 78, 156; cycle has 4 directed edges
    s = _s()
    assert s.run(f"makeFromRData({str(IG)!r})"), s.rec.of("error")      # the first network: zach
    g = s.graph
    assert (len(g._nodes), len(g._edges)) == (34, 78) and not any(e._directed for e in g._edges_list())
    assert sum(e.weight for e in g._edges_list()) == 156
    assert ev(s, "v1.club") == " A" and ev(s, "v5.club") is None and ev(s, "v34.score") == 17
    assert s.run(f"makeFromRData({str(IG)!r}, 'cycle')"), s.rec.of("error")
    assert len(g._edges) == 4 and all(e._directed for e in g._edges_list())


def test_matrix_directed_option():
    # R: ecount(graph_from_adjacency_matrix(asym, "max", weighted=TRUE)) is 3 (weights 1 1 2);
    # with "directed" 4
    s = _s()
    assert s.run(f"makeFromRData({str(IG)!r}, 'asym')"), s.rec.of("error")
    assert len(s.graph._edges) == 4 and all(e._directed for e in s.graph._edges_list())
    assert s.run(f"makeFromRData({str(IG)!r}, 'asym', directed=false)"), s.rec.of("error")
    assert sorted(e.weight for e in s.graph._edges_list()) == [1, 1, 2]
    assert not any(e._directed for e in s.graph._edges_list())


def test_igraph_graphml_names_spaces_and_na():
    s = _s()
    f = IG.parent / "igraph-zachary.graphml"
    assert s.run(f"makeFromGraphML({str(f)!r})"), s.rec.of("error")
    g = s.graph
    assert (len(g._nodes), len(g._edges)) == (34, 78) and "name_" not in g.node_schema
    assert ev(s, "v1.club") == " A" and ev(s, "v5.club") is None and ev(s, "v2.score") == 1
