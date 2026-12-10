"""Mermaid flowcharts: makeFromMermaid and exportMermaid."""
from guess import mermaid
from tests.test_small_batch import _s

CHART = '''---
title: demo
---
flowchart LR
    %% a comment
    Start[Begin here] --> Check{Is it?}
    Check -->|Yes| Done(Rounded)
    Check -. no .-> Store[(Database)]
    Check -- "maybe; later" --> Wait([Stadium])
    subgraph grp [Group one]
        Done & Store --> Circle((Circle))
    end
    Circle ==> Hex{{Hex}}:::hot
    Hex --- Start
    Hex --o Lean[/lean/]
    New@{ shape: diamond, label: "New syntax" } --> Start
    Spacer ~~~ Start
    style Start fill:#f9f,stroke:#333
    classDef hot fill:#f96
'''


def _graph(tmp_path, text=CHART):
    s = _s()
    f = tmp_path / "chart.mmd"
    f.write_text(text)
    assert s.run(f"makeFromMermaid({str(f)!r})")
    return s, {n._name: n for n in s.graph._nodes_list()}


def test_read_flowchart(tmp_path):
    s, n = _graph(tmp_path)
    assert n["Start"].label == "Begin here" and n["Start"].color == "255,153,255"
    assert n["Check"].shape == "diamond" and n["Store"].shape == "cylinder" and n["New"].label == "New syntax"
    assert n["Hex"].color == "255,153,102" and n["Done"].cluster == n["Store"].cluster == "Group one"
    edges = {(e._n1._name, e._n2._name): e for e in s.graph._edges_list()}
    assert edges["Check", "Done"].label == "Yes" and edges["Check", "Store"].linestyle == "dotted"
    assert edges["Check", "Wait"].label == "maybe; later" and edges["Circle", "Hex"].width == 3
    assert not edges["Hex", "Start"]._directed and edges["Hex", "Lean"].arrowhead == "circle"
    assert ("Done", "Circle") in edges and ("Store", "Circle") in edges          # & groups
    assert ("Spacer", "Start") not in edges                                       # ~~~ is invisible
    # LR: laid out left to right, and the subgraph is a labelled hull
    assert n["Start"].x < n["Check"].x < n["Done"].x
    assert [h._look["label"] for h in s.view.hulls.values()] == ["Group one"]


def test_round_trip(tmp_path):
    s, _ = _graph(tmp_path)
    out = tmp_path / "out.mmd"
    assert s.run(f"exportMermaid({str(out)!r}, direction='TB')")
    text = out.read_text()
    assert text.startswith("flowchart TB") and 'subgraph sg' in text and 'Check -->|"Yes"| Done' in text
    s2, n = _graph(tmp_path, text)
    assert len(n) == len(s.graph._nodes_list()) and n["Store"].shape == "cylinder"
    assert len(s2.graph._edges_list()) == len(s.graph._edges_list())
    # numeric groups are titled with their field
    assert s.run("louvainClusters(seed=1)")
    assert s.run(f"exportMermaid({str(out)!r}, clusters='louvain_class')")
    assert 'subgraph sg0 ["louvain_class ' in out.read_text()


def test_refuses_other_diagrams_and_detects_content():
    from guess import connectors
    try:
        mermaid.read_mermaid(_s().graph, "sequenceDiagram\n  A->>B: hi")
        raise AssertionError("should refuse")
    except Exception as e:  # noqa: BLE001
        assert "only flowcharts" in str(e)
    assert connectors.detect_format("graph TD\n  a --> b\n", ".txt") == ".mmd"
    assert connectors.detect_format("%% hi\nflowchart LR\n a-->b", "") == ".mmd"
