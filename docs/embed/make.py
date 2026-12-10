"""Build the embedding example: docs/embed/index.html plus the data GUESS writes
for it (lesmis.json and guess-view.js), into docs/manual/build/embed/.

    py/.venv/bin/python docs/embed/make.py

docs/manual/build.py runs this too, and web/scripts/copy-manuals.mjs deploys
the folder beside the manual (manuals/embed/).
"""
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "docs" / "manual" / "build" / "embed"
sys.path.insert(0, str(ROOT / "py"))

# The Gython that prepares the graph: communities as colours, a legend named
# after each community's best-connected character, and three saved states.
SCRIPT = """
makeFromGDF(%(data)r)
louvainClusters(seed=1)
colorize(louvain_class)
resize(totaldegree, 6, 28)
barricade = encircle(louvain_class == Enjolras.louvain_class, "hull")
barricade.label = "At the barricade"
(totaldegree >= 15).labelvisible = true
lg = Legend()
for c in sorted(set(louvain_class.values()), key=lambda c: -len(louvain_class == c)):
    lead = max(louvain_class == c, key=lambda n: n.totaldegree)
    lg.add(lead, lead.name + "'s circle")
saveState("Everyone")
Valjean.visible = false
saveState("Without Valjean")
for n in sorted(g.nodes, key=lambda n: -n.totaldegree)[:5]:
    n.visible = false
saveState("Without the five busiest")
loadState("Everyone")
exportEmbed(%(out)r, title="Les Mis\\u00e9rables", states=true, sliders=["totaldegree", "weight"])
"""


def main():
    from guess import Session
    OUT.mkdir(parents=True, exist_ok=True)
    errors = []
    s = Session(lambda m: errors.append(m) if m.get("type") == "error" else None)
    code = SCRIPT % {"data": str(ROOT / "cookbooks" / "data" / "lesmis.gdf"), "out": str(OUT / "lesmis.json")}
    if not s.run(code) or errors:
        sys.exit(f"embed example failed: {errors}")
    shutil.copy(HERE / "index.html", OUT / "index.html")
    print(f"  {OUT.relative_to(ROOT)}/ (index.html, lesmis.json, guess-view.js)")


if __name__ == "__main__":
    main()
