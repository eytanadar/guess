# Explainers as scrolling stories: plan

The 108 Networks explainers (`web/public/explainers/networks/`) are apps: a graph on
the left and, on the right, tabs of controls, live text and charts. The reader has to
know what to try. A **scrolling story** (scrollytelling) tells the same thing in order:
the reader scrolls through short steps of text, and the graph beside them changes to
match each step. Controls come at the end ("Your turn"), once the reader knows what
they do.

Seven stories are built. The step text follows `styleguides/style-guide-newman.md`.

| Story | Told over | Steps |
|---|---|---|
| `ch11-giant-component-story` | `ch11-giant-component` | c from 0 to 3 with edges arriving; why S = 1 − e^(−cS); only one giant; your turn |
| `ch12-small-world-model-story` | `ch12-small-world-model` | ring; distances from person 0; 1, 5, 10 shortcuts; fully random; the Watts–Strogatz curves; your turn |
| `ch11-random-graph-story` | `ch11-random-graph` | coin tosses; edges arriving; Poisson degrees; triangles; Les Misérables; C shrinking with n; G(n, m) |
| `ch13-barabasi-albert-story` | `ch13-barabasi-albert` | growth node by node; rich get richer; power law; uniform attachment; 3,000 nodes on two axes; hub growth |
| `ch14-girvan-newman-story` | `ch14-girvan-newman` | karate club betweenness; recompute; first split vs the real one; modularity; dendrogram; planted groups |
| `ch15-targeted-attack-story` | `ch15-targeted-attack` | random failure; hubs first; collapse; theory with a cut-off; three networks; acquaintance immunisation |
| `ch16-si-sir-story` | `ch16-si-sir` | SI doubling and the logistic curve; SIR; R₀ and the threshold; dying out by chance; final size |

Open them from `/explainers/networks/index.html` ("Read as a story"), or
`/?app=explainers/networks/<id>-story/manifest.json`.

## How it works

**One new widget pair.** `Story(Step(title, *widgets, onEnter=fn), ...)` is `Tabs`
laid out as a column instead of a tab strip (`py/guess/gui.py`, `web/src/dock.ts`):

- The steps run down the right panel, each at least half a window tall, so one step
  at a time crosses the middle of the window.
- The step crossing the middle is the **current** one: it is drawn solid with an accent
  bar, and the others fade. An `IntersectionObserver` on a line across the middle
  of the window decides this, so it works with the mouse wheel, the keyboard and touch.
- When the current step changes, Python hears it as a tab switch: the step's
  `onEnter()` runs, then the Story's `onChange(title)`. Setting `story.selected`
  from Python scrolls to that step.
- A `Story` is a `Tabs` and a `Step` is a `Tab`, so everything that works for tabs (live
  widgets refreshing only on the current page, `onChange`) works here unchanged.

**A story is told over an existing explainer, not copied from it.** A manifest's
`"script"` can now be a list, run in order: `["../ch11-giant-component/main.gy",
"story.gy"]`. The explainer's code builds the network, helpers and charts. Then
`story.gy` replaces the right panel with a `Story` (`ui.layout(right=story)`), using the
explainer's own functions (`show(c)`, `transition_chart`, `run_cobweb` …). The
original explainer is untouched and keeps working. "Source" shows both files.

## Rules for writing steps

These came out of building the two examples:

1. **`onEnter` sets the whole state the step describes**: the parameter, the mode
   and the highlighted node. It must not rely on the step before it, because readers
   scroll back up and jump around.
2. **Glide, don't jump.** Animate from wherever the graph is to the step's state
   (`glide(c)` steps the mean degree 0.05 at a time; the small world adds or removes one
   shortcut at a time) with `everyPaced`, so new edges flash as they arrive. Big jumps
   go in a few large moves. Each glide stops the one before it.
3. **A step's numbers describe that step, not the live graph.** The next step is on
   screen, faded, before it is current, so live text would show the wrong numbers
   under its heading. The networks are seeded, so compute each step's numbers for
   its own state when the story is built: `largest(1.5)`, `now(10)`, `far(5)`. Live
   text (`Markdown(lambda: …)`) belongs only on steps the reader drives: a running
   simulation, or "Your turn".
4. **Check every claim against the numbers.** The small-world story first said
   "most triangles are still there" at 20 shortcuts, where clustering is 52%. The test
   caught it, and the step moved to 10 shortcuts (74%).
5. **Steps are short**: a heading and one or two short paragraphs. A chart goes in
   the step whose point it makes. Controls go in the last step only.
6. **One idea per step**, in the order of the original's tabs. A tab usually becomes
   two to four steps.
7. **Link back** to the full explainer in the last step, for the controls a story
   leaves out.
8. **Don't start a source line with a value and a full stop** (`{t}. By then…`).
   When the value is a whole number, Markdown reads the line as a numbered list.
9. **Tie fixed wording to a test.** Phrases like "about half" or "rare" are checked
   in `py/tests/test_story_<id>.py`. Wording that depends on the numbers ("all 24 are
   trees" or "22 of 24") is chosen in code.

## Converting an explainer

1. Make `<id>-story/manifest.json` with `"script": ["../<id>/main.gy", "story.gy"]`.
2. In `story.gy`, write `at(...)` helpers that set the state for a step and glide to it,
   then the steps, then `ui.layout(right=Story(...), sizes={"right": 440})`.
3. Add the id to `STORIES` in `index.html`, so the list links it.
4. Tests:
   - `py/tests/test_explainer_stories.py` runs every story's steps automatically.
   - Add a test that checks each step's state and the claims in its text.
   - `web/e2e/explainers.spec.ts` scrolls through every story in the browser
     automatically (`SHOT=dir` saves a screenshot per step).

About an hour per explainer, mostly writing and checking the text.

**Which explainers first.** The best fit is one with a parameter or a process that a
reader can watch change. Those are mostly the models and processes in chapters 11–16:
- the configuration model (still to do), plus the random graph and Barabási–Albert growth (both built);
- percolation (still to do), plus targeted attack and SI/SIR (both built);
- Louvain resolution (still to do), plus Girvan–Newman (built).

Measurement explainers (centralities, matrices) suit stories less well: each one is a
single picture to explore rather than a sequence. A dozen stories over the clearest
explainers would show the format without converting all 108.

## Not done yet

- **Narrow screens.** On a phone, the graph should be pinned at the top with the steps
  scrolling under it. Today the right panel just narrows.
- **Progress and deep links.** There's no "step 3 of 9" marker, and no `#step` in the
  URL to link to a step.
- **Keyboard.** Arrow keys or Page Down move between steps only by scrolling. A
  "next step" key would be clearer.
- **Reduced motion.** The step fading respects `prefers-reduced-motion`. Glides
  don't yet: they should jump straight to the step's state.
- **Charts on faded steps** keep their last drawing until the step is current.
