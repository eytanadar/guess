"""makeFromMathGenealogy: Mathematics Genealogy Project trees via Geneagrapher's backend (faked here)."""
import json
import sys
from pathlib import Path

import pytest

from guess import connectors
from tests.test_gython import ev, s  # noqa: F401  (fixture)

FILE = Path(__file__).resolve().parents[2] / "cookbooks" / "data" / "gauss-genealogy.json"
PAYLOAD = json.loads(FILE.read_text(encoding="utf-8"))


def texts(s):
    return "".join(m["text"] for m in s.rec.of("text"))


def test_file_loads_offline(s):
    assert s.run(f"makeFromMathGenealogy({str(FILE)!r})"), s.rec.of("error")
    assert "4 people, 3 advisor links; data: Mathematics Genealogy Project via Geneagrapher" in texts(s)
    assert len(s.graph._nodes) == 4 and len(s.graph._edges) == 3
    assert ev(s, "g.nodes['18231'].label") == "Carl Friedrich Gauß"
    n = s.graph._nodes["18231"]
    assert (n.mgp_id, n.year, n.start, n.institution) == (18231, 1799, True, "Universität Helmstedt")
    assert s.graph._nodes["127710"].year is None and not s.graph._nodes["18230"].start
    pairs = {(e.getNode1()._name, e.getNode2()._name) for e in s.graph._edges_list()}
    assert pairs == {("18230", "18231"), ("66476", "18230"), ("127710", "18230")}     # advisor -> student
    assert s.graph._nodes["66476"].y < s.graph._nodes["18231"].y != s.graph._nodes["18230"].y   # layered


def test_fetch_request_truncated_and_errors(s, monkeypatch):
    sent = []

    def fake(request):
        sent.append(request)
        return dict(PAYLOAD, status="truncated", start_nodes=[r["recordId"] for r in request["startNodes"]])
    monkeypatch.setattr(connectors, "_genealogy_fetch", fake)
    monkeypatch.setattr(sys, "platform", "darwin")
    assert s.run("makeFromMathGenealogy([18231, '18230'], descendants=true)"), s.rec.of("error")
    assert sent[-1] == {"kind": "build-graph", "options": {"reportingCallback": True}, "startNodes": [
        {"recordId": 18231, "getAdvisors": True, "getDescendants": True},
        {"recordId": 18230, "getAdvisors": True, "getDescendants": True}]}
    assert "(truncated)" in texts(s) and "warning: the tree is truncated" in texts(s)
    assert ev(s, "len(start == true)") == 2
    assert not s.run("makeFromMathGenealogy(999999999)")                 # not in the reply
    assert "no Mathematics Genealogy Project record 999999999" in s.rec.of("error")[-1]["text"]
    assert not s.run("makeFromMathGenealogy([])")
    with pytest.raises(connectors.GuessError, match="server failed"):
        connectors.genealogy_reply({"kind": "error", "payload": "boom"})


def test_without_websockets_says_load_a_file(s, monkeypatch):
    monkeypatch.setitem(sys.modules, "websockets.sync.client", None)
    monkeypatch.setattr(sys, "platform", "darwin")
    assert not s.run("makeFromMathGenealogy(18231)")
    assert "geneagrapher -f json" in s.rec.of("error")[-1]["text"]


def test_browser_asks_the_page_then_builds_and_saves(s, monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "platform", "emscripten")
    monkeypatch.chdir(tmp_path)
    assert s.run("makeFromMathGenealogy(18231)"), s.rec.of("error")
    msg = s.rec.of("genealogy")[-1]
    assert msg["url"] == connectors.GENEALOGY_URL and msg["request"]["startNodes"][0]["recordId"] == 18231
    connectors.genealogy_loaded(s, json.dumps({"kind": "graph", "payload": PAYLOAD}))
    assert len(s.graph._nodes) == 4 and (tmp_path / "mgp-18231.json").exists()
    assert "makeFromMathGenealogy('mgp-18231.json')" in texts(s)
    assert s.run("makeFromMathGenealogy('mgp-18231.json')") and len(s.graph._edges) == 3
    connectors.genealogy_loaded(s, json.dumps({"kind": "error", "payload": "no such record"}))
    assert "server failed" in s.rec.of("error")[-1]["text"]


def test_fetch_names_guess_and_waits_past_progress(monkeypatch):
    """The websocket client: GUESS's user agent (the backend's author asks for one), progress skipped."""
    import types
    seen = {}

    class WS:
        replies = [{"kind": "progress", "payload": {"queued": 1, "fetching": 0, "done": 0}}, {"kind": "graph", "payload": PAYLOAD}]

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def send(self, text):
            seen["sent"] = json.loads(text)

        def recv(self, timeout=None):
            return json.dumps(self.replies.pop(0))

    def connect(url, **kw):
        seen.update(url=url, **kw)
        return WS()
    client = types.ModuleType("websockets.sync.client")
    client.connect = connect
    exc = types.ModuleType("websockets.exceptions")
    exc.WebSocketException = type("WebSocketException", (Exception,), {})
    monkeypatch.setitem(sys.modules, "websockets.sync.client", client)
    monkeypatch.setitem(sys.modules, "websockets.exceptions", exc)
    assert connectors._genealogy_fetch({"kind": "build-graph"}) == PAYLOAD
    assert seen["url"] == connectors.GENEALOGY_URL and seen["sent"] == {"kind": "build-graph"}
    assert seen["user_agent_header"].startswith("Python/") and "GUESS/2.0 (+https://cond.org/guess)" in seen["user_agent_header"]
