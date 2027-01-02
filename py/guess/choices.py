"""The alternatives a command's text parameters accept, for completion and the
last cell's live-value lists (Session.choices: "func.param" -> values, or a
function giving them). Modules may register their own too (scales, multiedges);
this table holds the rest, so one test (test_choices) can check that every
parameter with fixed options offers them.
"""
from .model import NODE
from .relevents import ENDO

TRANSFORMS = ["linear", "log", "sqrt", "rank"]
OVERLAP = ["prism", "true", "false", "scale", "compress", "vpsc", "ortho", "voronoi"]
LINK_METHODS = ["adamic_adar", "jaccard", "common", "resource"]
LINE = ["solid", "dashed", "dotted"]
EPIDEMIC = ["SI", "SIR", "SIS", "SIRS", "SEIR", "cascade", "threshold"]

FIXED = {
    "addNodeField.type": ["VARCHAR", "INTEGER", "DOUBLE", "BOOLEAN", "LIST"],
    "addEdgeField.type": ["VARCHAR", "INTEGER", "DOUBLE", "BOOLEAN", "LIST"],
    "bestLayout.weights": None,                       # filled from layoutquality.METRICS below
    "bundleEdges.method": ["mingle", "fdeb", "path"],
    "isConnected.mode": ["weak", "strong"],
    "centralization.normalize": ["freeman", "igraph", "sna"],
    "makeConfigurationModel.method": ["stubs", "simple", "connected"],
    "collapseMotifs.kind": ["fan", "connector", "clique"],
    "findMotifs.kind": ["fan", "connector", "clique"],
    "colorGraph.strategy": ["DSATUR", "largest_first", "smallest_last", "random_sequential"],
    "colorize.transform": TRANSFORMS,
    "colorNames.mode": ["default", "r"],
    **{f"{ch}.transform": TRANSFORMS for ch in ("color", "size", "labelsize", "shape", "labelzoom", "minzoom", "maxzoom")},   # x >> color(transform=…)
    "binning": ["quantile", "equal", "log", "jenks", "stddev", "headtail", "pretty"],   # x >> color(bins=5, binning=…)
    "resize.transform": TRANSFORMS,
    "labelSizeBy.transform": TRANSFORMS,
    "zoomLimitBy.transform": TRANSFORMS,
    "zoomLimitBy.limit": ["labelzoom", "minzoom", "maxzoom"],
    "hiveLayout.transform": ["rank", "linear", "log"],
    "graphDistance.method": ["jaccard", "degree", "dmeasure", "netsimile", "portrait", "him", "deltacon"],
    "compareClusters.method": ["nmi", "ami", "ari", "rand", "vi", "nvi", "zrand", "overlap", "onmi", "omega"],
    "directedEdges.style": ["taper", "fade", "arrow"],
    "drawLine.style": LINE,
    "drawRect.style": LINE,
    "drawCircle.style": LINE,
    "drawText.anchor": ["start", "middle", "end"],
    "drlLayout.preset": ["default", "coarsen", "coarsest", "refine", "final"],
    "elkLayout.algorithm": ["layered", "mrtree", "radial", "stress", "force", "disco", "box", "rectpacking", "random"],
    "elkLayout.direction": ["DOWN", "RIGHT", "LEFT", "UP"],
    "exportPNG.legends": ["right", "left", "top", "bottom", "inside"],
    "exportJPG.legends": ["right", "left", "top", "bottom", "inside"],
    "exportSVG.legends": ["right", "left", "top", "bottom", "inside"],
    "exportPDF.legends": ["right", "left", "top", "bottom", "inside"],
    "exportGIF.legends": ["right", "left", "top", "bottom", "inside"],
    "exportPS.legends": ["right", "left", "top", "bottom", "inside"],
    "exportEPS.legends": ["right", "left", "top", "bottom", "inside"],
    "figure.legends": ["right", "left", "top", "bottom", "inside"],
    "figure.units": ["in", "cm", "mm", "pt", "px"],
    "figure.background": ["white", "none"],
    "printFigure.legends": ["inside", "right", "left", "top", "bottom"],
    "printFigure.background": ["white"],
    "encircle.shape": ["hull", "box", "roundbox", "ellipse", "blob", "bubble", "map", "line"],
    "encircleBy.shape": ["hull", "box", "roundbox", "ellipse", "blob", "bubble", "map", "line"],
    "ergm.estimate": ["MLE", "MPLE"],
    "ergm.constraints": ["edges", "degrees", "bd(maxout=3)", "blockdiag(field)", "blocks(field, levels2=[[a, b]])",
                         "fixallbut(x)", "Dyads(fix=nodematch(field))", "Dyads(vary=nodematch(field))",
                         "egocentric(field)", "observed"],
    "simulateERGM.constraints": ["edges", "degrees", "bd(maxout=3)", "blockdiag(field)", "fixallbut(x)",
                                 "Dyads(fix=nodematch(field))", "observed"],
    "ergm.init": ["MPLE", "CD"],
    "ergm.engine": ["auto", "python", "kernel"],
    "ergmm.engine": ["auto", "python", "kernel"],
    "ergmGOF.engine": ["auto", "python", "kernel"],
    "simulateERGM.engine": ["auto", "python", "kernel"],
    "saom.engine": ["auto", "python", "kernel"],
    "saom.method": ["mom", "ml", "bayes"],
    "simulateSAOM.engine": ["auto", "python", "kernel"],
    "saomGOF.engine": ["auto", "python", "kernel"],
    "saomGOF.stats": ["indegree", "outdegree", "distance", "triads", "behaviour"],
    "ergm.reference": ["Poisson", "Binomial(3)", "Geometric", "DiscUnif(0, 3)", "CompleteOrder"],
    "simulateERGM.reference": ["Poisson", "Binomial(3)", "Geometric", "DiscUnif(0, 3)", "CompleteOrder"],
    "ergmm.family": ["Bernoulli", "binomial", "Poisson", "normal"],
    "fisheyeLens.mode": ["polar", "cartesian"],
    "blockmodel.model": ["structural", "regular"],
    "keyPlayers.goal": ["reach", "fragment", "closeness", "intercentrality"],
    "pairwiseStability.model": ["connections", "coauthor", "rnd"],
    "oneSidedLinks.flow": ["two-way", "one-way"],
    "myersonValue.value": ["pairs", "size"],
    "publicGoodsEquilibrium.method": ["specialized", "dynamics"],
    "publicGoodsEquilibrium.order": ["degree", "random"],
    "evolveGame.rule": ["fermi", "imitate", "best", "logit"],
    "evolveGame.payoff": ["sum", "mean"],
    "evolveGame.sync": ["random"],
    "reachCentrality.mode": ["out", "in", "both"],
    "egoStats.mode": ["both", "out", "in"],
    "kCloseness.mode": ["out", "in", "both"],
    "gilSchmidt.mode": ["out", "in"],
    "opinionInfluence.mode": ["in", "out", "both"],
    "changePoints.method": ["cusum", "shewhart"],
    "composeNetworks.weight": ["count", "binary"],
    "localCommunity.motif": ["triangle"],
    "sampleGraph.method": ["forestfire", "randomwalk", "metropolis", "nodes", "edges", "induced", "snowball", "ego",
                           "star", "traceroute"],
    "randomWalk.method": ["plain", "metropolis"],
    "meanFieldEpidemic.model": ["SI", "SIS", "SIR", "SEIR"],
    "ising.sync": ["random"],
    "voter.sync": ["random"],
    "inferNetwork.model": ["netinf", "netrate"],
    "inferNetwork.delay": ["exponential", "powerlaw", "rayleigh"],
    "signedTriads.test": ["auto", "balance", "status"],
    "balanceScore.method": ["triangles", "walk", "frustration"],
    "balanceScore.null": ["shuffle", "rewire"],
    "statusConsistency.method": ["degree", "pagerank"],
    "signedDegree.mode": ["all", "in", "out"],
    "pnIndex.mode": ["all", "in", "out"],
    "entropies.measure": ["bivariate", "joint", "trivariate"],
    "motifClusters.motif": ["triangle", "edge", "M1", "M2", "M3", "M4", "M5", "M6", "M7", "M8", "M9", "M10", "M11", "M12", "M13", "bifan"],
    "fitEpidemic.model": ["SIR", "SEIR"],
    "fitEpidemic.kind": ["incidence", "prevalence"],
    "combineGraphs.how": ["union", "intersection", "difference", "multiply"],
    "joinGraphs.how": ["parallel", "disjoint", "sum"],
    "multilevelLayout.mode": ["separate", "all", "fix1", "fix2"],
    "groupInABoxLayout.inner": ["stress", "circle", "keep"],
    "generalizedCore.method": ["degree", "sum", "max"],
    "generalizedCore.mode": ["all", "in", "out"],
    "toUndirected.combine": ["sum", "max", "min", "mean"],
    "mainPath.weights": ["spc", "splc", "spnp"],
    "mainPath.method": ["local", "global"],
    "showMatrix.order": ["rcm", "seriation", "dendrogram"],   # or a field, written unquoted
    "tergm.estimate": ["MLE", "MPLE", "EGMME"],
    "simulateEGP.process": ["LERGM", "CRSAOM", "CI", "DS", "CTERGM"],
    "egpHazard.process": ["LERGM", "CRSAOM", "CI", "DS", "CTERGM"],
    "egpHazard.toggles": ["all", "edges", "nulls"],
    "evaluateLinks.method": LINK_METHODS + ["pa", "sbm", "embedding", "all"],
    "predictLinks.method": LINK_METHODS + ["pa", "sbm", "embedding", "l3", "sinh"],
    "edgeBoostClusters.method": ["louvain", "leiden", "infomap", "walktrap", "labelpropagation"],
    "edgeBoostClusters.link": ["common", "jaccard", "adamic_adar", "local_path"],
    "relationalEvents.method": ["ml", "bpm"],
    "relationalEvents.stats": [*ENDO, "intercept", "FESnd", "FERec", "FEInt"],      # plus CovSnd(x) and the like
    "imputeTies.method": ["reconstruct", "symmetric", "probabilistic", "preferential", "model"],
    "scaleUp.method": ["ratio", "mean"],
    "networkDensity.kernel": ["quartic", "epanechnikov", "triangle", "uniform"],
    "networkDensity.method": ["equal", "simple"],
    "exportCSV.table": ["edges", "nodes"],
    "makeFromEdgeList.comments": ["#", "%", "//"],
    "makeFromAdjList.comments": ["#", "%", "//"],
    "exportJSON.format": ["graphology", "sigma"],
    "fcoseLayout.quality": ["default", "draft", "proof"],
    "fdpLayout.overlap": OVERLAP,
    "sfdpLayout.overlap": OVERLAP,
    "neatoLayout.overlap": OVERLAP,
    "neatoLayout.mode": ["major", "sgd", "KK"],
    "neatoLayout.model": ["shortpath", "circuit", "subset"],
    "geoLayout.projection": ["mercator", "equirectangular", "albers"],
    "geoLayout.map": ["auto", "world", "usa"],
    "exportMermaid.direction": ["LR", "TB", "BT", "RL"],
    "clusterView.order": ["size", "-size", "value", "-value"],
    "clusterGallery.order": ["size", "-size", "value", "-value"],
    "clusterGallery.side": ["right", "bottom"],
    "clusterView.side": ["right", "bottom"],
    "showMotifs.side": ["right", "bottom"],
    "triadCensus.side": ["right", "bottom"],
    "triadCensus.method": ["batagelj", "networkx"],
    "triadCensus.null": ["degree", "man", "gnp"],
    "corePeriphery.method": ["flip", "degree", "eigenvector", "search"],
    "stateGallery.side": ["bottom", "right"],
    "morph.path": ["straight", "polar"],
    "plotFlow.side": ["bottom", "right"],
    "graphvizLayout.engine": ["dot", "neato", "fdp", "sfdp", "circo", "twopi", "osage", "patchwork"],
    "dotLayout.rankdir": ["TB", "LR", "BT", "RL"],
    "prismLayout.method": ["prism", "voronoi", "scale", "compress", "vpsc", "ortho"],
    "labelPlacement.method": ["candidates", "particles"],
    "legendFor.encoding": ["auto", "color", "size", "width", "shape"],
    "legendFor.order": ["auto", "value", "count"],
    "leidenClusters.objective": ["modularity", "CPM"],
    "makeFromBioPAX.mode": ["sif", "reactions"],
    "makeFromBluesky.mode": ["follows", "followers", "both"],
    "makeFromOpenAlex.mode": ["citations", "authors"],
    "makeFromGloBI.interaction": ["eats", "preysOn", "pollinates", "parasiteOf", "visitsFlowersOf",
                                  "pathogenOf", "hasHost", "interactsWith"],
    "makeFromMap.region": ["usa", "world"],
    "makeFromSBML.reactions": ["nodes", "edges"],
    "makeFromRDF.format": ["turtle", "nt", "xml"],
    "proximityGraph.method": ["gabriel", "relative", "beta", "delaunay", "knn", "distance", "mst"],
    "interactionModel.model": ["retail", "gravity", "radiation"],
    "interactionModel.edges": ["largest", 0.1, 0.25],
    "missingData.kind": ["nodes", "edges"],
    "makeFromSimilarity.method": ["cosine", "correlation", "jaccard", "euclidean", "brainerd-robinson"],
    "makeFromText.by": ["paragraph", "sentence", "line"],
    "makeFromSentences.method": ["textrank", "lexrank"],
    "makeFromSentences.by": ["sentence", "paragraph", "line"],
    "walkDistance.method": ["commute", "resistance"],
    "makeFromBibTeX.mode": ["coauthor", "papers"],
    "forbidLayout.margin": [0, 2, 5, 10, 20],
    "selectionStyle.dim": [0.05, 0.15, 0.3, 0.5, 1],
    "selectionStyle.width": [1, 2, 3, 5],
    "plotUpset.max": [10, 20, 40, 80],
    "hoverStyle.dim": [0.05, 0.15, 0.3, 0.5, 1],
    "hoverStyle.width": [1, 2.5, 4, 6],
    "alignNodes.side": ["left", "right", "center", "top", "bottom", "middle"],
    "distributeNodes.axis": ["x", "y"],
    "makeFromURL.format": None,                       # filled from the loaders' extensions below
    "loadStatnetData.name": None,                     # filled from statnetdata's table below
    "loadStatnetData.package": None,
    "netHOPs.hulls": ["hull", "blob", "bubble"],
    "useModel.provider": ["anthropic", "openai", "ollama", "lmstudio", "custom"],
    "nodeTrixLinks.mode": ["each", "merged", "bundled", "aggregate"],
    "orderedLayout.axis": ["x", "y"],
    "outbreaks.model": EPIDEMIC,
    "outbreaks.exposure": ["share", "count"],
    "spread.model": EPIDEMIC,
    "spread.exposure": ["share", "count"],
    "percolation.order": ["random", "degree", "product"], "robustness.measure": ["largest", "efficiency"],
    "bestCommunication.pairs": ["all", "unconnected"],
    "plotSpectrum.matrix": ["laplacian", "normalized", "adjacency", "randomwalk", "lazy", "bethe"],
    "spectrum.matrix": ["laplacian", "normalized", "adjacency", "randomwalk", "lazy", "bethe"],
    "laplacianMatrix.matrix": ["laplacian", "normalized", "adjacency", "randomwalk", "lazy", "bethe"],
    "kernelMatrix.kernel": ["laplacian", "diffusion", "regularized"],
    "classifyNodes.kernel": ["laplacian", "diffusion", "regularized"],
    "classifyNodes.method": ["svm", "diffusion", "pagerank", "propagation", "knn"],
    "project.method": ["count", "jaccard", "newman", "sri", "hwi"],
    "cocitation.method": ["count", "salton"],
    "bibliographicCoupling.method": ["count", "salton"],
    "influenceMax.model": ["cascade", "linear"],
    "networkRegression.model": ["lag", "error", "both"],
    "latentSpace.model": ["distance", "eigen"],
    "adoptionCurve.direction": ["out", "in", "both"],
    "adoptionCurve.exposure": ["share", "count"],
    "adoptionCurve.periods": ["trend", "fixed"],
    "adoptionThresholds.direction": ["out", "in", "both"],
    "adoptionInfluence.direction": ["out", "in", "both"],
    "differenceTest.measure": ["strength", "expected influence", "edge"],
    "makeFromTimeSeries.method": ["graphicalVAR", "mlVAR", "granger", "cgranger", "lagged", "lasso", "te", "mle", "tap"],
    "financialContagion.model": ["egj", "eisenberg-noe", "debtrank"],
    "temporalPath.kind": ["foremost", "fastest", "shortest"],
    "makeSnapshots.rule": ["any", "all", "earliest", "latest"],
    "isActive.rule": ["any", "all"],
    "spellDurations.of": ["edges", "spells", "dyads", "ties", "nodes"],
    "spellTable.of": ["edges", "nodes"],
    "plotSpells.of": ["edges", "nodes", "both"],
    "temporalCentrality.kind": ["foremost", "fastest", "shortest"],
    "makeFromPartialCorrelations.method": ["glasso", "pcor", "ggmModSelect", "ising", "mgm", "mb", "correlation", "partial1", "mi"],
    "makeFromPartialCorrelations.select": ["ebic", "stars", "ric"],
    "makeFromPartialCorrelations.binning": ["equal", "quantile"],
    "adjustP.method": ["BH", "BY", "bonferroni", "holm", "hochberg", "none"],
    "localFDR.statistic": ["normal", "correlation", "pvalue"],
    "makeFromPartialCorrelations.correlation": ["pearson", "spearman", "polychoric", "auto"],
    "project.backbone": ["hypergeometric", "fdsm", "sdsm"],
    "nestedness.method": ["nodf", "wnodf", "temperature", "spectral"],
    "bipartivity.method": ["spectral", "frustration", "szeged"],
    "twoModeCentrality.measure": ["degree", "closeness", "betweenness", "clustering", "opsahl"],
    "twoModeCentrality.mode": ["dot", "min", "max"],
    "twoModeClusters.method": ["lpawb", "brim"],
    "maxBiclique.by": ["nodes", "edges"],
    "qapRegression.method": ["dsp", "y"],
    "permutationTest.measure": ["eiIndex", "assortativity", "modularity"],
    "nodeRegression.family": ["gaussian", "binomial", "poisson", "ordinal", "multinomial"],
    "paths.direction": ["both", "out"],
    "radialLayout.direction": ["out", "in", "both"],
    "shapeBy.transform": ["linear", "log", "sqrt", "rank"],
    "shapeBy.order": ["count", "value", "text", "rank"], "colorize.order": ["count", "value", "text", "rank"],
    "encircle.labelpos": ["auto", "top", "bottom", "left", "right", "center"],
    "encircle.labelshape": ["none", "pill", "box"],
    "encircleBy.labelpos": ["auto", "top", "bottom", "left", "right", "center"],
    "encircleBy.labelshape": ["none", "pill", "box"],
    "setFormat.format": ["list", "folded", "table", "summary", "count", "plain"],
    "showAs.format": ["list", "folded", "table", "summary", "count", "plain"],
    "similarTo.method": ["jaccard", "dice", "adamic_adar", "regular", "role"],
    "reciprocity.method": ["arc", "dyad", "node", "dyadic", "dyadic.nonnull", "edgewise", "edgewise.lrr", "correlation"],
    "cugTest.method": ["arc", "dyad", "dyadic", "dyadic.nonnull", "edgewise", "edgewise.lrr", "correlation"],
    "transitivity.measure": ["weak", "strong", "weakcensus", "strongcensus", "rank", "correlation"],
    "prestige.measure": ["indegree", "indegree.rownorm", "eigenvector", "eigenvector.rownorm", "eigenvector.colnorm", "domain", "domain.proximity"],
    "flowBetweenness.measure": ["raw", "norm", "frac"],
    "consensus.method": ["central.graph", "single.reweight", "PCA.reweight", "LAS.intersection", "LAS.union", "OR.row", "OR.col"],
    "bbnam.model": ["actor", "pooled", "fixed"],
    "dendrogramScore.measure": ["dasgupta", "cost", "tsd"],
    "hierarchicalClusters.similarity": ["structural", "rege", "hops"],
    "hierarchicalClusters.linkage": ["average", "single", "complete", "ward"],
    "embed.method": ["node2vec", "spectral", "svd", "gsvd", "random"],
    "simplify.combine": ["sum", "max", "min", "mean", "first", "last"],
    "cugTest.models": ["density", "gnp", "degrees", "man", "size", "sbm", "dcsbm"],
    "extinctions.orders": ["random", "degree", "least", "basal"],      # or a node field
    "colaLayout.flow": ["x", "y"],
    "castField.type": ["INTEGER", "DOUBLE", "BOOLEAN", "VARCHAR"],
    "resize.which": ["width", "height"],
    "setApiKey.provider": ["anthropic", "openai", "ollama", "lmstudio", "custom"],
    "useModel.model": None,                           # depends on the provider; left to useModel's own help
}

# parameters that name an existing field, given as text: offer the graph's fields of that kind
NODE_FIELD = ["centralityLayout.field", "classifyNodes.field", "classifyNodes.fields", "classificationScores.truth", "classificationScores.predicted", "degreeDistribution.field", "degreeHeterogeneity.field", "significanceClusters.initial", "surpriseClusters.initial", "imputeTies.respondent", "networkDensity.x", "networkDensity.y", "networkK.x", "networkK.y", "centralization.field","dualCircleLayout.field", "fitPowerLaw.field", "fitDistribution.field", "revealUpTo.field",
              "labelCluster.field", "copyColors.field", "copyLayout.field", "readNames.field", "exportDOT.clusters", "exportMermaid.clusters",
              "centralityRange.measure", "hiveLayout.position", "exportKML.lat", "exportKML.lon",
              "showDendrogram.field", "sharedItemGroups.field", "cesnaClusters.fields",
              "convolutionClusters.field", "plotParallel.fields", "plotParallel.color", "plotScatterMatrix.fields", "plotUpset.sets", "treemapLayout.size", "hideOverlappingLabels.by",
              "nestedness.field", "twoModeStats.field", "ergm.bipartite", "bergm.bipartite", "simulateEGP.bipartite", "egpHazard.bipartite", "ergm.networks", "ergmStats.networks", "twoModeCentrality.field", "twoModeClusters.field",
              "bicluster.field", "internalLinks.field", "stableMatching.field", "maxBiclique.field",
              "predictLinks.twoMode", "predictLinks.fields", "matchClusters.field1", "matchClusters.field2",
              "clusterAgreement.fields", "consensusClusters.fields", "evaluateLinks.fields", "modularity.twoMode",
              "permutationTest.field", "nodeTTest.y", "nodeTTest.group", "nodeAnova.y", "nodeAnova.group",
              "nodeRegression.y", "autocorrelation.field", "joinCounts.field", "blockDensity.field",
              "metaNetwork.field", "bestClusters.truth",
              "embed.twoMode", "diffuseValues.field",
              "dyadCensus.by", "triadCensus.by", "writeToNeo4j.key"]
EDGE_FIELD = ["chineseWhispersClusters.weight", "layoutStates.weight", "ergm.missing", "ergm.response", "ergmm.response", "simulateERGM.response", "ergm.layers", "ergmStats.layers", "effectiveDistance.weight", "minCostFlow.capacity",
              "minCostFlow.cost", "spanningTree.weight", "structuralBalance.sign", "travelingSalesman.weight",
              "weightedBridging.weight", "modularity.weight", "shortestPath.weight", "generalizedCore.weight", "keepStrongest.weight",
              "pathfinder.weight", "toUndirected.weight", "signedClusters.sign", "signedTriads.sign",
              "balanceScore.sign", "signedDegree.sign", "signedEigenvector.sign", "pnIndex.sign", "signedBlockmodel.sign",
              "signedClustering.sign", "statusConsistency.sign", "predictSigns.sign", "correlationClusters.sign",
              "spongeClusters.sign",
              "harmonicScores.weight", "walkDistance.weight", "diffuseValues.weight", "kCentersClusters.weight", "secondOrderCentrality.weight",
              "nestedness.weight", "twoModeStats.weight", "twoModeClusters.weight", "bicluster.weight",
              "stableMatching.prefer", "stableMatching.preferBack", "rankFromPreferences.weight", "bestBackbone.weight", "backboneSweep.weight", "backboneShuffle.weight",
              "communication.weight", "bestCommunication.weight", "lesion.weight",
              "financialContagion.exposure"]
# parameters naming a meta-network class (orgdesign)
_ATKR = ("agent", "task", "knowledge", "resource")
ORG_CLASSES = {"congruence": _ATKR, "workload": _ATKR, "exclusivity": _ATKR, "taskCompletion": _ATKR,
               "keyEntities": _ATKR, "situationAwareness": ("agent",), "potentialErrors": ("agent", "task", "knowledge"),
               "metaMatrix": ("rows", "cols"), "addTwoMode": ("classes",)}


def _fields(session, kind):
    from .ai import _VISUAL

    def names():
        g = session.graph
        sch = g.node_schema if kind == NODE else g.edge_schema
        return [n for n in sch if n not in _VISUAL and n not in ("name", "node1", "node2")]
    return names


def install(session):
    from .layoutquality import METRICS
    for key, vals in FIXED.items():
        if key == "bestLayout.weights":
            vals = list(METRICS)
        elif key == "makeFromURL.format":
            from .bioformats import LOADERS
            from .connectors import _LOADERS
            vals = list(dict.fromkeys(ext for ext, _ in _LOADERS + LOADERS))
        elif key.startswith("loadStatnetData."):
            from . import statnetdata
            vals = statnetdata.names() if key.endswith("name") else list(statnetdata.PACKAGES)
        if vals is not None:
            session.choices.setdefault(key, vals)
    from . import attacks, best, bestmore, bestviews, communication, demo, inference, layoutquality, snaptime
    from .model import EDGE_MARKS
    from .temporalpaths import DIRECTIONS
    for key, vals in {"bestClusters.weights": best.CLUSTER_MEASURES, "bestLinks.weights": best.LINK_MEASURES,
                      "bestModel.weights": best.MODEL_MEASURES, "bestBackbone.weights": best.BACKBONE_MEASURES,
                      "bestModel.models": best.MODELS, "bestBackbone.methods": best.BACKBONES,
                      "backboneSweep.methods": best.BACKBONES, "backboneSweep.measure": best.BACKBONE_MEASURES,
                      "backboneShuffle.methods": best.BACKBONES,
                      "bestLinks.methods": LINK_METHODS, "dismantle.method": attacks.METHODS,
                      "robustness.orders": attacks.METHODS, "bestAttack.weights": attacks.ATTACK_MEASURES,
                      "bestSample.methods": bestmore.SAMPLE_METHODS, "bestSample.weights": bestmore.SAMPLE_MEASURES,
                      "bestEmbedding.methods": bestviews.EMBEDDINGS, "bestEmbedding.weights": bestviews.EMBEDDING_MEASURES,
                      "bestBundling.methods": bestviews.BUNDLINGS, "bestBundling.weights": bestviews.BUNDLING_MEASURES,
                      "bestSummary.methods": bestviews.SUMMARIES, "bestSummary.weights": bestviews.SUMMARY_MEASURES,
                      "bestSeeds.methods": bestmore.SEED_METHODS, "bestSeeds.model": ["cascade", "linear"],
                      "communication.measure": communication.MEASURES, "bestCommunication.measures": communication.MEASURES,
                      "lesion.measure": ["communicability", "spe", "spl", "hops", "search", "transitivity"],
                      # commands given as text: the defaults they try, as a start
                      "bestClusters.methods": best.DEFAULT_CLUSTERS, "bestAttack.methods": attacks.ATTACKS,
                      "bestLayout.layouts": layoutquality.DEFAULT_LAYOUTS,
                      "cugTest.measure": inference.CUG_MEASURES,          # or an ergm term or a function
                      "statsOverTime.measures": snaptime.MEASURES, "edgeMarkBy.marks": EDGE_MARKS,
                      "simulateEvents.model": FIXED["relationalEvents.stats"],
                      "demo.step": [x.lower() for x in demo.LEVELS],
                      **{f"{fn}.direction": DIRECTIONS for fn in ("spellDurations", "temporalCentrality",
                                                                  "temporalPath", "temporalReach")}}.items():
        session.choices.setdefault(key, list(vals))
    for key in NODE_FIELD:
        session.choices.setdefault(key, _fields(session, NODE))
    node_fields = _fields(session, NODE)
    session.choices.setdefault("plotTrajectory.measure", lambda: ["degree"] + node_fields())
    session.choices.setdefault("missingData.measure", lambda: ["degree"] + node_fields())
    for key in EDGE_FIELD:
        session.choices.setdefault(key, _fields(session, "edge"))
    # islands take an edge field (line islands) or a node field (vertex islands)
    both = (_fields(session, "edge"), _fields(session, NODE))
    # saved states by name (the current graph's; slides are states too but have their own commands)
    def state_names():
        return [str(k) for k in getattr(session.graph, "states", {}) if not str(k).startswith("slide:")]
    for key in ("morph.state", "loadState.state"):
        session.choices.setdefault(key, state_names)
    # meta-network class names (orgdesign): ORA's classes and the graph's own
    def classes():
        from .metanet import ORA_CLASSES, class_order
        f = session.graph.node_schema.get(getattr(session.view, "meta", None) or "nodeclass")
        return class_order(set(ORA_CLASSES) | set(f.distinct if f is not None else ()))
    for fn, params in ORG_CLASSES.items():
        for p in params:
            session.choices.setdefault(f"{fn}.{p}", classes)
    # labelFont: the common fonts found here (measured once; see fontcheck) and the generic names
    fonts = []

    def font_names():
        if not fonts:
            from .fontcheck import GENERIC, available_fonts
            fonts.extend(available_fonts() + list(GENERIC))
        return fonts
    session.choices.setdefault("labelFont.family", font_names)
    session.choices.setdefault("labelFont.weight", ["normal", "bold", "100", "300", "500", "700", "900"])
    session.choices.setdefault("islands.weight",lambda: both[0]() + [n for n in both[1]() if n not in both[0]()])
