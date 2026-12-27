# Edge marks: plan

A small glyph drawn on an edge says what kind of edge it is without color or a label: a dot,
a square, or hash marks across the line (one, two or three, as geometry draws congruent sides).
Marks survive grayscale printing and colorblind readers, and leave color free for something else.

Built 2026-12-19 (see Status at the end). Decided: the field is `edgemark`; one mark per edge;
edges only; arrow marks included.

## What exists to build on

- **Ticks across edges.** `multiEdges("ticks")` already draws a tick across the line for each
  edge in a pair, placed along it (`drawMarks` in `renderer.ts`): the geometry is the same.
- **Per-edge styles as fields.** `linestyle`, `arrowhead` and `arc` are edge fields with a fixed
  list of values (`_EDGE_CHOICES` in `model.py`), sent in the edge record only when not the
  default (`st`, `ah`, `k`). Marks follow the same path.
- **Pipes to commands.** `kind >> linestyle` runs `lineStyleBy`; `kind >> mark` would run a
  `markBy` the same way (`BY_COMMAND` in `channels.py`).
- **The edge's drawn path.** `edgePoints(e, a, b)` gives the polyline actually drawn (straight,
  curved, bent, routed, in lanes), so a mark can sit on curves too, not just straight lines.

## The fields

| field | values | default |
|---|---|---|
| `edgemark` | `none`, `dot`, `circle` (hollow), `square`, `box` (hollow), `diamond`, `triangle`, `tick`, `ticks2`, `ticks3`, `slash`, `slash2`, `cross`, `bar`, `arrow` (filled, toward the target), `chevron` (open), `chevron2`, `reverse` (toward the source) | `none` |
| `markat` | where along the edge, 0 (source) to 1 (target) | 0.5 |
| `marksize` | the mark's size as a multiple of the default (about 3 times the edge width, at least 6) | 1 |
| `markcolor` | the mark's color | the edge's |

``tick` marks stand across the line; `slash` marks lean (the `//` in geometry figures).
`triangle`, `arrow`, `chevron` and `chevron2` point along the edge toward its target (a way to show
direction away from the crowded ends); `reverse` points back to the source.

```python
g.edges.edgemark = "ticks2"                  # every edge
(kind == "sibling").edgemark = "dot"
g.edges.edgemark = "arrow"                    # direction in the middle of the line
kind >> edgemark                              # a mark per value, as kind >> linestyle
kind >> edgemark({"bond": "slash2", "spring": "dot"})
weight >> edgemark(bins=3)                    # tick, ticks2, ticks3 for low, middle, high
edgeMarkBy(kind, marks=["dot", "square", "tick"])  # the command the pipe runs
legendFor(kind)                               # entries show the marks
```

Ordered values (bins, numbers) get the ordered set `tick`, `ticks2`, `ticks3`; unordered values
get shapes in a fixed order (`dot`, `square`, `diamond`, `triangle`, `circle`, `box`, `cross`).

## Drawing

**On screen.** A new pass after the edges, in its own `Graphics` layer (as badges are), so edges
drawn by the GPU fast path keep it. For each shown edge with a mark: walk `edgePoints` to the
arc-length fraction `markat`, take the tangent there, and draw the glyph turned to it.
Marks fade and dim with their edge (focus, selection, hover, zoom limits). A self-loop's mark
sits at the top of its loop. On an edge with an arrowhead, `markat` above 0.85 moves back so the
two don't overlap.

**Labels.** The label placer treats each mark as an obstacle, so edge labels move off it.

**Exports.** SVG and PDF (the same `svgNow` pass, glyphs as paths); `exportHTML` pages (the
viewer's `draw()` gets the same pass, about 40 lines); TikZ through the `decorations.markings`
library (`postaction={decorate, decoration={markings, mark=at position 0.5 with {...}}}`),
which follows curves, so the figure matches; `exportGEXF`/GraphML/GDF carry `mark` as an
ordinary field.

**Legends.** An edge legend entry draws its swatch with the mark on it; `legendFor(kind)` after
`kind >> mark` shows the marks; with color too (`kind >> color`, `kind >> mark`), one entry
shows both.

## Where it touches

- `py/guess/model.py`: the four fields; `edgemark` in `_EDGE_CHOICES`.
- `py/guess/session.py`: edge record keys (`mk`, `mt`, `mz`, `mc`), when not the default.
- `py/guess/commands.py` or `edgestyles`' Python side: `edgeMarkBy(field, marks=None)`.
- `py/guess/channels.py`: the `edgemark` channel.
- `web/src/protocol.ts`, `renderer.ts` (draw pass, label obstacles, SVG), a `markPrims()` in
  `edgestyles.ts` shared by screen and SVG.
- `py/guess/htmlexport.py`, `py/guess/tikz.py`, the legend renderer.
- Edit mode's Properties panel: a Mark menu for selected edges.
- Docs: a manual paragraph beside line styles, a help example, the API reference.

## Tests

- Python: fields, defaults, records only when set, `edgeMarkBy` (ordered and unordered values,
  dict, bins), the pipe, undo and session save, TikZ output contains the markings.
- Browser: marks drawn at `markat` on straight, curved and bent edges (sample the path
  position); turned with the edge; SVG contains them; HTML page draws them; legend swatches.

## Decided

1. The field is `edgemark` (`markat`, `marksize`, `markcolor` stay as they are).
2. One mark per edge.
3. Edges only; node badges stay with the parked card-diagram idea.
4. Arrow marks (`arrow`, `chevron`, `chevron2`, `reverse`) join the set.

## Status (built 2026-12-19)

Built: the four fields; `edgeMarkBy(field, marks=)` (list or dict; shapes for unordered values,
ticks for numbers and bins); `kind >> edgemark` (also with a dict and `bins=`); screen (marks
follow curves, bends and lanes, clear of the ends and arrowheads; a self-loop's sits on top);
SVG/PDF; legend rows (page and SVG legends); TikZ (`decorations.markings`); HTML pages (straight
and bent edges; curved ones use the chord); help example, manual, API reference; tests.

Not built: marks as label obstacles; the Properties panel Mark menu; HTML pages place marks on
the chord of curved edges.
