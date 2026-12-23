"""SIMULATED data for the adoption recipes (seeded, so it's the same every
time). The clinicians and the new treatment are invented; the setup follows
the classic medical-innovation studies (doctors asked whom they turn to for
advice, and when they first prescribed a new drug), but never mistake this for
real data.

    cd py && .venv/bin/python ../cookbooks/data/make_adoption.py

clinicians-SIMULATED.gdf
    120 clinicians in four towns. A directed edge a -> b: a names b as
    someone they turn to for advice (two to four names each, mostly in their
    own town; a few colleagues are named far more often). Node fields: town,
    adopted (the month, 1-18, a clinician first prescribed the treatment;
    empty: not by month 18). Planted, so recipes can be checked: four
    clinicians took it up on their own in months 1-2 (c007 and c088,
    much-named advisers, and c045 and c112, named by few); after that a
    clinician's chance of starting in a month is 0.5% plus 30% of the share of
    the colleagues they name who had already started.
"""
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "py"))

TOWNS = ["Ashby", "Brook", "Calder", "Dunmore"]
FIRST = {"c007": 1, "c088": 1, "c045": 2, "c112": 2}
ADVISERS = {"c007", "c088", "c031", "c064"}          # named far more often


def network(rng):
    ids = [f"c{i:03d}" for i in range(1, 121)]
    town = {c: TOWNS[(int(c[1:]) - 1) // 30] for c in ids}
    pull = {c: 8.0 if c in ADVISERS else rng.lognormvariate(0, 0.5) for c in ids}
    names = {}
    for a in ids:
        pool = [b for b in ids if b != a and (town[b] == town[a] or rng.random() < 0.04)]
        k = rng.randint(2, 4)
        chosen = set()
        while len(chosen) < k:
            chosen.add(rng.choices(pool, [pull[b] for b in pool])[0])
        names[a] = sorted(chosen)
    return ids, town, names


def diffuse(rng, ids, names, months=18):
    adopted = dict(FIRST)
    for t in range(3, months + 1):
        start = [c for c in ids if c not in adopted
                 and rng.random() < 0.005 + 0.3 * sum(b in adopted for b in names[c]) / len(names[c])]
        for c in start:                     # decided on last month's state, so same-month starts don't chain
            adopted[c] = t
    return adopted


def main():
    rng = random.Random(11)
    ids, town, names = network(rng)
    adopted = diffuse(rng, ids, names)
    from guess import Session
    s = Session(lambda m: print(m.get("text", "")) if m.get("type") == "error" else None)
    g = s.graph
    s.run("addNodeField('town', VARCHAR, None); addNodeField('adopted', INTEGER, None)")
    for c in ids:
        n = g.addNode(c)
        n.town = town[c]
        n.adopted = adopted.get(c)
    for a in ids:
        for b in names[a]:
            g.addDirectedEdge(g.getNodeByName(a), g.getNodeByName(b))
    s.run("forceAtlas2Layout()" if "forceAtlas2Layout" in s.ns else "frLayout()")
    s.run('g.edges.color = "205,205,205"; g.edges.width = 1.0')
    out = HERE / "clinicians-SIMULATED.gdf"
    assert s.run(f"exportGDF({str(out)!r})")
    print(f"  {out.name}: {len(g.nodes)} clinicians, {len(g.edges)} advice ties, {len(adopted)} adopted by month 18")


if __name__ == "__main__":
    main()
