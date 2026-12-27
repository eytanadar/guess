---
title: "GUESS for Investigations"
subtitle: "Entity resolution, shared identifiers, suspicious groups, money flows and round trips, mule accounts, with a worked case and an investigator's workbench"
---

# Why networks?

Fraud, money laundering and organized crime are hard to see in a table.
One claim, one transfer or one company looks normal on its own. The
pattern only appears in the connections:

- the same phone number on six "unrelated" claims;
- a ring of accounts that passes money around and back to where it started;
- a dozen companies with one director;
- an account that collects many small deposits and sends a few large ones.

Investigative network analysis is mostly three moves:

1. **Resolve** duplicate entities, so one person is one node.
2. **Link** entities through what they share.
3. **Score** the groups and patterns that result, so a person can review the
   few that matter.

This book assumes the Kitchen. Its data are **simulated**. Real
investigation data are confidential, and simulated data let the recipes
prove they find what was planted. The people, companies and accounts are
invented.

| file | what it is |
|---|---|
| `claims-SIMULATED.gdf` | An insurance-claims network of 2,161 nodes: people, their phones and addresses, claims (`amount`, `day`), and the doctors and lawyers on each claim. `kind` says which. Planted in it are three fraud rings and 25 people entered twice under name variants. `ring` records what was planted. In real work this column wouldn't exist; it's here so you can check your findings. |
| `transfers-SIMULATED.gdf` | 400 bank accounts and 1,146 transfers (`amount`, `day`), directed from payer to payee. Planted in it are four round trips and one mule account, recorded in `pattern`. |

# Getting oriented

## Look at a multi-type network [Basic]{.level}

**You have** a network whose nodes are different kinds of thing. **You want**
to see what connects to what.

```python
makeFromGDF("claims-SIMULATED.gdf")
kind >> color
kind >> shape
legendFor(kind)
g.edges.color = "90,90,90,60"           # light edges, so the node types show
groupBy(kind) >> table
```

![Claims, people, phones, addresses, doctors and lawyers, colored and shaped by kind](img/inv-types.png)

**How it works.** Investigation data almost always mix entity types:
people and the identifiers they use (phones, addresses, emails, cars,
bank accounts), and the events that tie them together (claims, transactions,
calls). Color and shape by type first, and count each kind, before any
analysis. Most structure, and most mistakes, come from how the types
connect.

# Resolving entities

## Find duplicate people [Intermediate]{.level}

**You want** to find people entered more than once: typos, nicknames,
reordered names, different formatting.

::: ingredients
**Ingredients:** `claims-SIMULATED.gdf` · `findDuplicates` · `mergeNodes`
:::

```python
makeFromGDF("claims-SIMULATED.gdf")
people = (kind == "person")
pairs = findDuplicates(label, among=people, threshold=0.7, show=False)
len(pairs)
def phones(p): return set(x for x in p.getNeighbors() if x.kind == "phone")
confirmed = [(a, b, sc) for a, b, sc in pairs if phones(a) & phones(b)]
len(confirmed)
mergeNodes(confirmed)
```

**How it works.** `findDuplicates(field)` compares names after
normalizing them: case, accents and punctuation removed, words sorted (so
"Pell Shawn" matches "Shawn Pell"), and company suffixes and titles (Ltd,
Inc, Mr) dropped. It scores each pair from 0 to 1 and returns the pairs
above `threshold` for review. It never merges anything itself. Here it
finds 2,405 pairs at 0.7. Most are *namesakes*, different people with
similar names, which is exactly what happens in real data. Requiring
a second piece of evidence (a shared phone) leaves 25 pairs, which are
exactly the 25 planted duplicates.

`mergeNodes(pairs)` then merges each pair. The second node's edges move to
the first (parallel edges combine their weights), the first node's empty
fields are filled from the second, `aliases` records the other names, and
`merged` counts how many records the node now stands for. It's one undo
step.

**Variations.** To look from the phones' side instead,
`match("(a)-(ph)-(b)", a=kind == "person", ph=kind == "phone", b=kind == "person")`
lists every pair of people who share a phone, whatever their names: 66
pairs through 31 phones. `.ph` is the phones, ready to color.

**Pitfalls.**

- **Never merge on a name alone.** A false merge invents a connection that
  no one made, and in an investigation that's an accusation. Merge on
  agreement of independent identifiers (phone, date of birth, address),
  keep the `aliases`, and keep the undo.
- **Lower the threshold to find more, then filter.** At 0.85 the name
  match finds only 17 of the 25 duplicates, because initials and reordered
  names score lower. Find broadly, then confirm strictly.

# Shared identifiers

## Link people by what they share [Intermediate]{.level}

**You want** groups of people tied together by shared phones and
addresses.

```python
makeFromGDF("claims-SIMULATED.gdf")
project(kind, "person")
removeDisconnected();
rows = groupStats(component, count=6)
```

**How it works.** `project(kind, "person")` links two people when they
share a neighbor: here, a phone or an address (claims belong to one
person each). After removing people who share nothing, each connected
component is a group bound by shared identifiers. `groupStats(field)`
profiles every group: size, internal and boundary edges, density, and
conductance (how sealed off it is). The largest groups here have 10, 8,
7 and 6 members. Three of those four are the planted rings, and the
other is an ordinary extended family at one address. Structure finds
the candidates, but it can't tell a ring from a family.

**Variations.** A stricter test asks for people who share *everything* in
a set of identifiers, not just something:

```python
makeFromGDF("claims-SIMULATED.gdf")
groups = sharedItemGroups(kind, "person", ["phone", "address"])
```

`sharedItemGroups` finds groups of at least three people who all link to
the same two or more items (here a phone and an address): complete
bipartite cores, which Kumar et al. "trawled" the web for. It marks
`shared_group` and `shared_group_role` (member or item). It finds four
groups, of 5, 4, 4 and 3 people, and every one of them is part of a planted
ring; the family, which shares only an address, isn't among them. The rings
come out in pieces, because each member uses one of the ring's two phones
and one of its two addresses: the four groups hold all 8 members of ring 1,
4 of ring 2's 6 and 4 of ring 3's 10. `minMembers=2` finds smaller groups
too.

A ring that mixes and matches its identifiers also leaves a *shape* in the
projection. If Ann and Bob share a phone, Bob and Cal an address, Cal and
Dee another phone, and Dee and Ann another address, the four people form a
square in which no one is linked across the diagonal. A family at one
address forms a clique instead, where everyone is linked to everyone.
`findPattern` searches for a shape by structure alone:

```python
makeFromGDF("claims-SIMULATED.gdf")
project(kind, "person")
removeDisconnected();
squares = findPattern([("a", "b"), ("b", "c"), ("c", "d"), ("d", "a")], induced=True)
suspects = set(n for sq in squares for n in sq)
{"squares": len(squares), "people": len(suspects), "rings": set(n.ring for n in suspects)} >> table
```

`induced=True` demands that the matched nodes have no other edges among
them, so diagonals are ruled out. It finds 32 squares, all among the same
10 people, who are exactly ring 3. Without `induced=True` it finds 229
squares, most of them inside cliques such as ring 1, whose 8 members all
share something with each other. Use `findPattern` when the giveaway is
how the links are arranged rather than what the nodes are. The pattern
knows nothing about kinds, which is why it runs on the projection, where
every node is a person; for patterns that mix kinds, see the variation
under [Score the groups](#score-the-groups-intermediate).

**See also.** [Score the groups](#score-the-groups-intermediate) and [*SNA: Project onto one kind*](GUESS-for-sna.html#project-onto-one-kind-intermediate).

## Score the groups [Intermediate]{.level}

**You want** to rank groups by how suspicious they are, using what the
network doesn't show directly: the claims behind them.

```python
makeFromGDF("claims-SIMULATED.gdf")
addNodeField("claims", INTEGER, 0)
addNodeField("doctors", VARCHAR, None)
addNodeField("lawyers", VARCHAR, None)
addNodeField("days", VARCHAR, None)
for p in (kind == "person"):
    cs = [c for c in p.getNeighbors() if c.kind == "claim"]
    p.claims = len(cs)
    p.doctors = ";".join(sorted(set(d.label for c in cs for d in c.getNeighbors() if d.kind == "doctor")))
    p.lawyers = ";".join(sorted(set(d.label for c in cs for d in c.getNeighbors() if d.kind == "lawyer")))
    p.days = ";".join(str(c.day) for c in cs)
project(kind, "person")
removeDisconnected();
def profile(members):
    docs = set(d for p in members for d in (p.doctors or "").split(";") if d)
    laws = set(d for p in members for d in (p.lawyers or "").split(";") if d)
    days = [int(d) for p in members for d in (p.days or "").split(";") if d]
    span = max(days) - min(days) if days else 0
    n = sum(p.claims for p in members)
    score = n / len(members) * (2 if len(docs) == 1 else 1) * (2 if len(laws) == 1 else 1) * (2 if span <= 31 else 1)
    return n, len(docs), len(laws), span, score
rows = []
for rw in groupStats(component, show=False)[:6]:
    n, docs, laws, span, score = profile(rw["members"])
    rows.append({"members": rw["members"], "size": rw["size"], "claims": n, "doctors": docs,
                 "lawyers": laws, "days": span, "score": score})
rows >> table
```

**How it works.** Before projecting, each person is given fields
summarizing their claims: how many, which doctors, which lawyers, which
days. The projection copies the fields along. Then each group is profiled,
and the profile becomes a simple score: claims per member, doubled if the
group uses a single doctor, a single lawyer, or files everything within a
month. The three rings stand out at once. Each files 17 to 34 claims
within 25 days through one doctor and one lawyer. The family has 5 claims
over 216 days, through four doctors.

**Variations.** When you already know the scheme you're looking for, you
can search for it directly instead of scoring every group. Here the
template is two people who share a phone and who each have a claim
through the same doctor:

```python
makeFromGDF("claims-SIMULATED.gdf")
m = match("(a)-(ph)-(b), (a)-(c1)-(d), (b)-(c2)-(d)",
          a=kind == "person", b=kind == "person", ph=kind == "phone",
          c1=kind == "claim", c2=kind == "claim", d=kind == "doctor")
len(m), set(n.ring for n in m.a), len(set(m.ph)), len(set(m.d))
showOnly(findNodes(m))
findEdges(m).color = red
```

`match` finds 414 places where the template occurs. They involve 6
phones and 3 doctors, and every person in them belongs to a planted ring:
no ordinary family or pair of namesakes fits. Each match is a set of
both nodes and edges. `findNodes(m)` picks out the nodes and
`findEdges(m)` the edges (109 distinct nodes and 176 edges here), so the
lines above show only the matched people, phones, claims and doctors,
and draw the links that make up the template in red. A template is
quicker to review than a score, but it finds only the scheme you thought
of. A ring that uses two doctors, or no shared phone, slips through.

**Pitfalls.** A score is a way to order the review queue, not a verdict.
Every ingredient here has an innocent explanation (families do share
doctors), and real schemes adapt to known rules. Prefer scores whose
parts an investigator can read and challenge over a black box.

## Let the network describe itself [Intermediate]{.level}

**You want** the few groups that stand out in a big network, without
choosing in advance what to look for.

```python
makeFromGDF("claims-SIMULATED.gdf")
shapes = structures(panel=true)
structure >> color
subgraph(structure >= 0, "shapes")
frLayout()
center()
[{"type": s["type"], "size": s["size"], "rings": sorted({n.ring for n in s["nodes"]} - {None}), "nodes": s["nodes"]}
 for s in shapes] >> table
```

![The shapes structures() keeps are the planted rings](img/inv-shapes.png)

**How it works.** `structures()` describes the network as a short list
of cliques, stars, chains and bipartite cores, keeping each only if it
makes the description of the whole network shorter. Of 2,161 nodes it
keeps four shapes, all bipartite cores, and every one is part of a planted
ring. The first is all of ring 1: its 8 people with their doctor and
lawyer on one side, and their 25 claims, 2 phones and address on the other.
Ring 2 comes out in two pieces (its people and claims, and its people and
their identifiers). Nothing was projected and no score was chosen: the
rings stand out because a group in which everyone is tied to the same
things is cheap to describe. `subgraph(structure >= 0, "shapes")` opens the
shapes alone in a new tab, and each row of `shapes` names the
two sides of its core: `shapes[0]["left"]` and `shapes[0]["right"]`.

**Pitfalls.** The second shape, ring 3, is a *near* core of 74 nodes that
also holds six people outside the ring: each has one claim through the
ring's doctor. They may be the doctor's ordinary patients, or the ring's
next recruits; the shape says they belong together, not why.

**See also.** [Link people by what they share](#link-people-by-what-they-share-intermediate) and [*SNA: A network in a few shapes*](GUESS-for-sna.html#a-network-in-a-few-shapes-intermediate).

## What if some links are wrong? [Intermediate]{.level}

**You have** links you trust to different degrees. **You want** to know
which conclusions still hold if the weaker ones turn out to be false.

::: ingredients
**Ingredients:** `claims-SIMULATED.gdf` · `project` · `netHOPs` · `centralityRange`
:::

```python
makeFromGDF("claims-SIMULATED.gdf")
addNodeField("phones", VARCHAR, "")
for pp in (kind == "person"):
    pp.phones = ";".join(ph.name for ph in pp.getNeighbors() if ph.kind == "phone")
project(kind, "person")
removeDisconnected();
keep = [n for rw in groupStats(component, show=False)[:4] for n in rw["members"]]
remove([n for n in g.nodes if n not in keep]);
addEdgeField("confidence", DOUBLE, 0.5)          # a shared address only
for e in g.edges:
    if set(e.node1.phones.split(";")) & set(e.node2.phones.split(";")): e.confidence = 0.9
h = netHOPs(confidence)
h.pause()
```

![One of 100 versions of the four largest groups, with each address-only link kept half the time](img/inv-uncertain.png)

**How it works.** The data have no confidence column, so the recipe makes
one from the kind of link. Two people who share a phone are probably
connected, and get 0.9. Two who share only an address might be
neighbors in one building, or one might be a past tenant, so they get
0.5. Each person's phones are stored before projecting, as in
[Score the groups](#score-the-groups-intermediate), so the projected
links can be checked against them. The recipe then keeps the four largest
groups: 31 people and 93 links, 41 of them backed by a phone.

`netHOPs(confidence)` draws 100 versions of the network. In each one,
every link is kept or dropped at random according to its confidence. It
then plays them one after another, a *hypothetical outcome plot* (Zhang,
Adar and Hullman). You judge how firm a group is by how often it stays
together. Communities keep their color from one version to the next.
`h.pause()` stops on the first version, `h.play()` starts it again and
`h.stop()` puts the graph back. `hops_stability` records, for each
person, the share of versions in which they stay linked and grouped
with their most constant partner. In the three rings it is between 0.89
and 0.97. In the family, linked only by addresses, it is between 0.51
and 0.62.

`h.values(f)` applies a function to every version. Here it checks
whether each group stays in one piece:

```python
import networkx as nx
rows = []
for grp in groupBy(component):
    names = [n.name for n in grp]
    rows.append({"members": grp, "size": len(grp),
                 "connected in": h.values(lambda G: nx.is_connected(G.subgraph(names))).count(True)})
rows >> table
```

The 10- and 8-person rings hold together in all 100 versions. The
6-person ring breaks in 12. Four of its members share both a phone and
an address. Riley Tamsin is linked to them only through the address,
and Micah Dunmore is linked only to Riley.

`centralityRange` asks the same question of a ranking:

```python
centralityRange(betweenness, top=3)
centralityRange(betweenness, top=3, drop=0.3)
```

It recomputes betweenness 50 times, each time with a random tenth of the
links removed. Riley Tamsin has the highest betweenness (4) and is in
the top three in 92% of the trials. With 30% of the links removed, that
falls to 58%. In the 10-person ring, four people tie on 2, and each one
reaches the top three in only 40% to 62% of the trials. That ring has no
single person at its center. Picking one would be an artifact of
whichever links happened to be recorded.

**Variations.** `hops_frequency` is the share of versions that kept each
link. With 100 versions it differs from `confidence` by 4 points on
average and by up to 16, so for a firmer reading ask for more versions
(`samples=500`). Set
`netHOPs(confidence, alpha=1)` to keep every person in one place, so
only the links flicker. Use `hulls="hull"` to draw a shape around each
community.

**Pitfalls.**

- **The confidences are assumptions.** 0.9 and 0.5 are choices, not
  measurements. Write them down with the finding, and try others: if
  the conclusion changes between 0.4 and 0.6, it depends on the
  assumption.
- **Links are dropped independently.** Both commands assume each link is
  wrong on its own. One bad address record removes all the links made
  through it at once. Riley's four links to the ring all come from one
  address, so they stand or fall together, not one at a time.
- **`centralityRange` ignores the confidences.** It drops every link with
  the same chance. Use it to test whether a ranking is robust, and
  `netHOPs` to see which links matter.

**See also.** [Link people by what they share](#link-people-by-what-they-share-intermediate) and [Score the groups](#score-the-groups-intermediate).

# Money flows

## Follow the big money round in circles [Intermediate]{.level}

**You want** round trips: money that leaves an account and comes back
through others, which disguises where it came from.

::: ingredients
**Ingredients:** `transfers-SIMULATED.gdf` · `subgraph` · `findCycles`
:::

```python
makeFromGDF("transfers-SIMULATED.gdf")
len(findCycles(6))
subgraph(amount > 10000, "big money")
frLayout()                              # untangle the loops
loops = findCycles(8)
for c in loops: print(c.annotation)
for c in loops:
    hops = c.difference(c.nodes)            # the cycle's transfers, in order
    for e in hops: sendMessage(e, at=e.day - min(hops.day))
```

![Transfers over 10,000: four round trips](img/inv-loops.png)

**How it works.** `findCycles(maxLength)` lists the directed cycles of up
to `maxLength` accounts. In a busy network many cycles occur by chance:
there are 155 short ones among the 400 accounts. `subgraph(amount > 10000)`
keeps only large transfers and the accounts they join (20 accounts, 19
transfers). In that graph the only cycles left are the four planted round
trips, of 3, 4, 5 and 6 accounts. Each loop's amounts shrink a little at
every hop (a fee skimmed each time), and the hops run on consecutive
days. Both are checks to apply to any cycle you find. The last lines
send a message along each transfer of a loop, one second a day from the
loop's first transfer: in GUESS the money then visibly goes round each
loop, a hop a day, and comes home to the account it left (the message
bar under the graph replays it).

**Variations.** `showTime(day, field)` with a time window on the edges, or
`day >> color`, shows whether a loop's transfers follow each other
in time, as a real round trip must.

Patterns in time can be counted directly. `temporalMotifs(day, 30)` counts
every small pattern of three transfers among two or three accounts that
happens within 30 days (Paranjape, Benson and Leskovec):

```python
makeFromGDF("transfers-SIMULATED.gdf")
grid = temporalMotifs(day, 30)
grid[1][3]
```

Cell M2,4 counts money that goes A → B → C → A, in that order, within the
window: here 2, one of them the three-account round trip planted in the
data. Ping-pongs (A → B → A) are in the bottom-left corner. Longer loops,
through four or five accounts, need `findCycles` instead.

Chains need not close. `cascadesFromEvents` links an event at an account to
an event at an account it sent money to, if it came at most `window` later,
and follows such links into chains:

```python
makeFromGDF("transfers-SIMULATED.gdf")
chains = cascadesFromEvents([(e.node2, e.day) for e in g.edges], 1)
```

Each event here is a transfer received, on its day, so a chain is money
passed on day after day, with no filter on amounts. Of 66 chains, the three
largest, of 5 and 6 accounts with the longest chains of hops (4 and 5), run
through planted round trips 2, 4 and 1, and the fourth is the mule passing
its deposits on. `cascade` and `cascade_edge` record each chain.

**See also.** [Find the mule](#find-the-mule-intermediate), [*Software: Find the import cycles*](GUESS-for-software.html#find-the-import-cycles-intermediate) and [*Epidemiology: Who infected whom, from dates alone*](GUESS-for-epidemiology.html#who-infected-whom-from-dates-alone-advanced).


## Find the mule [Intermediate]{.level}

**You want** accounts that collect many small payments and pass the money
on in a few large ones.

```python
makeFromGDF("transfers-SIMULATED.gdf")
addNodeField("small_in", INTEGER, 0)
for n in g.nodes:
    n.small_in = sum(1 for e in n.getInEdges() if 800 <= e.amount < 1000)
sortBy(small_in)[-3:] >> table(small_in, indegree, outdegree)
mule = sortBy(small_in)[-1]
showOnly(egoNetwork(mule))
mule.color = red
center()
```

![The mule (red) and the accounts that pay it and that it pays](img/inv-mule.png)

**How it works.** A money mule's signature is *fan-in, fan-out*: many
senders, few recipients, the money passing straight through. Deposits
just under a reporting threshold are *structuring*. This recipe counts,
for each account, the incoming transfers between 800 and 1,000. Most
accounts have none or one or two. One stands out with 26 such deposits
from 26 different senders, and three large transfers out. `egoNetwork` shows its neighbors.

## When did it start? [Intermediate]{.level}

**You want** the moment activity changed: when the money started moving,
and whether an account's counterparts are new or regulars.

::: ingredients
**Ingredients:** `transfers-SIMULATED.gdf` · `slidingWindow` · `changePoints` · `tieChange`
:::

```python
makeFromGDF("transfers-SIMULATED.gdf")
windows = slidingWindow(day, 14)
money = [sum(e.amount for e in w) for w in windows]
changePoints(money)
changePoints(money, method="shewhart")
mule = sortBy(indegree)[-1]
ch = tieChange(43, 57, day, width=14)
{"new payers to the mule": len([e for e in ch["formed"] if e.node2 == mule]), "kept": len([e for e in ch["kept"] if e.node2 == mule])} >> table
```

**How it works.** `slidingWindow(day, 14)` cuts the 180 days into
fortnights and returns each one's transfers as a set (with `start=` it
opens one window as a graph of its own instead). Summing the amounts gives
a series, and `changePoints` (as in ORA) learns the level and spread of
its first values and flags what departs from them. The default, CUSUM,
adds up small departures, so it catches a lasting shift: the fifth
fortnight (index 4, days 57–70), after which the total stays above the
start, so every later window is flagged too. `method="shewhart"` flags
single windows more than three standard deviations out instead: 4, 5, 6
and 8, the fortnights in which the four planted round trips move their
large sums.

`tieChange(43, 57, day, width=14)` compares the ties of one fortnight with
the next: formed, dissolved and kept. In the fortnight the mule became
active, all 25 of its deposits came from accounts that had never paid it
before, and none from regulars: recruited senders, not customers.

**Variations.** `changePoints(statsOverTime(day, show=false), "density")`
watches a network measure instead of a sum. `slidingWindow(day, 30,
step=7)` makes overlapping windows, smoother but no longer independent.
For a network whose ties have existence ranges (`addRange`), leave out the
field: `tieChange(2019, 2020)` compares what exists at each time, and two
saved states (`saveState`) can be compared by name. To watch whole groups
change, `makeSnapshots(day, step=14, window=14)` saves a state per
fortnight, `clusterStates()` finds the rings in each, and
`trackCommunities(leiden_class)` then `plotFlow(community_track)` show
which rings split, merge or recruit.

# Case study

## Case study: from claims to a referral [Intermediate]{.level}

An investigation is a sequence of narrowing steps, each one reviewable.
Here is the whole path for the claims data in one place:

```python
makeFromGDF("claims-SIMULATED.gdf")
def phones(p): return set(x for x in p.getNeighbors() if x.kind == "phone")
pairs = findDuplicates(label, among=(kind == "person"), threshold=0.7, show=False)
mergeNodes([(a, b, sc) for a, b, sc in pairs if phones(a) & phones(b)])
saveState("resolved")
countPattern("(p)-(c)", p=kind == "person", c=kind == "claim", name="claims")
project(kind, "person")
removeDisconnected();
suspects = [rw for rw in groupStats(component, show=False) if sum(p.claims for p in rw["members"]) >= 2.5 * rw["size"]]
[{"members": rw["members"], "size": rw["size"], "claims": sum(p.claims for p in rw["members"])} for rw in suspects] >> table
```

Resolve duplicates (with a saved state to return to). Give each person
their claim count, link people by shared identifiers, and keep only groups
filing at least 2.5 claims per member. Exactly the three rings remain
(the smallest files 17 claims among 6 people).
For a referral, export each group's subgraph from the resolved network
(`use("main")`, `subgraph(...)`, `exportPDF`) with its profile. The steps
above, saved with `history()`, are the method section of the report.

# Capstone

## Capstone: an investigator's workbench [Advanced]{.level}

**The problem.** A claims investigator works through a review queue. For
each suspicious group they want to see the group in context, read its
profile, drill into one person, and flag or clear them. This recipe builds
that workbench inside GUESS:

- a ranked queue of groups, with a slider for the minimum score;
- buttons to step through the queue;
- a profile that updates for each group;
- a click on a person shows their claims;
- right-click items to flag a person or expand their neighborhood;
- a legend and a status bar showing progress.

```python
makeFromGDF("claims-SIMULATED.gdf")
addNodeField("flag", VARCHAR, None)
countPattern("(p)-(c)", p=kind == "person", c=kind == "claim", name="claims")
project(kind, "person")
_ = removeDisconnected()
forceAtlas2Layout()
queue = sorted(groupStats(component, show=False), key=lambda rw: -sum(p.claims for p in rw["members"]) / rw["size"])
state = State(i=0, min=2.0)

def score(rw): return sum(p.claims for p in rw["members"]) / rw["size"]
def in_queue(): return [rw for rw in queue if score(rw) >= state.min]

def show(i):
    q = in_queue()
    if not q:
        info.text = "no group above the threshold"
        return
    state.i = i % len(q)
    rw = q[state.i]
    g.nodes.color = "210,210,210"
    g.nodes.size = 6
    g.nodes.labelvisible = false
    rw["members"].color = orange
    rw["members"].size = 16
    rw["members"].labelvisible = true
    info.text = (f"group {state.i + 1}/{len(q)}: {rw['size']} people, "
                 f"{sum(p.claims for p in rw['members'])} claims, score {score(rw):.1f}")
    StatusBar.setStatus(f"{len(flag == 'suspect')} flagged so far")

def threshold(v):
    state.min = float(v)
    show(0)

def details(n):
    person.text = f"{n.label}: {n.claims} claims; flag: {n.flag or 'none'}"

def flag_it(n):
    n.flag = "suspect"
    n.color = red
    details(n)

slider = Slider(0, 5, 2, step=0.5, label="minimum claims per member", onChange=threshold)
info, person = Label(""), Label("click a person for details")
panel = Panel("Review queue", slider, Button("Previous", onClick=lambda: show(state.i - 1)),
              Button("Next", onClick=lambda: show(state.i + 1)), info, person, position="bottom")
ui.dock(panel)
graphevents.clickNode = details
item = NodeEditorPopup.addItem("Flag as suspect")
item.menuEvent = flag_it
item2 = NodeEditorPopup.addItem("Show neighborhood")
item2.menuEvent = lambda n: showOnly(egoNetwork(n, 2))
show(0)
center()
```

![The workbench: a review queue on the people linked by shared identifiers](img/app-investigations.png)

**How it works.**

- **The queue.** The work happens in the person network linked by shared
  identifiers (the shared-identifiers recipe), with each person's claim
  count copied along. `queue` holds every group, ranked by claims per
  member. `state` keeps the reviewer's place and the slider's threshold
  (a `State`, so every function reads and sets them as `state.i`),
  and `in_queue()` is the queue above that threshold.
- **The controls.** `Slider`, `Button` and `Label` build the controls, and
  `Panel` and `ui.dock` put them below the graph. Moving the slider calls
  `threshold`. The buttons call `show`, which grays out everyone else,
  enlarges and labels the group, and rewrites the profile line.
- **Clicks and menus.** `graphevents.clickNode = details` runs on every
  click on a node. `NodeEditorPopup.addItem` adds the two right-click
  menu items, and `StatusBar.setStatus` keeps the flag count in view.

**Variations.**

- `exportApp()` saves the workbench as a page that a colleague can open
  with the same data and controls.
- Add a `Dropdown` of doctors to review by provider, or a second slider
  over `day` with `showTime` to replay a ring's activity.
- A `Checkbox` that hides cleared groups.
