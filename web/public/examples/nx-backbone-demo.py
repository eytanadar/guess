# Demo: backbones from nx-backbone (Keegan; BSD-3-Clause, pip install nx-backbone) inside GUESS.
# nx-backbone scores a networkx graph's edges; toNetworkX() hands it the graph and setField()
# brings each score back as an edge field, so colour, filters, undo and export all work on it.
# In the browser the first run installs the package (and scipy) and asks you to run it again.
try:
    import nx_backbone as nb
except ImportError:
    nb = None
    installPackage("nx-backbone")
    print("installing nx-backbone: run this script again once the note says it is ready")

def score(fn, attr, field):
    """Run an nx-backbone method on the graph and keep its score as an edge field."""
    H = fn(toNetworkX())
    setField({(u, v): d[attr] for u, v, d in H.edges(data=True)}, field)

if nb is not None:
    makeSample("lesmis")                 # who appears with whom in Les Miserables, weighted by scenes

    # 1. The disparity filter: GUESS's bestBackbone has it too; the p-values agree
    score(nb.disparity_filter, "disparity_pvalue", "disparity_p")
    bestBackbone(methods=["disparity"], alpha=0.05, apply=false)
    print("disparity, p < 0.05: nx-backbone keeps %d edges, GUESS %d"
          % (len(disparity_p < 0.05), len(pvalue_disparity < 0.05)))

    # 2. Methods GUESS doesn't have: the high-salience skeleton (Grady et al. 2012)
    #    and the Polya urn filter (Marcaccioli & Livan 2019)
    score(nb.high_salience_skeleton, "salience", "salience")
    score(nb.polya_filter, "polya_pvalue", "polya_p")

    # 3. Show the skeleton: every edge greyed, the salient ones (on most shortest-path trees) in red
    g.edges.color = lightgray
    (salience > 0.5).color = red
    salience >> width(1, 6)
    print("high-salience skeleton: %d of %d edges are on most shortest-path trees" % (len(salience > 0.5), len(g.edges)))

    # 4. Compare the backbones side by side: which characters keep their ties under each method?
    for method, kept in [("disparity", disparity_p < 0.05), ("polya", polya_p < 0.05), ("salience", salience > 0.5)]:
        nodes = set(e.node1 for e in kept) | set(e.node2 for e in kept)
        print("%-10s %3d edges, %2d characters" % (method, len(kept), len(nodes)))

    # Hide everything outside the Polya backbone (showAll() brings it back):
    # (polya_p >= 0.05).visible = false
