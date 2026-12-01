# A notebook mode: an alternative to the console

> **Status: proposed, not started.** The decisions marked *open* below are still to be made.

## Goal

A notebook view, like Jupyter or marimo, as an alternative to the console. The two views use the
same worker and the same Python session.

- **The graph:** the canvas stays the one shared, live picture. Cells don't each get their own
  picture; that's what separates GUESS from a Jupyter notebook.
- **Cells:** code cells and markdown cells. Any cell can be edited and run again. There are
  commands to run all cells, or a cell and every cell below it.
- **Output:** it appears under each cell and is drawn as the console draws it. Names in the output
  link to graph elements, colours and palettes get swatches, and tables, charts and errors look
  the same.

## What already exists

| Piece | Where |
|---|---|
| Console cell numbers passed to Python | `Console.run(code, cell)` in `web/src/console.ts` |
| An undo entry for each run, tagged with its cell | `Session.run`, `_record_undo` in `py/guess/session.py` |
| What each cell changed (provenance) | `_note_provenance`, `cell_changes`, `_forget_cell` in `session.py` |
| Cells that re-run in place after each command (watched cells) | `watched` in `console.ts` |
| Charts tied to the cell that made them | `running_cell`, `chart_seq` in `session.py` |
| Export of the console as `.ipynb` and HTML | `exportNotebook()` in `web/src/main.ts`, `cellsForExport()` in `console.ts` |
| Gython in Jupyter (`%%gython`) | `py/guess/notebook.py`, `docs/notebook/` |

## Open decision: what happens when an earlier cell is edited

| Option | What happens | Cost |
|---|---|---|
| A. Like Jupyter | The cell runs again on top of the current state, so the hidden state can drift from what the cells say. | Cheapest. Confusing for changes to the graph, such as "colour dept3 red". |
| **B. Rewind and replay** (recommended) | GUESS undoes back to just before the cell, using the undo entries it keeps for each cell, then runs that cell and the cells below it. Cells below an edited cell are marked stale until they run. | Moderate. Builds on the undo history that already exists. |
| C. Reactive, like marimo | GUESS works out which cells depend on which fields and re-runs those automatically. | High. Gython changes one shared graph, so the dependencies are hard to work out. |

Two gaps in option B:

- **Variables aren't undone.** The fix is to take a shallow copy of the session's variables (`ns`)
  before each cell runs, and restore it when rewinding.
- **The undo history has a limit:** 50 steps (`UNDO_LIMIT`), within a size budget
  (`UNDO_BUDGET`). When a rewind would go further back than that, GUESS falls back to clearing
  the session and running every cell from the top. This needs a `restart()` for the session, which
  doesn't exist yet.

## Open decision: where the notebook goes

It could be a toggle beside the console in the dock, or replace the console. The suggestion is a
toggle.

## Phases

1. **Split up `console.ts`** (about 1600 lines). Move the output rendering into a module both views
   can use: segments, element links, swatches, tables, charts and errors. Do the same for the
   editor setup: completion, swatches and vim mode. This is refactoring only. The console browser
   tests (`web/e2e/console.spec.ts`) must still pass afterwards.
2. **Build `web/src/notebook.ts`.**
   - Cells can be added, deleted, moved, and switched between code and markdown.
   - Commands: run a cell, run all, and run a cell and the cells below it.
   - Keys: Shift+Enter runs a cell and moves to the next one; Ctrl+Enter runs it in place.
   - A switch in the dock between the console and the notebook.
   - Re-running works as in option A, which is already useful on its own.
3. **Rewind and replay (option B).**
   - Python: `rewind_to(cell)`, which undoes until the cell's first entry and restores that cell's
     copy of the variables; and `restart()`.
   - The notebook: stale marking, and the fallback to running everything from the top.
4. **Actions taken in the interface,** such as dragging nodes, lasso clustering and edits in the
   panels. In the console these become hidden cells. In the notebook, they collect in a folded
   "interactive edits" cell after the last cell that ran, so a replay repeats them. Otherwise a
   rewind would drop them without saying so.
5. **Saving and opening.**
   - Save as `.ipynb`, with Gython set as the language, so the file opens in GUESS and, through
     `%%gython`, mostly in Jupyter too.
   - Opening a notebook loads its cells without running them.
   - A draft is autosaved in the browser, using the existing storage module (`web/src/store.ts`).
   - How this fits with `saveSession` is still to be decided.
6. **Tests and documentation.**
   - Browser tests for: editing a cell and rewinding, the fallback when the undo history runs
     out, interface actions surviving a replay, and saving then reopening.
   - A section in the manual.

## Left out for now

- A graph snapshot under each cell.
- Reactive (marimo-style) dependencies.
- Several sessions at once.
- Collaborative editing.
- A notebook file format of GUESS's own.

## Risks

- **Layouts with randomness.** A replay can draw a different picture unless the layout commands
  are seeded. Whether they all take a seed hasn't been checked.
- **Effects that undo doesn't reverse,** such as file downloads, timers and `setApiKey`. A replay
  runs them again. They need marking as "skip on replay", or a warning.
- **Splitting up `console.ts`** is the riskiest step, so it comes first. It is done when the existing
  console tests pass.
