"""SIMULATED street grid and traffic crashes (seeded, so it's the same every
time). The town and its crashes are invented; never mistake this for real data.

    cd py && .venv/bin/python ../cookbooks/data/make_streets.py

streets-SIMULATED.gdf
    a 12 x 12 grid of blocks, 100 m apart (x and y in metres, slightly
    jittered), with a few streets missing (dead ends and cul-de-sacs) and a
    diagonal avenue. Node `kind`: junction. Edge `street` names the street.
crashes-SIMULATED.csv
    150 crashes (id, x, y): 60 spread at random along the streets, the rest
    bunched within about 60 m of three dangerous junctions (recorded in
    `hotspot`: the junction's name, or "none").
"""
import csv
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "py"))
K, STEP = 12, 100.0
HOT = {"j3_4": 35, "j8_8": 30, "j9_2": 25}     # junction: crashes near it


def main():
    from guess import Session
    rng = random.Random(7)
    s = Session(lambda m: print(m.get("text", "")) if m.get("type") == "error" else None)
    g = s.graph
    s.run("addNodeField('kind', VARCHAR, None); addEdgeField('street', VARCHAR, None)")
    pos = {}
    for i in range(K):
        for j in range(K):
            n = f"j{i}_{j}"
            pos[n] = (round(i * STEP + rng.uniform(-8, 8), 1), round(j * STEP + rng.uniform(-8, 8), 1))
            s.run(f"addNode({n!r}); {n}.x = {pos[n][0]}; {n}.y = {pos[n][1]}; {n}.kind = 'junction'")
    edges = []
    for i in range(K):
        for j in range(K):
            if i + 1 < K:
                edges.append((f"j{i}_{j}", f"j{i + 1}_{j}", f"Row {j} St"))
            if j + 1 < K:
                edges.append((f"j{i}_{j}", f"j{i}_{j + 1}", f"Col {i} Ave"))
    for i in range(K - 1):
        edges.append((f"j{i}_{i}", f"j{i + 1}_{i + 1}", "Diagonal Ave"))
    rng.shuffle(edges)
    gone = set(map(tuple, edges[:14]))           # missing blocks: parks, rail lines, cul-de-sacs
    for a, b, name in edges:
        if (a, b, name) not in gone:
            s.run(f"e = addEdge({a}, {b}); e.street = {name!r}")
    s.run('g.edges.color = "190,190,190"; g.edges.width = 2.0; g.nodes.width = 6; g.nodes.height = 6')
    out = HERE / "streets-SIMULATED.gdf"
    assert s.run(f"exportGDF({str(out)!r})")
    print(f"  {out.name}: {len(g.nodes)} junctions, {len(g.edges)} street segments")

    segs = [((e._n1.x, e._n1.y), (e._n2.x, e._n2.y)) for e in g._edges_list()]
    lens = [((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5 for (ax, ay), (bx, by) in segs]
    rows = []

    def on(seg, f):
        (ax, ay), (bx, by) = seg
        return round(ax + f * (bx - ax), 1), round(ay + f * (by - ay), 1)

    for _ in range(60):
        rows.append((*on(rng.choices(segs, weights=lens)[0], rng.random()), "none"))
    for hub, count in HOT.items():
        near = [seg for seg, e in zip(segs, g._edges_list()) if hub in (e._n1.name, e._n2.name)]
        for _ in range(count):
            seg = rng.choice(near)
            L = lens[segs.index(seg)]
            f = min(rng.expovariate(1 / 25) / L, 1.0)    # most within 25 m, a few out to 60+
            at_start = g.getNodeByName(hub).x == seg[0][0] and g.getNodeByName(hub).y == seg[0][1]
            rows.append((*on(seg, f if at_start else 1 - f), hub))
    rng.shuffle(rows)
    out = HERE / "crashes-SIMULATED.csv"
    with open(out, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "x", "y", "hotspot"])
        for k, r in enumerate(rows, 1):
            w.writerow([k, *r])
    print(f"  {out.name}: {len(rows)} crashes")


if __name__ == "__main__":
    main()
