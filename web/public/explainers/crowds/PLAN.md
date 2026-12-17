# Explainers for Easley & Kleinberg, *Networks, Crowds, and Markets*: plan

A second series next to [../networks/](../networks/PLAN.md) (Newman's *Networks*).
Same format: `<id>/manifest.json` + `<id>/main.gy`, opened as
`/app/?app=explainers/crowds/<id>/manifest.json`, and a scrolling story in
`<id>-story/` (`["../<id>/main.gy", "story.gy"]`). `index.html` here lists them.
Ids use the book's chapter numbers; they must not repeat an id in `../networks/`
(a test checks).

How this series was chosen, and which of the book's chapters the Networks
series already covers: [docs/CROWDS_PLAN.md](../../../../docs/CROWDS_PLAN.md).
The economics-only chapters (auctions, sponsored search, network effects,
markets and information, voting, property rights) are left out.

**Writing style (required).** All reader-facing text in a new or changed explainer or story (Markdown, labels, chart titles, status lines) follows [styleguides/style-guide-newman.md](../../../../styleguides/style-guide-newman.md), with [styleguides/critique.md](../../../../styleguides/critique.md) for sentence structure, unless the request says otherwise. Anyone briefed to write an explainer, including a subagent, reads both guides first.

**Rules.** Everything is written in our own words with our own or bundled data
(`cookbooks/data`, `makeSample(...)`, generators); nothing is copied from the
book's text, figures or exercises. The explainer conventions in
`../networks/PLAN.md` (readable labels, visible state changes, highlighted
edges for processes, `everyPaced` simulations, live charts, Simulate buttons,
multi-component layout, growing networks with `revealUpTo`) and the story
conventions in `docs/SCROLLY_PLAN.md` apply. Link to related explainers in
either series with `[text](?app=explainers/<series>/<id>/manifest.json)`.

**Tests.** `py/tests/test_crowds_*.py` drives each explainer's controls under
CPython (`from tests.test_explainers import App`; `App` finds the folder by id).
`py/tests/test_explainers.py` and `test_explainer_stories.py` run every
script and every story step in both series; `web/e2e/explainers.spec.ts`
opens each in the browser.

Status: **planned** → **built** → **checked**.

---

### Ch. 3 Strong and weak ties

**`ch03-weak-ties`: Triadic closure and weak ties** · built
- *Idea:* two people with a common friend tend to become friends; bridges and local bridges; a local bridge's span; strong triadic closure means local bridges are weak ties; neighborhood overlap rises with tie strength.
- *Reader:* watches triangles close over time on a small social network (closing probability against number of common friends, live chart); marks strong and weak ties and checks strong triadic closure; finds local bridges and their spans; on a network with tie strengths, sees overlap against strength, and what removing strongest-first vs weakest-first does to the giant component.

**`ch03-structural-holes`: Embeddedness and structural holes** · built
- *Idea:* an edge's embeddedness (common neighbors); a node whose ties all have high embeddedness lives in a closed group; a node spanning structural holes links groups that are otherwise apart, gets early, varied information, and controls its flow.
- *Reader:* clicks an edge to see its embeddedness; clicks a node to compare a closed-group member with a broker (constraint/effective size, betweenness); removes a broker and sees the groups separate.

### Ch. 4 Networks in their surrounding contexts

**`ch04-selection-influence`: Selection and social influence** · built
- *Idea:* homophily arises from selection (similar people connect) and from influence (connected people become similar); affiliation networks: focal closure (two people in the same focus become friends) and membership closure (people join their friends' foci).
- *Reader:* an affiliation network of people and activities evolves step by step; toggles selection-only, influence-only and both; watches a homophily measure over time; sees focal and membership closure probabilities rise with the number of shared foci/friends.

**`ch04-schelling`: The Schelling model** · built
- *Idea:* agents of two types on a grid each want at least t of their neighbors to be like them; unhappy agents move; even t = 1/3 produces strong segregation.
- *Reader:* a grid of agents (nodes on a lattice, color = type, outline = unhappy); a threshold slider; Run moves unhappy agents (slow-fast-slow); live chart of the share of like neighbors; Simulate sweeps t.

### Ch. 5 Positive and negative relationships

**`ch05-weak-balance`: Weak structural balance** · built
- *Idea:* strong balance (every triangle has 1 or 3 positive edges) gives two camps; weak balance only forbids two-positive-one-negative triangles and allows several mutually hostile camps; a complete signed network is weakly balanced iff its nodes split into groups, positive inside, negative between.
- *Reader:* a complete signed network of a few countries or clubs; flips signs by clicking edges; sees which triangles break strong and weak balance; a button finds the camps when weakly balanced; contrasts with ch07-reciprocity-balance in the Networks series.

### Ch. 6–7 Games and evolutionary games

**`ch07-evolutionary-games`: Evolutionary games on a network** · built
- *Idea:* payoffs from a game (prisoner's dilemma, a coordination game, hawk–dove) played with every neighbor; strategies spread by imitation of better-scoring neighbors; on a lattice or clustered network, cooperators survive in clusters where they would die out in a well-mixed population.
- *Reader:* picks a game and its payoff (temptation b); runs imitation dynamics on a lattice and on a random network; live chart of the cooperator share; Simulate sweeps b; compares with the well-mixed prediction.

### Ch. 8 Network traffic

**`ch08-braess`: Braess's paradox** · built
- *Idea:* drivers each pick their own fastest route; travel time on a road grows with the number of cars on it; the equilibrium can be worse than the social optimum, and adding a zero-time road can make everyone slower.
- *Reader:* the four-node road network with two routes; cars choose routes one at a time (best response) until no one wants to switch; a toggle adds the shortcut; live chart of everyone's travel time; compares equilibrium with the optimum; a slider for the number of cars.

### Ch. 10–12 Markets and power on networks

**`ch10-matching-markets`: Matching markets** · built
- *Idea:* bipartite graphs of people and items; a perfect matching exists iff there is no constricted set (Hall's theorem); valuations, preferred-seller graphs, and market-clearing prices found by raising prices on constricted sets; the result maximizes total value.
- *Reader:* clicks to add/remove acceptable pairs and sees a perfect matching or a constricted set highlighted; then with valuations, steps through the price-raising procedure until the preferred-seller graph has a perfect matching; payoffs and total value shown.

**`ch11-intermediaries`: Trading through intermediaries** · built
- *Idea:* buyers and sellers connected only through traders who post bid and ask prices; competition between traders drives profits to zero; a trader with a monopoly on a seller or buyer earns a profit; equilibria are efficient.
- *Reader:* a trading network of sellers, traders and buyers; prices on the edges; computes an equilibrium for the network (by the explainer's own procedure); toggles edges to give a trader a monopoly and sees its profit appear.

**`ch12-network-exchange`: Power in exchange networks** · built
- *Idea:* each node can make one exchange with a neighbor, splitting a fixed value; outside options give power; on a 3-node path the middle node gets almost everything, on a 4-node path less; stable outcomes and the balanced (Nash bargaining) outcome.
- *Reader:* picks a small network (2-, 3-, 4-, 5-node paths, a star, a stem graph); computes a balanced outcome by iterating Nash bargaining with outside options; edge thickness = matching, node labels = share; compares predicted shares.

### Ch. 16 Information cascades

**`ch16-information-cascades`: Information cascades** · built
- *Idea:* people choose in sequence, each with a private signal and seeing earlier choices; once two more choices lean one way than the other, later people ignore their own signal; cascades start quickly and can be wrong; public information can break them.
- *Reader:* runs the sequence (each person a node in a line, color = choice, outline = signal), with a signal-accuracy slider; sees the cascade start; Simulate counts how often cascades are wrong; optionally runs the same on a network where people see only their neighbors.

### Ch. 18 Power laws and rich-get-richer

**`ch18-popularity`: Unpredictable popularity and the long tail** · built
- *Idea:* when people copy others' choices, popularity becomes unequal and unpredictable: the same songs in several separate "worlds" end up ranked differently; with copying turned off, quality decides; the long tail of niche items.
- *Reader:* several parallel worlds of listeners choosing among songs with a copying weight slider; charts of final rankings per world; inequality (Gini) against copying; a rank–popularity (long tail) chart.

### Ch. 19 Cascading behavior in networks

**`ch19-threshold-cascades`: Cascades as a coordination game** · built
- *Idea:* adopting B pays when a share q of your neighbors use B (q from the coordination payoffs); start from initial adopters and spread; a cascade stops exactly at a cluster of density greater than 1 − q; cascade capacity: the largest q a network lets spread from a finite set.
- *Reader:* picks initial adopters by clicking; a q slider; runs the spread step by step (new adopters and the edges that convinced them highlighted); sees the blocking cluster outlined; Simulate sweeps q on several networks.

**`ch19-collective-action`: Collective action and common knowledge** · built
- *Idea:* each person will join a protest only if at least k people (including them) join; people know only their neighbors' thresholds; whether action happens depends on who knows what, not just how many are willing; common knowledge.
- *Reader:* a small network with thresholds as labels; checks whether a group can be sure enough people will act (from each person's local knowledge); rewires one edge and sees the answer change.

### Ch. 20 The small-world phenomenon

**`ch20-core-periphery`: Core–periphery structure and search** · built
- *Idea:* social networks have a dense, well-connected core of high-status people and a sparse periphery; short paths often run through the core; decentralized search from the periphery struggles to reach it.
- *Reader:* a generated core–periphery network; greedy searches between periphery and core nodes with highlighted paths; success and length charts for searches core-to-core, core-to-periphery, periphery-to-periphery; links to ch18-kleinberg and ch04-milgram in the Networks series.

### Ch. 21 Epidemics

**`ch21-concurrency`: Concurrency** · built
- *Idea:* partnerships have start and end times; the same set of partnerships, overlapping in time (concurrent) rather than one after another, lets an infection reach many more people, because it can only travel forward in time.
- *Reader:* a contact network with time-stamped edges (edge labels = time windows); chooses serial vs concurrent timing for the same edges; seeds an infection and sees which nodes are reachable by time-respecting paths; Simulate compares outbreak sizes.

**`ch21-coalescence`: Genealogy and coalescence** · built
- *Idea:* tracing ancestry backward, lineages merge (coalesce); with a fixed population size every line eventually merges into one most recent common ancestor (as for mitochondrial DNA); the time to coalesce grows with population size.
- *Reader:* a Wright–Fisher population drawn as generations in rows (nodes) with parent edges; picks present-day individuals and highlights their ancestral lines merging; a chart of the number of lineages going back; Simulate the time to the common ancestor against population size.
