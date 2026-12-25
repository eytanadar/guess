import os
import tempfile

import pytest

from guess import Session


def _cliques(directed=False):
    """Four 6-cliques joined in a ring by one edge each."""
    s = Session(lambda m: None)
    lines = ["nodedef> name VARCHAR, block INT"] + [f"v{i},{i // 6}" for i in range(24)]
    lines.append("edgedef> node1 VARCHAR, node2 VARCHAR" + (", directed BOOLEAN" if directed else ""))
    d = ",true" if directed else ""
    for b in range(4):
        for i in range(6):
            for j in range(i + 1, 6):
                lines.append(f"v{6 * b + i},v{6 * b + j}{d}")
        lines.append(f"v{6 * b},v{(6 * b + 6) % 24}{d}")
    p = os.path.join(tempfile.mkdtemp(), "c.gdf")
    open(p, "w").write("\n".join(lines))
    assert s.run(f'makeFromGDF({p!r})')
    return s


def _same_groups(s, field):
    ns = s.graph._nodes_list()
    return all((a.block == b.block) == (getattr(a, field) == getattr(b, field)) for a in ns for b in ns)


@pytest.mark.parametrize("directed", [False, True])
def test_factions_finds_planted_cliques(directed):
    s = _cliques(directed)
    assert s.run("r = factions(4)")
    assert _same_groups(s, "faction") and len(s.ns["r"]) == 4


def test_factions_checks_count():
    s = _cliques()
    assert not s.run("factions(1)")


def test_crowds_finds_planted_cliques():
    s = _cliques()
    assert s.run("crowds()")
    assert _same_groups(s, "crowd")
