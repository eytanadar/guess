# Plan: operators that add and remove edges (parked, under consideration)

GUESS already rewrites `->`, `<-`, `<->` and `?` into edge queries before Python sees the code
(py/guess/compiler.py, stage 1; runtime in py/guess/runtime.py `gop()`). The idea: matching operators
that change the graph.

| query (today) | add | remove |
|---|---|---|
| `a -> b` | `a +> b` | `a /> b` |
| `a <- b` | `a <+ b` | `a </ b` |
| `a <-> b` (either) | `a <+> b` (undirected) | `a </> b` |

- Removing deletes exactly what the matching query returns: `a /> b` is `remove(a -> b)`.
- Plain `a + b` is not used: `+` on node sets is already union, and a bare `+` that changes the graph
  would be easy to trigger by accident.

## Parsing

- `+>`, `<+>`, `/>`, `</`, `</>` aren't valid Python anywhere, so the rewrite can't change existing code.
- `<+` is valid Python (`x <+ 1` is `x < +1`): rewrite it only when the next token isn't a number, as
  the compiler already does for `<-`.
- Not inside `def` annotations (the existing `->` rule) or strings/comments (tokenizer-based, as now).

## Behaviour

1. Operands: nodes or node sets (and what the query operators accept). With sets, every pair between
   the two groups: one line can add or remove many edges, so print the count.
2. Return the new edges (add) or the removed ones (remove), so `(a +> b).weight = 3` works and
   `add(...)` can put removed edges back.
3. One line is one undo step.
4. `<+>` adds an undirected edge; `+>` / `<+` directed ones. Repeated adds make parallel edges, as
   `addEdge` does (say so; maybe an option later).

## Risk to check

The console does live things with code (hover highlighting, `.peeking` spans, live spots). Anything that
evaluates an expression to show what it refers to must never evaluate these operators: hovering over
`a <+> b` must not add an edge. Exclude them from every evaluate-on-hover path and add an e2e test.

## Work

Compiler rewrite rules and markers, runtime functions next to `gop()`, tests (parsing edge cases:
`x <+ 1`, `x</2` is a syntax error before and after, sets, undo, return values), the AI cheat sheet in
py/guess/ai.py, a manual paragraph next to the edge-query operators, helpdata rows, and the e2e
hover test.

## Glyphs (ligatures)

Unicode has matching arrows: remove `/>` ↛ (U+219B), `</` ↚ (U+219A), `</>` ↮ (U+21AE), the stroked
"not related" arrows; add `+>` ⥅ (U+2945), `<+` ⥆ (U+2946). There is no single character for `<+>` (an
undirected add): use ↔ with a plus drawn as an inline SVG, or ⥅⥆ side by side; decide when building.

- Output and messages: extend `connector()` in web/src/console.ts (it already typesets `->` as →).
- Code editor: today's arrows come from JetBrains Mono's own ligatures (Settings → ligatures). The bundled
  font does join all six sequences, but its `</`, `/>`, `</>` are HTML-tag shapes, not ↛ ↮. To draw the
  Unicode arrows while typing, add a CodeMirror decoration that shows the glyph while the text stays
  ASCII, only when the ligature setting is on (cursor movement across the glyph needs care). A custom
  font overriding six ligatures would break when the user picks another code font.
