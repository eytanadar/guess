"""loadStatnetData: statnet's datasets fetched on request, checked, kept and read. The
network is mocked with tests/data/statnet-objects.rda (make-statnet-objects.R); set
GUESS_NET_TESTS=1 to also fetch one real file."""
import hashlib
import os
from pathlib import Path

import pytest

from guess import connectors, statnetdata
from tests.test_small_batch import _s, ev

RDA = (Path(__file__).resolve().parent / "data" / "statnet-objects.rda").read_bytes()


@pytest.fixture
def fake(monkeypatch, tmp_path):
    """A table of one fake file (the test objects), a fetch that counts, a home of its own."""
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(statnetdata, "PACKAGES", {"ergm": ("f" * 40, {
        "test.rda": (hashlib.sha256(RDA).hexdigest(), ["flo", "flo_df", "flo_nets"])})})
    calls = []

    def http(url, binary=False, **kw):
        assert binary
        calls.append(url)
        return RDA
    monkeypatch.setattr(connectors, "http", http)
    return calls


def test_fetch_then_cache(fake, tmp_path):
    s = _s()
    assert s.run("loadStatnetData('flo')"), s.rec.of("error")
    assert fake == ["https://raw.githubusercontent.com/statnet/ergm/" + "f" * 40 + "/data/test.rda"]
    assert (tmp_path / ".guess" / "statnet" / "ergm-test.rda").read_bytes() == RDA
    assert (len(s.graph._nodes), len(s.graph._edges)) == (15, 20)
    out = " ".join(m["text"] for m in s.rec.of("text"))
    assert "statnet, GPL" in out and fake[0] in out
    assert s.run("loadStatnetData('flo')") and len(fake) == 1          # kept: no second fetch
    assert s.run("loadStatnetData('flo', refresh=true)") and len(fake) == 2


def test_checksum_mismatch(fake, monkeypatch):
    monkeypatch.setitem(statnetdata.PACKAGES, "ergm", ("f" * 40, {"test.rda": ("0" * 64, ["flo"])}))
    s = _s()
    assert not s.run("loadStatnetData('flo')")
    assert "sha256" in s.rec.of("error")[-1]["summary"]
    assert not os.path.exists(statnetdata._cache_path("ergm", "test.rda"))


def test_unknown_name(fake):
    s = _s()
    assert not s.run("loadStatnetData('nope')")
    assert "flo, flo_df, flo_nets" in s.rec.of("error")[-1]["summary"] and not fake


def test_object_choice_and_table(fake):
    s = _s()
    rows = ev(s, "loadStatnetData('flo_df')").value
    assert len(rows) == 15 and rows[0]["name"] == "Acciaiuoli"


def test_list_of_networks(fake):
    s = _s()
    assert s.run("loadStatnetData('flo_nets')"), s.rec.of("error")
    g = s.graph
    assert (len(g._nodes), len(g._edges)) == (23, 30)                 # R: 15 + 8 nodes, 20 + 10 edges
    net, part, wealth = (g.node_schema[f].get for f in ("network", "part", "wealth"))
    assert {net(n) for n in g._nodes.values()} == {"whole", "first8"}
    assert part(g._nodes["first8:Acciaiuoli"]) == "first8" and part(g._nodes["whole:Acciaiuoli"]) is None
    assert wealth(g._nodes["whole:Medici"]) == 103


def test_names_cover_the_table():
    assert "faux.mesa.high" in statnetdata.names() and statnetdata.find("newcomb", "ergm.rank")[0] == "ergm.rank"


@pytest.mark.skipif(os.environ.get("GUESS_NET_TESTS") != "1", reason="fetches from GitHub; GUESS_NET_TESTS=1")
def test_real_fetch(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    s = _s()
    assert s.run("loadStatnetData('faux.mesa.high')"), s.rec.of("error")
    assert (len(s.graph._nodes), len(s.graph._edges)) == (205, 203)    # R's numbers
