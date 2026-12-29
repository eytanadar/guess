---
title: "GUESS for Epidemiology"
subtitle: "Contact networks, simulated outbreaks and the epidemic threshold, vaccination and class bubbles, transmission trees and superspreading, backward tracing, effective distance through air travel, symptom networks, with an outbreak control room"
---

# Why networks?

Classic epidemic models assume everyone mixes with everyone: each
infected person is equally likely to meet each susceptible one. Real
infections travel along contacts: a classroom, a household, a flight.
The network view asks questions those models can't:

- Who is most at risk, and who would spread an infection furthest?
- How contagious must a disease be to cause a large outbreak *in this
  population*?
- Whom should we vaccinate first, and does keeping classes apart work?
- In an outbreak that has happened, who infected whom, and how uneven
  was it?
- Which cities will an epidemic reach next?

This book assumes the Kitchen. Its datasets are **simulated**, so they
can be shared freely and the patterns in them are known:

- `school-contacts-SIMULATED.gdf`: a primary school of 246 pupils in ten
  classes (1A to 5B) and their ten teachers. Edge `weight` is minutes of
  close contact in a day, as studies with wearable sensors record. Its
  structure follows what those studies report: most contact within a
  class, less within a grade, little between grades.
- `outbreak-cases-SIMULATED.csv` and
  `outbreak-transmissions-SIMULATED.csv`: a line list of a 64-day
  respiratory outbreak in a town. Gatherings were banned on day 28.

The travel recipe uses the real world airline network from *GUESS for
Infrastructure*. The symptom recipes use real survey answers:

- `phq9-nhanes.csv`: the nine questions of the PHQ-9 depression screener
  (0 = not at all to 3 = nearly every day, over the last two weeks), as
  5,068 adults answered them in the US National Health and Nutrition
  Examination Survey, 2017–2018. Public domain, from the CDC.

In the simulations, one step is one day. With `gamma=0.2`, an infected
person stays infectious for five days on average.

# Contact networks

## Load a school's contact network [Basic]{.level}

**You want** to see who meets whom at school, and how much.

::: ingredients
**Ingredients:** `school-contacts-SIMULATED.gdf` · `colorize` · `resize`
:::

```python
makeFromGDF("school-contacts-SIMULATED.gdf")
room >> color
degree >> size(4, 20)
(role == "teacher").style = "square"
legendFor(room)
groupBy(room)[:3] >> table
```

![A school's contact network: one color per class, teachers as squares](img/epi-school.png)

**How it works.** Each node is a person, and each edge a pair who were in
close contact during the day. `room` is the class (`1A` to `5B`), `grade`
the year, and `role` pupil or teacher. The classes are plain to see: 1,633
of the 2,125 contacts, and 91% of the contact minutes, are within a class.
The rest, between classes, is what lets an infection leave one. A
person has 16.6 contacts on average, from 2 to 38.

**Pitfalls.** A contact network is a sample of a day. Sensors miss short
or distant contacts, and a different day gives a different network.
Studies that recorded several days find the strong, within-class ties
repeat and the weak ones change.

## Your contacts have more contacts than you [Basic]{.level}

```python
makeFromGDF("school-contacts-SIMULATED.gdf")
mine = g.nodes.degree.avg
theirs = sum(n.getNeighbors().degree.avg for n in g.nodes) / len(g.nodes)
{"mean contacts": round(mine, 1), "their contacts' mean": round(theirs, 1)} >> table
```

**How it works.** The average person here has 16.6 contacts, but the
average contact of a person has 19.9. That's the *friendship paradox*
(Feld 1991): well-connected people appear in many contact lists, so a
contact chosen at random is likely to be one of them. It holds for 68% of
the people in this school.

It matters for epidemics, because an infection reaches people through
their contacts too. The people an outbreak reaches early are
better connected than average, and the paradox gives two practical
tricks used below: vaccinating a random person's *contact* (acquaintance
immunisation) and tracing a case's *infector* (backward tracing).

# Simulating outbreaks

## Simulate an outbreak [Basic]{.level}

**You want** to watch an infection spread through the school from one
pupil.

::: ingredients
**Ingredients:** a contact network · `spread` · `showTime`
:::

```python
makeFromGDF("school-contacts-SIMULATED.gdf")
counts = spread([p001], "SIR", beta=0.03, gamma=0.2, seed=1)
infected_at >> color(yellow, red)
(infected_at < 0).color = lightgray
center()
for n in infected_by != "":    # each infection, from the person who passed it on
    sendMessage(g.getNodeByName(n.infected_by), n, at=0.15 * (n.infected_at - 1), duration=0.15)
```

![One simulated outbreak, colored by the day each person was infected (yellow early, red late, gray never)](img/epi-outbreak.png)

**How it works.** `spread` runs an SIR model: each day, each infected
person infects each susceptible contact with probability `beta`, and
recovers with probability `gamma`. It stores the day each person was
infected (`infected_at`, −1 for never), who infected them (`infected_by`)
and the final `state`, and plots
the susceptible, infected and recovered counts in the chart panel. This
run started in class 1A and reached 207 of the 256 people, in every
class, over 49 days. 46 people were infectious at the peak, on day 20.
With `seed=0` it fizzles out at once: chance matters most at the start.

The loop at the end sends a message for each infection, from the infector
to the person infected, arriving on the day it happened (0.15 seconds a
day). In GUESS the dots then spread out from class 1A through the whole school
in about six seconds; the message bar under the graph pauses, replays or
scrubs the outbreak.

**Variations.** `showTime(10, infected_at)` shows only the people
infected by day 10; drag a slider over it to replay the outbreak.
`spread(..., weight=weight, beta=0.002)` makes the risk depend on contact
minutes: an edge of 20 minutes then transmits with probability
1 − 0.998²⁰, about 4% a day.

**See also.** [*SNA: How far does it spread, and from where?*](GUESS-for-sna.html#how-far-does-it-spread-and-from-where-intermediate) and [*Kitchen: Animate a process step by step*](GUESS-for-core.html#animate-a-process-step-by-step-advanced).

## An epidemic curve you can click [Basic]{.level}

**You want** the classic epidemic curve, new cases per day, split by who
they were, and to find the people behind each bar.

::: ingredients
**Ingredients:** a contact network · `spread` · `nodeData` · Altair (`alt`)
:::

```python
makeFromGDF("school-contacts-SIMULATED.gdf")
spread([p001], "SIR", beta=0.03, gamma=0.2, seed=1);
alt.Chart(nodeData("infected_at", "role")).transform_filter("datum.infected_at >= 0").mark_bar().encode(
    x=alt.X("infected_at:O", title="day infected", axis=alt.Axis(labelOverlap=True, labelAngle=0)),
    y="count()", color="role")
```

![New infections per day, pupils and teachers](img/app-epi-curve.png)

**How it works.** `nodeData` gives one row per person with the day they were
infected and their role; the filter drops those never infected (−1), and
`count()` stacks the rest by day. The busiest day is day 15, with 20 new
cases, 19 of them pupils. 6 of the 10 teachers are infected, and the last new case is
on day 39. Each bar segment stands for a query, such as
`(infected_at == 15) & (role == 'pupil')`. Pointing at it lights those
people up in the school network, and clicking selects them, ready for
`center(sel)` or a closer look at whom they were in contact with.

**Variations.** Click *● Live* on the chart, then run `spread` again from
another pupil or with another `seed`: the curve redraws for each run.

## One run is an anecdote [Intermediate]{.level}

**You want** the distribution of outcomes, not one story, and to know who
is most at risk.

::: ingredients
**Ingredients:** a contact network · `outbreaks`
:::

```python
makeFromGDF("school-contacts-SIMULATED.gdf")
sizes = outbreaks(300, beta=0.03, gamma=0.2)
sizes.mean, sizes.large, sizes.meanLarge
risk >> color(white, red)
```

**How it works.** `outbreaks(runs)` repeats the simulation from a random
pupil or teacher each time and charts the final sizes. The chart has two
humps. 44% of the outbreaks fizzle out after a few cases. The other 56%
take off and reach 204 people on average, four in five of the school.
The mean, 116, describes almost no actual outbreak, which is why the
result also reports `.large`, the share that take off (reaching more than
10% of the nodes), and `.meanLarge`.

`outbreaks` also stores each person's `risk`: the share of runs that
reached them. Risk follows contacts closely here (correlation 0.86 with
`degree`): the best-connected pupils were infected in 56% of the runs,
the least connected in 12% to 19%.

**Pitfalls.** The model knows nothing about immunity, age or symptoms,
and real outbreaks are seeded by someone who caught it elsewhere, not by
a random pupil. Use simulations to compare options on the same network,
not to forecast case counts.

**See also.** [Where an outbreak starts matters](#where-an-outbreak-starts-matters-intermediate).

## The epidemic threshold [Intermediate]{.level}

**You want** to know how contagious an infection must be to cause a
large outbreak in this school.

```python
makeFromGDF("school-contacts-SIMULATED.gdf")
k = degree.avg
k2 = sum(d ** 2 for d in degree) / len(g.nodes)
rows = []
for b in [0.01, 0.02, 0.03, 0.05]:
    T = b / (b + 0.2 - b * 0.2)
    sz = outbreaks(200, beta=b, gamma=0.2, show=False)
    rows.append((b, round(T * (k2 - k) / k, 2), sz.large))
rows >> table(columns=["beta", "R0", "take off"])
```

**How it works.** The *basic reproduction number* R₀ is the number of
people a typical case infects in a fully susceptible population. Above 1,
an outbreak can take off. On a network it depends on two things:

- the *transmissibility* T, the chance an infected person passes it to a
  given contact before recovering: T = β / (β + γ − βγ) in this model;
- the spread of contacts: R₀ = T (⟨k²⟩ − ⟨k⟩) / ⟨k⟩, where ⟨k⟩ is the
  mean number of contacts and ⟨k²⟩ the mean of its square.

| beta | R₀ | share of outbreaks that take off |
|---|---|---|
| 0.01 | 0.90 | 4% |
| 0.02 | 1.73 | 45% |
| 0.03 | 2.50 | 54% |
| 0.05 | 3.89 | 77% |

Below the threshold, large outbreaks are rare. Above it, they become
likely, but never certain: an outbreak can still die out by chance in its
first few cases.

Why ⟨k²⟩? Someone infected was reached through a contact, so is likely
well connected (the friendship paradox again), and passes it on to more
people than the average person would. The more uneven the contacts, the
bigger ⟨k²⟩ and the lower the threshold. In networks with very uneven
contacts, like sexual contact networks, the threshold can be close to
zero (Pastor-Satorras and Vespignani 2001).

**An outbreak is a percolation cluster.** If everyone stays infectious for
exactly the same time, say 5 days, each contact passes the infection on
with the same chance T = 1 − (1 − β)⁵, independently of every other
contact. Toss that coin once for every edge in advance and keep the edges
that come up heads: the people an outbreak reaches are exactly the cluster
of kept edges around the first case. So outbreak sizes can be read off
*bond percolation*, which `percolation(bond=True)` computes in one pass:

```python
makeFromGDF("school-contacts-SIMULATED.gdf")
percolation(bond=True, trials=20);       # largest cluster against the share of edges kept
rows = []
for b in [0.01, 0.02, 0.03, 0.05]:
    T = 1 - (1 - b) ** 5
    sz = outbreaks(200, beta=b, duration=5, show=False)
    rows.append((b, round(T, 3), sz.large, round(sz.meanLarge / len(g.nodes), 2)))
rows >> table(columns=["beta", "T", "take off", "their mean size"])
spread(g.nodes[:1], beta=0.03, duration=5, steps=200, show=False)
(infected_at >= 0).color = "220,60,50"   # one outbreak: the cluster of transmitting contacts around the first case
```

![One outbreak with a fixed infectious period (red): exactly one cluster of contacts that transmit](img/epi-percolation.png)

`duration=5` makes every infection last exactly 5 steps, instead of ending
with chance γ each step. The threshold is then T_c = ⟨k⟩/(⟨k²⟩ − ⟨k⟩),
0.054 here; the outbreaks take off where the curve rises:

| beta | T | share of outbreaks that take off | their mean size |
|---|---|---|---|
| 0.01 | 0.049 | 3% | 12% of the school |
| 0.02 | 0.096 | 57% | 58% |
| 0.03 | 0.141 | 83% | 84% |
| 0.05 | 0.226 | 93% | 95% |

The large outbreaks are as big as the giant cluster at the same T (63% at
T = 0.1, 85% at 0.15). The two questions, "how likely?" and "how big?",
have one answer here because contacts are symmetric; with a random
infectious period they come apart a little.

**Variations.** An infection needs one contact. Some things that spread
need several: a habit, a rumour, or deciding to skip a vaccine, which
people often adopt only once a few of their contacts have. This is
*complex contagion*, and its threshold behaves differently:

```python
makeFromGDF("school-contacts-SIMULATED.gdf")
curve = bootstrapPercolation(6)
[(f, round(share, 2)) for f, share in curve[2:6]] >> table(columns=["started active", "ended active"])
```

`bootstrapPercolation(k)` starts a random share f of the school
"active", then activates anyone with at least k active contacts, until
nothing changes. It charts the final active share against f, averaged
over 10 trials. With k = 6, starting 7.5% active ends with 9% active;
starting 10% active ends with 62%, and 12.5% with 97%. Below the
threshold almost nothing spreads; just above it, nearly everyone is
reached. In the SIR model the outbreak size grows smoothly as β
increases, but here it jumps, a *discontinuous* transition. The threshold rises
with k: at k = 2 starting 2.5% active reaches everyone, while k = 8
needs 17.5% to reach 80%.

**See also.** [Fit the textbook model to a curve](#fit-the-textbook-model-to-a-curve-intermediate)
for the R₀ a well-mixed model reads off the same outbreak.

## Fit the textbook model to a curve [Intermediate]{.level}

**You have** an epidemic curve. **You want** the classic SIR model's
parameters for it, and to know what a model that ignores the contact
network gets wrong.

::: ingredients
**Ingredients:** `school-contacts-SIMULATED.gdf` · `spread` · `fitEpidemic`
:::

```python
makeFromGDF("school-contacts-SIMULATED.gdf")
counts = spread([p001], "SIR", beta=0.03, gamma=0.2, seed=1, show=false)
fit = fitEpidemic()
{"R0": fit.R0, "days infectious": 1 / fit.gamma} >> table
```

**How it works.** `fitEpidemic()` with no argument takes `infected_at` from
the last `spread`, counts new cases a day, and fits the textbook SIR model
by least squares. That model assumes a *well-mixed* population: everyone
equally likely to meet everyone, the opposite of a school. It prints the
fitted rates and R₀ = β/γ, and plots the curve against the fit. This is the
outbreak of *Simulate an outbreak*, 207 of 256 people. The fit gives R₀ =
2.06 and an infectious period of 4.0 days (the simulation's is 5 on
average), and a well-mixed outbreak with that R₀ reaches 208 people:

```python
import math
def final_size(R0):                # share a well-mixed outbreak reaches: z = 1 - exp(-R0 z)
    z = 0.5
    for i in range(100): z = 1 - math.exp(-R0 * z)
    return z
round(256 * final_size(fit.R0))
```

So the textbook model describes the curve well. But its R₀ is not the
network's: the formula of *The epidemic threshold* gives 2.50 for the same
β. In a class, a case's contacts are also each other's contacts, so many of
them are already infected when the case gets to them, and the curve rises
more slowly than the number of contacts suggests. A fitted R₀ is the R₀ of
an imaginary well-mixed town that would give this curve, not a property of
the disease.

Fitting a curve that is still rising is the real use, and the hard one:

```python
inc = [len(infected_at == d) for d in range(50)]
rows = []
for days in [10, 15, 20]:
    early = fitEpidemic(inc[:days], population=256, show=false)
    rows.append((days, round(early.R0, 2), round(256 * final_size(early.R0))))
rows >> table(columns=["days of data", "fitted R0", "predicted size"])
```

| days of data | fitted R₀ | predicted size |
|---|---|---|
| 10 | 1.07 | 33 |
| 15 | 1.59 | 163 |
| 20 | 1.84 | 191 |

New cases peak on day 15. Before that, the fit can't tell a slow start
from a small outbreak and predicts 33 cases of the final 207.

**Variations.** `model="SEIR"` adds a latent stage (`.sigma`);
`kind="prevalence"` fits the number currently infected instead of new
cases. A list of counts, a `{day: count}` dictionary or a node field of
onset days all work as the cases.

**Pitfalls.** *Give the population for a line list.* With a node field the
population defaults to the number of nodes. In a line list every node is a
case, and the fit is nonsense: `fitEpidemic(onset)` on the outbreak data
gives R₀ = 18.9. Even with a population, early data hardly pin it down:

```python
makeFromCSV("outbreak-transmissions-SIMULATED.csv", "outbreak-cases-SIMULATED.csv", directed=true)
before = [len(onset == d) for d in range(28)]       # cases a day, before the ban on gatherings
rows = []
for N in [1000, 10000, 100000]:
    f = fitEpidemic(before, population=N, show=false)
    rows.append((N, round(f.R0, 2), round(1 / f.gamma, 1)))
rows >> table(columns=["population", "R0", "infectious days"])
```

A town of 1,000 gives R₀ = 2.35 and an infectious period of 11 days;
10,000 gives 1.55 and 5.3 days; 100,000 gives 1.49 and 4.9 days. The
simulation behind the data used R = 1.6 and a serial interval of 5 days:
the large towns come close, because then the outbreak barely dents the
susceptibles. And the model's β is fixed, so it can't follow a change such
as the ban on day 28: fit the periods separately.

**See also.** [Superspreading: R and k](#superspreading-r-and-k-intermediate)
measures R from who infected whom instead of from the curve.

## The textbook curve, with chance put back [Intermediate]{.level}

**You want** to know what the smooth curve of the textbook model leaves
out when an outbreak starts from one case, before any network enters
the picture.

::: ingredients
**Ingredients:** `meanFieldEpidemic` (`stochastic=true`) · `plotLine`
:::

```python
import statistics
mf = meanFieldEpidemic("SIR", beta=0.3, gamma=0.1, steps=150, population=1000, infected=1, show=false)
runs = [meanFieldEpidemic("SIR", beta=0.3, gamma=0.1, steps=150, population=1000, infected=1, stochastic=true, seed=s, show=false) for s in range(200)]
sizes = [1000 - r["S"][-1] for r in runs]
took = [r for r, n in zip(runs, sizes) if n > 100]
peaks = sorted(r["I"].index(max(r["I"])) for r in took)
{"runs that died out": 1 - len(took) / 200, "mean size of the rest": statistics.mean(n for n in sizes if n > 100),
 "mean-field size": 1000 - mf["S"][-1], "peak day, mean field": mf["I"].index(max(mf["I"])),
 "peak day of the runs (earliest, median, latest)": (peaks[0], peaks[len(peaks) // 2], peaks[-1])} >> table
```

```python
curves = {"mean field": list(enumerate(mf["I"]))}
for s in range(6):
    curves[f"run {s}"] = list(enumerate(runs[s]["I"]))
plotLine(curves, title="Infected: the mean field and six chance runs", xlabel="day", ylabel="infected", dashed=["mean field"]);
```

**How it works.** `meanFieldEpidemic` runs the textbook model of a
well-mixed town of 1,000: each day β·S·I/N people are infected and γ of
the infected recover, here with R₀ = β/γ = 3. Run that way it is
deterministic, and a fraction of a person can be infected. From one
case it peaks on day 41 and reaches 947 people. `stochastic=true` draws
whole people instead: the day's new infections are a binomial number
out of the susceptibles, the recoveries another out of the infected.
Of 200 such runs, 30% die out, none of them after infecting more than
four people. That is the branching-process answer, 1/R₀ = 1/3: the
first case recovers before passing it on often enough to matter. The
runs that take off reach 946 people on average, as the textbook says,
but their peaks fall anywhere from day 28 to day 73. The chart shows
why: each run spends a different, random time crawling along at a few
cases before it grows, and after that it follows the textbook shape,
shifted in time.

**Variations.** Start from ten cases and no run dies out, and the peaks
bunch up (days 21 to 39, against day 28 for the mean field): chance
matters most while the numbers are small. With `model="SEIR"`,
`exposed=` starts people in the latent stage instead of infectious,
as imported cases still incubating would be. Ten exposed people
(`infected=0, exposed=10, sigma=0.2`) peak five days later than ten
infectious ones, day 57 against 52.

**Pitfalls.** Nobody has contacts in this model. A stochastic run
stands in for `spread` on a complete graph of the same size (with β
divided by N, the chance per pair), at a fraction of the cost, but not
for any real contact network: for that,
run `spread` or `outbreaks` on the network itself (see
[One run is an anecdote](#one-run-is-an-anecdote-intermediate)).

## Diseases without lasting immunity [Intermediate]{.level}

**You want** to model an infection people can catch again, or one with a
quiet stage before they become infectious.

```python
makeFromGDF("school-contacts-SIMULATED.gdf")
c = spread(g.nodes[:3], model="SIS", beta=0.03, gamma=0.2, steps=300)
plotScatter(degree, infected_steps, title="Time spent infected, by contacts")
infected_steps >> color("210,225,250", "200,30,30")   # red: infected most of the time
degree >> size(6, 26)
```

![SIS in the school: pupils with more contacts are infected more of the time](img/epi-sis.png)

**How it works.** `spread` has three more models:

| model | course of an infection | what happens |
|---|---|---|
| `"SIS"` | S → I → S | no immunity: the infection settles at an *endemic* level |
| `"SIRS"` | S → I → R → S | immunity wanes (chance `waning` each step): it comes back in waves |
| `"SEIR"` | S → E → I → R | a latent stage, left with chance `sigma` each step, delays the peak |

In this school, SIS with γ = 0.2 dies out at β = 0.02 but settles with
about half the school infected at any time at β = 0.03 (53%), and two
thirds at β = 0.05. `infected_steps` records how many steps each person
spent infected: over 300 steps the 59 best-connected people (22 or more
contacts) were infected for 182 on average, the 80 least connected (12 or
fewer) for 111. In SEIR, `spread` returns the number exposed at each step
as `c.exposed`, and the chart gets an *exposed* line.

**Pitfalls.** An SIS run never finishes by itself while the infection is
endemic: `steps` sets how long it goes on. A small population can lose an
endemic infection by chance in a trough, as SIRS waves often do in a
school this size.

## Where an outbreak starts matters [Intermediate]{.level}

```python
makeFromGDF("school-contacts-SIMULATED.gdf")
[(n, n.degree, outbreaks(100, seeds=[n], beta=0.03, gamma=0.2, show=False).large)
 for n in highest(degree, 2) + lowest(degree, 2)] >> table(columns=["first case", "contacts", "take off"])
```

**How it works.** `seeds=[n]` starts every run from the same person, and
`highest(degree, 2)` and `lowest(degree, 2)` pick the two best and least
connected.
Started from one of the best-connected pupils (38 or 37 contacts), 75%
to 81% of outbreaks take off. Started from the least connected (2 or 3
contacts), 14% to 20% do. A well-connected first case gets many chances
before recovering.

**Variations.** Seeding from each person in turn and storing the share
(`n.reach = ...`) maps who would spread an infection furthest. Kitsak et
al. (2010) found that `coreness` (the k-core a node is in) predicts it
better than degree in many networks. Try both.

## Partnerships that come and go [Advanced]{.level}

**You have** a few numbers from a survey, not a network: how many
partners people have at one time, how many of the partnerships are
within an age group, how long partnerships last. **You want** a network
that matches them, whose ties form and end over time, and an epidemic
on it.

::: ingredients
**Ingredients:** `ergm(target=)` · `dissolutionCoef` · `simulateERGM` · `simulateTERGM(ranges=true)` · `spellDurations` · `spread(ranges=true)`
:::

```python
newGraph("partners")
addNodeField("age", "VARCHAR", "young")
for i in range(100):
    p = addNode(f"p{i}")
    if i >= 50: p.age = "old"
cross = ergm(edges + nodematch(age), target=[40, 32])
cross
```

```python
simulateERGM(cross, seed=1)
still = []
for s in range(50):
    spread(g.nodes[:5], "SI", beta=0.3, steps=30, seed=s, show=false)
    still.append(len(infected_at >= 0))
```

```python
d = dissolutionCoef(10)
c = cross.coef
churn = simulateTERGM(Form(edges + nodematch(age)) + Persist(edges), coef=[c["edges"] - d["crude"], c["nodematch.age"], d["crude"]], steps=30, monitor=edges, save=false, seed=1, ranges=true);
spellDurations();
moving, ever = [], []
for s in range(50):
    spread(g.nodes[:5], "SI", beta=0.3, steps=30, seed=s, show=false, ranges=true)
    moving.append(len(infected_at >= 0))
    spread(g.nodes[:5], "SI", beta=0.3, steps=30, seed=s, show=false)
    ever.append(len(infected_at >= 0))
{"partners fixed": sum(still) / 50, "partners change": sum(moving) / 50, "every partnership at once": sum(ever) / 50} >> table
```

**How it works.** This is the way EpiModel builds its networks. Suppose
a survey of 100 people, half of them young, says that at any moment
there are about 40 partnerships (a mean of 0.8 partners each) and that 32
of them are within an age group. `ergm(..., target=[40, 32])` finds the
model whose networks have those numbers on average, without any
observed network: the graph has no edges at all. Both terms are
dyad-independent, so the fit is exact (a logistic regression on the
targets) and instant. A partnership within an age group has e^1.42^ ≈ 4
times the odds of one across. `simulateERGM` then draws one network from
it: 43 partnerships, 35 within age groups.

Partnerships last, though, and end. A partnership that survives each
step with chance 1 − 1/10 lasts 10 steps on average, and
`dissolutionCoef(10)` turns that into the `Persist(edges)` coefficient,
log(10 − 1) = 2.20. Subtracting it from the cross-sectional edges
coefficient gives the formation model (EpiModel's edges-dissolution
approximation): ties form slowly but last, so that about 40 are there
at any time. `simulateTERGM(..., ranges=true)` runs it for 30 steps
and writes each partnership's spell on its edge. The count stays close
to 40, but 174 different partnerships come and go. `spellDurations`
gives a mean of 7.1 steps, not 10, because 78 of the spells are cut
off by the start or end of the window.

`spread(..., ranges=true)` passes infection only along partnerships
that exist at the time. Over 30 steps, five infected people reach 8.6
of the 100 on average when partners never change, 59.9 when they do,
and 94.1 if every partnership of the 30 steps existed at once. Turnover
is what carries an infection out of a pair: with fixed partners it
mostly infects a partner or two and stops. But only partnerships that overlap, or
follow one another in the right order, pass it on, so the network of
everyone who was ever together says far too much.

**Variations.** `dissolutionCoef(10, deathRate=0.01)` adjusts the
coefficient for people who leave the population: a tie must then
survive each partner's departure as well, and the coefficient rises
from 2.20 to 2.42. An act rate a per step with a chance p per
act is `beta = 1 - (1 - p)**a`.

**Pitfalls.** The approximation is good when partnerships last long
compared with a step, as here; for short ones, fit `tergm` properly.
The simulation is slow in Python: 30 steps take several seconds, and
long runs on thousands of people take minutes.

# Interventions

## Who can infect whom, given when they met? [Intermediate]{.level}

**You have** contacts with the times they happened. **You want** to
know who could have infected whom: a contact only passes infection on
if it comes after the person was infected.

::: ingredients
**Ingredients:** `loadStatnetData` · `temporalCentrality` · `temporalReach` · `plotTransmission`
:::

Moody (2002) used a small simulated contact network to show how timing
limits spread. statnet's tsna package has it:

```python
loadStatnetData("moodyContactSim");
temporalCentrality();
resize(temporal_reach, 8, 30);
[(n, n.temporal_reach, n.degree) for n in highest(temporal_reach, 6)] >> table
```

All 16 people are connected: ignoring time, anyone could infect all 15
others. Respecting time, the average person reaches 6.6. Nodes 4 and 10
reach all 15, node 13 reaches 14, but node 1, with four contacts,
reaches only 9, and node 13 has the most contacts (6). The node sizes show it: timing,
not the number of contacts, decides reach.

```python
temporalReach(g.nodes["1"]);
arrival >> color;
plotTransmission()
```

The colours show when infection could arrive at each person, and the
chart draws the paths it could take over time; the last of the 9 is
reached at time 749.

**How it works.** A path counts only if its contacts happen in time
order. `temporalReach` finds the earliest arrival at each node from one
start; `temporalCentrality` does it from every node.

**Variations.** `temporalReach(node, backward=true)` asks who could have
infected a node. With duration of infectiousness, add `stepTime=`.

**Pitfalls.** The network is simulated. The download needs the internet
once.

## Which households mix the way the model says? [Advanced]{.level}

**You have** many small networks of the same kind: here, who touched or
talked to whom at home, in a few hundred households. **You want** one
model for all of them, and to find the households it gets wrong.

::: ingredients
**Ingredients:** `loadStatnetData` · `ergm(networks=)` · `ergmGOF` · `center`
:::

Goeyvaerts and colleagues (2018) asked every member of 318 Flemish
households, parents and children, to keep a diary of their contacts at
home for one day. statnet's ergm.multi package has the data, and its
workshop models them. As the workshop does, keep the households the
study analysed and the diaries kept on a weekday:

```python
loadStatnetData("Goeyvaerts");
remove(included == False);
remove(weekday == False);
binPackLayout();
colorize(role);
groupStats(role)
```

That leaves 225 households: 895 people (464 children, 221 mothers and
210 fathers) and 1300 contacts. `binPackLayout` puts every household on
screen at once, side by side, coloured by role. Most are complete: in
174 of the 225, everyone had contact with everyone. Now one model for
all of them (after `~`, `n` is each household's size):

```python
hh = ergm(N(edges, ~I(n<=3)+I(n>=5)) + kstar(2) + N(triangles, ~I(n>=6)), networks=network, samples=4096, seed=1)
hh
```

Read the coefficients against a household of four:

- `N(1)~edges`, 0.93, is the baseline log-odds of a contact between two
  members.
- Households of three or fewer add 1.42: in a small household nearly
  every pair is in contact. Households of five or more subtract 0.77:
  bigger households are sparser.
- `kstar2`, −0.56, makes each further contact a person has a little less
  likely, unless it closes a triangle. Contact doesn't fan out from one
  member to the rest.
- `N(1)~triangle`, 2.38, is the strongest effect: two members who both
  had contact with a third are far likelier to have had contact with
  each other. Households mix as a whole, at meals and in shared rooms.
  In households of six or more that pull is weaker (−0.33): large
  households split into smaller groups.

statnet's estimates (0.90, 1.45, −0.79, −0.54, 2.36, −0.34) are each
within one standard error of these. Does the model fit every household?

```python
ergmGOF(hh, GOF="edges + triangles")
```

Each row is one household's count of contacts or triangles, against 50
households simulated from the model. 17 of the 225 lie outside the
simulated range, and all but one have *fewer* contacts than the model
gives them. Household 221 is a father with three children aged 20, 18 and 10.
The model expects nearly all six pairs to meet; the diaries record one
contact, between the father and the youngest. To see such a household,
centre the view on it and list its members:

```python
center(network == "221")
[(n, n.role, n.age, n.degree) for n in network == "221"] >> table
```

**How it works.** `networks=network` treats each household as its own
network, with no ties between them, and sums each statistic over the
households. `N(term, ~lm)` multiplies a term by household-level
covariates, so its coefficient is a linear model of each household's
attributes; `n` is the household's size, and `I(n<=3)` is 1 for small
households and 0 for the rest. `kstar` and triangles depend on other
ties, so the fit is by MCMC. `ergmGOF` with `GOF=` checks the named
statistics in every household separately (ergm.multi's `gofN`,
Krivitsky, Coletti and Hens 2023), and its `pearson` column says how
far each one is from the simulated mean.

**Variations.** `nodefactor(role)` lets mothers, fathers and children
differ in how many contacts they have. `N(edges, ~log(n))` makes density
fall smoothly with size instead of in steps; see [*Organizations:
Several relations at once, or several organizations in one
model*](GUESS-for-organizations.html#several-relations-at-once-or-several-organizations-in-one-model-advanced).
`remove(weekday == True)` in place of `remove(weekday == False)` keeps
the weekend diaries instead.

**Pitfalls.** The download needs the internet once. The fit takes
several seconds. At the default `samples=500` it is faster, but the
estimates then shift noticeably from one seed to the next; 4096
simulated networks per step steadies them. A household outside the
range is not necessarily wrong: with over 400 rows, a few misses are
expected by chance. Here, though, the misses nearly all point the same
way, so something the model leaves out keeps some households apart.

## Whom to vaccinate first? [Intermediate]{.level}

**You have** enough vaccine for 20% of the school. **You want** to know
whom to give it to.

::: ingredients
**Ingredients:** a contact network · `outbreaks(immune=...)`
:::

```python
makeFromGDF("school-contacts-SIMULATED.gdf")
import random
rng = random.Random(1)
dose = round(0.2 * len(g.nodes))
chosen = {"random": rng.sample(list(g.nodes), dose), "most contacts": highest(degree, dose)}
acq = set()
while len(acq) < dose:
    acq.add(rng.choice(list(rng.choice(list(g.nodes)).getNeighbors())))
chosen["acquaintance"] = list(acq)
rows = []
for how, who in chosen.items():
    sz = outbreaks(300, beta=0.03, gamma=0.2, immune=who, show=False)
    rows.append((how, round(sz.mean), sz.large))
rows >> table(columns=["who gets the doses", "mean outbreak", "take off"])
```

**How it works.** `immune=` marks people who can't be infected. With no
vaccine, outbreaks reach 116 people on average:

| who gets the 51 doses | mean outbreak | share that take off |
|---|---|---|
| nobody | 116 | 56% |
| 51 people at random | 62 | 48% |
| a random contact of 51 random people | 42 | 42% |
| the 51 with the most contacts | 14 | 17% |

Targeting the best-connected people is by far the best, but it needs the
whole contact network, which is rarely known. *Acquaintance immunisation*
(Cohen, Havlin and ben-Avraham 2003) needs none: pick people at random
and vaccinate one of their contacts. The friendship paradox does the
targeting. Those chosen here have 20.4 contacts on average, against 16.3
for random choice.

**Pitfalls.** "Most contacts" is measured on one day's network. Targets
chosen on one day protect less on another, when the weak ties have
changed. And vaccines aren't perfect: remove a random share of `immune`
to model that.

**Variations.** For *surveillance* the question turns around: which few people
should be tested regularly, so an outbreak anywhere shows up early? They
should be in contact with as many others as possible, together:

```python
makeFromGDF("school-contacts-SIMULATED.gdf")
sentinels = keyPlayers(10)
```

`keyPlayers(10)` picks ten pupils one at a time, each time the one who adds
the most new contacts (Borgatti's key player problem). Together they're in
direct contact with 239 of 256 pupils (93%), and they come from all five
grades: not simply the ten most connected, who share many contacts.
`goal="fragment"` picks the people whose removal breaks a network apart,
which suits sparser networks than a school's.

*Collective influence* (Morone and Makse 2015) is another way to choose
whom to vaccinate. It ranks people by their own contacts *and* by the
contacts of the people two steps away, so it can pick someone who isn't a
hub but sits next to several:

```python
makeFromGDF("school-contacts-SIMULATED.gdf")
dose = round(0.2 * len(g.nodes))
collectiveInfluence()
outbreaks(300, beta=0.03, gamma=0.2, immune=highest(ci, dose), show=False)
{"removed, by ci": dismantle("ci", show=False)["removed"], "removed, by degree": dismantle("degree", show=False)["removed"]} >> table
```

In this school it makes no difference. Of the 51 people it picks, 41 are
among the 51 with the most contacts, and outbreaks average 15 people
against 14. It is designed to break a network into pieces, and
`dismantle` shows that it does that better: to leave no piece larger than
10% of the school it removes 139 people, against 181 for most contacts
first. But either way that is more than half the school. A school is
too densely connected to be broken apart. Collective influence is worth
trying instead of degree in sparse networks, such as sexual contacts or
the links between farms, where a few people or places hold the network
together.

**See also.** [Your contacts have more contacts than you](#your-contacts-have-more-contacts-than-you-basic) and [*Infrastructure: Find the weak points*](GUESS-for-infrastructure.html#find-the-weak-points-basic).


## Do class bubbles work? [Intermediate]{.level}

**You want** to know what keeping classes apart (no mixing at breaks and
lunch) would do.

```python
makeFromGDF("school-contacts-SIMULATED.gdf")
cross = interEdges(room)
len(cross), len(g.edges)
with scratch():
    remove(cross)
    outbreaks(300, beta=0.03, gamma=0.2)
import random
with scratch():
    remove(random.Random(2).sample(list(g.edges), len(cross)))
    outbreaks(300, beta=0.03, gamma=0.2)
```

**How it works.** The 492 contacts between classes are 23% of all
contacts. Removing them leaves ten separate classes, and the mean outbreak
falls from 116 to 10: an outbreak stays in the class it starts in.
Removing the same number of contacts at random barely helps (72). What
matters is not how many contacts are cut but *which*: the between-class
contacts are the bridges. `interEdges(room)` gives the edges whose ends
differ in `room`, and each `with scratch():` block puts the school back as
it was when it ends.

**Variations.** Cut only the contacts between grades (`e.node1.grade !=
e.node2.grade`) and see how much of the benefit remains, or keep
teachers' contacts across classes.

## Who carries it between grades? [Intermediate]{.level}

**You want** to know which pupils link the grades: the ones through whom
an outbreak in one grade reaches the next.

```python
makeFromGDF("school-contacts-SIMULATED.gdf")
snapGroups(grade, k=8)
collapseBy(snap_class)
circleLayout()
center()
```

![Each grade split by whether its pupils meet the next grade](img/epi-grade-groups.png)

**How it works.** `snapGroups(grade, k=8)` (k-SNAP, Tian et al. 2008)
starts from the five grades and splits a group whenever its members
disagree about some other group: some have a contact there and some
don't. It splits the group where the disagreement is largest, until there
are 8 groups. The three splits are grades 2, 3 and 4, each into the pupils
with a contact in the next grade (27, 25 and 25 of them; for grade 2, the
grade below) and those without (26, 28 and 25). About half of each grade
is a way in; the other half meets only its own grade. The table shows, for
each group, the share of its members with a contact in every other group,
and `collapseBy(snap_class)` draws the eight groups as one node each.

**Variations.** Start from classes instead (`snapGroups(room, k=15)`), or
from two fields at once (`snapGroups([grade, role], k=12)`) to keep
teachers apart from pupils.

**Pitfalls.** k-SNAP only splits, so `k` must be at least the number of
values of the field. The splits are greedy, and a pupil with a single
contact across counts as fully as one with ten.

**See also.** [Do class bubbles work?](#do-class-bubbles-work-intermediate).

# Case data

## A transmission tree from a line list [Basic]{.level}

**You have** a *line list*, one row per case, and the results of contact
tracing: who infected whom, and where. **You want** the outbreak as a
network.

::: ingredients
**Ingredients:** `outbreak-cases-SIMULATED.csv` (Id, onset, age,
ward) · `outbreak-transmissions-SIMULATED.csv` (Source, Target, setting) ·
`makeFromCSV`
:::

```python
makeFromCSV("outbreak-transmissions-SIMULATED.csv", "outbreak-cases-SIMULATED.csv", directed=true)
treeLayout(horizontal=true, spacing=6)
g.nodes.x = 20 * g.nodes.onset
setting >> color
onset >> color(yellow, red)
outdegree >> size(4, 24)
legendFor(setting)
center()
for e in g.edges: sendMessage(e, at=0.1 * e.node1.onset, duration=0.1 * (e.node2.onset - e.node1.onset))
```

![The transmission tree: edges colored by setting, cases by onset day, sized by how many they infected](img/epi-tree.png)

**How it works.** The transmissions table is an edge list (Source
infected Target), and the cases table adds each case's fields, including
cases with no known infector. Of 234 cases, 29 are roots: the first three,
and those contact tracing couldn't link. `treeLayout(horizontal=true)`
draws each chain of transmission as a tree growing to the right, and the
next line moves each case to its onset day, so the drawing is also a
timeline. The last line sends a message along each transmission, leaving
on the infector's onset day and arriving on the case's (0.1 seconds a
day). Because left to right is time, in GUESS the dots sweep across the
tree as one front, the outbreak as it happened; the message bar under
the graph stops it on any day.

```python
plotHistogram(onset, 13)
```

The histogram of `onset` is the *epidemic curve*: cases rise to a peak
around day 30 and fall after the ban on gatherings on day 28, with a lag of about one serial interval.

A *serial interval*, the days from an infector's symptoms to their
case's, is one line per edge:

```python
addEdgeField("interval", INTEGER, 0)
for e in g.edges: e.interval = e.node2.onset - e.node1.onset
plotHistogram(interval)
```

They average 5.0 days here (1 to 15), in every setting.

**Pitfalls.** Contact tracing mixes evidence and guesswork. When two
possible infectors are in the same household, the one recorded may be
wrong. Treat a transmission tree as a hypothesis, and check it against
onset dates: an infector whose onset is after their case's is a red flag.

**See also.** [Who infected whom, from dates alone](#who-infected-whom-from-dates-alone-advanced) and [Superspreading: R and k](#superspreading-r-and-k-intermediate).

## Who infected whom, from dates alone [Advanced]{.level}

**You have** the dates on which people fell ill, in many separate outbreaks,
but no contact tracing. **You want** the likely routes of transmission.

::: ingredients
**Ingredients:** `school-contacts-SIMULATED.gdf` · `spread` · `inferNetwork`
:::

```python
makeFromGDF("school-contacts-SIMULATED.gdf")
cases, actual = [], set()
for k in range(400):
    spread([g.nodes[(7 * k) % 256]], model="SIR", beta=0.02, gamma=0.3, seed=k, show=false)
    cases.append({n.name: n.infected_at for n in g.nodes if n.infected_at is not None and n.infected_at >= 0})
    actual |= {(n.infected_by, n.name) for n in g.nodes if n.infected_by}
routes = inferNetwork(cases, edges=300)
len({(e.node1.name, e.node2.name) for e in routes} & actual)
```

**How it works.** Here the outbreaks are simulated, so the true routes are
known (`actual`), but `inferNetwork` sees only the dates: one dictionary of
infection times per outbreak. NetInf (Gomez-Rodriguez, Leskovec and
Krause) looks for the network that best explains them: someone who often
falls ill a short while after another person probably caught it from
them. It adds the 300 most likely routes, best first, to a new graph tab.
215 of the 300 (72%) are real transmissions. A random pair of pupils would
be right 4% of the time, and a random pair known to be in contact 57% (in
400 outbreaks, infection travels along most contacts): the dates alone
point at the right routes more often than the contact list does.
`model="netrate"` estimates a transmission rate for every pair instead.

**Pitfalls.** Inference needs many outbreaks, and small ones. With
`beta=0.08` each outbreak reaches most of the school, the dates say little
about who caught it from whom, and only about half the guesses are right.
Ties in timing (everyone falling ill on the same day) can't be told apart.
`use("main")` goes back to the contact network.

**See also.** [A transmission tree from a line list](#a-transmission-tree-from-a-line-list-basic), [Fit the textbook model to a curve](#fit-the-textbook-model-to-a-curve-intermediate) and [*Investigations: Follow the big money round in circles*](GUESS-for-investigations.html#follow-the-big-money-round-in-circles-intermediate).


## Superspreading: R and k [Intermediate]{.level}

**You want** to know how many people each case infected, and how uneven
that was.

::: ingredients
**Ingredients:** a transmission tree · `offspring`
:::

```python
makeFromCSV("outbreak-transmissions-SIMULATED.csv", "outbreak-cases-SIMULATED.csv", directed=true)
offspring(onset < 28)
offspring((onset >= 28) & (onset < 55))
```

**How it works.** A case's *offspring* is how many it infected, its
outdegree in the tree. `offspring()` reports their mean, the
*reproduction number* R, and fits a negative binomial distribution to
them. Its *dispersion* k measures unevenness: large k means everyone
infects about R people, and k below 1 means a few *superspreaders* cause
most infections. SARS had k ≈ 0.16 (Lloyd-Smith et al. 2005), COVID-19
around 0.1 to 0.5.

| cases with onset | R | k | infected no one | caused by the top 20% |
|---|---|---|---|---|
| before day 28 | 1.39 | 0.21 | 66% | 89% |
| days 28–54 | 0.54 | 0.24 | 75% | 92% |

Before the ban on gatherings, each case infected 1.39 people on average:
the outbreak was growing. After, 0.54: it was shrinking. Throughout, most
cases infected no one and a fifth caused nine in ten infections.
`offspring` also stores the counts in the `offspring_count` field and charts
them.

**Pitfalls.**

- *Censoring.* Cases near the end of the data haven't had time to infect
  anyone yet, which is why the recipe stops at day 54.
- *Missed links.* Cases whose infector wasn't found (29 here) lower R: an
  infection that tracing missed counts for no one.

**See also.** [Case study: trace backwards](#case-study-trace-backwards-advanced).

# Hidden populations

## How many people inject drugs? [Intermediate]{.level}

**You want** to estimate the size of a group nobody can count directly,
from a survey that only asks "how many people do you know who ...?".

::: ingredients
**Ingredients:** `scaleup-SIMULATED.csv` · `scaleUp`
:::

```python
known = {"michael": 4800, "nurses": 9500, "postal_workers": 2200, "twins": 21000, "new_mothers": 12000, "teachers": 14000}
scaleUp("scaleup-SIMULATED.csv", known=known, hidden="injects_drugs", N=1000000, visibility=0.7, seed=1);
highest(netsize, 3) >> table(netsize, true_netsize)
```

**How it works.** Groups of known size tell us how many people each
respondent knows: someone who knows 5 of the city's 4,800 Michaels probably
knows about a thousand people (the network scale-up method, Killworth et
al. 1998). The hidden group is then the same share of the city as it is of
all the respondents' acquaintances. `scaleUp` makes each respondent a node
with a `netsize` field, and as a check estimates each known group from the
others.

In this simulated city of a million, respondents know 650 people on
average (median 543); the very largest network sizes are overestimated
(4,000 against a true 2,982). Every known group comes back within 5% of its
true size. Teachers' overdispersion is 5.1 against 1.0–1.7 for the others:
some respondents move in teaching circles and some do not. Without a
correction, people who inject drugs come out at 3,814 (95% 3,360–4,311).
Respondents only know about 70% of the users among their acquaintances, so
`visibility=0.7` raises this to 5,449 (95% 4,800–6,159). The planted truth
is 6,000.

**Pitfalls.**

- *Visibility is a guess.* People hide stigmatized behaviour, and the
  correction factor has to come from a separate study. Without it the
  estimate is a floor.
- *Clustered groups.* A known group with high overdispersion (here
  teachers) inflates the network sizes of people inside it. Drop it or
  replace it with a group spread more evenly.

# Travel

## How far is it, for an epidemic? [Advanced]{.level}

**You want** to know which cities a new disease will reach first after it
emerges in Mexico City, as H1N1 influenza did in 2009.

::: ingredients
**Ingredients:** `world-airports.gdf` (edge `weight` = airline routes) ·
`effectiveDistance`
:::

```python
makeFromGDF("world-airports.gdf")
effectiveDistance(MEX)
[GDL, CUN, LAX, JFK, MAD, LHR, NRT, SYD] >> table(city, eff_distance)
radialLayout(MEX, eff_tree == true)
import math
for n in eff_distance != None:
    a = math.atan2(n.y, n.x)
    n.x, n.y = 60 * n.eff_distance * math.cos(a), 60 * n.eff_distance * math.sin(a)
showOnly(eff_tree == true)
eff_distance >> color(red, yellow)
center()
```

![The world from Mexico City: each airport at its effective distance, along the paths an epidemic would most likely take](img/epi-effdist.png)

**How it works.** Brockmann and Helbing (2013) noticed that the dates
on which SARS and H1N1 reached each country fit poorly to distance in
kilometres, but almost perfectly to an *effective distance* through the
air network. From an airport m, if a share P of its traffic goes to n,
the step m → n has length 1 − ln P. Busy routes are short, and a
route among hundreds is long. `effectiveDistance` finds the shortest
total from the origin and marks the tree of shortest routes in
`eff_tree`.

| airport | km from Mexico City | effective distance |
|---|---|---|
| Guadalajara (GDL) | 459 | 5.10 |
| Cancún (CUN) | 1,284 | 4.88 |
| Los Angeles (LAX) | 2,500 | 4.55 |
| New York (JFK) | 3,365 | 5.10 |
| Madrid (MAD) | 9,067 | 5.10 |
| London (LHR) | 8,904 | 5.57 |
| Tokyo (NRT) | 11,254 | 7.18 |
| Sydney (SYD) | 12,983 | 9.95 |

To an epidemic, Madrid is as close to Mexico City as Guadalajara, and
Los Angeles closer than either. The drawing puts each airport at its
effective distance from the center: the world reorganizes into rings,
and arrival dates follow the rings.

**Pitfalls.** The weights here count airline route listings, not
passengers, so they're only a stand-in for traffic. Brockmann and Helbing
used passenger flows. With passenger numbers in `weight`, the same
command gives their measure.

**See also.** [*Infrastructure: Fewest hops or shortest distance?*](GUESS-for-infrastructure.html#fewest-hops-or-shortest-distance-intermediate) and [*Kitchen: Paths and distances*](GUESS-for-core.html#paths-and-distances-basic).

# Symptoms as a network

## Which symptoms hold depression together? [Intermediate]{.level}

**You have** survey answers: how often each person had each symptom.
**You want** to see which symptoms go together once the others are
accounted for, as clinical psychologists draw a *symptom network*.

::: ingredients
**Ingredients:** `phq9-nhanes.csv` · `makeFromPartialCorrelations` · `networkStability`
:::

```python
makeFromPartialCorrelations("phq9-nhanes.csv", correlation="spearman")
weight >> width(1, 10)
strength >> color(white, red)             # darker = more central
labelBy(name)
fitNodesToLabels()
rescaleLayout(2.0)                        # room between the labelled nodes
cs = networkStability()
sortBy(strength, descending=true) >> table(strength, columns=["symptom"], digits=2)
```

![The PHQ-9 symptom network of 5,068 US adults: thicker lines are stronger partial correlations, redder nodes are more central](img/epi-symptoms.png)

**How it works.** Every symptom correlates with every other, because
people who are depressed tend to have all of them. A *partial
correlation* asks a sharper question: do two symptoms still go together
among people with the same level of every other symptom? Sleep problems
and tiredness do (0.31), as do depressed mood and feeling a failure
(0.31). Sleep problems and suicidal thoughts barely do (0.02): they
travel together only through the rest. The graphical lasso sets the
smallest partial correlations to exactly zero, and the extended BIC
(`gamma=0.5`) decides how many to drop, the defaults of the R packages
qgraph and bootnet (Epskamp and Fried 2018). With so many people it keeps
33 of the 36 possible links. Answers on a 0–3 scale are far from normal,
so `correlation="spearman"` works on ranks.

A node's `strength` adds up its links. Depressed mood is the most central
(1.16), then feeling a failure (0.90), tiredness (0.89) and loss of
interest (0.84); suicidal thoughts are the least (0.44). The rarest
answer is also the least central: fewer than 4% of people report suicidal
thoughts at all.

`networkStability()` refits the network on resampled people. Each link
gets `low` and `high`, the range holding 95% of its resampled values: the
three strongest links are all between 0.25 and 0.35. The *CS coefficient*
is the share of people you can drop and still get nearly the same
centrality ranking. Here it is 0.75, the most the test checks: with
5,068 people, the ranking can be trusted. To check whether two symptoms
really differ, `differenceTest(depressed, failure)` compares their strength
over the same resamples. Depressed mood leads feeling a failure by 0.27,
with a 95% range of 0.18 to 0.35, so the gap is real. Feeling a failure and
tiredness differ by only 0.01 (−0.07 to 0.07), so their order means
nothing.

**Variations.**

- `correlation="auto"` treats each 0–3 answer as a cut-up normal
  variable and uses *polychoric* correlations, as qgraph's `cor_auto`
  does. They undo the shrinking that rare answers cause, so suicidal
  thoughts rise from last to fourth in strength (0.91). Ranks and
  Pearson correlations understate them.
- `method="ggmModSelect"` refits each candidate network without
  shrinking, then adds or drops single links while the BIC improves.
  With many people it is the better choice: it keeps 30 links, not 33,
  with the same three strongest.
- `method="ising", binarize=0` asks only whether each symptom is present
  (an answer above 0) and fits an Ising model by logistic regressions.
  Its weights are on the log-odds scale; the strongest link is depressed
  mood with suicidal thoughts.
- Group the symptoms, say into bodily (sleep, tired, appetite, motor) and
  mood (the rest), and `bridgeCentrality(kind)` finds the symptoms that
  tie the groups together: psychomotor change (0.48) and concentration
  (0.41).
- `nodePredictability()` asks how much of each symptom the others
  explain, and stores it in `predictability`. Depressed mood is the most
  predictable (R² 0.52) and suicidal thoughts the least (0.19): most of the
  variation in suicidal thoughts comes from outside these nine items.
  Under `method="ising", binarize=0` it reports accuracy beyond always
  guessing the commoner answer (nCC). Suicidal thoughts then get 0: 96% of
  people never report them, so their neighbours never beat guessing
  "absent", though the raw accuracy, 0.96, looks excellent. Tiredness,
  present in about half the people, gains the most (0.52). Predictability
  mostly follows strength here, and it is measured on the same data the
  network was fitted to, so it is a little optimistic.

**Pitfalls.**

- **Central is not causal.** These are correlations measured at one
  time. A central symptom is one that goes with many others, not one
  that causes them, and treating it need not help the rest.
- **Rare symptoms look weak.** Little variation leaves little to
  correlate. Suicidal thoughts look peripheral here because few people
  report them, not because they matter less; polychoric correlations
  (above) correct part of this.
- **People are not averages.** The network describes the population. It
  doesn't say how symptoms connect inside any one person.

## How many people does a symptom network need? [Intermediate]{.level}

**You want** to know whether a symptom network from a typical study, of
a few hundred people, can be trusted.

::: ingredients
**Ingredients:** `phq9-nhanes.csv` · `makeFromPartialCorrelations` · `networkStability`
:::

```python
import csv, random
rows = list(csv.reader(open("phq9-nhanes.csv")))
random.seed(1)
csv.writer(open("phq9-200.csv", "w", newline="")).writerows(rows[:1] + random.sample(rows[1:], 200))
makeFromPartialCorrelations("phq9-200.csv", correlation="spearman")
cs = networkStability()
highest(strength, 3) >> table(strength)
```

**How it works.** The code draws 200 of the 5,068 people at random and
builds the network again. On its own it looks just as convincing: 31
links, and a clear most central symptom. But that symptom is now
appetite (1.07), not depressed mood, and depressed mood with feeling a
failure, the strongest link in the full data, has fallen to 0.10.
`networkStability()` warns about this. The CS coefficient drops to 0.44,
below the 0.5 that Epskamp, Borsboom and Fried (2018) ask for before a
centrality ranking is interpreted, and the 95% ranges are wide: that
link's runs from 0 to 0.24.

**Variations.**

- Change 200 to 500 or 1,000 to see how fast the network settles.
  `boots=500` gives steadier estimates at the cost of time.
- To plan a study, `netSimulator()` treats the full network as the truth.
  It simulates answers for 100 to 1,000 people, cut at the real answer
  shares, and estimates the network again. With 250 people it finds 58% of
  the links; with 1,000 people, 91%.

**Pitfalls.** A stable network can still be biased. Who answered the
survey, and how the questions were asked, affect every sample drawn from
it alike, and resampling can't detect that.

## How do moods push each other through the day? [Intermediate]{.level}

**You have** experience-sampling data: 60 people answered six mood
questions on a phone, five times a day for two weeks. **You want** to know
which feelings carry over to the next beep, which rise and fall together,
and whether that matches who is moodier on average. A one-time survey can't
separate these; repeated measures can.

::: ingredients
**Ingredients:** `esm-panel-SIMULATED.csv` · `makeFromTimeSeries` · `use`
:::

```python
makeFromTimeSeries("esm-panel-SIMULATED.csv", id="id", day="day", beep="beep", method="mlVAR")
weight >> width(1, 10)
labelBy(name)
[(e.node1, e.node2, round(e.beta, 2)) for e in sortBy(weight, descending=true)] >> table(columns=["from", "to", "beta"])
```

**How it works.** The data are simulated from a known model, so we can
check the answer. The *temporal* network finds all four planted
carry-overs: stress raises anxiety at the next beep (0.29), sadness lowers
cheerfulness (−0.24), tiredness raises sadness (0.22), and stress lowers
relaxation (−0.21). It also finds one small link that isn't in the model,
sadness to tiredness (−0.05): the tiniest edges deserve little weight.
Every item also carries over to itself (`autoregression` 0.28 to 0.39).
`use("contemporaneous")` shows what moves together within a beep: anxious
and stressed (0.37), cheerful and sad (−0.31), cheerful and relaxed (0.28),
relaxed and stressed (−0.26), and sad and tired (0.20) are the five planted
links; the two extra edges are only 0.01. `use("between")` compares
people's averages instead. There, the cheerful are less anxious (−0.23) and
the sad are more tired (0.12), a different pattern from the within-day one.
With only 60 people the lasso shrinks these links (the model planted 0.40
and 0.45) and misses a third.

**Variations.**

- For one person, `makeFromTimeSeries("esm-person-SIMULATED.csv",
  day="day", beep="beep")` fits a graphicalVAR to 30 days × 7 beeps. Only
  157 pairs of consecutive beeps survive the nights and missed beeps, so
  the fit is sparse: three of the four carry-overs (sadness to cheerfulness
  −0.14, stress to relaxation −0.11, stress to anxiety 0.08) and four
  same-beep links, the strongest anxious and stressed (0.24). R's
  graphicalVAR package gives the same network.
- `gamma=0` keeps more edges and `gamma=1` fewer.

**Pitfalls.**

- **The average person may not exist.** mlVAR estimates the average
  effects. It doesn't estimate how much they differ between people, so it
  can't tell you one person's network.
- **Next beep is not cause.** A temporal edge means a feeling predicts
  another a few hours later; something unmeasured could drive both.

# Case study

## Case study: trace backwards [Advanced]{.level}

**The question.** Contact tracers find a new case. Should they look
*forward*, for the people this case may have infected, or *backward*, for
whoever infected them?

```python
makeFromCSV("outbreak-transmissions-SIMULATED.csv", "outbreak-cases-SIMULATED.csv", directed=true)
o = offspring(show=False)
{"R": round(o.R, 2), "infector's offspring": round(g.edges.node1.offspring_count.avg, 1)} >> table
```

A typical case infected 0.88 people (R over the whole outbreak). The
person who infected a typical case had infected 5.6. That's the
friendship paradox once more: a case is most likely to come from a large
cluster, so its infector is likely a superspreader, and finding the
infector finds their other cases too. Forward tracing from a new case
finds 0.88 more cases on average; backward tracing finds 5.6. When
dispersion is high (small k), backward tracing finds many more cases for
the same effort, as Endo et al. (2020) and Kojaku et al. (2021) argued
for COVID-19.

# Capstone

## Capstone: an outbreak control room [Advanced]{.level}

**The problem.** A school health officer must choose a plan before
the winter: vaccinate some pupils (whom?), keep classes apart, or both.
This recipe builds a small control room:

- the school drawn by class, each person colored by their risk of
  infection under the current plan;
- a drop-down for the strategy and sliders for vaccine coverage and how
  contagious the infection is;
- a button that runs 200 outbreaks and reports the outcome;
- click a person to watch one outbreak start from them;
- a log of each plan tried, to compare them.

```python
makeFromGDF("school-contacts-SIMULATED.gdf")
import random
saveState("school")
plan = State(immune=[], log=[])

def choose(strategy, share):
    dose = round(share * len(g.nodes))
    rng = random.Random(1)
    if strategy == "random":
        return rng.sample(list(g.nodes), dose)
    if strategy == "most contacts":
        return highest(degree, dose)
    if strategy == "acquaintance":
        acq = set()
        while len(acq) < dose:
            acq.add(rng.choice(list(rng.choice(list(g.nodes)).getNeighbors())))
        return list(acq)
    return []

def setup():
    loadState("school")
    if bubbles.checked:
        remove([e for e in g.edges if e.node1.room != e.node2.room])
    plan.immune = choose(strategy.value, coverage.value / 100)

def run():
    setup()
    beta = contagion.value / 100
    sz = outbreaks(200, beta=beta, gamma=0.2, immune=plan.immune or None)
    risk >> color(white, red)
    for n in plan.immune: n.color = "60,120,220"
    line = (f"{strategy.value}, {coverage.value:.0f}% vaccinated" + (", bubbles" if bubbles.checked else "")
            + f", beta {beta:.2f}: mean {sz.mean:.0f} infected, {sz.large:.0%} take off")
    plan.log.append(line)
    result.text = "\n".join(plan.log[-5:])
    StatusBar.setStatus(line)

def one_outbreak(n):
    if n in plan.immune:
        return
    spread([n], beta=contagion.value / 100, gamma=0.2, immune=plan.immune or None, seed=len(plan.log))
    infected_at >> color(yellow, red)
    (infected_at < 0).color = lightgray
    for m in plan.immune: m.color = "60,120,220"

strategy = Dropdown(["none", "random", "acquaintance", "most contacts"], value="acquaintance", label="vaccinate")
coverage = Slider(0, 50, 20, label="coverage %")
contagion = Slider(1, 10, 3, label="beta x 100")
bubbles = Checkbox("class bubbles", False)
result = Label("choose a plan and press Run")
ui.dock(Panel("Outbreak control room", strategy, coverage, contagion, bubbles,
              Button("Run 200 outbreaks", onClick=run), result, position="bottom"))
graphevents.clickNode = one_outbreak
run()
center()
```

![The control room: risk under acquaintance vaccination (vaccinated people in blue)](img/app-epidemiology.png)

**How it works.**

- **The plan.** `setup()` restores the school with `loadState`, cuts the
  between-class contacts if *class bubbles* is ticked, and chooses whom
  to vaccinate with the same strategies as the recipe above.
- **The button.** `run()` calls `outbreaks` with the vaccinated people
  as `immune`, colors everyone by `risk` (vaccinated people blue), and
  adds a line to the log. The outbreak-size chart updates in place.
- **Clicking.** `graphevents.clickNode = one_outbreak` starts a single
  outbreak from the clicked person under the current plan, colored by
  day of infection, with its epidemic curve in the chart panel.

**Variations.**

- Add a slider for vaccine efficacy: drop a random share of
  `plan.immune` before each run.
- Add "teachers only" as a strategy (`role == "teacher"`).
- `exportApp()` shares the control room as a page.

**As an app.** A capstone like this can be packaged so it opens on its own, without the console, through `?app=` (manual, *Apps*). *Help → Example apps → Outbreak Explorer* is one for this book: click patient zero, set β and γ, and run an SIR outbreak through the simulated school. Its source is `web/public/apps/outbreak/`.
