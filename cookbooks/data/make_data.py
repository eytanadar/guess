"""Regenerate the cookbook datasets that come from networkx's bundled copies
of classic, freely available networks. Each is written through GUESS itself
(fromNetworkX + exportGDF), so the files are known to load.

    cd py && .venv/bin/python ../cookbooks/data/make_data.py

Sources and licenses are in cookbooks/data/README.md.
"""
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "py"))
import networkx as nx  # noqa: E402
from guess import Session  # noqa: E402


def ident(s):
    """A node name GUESS can bind as a variable: letters, digits, underscore."""
    s = re.sub(r"[^0-9A-Za-z_]+", "_", str(s)).strip("_")
    return s if s and not s[0].isdigit() else "n" + s


def relabel(G, name):
    """Rename nodes to identifiers; the original goes in `label`."""
    mapping = {v: name(v) for v in G}
    assert len(set(mapping.values())) == len(mapping), "names collide"
    H = nx.relabel_nodes(G, mapping)
    for old, new in mapping.items():
        H.nodes[new].setdefault("label", str(old))
    return H


# Zachary (1977): each member's faction, -2 (strongly Mr Hi's) to 2 (strongly the officers'), 0 neutral
KARATE_FACTION = [-2, -2, -2, -2, -2, -2, -2, -2, 1, 0, -2, -2, -1, -1, 2, 1, 0, -1, 0, -1, 2, -1, 2, 1, 1,
                  2, 2, 2, 2, 2, 2, 2, 2, 2]
# Breiger and Pattison (1986): wealth in thousands of lira, about 1427
FLORENTINE_WEALTH = dict(Acciaiuoli=10, Albizzi=36, Barbadori=55, Bischeri=44, Castellani=20, Ginori=32,
                         Guadagni=8, Lamberteschi=42, Medici=103, Pazzi=48, Peruzzi=49, Pucci=3, Ridolfi=27,
                         Salviati=10, Strozzi=146, Tornabuoni=48)


def karate():
    G = nx.karate_club_graph()
    H = relabel(G, lambda v: f"m{v + 1}")
    for v in H:
        i = int(v[1:])
        H.nodes[v]["label"] = v[1:]
        H.nodes[v]["club"] = "Mr Hi" if H.nodes[v]["club"] == "Mr. Hi" else "Officer"
        H.nodes[v]["factionid"] = KARATE_FACTION[i - 1]
        H.nodes[v]["role"] = {1: "instructor", 34: "president"}.get(i, "member")
    return H


def florentine():
    H = relabel(nx.florentine_families_graph(), ident)
    for v in H:
        H.nodes[v]["wealth"] = FLORENTINE_WEALTH[v]
    return H


def southern_women():
    G = nx.davis_southern_women_graph()
    H = relabel(G, lambda v: ident(v.split()[0]) if G.nodes[v]["bipartite"] == 0 else v)
    for v in H:
        b = H.nodes[v].pop("bipartite")
        H.nodes[v]["kind"] = "woman" if b == 0 else "event"
    return H


def lesmis():
    return relabel(nx.les_miserables_graph(), ident)


DATASETS = {"karate": karate, "florentine": florentine,
            "southern-women": southern_women, "lesmis": lesmis}


def main(names):
    s = Session(lambda m: print(m.get("text", "").rstrip()) if m.get("type") == "error" else None)
    for name in names or DATASETS:
        G = DATASETS[name]()
        s.ns["__G__"] = G
        assert s.run("fromNetworkX(__G__)"), name
        out = HERE / f"{name}.gdf"
        assert s.run(f"exportGDF({str(out)!r})"), name
        print(f"  {out.relative_to(ROOT)}: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")


if __name__ == "__main__":
    os.chdir(HERE)
    main(sys.argv[1:])
