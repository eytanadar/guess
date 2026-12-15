# Explainers as scrolling stories: plan

The 108 Networks explainers (`web/public/explainers/networks/`) are apps: a graph on
the left and, on the right, tabs of controls, live text and charts. The reader has to
know what to try. A **scrolling story** (scrollytelling) tells the same thing in order:
the reader scrolls through short steps of text, and the graph beside them changes to
match each step. Controls come at the end ("Your turn"), once the reader knows what
they do.

Seventy-two stories are built. The step text follows `styleguides/style-guide-newman.md`.

| Story | Told over | Steps |
|---|---|---|
| `ch11-giant-component-story` | `ch11-giant-component` | c from 0 to 3 with edges arriving; why S = 1 − e^(−cS); only one giant; your turn |
| `ch12-small-world-model-story` | `ch12-small-world-model` | ring; distances from person 0; 1, 5, 10 shortcuts; fully random; the Watts–Strogatz curves; your turn |
| `ch11-random-graph-story` | `ch11-random-graph` | coin tosses; edges arriving; Poisson degrees; triangles; Les Misérables; C shrinking with n; G(n, m) |
| `ch13-barabasi-albert-story` | `ch13-barabasi-albert` | growth node by node; rich get richer; power law; uniform attachment; 3,000 nodes on two axes; hub growth |
| `ch14-girvan-newman-story` | `ch14-girvan-newman` | karate club betweenness; recompute; first split vs the real one; modularity; dendrogram; planted groups |
| `ch15-targeted-attack-story` | `ch15-targeted-attack` | random failure; hubs first; collapse; theory with a cut-off; three networks; acquaintance immunisation |
| `ch16-si-sir-story` | `ch16-si-sir` | SI doubling and the logistic curve; SIR; R₀ and the threshold; dying out by chance; final size |
| `ch12-configuration-model-story` | `ch12-configuration-model` | stubs; first pairs (a self-loop, a multiedge); all pairs vs expected; 1,000 pairings; simplifying; edge probability; Chung–Lu; bigger networks |
| `ch15-random-failure-story` | `ch15-random-failure` | φ falling; the threshold; the giant coming back; theory curve; a network with hubs; real networks' heavy tails |
| `ch14-louvain-resolution-story` | `ch14-louvain-resolution` | Louvain pass by pass; the merged network; done; ring of cliques; why the limit; the curve; γ |
| `ch18-kleinberg-story` | `ch18-kleinberg` | greedy routing; α = 0, 2, 3; contacts at every scale; the sweep over α; α = 2 winning as the grid grows |
| `ch17-synchronization-story` | `ch17-synchronization` | uncoupled clocks; coupling; below and above K_c; partial locking; hubs; the ring; the sweep; shortcuts |
| `ch16-complex-contagion-story` | `ch16-complex-contagion` | two diseases alone and together; the jump; ideas needing two contacts; shortcuts help one and stall the other |
| `ch16-sis-sirs-story` | `ch16-sis-sirs` | SIS endemic level; below threshold; SIRS waves; the spiral; SEIR |
| `ch16-outbreak-percolation-story` | `ch16-outbreak-percolation` | transmission coins; clusters as bond percolation; the giant; small vs large outbreaks; theory; hubs |
| `ch13-price-model-story` | `ch13-price-model` | cumulative advantage; the +a; first movers; α = 2 + a/c; bigger runs; varying a; real citations |
| `ch13-nonlinear-attachment-story` | `ch13-nonlinear-attachment` | γ below, at and above 1; the race for the lead; stretched exponentials; condensation |
| `ch12-excess-degree-story` | `ch12-excess-degree` | following edges; the friendship paradox; seven networks; second neighbours; clustering when rewired |
| `ch08-bfs-story` | `ch08-bfs` | the queue layer by layer; O(m + n) against the naive version; shortest-path tree; all shortest paths |
| `ch08-dijkstra-story` | `ch08-dijkstra` | relaxation; why the closest is final; updates; the heap; the tree; fewest roads vs fewest km; cost |
| `ch07-pagerank-hits-story` | `ch07-pagerank-hits` | the random surfer; the equation; link farms; damping; HITS authorities and hubs |
| `ch14-modularity-story` | `ch14-modularity` | Q for one group, singletons, a random split, the real split; node moving; many starts; KL halves vs free |
| `ch08-maxflow-story` | `ch08-maxflow` | augmenting paths; the residual network; the min cut; cancelling flow backwards; Edmonds–Karp; Menger |
| `ch08-betweenness-algorithm-story` | `ch08-betweenness-algorithm` | counting paths forward; sharing credit backward; one source; summing all sources; cost |
| `ch13-node-copying-story` | `ch13-node-copying` | copying a list; why it is preferential attachment; α = 1 + 1/γ; bigger runs; copying vs Price; more copying |
| `ch13-first-mover-story` | `ch13-first-mover` | early nodes lead; degree ∝ √t; early luck; late arrivals; rank vs age; the average; real papers |
| `ch15-percolation-algorithms-story` | `ch15-percolation-algorithms` | putting nodes back; union–find; the jump; path lengths; bonds; reversed attack; bigger networks |
| `ch14-spectral-modularity-story` | `ch14-spectral-modularity` | the modularity matrix; relaxing; splitting by sign; unsure nodes; repeated bisection; vs Louvain |
| `ch14-sbm-inference-story` | `ch14-sbm-inference` | the planted model; the likelihood; climbing; the best fit; hubs fool the plain model; degree correction |
| `ch17-network-stability-story` | `ch17-network-stability` | a kick dying; the threshold a/κ₁; the leading mode; inhibition; hubs; a second variable |
| `ch07-eigenvector-katz-story` | `ch07-eigenvector-katz` | summing neighbours; power iteration; well-connected friends; zeros in directed networks; Katz; α |
| `ch04-milgram-story` | `ch04-milgram` | one letter; all letters; dropped letters; funnels; the drop-out sweep |
| `ch16-epidemics-on-networks-story` | `ch16-epidemics-on-networks` | SIR on contacts; early spread; a lower, later peak; who escapes; hubs; infecting the well-connected first; clustering |
| `ch16-si-in-time-story` | `ch16-si-in-time` | one outbreak over time; four theories against 40 runs; one first case; loops; hubs; who is infected first |
| `ch17-fixed-points-story` | `ch17-fixed-points` | fixed points on a line; slope and stability; bistability; the phase plane; saddles; centres; spirals |
| `ch18-distributed-search-story` | `ch18-distributed-search` | flooding; random walks; seeking hubs; knowing neighbours' files; typical costs; growing networks |
| `ch18-hierarchical-search-story` | `ch18-hierarchical-search` | groups in a tree; α; a letter arriving; stuck at α = 2; a second hierarchy; giving up; searchability |
| `ch13-growth-variations-story` | `ch13-growth-variations` | extra edges; heavier tails; edge removal; steeper tails; balance; where the formula breaks; the sweep |
| `ch13-optimization-models-story` | `ch13-optimization-models` | cost vs distance; hill climbing to a star; local minima; the complete graph; roads vs airlines |
| `ch12-small-component-sizes-story` | `ch12-small-component-sizes` | the small pieces; generating functions; π₁ to π₃; the series; simulation; below and at the transition |
| `ch14-infomap-story` | `ch14-infomap` | the trapped walker; one code book vs one per group; the map equation; bad divisions; search; karate; mixing |
| `ch14-hierarchical-clustering-story` | `ch14-hierarchical-clustering` | similarity; joining; the dendrogram; cutting it; single, average and complete linkage; planted groups |
| `ch02-power-cascade-story` | `ch02-power-cascade` | load as shortest paths; a failure by chance; the busiest station's cascade; spare capacity; outage sizes |
| `ch03-web-crawler-story` | `ch03-web-crawler` | the store of URLs; breadth-first order; the peak; what a crawl misses; out-components; the archive |
| `ch04-snowball-story` | `ch04-snowball` | hidden populations; waves; degree bias; random walks; weighting by 1/degree; unbiased on average |
| `ch09-em-story` | `ch09-em` | repeated observations; ambiguous counts; Bayes' guess; updates; convergence; few vs many days |
| `ch11-path-lengths-story` | `ch11-path-lengths` | rings growing by c; running out; ln n / ln c; sparse and dense; growing n; what real networks add |
| `ch12-giant-component-story` | `ch12-giant-component` | degrees 1 and 3; the Molloy–Reed transition; solving for u; the sweep; power laws; distances |
| `ch16-sir-sis-in-time-story` | `ch16-sir-sis-in-time` | degree classes; early cases are well connected; SIS endemic state; hubs; dying out vs persisting |
| `ch07-reciprocity-balance-story` | `ch07-reciprocity-balance` | returned nominations; chance; signed networks; balanced triangles; settling into camps; many runs |
| `ch18-web-search-story` | `ch18-web-search` | text match; links; blending; link farms; when spam wins |
| `ch10-small-world-story` | `ch10-small-world` | rings from Valjean; pair distances; the diameter; the power grid; airports; random networks |
| `ch11-small-components-story` | `ch11-small-components` | all trees below c = 1; the size formula; growing towards the edge; the s^(−3/2) tail; the giant; the spike |
| `ch12-generating-functions-story` | `ch12-generating-functions` | g₀ as a packed list; its slope; z as a test; sums; excess degree; second neighbours; a real network |
| `ch10-power-law-properties-story` | `ch10-power-law-properties` | record values; moments that never settle; steep and shallow tails; top-heavy networks |
| `ch10-degree-distributions-story` | `ch10-degree-distributions` | histograms; log–log noise; log bins; cumulative; fitting α; is it a power law; samples |
| `ch07-assortativity-story` | `ch07-assortativity` | mixing by grade; the mixing matrix and r; by age and by degree; disassortative networks; shuffles |
| `ch07-closeness-betweenness-story` | `ch07-closeness-betweenness` | distance rings; closeness's narrow range; splitting credit over paths; brokers; harmonic closeness |
| `ch09-measurement-error-story` | `ch09-measurement-error` | missed edges; spurious edges; unsurveyed people; merged nodes; which measures survive |
| `ch14-measuring-performance-story` | `ch14-measuring-performance` | benchmarks; NMI; blurring groups; comparing measures; collapse; real networks' metadata |
| `ch02-traceroute-story` | `ch02-traceroute` | time to live; a route hop by hop; one source's tree; more sources; what the map misses |
| `ch03-recommender-story` | `ch03-recommender` | ratings as a bipartite network; similar people; recommendations; thin evidence; testing |
| `ch16-two-diseases-story` | `ch16-two-diseases` | percolation; disease 1 takes the hubs; the residual network; starving disease 2; thresholds; coinfection |
| `ch17-spectra-story` | `ch17-spectra` | the semicircle; the leading eigenvector; hubs set κ₁; Laplacian gap; bottlenecks; normalised spectrum |
| `ch12-other-models-story` | `ch12-other-models` | directed bow ties; bipartite projections; acyclic networks; clustered model; block models and their limit |
| `ch14-other-structure-story` | `ch14-other-structure` | overlapping circles; link communities; cliques; core and periphery; ranking; latent space |
| `ch07-clustering-story` | `ch07-clustering` | triangles over triples; tight groups and hubs; clustering by degree; degree-preserving shuffles |
| `ch07-similarity-story` | `ch07-similarity` | structural equivalence; cosine, Jaccard, Pearson; regular equivalence; roles |
| `ch09-correcting-story` | `ch09-correcting` | hiding links; Adamic–Adar; preferential attachment; every method; splitting and merging names |
| `ch06-laplacian-story` | `ch06-laplacian` | L = D − A; λ₂ and cuts; the Fiedler split; spectral drawing; random walks; resistors |
| `ch06-walks-paths-story` | `ch06-walks-paths` | walks as matrix powers; distance as the first non-zero count; paths against walks; loops and triangles |
| `ch08-complexity-story` | `ch08-complexity` | O(…); sparse networks; search; pairs and triples; measured times; what faster computers buy |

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
10. **Stop the story's timers first in every `onEnter`.** A glide still running when the
    next step switches networks crashed one story in the browser. Test it by leaving a
    step mid-glide and entering one on another network.
11. **Expect the browser to differ.** Pyodide's networkx can draw different random
    networks and eigenvectors with the opposite sign. Compute the text when the story
    loads and pick wording from the numbers, so it stays true in the browser too.
12. **Look nodes up by name after a network reloads**; handles from before point at
    nodes no longer on screen.
13. **Make highlights visible on the dark theme** (yellow, amber or cyan, not black), and
    give the story its own status line if the explainer's doesn't change between steps:
    the browser test watches it.
14. **Don't name story globals like nodes.** Loading a network makes each node name a
    variable (the airport network has `FAR`), which silently overwrites a story's
    variable of the same name.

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
- the configuration model, the random graph and Barabási–Albert growth (all built);
- percolation, targeted attack and SI/SIR (all built);
- Louvain resolution and Girvan–Newman (both built), plus Kleinberg search and synchronization (both built).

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
