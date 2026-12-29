---
title: "GUESS for Social Media and Online Communities"
subtitle: "Reply, repost and hashtag networks from a platform export, threads, influencers and bridges, camps and the ties across them, cascades, coordinated accounts, with a worked case and a narrative monitor"
---

# Why networks?

A social platform is a network that writes itself down. Every reply names
the post it answers, every repost names the post it passes on, and every
hashtag files a post next to others. One export of posts holds several
networks at once, and they answer different questions:

- **Reposts** are endorsements. Who amplifies whom, and which accounts
  does a whole community pass along?
- **Replies** are conversations, including arguments. Who talks to whom,
  and does anyone answer?
- **Hashtags** are a vocabulary. Which tags travel together, and which
  side owns which word?
- **Time** turns all three into processes. How far does a post spread,
  in how many steps, and which accounts act in lockstep?

The questions are the ones researchers, journalists and trust-and-safety
teams ask about any online debate. Is it polarized? Who are the voices,
and who connects the sides? Did a post go viral, or was it broadcast?
Is part of the activity coordinated?

This book assumes the Kitchen (*The GUESS Kitchen*). Its data are
**simulated**. Real posts belong to real people, so the book doesn't
ship any: two weeks of an invented platform's debate about an invented
town's plan to put wind turbines in its harbor. The accounts, handles
and posts are made up. The structure planted in them (two camps, a few
influencers and bridges, a ring of coordinated accounts, one big cascade,
one long thread) is recorded in columns, so you can check that each
recipe finds it. In real work those columns wouldn't exist.

| file | what it is |
|---|---|
| `posts-SIMULATED.csv` | 7,518 rows shaped like a platform export, one per post: `post_id`, `created_at` (UTC), `created_utc` (seconds since 1970), `author`, `kind` (`post`, `reply`, `repost` or `quote`), `parent_id` and `parent_author` (what a reply, repost or quote points to), `root_id` (the post that started the thread), `via` (for a repost, whose repost the author saw it in; blank if from the original), `mentions` and `hashtags` (lists separated by `;`), `text`. `planted` marks the long thread, the big cascade and the coordinated ring. |
| `accounts-SIMULATED.csv` | the 336 accounts: `handle`, `created` (the account's creation date), `followers`, `bio`. Planted: `camp` (`yes` or `no` to the turbines, or `none` for local institutions and bystanders) and `role` (`influencer`, `bridge`, `local`, `bot` or `regular`). |
| `follows-SIMULATED.csv` | 6,615 follows among them: `follower`, `followed`. |
| `adamic-glance.gdf` | real data for comparison: links among 40 US political blogs in 2004, with `leaning` (Adamic and Glance). |

Recipes that read the export with Python use the standard `csv` module.
Citation, Wikipedia and word networks are in *GUESS for Text*; this book
links to them rather than repeating them.

# Getting the data in

## Build a reply network from a post export [Basic]{.level}

**You have** a table of posts exported from a platform, one row per post.
**You want** the network of who replies to whom, with each account's
details.

::: ingredients
**Ingredients:** `posts-SIMULATED.csv` · `accounts-SIMULATED.csv` · `makeFromCSV` · `subgraph`
:::

```python
makeFromCSV("posts-SIMULATED.csv", source="author", target="parent_author", directed=true)
makeFromCSV("accounts-SIMULATED.csv", id="handle")
subgraph(kind == "reply", "replies")
camp >> color({"yes": "#2a9d8f", "no": "#e76f51", "none": "#8d99ae"})   # the same colors in every recipe
legendFor(camp)
indegree >> size(4, 30)
forceAtlas2Layout()
g.edges.color = "120,120,120,30"
g.edges.width = 0.5
for n in highest(indegree, 4): n.labelvisible = true
```

![Who replies to whom, colored by camp and sized by replies received](img/soc-replies.png)

**How it works.** `makeFromCSV` reads any two columns as the ends of an
edge: here each post links its `author` to the author of the post it
points to. Original posts point to nothing and add no edge, so the 7,518
rows give 6,623 edges, one per reply, repost or quote. Every other column
(`kind`, `created_utc`, `text`, ...) becomes an edge field, so each edge
is a post you can still read. Repeated replies between two accounts stay
separate edges, one per post. The second line reads the accounts table
as a node table, matching `handle` to the node names, which adds
`created`, `followers`, `camp` and `role` to every account.
`subgraph(kind == "reply")` then opens a new graph of only the replies:
315 accounts and 2,264 replies. The big nodes are the accounts that get
answered most: the influencers and the local institutions.

**Pitfalls.**

- **Point edges the right way.** Here an edge runs from the replier to the
  account replied to, so `indegree` is replies received. Swap `source` and
  `target` and every "in" and "out" in the book flips.
- **A column called `type`** is Gephi's directed/undirected column when
  that is all it holds. Holding anything else (reply, repost), it becomes
  an edge field like any other column. This export calls it `kind`.
- **Handles as names.** GUESS makes a variable for each node name that is
  a valid Python name, and a handle like `alice.bsky.social` isn't one.
  Reach those nodes by name instead: `g.nodes["alice.bsky.social"]`.
  (`makeFromBluesky` names its nodes `alice_bsky_social` and keeps the
  handle in a field.)

**See also.** [*Kitchen: Build a network from a spreadsheet*](GUESS-for-core.html#build-a-network-from-a-spreadsheet-basic) and [*Kitchen: Add attributes from a second table*](GUESS-for-core.html#add-attributes-from-a-second-table-basic).

## Reposts, replies and quotes are different networks [Basic]{.level}

**You have** one export with several kinds of interaction. **You want**
to know whether they tell the same story.

```python
makeFromCSV("posts-SIMULATED.csv", source="author", target="parent_author", directed=true)
makeFromCSV("accounts-SIMULATED.csv", id="handle")
def across(k):
    es = [e for e in (kind == k) if "none" not in (e.node1.camp, e.node2.camp)]
    return len(es), round(sum(e.node1.camp != e.node2.camp for e in es) / len(es), 2)
[(k,) + across(k) for k in ("repost", "reply", "quote")] >> table(columns=["kind", "edges", "cross"])
```

**How it works.** For each kind of edge between the two camps' accounts,
`across` counts the edges and the share that cross from one camp to the
other. Reposts almost never cross (8%). Replies cross far more often
(29%), and quotes, a repost with a comment added, mostly cross (60%):
people quote the other side to argue with it. Conover and colleagues
found the same on Twitter in 2010: the retweet network split cleanly into
left and right, and the mention network didn't. A repost says "listen to
this", a reply or quote often says "you're wrong".

**Variations.** Mentions sit inside the text, as a list in a column, so
they need a loop. `addDirectedEdge` takes node names (a name with no node
yet adds one):

```python
import csv
for r in csv.DictReader(open("posts-SIMULATED.csv")):
    for m in filter(None, r["mentions"].split(";")):
        addDirectedEdge(r["author"], m, kind="mention")
[(n, len([e for e in n.getInEdges() if e.kind == "mention"])) for n in (role == "local")] >> table(columns=["account", "mentions"])
```

The 131 mentions all point at the five local institutions, spread
fairly evenly among them. Mentions here are a way of calling on
someone to act or to look, not a sign of agreement.

**Pitfalls.** Treating every interaction as a friendship tie is the
classic mistake. Merge the kinds only for questions that don't care
about stance, such as who is active.

## Hashtags that travel together [Basic]{.level}

**You want** the vocabulary of the debate: which hashtags are used
together.

::: ingredients
**Ingredients:** `posts-SIMULATED.csv` · `makeFromCooccurrence` · `leidenClusters`
:::

```python
makeFromCooccurrence("posts-SIMULATED.csv", "hashtags")
count >> size(6, 40)
weight >> width(0.5, 4)
labelBy(label)
leidenClusters(weight=weight)
leiden_class >> color
g.edges.color = "120,120,120,50"
frLayout()
labelAdjustLayout(margin=6)
```

![Hashtags linked when they share a post, sized by use](img/soc-hashtags.png)

**How it works.** `makeFromCooccurrence(file, column)` reads a column of
lists (separated by `;`) and links every pair of values that share a
row. Nodes get `count` (posts using the tag) and edges `weight` (posts
using both). Reposts carry no hashtags of their own in this export, so
only original posts and quotes count. The tags fall into one cluster per
camp plus a small cluster of news tags. `#HarborWind`, the tag both
camps use, is by far the largest (606 posts) and links to everything, so
the clustering assigns it to one side more or less arbitrarily, and
modularity is low (0.12).

**Variations.** A hashtag used by everyone hides the structure. Remove it
and the camps' tags separate more cleanly:

```python
makeFromCooccurrence("posts-SIMULATED.csv", "hashtags")
remove(label == "#HarborWind");
leidenClusters(weight=weight)
[e for e in g.edges if "#BayTruth" in (e.node1.label, e.node2.label)] >> table(weight)
```

Modularity rises to 0.29. `#BayTruth` appears in 23 posts and has a
single partner, `#SaveTheBay` (13 posts). A tag with one partner is
worth a look; the next question is who uses it, and the lockstep recipe
answers that.

**See also.** [*Text: Map the keywords*](GUESS-for-text.html#map-the-keywords-intermediate).

## A live follow network from Bluesky [Basic]{.level}

**You want** a real, current network to practice on: who an account
follows, and who among them follow each other.

```{.python .norun}
makeFromBluesky("bsky.app", depth=1.5, limit=50)
indegree >> size(4, 30)
labelBy(label)
forceAtlas2Layout()
```

**How it works.** Bluesky's follow graph is public, and its API answers
without a login. `makeFromBluesky(handle)` fetches the accounts a handle
follows (`mode="followers"` for its followers, `"both"` for both).
`depth=1.5` makes the ego network: the account, the accounts it follows,
and every follow among those (about n²/60 requests for n accounts, so
keep `limit` modest). Nodes get `handle`, `followers`, `follows`, `posts`
and `description`. `depth=2` goes a step further, up to `maxNodes`
accounts.

The simulated platform's follows are in the same shape, for practice
offline:

```python
makeFromCSV("follows-SIMULATED.csv", source="follower", target="followed", directed=true)
makeFromCSV("accounts-SIMULATED.csv", id="handle")
reciprocity()
eiIndex(camp)
```

Here 12% of follows are returned, and follows stay inside a camp
(E-I index −0.60) about as strictly as reposts do.

**Pitfalls.**

- **Public isn't the same as fair game.** Collect only what the question
  needs, don't republish handles of private individuals, and follow the
  platform's terms. The simulated data in this book exist for that reason.
- **Follows are attention, not interaction.** Many follows are old and
  forgotten. The follow network says who *could* see a post; the repost
  network says who acted on it.

**See also.** [*Text: Wikipedia's link neighborhood*](GUESS-for-text.html#wikipedias-link-neighborhood-basic) and [*Text: Any field's literature, from OpenAlex*](GUESS-for-text.html#any-fields-literature-from-openalex-basic), the other live sources.

# Who matters

## Influencers and bridges [Intermediate]{.level}

**You want** two different lists: the accounts a community amplifies,
and the accounts that pass along both sides.

```python
makeFromCSV("posts-SIMULATED.csv", source="author", target="parent_author", directed=true)
makeFromCSV("accounts-SIMULATED.csv", id="handle")
subgraph(kind == "repost", "reposts")
pagerank >> size(3, 30)
camp >> color({"yes": "#2a9d8f", "no": "#e76f51", "none": "#8d99ae"})   # the same colors in every recipe
highest(pagerank, 8) >> table(role)
addNodeField("bridging", INTEGER, 0)
for n in g.nodes:
    passed = [e.node2.camp for e in n.getOutEdges()]
    n.bridging = min(passed.count("yes"), passed.count("no"))
highest(bridging, 8) >> table(role, bridging)
forceAtlas2Layout()
g.edges.color = "120,120,120,30"
g.edges.width = 0.5
for n in highest(pagerank, 8): n.labelvisible = true
```

![The repost network: size is PageRank, color is camp](img/soc-influencers.png)

**How it works.** In the repost network an edge runs from the reposter
to the author, so PageRank flows to the accounts that are reposted, and
reposted by accounts that are themselves reposted. Its top eight are
seven of the eight planted influencers and the community radio station.

Bridging is a different question. For each account, `bridging` counts
the reposts it made of each camp's authors and keeps the smaller number:
an account that passes along only one side scores 0 however active it
is. The top of that list is five of the six planted bridges, then the
local institutions. None of them is an influencer.

**Pitfalls.**

- **Betweenness is not bridging here.** On the repost network,
  betweenness ranks the influencers first, because so many paths run
  through them. Being on many paths and connecting two camps are
  different things.
- **Reach can cross camps without a bridge.** The account whose photo went
  viral (the cascade recipes) was reposted by both camps, but it
  reposts only its own side. Look at what an account passes on (its
  out-edges), not only at who passes it on.

**See also.** [*SNA: Find the brokers between groups*](GUESS-for-sna.html#find-the-brokers-between-groups-intermediate) and [*SNA: Which kind of central?*](GUESS-for-sna.html#which-kind-of-central-basic).

## Who answers whom? [Intermediate]{.level}

**You want** to know whether replies get answers, and whose do.

```python
makeFromCSV("posts-SIMULATED.csv", source="author", target="parent_author", directed=true)
makeFromCSV("accounts-SIMULATED.csv", id="handle")
subgraph(kind == "reply", "replies")
reciprocity()
answered = set(mutualEdges())
same = [e for e in g.edges if e.node1.camp == e.node2.camp != "none"]
cross = [e for e in g.edges if "none" not in (e.node1.camp, e.node2.camp) and e.node1.camp != e.node2.camp]
sum(e in answered for e in same) / len(same), sum(e in answered for e in cross) / len(cross)
reciprocity(method="node")
[(r, round((role == r).reciprocated.avg, 2)) for r in ("influencer", "bridge", "regular", "local")] >> table(columns=["role", "reciprocated"])
```

**How it works.** `reciprocity()` is the share of directed ties whose
reverse also exists: here 51% of reply ties are returned. Split by camp, a
reply to someone on your own side is returned 56% of the time and a reply
across the camps 30%. `reciprocity(method="node")` stores, for each
account, the share of its reply partners with whom replies go both
ways. Influencers answer the fewest (0.28), though they receive the most
replies: attention flows up and rarely comes back down. The local
institutions answer the most (0.55).

**Variations.** `plotScatter(indegree, reciprocated)` shows the pattern
for every account. To see how a conversation unfolds turn by turn,
[*SNA: Interactions as a sequence*](GUESS-for-sna.html#interactions-as-a-sequence-advanced)
treats replies as events in time.

**See also.** [*SNA: Reciprocity, triads and status*](GUESS-for-sna.html#reciprocity-triads-and-status-intermediate).

# Camps

## Find the camps [Intermediate]{.level}

**You want** to know whether the debate is polarized: do the accounts fall
into communities that only amplify each other?

::: ingredients
**Ingredients:** `posts-SIMULATED.csv` · `leidenClusters` · `matchClusters` · `eiIndex`
:::

```python
makeFromCSV("posts-SIMULATED.csv", source="author", target="parent_author", directed=true)
makeFromCSV("accounts-SIMULATED.csv", id="handle")
subgraph(kind == "repost", "reposts")
leidenClusters()
matchClusters(leiden_class, camp)
eiIndex(camp)
addNodeField("community", VARCHAR, None)
for grp in groupBy(leiden_class):
    lean = max(("yes", "no"), key=lambda c: sum(n.camp == c for n in grp))
    grp.community = f"{lean} camp" if len(grp) > 60 else "ring and fans"
community >> color({"yes camp": "#2a9d8f", "no camp": "#e76f51", "ring and fans": "#6d597a"})
legendFor(community)
forceAtlas2Layout()
g.edges.color = "120,120,120,30"
g.edges.width = 0.5
```

![The repost network's communities: the two camps, and the coordinated ring with the account it amplifies as a lobe of the no camp](img/soc-camps.png)

**How it works.** Community detection on the repost network finds three
groups (modularity 0.38). `matchClusters` pairs each with the planted camp
it best matches. The two large ones are the `yes` camp (with most of the
town's institutions) and the `no` camp, almost exactly. The third is 31
`no` accounts gathered around one influencer: the coordinated ring of the
lockstep recipe, the account it amplifies and some of that account's
fans. The E-I index, (ties across − ties within) / all ties, is −0.56
for reposts: strongly inward. Run the same two lines on the
reply network (`use("main")`, `subgraph(kind == "reply", "replies")`)
and the E-I index rises to −0.14: the camps argue across the line but
amplify only their own.

**Variations.** For a real reference point, the political blogs of 2004
have an E-I index of −0.41 by leaning: polarized, but less than these
reposts.

```python
makeFromGDF("adamic-glance.gdf")
eiIndex(leaning)
```

**Pitfalls.** Two communities don't prove polarization. Modularity finds
groups in random networks too, and a debate with two sides that share
the same news would also split in two. Check that the groups match
something outside the network (stance, the hashtags they use, what
their posts say), as the recipes below do.

**See also.** [*Kitchen: Communities*](GUESS-for-core.html#communities-basic) and [*SNA: Do like link to like?*](GUESS-for-sna.html#do-like-link-to-like-basic).

## Where the camps meet [Intermediate]{.level}

**You want** the few ties that cross between camps, and who is on each
end.

```python
makeFromCSV("posts-SIMULATED.csv", source="author", target="parent_author", directed=true)
makeFromCSV("accounts-SIMULATED.csv", id="handle")
subgraph(kind == "reply", "replies")
cross = [e for e in interEdges(camp) if "none" not in (e.node1.camp, e.node2.camp)]
g.edges.color = "200,200,200,25"
for e in cross: e.color = "220,40,40,70"
camp >> color({"yes": "#2a9d8f", "no": "#e76f51", "none": "#8d99ae"})   # the same colors in every recipe
addNodeField("crossed", INTEGER, 0)
for e in cross: e.node2.crossed += 1
highest(crossed, 6) >> table(role, crossed)
crossed >> size(4, 30)
forceAtlas2Layout()
g.edges.width = 0.5
for n in highest(crossed, 6): n.labelvisible = true
```

![Replies across the camps (red) aim at a few accounts](img/soc-cross.png)

**How it works.** `interEdges(camp)` gives the edges whose ends have
different values of `camp`. Keeping those between `yes` and `no` leaves
511 replies across the line out of 1,755. Counting where they land shows
that cross-camp replies don't spread out: the eight influencers, out of
315 accounts, receive two in three of them (336). Ordinary members of
the two camps rarely talk to each other; they talk *at* each other's
leaders.

**Variations.** `boundarySpanners(leiden_class)` on the repost network
finds the accounts that are their community's only tie to some other
community: the accounts whose silence would cut a link between the
groups.

# Conversations and cascades

## A conversation as a tree [Intermediate]{.level}

**You want** to see one long thread: who answered what, how deep it
went, and whether it stayed on one side.

```python
makeFromCSV("posts-SIMULATED.csv", source="parent_id", target="post_id", directed=true)
remove(kind != "reply");                               # keep the replies
makeFromCSV("posts-SIMULATED.csv", id="post_id")      # each post's author, time and text
removeDisconnected();
threads = groupStats(root_id, count=5)
subgraph(threads[0]["members"], "thread")
import csv
camp_of = {r["handle"]: r["camp"] for r in csv.DictReader(open("accounts-SIMULATED.csv"))}
addNodeField("camp", VARCHAR, None)
for n in g.nodes: n.camp = camp_of[n.author]
root = [n for n in g.nodes if n.indegree == 0][0]
treeLayout(root)
camp >> color({"yes": "#2a9d8f", "no": "#e76f51", "none": "#8d99ae"})   # the same colors in every recipe
g.edges.color = "120,120,120,90"
dagLevel()
{"root post": root.text, "posts": len(g.nodes), "authors": len(set(author)), "deepest level": max(dag_level)} >> table
```

![The longest thread as a tree, colored by each author's camp](img/soc-thread.png)

**How it works.** This time the nodes are posts, not accounts: each edge
runs from a post to a reply to it, so every thread is a tree with its
first post at the root. Reading the export a second time with
`id="post_id"` attaches each post's own columns (author, time, text) to
its node. After keeping only replies, each `root_id` is one conversation,
and `groupStats` ranks them by size. The longest is the planted one: the
local paper's live post from the council meeting, with 97 replies from
60 accounts, 8 levels deep. The colors show both camps answering the
paper, and each other, in the same thread.

**Variations.** Count the shape of every thread at once: the number of
replies, the depth, and the number of distinct authors. Long, deep threads
with few authors are two people arguing; wide, shallow ones are an
audience answering a post.

## How far did it spread? [Intermediate]{.level}

**You want** the cascades: each post and the chain of reposts that
carried it, with how big, how deep and how long each one was.

::: ingredients
**Ingredients:** `posts-SIMULATED.csv` · `cascadesFromEvents`
:::

```python
makeFromCSV("posts-SIMULATED.csv", source="author", target="parent_author", directed=true)
subgraph(kind == "repost", "reposts")
import csv
events = []
for r in csv.DictReader(open("posts-SIMULATED.csv")):
    if r["kind"] == "post":
        events.append((r["post_id"], r["author"], int(r["created_utc"]), None))
    elif r["kind"] == "repost":
        events.append((r["parent_id"], r["author"], int(r["created_utc"]), r["via"] or r["parent_author"]))
cs = cascadesFromEvents(events, 2 * 86400)
cs.table[0]
```

**How it works.** Each event is `(item, account, time, source)`: an
original post starts an item, and a repost of it follows the account it
came through, the `via` column if the reposter saw it in someone else's
repost, the original author otherwise. `cascadesFromEvents` chains each
event to its source's earlier event (up to two days before) and returns
the cascades, largest first, with a table of size, depth (the longest
chain of hops) and duration. The largest, by far, is the planted one: 260
accounts, 8 hops deep, over five and a half hours, started by an account
with only 41 followers.

**Variations.** Without a `via` column (most exports don't have one), pass
`None` as the source and load the follow network instead:
`cascadesFromEvents` then assumes a repost came from an account the
reposter follows that had already reposted it. Use `reverseEdges()` first,
so that follow edges point the way posts travel, from the followed to the
follower.

**See also.** [*Investigations: Follow the big money round in circles*](GUESS-for-investigations.html#follow-the-big-money-round-in-circles-intermediate) uses the same command on money.

## Who could have heard it in a day? [Intermediate]{.level}

**You have** timestamped interactions. **You want** to know who could
have passed news to whom, given *when* each conversation happened: a
reply at noon can't carry something posted at three.

::: ingredients
**Ingredients:** `posts-SIMULATED.csv` · `temporalCentrality` · `temporalReach` · `temporalPath`
:::

```python
makeFromCSV("posts-SIMULATED.csv", source="author", target="parent_author", directed=true)
makeFromCSV("accounts-SIMULATED.csv", id="handle")
temporalCentrality(created_at, start="2026-03-15", end="1d", direction="in")
highest(temporal_reach, 5) >> table(camp, temporal_reach, indegree)
highest(indegree, 5) >> table(camp, temporal_reach, indegree)
```

**How it works.** Each edge is one interaction at its `created_at` time.
News can pass from a to c through b only if a's exchange with b comes
before b's with c. `direction="in"` passes it against the edges, from the
account replied to (or reposted) to the one replying, who saw it. Over
15 March, an account could reach 8.2 others on average this way, against
30.3 if the order of the same day's interactions is ignored. Being much
replied to over the month is a poor guide to reach in a day. `misty_kelp`,
with 431 replies and reposts, could reach only 2 accounts that day.
`sandy_cove`, with 16, could reach 129: what counts is being answered
early in the day by accounts that go on talking. `temporal_closeness` says how soon the
others hear, and `temporal_betweenness` how many earliest journeys pass
through an account.

**Variations.** One account's day, and the route to its last listener:

```python
makeFromCSV("posts-SIMULATED.csv", source="author", target="parent_author", directed=true)
heard = temporalReach(brisk_pier, created_at, start="2026-03-15", end="1d", direction="in")
showOnly(heard)
temporalPath(brisk_pier, heard[-1], created_at, start="2026-03-15", end="1d", direction="in") >> table(created_at)
```

`brisk_pier` could reach 153 accounts that day in time order (197 by
static paths). Each node gets `arrival`, the earliest time it could have
heard, and `reached_by`. The last, `gentle_buoy` at 23:55, is four hops
away, and each hop is a reply later than the one before it.

News goes stale. `maxWait=` lets it wait at most so long with each
account before being passed on, and `kind=` asks for a journey other than
the earliest:

```python
temporalReach(brisk_pier, created_at, start="2026-03-15", end="1d", direction="in", maxWait="6h")
temporalPath(brisk_pier, gentle_buoy, created_at, start="2026-03-15", end="1d", direction="in", kind="fastest") >> table(created_at)
```

If no one holds the news for more than six hours, `brisk_pier` reaches 124
accounts instead of 153 (42 with two hours, 152 with twelve).
`gentle_buoy` is still reached at 23:55, but by a nine-hop route that
leaves at 07:12. The earliest route left at 02:17 and took 21.6 hours; the
fastest leaves at 09:25 and takes 14.5, in the same four hops.
`kind="shortest"` counts hops instead.

**Pitfalls.**

- **The window matters.** Over a whole month nearly everyone can reach
  nearly everyone, as with static paths. The difference shows over the
  time the news is fresh: hours or a day.
- **Could, not did.** A time-respecting path says news *could* have
  travelled that way, not that it did. Reposts with a `via` column
  ([How far did it spread?](#how-far-did-it-spread-intermediate)) show
  what did.

**See also.** [How far did it spread?](#how-far-did-it-spread-intermediate) and [*Epidemiology*](GUESS-for-epidemiology.html), where the same order limits who can infect whom.

## Who is on the beach, and who could a rumour reach in a week? [Advanced]{.level}

**You have** people who come and go, and contacts while they are
there. **You want** to know who is around most, and how far news could
travel given who was actually there together.

::: ingredients
**Ingredients:** `loadStatnetData` · `plotSpells` · `spellDurations` · `temporalReach` · `temporalCentrality`
:::

Freeman and colleagues watched windsurfers on a California beach for
31 days in 1986 and noted who talked with whom each day (statnet's
networkDynamic package has the data; the tsna workshop uses it):

```python
loadStatnetData("windsurfers");
plotSpells("nodes")
```

Each row is a windsurfer; each bar a stretch of days on the beach.

```python
spellDurations("nodes");
[(n, n.node_duration, n.group1) for n in highest(node_duration, 5)] >> table
```

95 windsurfers, present 4.9 days on average (median 3). Windsurfer 1
was there 27 days. Could a rumour starting with them in the first week
reach everyone?

```python
first = g.nodes["1"]
temporalReach(first, start=1, end=8, stepTime=1);
arrival >> color
```

`stepTime=1` means passing it on takes a day. They reach 45 of the
other 94 in the week; ignoring time, 55 are connected to them by
contacts in those days. The colours show the day the rumour arrives.
For everyone:

```python
temporalCentrality(start=1, end=8, stepTime=1);
[(n, n.temporal_reach, n.node_duration) for n in highest(temporal_reach, 5)] >> table
```

The average windsurfer reaches 13.6 others in that week, against 32.4
by static paths. Windsurfers 2 and 12 reach 46 although they were on
the beach for only 13 and 9 days: being there at the right time beats
being there often.

**How it works.** The data hold spells for nodes (days present) and
edges (days two people talked). `temporalReach` follows contacts
forward in time; with `start=` and `end=`, only within that window.

**Variations.** `temporalReach(first, backward=true)` asks who could
have reached them. `plotTransmission()` draws the rumour's path as a
tree over days. `makeSnapshots(step=1)` and `statsOverTime` give the
daily network sizes.

**Pitfalls.** Days with no observation (one day is missing) look like
days nobody came. The download needs the internet once.

## Broadcast or viral? [Advanced]{.level}

**You want** to see the shape of a cascade, and tell a post that spread
person to person from one that a big account broadcast.

```python
import csv
rows = list(csv.DictReader(open("posts-SIMULATED.csv")))
reposts = {}
for r in rows:
    if r["kind"] == "repost":
        reposts.setdefault(r["parent_id"], []).append(r)
def tree(item, name):
    newGraph(name)
    t0 = min(int(r["created_utc"]) for r in rows if r["post_id"] == item)
    for r in sorted(reposts[item], key=lambda r: int(r["created_utc"])):
        addDirectedEdge(addNode(r["via"] or r["parent_author"]), addNode(r["author"]))
    addNodeField("minutes", INTEGER, 0)
    for r in reposts[item]:
        g.nodes[r["author"]].minutes = (int(r["created_utc"]) - t0) // 60
    return averagePathLength()
viral = max(reposts, key=lambda i: len(reposts[i]))
top = sorted(reposts, key=lambda i: -len(reposts[i]))[1]
tree(top, "broadcast"), len(reposts[top])
tree(viral, "viral"), len(reposts[viral])
radialLayout(reposts[viral][0]["parent_author"])
minutes >> color
g.edges.color = "120,120,120,90"
revealUpTo(120, field="minutes")
```

![The viral cascade two hours in: reposts of reposts, colored by minutes after the post](img/soc-spread.png)

**How it works.** `tree` builds a cascade as a network of accounts: an
edge from the account a repost came through to the reposter, and each
account's `minutes` after the original post. The *structural virality* of
Goel and colleagues is the average distance between two accounts in that
tree. A broadcast, where everyone reposts the original directly, is a star
whose average distance is close to 2. A post passed from person to person
has a long, branching tree. The second most reposted post, by a `no`
influencer, has 98 reposts, a quarter of them reposts of reposts, and
scores 2.6: a broadcast. The viral photo scores 6.7 with 259 reposts.

`revealUpTo(120, field="minutes")` shows the cascade as it stood two hours
in. Step it from a timer, or with a slider, to watch it spread, each
account appearing where it will stay.

**Pitfalls.** Size alone doesn't tell the two apart: a big account's
ordinary post can collect as many reposts as a viral one. Most real
cascades are small and shallow, and the large ones are mostly
broadcasts with a little person-to-person spread at the edges (Goel et
al. 2016).

**See also.** [*Kitchen: Show a network as of a date*](GUESS-for-core.html#show-a-network-as-of-a-date-intermediate) and [*Epidemiology: Who infected whom, from dates alone*](GUESS-for-epidemiology.html#who-infected-whom-from-dates-alone-advanced).

# Coordinated accounts

## Accounts that repost in lockstep [Advanced]{.level}

**You want** groups of accounts that repost the same posts within seconds
of each other, again and again: a classic sign of coordination.

::: ingredients
**Ingredients:** `posts-SIMULATED.csv` · `addEdge` · `plotHistogram` · `subgraph`
:::

```python
import csv
from collections import defaultdict
from itertools import combinations
reposts = defaultdict(list)
for r in csv.DictReader(open("posts-SIMULATED.csv")):
    if r["kind"] == "repost":
        reposts[r["parent_id"]].append((int(r["created_utc"]), r["author"]))
pairs = defaultdict(int)
for item in reposts.values():
    for (t1, a), (t2, b) in combinations(sorted(item), 2):
        if t2 - t1 <= 60 and a != b:
            pairs[tuple(sorted((a, b)))] += 1
makeFromCSV("accounts-SIMULATED.csv", id="handle")
for (a, b), w in pairs.items():
    addEdge(a, b, weight=w)
plotHistogram(weight)
subgraph(weight >= 3, "lockstep")
weakComponentClusters()
[(len(c), sorted(set(n.created[:7] for n in c))) for c in groupBy(component)] >> table(columns=["accounts", "created"])
ring = max(groupBy(component), key=len)
g.nodes.color = "170,170,170"
ring.color = red
weight >> width(0.5, 5)
g.edges.color = "120,120,120,80"
randomLayout()
frLayout()
noverlapLayout(margin=40)
labelBy(name, false)
ring.labelvisible = true
labelAdjustLayout(margin=8)
center()
```

![Accounts that reposted the same posts within a minute of each other at least three times: the ring (red) and a few pairs of fans (grey)](img/soc-lockstep.png)

**How it works.** For every post, the loop looks at each pair of accounts
that reposted it within 60 seconds of each other, and counts how often
each pair does so. Opening the accounts table on an empty graph makes a
node for every account. Each pair then becomes an edge whose `weight` is
that count. Most of the 996 pairs did it once, by chance, as fans of a
busy account do. The histogram has a gap: no pair between 5 and 16
times, then a block of 66 pairs at 17 to 31. Keeping the pairs that did
it three times or more leaves a few loose pairs of fans and one tight
group of 12 accounts, every pair of which reposted together 17 times or
more (any threshold from 5 to 16 keeps the group and drops the fans). All 12 were created in February 2026, weeks before the debate, and
their handles share one pattern (`bay_` and four digits). They are the
planted ring.

**Pitfalls.**

- **Lockstep is evidence, not proof.** Fans with notifications turned on
  repost a favorite account within seconds too. Here such pairs did it
  two to four times. Look for a gap like this one, and check the group
  against other signals (account age, handles, activity profile).
- **The window and the threshold are choices.** Try 30 seconds and 5
  minutes, and say which you used. Coordination over hours needs other
  methods.

**See also.** [*Investigations: Link people by what they share*](GUESS-for-investigations.html#link-people-by-what-they-share-intermediate).

## Busy, but never in a conversation [Intermediate]{.level}

**You want** a simple activity profile per account, to spot accounts that
amplify a lot but never talk with anyone.

```python
makeFromCSV("posts-SIMULATED.csv", source="author", target="parent_author", directed=true)
makeFromCSV("accounts-SIMULATED.csv", id="handle")
for f in ("reposts", "replies_out", "replies_in"):
    addNodeField(f, INTEGER, 0)
for e in g.edges:
    if e.kind == "repost": e.node1.reposts += 1
    if e.kind == "reply":
        e.node1.replies_out += 1
        e.node2.replies_in += 1
quiet = [n for n in g.nodes if n.reposts >= 10 and n.replies_out + n.replies_in == 0]
quiet >> table(reposts, created)
plotScatter(reposts, replies_in)
```

**How it works.** Three counts per account, from the edges: reposts made,
replies written and replies received. Fifteen accounts reposted ten
times or more yet never wrote a reply or got one. Twelve of them are the
ring from the lockstep recipe, created in February 2026. The other three are ordinary
accounts, years old, that simply read and repost. A profile flags
candidates; account age separates them here, and the lockstep network
confirms them.

**Pitfalls.** No single feature marks an automated account. Researchers
who built bot detectors found that each simple rule misfires on some
real people (Cresci 2020). Treat profiles as a way to order a review,
and never label an account from one signal.

# Content and network

## What does each camp say? [Intermediate]{.level}

**You want** the words and hashtags that set each community apart.

```python
makeFromCSV("posts-SIMULATED.csv", source="author", target="parent_author", directed=true)
subgraph(kind == "repost", "reposts")
leidenClusters()
import csv, re
from collections import Counter
community = {n.name: n.leiden_class for n in g.nodes}
words = {}
for r in csv.DictReader(open("posts-SIMULATED.csv")):
    if r["kind"] == "post":
        c = community[r["author"]]
        words.setdefault(c, Counter()).update(set(re.findall(r"#?[a-z]{4,}", r["text"].lower())))
total = sum(words.values(), Counter())
def distinctive(c, k=6):
    rest = total - words[c]
    return [w for w, n in sorted(words[c].items(), key=lambda x: -(x[1] + 1) / (rest[x[0]] + 1)) if n >= 5][:k]
[(c, distinctive(c)) for c in sorted(words)] >> table(columns=["community", "distinctive words"])
```

**How it works.** Each original post's words go to its author's
community. A word is distinctive for a community when it is common there
and rare everywhere else, so `distinctive` ranks words by their count in
the community divided by their count outside it (plus one, so a word
nobody else uses doesn't divide by zero), keeping words used at least five
times. The communities found from reposts alone, without reading a word,
say clearly different things: "climate action", "power" and
"energy" in the first; "protect", "industrial", "homes" and "view" in the
second; and in the third, "#baytruth", "sold", "share" and "deleted",
the ring's slogans. That is the check the
camps recipe asked for: the network groups match the content.

**Variations.** `wordCloud(text)` on any graph of posts shows the common
words interactively; hovering a word lights up the posts that use it.
For word networks within a camp, see [*Text: Build a word network*](GUESS-for-text.html#build-a-word-network-intermediate).

**Pitfalls.** Words count usage, not meaning. Both camps say "harbor": one
wants turbines in it, the other wants it left alone. Read a sample of the
posts behind any word before you report it.

# Case study

## Case study: a hashtag both sides use [Intermediate]{.level}

`#HarborWind` is the debate's shared hashtag. Both camps use it, so a
search for it looks like one conversation. Is it?

```python
import csv
tagged = {r["post_id"] for r in csv.DictReader(open("posts-SIMULATED.csv")) if "#HarborWind" in r["hashtags"].split(";")}
makeFromCSV("posts-SIMULATED.csv", source="author", target="parent_author", directed=true)
makeFromCSV("accounts-SIMULATED.csv", id="handle")
subgraph([e for e in g.edges if e.kind == "repost" and e.parent_id in tagged], "harborwind")
leidenClusters()
matchClusters(leiden_class, camp)
eiIndex(camp)
top = sortBy(pagerank)[-1]
got = list(top.getInEdges())
new = [e for e in got if e.node1.created >= "2026"]
top.name, len(got), len(new), len(set(e.node1 for e in new))
remove(created >= "2026");
highest(pagerank, 4) >> table(pagerank)
```

The tag is on 526 of the 895 original posts, from both camps. Their
reposts reach every account in the data, and they split along the camp
line just as all reposts do: three communities, one of 149 accounts that
are all `no` but one (the ring among them), one of 166 that are `yes` or
local, and a small mixed group of 21; the E-I index is −0.58. So the hashtag is shared and
the audiences aren't: each camp uses it to reach its own side, and only
the bridges and the local accounts pass along both.

The last lines ask who is loudest, and why. The most central account is a
`no` influencer, and 101 of the 460 reposts of its tagged posts come
from 12 accounts created in 2026, weeks before the debate began. Take
every account created in 2026 out and it is still the most central
account. The ring inflates a voice that was already the loudest; it
doesn't invent one. That is the kind of finding a report must state
carefully: coordination is real here, but it changes the volume of the
debate, not its shape.

The analysis supports a short report: the debate on `#HarborWind` is two
conversations that share a tag, connected by a handful of bridge
accounts and the local paper. About a fifth of the loudest account's
amplification is coordinated, and the evidence for that (lockstep
reposts, new accounts, no conversation) is in the recipes above, each
step reproducible from the export.

# Capstone

## Capstone: a narrative monitor [Advanced]{.level}

**The problem.** An analyst watching a debate wants to follow it day by
day, see who is driving it, check how far a given account's posts travel,
and flag accounts that act in concert. This recipe builds that monitor:

- a day slider shows the reposts and replies of one day;
- a drop-down picks a hashtag and highlights the accounts that use it;
- a checkbox outlines the coordinated accounts;
- a click on an account shows how far its posts spread and to whom;
- right-click items show an account's lockstep partners or flag it;
- the legend explains the camps, and the status bar counts flags.

```python
import csv
from collections import defaultdict
from itertools import combinations
rows = list(csv.DictReader(open("posts-SIMULATED.csv")))
makeFromCSV("posts-SIMULATED.csv", source="author", target="parent_author", directed=true)
makeFromCSV("accounts-SIMULATED.csv", id="handle")
addEdgeField("day", INTEGER, 0)
t0 = min(created_utc)
for e in g.edges: e.day = (e.created_utc - t0) // 86400 + 1
addNodeField("flag", VARCHAR, None)
camp >> color({"yes": "#2a9d8f", "no": "#e76f51", "none": "#8d99ae"})   # the same colors in every recipe
legendFor(camp)
forceAtlas2Layout()
g.edges.color = "120,120,120,30"
g.edges.width = 0.5

users = defaultdict(set)
for r in rows:
    for t in filter(None, r["hashtags"].split(";")):
        users[t].add(r["author"])
times = defaultdict(list)
for r in rows:
    if r["kind"] == "repost":
        times[r["parent_id"]].append((int(r["created_utc"]), r["author"]))
pairs = defaultdict(int)
for item in times.values():
    for (t1, a), (t2, b) in combinations(sorted(item), 2):
        if t2 - t1 <= 60 and a != b:
            pairs[tuple(sorted((a, b)))] += 1
partners = defaultdict(set)
for (a, b), w in pairs.items():
    if w >= 10:
        partners[a].add(b)
        partners[b].add(a)

def on_day(d):
    showTime(int(d), day, window=1)
    StatusBar.setStatus(f"day {int(d)}: {len([e for e in g.edges if e.visible])} reposts and replies; {len(flag == 'coordinated')} flagged")

def tag(t):
    g.nodes.labelvisible = false
    for n in g.nodes:
        n.size = 18 if n.name in users[t] else 6
    about.text = f"{t}: used by {len(users[t])} accounts"

def ring(on):
    for n in g.nodes:
        n.strokecolor = red if on and n.name in partners else n.color
        n.strokewidth = 4 if on and n.name in partners else 0.75

def reach(n):
    got = [e for e in n.getInEdges() if e.kind == "repost"]
    by = set(e.node1 for e in got)
    other = [m for m in by if m.camp not in (n.camp, "none")]
    g.nodes.labelvisible = false
    n.labelvisible = true
    about.text = (f"{n.name} ({n.camp}, since {n.created}): reposted {len(got)} times "
                  f"by {len(by)} accounts, {len(other)} from the other camp")
    center([n] + list(by))

def flag_it(n):
    n.flag = "coordinated"
    n.color = red
    on_day(slider.value)

about = Label("click an account")
slider = Slider(1, 14, 5, label="day", onChange=on_day)
ui.dock(Panel("Debate monitor", slider,
              Dropdown(sorted(users, key=lambda t: -len(users[t])), label="hashtag", onChange=tag),
              Checkbox("outline coordinated accounts", checked=true, onChange=ring), about, position="bottom"))
graphevents.clickNode = reach
item = NodeEditorPopup.addItem("Show lockstep partners")
item.menuEvent = lambda n: showOnly([n] + [g.nodes[m] for m in partners.get(n.name, ())])
item2 = NodeEditorPopup.addItem("Flag as coordinated")
item2.menuEvent = flag_it
on_day(5)
ring(true)
center()
```

![The monitor on day 5, the day the photo went viral, with the coordinated ring outlined](img/app-social.png)

**How it works.**

- **The data.** One graph holds every repost, reply and quote, each edge
  given the `day` it happened. Two lookups come from the export once:
  which accounts used each hashtag, and each account's lockstep partners
  (the lockstep recipe, at ten or more shared reposts within a minute).
- **The slider.** `showTime(d, day, window=1)` shows only the edges of day
  `d`, so dragging it replays the debate a day at a time. Day 5 is the
  viral photo's day.
- **The drop-down and checkbox.** The drop-down lists hashtags by how many
  accounts use them and enlarges those accounts; the checkbox outlines
  the ring in red.
- **Clicks and menus.** `graphevents.clickNode = reach` runs on every
  click: it counts the account's reposts, how many accounts made them,
  and how many of those are from the other camp, then centers the view on
  them. `NodeEditorPopup.addItem` adds the right-click items: one shows the
  account with its lockstep partners, the other flags it, and the status
  bar keeps the count.

**Variations.**

- Swap the click handler for the cascade tree of the account's biggest
  post (*Broadcast or viral?*), to show the shape of its spread.
- Add a second slider for the lockstep window, recomputing `partners`, to
  see how the ring holds up from 10 seconds to 10 minutes.
- `exportApp()` saves the monitor as a page a colleague can open with the
  same data and controls.
