"""SIMULATED data for the relational event recipe (seeded, so it's the same
every time). The people and their emails are invented; never mistake this for
real data.

    cd py && .venv/bin/python ../cookbooks/data/make_emails.py

emails-SIMULATED.gdf
    30 people in three teams (node field `team`: Ops, Sales, Labs). Each
    directed edge a -> b is one email, at edge field `day` (a number of days,
    with fractions for the time of day, over about 40 working days). Several
    edges can join the same pair. Planted, so the recipe can be checked: the
    sender and receiver of each email are drawn with odds
    exp(0.8 inertia + 1.0 reciprocity + 0.3 transitivity + 1.2 same team),
    where inertia, reciprocity and transitivity are log(1 + count) over the
    emails before it (a has emailed b; b has emailed a; a has emailed someone
    who emailed b). Busy senders and popular receivers have no planted effect.
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "py"))

TEAMS = ["Ops", "Sales", "Labs"]
BETA = {"inertia": 0.8, "reciprocity": 1.0, "transitivity": 0.3, "same team": 1.2}


def emails(rng, n=30, count=1200):
    team = np.arange(n) // (n // len(TEAMS))
    same = (team[:, None] == team[None, :]).astype(float)
    C = np.zeros((n, n))
    off = ~np.eye(n, dtype=bool)
    pairs = np.argwhere(off)
    out, t = [], 0.0
    for _ in range(count):
        B = (C > 0).astype(float)
        T = B @ B
        np.fill_diagonal(T, 0)
        u = (BETA["inertia"] * np.log1p(C) + BETA["reciprocity"] * np.log1p(C.T)
             + BETA["transitivity"] * np.log1p(T) + BETA["same team"] * same)[off]
        p = np.exp(u - u.max())
        i, j = pairs[rng.choice(len(p), p=p / p.sum())]
        C[i, j] += 1
        t += rng.exponential(40 / count)
        out.append((int(i), int(j), round(t, 4)))
    return team, out


def main():
    rng = np.random.default_rng(5)
    team, ev = emails(rng)
    from guess import Session
    s = Session(lambda m: print(m.get("text", "")) if m.get("type") == "error" else None)
    g = s.graph
    s.run("addNodeField('team', VARCHAR, None); addEdgeField('day', DOUBLE, None)")
    names = [f"p{i + 1:02d}" for i in range(len(team))]
    for k, name in enumerate(names):
        g.addNode(name).team = TEAMS[team[k]]
    for i, j, t in ev:
        g.addDirectedEdge(g.getNodeByName(names[i]), g.getNodeByName(names[j])).day = t
    s.run("frLayout()")
    out = HERE / "emails-SIMULATED.gdf"
    assert s.run(f"exportGDF({str(out)!r})")
    print(f"  {out.name}: {len(g.nodes)} people, {len(g.edges)} emails")


if __name__ == "__main__":
    main()
