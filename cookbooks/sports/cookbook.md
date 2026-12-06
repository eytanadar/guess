---
title: "GUESS for Sports"
subtitle: "Passing networks on the pitch, who makes and receives the play, link players and flow, team shape match by match, passing motifs and ranking a league, with a match-analysis board"
---

# Why networks?

A team sport is cooperation under opposition. Eleven players have to
keep the ball and move it forward, and what makes a team more than its
players is how they connect. The network view asks questions that
individual statistics can't:

- Who does the team play through? Who receives the ball most?
- Who links the defence to the attack?
- Is the team a star around one playmaker, or a web where everyone passes to everyone?
- Did the style change from match to match, and did it go with the chances created?
- Which short passing patterns does the team repeat?
- Given who beat whom, which team is best?

This book assumes the Kitchen. Its main dataset is a **simulated**
tournament: every completed pass one team made in seven matches, from
the group stage to the final. The method follows Clemente, Martins and
Mendes, *Social Network Analysis Applied to Team Sports Analysis*
(Springer, 2016):

- **Nodes are tactical positions, not players.** `GK`, `RB`, `RCB` and
  so on, each with a `role`: GK goalkeeper, ED external defender, CD
  central defender, CM central midfielder, EM external midfielder, FW
  forward. A substitute takes over a position, so substitutions don't
  add nodes.
- **Edges run from passer to receiver.** Each row of the pass log is one
  pass, and the log keeps the *possession* (attacking unit) the pass
  belongs to and how that possession ended (`goal`, `shot` or `lost`).
- **Weight is the number of passes.** Merging a log's repeated pairs
  gives a weighted directed network, the book's *weighted digraph*.

Real event data, such as the open data some providers publish, has the
same shape once you keep the completed passes: one row per pass, with
the passer, the receiver and the time.

# Passing networks

## Build a passing network from a pass log [Basic]{.level}

**You want** the team's passing network: who passed to whom, and how often.

::: ingredients
**Ingredients:** `makeFromCSV` · `simplify` · `highest`
:::

```python
makeFromCSV("france-passes.csv", "france-players.csv", directed=True)
print(len(g.edges), "passes")
simplify()
print(len(g.edges), "links")
for e in highest(weight, 5): print(e.node1.name, "->", e.node2.name, int(e.weight))
```

**How it works.** `makeFromCSV(edges, nodes)` reads the pass log as an
edge table (its `Source` and `Target` columns are the passer and the
receiver) and the positions as a node table. The log's other columns
(`game`, `half`, `minute`, `possession`, `seq`, `end`) become edge
fields, one value per pass. `simplify()` then merges the 2,248 passes
between the same two positions, in the same direction, into 107 links
whose `weight` is how many passes they carry. The busiest link is
between the two central midfielders (`LCM` → `RCM`, 146 passes, and 135
back), and the next ones are the defenders feeding them.

**Pitfalls.**

- `simplify()` keeps the first pass's values of the other fields
  (`game`, `minute` and so on), which then mean nothing. Filter the log
  first (*One match, one half*), then merge.
- Don't call a field `match` or `round`: a GUESS command (`match`, for
  pattern search) or a Python built-in of that name hides it. That's why
  this log's column is `game`.

## Draw it on the pitch [Basic]{.level}

**You want** the classic passing-network picture: each position where it
plays, sized by how much of the ball it gets, with the strongest links
thickest.

::: ingredients
**Ingredients:** `setBackgroundImage` · `resize` · `colorize` · `visible`
:::

```python
makeFromCSV("france-passes.csv", "france-players.csv", directed=True)
simplify()
setBackgroundImage("pitch.svg")
addNodeField("received", INTEGER, 0)
for n in g.nodes: n.received = int(sum(e.weight for e in n.getInEdges()))
resize(received, 14, 44)
colorize(role)
resize(weight, 0.5, 9)
(weight < 25).visible = False
g.nodes.labelvisible = True
legendFor(role)
center()
```

![The tournament's passing network on the pitch, attacking left to right: links of fewer than 25 passes hidden](img/sports-pitch.png)

**How it works.** The positions table gives each position an `x` and
`y`: its average place on the pitch, 10 pixels to the metre, so it lines
up with `pitch.svg`, a 1050 × 680 pitch drawing behind the graph.
Don't run a layout: here the positions *are* the data. The node size
counts passes received (the sum of the weights of a node's incoming
links), and `resize(weight)` sets the edge widths. Hiding the links of
fewer than 25 passes leaves the team's skeleton: the ball goes from the
centre-backs to the two central midfielders, who pass to each other and
out to the wings. The forwards and the goalkeeper are small. The ball
rarely goes back to the goalkeeper, and the forwards get it only at the
end of a move.

**Pitfalls.** A threshold changes the story. Pick it with the data in
view (`table(g.edges, sort=weight)`) and say what it is in the caption.

## One match, one half [Basic]{.level}

**You want** the network of a single match or a single half, not the
whole tournament.

::: ingredients
**Ingredients:** `remove` · `simplify` · `density`
:::

```python
makeFromCSV("france-passes.csv", "france-players.csv", directed=True)
_ = remove(game != 7)
print(g.edges[0].opponent, g.edges[0].stage, len(g.edges), "passes")
_ = remove(half != 2)
simplify()
print(len(g.edges), "links in the second half, density", round(density(), 2))
```

**How it works.** `game != 7` is the set of passes from the other
matches, and `remove` deletes them. What's left is the final against
Carrow: 280 passes. Removing the first half leaves 145 passes, which
`simplify()` merges into 67 links: density 0.61, so 61 % of the 110
possible passer-receiver pairs were used. The tournament as a whole used
107 (0.97). One half is a small sample. Most pairs that never connected
in it would have connected in a longer one.

**Variations.**

- `with scratch():` around the filtering measures a match and then puts
  the whole log back, as *Team shape, match by match* does.
- `remove(minute < 75)` keeps the last quarter of an hour.

# Players

## Who makes the passes, and who receives them? [Basic]{.level}

**You want** each position's share of the passing, both ways.

::: ingredients
**Ingredients:** `getOutEdges` · `getInEdges` · `table`
:::

```python
makeFromCSV("france-passes.csv", "france-players.csv", directed=True)
simplify()
total = sum(e.weight for e in g.edges)
addNodeField("made", DOUBLE, 0)
addNodeField("received", DOUBLE, 0)
for n in g.nodes:
    n.made = round(100 * sum(e.weight for e in n.getOutEdges()) / total, 1)
    n.received = round(100 * sum(e.weight for e in n.getInEdges()) / total, 1)
g.nodes >> table(role, made, received, outdegree, indegree, sort=received)
```

**How it works.** Clemente and colleagues call these *degree
centrality* (passes made: the weights of the outgoing links) and
*degree prestige* (passes received: the incoming ones). Here they're
percentages of the team's passes. The central midfielders lead both,
with about 17 % of the passes received each. The goalkeeper receives
under 1 %, and the forwards receive (5–6 %) much more than they pass on
(under 2 %): they're where the moves end. `outdegree` and `indegree`
count links, not passes. In a dense passing network almost every
position passes to almost every other, so those barely vary; the
weights carry the information.

**Pitfalls.** Shares depend on the team's style. A possession team's
centre-backs have big numbers because they recycle the ball, not
because they create anything. Compare positions within a team, or the
same position across matches.

## Who links the play? [Intermediate]{.level}

**You want** the positions the ball passes *through*: betweenness and
closeness, with the passing weights taken into account.

::: ingredients
**Ingredients:** `betweenness` · `toNetworkX` · `setField`
:::

```python
makeFromCSV("france-passes.csv", "france-players.csv", directed=True)
simplify()
import networkx as nx
G = toNetworkX()
for a, b, d in G.edges(data=True):
    d["distance"] = 1 / d["weight"]
setField(nx.betweenness_centrality(G, weight="distance"), "link_play")
setField(nx.closeness_centrality(G, distance="distance"), "near")
g.nodes >> table(role, betweenness, link_play, near, sort=link_play)
```

**How it works.** Plain `betweenness` counts shortest paths in steps,
and in a network where nearly every pair is linked directly almost no
shortest path goes through anyone: the values are tiny and much the
same. Weighted versions treat a link as *short* when it carries many
passes, `distance = 1 / weight`, so the routes the ball actually takes
count. networkx computes them on `toNetworkX()`'s copy, and `setField`
brings them back as fields. Now the central midfielders stand out as
the team's link players (`link_play`), followed by the centre-backs,
and `near` (closeness on the same distances) puts the midfield at the
centre of the team.

**Pitfalls.** There are several conventions for the distance (1 /
weight, max weight − weight, −log of the share of a player's passes).
They agree on the leaders and disagree in the middle of the table.
Report which you used.

## Where does the ball end up? [Intermediate]{.level}

**You want** a measure that rewards receiving from important players,
not just receiving often.

::: ingredients
**Ingredients:** `pagerank` · `eigenvector` · `highest`
:::

```python
makeFromCSV("france-passes.csv", "france-players.csv", directed=True)
simplify()
for n in highest(pagerank, 11): print(n.name, n.role, round(n.pagerank, 3), round(n.proximity_prestige, 2))
```

**How it works.** PageRank follows the ball: each pass is a vote for
the receiver, weighted by the passes on the link, and a vote counts for
more when it comes from a position that is itself voted for. Peña and
Touchette (2012) used it to rank players in a World Cup. GUESS's
`pagerank` uses the `weight` field. The central midfielders lead, then
the external midfielders and the centre-backs. `proximity_prestige` is
the book's other prestige measure: how close, in steps, everyone who
can reach a position is. In a network this dense it's near 1 for
everyone, which is why weighted measures matter in sport.

## Do positions differ? [Intermediate]{.level}

**You want** to test whether a position's centrality really differs
from another's, using every match as a replication, as the book's case
study does with an analysis of variance.

::: ingredients
**Ingredients:** `newGraph` · `addNode` · `addDirectedEdge` · `nodeAnova`
:::

```python
makeFromCSV("france-passes.csv", "france-players.csv", directed=True)
passes = [(e.game, e.node1.name, e.node2.name) for e in g.edges]
roles = {n.name: n.role for n in g.nodes}
newGraph("by game")
addNodeField("position", VARCHAR, None)
addNodeField("group", VARCHAR, None)
for k, a, b in passes:
    for p in (a, b):
        addNode(f"{p}@{k}", position=p, group=roles[p])
    addDirectedEdge(f"{a}@{k}", f"{b}@{k}")
simplify()
addNodeField("received", DOUBLE, 0)
for n in g.nodes: n.received = sum(e.weight for e in n.getInEdges())
print(len(g.nodes), "position-matches")
r = nodeAnova(received, group, seed=1)
for k, v in sorted(r["means"].items(), key=lambda kv: -kv[1]): print(k, v)
```

**How it works.** One match gives one value per position: 11 numbers
for 6 roles, too few to test anything. The trick is a graph with a node
per position *per match* (`RB@3` is the right-back in game 3), built
from the pass log with `addNode` and `addDirectedEdge`. Each match is
its own component, so a node's passes received are its passes in that
match. `nodeAnova(received, group)` asks whether the roles differ more
than chance: F is large (p < 0.001 from 1,000 shuffles), and the roles
explain about three quarters of the variance (`r2`). The means rank
central midfielders first (about 55 passes received a match) and the
goalkeeper last (about 3), as in Clemente and colleagues' Argentina
case study.

**Pitfalls.** The two players in a role aren't independent of each
other, and neither are a team's matches. The permutation p-value
assumes the position-matches are exchangeable. Treat it as a guide, not
a verdict, and look at the effect size.

**Variations.** Do the same for weighted betweenness, computed per
component on the stacked graph, or for `pagerank`.

## Who is in the moves that end in a shot? [Intermediate]{.level}

**You want** a measure tied to outcomes: how often each position takes
part in a possession that ends in a shot.

::: ingredients
**Ingredients:** `groupBy` · edge fields · `addNodeField`
:::

```python
makeFromCSV("france-passes.csv", "france-players.csv", directed=True)
chains = groupBy(g.edges, possession)
shooting = [c for c in chains if c[0].end != "lost"]
print(len(chains), "possessions,", len(shooting), "ended in a shot")
addNodeField("flow", DOUBLE, 0)
addNodeField("involved", DOUBLE, 0)
for n in g.nodes:
    takes_part = lambda c: any(n in (e.node1, e.node2) for e in c)
    n.flow = round(sum(1 for c in shooting if takes_part(c)) / len(shooting), 2)
    n.involved = round(sum(1 for c in chains if takes_part(c)) / len(chains), 2)
g.nodes >> table(role, flow, involved, sort=flow)
```

**How it works.** `groupBy(g.edges, possession)` cuts the log into
attacking units, one list of passes each. Duch, Waitzman and Amaral
(2010) scored players by the share of the team's shooting possessions
they took part in, their *flow centrality*. `flow` is that share, and
`involved` the share of all possessions. A position whose `flow` is
well above its `involved` turns up more in the moves that go somewhere.
Here that's the forwards and external midfielders: they're in about
twice the share of shooting moves as of moves overall. The centre-backs
are in many possessions, but not more often in the dangerous ones.

**Pitfalls.** A pass log doesn't hold the shot itself or the dribble
before it, so the last passer and the shooter may be the same person.
Event data with shots and carries gives a fuller chain.

# The team

## Team shape, match by match [Intermediate]{.level}

**You want** the whole-network measures of every match side by side:
how many links, how dense, how clustered, how centralised.

::: ingredients
**Ingredients:** `scratch` · `density` · `averageClustering` · `centralization` · `diameter`
:::

```python
makeFromCSV("france-passes.csv", "france-players.csv", directed=True)
rows = []
for k in range(1, 8):
    with scratch():
        _ = remove(game != k)
        first = g.edges[0]
        shots = len({e.possession for e in g.edges if e.end != "lost"})
        passes = len(g.edges)
        simplify()
        rows.append({"game": k, "against": first.opponent, "stage": first.stage, "passes": passes,
                     "links": len(g.edges), "density": round(density(), 2),
                     "clustering": round(averageClustering(), 2), "diameter": diameter(),
                     "centralization": round(centralization(outdegree), 2), "shots": shots})
rows >> table
```

**How it works.** `with scratch():` keeps one match, measures it and
then restores the whole log for the next. The measures are the book's
macro level: *total links* (how many of the 110 passer-receiver pairs
were used), *density* (the same as a share), *clustering* (how often a
position's partners pass to each other) and *diameter* (the most passes
the ball needs between any two positions). Patient matches, such as the
second group game, have the most passes and links. The round of 16 and
the final, where the team played more directly, have fewer passes,
fewer links and a lower density.

**Pitfalls.** Total links and density measure the same thing on a
fixed set of 11 nodes; report one. And none of these numbers say who
won.

## Star or web? [Basic]{.level}

**You want** one number for how much the team relies on a few players.

::: ingredients
**Ingredients:** `centralization` · `pagerank`
:::

```python
makeFromCSV("france-passes.csv", "france-players.csv", directed=True)
simplify()
print("out-degree", round(centralization(outdegree), 2))
print("in-degree", round(centralization(indegree), 2))
print("pagerank", round(centralization(pagerank), 2))
```

**How it works.** Freeman's centralization is 1 for a star, where all
the passing goes through one node, and 0 when every node is equally
central. Over the tournament the team is a web on links (in-degree
0.03: everyone receives from almost everyone) and moderately
centralised on PageRank (0.43), because the weights favour the two
central midfielders. Fewell and colleagues (2012) found the opposite
in basketball: some NBA teams inbound to the point guard most of the
time, a clear star. On counted links, a team that uses every pair
looks equal however lopsided the volumes are, so use a weighted measure.

# Patterns

## Passing motifs [Intermediate]{.level}

**You want** the short passing patterns the team repeats: back and
forth between two players, or the ball moving on to someone new each time.

::: ingredients
**Ingredients:** `groupBy` · `sorted` · edge fields
:::

```python
makeFromCSV("france-passes.csv", "france-players.csv", directed=True)

def pattern(three):
    letters = {}
    for p in [three[0].node1] + [e.node2 for e in three]:
        letters.setdefault(p, "ABCD"[len(letters)])
    return "".join(letters[p] for p in [three[0].node1] + [e.node2 for e in three])

counts = {}
for chain in groupBy(g.edges, possession):
    chain = sorted(chain, key=lambda e: e.seq)
    for i in range(len(chain) - 2):
        m = pattern(chain[i:i + 3])
        counts[m] = counts.get(m, 0) + 1
total = sum(counts.values())
for m, c in sorted(counts.items(), key=lambda kv: -kv[1]): print(m, c, f"{100 * c / total:.0f}%")
```

**How it works.** Gyarmati, Kwak and Rodriguez (2014) described a
team's style by its *flow motifs*: every run of three consecutive
passes in a possession, written by who touches the ball. ABAB is a
give-and-go repeated, ABAC a one-two and then on, ABCA a triangle back
to the start, ABCB a return to the second player, ABCD four different
players. `pattern` gives each player a letter in the order they first
touch the ball. ABCD is the most common pattern here, then ABCB and
ABCA. A team that kept the ball in tight triangles would show more
ABCA, and one that played one-twos more ABAB and ABAC.

**Pitfalls.** Motif counts need a baseline. Compare teams, or matches,
or the counts in a randomised log, before calling a pattern a style.

**Variations.** `temporalMotifs` counts three-event motifs in any
timed network, here with an edge field that orders the passes (such as
`possession * 100 + seq`).

## Ranking teams from results [Intermediate]{.level}

**You want** to rank the teams of a league from who beat whom, so that
beating a strong team counts for more.

::: ingredients
**Ingredients:** `newGraph` · `addDirectedEdge` · `pagerank` · `rankNodes`
:::

```python
import csv
newGraph("league")
addNodeField("points", INTEGER, 0)
for r in csv.DictReader(open("premier-league-2017-18.csv")):
    home, away = addNode(r["home"]), addNode(r["away"])
    hg, ag = int(r["home_goals"]), int(r["away_goals"])
    if hg == ag:
        home.points += 1
        away.points += 1
    else:
        winner, loser = (home, away) if hg > ag else (away, home)
        winner.points += 3
        addDirectedEdge(loser, winner, weight=abs(hg - ag))
simplify()
rankNodes(endorsements=True)
for n in highest(points, 20): print(n.name, n.points, round(n.pagerank, 3), round(n.rank, 2))
```

**How it works.** Each win becomes an edge from the loser to the
winner, weighted by the goal margin: a loss is a vote for the team that
beat you. `pagerank` passes those votes on, so a win over a team that
wins a lot is worth more: Radicchi (2011) ranked a century of tennis
players this way. `rankNodes(endorsements=True)` fits SpringRank
instead, a ladder on which most edges point upwards. In a double round
robin like this one everyone plays everyone, so points are already
fair, and the three rankings mostly agree; they part where a team's
points come from beating weak teams. Network rankings earn their keep
when schedules are unbalanced: college leagues, tennis, international
friendlies.

**Pitfalls.** Draws make no edge here, so a team that draws a lot has
less to go on. Give each side a half-weight edge to the other for a
draw if draws matter in your sport.

# Case study

## Case study: did patient play create chances? [Intermediate]{.level}

```python
makeFromCSV("france-passes.csv", "france-players.csv", directed=True)
import numpy as np
passes, links, shots = [], [], []
for k in range(1, 8):
    with scratch():
        _ = remove(game != k)
        passes.append(len(g.edges))
        shots.append(len({e.possession for e in g.edges if e.end != "lost"}))
        simplify()
        links.append(len(g.edges))
print("links and shots", round(np.corrcoef(links, shots)[0, 1], 2))
print("passes and shots", round(np.corrcoef(passes, shots)[0, 1], 2))
```

Clemente and colleagues' case study of Argentina at the 2014 World Cup
found that matches with more links had *fewer* shots (r = −0.76 over 7
matches): patient circulation, not volume of attempts. This simulated
team was built the other way round. Its direct matches end more
possessions early, often in a shot, and its patient matches pass more
before losing the ball. The correlation over its 7 matches is again
negative. With 7 matches, though, a correlation of that size can come
from chance, and the book says so: one team's tournament suggests a
hypothesis, and a league season of many teams tests it.

# Capstone

## Capstone: a match-analysis board [Advanced]{.level}

**The problem.** A coach wants to look at the passing network the way
an analyst does after a match: pick the match and the half, hide the
minor links, click a player to see their passing, and read the team's
numbers as they change. This recipe builds a small board:

- the passing network on the pitch, positions sized by passes received;
- drop-downs for the match (or the whole tournament) and the half;
- a slider for the fewest passes a link needs to be drawn;
- click a position to show only its passes, with its numbers in the status bar;
- a summary line: passes, links, density and centralization.

```python
makeFromCSV("france-passes.csv", "france-players.csv", directed=True)
setBackgroundImage("pitch.svg")
games = {}
for e in g.edges:
    games.setdefault(e.game, f"{e.game}: {e.opponent} ({e.stage})")
passes = [(e.game, e.half, e.node1, e.node2) for e in g.edges]
_ = remove(g.edges)
addNodeField("received", INTEGER, 0)
colorize(role)
legendFor(role)
g.nodes.labelvisible = True
state = State(focus=None)

def rebuild(*_):
    remove(g.edges)
    pick = game_box.value
    k = None if pick == "all matches" else int(pick.split(":")[0])
    h = {"both halves": None, "first half": 1, "second half": 2}[half_box.value]
    counts = {}
    for gm, hf, a, b in passes:
        if (k is None or gm == k) and (h is None or hf == h):
            counts[(a, b)] = counts.get((a, b), 0) + 1
    for (a, b), w in counts.items():
        addDirectedEdge(a, b, weight=w)
    for n in g.nodes:
        n.received = int(sum(e.weight for e in n.getInEdges()))
    resize(received, 14, 44)
    resize(weight, 0.5, 9)
    redraw()
    total = sum(counts.values())
    summary.text = (f"{total} passes, {len(g.edges)} links, density {density():.2f}, "
                    f"centralization {centralization(pagerank):.2f}")

def redraw(*_):
    for e in g.edges:
        e.visible = e.weight >= cutoff.value and (state.focus is None or state.focus in (e.node1, e.node2))

def focus(n):
    state.focus = None if state.focus is n else n
    redraw()
    if state.focus:
        made = int(sum(e.weight for e in n.getOutEdges()))
        StatusBar.setStatus(f"{n.name} ({n.role}): made {made}, received {n.received}")

game_box = Dropdown(["all matches"] + [games[k] for k in sorted(games)], label="match", onChange=rebuild)
half_box = Dropdown(["both halves", "first half", "second half"], label="half", onChange=rebuild)
cutoff = Slider(1, 40, 5, label="fewest passes per link", onChange=redraw)
summary = Label("")
ui.dock(Panel("Match analysis", game_box, half_box, cutoff, summary, position="bottom"))
graphevents.clickNode = focus
rebuild()
center()
```

![The match-analysis board: the final, second half](img/app-sports.png)

**How it works.**

- **The log stays in Python.** `passes` keeps every pass's match, half,
  passer and receiver. `rebuild()` removes the drawn links and adds one
  weighted link per pair for the selected match and half, so the graph
  always shows exactly the selection.
- **Drawing.** Positions keep the places from the positions table, on
  `pitch.svg`. `resize` sizes nodes by passes received and links by
  weight, and `redraw()` hides links under the slider's cutoff.
- **Clicking.** `graphevents.clickNode = focus` shows only the clicked
  position's links, and clicking it again shows them all.
- **The numbers.** The `Label` summarises the selection with the
  team-level measures of *Team shape, match by match*.

**Variations.**

- Add a drop-down to colour positions by `pagerank` or by the weighted
  betweenness of *Who links the play?*.
- Load two teams' logs and switch between them, or show the opponent's
  network in a second tab with `newGraph`.
- `exportApp()` shares the board as a page.
