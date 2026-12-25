"""SIMULATED data: an invented high school friendship network, drawn by
GUESS's own simulateERGM from coefficients chosen by hand (seeded, so it's
the same every time). A stand-in for the workshop's faux.mesa.high, which is
fitted to restricted Add Health data and not shipped here; nothing was
fitted to or copied from it. Never mistake this for real data.

    cd py && .venv/bin/python ../cookbooks/data/make_school.py

highschool-SIMULATED.gdf
    200 invented students s001-s200 with node fields `grade` (7-12, fewer
    in the upper grades), `sex` (F, M) and `race` (White, Hispanic, Black,
    Asian, Other); undirected friendships. Planted, so recipes can be
    checked: the network is a draw from the ERGM
        edges -6.6, nodematch(grade) 2.4, nodematch(race) 0.9,
        nodematch(sex) 0.5, gwesp(0.5) 0.9
    (BETA below), started from no ties and run twice through simulateERGM's
    burn-in. Fitting the same model to the file gives roughly these numbers
    back.
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "py"))

GRADES = {7: 46, 8: 40, 9: 36, 10: 30, 11: 26, 12: 22}
RACES = {"White": 0.45, "Hispanic": 0.30, "Black": 0.12, "Asian": 0.08, "Other": 0.05}
MODEL = "edges + nodematch(grade) + nodematch(race) + nodematch(sex) + gwesp(0.5)"
BETA = [-6.6, 2.4, 0.9, 0.5, 0.9]


def main():
    rng = np.random.default_rng(12)
    from guess import Session
    s = Session(lambda m: print(m.get("text", "")) if m.get("type") == "error" else None)
    g = s.graph
    assert s.run("addNodeField('grade', INT, None); addNodeField('sex', VARCHAR, None); "
                 "addNodeField('race', VARCHAR, None)")
    grades = [gr for gr, k in GRADES.items() for _ in range(k)]
    races = rng.choice(list(RACES), size=len(grades), p=list(RACES.values()))
    sexes = rng.choice(["F", "M"], size=len(grades))
    for k, gr in enumerate(grades):
        n = g.addNode(f"s{k + 1:03d}")
        n.grade, n.race, n.sex = gr, str(races[k]), str(sexes[k])
    for seed in (1, 2):         # the second run starts where the first ended: a longer burn-in
        assert s.run(f"simulateERGM({MODEL!r}, coef={BETA}, seed={seed})")
    assert s.run("frLayout()")
    out = HERE / "highschool-SIMULATED.gdf"
    assert s.run(f"exportGDF({str(out)!r})")
    print(f"  {out.name}: {len(g.nodes)} students, {len(g.edges)} friendships")


if __name__ == "__main__":
    main()
