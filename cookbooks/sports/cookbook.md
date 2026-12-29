---
title: "GUESS for Sports"
subtitle: "Passing networks on the pitch, who makes and receives the play, link players and flow, team shape match by match, passing motifs and ranking a league, with a match-analysis board"
---

# Why networks?

A team sport is cooperation under opposition. Players have to keep the
ball and move it forward, and what makes a team more than its players
is how they connect. The network view asks questions that individual
statistics can't:

- Who does the team play through? Who receives the ball most?
- Who links the defense to the attack?
- Is the team a star around one playmaker, or a web where everyone passes to everyone?
- Did the style change from match to match, and did it go with the chances created?
- Which short passing patterns does the team repeat?
- Given who beat whom, which team is best?

This book assumes the Kitchen. It follows the method of Clemente,
Martins and Mendes, *Social Network Analysis Applied to Team Sports
Analysis* (Springer, 2016), on real data: every accurate pass France
made on the way to winning the 2018 World Cup, seven matches from the
group stage to the final. The data are Wyscout's match events, released
by Pappalardo and colleagues (*Scientific Data*, 2019) under CC BY 4.0.

- **Nodes are players**, with a `role` (Goalkeeper, Defender,
  Midfielder, Forward) and their average position on the pitch.
  Clemente and colleagues code tactical positions instead, so that a
  substitute takes over a node; the data has no positions finer than
  the role, so here substitutes are nodes of their own.
- **Edges run from passer to receiver.** Each row of the pass log is one
  pass, with the match, half and minute, the *possession* (attacking
  unit) it belongs to, its order in it (`seq`), and how the possession
  ended (`goal`, `shot` or `lost`).
- **Weight is the number of passes.** Merging the log's repeated pairs
  gives a weighted directed network, the book's *weighted digraph*.

Wyscout doesn't record who received a pass. The receiver is the next
France player on the ball, the usual convention for this data, so a
pass followed by the passer's own dribble counts toward whoever
touched it next.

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
highest(weight, 5) >> table(weight)
```

**How it works.** `makeFromCSV(edges, nodes)` reads the pass log as an
edge table (its `Source` and `Target` columns are the passer and the
receiver) and the players as a node table. The log's other columns
(`game`, `half`, `minute`, `possession`, `seq`, `end` and the pass's
start and end points) become edge fields, one value per pass.
`simplify()` then merges the 2,467 passes between the same two players,
in the same direction, into 253 links whose `weight` is how many passes
they carry. The busiest link is Varane → Pavard (59 passes): the
center-back feeding the right-back, who passes on to Mbappé (54) and
exchanges with Pogba (44 and 43).

**Pitfalls.**

- `simplify()` keeps the first pass's values of the other fields
  (`game`, `minute` and so on), which then mean nothing. Filter the log
  first (*One match, one half*), then merge.
- GUESS warns when a column's name is hidden by a command (`match`) or
  a Python built-in (`round`). Rename such columns, or reach them as
  `Edge.match`.

## Draw it on the pitch [Basic]{.level}

**You want** the classic passing-network picture: each player where
they play, sized by how much of the ball they get, with the strongest
links thickest.

::: ingredients
**Ingredients:** `setBackgroundImage` · `instrength` · `resize` · `visible`
:::

```python
makeFromCSV("france-passes.csv", "france-players.csv", directed=True)
simplify()
setBackgroundImage("pitch.svg")
instrength >> size(12, 44)
role >> color
weight >> width(0.5, 9)
g.edges.color = "60,60,60,110"
(games < 4).visible = False
(weight < 12).visible = False
g.nodes.labelvisible = True
legendFor(role)
center()
```

![France's passing network at the 2018 World Cup, attacking left to right: players in at least four matches, links of 12 or more passes](img/sports-pitch.png)

**How it works.** The players table gives each player an `x` and `y`:
the average place of their events on the pitch, 10 pixels to the meter,
so they line up with `pitch.svg`, a 1050 × 680 pitch drawing behind the
graph. Don't run a layout: here the positions *are* the data.
`instrength` is the passes a player received (the weights of their
incoming links) and sizes the nodes; `weight >> width` sets the edge
widths, and translucent gray links let the pitch show through. Hiding the players of fewer than four matches and the links of
fewer than 12 passes leaves the team's skeleton. The play builds down
the right: Varane to Pavard to Mbappé, with Pogba and Kanté in the
middle and Griezmann between the lines. The left (Hernández, Matuidi)
is quieter, and Giroud, the center-forward, receives far more than he
passes on.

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
_ = remove(degree == 0)
print(len(g.nodes), "players,", len(g.edges), "links, density", round(density(), 2))
```

**How it works.** `game != 7` is the set of passes from the other
matches, and `remove` deletes them. What's left is the final against
Croatia: 184 passes, France's fewest of the tournament (they won 4–2).
Removing the first half and merging leaves 66 links among the players
who passed or received in the second half; `remove(degree == 0)` drops
the rest of the squad so they don't count as players who could have
connected. `density()` on a directed network is the share of the
n(n−1) possible passer-receiver pairs that were used.

**Variations.**

- `with scratch():` around the filtering measures a match and then puts
  the whole log back, as *Team shape, match by match* does.
- `remove(minute < 75)` keeps the last quarter of an hour.

# Players

## Who makes the passes, and who receives them? [Basic]{.level}

**You want** each player's share of the passing, both ways.

::: ingredients
**Ingredients:** `outstrength` · `instrength` · `table`
:::

```python
makeFromCSV("france-passes.csv", "france-players.csv", directed=True)
simplify()
total = g.edges.weight.sum
addNodeField("made", DOUBLE, 0)
addNodeField("received", DOUBLE, 0)
g.nodes.made = lambda n: round(100 * n.outstrength / total, 1)
g.nodes.received = lambda n: round(100 * n.instrength / total, 1)
highest(instrength, 12) >> table(role, made, received, outdegree, indegree)
```

**How it works.** Clemente and colleagues call these *degree
centrality* (passes made: `outstrength`, the weights of the outgoing
links) and *degree prestige* (passes received: `instrength`). Here
they're percentages of the team's passes. Kanté makes the most (13.2 %)
and Pogba receives the most (10.4 %), with Pavard, Griezmann and Varane
close behind. The forwards receive more than they pass (Giroud 5.6 %
received, 2.9 % made): moves end with them. Varane and Umtiti, the
center-backs, are the opposite, starting moves more than finishing
them. `outdegree` and `indegree` count *links*, how many teammates a
player passes to, which says something different: N'Zonzi, a
substitute, reaches 15 teammates with a small share of the passes.

**Pitfalls.** Players who played less pass less. Divide by minutes
played when comparing a substitute with a starter, and compare roles
within a team, or the same player across matches.

## Who links the play? [Intermediate]{.level}

**You want** the players the ball passes *through*: betweenness and
closeness, with the passing weights taken into account.

::: ingredients
**Ingredients:** `betweenness` · `wbetweenness` · `wcloseness` · `stress`
:::

```python
makeFromCSV("france-passes.csv", "france-players.csv", directed=True)
simplify()
highest(wbetweenness, 10) >> table(role, betweenness, wbetweenness, wcloseness, stress)
setBackgroundImage("pitch.svg")                # show it on the pitch, as in Draw it on the pitch
wbetweenness >> size(10, 44)
g.edges.color = "60,60,60,60"
(weight < 12).visible = False
g.nodes.labelvisible = True
```

![France's link players: sized by weighted betweenness, on links of 12 or more passes](img/sports-links.png)

**How it works.** `betweenness` counts shortest paths in steps, so a
link of one pass is as short as a link of fifty, and a rarely used link
to a substitute can make them look central. `wbetweenness` and
`wcloseness` treat a link as *short* when it carries many passes (its
length is 1 / weight), so the routes the ball actually takes count.
On those, Varane, Kanté and Pogba are France's link players, with
Pavard and Griezmann next. Fekir, a substitute with 1 % of the passes,
is third on plain betweenness, ahead of Pavard, and falls to eighth on
the weighted one; Pogba, third on the weighted, is near the bottom on
the plain. `stress` is the book's *stress centrality*: the number of shortest
paths through a player, not the share.

**Pitfalls.** There are several conventions for the distance (1 /
weight, max weight − weight, −log of the share of a player's passes).
They agree on the leaders and disagree in the middle of the table.

## Where does the ball end up? [Intermediate]{.level}

**You want** a measure that rewards receiving from important players,
not just receiving often.

::: ingredients
**Ingredients:** `wpagerank` · `proximity_prestige` · `subgraph_centrality` · `laplacian_centrality`
:::

```python
makeFromCSV("france-passes.csv", "france-players.csv", directed=True)
simplify()
highest(wpagerank, 8) >> table(role, wpagerank, proximity_prestige, subgraph_centrality, laplacian_centrality)
```

**How it works.** PageRank follows the ball: each pass is a vote for
the receiver, weighted by the passes on the link (`wpagerank`; plain
`pagerank` ignores weights), and a vote counts for
more when it comes from a player who is voted for. Peña and Touchette
(2012) used it to rank players at a World Cup. Pogba and Kanté lead,
then Pavard and Griezmann. The table adds the book's other measures:
`proximity_prestige` (how close, in steps, everyone who can reach a
player is), `subgraph_centrality` (how many closed walks pass through a
player, short ones counting most: a player inside tight passing
triangles scores high) and `laplacian_centrality` (how much of the
network's weighted connectedness disappears without the player). They
mostly agree on the top of the table, which is a good sign.

## Do roles differ? [Intermediate]{.level}

**You want** to test whether one role's centrality really differs from
another's, using every match as a replication, as the book's case study
does with an analysis of variance.

::: ingredients
**Ingredients:** `newGraph` · `addNode` · `addDirectedEdge` · `nodeAnova`
:::

```python
makeFromCSV("france-passes.csv", "france-players.csv", directed=True)
passes = [(e.game, e.node1.name, e.node2.name) for e in g.edges]
roles = {n.name: n.role for n in g.nodes}
newGraph("by game")
addNodeField("player", VARCHAR, None)
addNodeField("group", VARCHAR, None)
for k, a, b in passes:
    for p in (a, b):
        addNode(f"{p}@{k}", player=p, group=roles[p])
    addDirectedEdge(f"{a}@{k}", f"{b}@{k}")
simplify()
print(len(g.nodes), "player-matches")
r = nodeAnova(instrength, group, seed=1)
sorted(r["means"].items(), key=lambda kv: -kv[1]) >> table(columns=["role", "mean instrength"])
```

**How it works.** One value per player for the tournament is too few to
test roles. The trick is a graph with a node per player *per match*
(`B. Pavard@3` is Pavard in game 3), built from the pass log with
`addNode` and `addDirectedEdge`. Each match is its own component, so a
node's `instrength` is its passes received in that match.
`nodeAnova(instrength, group)` asks whether the roles differ more than
chance would make them: they do (p = 0.02 from 1,000 shuffles), but
roles explain only 10 % of the variance (`eta2`). Defenders receive
most per match (31), then midfielders (26) and forwards (24), and the
goalkeepers least (9). Clemente and colleagues, coding eleven tactical
positions, found much larger effects: a "midfielder" lumps a holding
player such as Kanté with an attacking one, and the role hides who
plays where.

**Pitfalls.** A player's matches aren't independent of each other, and
substitutes' short matches pull their role's mean down. The permutation
p-value assumes the player-matches are exchangeable; treat it as a
guide, and look at the effect size.

## Who is in the moves that end in a shot? [Intermediate]{.level}

**You want** a measure tied to outcomes: how often each player takes
part in a possession that ends in a shot.

::: ingredients
**Ingredients:** `flowCentrality` · edge fields
:::

```python
makeFromCSV("france-passes.csv", "france-players.csv", directed=True)
flowCentrality(possession, end, ["shot", "goal"])
flowCentrality(possession, name="involved")
highest(flow, 8) >> table(role, flow, involved)
```

**How it works.** Duch, Waitzman and Amaral (2010) scored players by
the share of a team's shooting possessions they took part in, their
*flow centrality*. `flowCentrality(possession, end, ["shot", "goal"])`
groups the passes by possession and counts, for each player, the share
of the possessions ending in a shot or goal in which they passed or
received. Without an outcome it counts all possessions, which gives
`involved`. A player whose `flow` is well above their `involved` turns
up more in the moves that go somewhere: Mbappé and Giroud (in about
half the shooting moves, a quarter to a third of all moves), and Pogba.
Kanté is in four in ten of every kind: he keeps the ball moving
rather than making the final pass.

**Pitfalls.** Only possessions with at least one pass are in the log.
A goal from a second ball (Pavard's against Argentina came after a
clearance) or a penalty has no passes, so it counts for nobody here.

# The team

## Team shape, match by match [Intermediate]{.level}

**You want** the whole-network measures of every match side by side:
how many links, how dense, how clustered, how centralized.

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
        _ = remove(degree == 0)
        rows.append({"game": k, "against": first.opponent, "stage": first.stage, "passes": passes,
                     "links": len(g.edges), "density": round(density(), 2),
                     "clustering": round(averageClustering(), 2), "diameter": diameter(),
                     "centralization": round(centralization(instrength), 2), "shots": shots})
rows >> table
```

**How it works.** `with scratch():` keeps one match, measures it and
then restores the whole log for the next. The measures are the book's
macro level: *total links* (how many passer-receiver pairs were used),
*density* (the same, as a share of the possible pairs among the
players who took part), *clustering* (how often a player's partners
pass to each other), *diameter* (the most passes the ball needs between
any two players) and the centralization of passes received (1: one
player receives everything). France's passing varied a lot: 575 passes
in the goalless group match against Denmark, 184 in the final.

**Pitfalls.** Total links and density measure the same thing when the
players are the same; report one. A substitute adds a node, which
changes density without any change in style. And none of these numbers
say who won.

## Star or web? [Basic]{.level}

**You want** one number for how much the team relies on a few players.

::: ingredients
**Ingredients:** `centralization` · `instrength`
:::

```python
makeFromCSV("france-passes.csv", "france-players.csv", directed=True)
simplify()
_ = remove(games < 4)
[("links received", round(centralization(indegree), 2)),
 ("passes received", round(centralization(instrength), 2)),
 ("passes made", round(centralization(outstrength), 2))] >> table(columns=["centralization of", "value"])
```

**How it works.** Freeman's centralization is 1 for a star, where all
the passing goes through one node, and 0 when every node is equally
central. On the 15 players of at least four matches, France is a web
on links (0.16: almost everyone passes to almost everyone) and barely
centralized on passes (0.06 received, 0.08 made): no one player gets
much more of the ball than the rest. Fewell and colleagues (2012) found the opposite in
basketball: some NBA teams inbound to the point guard most of the time,
a clear star. For weighted measures GUESS divides by the star's
maximum, (n − 1) × the total passes, so the numbers compare across
matches and teams.

# Patterns

## Passing motifs [Intermediate]{.level}

**You want** the short passing patterns the team repeats: back and
forth between two players, or the ball moving on to someone new each time.

::: ingredients
**Ingredients:** `passMotifs` · edge fields
:::

```python
makeFromCSV("france-passes.csv", "france-players.csv", directed=True)
counts = passMotifs(possession, seq)
```

**How it works.** Gyarmati, Kwak and Rodriguez (2014) described a
team's style by its *flow motifs*: every run of three consecutive
passes in a possession, written by who touches the ball. ABAB is a
give-and-go repeated, ABAC a one-two and then on, ABCA a triangle back
to the start, ABCB a return to the second player, ABCD four different
players. `passMotifs(possession, seq)` sorts each possession's passes by
`seq`, labels each run of three by first appearance, and breaks a run
where a pass doesn't start with the previous receiver. France's most
common pattern is ABCD (about 60 %), then ABCB and ABAC; repeated
give-and-gos (ABAB) are rare. Pointing at a count highlights the passes
that make it up.

**Pitfalls.** Motif counts need a baseline. Compare teams, or matches,
or the counts in a shuffled log, before calling a pattern a style.

## Ranking teams from results [Intermediate]{.level}

**You want** to rank the teams of a league from who beat whom, so that
beating a strong team counts for more.

::: ingredients
**Ingredients:** `newGraph` · `addDirectedEdge` · `wpagerank` · `rankNodes`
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
        (loser +> winner).set(weight=abs(hg - ag))
simplify()
rankNodes(endorsements=True)
highest(points, 20) >> table(points, wpagerank, rank)
```

**How it works.** The 2017/18 Premier League, from the same Wyscout
release. Each win becomes an edge from the loser to the winner, weighted
by the goal margin: a loss is a vote for the team that beat you.
`wpagerank` (PageRank reading the weights) passes those votes on, so a win over a team that wins a lot
is worth more; Radicchi (2011) ranked a century of tennis players this
way. `rankNodes(endorsements=True)` fits SpringRank instead, a ladder on
which most edges point upwards. Manchester City (100 points) top all
three. Below them the network disagrees with the points: Liverpool
(75) rank above Tottenham (77) on both, for their heavy wins over good
sides, and Chelsea's PageRank is low for 70 points, which came mostly
from beating the bottom half. Burnley, seventh, have one of the lowest
PageRanks, and West Bromwich, last, rank above them, lifted by wins at
Manchester United and over Tottenham. In a double round robin everyone plays
everyone, so points are fair; network rankings earn their keep when
schedules are unbalanced: college leagues, tennis, international
friendlies.

**Pitfalls.** Draws make no edge here, so a team that draws a lot has
less to go on. Give each side a half-weight edge to the other for a
draw if draws matter in your sport.

## A game with no ladder [Intermediate]{.level}

**You want** to see what a ranking does with a contest built to have no
best player: Pokémon types, where each type is strong against some
and weak against others.

::: ingredients
**Ingredients:** an internet connection · `makeFromGraphQL` · `rankNodes` · `cyclicity` · `findCycles`
:::

```{.python .norun}
q = """{ type(where: {id: {_lt: 10000}}) { id __typename name
          typeefficacies(where: {damage_factor: {_eq: 200}}) {
            TypeByTargetTypeId { id __typename name } } } }"""
makeFromGraphQL(q, "https://graphql.pokeapi.co/v1beta2")
remove([n for n in g.nodes if n.degree == 0]);
r = rankNodes()
r.agreement, cyclicity(), transitivity(directed=true)
findCycles(maxLength=3)
```

**How it works.** PokéAPI is a fan-run database of the games. Its type
chart says how much damage an attack of one type does to another, and the
query keeps the double-damage ("super effective") pairs: an edge from
each type to the types it beats. That gives 18 types and 51 edges (the
19th type, "stellar", has no matchups and is removed). Dragon and ghost
beat themselves.

`rankNodes()` puts the types on the ladder that best fits who beats whom,
the same SpringRank used for the Premier League above. Electric, water and
ground come out on top, dragon and normal at the bottom. But only 69% of
the edges agree with the ladder, where a league's results mostly do.
`cyclicity()` says 32% of two-step chains (A beats B, B beats C) loop
back (C beats A), against 17% closed forwards (A beats C), and
`findCycles` lists 16 three-type cycles, such as fighting, flying and rock.
The chart is designed that way: every type has an answer, so no single
type wins.

**Pitfalls.** A type that beats many others can still lose a lot: this
network counts matchups, not how often each type is played. Types also
take only half damage from some attacks and none from others
(`damage_factor` 50 and 0), which this query leaves out.

# Case study

## Case study: did France need the ball? [Intermediate]{.level}

```python
makeFromCSV("france-passes.csv", "france-players.csv", directed=True)
import numpy as np
goals = [2, 1, 0, 4, 2, 1, 4]                 # France's goals in its seven matches
passes, links, shots = [], [], []
for k in range(1, 8):
    with scratch():
        _ = remove(game != k)
        passes.append(len(g.edges))
        shots.append(len({e.possession for e in g.edges if e.end != "lost"}))
        simplify()
        links.append(len(g.edges))
print("passes", passes)
print("passes and goals", round(np.corrcoef(passes, goals)[0, 1], 2))
print("links and goals", round(np.corrcoef(links, goals)[0, 1], 2))
print("passes and shots", round(np.corrcoef(passes, shots)[0, 1], 2))
```

Clemente and colleagues' case study of Argentina at 2014's World Cup
found that matches with more links had *fewer* shots (r = −0.76 over
seven matches) and read it as patient circulation against direct play.
France in 2018 were the direct team. Their goalless draw with Denmark
was their busiest passing match, and they scored four in the two
matches with the fewest passes: against Argentina, on the counter
through Mbappé, and in the final, with 184. Passes and goals correlate
negatively, while passes and shot-ending possessions barely correlate
at all. With seven matches, though, any of these could be chance; the
book says so too. One team's tournament suggests a hypothesis, and a
league season of many teams tests it: the Wyscout release holds five
of them.

# Capstone

## Capstone: a match-analysis board [Advanced]{.level}

**The problem.** A coach wants to look at the passing network the way
an analyst does after a match: pick the match and the half, hide the
minor links, click a player to see their passing, and read the team's
numbers as they change. This recipe builds a small board:

- the passing network on the pitch, players sized by passes received;
- drop-downs for the match (or the whole tournament) and the half;
- a slider for the fewest passes a link needs to be drawn;
- click a player to show only their passes, with their numbers in the status bar;
- a summary line: passes, players, links and centralization.

```python
makeFromCSV("france-passes.csv", "france-players.csv", directed=True)
setBackgroundImage("pitch.svg")
games = {}
for e in g.edges:
    games.setdefault(e.game, f"{e.game}: {e.opponent} ({e.stage})")
passes = [(e.game, e.half, e.node1, e.node2) for e in g.edges]
_ = remove(g.edges)
role >> color
legendFor(role)
g.nodes.labelvisible = True
state = State(focus=None)

def rebuild(*_):
    _ = remove(g.edges)
    pick = game_box.value
    k = None if pick == "all matches" else int(pick.split(":")[0])
    h = {"both halves": None, "first half": 1, "second half": 2}[half_box.value]
    counts = {}
    for gm, hf, a, b in passes:
        if (k is None or gm == k) and (h is None or hf == h):
            counts[(a, b)] = counts.get((a, b), 0) + 1
    for (a, b), w in counts.items():
        addDirectedEdge(a, b, weight=w, color="60,60,60,110")
    instrength >> size(12, 44)
    weight >> width(0.5, 9)
    redraw()
    played = [n for n in g.nodes if n.degree]
    summary.text = (f"{sum(counts.values())} passes among {len(played)} players, {len(g.edges)} links, "
                    f"centralization {centralization(instrength):.2f}")

def redraw(*_):
    for n in g.nodes:
        n.visible = n.degree > 0
    for e in g.edges:
        e.visible = e.weight >= cutoff.value and (state.focus is None or state.focus in (e.node1, e.node2))

def focus(n):
    state.focus = None if state.focus is n else n
    redraw()
    if state.focus:
        StatusBar.setStatus(f"{n.name} ({n.role}): made {int(n.outstrength)}, received {int(n.instrength)}")

game_box = Dropdown(["all matches"] + [games[k] for k in sorted(games)], label="match", onChange=rebuild)
half_box = Dropdown(["both halves", "first half", "second half"], label="half", onChange=rebuild)
cutoff = Slider(1, 30, 3, label="fewest passes per link", onChange=redraw)
summary = Label("")
ui.dock(Panel("Match analysis", game_box, half_box, cutoff, summary, position="bottom"))
graphevents.clickNode = focus
rebuild()
center()
```

![The match-analysis board, over the whole tournament](img/app-sports.png)

**How it works.**

- **The log stays in Python.** `passes` keeps every pass's match, half,
  passer and receiver. `rebuild()` removes the drawn links and adds one
  weighted link per pair for the selected match and half, so the graph
  always shows exactly the selection.
- **Drawing.** Players keep the places from the players table, on
  `pitch.svg`. `resize` sizes them by passes received and links by
  weight, and `redraw()` hides players with no passes in the selection
  and links under the slider's cutoff.
- **Clicking.** `graphevents.clickNode = focus` shows only the clicked
  player's links, and clicking again shows them all.
- **The numbers.** The `Label` summarizes the selection with the
  team-level measures of *Team shape, match by match*.

**Variations.**

- Add a drop-down to color players by `pagerank` or `wbetweenness`.
- Load the opponent's passes from the Wyscout release
  (`make_sports.py` shows how) and show their network in a second tab
  with `newGraph`.
- `exportApp()` shares the board as a page.
