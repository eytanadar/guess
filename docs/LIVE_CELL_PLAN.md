# Editable values in the last console cell

> **Status: built.**
>
> - **Python:** `py/guess/livecell.py` finds the values; `Session.live_spots` and
>   `Session.replace_last` are in `py/guess/session.py`.
> - **Console:** `web/src/livewidgets.ts` has the widgets. In `web/src/console.ts`,
>   `startLive`, `markLive`, `liveApply` and `replaceLive` mark the values and replace the
>   cell.
> - **Tests:** `py/tests/test_livecell.py`, and the "last cell's values change through
>   widgets" test in `web/e2e/console.spec.ts`.
> - **Switch:** *View → Console → Editable values in the last command*, stored as
>   `guess.liveValues` (on by default).
> - **Manual:** chapter 14.
>
> **Added after the first plan:** comparison and edge operators can be changed too. A
> comparison with text, or with a field whose values aren't numbers, offers only `==` and `!=`.

## Idea

The values in the newest console cell are underlined. Clicking one opens a widget, and
each change rewrites that value: GUESS undoes the cell's step and runs the edited text as
the same cell, in place.

What this builds on:

- **Token offsets:** `data-from` on each token of executed code, from `renderCode`.
- **Undo per cell:** each undo step is tagged with its cell (`_record_undo`).
- **`Session.choices`:** the values that completion already offers.
- **Field values:** each field's values, for the bounds and lists.
- **Colour and palette tables:** the ones behind the swatches.

## The widget for each kind of value

The widget depends on where the value sits in the code, not only on what it is. Python reads
this from the tokens of the original Gython text. Python's `ast` can't be used, because
Gython's operators (`->`, `?`) aren't Python.

| Context | Widget | Bounds or choices |
|---|---|---|
| A colour (a name, `'#rrggbb'` or `'r,g,b'`) | colour picker | written as a name when the colour has one, else `"#rrggbb"` |
| A number compared with a field: `freq < 100` | slider and number box | the field's min and max. Step 1 for whole numbers, else about 1% of the range |
| A number assigned to a property: `.size = 3` | slider | `PROP_RANGES`, widened to include the property's current values in the graph |
| A command's number: `kCore(3)`, `beta=0.3` | slider | `Session.value_ranges` (keyed `"func.param"` or `"param"`). Otherwise guessed from the default: 0–1 for a default between 0 and 1, else 0 to 4× the default |
| Text compared with a field: `dept == 'dept4'` | list | the field's 50 most common values |
| A command's text option: `style='fan'`, `palette="Set2"` | list | `Session.choices` |
| A property's text: `.style = 'triangle'`, `linestyle`, `arrowhead`, `labelpos` | list | the model's lists of names |
| A field passed to a command: `colorize(freq)` | list | the other fields of the same kind, numeric or not |
| `true`, `false` | toggle on click | none |
| `<`, `<=`, `>`, `>=`, `==`, `!=` | list | all six, or only `==` and `!=` when either side is text or a field that holds text |
| `->`, `<-`, `<->`, `-`, `?` | list | the five edge operators (`-` only between nodes or bracketed queries, so `5 - 3` stays arithmetic) |

## Replacing the cell

- **Which cell is live.** `Session.run` remembers the last non-quiet cell: its graph, its
  undo step, and a shallow copy of the session's variables from before it ran.
- **When it stops being live.**
  - Anything that runs afterwards: another command, a node drag, or any other change that
    records an undo step.
  - Switching to another graph.
  - Commands whose effect undo can't reverse (`livecell.replayable`): saving, exporting,
    loading, timers, `sql`, `setApiKey` and similar. A cell that uses one is never live.
- **`replace_last(cell, code)`:**
  - It reverses the cell's undo step without adding it to the redo list.
  - It restores the variables, leaving GUESS's own names alone.
  - It replaces the cell's line in `history()` and in the `log()` recording.
  - It then runs `code` as the same cell.
- **Sliders.** One run at a time; while a run is going, only the newest value waits.
- **The console side.**
  - It re-renders the cell and its output in place.
  - It updates the ↑ history and the code of a watched cell.
  - It asks Python for the values again.
  - Each value is one click target: tokens are split at the value's edges and wrapped.

## Not done

- Values in cells other than the last one. The notebook plan (`NOTEBOOK_PLAN.md`) covers
  rewinding to an earlier cell and replaying from there.
- Values inside lists (`labels=['A', 'B']`).
- Expressions such as `2 * avg`.
- Turning a value into a named variable.

## Limits

- **Layouts with randomness.** A layout in the cell runs again, so the picture can change
  even when only a colour was edited.
- **Variables.** The copy of the variables is shallow: if a cell changes an object held in a
  variable (such as appending to a list), the change isn't undone.
- **Guessed ranges.** Commands without a `value_ranges` entry get ranges guessed from their
  defaults.
