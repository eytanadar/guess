# py/tests/data/statnet-objects.rda for test_rdata.py and test_statnet_data.py, built from cookbooks/data/florentine.gdf and
# sampson.gdf. Run from the repository root: Rscript py/tests/data/make-statnet-objects.R
suppressMessages({library(network); library(networkDynamic)})
gdf <- function(f) {
  L <- readLines(f); e <- grep("^edgedef>", L)
  rd <- function(lines) { h <- sub("^(node|edge)def> *", "", lines[1]); h <- sapply(strsplit(h, ",")[[1]], function(x) strsplit(trimws(x), " ")[[1]][1])
    d <- read.csv(text=paste(lines[-1], collapse="\n"), header=FALSE, col.names=h, stringsAsFactors=FALSE); d }
  list(nodes=rd(L[1:(e-1)]), edges=rd(L[e:length(L)]))
}
fl <- gdf("cookbooks/data/florentine.gdf")
flo <- network.initialize(nrow(fl$nodes), directed=FALSE)
network.vertex.names(flo) <- fl$nodes$name
flo %v% "wealth" <- fl$nodes$wealth
idx <- function(x) match(x, fl$nodes$name)
add.edges(flo, idx(fl$edges$node1), idx(fl$edges$node2))
flo_m <- as.matrix(flo)
flo_df <- data.frame(name=fl$nodes$name, wealth=fl$nodes$wealth, rich=factor(ifelse(fl$nodes$wealth > 50, "yes", "no")))
sa <- gdf("cookbooks/data/sampson.gdf")
n <- nrow(sa$nodes); id <- function(x) match(x, sa$nodes$name)
samp <- network.initialize(n, directed=TRUE)
network.vertex.names(samp) <- sa$nodes$name
samp %v% "group" <- sa$nodes$group
samp <- networkDynamic(base.net=samp)
for (k in 1:3) {
  on <- sa$edges[[paste0("like", k)]] %in% c(TRUE, "true", "TRUE")
  for (r in which(on)) {
    t <- id(sa$edges$node1[r]); h <- id(sa$edges$node2[r])
    eid <- get.edgeIDs(samp, t, h)
    if (length(eid) == 0) { add.edges.active(samp, t, h, onset=k, terminus=k + 1) } else activate.edges(samp, e=eid, onset=k, terminus=k + 1)
  }
  out <- tabulate(id(sa$edges$node1[on]), n)
  for (v in 1:n) activate.vertex.attribute(samp, "nominated", out[v], onset=k, terminus=k + 1, v=v)
}
activate.vertices(samp, onset=1, terminus=4)
# a list of networks, as ergm.multi's Goeyvaerts: each with a network attribute of its own
flo_half <- as.network(flo_m[1:8, 1:8], directed=FALSE)
flo_half %n% "part" <- "first8"
flo_nets <- list(whole=flo, first8=flo_half)
save(flo, flo_m, flo_df, samp, flo_nets, file="py/tests/data/statnet-objects.rda")
cat(network.edgecount(flo), network.edgecount(samp), nrow(as.data.frame(samp)), network.edgecount(flo_half), "\n")
print(head(as.data.frame(samp), 4))
print(get.vertex.attribute.active(samp, "nominated", at=2)[1:5])
print(get.vertex.attribute.active(samp, "nominated", onset=1, terminus=4, rule="latest")[1:5])
print(network.vertex.names(samp)[1:5])
print(sapply(1:3, function(k) network.edgecount(network.extract(samp, at=k))))
