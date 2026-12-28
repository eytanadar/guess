# py/tests/data/igraph-objects.rda and igraph-zachary.graphml for test_rdata.py and
# test_phase1.py. Run from the repository root: Rscript py/tests/data/make-igraph-objects.R
suppressMessages(library(igraph))
zach <- make_graph("Zachary")
V(zach)$name <- paste0("v", 1:34)
V(zach)$club <- ifelse(1:34 %in% c(1:8, 11:14, 17, 18, 20, 22), " A", "B")   # " A" keeps its space
V(zach)$club[5] <- NA
V(zach)$score <- seq(0.5, 17, by = 0.5)
E(zach)$weight <- rep(1:3, length.out = ecount(zach))
cycle <- make_graph(c(1, 2, 2, 3, 3, 1, 3, 4), directed = TRUE)
asym <- matrix(c(0, 1, 0, 0,
                 1, 0, 1, 0,
                 0, 0, 0, 2,
                 0, 0, 0, 0), 4, byrow = TRUE, dimnames = list(letters[1:4], letters[1:4]))
save(zach, cycle, asym, file = "py/tests/data/igraph-objects.rda")
write_graph(zach, "py/tests/data/igraph-zachary.graphml", "graphml")
cat(vcount(zach), ecount(zach), sum(E(zach)$weight), ecount(cycle), is_directed(cycle), "\n")
cat(ecount(graph_from_adjacency_matrix(asym, "max", weighted = TRUE)),
    ecount(graph_from_adjacency_matrix(asym, "directed", weighted = TRUE)), "\n")
print(E(graph_from_adjacency_matrix(asym, "max", weighted = TRUE))$weight)
