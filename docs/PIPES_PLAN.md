# Pipes: possible next steps

`>>` sends a value somewhere: to a format (`louvainClusters() >> table`), to a
visual channel (`betweenness >> size`), or through several steps
(`louvainClusters() >> table >> color`). Each step passes its input on, so a
chain shows and styles the same value.

These ideas were discussed and parked. None is built.

## 1. Sets to actions

`(dept == 'dept1') >> color` is refused today, because a set has no values to
map. With an explicit value, or an action, it reads well:

```python
(dept == 'dept1') >> color(red)      # the same as (dept == 'dept1').color = red
shortestPath(v1, v9) >> color(red)
(degree > 10) >> select
louvain_class == 0 >> hull
(dept == 'dept1') >> zoom
(degree > 3) >> subgraph             # a new graph tab with just these nodes
```

Most of these exist as commands under other names; check which before adding
targets, and keep the error for a set piped to a bare channel (`>> color`).

## 2. Partitions to layout

`louvainClusters() >> layout` would lay each community out in its own region
(group-in-a-box). It reads naturally, but it is a layout feature in its own
right, with choices (packing, per-group layout, spacing) that need a design.

## 3. Results to files

`>> csv("out.csv")` or `>> save("x.json")` for tables and query results.
Check what the export commands already accept first, so the pipe is a thin
name over them.

## Not planned

Piping into time and animation (`>> animate`, `>> play`) or into graph
edits: more surprise than the shorter syntax is worth.
