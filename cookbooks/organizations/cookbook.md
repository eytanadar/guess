---
title: "GUESS for Organizations and Teams"
subtitle: "The chart and the real organization, silos and brokers, who knows what, key-person risk, missing communication, training and reorganization, with a worked case and a key-person risk explorer"
---

# Why networks?

Every organization has a chart. It says who reports to whom, and it is
the easy part to see. The work runs through other ties: whom people ask for
advice, who works with whom, who knows what, who holds the login or the
lab that a task needs. Most questions a manager asks about an organization
are about those ties:

- Who do people really go to? Is it their boss?
- Which departments or offices are silos, and who connects them?
- If this person left tomorrow, what would stop?
- Who should be talking, because they share work, and isn't?
- Would this training plan, or this reorganization, help?

This book assumes the Kitchen (*The GUESS Kitchen*). For general measures
(centrality, brokerage, QAP) it links to the *Social Network Analysis*
volume rather than repeating it. Its data are two classic real studies
and one simulated company:

| file | what it is |
|---|---|
| `org-hightech.gdf` | Krackhardt's high-tech managers (1987): the 21 managers of a small West Coast firm that made high-tech equipment. Three directed relations in the edge field `relation`: `advice` (from the one asking to the one asked), `friends` and `reports` (the chart). Node fields `age`, `tenure` (years with the firm), `level` and `title` (president, vice president, manager), `dept` (A–E). Nodes are `m1`–`m21`, the study's own numbers. |
| `org-hightech-perceptions.csv` | The same study's *cognitive social structure*: every manager was also asked about every other pair ("does 12 go to 5 for advice?"). One row per tie that a `perceiver` said exists (`Source`, `Target`, `relation`): 3,525 rows. |
| `emon.gdf` | Drabek and colleagues' (1981) search-and-rescue organizations in seven US emergencies, in one file: node field `network` (`Texas`, `MtStHelens`, ...), `sponsorship`, `location` (`L` local, `NL` from outside, `B` both), `command_rank`, `decision_rank` and staff counts; directed edges with `frequency` of contact (1 continuously to 4 about daily). |
| `wtc-police-calls.gdf` | Butts, Petrescu-Prahova and Cross (2007): 481 radio calls among 37 responders on police radio channels during the World Trade Center attack, one directed edge per call with its `order`; node field `icr` (1 for the three in institutional coordinating roles). |
| `mcfarland-classroom.gdf` | Bender-deMoll and McFarland (2006): 691 remarks in one class, one directed edge each with the `minute` it was made (observation ends at 50.92); node fields `teacher` and `female` (0 or 1). |
| `org-lawfirm.gdf` | Lazega's law firm (2001): the 71 attorneys of a New England corporate law firm in 1991, 36 partners and 35 associates in three offices. Directed `relation`s `advice`, `friends` and `cowork`. Node fields `status`, `gender`, `office`, `seniority`, `age`, `practice` (litigation or corporate), `school`. Nodes are `a1`–`a71`. |
| `org-company-SIMULATED.gdf` | A **simulated** company of 55 invented people in six departments, with the work around them: 10 tasks, 14 kinds of knowledge and 6 resources (`nodeclass`), and ties `reports_to`, `advice`, `friendship`, `assigned`, `knows`, `has`, `needs` and `precedes` (`relation`). Planted in it are a silo, a hidden broker, a key person and more, recorded in `planted`. Data on who knows what and who does what are rarely published; simulated data let the recipes prove they find what was planted. |
| `org-company-training-SIMULATED.csv` | A training plan for that company: `person`, `skill`, `hours`. |

Organizational network data are sensitive even when they look harmless.
A recipe that names "the bottleneck" is naming a person. Treat results
about people with the same care as the data they came from, and tell
people how their answers will be used before you ask.

# The chart and the real organization

## Draw the org chart [Basic]{.level}

**You have** a reporting relation. **You want** the familiar tree, as a
baseline for everything else.

::: ingredients
**Ingredients:** `org-hightech.gdf` · `subgraph` · `treeLayout`
:::

```python
makeFromGDF("org-hightech.gdf")
subgraph(relation == "reports", "chart")
treeLayout(root=m7)
g.edges.color = "120,120,120,160"
dept >> color
legendFor(dept)
g.nodes.labelvisible = true
(level > 1) >> table(title, dept)
```

![Krackhardt's high-tech firm: the reporting chart, colored by department](img/org-chart.png)

**How it works.** One file holds all three relations. `relation ==
"reports"` selects the reporting ties, and `subgraph` opens them as a graph
of their own (`use("main")` goes back). `treeLayout(root=m7)` draws a tree
down from the president, `m7`. Under them are four vice presidents (`m2`,
`m14`, `m18`, `m21`), each heading a department, and 16 managers under
those. The chart is the one network in this book that nobody has to
measure: it is declared.

## Who do people actually ask? [Basic]{.level}

**You want** the advice network, and whether the people asked most are the
people at the top of the chart.

```python
makeFromGDF("org-hightech.gdf")
subgraph(relation == "advice", "advice")
frLayout()
indegree >> size(8, 36)
title >> color
legendFor(title)
g.edges.color = "120,120,120,50"
g.edges.width = 0.6
g.nodes.labelvisible = true
highest(indegree, 6) >> table(title, indegree)
round(len(g.edges) / (21 * 20), 2)
```

![The advice network: who asks whom, sized by how many ask them](img/org-advice.png)

**How it works.** A tie runs from the person asking to the person asked,
so a node's `indegree` is how many colleagues come to them. Advice is
dense in a firm this small: 45% of all possible ties exist. The top of the
list follows the chart only in part. Vice president `m2` is asked by 18 of
the other 20, and `m18` and `m21` by 15 each. Next come a manager, `m1`,
asked as often as the president (13), and another manager, `m11` (11).
Vice president `m14` is asked by 10, fewer than either of those managers.

**Variations.** `relation == "friends"` gives the friendship network. It is
sparser (102 ties). Its most-named person is again `m2` (10), but next
come managers (`m1`, `m12`, `m5`, `m9`), not the other vice presidents:
friendship carries different things from advice.

**See also.** [*SNA: Which kind of central?*](GUESS-for-sna.html#which-kind-of-central-basic).

## Is it the asker, the asked, or the pair? [Intermediate]{.level}

**You want** to know why one manager goes to another for advice. Is it
because some people ask everyone? Because some people are asked by
everyone? Or because of something about that particular pair? The social
relations model splits every ask/don't-ask into those three parts and says
how much each matters.

::: ingredients
**Ingredients:** `org-hightech.gdf` · `socialRelations`
:::

```python
makeFromGDF("org-hightech.gdf")
r = socialRelations(edges=(relation == "advice"))
[(n, round(n.srm_sender, 2), round(n.srm_receiver, 2), n.title) for n in sorted(g.nodes, key=lambda n: -n.srm_receiver)[:5]] >> table
socialRelations(edges=(relation == "advice"), covariates=[level]);
```

**How it works.** Of the variance in who asks whom, 26% is the asker, 13%
the person asked and 61% the particular pair. The most-asked are the vice
presidents `m2` (+0.43), `m18` (+0.32) and `m21` (+0.30), then the president
`m7` (+0.20); `m18` also asks more than most (+0.41). The generalized
reciprocity correlation is −0.32: people who ask a lot tend to be asked
less. The dyadic correlation is +0.27: when one person in a pair asks more
than expected, the other tends to as well. With `covariates=[level]` the
receiver share falls from 13% to 6%, so rank explains most of who gets
asked. For friendship (`relation == "friends"`) the receiver share is only
3% and the pair accounts for 74%.

## Do people ask their own boss? [Intermediate]{.level}

**You want** to know, for each boss, how many of the people who report to
them also go to them for advice, and how many people from outside their
team do.

```python
makeFromGDF("org-hightech.gdf")
boss = dict((e.node1, e.node2) for e in (relation == "reports"))
asks = set((e.node1, e.node2) for e in (relation == "advice"))
rows = []
for b in sorted(set(boss.values()), key=lambda b: -b.level):
    team = [x for x in boss if boss[x] is b]
    outside = [a for a, t in asks if t is b and boss.get(a) is not b]
    rows.append({"boss": b, "title": b.title, "reports": len(team),
                 "reports who ask": sum((x, b) in asks for x in team), "others who ask": len(outside)})
rows >> table
```

**How it works.** Both relations are in one graph, told apart by the edge
field `relation`, so each becomes a plain Python set of pairs. `boss` maps
each person to the one they report to. For each boss the loop counts their
reports, the reports who also ask them, and the people outside their team
who ask them.

Here almost everyone asks their own boss: 19 of the 20 reporting ties
are also advice ties (only one of `m18`'s two managers doesn't ask them).
The bigger difference is outside the team. `m2` heads a team of three
but is asked by 15 others, and `m18` by 14, while `m14`, with the largest
team (seven), is asked by only three people outside it. Some heads work as
advisers to the whole firm. Others run a department that keeps its advice
to itself.

**Pitfalls.** A boss whom few outsiders ask is not a bad boss. Some
managers keep their teams focused on purpose. The numbers start a
conversation about how a unit works; they don't end it.

## The chart, the advice and the friendships as architectures [Intermediate]{.level}

**You want** a few numbers that say how an organization is wired: how
many people each boss directs, how fast word can travel, and whether ties
run up and down the hierarchy or across it.

::: ingredients
**Ingredients:** `org-hightech.gdf` · `oraStats` · `reverseEdges`
:::

```python
rows = []
for rel in ["reports", "advice", "friends"]:
    makeFromGDF("org-hightech.gdf")
    remove(relation != rel)
    if rel == "reports": reverseEdges()       # boss -> report, as ORA reads a chart
    st = oraStats(level)
    rows.append((rel, round(st["span of control"], 1), round(st["average speed"], 2),
                 round(st["reciprocal links"], 2), round(st["sequential links"], 2),
                 round(st["skip links"], 2), round(st["lateral links"], 2)))
rows >> table(columns=["relation", "span", "speed", "reciprocal", "sequential", "skip", "lateral"])
```

**How it works.** `oraStats` gives the measures of *organizational
architecture* from CMU's ORA (Carley 2002). Each is a share of the ties or
an average over people:

- *span of control*: how many ties go out from each person who has any;
- *average speed*: the mean of 1 / distance over all ordered pairs, so 1
  when everyone reaches everyone directly;
- *reciprocal*, *pooled* and *sequential* links: ties returned, ties into
  someone who has other incoming ties, and ties that are neither (a chain
  of hand-offs);
- *skip links*: ties you could drop and still get from one end to the other,
  the shortcuts;
- *lateral links*, given a level field: ties between people on the same level.

The three relations come out very differently:

| | span | speed | reciprocal | sequential | skip | lateral |
|---|---|---|---|---|---|---|
| reports | 4.0 | 0.07 | 0 | 1 | 0 | 0 |
| advice | 9.0 | 0.71 | 0.47 | 0 | 0.99 | 0.55 |
| friends | 5.4 | 0.52 | 0.45 | 0.01 | 0.95 | 0.75 |

The chart is a pure tree: the president directs four vice presidents, and
the five of them direct 16 managers; every tie is a hand-off down the
line, and nothing skips a level. Advice is the opposite: almost every tie
has a way around it, and word reaches most people in one or two steps.
Two people chosen at random share a level 60% of the time. Advice ties do
so less often (55%), so advice crosses the hierarchy; friendships do so
more often (75%), so friends stay among peers.

**Variations.** Without a level field, `dagLevel()` makes one from a
directed acyclic network, and `oraStats(a)` with a node measures levels as
the distance from that node. `oraStats()` also counts *interlockers* and
*radials*, the people in many or few triangles (fields `is_interlocker`,
`is_radial`).

**Pitfalls.** Direction matters. The data's `reports` edges point from a
manager to their boss; read that way the span of control is 1 and every
tie is "pooled", because each boss has several reports pointing in. ORA
reads a chart as boss → report, hence `reverseEdges()`. Pooled links
follow the guide's formula (the receiving end has another incoming tie);
the guide's prose describes the sending end instead.

**See also.** [Draw the org chart](#draw-the-org-chart-basic), [Is advice a ladder?](#is-advice-a-ladder-intermediate) and [*SNA: Advice, work and friendship: kinds of tie compared*](GUESS-for-sna.html#advice-work-and-friendship-kinds-of-tie-compared-intermediate).

## Does the chart predict who asks whom? [Advanced]{.level}

**You want** to test whether advice follows the reporting lines, the
departments, or seniority, with a test that suits network data.

::: ingredients
**Ingredients:** `org-hightech.gdf` · `qapRegression`
:::

```python
makeFromGDF("org-hightech.gdf")
subgraph(relation == "reports", "chart")
use("main")
subgraph(relation == "advice", "advice")
qapRegression("edges", ["chart", (dept, "same"), (tenure, "receiver"), (level, "receiver")])
```

**How it works.** MR-QAP regresses one relation on others over every
ordered pair of managers (420 here). The question is whether `a` asks `b`
for advice, given whether `a` reports to `b` (the graph `chart`, given by
name), whether they share a department, and `b`'s tenure and level. The
p-values come from shuffling the managers, which keeps each relation's
structure intact.

A reporting tie raises the chance of an advice tie by 0.33 (p = 0.004).
Sharing a department adds nothing once the reporting line is known (p =
0.59). Being senior, in years or in rank, helps a little (p ≈ 0.06–0.07).
Together these explain only 10% of the variation (R² = 0.10): most of who
asks whom in this firm is not in the chart.

**See also.** [*SNA: Does one relation predict another? (QAP)*](GUESS-for-sna.html#does-one-relation-predict-another-qap-advanced).

## Does advice run down the hierarchy? [Advanced]{.level}

**You want** to know whether advice in a firm has a direction: whether it
flows from senior to junior along chains that never loop back, or goes
round in circles among peers.

::: ingredients
**Ingredients:** `org-hightech.gdf` · `ergm`
:::

```python
makeFromGDF("org-hightech.gdf")
remove(relation != "advice");
f = ergm(edges + mutual + gwesp(0.5, type="OTP") + gwesp(0.5, type="ITP") + nodeifactor(level) + nodematch(dept))
f
```

**How it works.** In a directed network, two people who both ask a third
can be linked by that third in different ways. A *transitive* partner
(`OTP`) closes a chain i → k → j with a direct tie i → j: if I ask you and
you ask her, I ask her too. A *cyclic* partner (`ITP`) closes j → k → i
with i → j, so the three asks go round in a circle. A hierarchy has many
of the first and few of the second.

That is what the 21 managers show. Transitive closure is positive (0.94,
p = 0.006) and cyclic closure strongly negative (−0.54, p < 0.001): advice
runs along chains and almost never loops back. Vice presidents (level 2)
are asked more than managers (1.25, p < 0.001); the president, a single
person, can't be told apart from the managers (p = 0.29). Asking back (mutual, 0.75) is still
common, and once the structure is accounted for, sharing a department adds
little (0.22, p = 0.38). The estimates come from simulation and move a
little between seeds; the signs and sizes above hold across them.

**Variations.** `type="OSP"` (two people who ask the same person) and
`type="ISP"` (two people asked by the same person) measure shared
sources and shared audiences. `transitive` and `intransitive` count
closed and open two-paths directly. For a model of who asks whom across
ranks with no dependence between ties, `nodemix(level)` gives a term for
every pair of levels (the first is the baseline), and is exact.

**Pitfalls.** The two closure terms are correlated; read them together.
With 21 people, the fit takes under a second; on networks of thousands
it takes seconds to minutes. Check the fit with `ergmGOF(f)`.

**See also.** [*SNA: Is it homophily, or just friends of friends? (ERGM)*](GUESS-for-sna.html#is-it-homophily-or-just-friends-of-friends-ergm-advanced).

## Who works with whom in a disaster? [Intermediate]{.level}

**You have** the organizations that responded to an emergency and who
worked with whom. **You want** to know what brought organizations
together: being local, or being the same kind of agency.

::: ingredients
**Ingredients:** `emon.gdf` · `colorize` · `ergm`
:::

Drabek and colleagues (1981) studied the search-and-rescue
organizations in seven emergencies in the United States. `emon.gdf`
holds all seven; `network` says which. statnet's workshops use the
response to the 1975 Texas floods. Keep that one:

```python
makeFromGDF("emon.gdf")
remove(network != "Texas");
sponsorship >> color
e1 = ergm(edges + nodematch(location) + nodefactor(sponsorship))
e1
```

25 organizations, 186 directed working ties. `location` says whether
an organization was local (`L`), from outside (`NL`) or both (`B`).
Organizations from the same place were more likely to work together:
+0.47 on the log-odds scale (p = 0.03), about 1.6 times the odds. Who
sponsored them (city, county, state, federal or private) made no clear
difference to how many ties they had.

**How it works.** `nodematch(location)` counts the ties between
organizations with the same location; `nodefactor(sponsorship)` counts
each sponsor type's ties, against the first type as the baseline. Both
depend only on the two organizations, so the fit is a logistic
regression over all 600 ordered pairs.

**Variations.** The other six emergencies: `remove(network !=
"MtStHelens")` and the like. Edge `frequency` says how often two
organizations were in contact (1 continuously, 4 about once a day):
`remove(frequency > 2)` keeps the frequent contacts only. `command_rank`
and `decision_rank` rate each organization's part in running the
response; some are missing, so drop those organizations (`remove(command_rank
== None)`) before using them in a model.

## Several relations at once, or several organizations in one model [Advanced]{.level}

**You have** more than one relation among the same people (advice,
friendship, reporting), or the same relation in several organizations.
**You want** one model: whether one relation goes with another, or what
holds across organizations of different sizes.

::: ingredients
**Ingredients:** `org-hightech.gdf`, `emon.gdf` · `ergm(layers=)` · `ergm(networks=)` · `ergmGOF`
:::

These follow statnet's ergm.multi (Krivitsky, Koehly and Marcum 2020).
Krackhardt's managers have three relations in the edge field
`relation`. `layers=relation` makes each value a layer, and `L(term,
layer)` counts a term on one layer, or on a combination such as
`advice & friends` (both ties at once):

```python
makeFromGDF("org-hightech.gdf")
h = ergm(L(edges, advice) + L(edges, friends) + L(edges, reports) + L(edges, advice & friends), layers=relation, seed=1)
h
```

The first three rows set each relation's own density. The last asks
whether advice and friendship go together more than their densities
alone would give: they do, +0.76: when one manager names another as a
friend, the odds that they also go to them for advice roughly double
(e^0.76^ ≈ 2.1). Of the 102 friendships, 60 come with advice.

Now one relation across several organizations. `emon.gdf` holds the
search-and-rescue responses to seven emergencies; the node field
`network` says which. `networks=network` keeps them apart (no ties
between them), and `N(terms, ~covariates)` lets a coefficient depend on
each network, here its size `n` (after `~`, `n` is always the network's
size, even if you have a variable `n` of your own):

```python
makeFromGDF("emon.gdf")
n1 = ergm(N(edges, ~log(n)) + N(nodematch(sponsorship)), networks=network)
n1
ergmGOF(n1, GOF=edges)
```

`N(log(n))~edges` is −1.08: larger responses are sparser, almost
exactly as if each organization had the same number of partners however
many organizations took part (−1 would be exactly that). Organizations
with the same sponsor work together more in every emergency (+0.26).
`ergmGOF` checks each network: size alone misses most of them. Mount
St Helens had 123 ties where the model expects 177, the Lake Pomona
flood 148 against 120. Something besides size set how connected each
response was.

**How it works.** The layers are stacked into one network with a copy
of the nodes for each relation, and `L` picks which copies a term
counts. With `networks=`, each statistic is summed over networks, and
`N(term, ~lm)` multiplies it by the network-level covariates, so the
coefficient is a linear model of each network's attributes.

**Variations.** `CMBL()`, `mutualL([advice, friends])` and
`twostarL([advice, friends], "path")` are other cross-layer terms.
`L(edges, advice & ~friends)` counts advice without friendship.
`N(edges + mutual, ~I(n <= 20))` gives small networks their own
coefficients. `ergmStats(..., layers=relation)` counts without fitting.
`simulateERGM(h)` writes simulated layers back into `relation`.

**Pitfalls.** Models with cross-layer terms are fitted by simulation and
take longer as layers grow: the same model on the law firm's 71
attorneys takes about two minutes. `layers=` and `networks=` can't yet be
combined in one model.

## Who emails whom next? [Advanced]{.level}

**You want** to know why each email went to the person it did. Was it
habit, answering someone who wrote first, a friend of a friend, or staying
inside the team? A relational event model reads the log of emails in
order. For each email, it asks what made that pair likelier than every
other pair that could have written at that moment.

::: ingredients
**Ingredients:** `emails-SIMULATED.gdf` · `relationalEvents`
:::

```python
makeFromGDF("emails-SIMULATED.gdf")
fit = relationalEvents(day, covariates=["team"])
```

**How it works.** Each of the 1200 emails is one choice among all 870
ordered pairs of the 30 people, with the terms counted over the emails
before it. Answering is the strongest habit: having been emailed by someone
multiplies the rate of writing back by 2.70 (reciprocity 0.99, se 0.08).
Writing again to someone already written to multiplies it by 2.33 (inertia
0.85). A shared contact adds a factor of 1.58 (transitivity 0.46), and being
in the same team 3.86 (1.35). Busy senders and popular receivers add
nothing (senderOut −0.06, p = 0.51; receiverIn 0.02, p = 0.84). That matches
the simulation, which planted 0.8 inertia, 1.0 reciprocity, 0.3
transitivity and 1.2 for the same team, and nothing for activity or
popularity.

**Variations.** `controls=10` compares each email with 10 random pairs
instead of all 870, which is how long logs stay fast. The estimates are
close (inertia 0.86, reciprocity 1.08, same team 1.30) with wider standard
errors.

## What if nobody wrote back? [Advanced]{.level}

**You have** a log of who emailed whom, and when. **You want** to know
which habits drive the conversation, how well a model of them predicts
the next email, and what the log would look like if one habit
disappeared.

::: ingredients
**Ingredients:** `emails-SIMULATED.gdf` · `pShiftCount` · `relationalEvents` · `simulateEvents`
:::

These steps follow statnet's relevent workshops, on the simulated email
log from [Who emails whom next?](#who-emails-whom-next-advanced). Start
with what happens from one email to the next. Gibson's *participation
shifts* label each pair of consecutive emails: AB-BA is B answering A
straight away, AB-AY is A writing on to someone new, AB-XY is two other
people:

```python
makeFromGDF("emails-SIMULATED.gdf")
pShiftCount(day)
```

281 emails answer the one just before (AB-BA), far more than chance
among 870 possible pairs. Now model the habits, with relevent's terms:

```python
fit = relationalEvents(day, stats=["PSAB-BA", "RRecSnd", "RSndSnd", "OTPSnd"])
```

- `PSAB-BA`, an immediate reply, multiplies the rate of the reply email by
  4.3.
- `RRecSnd` is *recency*: writing to whoever wrote to you most recently.
  It's measured on a scale from 0 to 1, so its multiplier, 16, is for the
  most recent correspondent against one who never wrote.
- `RSndSnd` is the same for whom you wrote to most recently (13).
- `OTPSnd`, 1.27 for each shared contact: A writes to B more if A wrote to
  people who wrote to B.

How good is the model at guessing? For each email it ranks all 870 pairs
by their rate. The result has the share of emails where its top pair was
right:

```python
fit["match"]
```

It names the right sender and receiver a quarter of the time (0.25), the
right sender 27% of the time and the right receiver 33%. Picking at
random would be right once in 870.

**An experiment.** Simulate the log again from the fit, then knock out
the immediate reply and see how much conversation is left. `replies`
counts emails that answer the one before:

```python
def replies(ev):
    return sum(1 for a, b in zip(ev, ev[1:]) if (b[0], b[1]) == (a[1], a[0]))
base = [replies(simulateEvents(fit, seed=k)) for k in range(10)]
no_reply = [replies(simulateEvents(fit, coef={"PSAB-BA": 0}, seed=k)) for k in range(10)]
neither = [replies(simulateEvents(fit, coef={"PSAB-BA": 0, "RRecSnd": 0}, seed=k)) for k in range(10)]
[("fitted", sum(base) / 10), ("no immediate reply", sum(no_reply) / 10), ("no reply, no recency", sum(neither) / 10)] >> table(columns=["model", "replies"])
```

With the fitted habits, a simulated log has about 188 immediate replies,
fewer than the real 281: the model misses some of what keeps exchanges
going. Without the immediate reply, about 51 remain, carried by recency,
since people still answer whoever wrote to them last, only later. Take
recency away as well and replies all but vanish (1.3): in this office,
quick replies come from these two habits and nothing else.

**How it works.** A relational event model (Butts 2008) treats each
email as the next of many possible events, each happening at a rate that
depends on the history so far. `relationalEvents` fits the coefficients by
maximum likelihood; with only the order of the emails, as here, each email
is a choice among all pairs. `ordinal=False` uses the times too, so a
quiet spell also counts as evidence. `simulateEvents` runs the same rates
forward, one event at a time, with whatever coefficients you give it.

**Variations.** `simulateEvents(fit, prefix=first, until=50)` continues an
observed log (`first`, a list of `(sender, receiver, time)`) from where it
stops. `CovSnd(x)`, `CovRec(x)` and `CovInt(x)` add numeric node fields;
simulation reads them when it runs, so change a field and simulate again
to test an intervention. `fixed={"PSAB-BA": 0}` fits with a coefficient
held. The seven-term model `["PSAB-BA", "PSAB-BY", "PSAB-XA", "RRecSnd",
"RSndSnd", "OTPSnd", "NTDegRec"]` adds popularity among receivers and
lowers the BIC from 9042 to 8418; `fit["bic"]` compares models fitted to
the same log.

**Pitfalls.** Simulated logs vary a lot from run to run: average over
several seeds, as above, before comparing. Recency and reply terms
overlap (both say "answer people who wrote to you"), so knocking out one
leaves the other to carry some of its weight. Emails with the same time
all see the history before any of them.

## Who talks next, on a radio channel or in a classroom? [Advanced]{.level}

**You have** a record of who spoke to whom, in order (and perhaps when).
**You want** to know whether a few people run the conversation because
of their role, or whether ordinary habits of conversation explain it.

::: ingredients
**Ingredients:** `wtc-police-calls.gdf`, `mcfarland-classroom.gdf` · `relationalEvents`
:::

These are the two datasets of statnet's relevent workshop. The first is
481 radio calls among 37 responders on police radio channels during the
World Trade Center attack (Butts, Petrescu-Prahova and Cross 2007), in the order they
were made. Three of them held institutional coordinating roles (`icr`):

```python
makeFromGDF("wtc-police-calls.gdf")
w1 = relationalEvents(order, stats=["CovInt(icr)"], nodes="all")
```

`CovInt(icr)` asks whether calls involving the coordinators were more
common: much more, ×8.2 on the rate. `nodes="all"` keeps every responder
in the set of possible callers and receivers, including two who never
called or were called, as statnet does. Now add habits of conversation:

```python
w6 = relationalEvents(order, stats=["CovInt(icr)", "PSAB-BA", "PSAB-BY", "PSAB-AY", "RRecSnd", "RSndSnd", "NTDegRec"], nodes="all")
w6["match"]
```

Answering a call right away (`PSAB-BA`) multiplies its rate by about 200;
handing on to someone else (`PSAB-BY`, ×6.4) and calling again
(`PSAB-AY`, ×5.2) matter too, as do recency and how often someone has
been called (`NTDegRec`). With them in the model, the coordinators'
effect falls from ×8.2 to ×2.0: most of their prominence came from being
answered and called back. The BIC falls from 6200 to 2319, and the model
names the right caller and receiver of the next call 68% of the time.

The second is a classroom: 691 remarks among two teachers and 18
students over 51 minutes (Bender-deMoll and McFarland 2006), with
the time of each. `ordinal=false` uses the times, so a quiet stretch
counts as evidence too; `end=` is when observation stopped:

```python
makeFromGDF("mcfarland-classroom.gdf")
c6 = relationalEvents(minute, stats=["intercept", "CovSnd(teacher)", "CovRec(teacher)", "RRecSnd", "RSndSnd", "PSAB-BA", "PSAB-AY", "PSAB-BY"], ordinal=false, end=50.92)
```

The teachers spoke more (×3.5 as speakers) but were addressed less
(×0.47). A reply to the last speaker (×102) and a speaker going on to
someone else (×18) were the strongest habits. `intercept` is the base
rate for one pair, e^−4.98^ ≈ 0.007 remarks a minute; across all 380
ordered pairs, about 2.6 a minute before the other effects.

**How it works.** As in [What if nobody wrote
back?](#what-if-nobody-wrote-back-advanced), each event is the next of
many possible ones, each happening at a rate set by the history so far.
With `ordinal=true` (the default) only the order counts; with
`ordinal=false` the waiting times count too, so the rates are per minute
and `intercept` sets their level.

**Variations.** `simulateEvents(c6, seed=1)` replays the class from the
model; `simulateEvents(c6, coef={"PSAB-BA": 0})` asks what it would look
like if no one answered right away. `pShiftCount(order)` counts the
participation shifts that the `PSAB` terms model.

**Pitfalls.** The classroom times were nudged slightly in the original
data to separate remarks at the same moment. Events with the same time
all see the history before any of them.

## Who sees the organization as it is? [Advanced]{.level}

**You have** each person's view of the whole network. **You want** to know
who sees the advice network accurately, and whether it goes with being
asked.

::: ingredients
**Ingredients:** `org-hightech.gdf` · `org-hightech-perceptions.csv` · plain Python · `consensus` · `bbnam`
:::

```python
makeFromGDF("org-hightech.gdf")
subgraph(relation == "advice", "advice")
import csv
seen = {}
for r in csv.DictReader(open("org-hightech-perceptions.csv")):
    if r["relation"] == "advice":
        seen.setdefault(r["perceiver"], set()).add((r["Source"], r["Target"]))
actual = set((e.node1.name, e.node2.name) for e in g.edges)
addNodeField("accuracy", DOUBLE, 0)
for n in g.nodes:
    n.accuracy = 1 - len(seen[n.name] ^ actual) / (21 * 20)
[(n, n.title, round(n.accuracy, 2), len(seen[n.name])) for n in highest(accuracy, 4)] >> table(columns=["manager", "title", "accuracy", "ties seen"])
[(n, n.title, round(n.accuracy, 2), len(seen[n.name])) for n in sortBy(accuracy)[:3]] >> table(columns=["manager", "title", "accuracy", "ties seen"])
import numpy as np
round(float(np.corrcoef([n.accuracy for n in g.nodes], [n.indegree for n in g.nodes])[0, 1]), 2)
```

**How it works.** Krackhardt asked each manager about every pair of
managers, not just their own ties. The "actual" network here is what each
person said about their own asking: 190 ties. A manager's `accuracy` is
the share of the 420 ordered pairs on which their picture agrees with it
(`^` gives the pairs that differ).

The most accurate are vice presidents `m2` and `m18` (0.71 and 0.70) and
managers `m4` and `m10`. The least accurate are near 0.61, and they fail in
different ways: `m1` sees 277 advice ties, far more than exist, while
`m14` sees only 138 and misses many. Accuracy goes with being asked
(correlation 0.48): those whom others come to also see best who goes to
whom. Krackhardt argued that this kind of accurate picture is itself a
source of influence.

**Variations.** `consensus` and `bbnam` (from sna) read every
manager's picture at once. Load the perceptions as edges, one per
report, with the reporting manager in the edge field `perceiver`:

```python
use("main")
makeFromCSV("org-hightech-perceptions.csv", directed=true)
remove(relation != "advice");
consensus(by=perceiver)
majority = set((e.node1.name, e.node2.name) for e in g.edges)
{"majority ties": len(majority), "also reported by the askers": len(majority & actual)} >> table
```

`consensus` keeps the ties at least half the managers report and opens
them in a new tab. Only 95 ties have a majority, and 76 of those are
among the 190 that the askers themselves report. The firm agrees on a
core of the advice network and disagrees about the rest.

Butts' network accuracy model (`bbnam`) goes further. It treats the
true network as unknown and gives each manager two error rates: the
share of real ties they miss and the share of non-ties they invent.

```python
use("main")
rates = bbnam(by=perceiver, model="actor")
estimated = set((e.node1.name, e.node2.name) for e in g.edges)
len(estimated), len(estimated & actual)
[(g.nodes[m], round(1 - len(seen[m] ^ actual) / 420, 2), round(rates["em"][m], 2), round(rates["ep"][m], 2)) for m in ["m2", "m18", "m1", "m14", "m17"]] >> table(columns=["manager", "accuracy", "misses", "invents"])
```

Its network has 137 ties, 103 of them self-reported. The error rates
separate what one accuracy score mixes up. `m1`, near the bottom on
accuracy (0.61), misses only 11% of ties but invents 53%. `m17`, with
about the same accuracy (0.62), misses 66% and invents almost none
(2%); `m14`, who sees few ties, misses 40%. The vice president `m2`
(0.71) misses 37% and invents 9%. Both kinds of error are measured
against the model's network, not the self-reports, so the order differs
from the accuracy column. The fit takes under a second.

**Pitfalls.** Comparing with self-reports assumes people know their own
ties. They mostly do for advice they seek; less so for friendship, where
two people often disagree about whether they are friends.

# Silos and bridges

## Which offices are silos? [Basic]{.level}

**You want** to know how much work stays inside each office or practice,
compared with what chance would give.

::: ingredients
**Ingredients:** `org-lawfirm.gdf` · `eiIndex` · `joinCounts`
:::

```python
makeFromGDF("org-lawfirm.gdf")
subgraph(relation == "cowork", "cowork")
frLayout()
office >> color
legendFor(office)
g.nodes.size = 14
g.edges.color = "150,150,150,25"
g.edges.width = 0.5
interEdges(office).color = "200,40,40,90"
ei = eiIndex(office)
n = len(g.nodes)
[(o, ei["groups"][o], round(1 - 2 * (len(office == o) - 1) / (n - 1), 2)) for o in ["Boston", "Hartford", "Providence"]] >> table(columns=["office", "E-I", "chance"])
eiIndex(practice)["groups"]
joinCounts(office, permutations=200)
```

![Lazega's law firm: who works with whom, colored by office; ties between offices in red](img/org-offices.png)

**How it works.** Krackhardt and Stern's E-I index is (ties across − ties
within) / all ties, from −1 (everything inside) to +1 (everything
outside). On its own it misleads, because a small group is *expected* to
be mostly external: most of the firm is outside it. If ties fell at
random, a group of *k* people among *n* would score
1 − 2(*k* − 1)/(*n* − 1), and the table puts that beside each office's
actual index.

Boston (48 attorneys) scores −0.70 where chance gives −0.34. Hartford (19)
scores −0.32 where chance gives +0.49: it is the real silo, keeping its work
at home far beyond what its size explains. Providence, with four
attorneys, scores +0.71, close to the +0.91 of chance: it can't be a silo
with four people. `joinCounts` says the same with a test: Hartford's ties
to itself are 2.4 times what shuffled offices give, and its ties to Boston
under half (p = 0.01, the smallest 200 shuffles can show). The two
practices are inward too (−0.41 corporate, −0.58 litigation).

**See also.** [*SNA: Is this pattern more than chance?*](GUESS-for-sna.html#is-this-pattern-more-than-chance-intermediate).

## Brokers between offices [Intermediate]{.level}

**You want** the people who carry work between offices, and how they do
it.

::: ingredients
**Ingredients:** `org-lawfirm.gdf` · `brokerage` · `interEdges`
:::

```python
makeFromGDF("org-lawfirm.gdf")
subgraph(relation == "cowork", "cowork")
brokerage(office)
addNodeField("across", INTEGER, 0)
for n in g.nodes:
    n.across = n.brokerage_total - n.brokerage_coordinator
highest(across, 5) >> table(office, status, across, brokerage_liaison)
frLayout()
office >> color
legendFor(office)
across >> size(6, 40)
g.edges.color = "150,150,150,20"
g.edges.width = 0.5
interEdges(office).color = "200,40,40,60"
highest(across, 5).labelvisible = true
```

![Brokers between offices, sized by the brokerage that crosses an office line; ties between offices in red](img/org-brokers.png)

**How it works.** `brokerage(office)` counts Gould and Fernandez's five
roles for every attorney: each time they sit between two people who don't
work together directly, the three people's offices name the role.
The total is in `brokerage_total`, each role in `brokerage_<role>`.
`across` is everything except *coordination*, brokering inside one's own
office.

One partner stands out: `a15`, in Providence, with 466 crossing paths, 147
of them as a *liaison* between two other offices (Boston and Hartford).
The next four, two Hartford and two Boston partners, broker mostly for
their own office as *representatives* and *gatekeepers*, and rarely as
liaisons. All five are partners.

**See also.** [*SNA: Five ways to broker*](GUESS-for-sna.html#five-ways-to-broker-gould-and-fernandezs-roles-intermediate).

## What if a broker leaves? [Intermediate]{.level}

**You want** to know how much of the work between offices depends on one
person, and who would carry it next.

```python
makeFromGDF("org-lawfirm.gdf")
subgraph(relation == "cowork", "cowork")
across = interEdges(office)
providence = [e for e in across if "Providence" in (e.node1.office, e.node2.office)]
len(across), len(providence), len([e for e in providence if a15 in (e.node1, e.node2)])
immediateImpact([a15], perNode=true)
[(n, n.office, round(n.impact_betweenness)) for n in highest(impact_betweenness, 3)] >> table(columns=["attorney", "office", "impact on betweenness"])
```

**How it works.** `interEdges(office)` is the set of ties between
offices: 253 of them. 83 involve Providence, and `a15` is on 50 of those,
60%. If they left, Providence's link to the rest of the firm would lose
more than half its ties.

`immediateImpact` (as in ORA) removes the person from a copy and compares
the whole network before and after. Here it barely moves: the firm stays
in one piece, and the average distance grows from 1.74 to 1.75 steps. The
firm as a whole is dense enough to absorb one departure. One office isn't,
which is why the question has to be asked per unit, not only for the
whole. `perNode=true` stores each remaining person's change in
betweenness: Boston partners `a24`, `a16` and `a19` gain most, the
likely new routes.

**See also.** [*SNA: What if these people leave?*](GUESS-for-sna.html#what-if-these-people-leave-intermediate).

## What if some people didn't answer? [Intermediate]{.level}

**You have** a survey where some people never filled in the form. Others
still named them, but their own ties are missing, so they look like
loners. **You want** a sensible guess at those ties, and to know how good
it is. To test it, we hide ten lawyers' friendship nominations and see how
many each method gets back.

::: ingredients
**Ingredients:** `org-lawfirm.gdf` · `imputeTies`
:::

```python
makeFromGDF("org-lawfirm.gdf")
remove(relation != "friends");
skipped = [a5, a12, a19, a26, a33, a40, a47, a54, a61, a68]   # pretend these ten never answered
hidden = [(e.node1, e.node2) for e in g.edges if e.node1 in skipped]
remove([e for e in g.edges if e.node1 in skipped]);
right = {}
for m in ["reconstruct", "preferential", "model"]:
    new = imputeTies(missing=skipped, method=m, covariates=[office, status])
    right[m] = [t for t in [(e.node1, e.node2) for e in new] if t in hidden]
    remove(new);
found = lambda m, v: len([t for t in right[m] if t[0] == v])
[(v, len([t for t in hidden if t[0] == v]), found("reconstruct", v), found("preferential", v), found("model", v)) for v in skipped] >> table(columns=["lawyer", "hidden", "reconstruct", "preferential", "model"])
```

**How it works.** The ten lawyers named 76 friends between them.
Reconstruction guesses 78 ties and 35 are right. It works because
friendship is mostly mutual: the model's reciprocity coefficient is +2.98,
the largest it fits. The model guesses 90 and gets 29 right; it also learns
that friends share an office (+1.30) and a status (+1.13). Preferential
attachment gets 10 of 100 right, about what random ties at this network's
density (12%) would give: popularity alone says little about who one person
counts as a friend. The misses are uneven. `a12` named 22 friends and
reconstruction finds 8; `a33` named 12 and only 2 are found, because few of
the people `a33` named named `a33` back.

## Is advice a ladder? [Intermediate]{.level}

**You want** to know whether advice flows up the status ladder (associates
ask partners) and whether it forms a strict hierarchy.

```python
makeFromGDF("org-lawfirm.gdf")
subgraph(relation == "advice", "advice")
up = len([e for e in g.edges if e.node1.status == "associate" and e.node2.status == "partner"])
down = len([e for e in g.edges if e.node1.status == "partner" and e.node2.status == "associate"])
up, down, len(g.edges)
reciprocity()
krackhardt()
qapCorrelation("edges", (seniority, "receiver"))
```

**How it works.** Of 892 advice ties, 242 run from an associate to a
partner and only 59 the other way: advice flows up. But it isn't a strict
ladder. 39% of ties are returned (`reciprocity`), and Krackhardt's
*hierarchy* score, 1 for a pure chain of command and 0 when everyone can
reach everyone both ways, is 0.16. Seniority of the person asked
correlates with being asked (QAP r = 0.17, p = 0.002), but weakly. Most
advice in this firm moves among peers, with a steady upward current.

**See also.** [*SNA: Is the hierarchy really a hierarchy?*](GUESS-for-sna.html#is-the-hierarchy-really-a-hierarchy-intermediate).

# Who knows what, who does what

The rest of the book adds the work itself. In ORA's terms, a
*meta-network* has nodes of several classes (people, tasks, knowledge,
resources), and every pair of classes is a network of its own. The SNA
volume's [*Build a meta-network*](GUESS-for-sna.html#build-a-meta-network-intermediate)
introduces the commands on a 12-person sample, `makeSample("org")`. Here
they run on a simulated company of 55 people.

## Look at the work, not just the people [Basic]{.level}

**You want** one picture of people, tasks, knowledge and resources, and a
count of each kind of tie.

::: ingredients
**Ingredients:** `org-company-SIMULATED.gdf` · `metaNetwork` · `subgraph` · `metaStyle` · `labelAdjustLayout`
:::

```python
makeFromGDF("org-company-SIMULATED.gdf")
metaNetwork()
work = [e for e in g.edges if e.relation in ("assigned", "knows", "has", "needs", "precedes")]
subgraph(work, "work")
metaStyle()
forceAtlas2Layout()
mirrorLayout()
(nodeclass == "agent").size = 7
(nodeclass != "agent").size = 18
(nodeclass != "agent").labelvisible = true
g.edges.color = "140,140,140,45"
g.edges.width = 0.5
labelAdjustLayout()
```

![The work around the people: tasks (teal), knowledge (green) and resources (red) among the 55 people (small blue)](img/org-meta.png)

**How it works.** The class of each node is in the field `nodeclass`
(`agent`, `task`, `knowledge`, `resource`), and `metaNetwork()` lists each
pair of classes with its ties, split by `relation`: 185 advice ties among
the 55 people, 143 "knows" ties to the 14 kinds of knowledge, 80
assignments to the 10 tasks, 26 needs from tasks to knowledge, and so on.
The picture leaves out the ties among people: `subgraph(work, "work")`
opens just the ties of the work (assigned, knows, has, needs, precedes) as
a graph of their own. `metaStyle` gives each class ORA's color and shape,
and a force layout pulls each task toward its people and what it needs,
so the departments' corners of the work show: engineering's design,
firmware and testing on one side, the finance and people tasks on
another, onboarding and forecast between Sales and Operations. Only the
30 non-people are labeled; `labelAdjustLayout` moves nodes just enough
for the labels not to collide.

**Variations.** `metaLayout()` puts each class in a band of its own,
which reads well for a small meta-network like `makeSample("org")`; with
55 people in one band, the other bands get squeezed.

## Who lacks what their tasks need? [Intermediate]{.level}

**You want** the knowledge each person's tasks call for that they don't
have themselves.

::: ingredients
**Ingredients:** `org-company-SIMULATED.gdf` · `composeNetworks` · `metaMatrix`
:::

```python
makeFromGDF("org-company-SIMULATED.gdf")
_ = composeNetworks("agent", "task", "knowledge")
has, people, skills = metaMatrix("agent", "knowledge", relation="knows")
needs, _, _ = metaMatrix("agent", "knowledge", relation="derived:agent-task-knowledge")
gap = (needs > 0) & (has == 0)
int(gap.sum()), int((needs > 0).sum())
sorted(((p, p.title, int(gap[i].sum())) for i, p in enumerate(people)), key=lambda r: (r[2], r[0].name), reverse=True)[:4] >> table(columns=["person", "title", "gaps"])
[(skills[j], int(gap[:, j].sum())) for j in range(len(skills)) if gap[:, j].sum() >= 10] >> table(columns=["knowledge", "people lacking it"])
```

**How it works.** `composeNetworks("agent", "task", "knowledge")`
multiplies who-does-what by what-needs-what: the knowledge each person's
tasks call for, as new ties with relation `derived:agent-task-knowledge`.
`metaMatrix` returns that block and the "knows" block as matrices over the
same people and skills, so the gap is one line of arithmetic: needed and
not known.

110 of the 192 needs are gaps. That isn't alarming by itself: a task needs
its knowledge *somewhere* on its crew, not in every member. The gaps show
where people depend on each other. Marco, an Operations manager, has 7,
because he is on five tasks (the planted overload). Accounting is the
skill most often needed and missing (19 people), because three
cross-department tasks (forecast, pricing, payroll) need it.

## Key-person risk [Intermediate]{.level}

**You want** the people the organization can't do without, and what
exactly stops if one of them leaves.

::: ingredients
**Ingredients:** `org-company-SIMULATED.gdf` · `exclusivity` · `workload` · `taskCompletion` · `keyEntities`
:::

```python
makeFromGDF("org-company-SIMULATED.gdf")
exclusivity(count=3)
workload(count=3)
metaStyle()
showOnly(egoNetwork(Noor))
egoNetwork(Noor).labelvisible = true
Noor.color, Noor.size = orange, 20
g.edges.color = "140,140,140,60"
frLayout()
mirrorLayout()
labelAdjustLayout()
center(egoNetwork(Noor))
```

![Noor's neighborhood: their tasks, knowledge, resource and colleagues](img/org-keyperson.png)

```python
showAll()
saveState("before")
removeNode(Noor);
taskCompletion()
keyEntities(3, compare="before")
```

**How it works.** `exclusivity()` adds exp(1 − holders) for each item a
person has: 1 for an item no one else has, almost nothing for a shared
one. Noor scores 1 on knowledge and 1 on resources: the only person who
knows test automation and the only holder of the test lab. Nobody else is
above 0.07. `workload()` ranks by ORA's cognitive demand instead, a
different risk: Marco, on five tasks, tops it (0.22), ahead of Esme and
Lucia.

The what-if is plain: save a state, remove Noor, and measure.
`taskCompletion()` drops from every task fully supplied to 90% of tasks
having the knowledge they need and 80% the resources: testing has lost
test automation, and firmware build and testing have lost their lab.
`keyEntities(compare="before")` reports what changed, item by item: test
automation and the test lab go from "sole holder" to no holder at all.
`loadState("before")` brings Noor back.

**Variations.** The same three lines answer "what if this whole team
leaves?": `removeNode` takes a set, such as `(dept == "Finance")`.

**See also.** [*SNA: Who is overloaded, and who is irreplaceable?*](GUESS-for-sna.html#who-is-overloaded-and-who-is-irreplaceable-intermediate).

## Communication that should happen but doesn't [Intermediate]{.level}

**You want** pairs of people who share work but have no tie at all, and
the people least connected to those they depend on.

::: ingredients
**Ingredients:** `org-company-SIMULATED.gdf` · `potentialErrors` · `congruence`
:::

```python
makeFromGDF("org-company-SIMULATED.gdf")
pe = potentialErrors()
cross = [r for r in pe if r["agents"][0].dept != r["agents"][1].dept]
len(pe), len(cross)
[(a, a.dept, b, b.dept) for r in cross for a, b in [r["agents"]] if r["knowledge similarity"] == 1] >> table(columns=["person", "dept", "other", "other's dept"])
congruence()
[(n, n.dept, round(n.agent_communication, 2)) for n in sortBy(nodeclass == "agent", agent_communication)[:4]] >> table(columns=["person", "dept", "communication"])
```

**How it works.** `potentialErrors()` (ORA's Potential Errors report)
lists pairs who share a task, or whose knowledge overlaps, but have no tie
of any kind: no reporting line, no advice, no friendship. There are 233 in
this company, too many to act on, so the recipe keeps the pairs from
different departments, where nobody will introduce them by accident. One
pair also knows exactly the same things: Basil in Sales and Quinn in
Operations, both on customer onboarding, the planted unlinked pair. Two
people doing the same job for the same customers without speaking is
where duplicated work and contradictory promises come from.

`congruence()` asks the same question for everyone at once.
*Communication congruence* (0.70) is the share of the ties people *need*
(shared tasks, handoffs, borrowed knowledge) that exist. Each person's own
share is in the node field `agent_communication`. Quinn is lowest, with
0.2: a natural first conversation to arrange.

## Do the people on a task share a picture? [Advanced]{.level}

**You want** a measure of how well information can circulate among the
people on each task.

```python
makeFromGDF("org-company-SIMULATED.gdf")
sa = situationAwareness(interaction="advice", proximity="friendship")
idx = {n: i for i, n in enumerate(sa["agents"])}
D = sa["dyad"]
rows = []
for t in (nodeclass == "task"):
    crew = [idx[n] for n in t.getNeighbors() if n.nodeclass == "agent"]
    pairs = [D[i][j] for i in crew for j in crew if i != j]
    rows.append((t, round(float(sum(pairs) / len(pairs)), 2), len(crew)))
sorted(rows, key=lambda r: r[1]) >> table(columns=["task", "shared awareness", "crew"])
```

**How it works.** Shared situation awareness (Graham, as in ORA) scores
each pair of people on how easily they come to see things the same way:
both well connected (eigenvector centrality), close in the advice network,
linked both ways, and here also friends (`proximity`). The result's
`dyad` matrix holds every pair's score. Averaging it over the pairs on
each task's crew gives a score per task.

The tasks with the least shared picture are pricing (0.06) and hiring
(0.08), both staffed across departments, against 0.22 for production run
and 0.35 for order fulfilment, run inside Operations. A task whose crew
doesn't talk can still get done, but each member works from their own
picture of it.

**Pitfalls.** ORA publishes no default weights for the terms; GUESS uses 1
for each. Compare tasks within one organization, not scores across
organizations.

# Planning change

## Plan training before you pay for it [Intermediate]{.level}

**You want** to know whether a training plan would cover what a
departure leaves missing, before anyone sits in a classroom.

::: ingredients
**Ingredients:** `org-company-SIMULATED.gdf` · `org-company-training-SIMULATED.csv` · `addTwoMode` · `taskCompletion`
:::

```python
makeFromGDF("org-company-SIMULATED.gdf")
removeNode(Noor);
taskCompletion()
addTwoMode("org-company-training-SIMULATED.csv", "person", "skill", classes=("agent", "knowledge"),
           weight="hours", relation="knows")
taskCompletion()
sum(e.weight for e in (relation == "knows") if e.weight > 1)
```

**How it works.** The plan has six rows: two engineers (Jun and Greta)
learn test automation, and four others learn one skill each.
`addTwoMode` adds one tie per row to the graph, matching each person and
skill by name or label (`"test automation"` finds the knowledge node
`test_automation`); `relation="knows"` makes the new ties count as
knowledge from then on.

Without Noor, 90% of tasks have the knowledge they need; with the plan,
all of them do, at a cost of 144 course hours. Resources stay at 80%:
training can't replace the test lab. That second half of the answer is the
useful one: the departure needs a purchase or a handover, not only a
course.

**See also.** [*SNA: Can the organization get its work done?*](GUESS-for-sna.html#can-the-organization-get-its-work-done-advanced).

## Test a reorganization on paper [Advanced]{.level}

**You want** to compare ways of drawing the units before redrawing them:
how much of today's work would each one keep inside a unit?

```python
makeFromGDF("org-lawfirm.gdf")
subgraph(relation == "cowork", "cowork")
addNodeField("into_boston", VARCHAR, None)
addNodeField("into_hartford", VARCHAR, None)
addNodeField("office_practice", VARCHAR, None)
for n in g.nodes:
    n.into_boston = "Boston" if n.office == "Providence" else n.office
    n.into_hartford = "Hartford" if n.office == "Providence" else n.office
    n.office_practice = n.office + " " + n.practice
louvainClusters()
[(plan.name, len(plan.distinct), eiIndex(plan)["overall"], round(compareClusters(louvain_class, plan), 2))
 for plan in [office, into_boston, into_hartford, practice, office_practice]] >> table(columns=["plan", "units", "E-I", "match with working groups"])
```

**How it works.** A reorganization changes the lines, not (at first) the
ties. Each plan is a node field giving everyone's unit under it, and each
is scored on today's coworking: the E-I index (how many ties would cross
unit lines) and `compareClusters`, the normalized mutual information
between the plan and the working groups Louvain finds in the ties (1 is a
perfect match).

Closing Providence into Boston keeps more work inside units (E-I −0.66)
than closing it into Hartford (−0.57), because Providence's four attorneys
work with Boston about four times as often (66 ties against 17). Splitting each
office by practice gives six units and many more crossings (E-I −0.16):
smaller units always cross more. But it matches the working groups best
(0.78, against 0.52 for offices alone): in this firm, the real teams are
"Boston litigation", "Boston corporate" and Hartford.

**Pitfalls.** People adapt after a reorganization, and the ties a plan
cuts are the ones it means to change. Use this to see what a plan would
cut, not to predict how the firm will work a year later.

# Case study

## Case study: why does testing keep slipping? [Intermediate]{.level}

In the simulated company, releases wait on testing, and production
complains that it hears about problems late. The steps below go from the
complaint to a diagnosis, using the recipes above.

```python
makeFromGDF("org-company-SIMULATED.gdf")
crew = [n for n in testing.getNeighbors() if n.nodeclass == "agent"]
crew >> table(dept)
[t for t in testing.getNeighbors() if t.nodeclass == "task"]
downstream = [n for n in production.getNeighbors() if n.nodeclass == "agent"]
talk = [(a, b) for e in (relation == "advice") for a, b in [(e.node1, e.node2)]
        if (a in crew and b in downstream) or (b in crew and a in downstream)]
talk >> table(columns=["from", "to"])
out = [e for e in (relation == "advice") if (e.node1.dept == "Engineering") != (e.node2.dept == "Engineering")]
len(out), len([e for e in out if Wren in (e.node1, e.node2)])
exclusivity(count=2)
```

Testing has eight people, all in Engineering, and sits between firmware
build and production run. Every advice tie between the testing crew and
the production crew (six) goes through one person, Wren, an Operations
staff member on production. More broadly, Engineering has only 15 advice
ties across its boundary, and Wren is on 10 of them; the rest are the
head of engineering talking to other heads, and one engineer asking an
Operations manager. Engineering is a silo, and its one informal bridge
is not on the chart. Finally, the work itself rests on one person: Noor is
the only one who knows test automation and holds the test lab.

The diagnosis has three parts, each with its own remedy: a second bridge
between Engineering and Operations (a named contact, or an engineer on
the production crew), a backup for Noor (the training recipe shows test
automation can be taught; the lab needs a second key holder), and
recognition for Wren, whose work holds the handoff together. The
`planted` field confirms two of the findings (Wren is the `hidden
broker`, Noor the `key person`), and the generating script built
Engineering as a silo.

# Capstone

## Capstone: a key-person risk explorer [Advanced]{.level}

**The problem.** A manager preparing for a restructuring, or just for
holidays, wants to know who the company can't spare. They want to pick
people and see at once which tasks lose something they need, what exactly
is missing, and how much of the advice between departments goes with
them. This recipe builds that explorer on the simulated company:

- people sized by how much only they hold (exclusivity);
- a drop-down to send a person away, adding to a list of absentees;
- a slider to label everyone above a risk threshold;
- tasks turn red when their crew lacks something they need, and a summary
  says what;
- a click on a person shows their tasks and what only they hold;
- right-click items to send a person away or bring them back;
- a Reset button and a status bar listing who is gone.

```python
makeFromGDF("org-company-SIMULATED.gdf")
crossing = [(e.node1.name, e.node2.name) for e in (relation == "advice") if e.node1.dept != e.node2.dept]
subgraph([e for e in g.edges if e.relation in ("assigned", "knows", "has", "needs", "precedes")], "work")
_ = exclusivity(count=1)
addNodeField("risk", DOUBLE, 0)
people = (nodeclass == "agent")
things = (nodeclass != "agent")
for n in people:
    n.risk = n.knowledge_exclusivity + n.resource_exclusivity
metaStyle()
forceAtlas2Layout()
mirrorLayout()
risk >> size(7, 18)
things.size = 14
things.labelvisible = true
g.edges.color = "140,140,140,40"
g.edges.width = 0.5
noverlapLayout(margin=12)
labelAdjustLayout(margin=6)
g.nodes.labelpos = "outside"
look = dict((n, n.color) for n in g.nodes)
g.nodes.strokewidth = 1
state = State(gone=[])

def missing(t):
    crew = [n for n in t.getNeighbors() if n.nodeclass == "agent" and n.name not in state.gone]
    have = set(x for n in crew for x in n.getNeighbors())
    return [x for x in t.getNeighbors() if x.nodeclass in ("knowledge", "resource") and x not in have]

def redraw():
    hit = []
    for n in g.nodes:
        n.color, n.strokecolor, n.strokewidth = look[n], "black", 1
    for t in (nodeclass == "task"):
        m = missing(t)
        if m:
            for x in [t] + m:
                x.strokecolor, x.strokewidth = "black", 5
            hit.append(f"{t.label} lacks {', '.join(x.label for x in m)}")
    for n in people:
        if n.name in state.gone:
            n.color, n.labelvisible = "200,200,200", true
    lost = len([p for p in crossing if p[0] in state.gone or p[1] in state.gone])
    findings.text = ("; ".join(hit) or "every task still has what it needs") + \
        f". Advice across departments lost: {lost} of {len(crossing)}."
    StatusBar.setStatus("away: " + (", ".join(state.gone) or "nobody"))

def leave(n):
    name = n if isinstance(n, str) else n.name
    if name not in state.gone:
        state.gone.append(name)
    redraw()

def back(n):
    if n.name in state.gone:
        state.gone.remove(n.name)
    redraw()

def reset():
    state.gone = []
    redraw()

def threshold(v):
    people.labelvisible = false
    (people & (risk >= float(v))).labelvisible = true
    redraw()

def profile(n):
    if n.nodeclass != "agent":
        return
    tasks = [x.label for x in n.getNeighbors() if x.nodeclass == "task"]
    only = [x.label for x in n.getNeighbors() if x.nodeclass in ("knowledge", "resource")
            and len([m for m in x.getNeighbors() if m.nodeclass == "agent"]) == 1]
    person.text = f"{n.label} ({n.dept}, {n.title}): on {', '.join(tasks)}; only holder of {', '.join(only) or 'nothing'}"

findings, person = Label(""), Label("click a person for their profile")
names = [n.name for n in sorted(people, key=lambda n: -n.risk)]
ui.dock(Panel("Key-person risk", Dropdown(names, label="send away", onChange=leave),
              Slider(0, 1, 0.5, step=0.05, label="label risk above", onChange=threshold),
              Button("Reset", onClick=reset), findings, person, position="bottom"))
graphevents.clickNode = profile
NodeEditorPopup.addItem("Send away").menuEvent = leave
NodeEditorPopup.addItem("Bring back").menuEvent = back
threshold(0.5)
leave(Noor)
leave(Wren)
center([Noor, Wren, testing, firmware, test_lab, test_automation, product_line])
```

![The key-person risk explorer with Noor and Wren away (gray): the tasks that now lack something, and what they lack, outlined in black](img/app-organizations.png)

**How it works.**

- **The risk.** `exclusivity()` gives each person their knowledge and
  resource exclusivity; their sum, `risk`, sizes the people. Noor (2.0)
  dwarfs everyone else.
- **Leaving without deleting.** Nobody is removed from the graph. `state`
  (a `State`) keeps the names of those away, and `missing(t)` recomputes a
  task's needs from the crew members still present. That keeps the
  explorer instant and lets people come back with one click.
- **The picture.** As in the meta-network recipe, the graph is the work
  only (`subgraph` of the assigned, knows, has, needs and precedes ties),
  in a force layout with the tasks, knowledge and resources labeled. The
  advice ties across departments are saved first, as pairs of names.
- **The findings.** `redraw` restores every node's look, then gives
  each task that lacks something, and each item it lacks, a thick black
  outline, grays out and labels the absent, and counts the
  advice ties across departments that involve them. With Noor and Wren away, as at the end
  of the code, firmware build and testing lack the test lab, testing lacks
  test automation, and 15 of the 33 advice ties between departments
  are gone.
- **The controls.** The drop-down lists people by risk, highest first; the
  slider labels everyone above a threshold; `graphevents.clickNode` shows
  a profile; `NodeEditorPopup.addItem` adds the right-click items. The
  same `leave` serves both the drop-down (which passes a name) and the
  menu (which passes the node). The last line zooms to the corner of the
  work that the two absences hit.

**Variations.**

- `exportApp()` saves the explorer as a page a colleague can open.
- Add a second drop-down of departments that sends a whole team away.
- Show `taskCompletion()` and `congruence()` in a `Markdown` widget after
  each change, for ORA's whole-organization numbers alongside the
  per-task view.
