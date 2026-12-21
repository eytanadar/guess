"""SIMULATED data for the Social Media cookbook (seeded, so it's the same
every time). Two weeks of an invented platform's posts about an invented
town's plan for wind turbines in its harbor. The accounts, handles and posts
are made up; the structure planted in them (two camps, a few influencers and
bridges, a ring of coordinated accounts, one big cascade, one long thread) is
recorded in columns so the recipes can check what they find. Never mistake
this for real data.

    cd py && .venv/bin/python ../cookbooks/data/make_social.py

Writes accounts-SIMULATED.csv, follows-SIMULATED.csv and posts-SIMULATED.csv.
"""
import csv
import math
import random
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
START = int(datetime(2026, 3, 2, tzinfo=timezone.utc).timestamp())
DAYS = 14

ADJ = ("quiet brisk salty misty amber sandy windy rusty gentle stormy silver mossy foggy sunny "
       "tidal coastal pebble cedar maple copper hazel harbor drift lantern").split()
NOUN = ("heron gull otter kelp skiff dune tern buoy reef pier cove shoal lantern oyster puffin "
        "plover marsh cliff gale anchor wharf brine heather fern").split()

TAGS = {
    "yes": ["#WindNow", "#CleanHarbor", "#PowerPortvale", "#ClimateAction"],
    "no": ["#SaveTheBay", "#NoTurbines", "#ProtectOurView", "#FishersFirst"],
    "none": ["#CouncilVote", "#PortvaleNews"],
}
SHARED = ["#HarborWind", "#Portvale"]
CHATTER = ["#sunset", "#coffee", "#monday", "#photo"]

TEXT = {
    "yes": ["Cleaner power and local jobs. Easy call.",
            "The turbines would cut our power bills, read the study.",
            "Wind is the future of this harbor, and the future is cheap energy.",
            "Climate won't wait for perfect views. Build it.",
            "Fishing and turbines coexist fine in other ports.",
            "Proud our town might lead on clean energy.",
            "Jobs for young people who would otherwise leave Portvale.",
            "Energy made here, money kept here."],
    "no": ["The bay is not an industrial site. Protect the view.",
           "Birds, noise and the fishing grounds: nobody asked us.",
           "Tourism pays the bills here and turbines will drive visitors away.",
           "This plan was rushed through without the fishers.",
           "Who profits? Not the families who fish this bay.",
           "Save the bay. Ask the council why the survey was hidden.",
           "The noise study ignores the north shore homes.",
           "Our view, our harbor, our vote."],
    "none": ["Council meets Thursday to vote on the harbor turbine plan.",
             "What we know about the turbine survey so far.",
             "Public comment on the harbor plan is open until Friday.",
             "Both sides packed the hall tonight. Full story here.",
             "The vote is delayed one week, the mayor says.",
             "Explainer: where the turbines would go, and how big they are."],
}
REPLY = {
    "yes": ["Exactly this.", "Agreed, the numbers are clear.", "Well said, see you at the vote.",
            "The study backs you up.", "Jobs matter, thank you."],
    "no": ["Exactly, protect the bay.", "Nobody asked the fishers, agreed.", "This is the point.",
           "The view is why we live here.", "Thank you for saying it."],
    "cross": ["Have you actually read the study?", "That's not what the survey says.",
              "So the fishers just don't count?", "Your view is not worth the climate.",
              "Source?", "Nobody is against the birds, come on."],
    "none": ["Thanks for covering this.", "When is the next meeting?", "Good summary."],
}
BOT_TEXT = ["The bay is being sold. #BayTruth", "Share before it's deleted. #BayTruth",
            "They hid the survey. #BayTruth #SaveTheBay"]
VIRAL = "Photos from the north shore at dawn: what the turbines would look like from our porch."
THREAD = "Live: the council is debating the harbor turbine plan right now. Questions below."


def ts(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def daytime(rng):
    """A moment in the two weeks, busier in the day than at night."""
    while True:
        t = START + rng.random() * DAYS * 86400
        hour = (t - START) % 86400 / 3600
        if rng.random() < 0.25 + 0.75 * math.sin(math.pi * max(0, hour - 6) / 18) ** 2 * (hour > 6):
            return int(t)


def main():
    rng = random.Random(7)
    used = set()

    def handle(digits=False):
        while True:
            h = f"{rng.choice(ADJ)}_{rng.choice(NOUN)}"
            if digits:
                h = f"bay_{rng.choice(NOUN)}_{rng.randint(1000, 9999)}"
            elif rng.random() < 0.3:
                h += f"_{rng.randint(1, 99)}"
            if h not in used:
                used.add(h)
                return h

    accounts = []

    def account(camp, role, followers, created, name=None, bio=""):
        a = dict(handle=name or handle(role == "bot"), camp=camp, role=role, followers=followers,
                 created=created, bio=bio)
        used.add(a["handle"])
        accounts.append(a)
        return a

    for name, bio in (("portvale_ledger", "Local news for Portvale."),
                      ("portvale_council", "Official account of Portvale Town Council."),
                      ("harbor_radio", "Community radio, 98.1."),
                      ("tidewater_cafe", "Coffee on the wharf."),
                      ("north_shore_assoc", "Residents of the north shore.")):
        account("none", "local", rng.randint(900, 3000), "2019-05-01", name, bio)
    for _ in range(25):
        account("none", "regular", rng.randint(20, 300), f"20{rng.randint(18, 25)}-0{rng.randint(1, 9)}-15")
    for camp in ("yes", "no"):
        for _ in range(4):
            account(camp, "influencer", rng.randint(2000, 9000), f"20{rng.randint(16, 21)}-0{rng.randint(1, 9)}-10")
        for _ in range(3):
            account(camp, "bridge", rng.randint(150, 600), f"20{rng.randint(17, 23)}-0{rng.randint(1, 9)}-20")
        for _ in range(140):
            account(camp, "regular", int(rng.paretovariate(1.6) * 40), f"20{rng.randint(15, 25)}-{rng.randint(10, 12)}-05")
    for _ in range(12):
        account("no", "bot", rng.randint(0, 25), f"2026-02-{rng.randint(10, 26)}")
    by = {a["handle"]: a for a in accounts}
    camp_of = lambda h: by[h]["camp"]
    members = {c: [a["handle"] for a in accounts if a["camp"] == c and a["role"] != "bot"] for c in ("yes", "no", "none")}
    bots = [a["handle"] for a in accounts if a["role"] == "bot"]
    influencers = {c: [a["handle"] for a in accounts if a["camp"] == c and a["role"] == "influencer"] for c in ("yes", "no")}
    bridges = [a["handle"] for a in accounts if a["role"] == "bridge"]
    locals_ = [a["handle"] for a in accounts if a["role"] == "local"]

    def weight(h):
        return math.sqrt(by[h]["followers"] + 10)

    def pick(pool, k=1, exclude=()):
        pool = [h for h in dict.fromkeys(pool) if h not in exclude]
        ws = [weight(h) for h in pool]
        out = set()
        while len(out) < min(k, len(pool)):
            out.add(rng.choices(pool, ws)[0])
        return sorted(out)

    # follows: mostly inside one's camp, towards the prominent; bridges and locals both ways
    follows = set()
    for a in accounts:
        h, c = a["handle"], a["camp"]
        if a["role"] == "bot":
            targets = bots + influencers["no"] + pick(members["no"], 10)
        else:
            n = rng.randint(8, 25)
            own = members[c] if c != "none" else members["yes"] + members["no"]
            other = members["no" if c == "yes" else "yes"] if c != "none" else []
            k_other = n // 3 if a["role"] == "bridge" else (1 if rng.random() < 0.3 else 0)
            targets = pick(own, n) + pick(other, k_other) + pick(locals_, 2) + pick(bridges, 1)
        for t in targets:
            if t != h:
                follows.add((h, t))

    posts = []

    def post(author, t, kind, text, tags=(), parent=None, via="", mentions=(), planted=""):
        p = dict(post_id=f"p{len(posts) + 1:05d}", created_at=ts(t), created_utc=t, author=author, kind=kind,
                 parent_id=parent["post_id"] if parent else "", parent_author=parent["author"] if parent else "",
                 root_id=(parent["root_id"] if parent else ""), via=via, mentions=";".join(mentions),
                 hashtags=";".join(dict.fromkeys(tags)), text=text, planted=planted)
        if not parent:
            p["root_id"] = p["post_id"]
        posts.append(p)
        return p

    def tags_for(c):
        out = []
        if rng.random() < 0.55:
            out.append(SHARED[0])
        if rng.random() < 0.2:
            out.append(SHARED[1])
        out += rng.sample(TAGS[c], rng.choice((0, 1, 1, 2)))
        if rng.random() < 0.08:
            out.append(rng.choice(CHATTER))
        return out or [SHARED[0]]

    def original(h, t=None, text=None, planted=""):
        c = camp_of(h)
        voice = c if c != "none" else "none"
        mentions = pick(locals_, 1) if rng.random() < 0.15 else []
        body = text or rng.choice(TEXT[voice])
        body += "".join(f" @{m}" for m in mentions)
        tg = tags_for(c)
        return post(h, t or daytime(rng), "post", body + " " + " ".join(tg), tg, mentions=mentions, planted=planted)

    # original posts
    rate = {"local": 14, "influencer": 16, "bridge": 6, "regular": 2.5}
    originals = []
    for a in accounts:
        if a["role"] == "bot":
            continue
        for _ in range(max(0, int(rng.gauss(rate[a["role"]], rate[a["role"]] / 3)))):
            originals.append(original(a["handle"]))

    def reposters(p, n):
        """Who reposts: the author's own camp, nearly always; anyone for locals and bridges."""
        c = camp_of(p["author"])
        if c == "none" or by[p["author"]]["role"] == "bridge":
            pool = members["yes"] + members["no"] + members["none"]
        else:
            pool = members[c] + (members["none"] if rng.random() < 0.3 else [])
            if rng.random() < 0.05:
                pool = pool + members["no" if c == "yes" else "yes"][:10]
        return pick(pool + bridges, n, exclude={p["author"]})

    def spread(p, n, mean_delay, planted="", depth_bias=0.3):
        """n reposts of p, each seen from the author or an earlier reposter (via)."""
        done = [(p["author"], p["created_utc"])]
        for h in sorted(reposters(p, n), key=lambda _: rng.random()):
            src, t0 = rng.choice(done[-20:]) if rng.random() < depth_bias else done[0]
            t = int(max(t0, done[-1][1] if rng.random() < 0.5 else t0) + rng.expovariate(1 / mean_delay)) + 5
            if t >= START + DAYS * 86400:
                continue
            post(h, t, "repost", "", parent=p, via=src if src != p["author"] else "", planted=planted)
            done.append((h, t))
        return done

    def converse(p, n, mean_delay, planted=""):
        """n replies to p, some nested, some answered by the person replied to."""
        thread = [p]
        c0 = camp_of(p["author"])
        for _ in range(n):
            target = rng.choice(thread[-8:]) if rng.random() < 0.4 else p
            tc = camp_of(target["author"])
            cross = tc != "none" and rng.random() < (0.45 if by[target["author"]]["role"] in ("influencer", "local") else 0.2)
            if tc == "none":
                pool = members["yes"] + members["no"] + members["none"]
            else:
                pool = members["no" if tc == "yes" else "yes"] if cross else members[tc]
            h = pick(pool, 1, exclude={target["author"]})[0]
            hc = camp_of(h)
            voice = "cross" if (hc != tc and "none" not in (hc, tc)) else (hc if hc != "none" else "none")
            t = int(target["created_utc"] + rng.expovariate(1 / mean_delay)) + 20
            if t >= START + DAYS * 86400:
                continue
            r = post(h, t, "reply", rng.choice(REPLY[voice]), parent=target, planted=planted)
            thread.append(r)
            # the person replied to often answers someone on their side, rarely the other side
            if rng.random() < (0.12 if voice == "cross" else 0.45 if by[target["author"]]["role"] != "influencer" else 0.15):
                back = rng.choice(REPLY["cross"] if voice == "cross" else REPLY[tc if tc != "none" else "none"])
                ta = int(t + rng.expovariate(1 / 1800)) + 20
                if ta < START + DAYS * 86400:
                    thread.append(post(target["author"], ta, "reply", back, parent=r, planted=planted))
        return thread

    for p in list(originals):
        role = by[p["author"]]["role"]
        n_rep = {"influencer": 8, "local": 6, "bridge": 3, "regular": 0.8}[role]
        n_rp = {"influencer": 20, "local": 8, "bridge": 5, "regular": 1.2}[role]
        spread(p, max(0, int(rng.expovariate(1 / n_rp))), 3 * 3600)
        if rng.random() < 0.08:
            c = camp_of(p["author"])     # quotes: mostly the other side, answering in public
            side = c if c == "none" or rng.random() < 0.4 else ("no" if c == "yes" else "yes")
            other = rng.choice(members[side])
            post(other, int(p["created_utc"] + rng.expovariate(1 / 7200)) + 30, "quote", rng.choice(TEXT[camp_of(other)]) + " " + SHARED[0], [SHARED[0]], parent=p)
        converse(p, max(0, int(rng.expovariate(1 / n_rep))), 2400)

    # planted: the long thread under a live post by the local paper
    live = original("portvale_ledger", START + 9 * 86400 + 18 * 3600, THREAD, planted="long_thread")
    converse(live, 70, 900, planted="long_thread")
    spread(live, 20, 3600)

    # planted: the big cascade, a regular "no" account's photo post, passed on in chains
    small = [h for h in members["no"] if by[h]["role"] == "regular" and by[h]["followers"] < 60]
    seed = rng.choice(small)
    viral = original(seed, START + 4 * 86400 + 7 * 3600, VIRAL, planted="big_cascade")
    pool_all = members["yes"] + members["no"] + members["none"] + bridges
    # one prominent "no" account picks it up early: the jump to a big audience
    jump = influencers["no"][0]
    post(jump, viral["created_utc"] + 1500, "repost", "", parent=viral, via="", planted="big_cascade")
    reached = {seed, jump}
    frontier = [(seed, viral["created_utc"], 0), (jump, viral["created_utc"] + 1500, 1)]
    while frontier and len(reached) < 260:
        src, t0, d = frontier.pop(0)
        k = 1 + int(rng.expovariate(1 / (6 if by[src]["role"] in ("influencer", "local") else 2.2)))
        if src == seed:
            k = 4
        for h in pick(pool_all, k, exclude=reached):
            t = int(t0 + rng.expovariate(1 / 2400)) + 30
            reached.add(h)
            post(h, t, "repost", "", parent=viral, via="" if src == seed else src, planted="big_cascade")
            frontier.append((h, t, d + 1))
        frontier.sort(key=lambda x: x[1])
    converse(viral, 25, 3600)

    # planted: the bot ring reposts one amplified account within seconds of each other
    target = influencers["no"][1]
    amplified = [p for p in originals if p["author"] == target][:14] + \
                [p for p in originals if p["author"] in small[:6]][:6]
    for p in amplified:
        t = p["created_utc"] + rng.randint(40, 600)
        for b in rng.sample(bots, rng.randint(9, 12)):
            t += rng.randint(1, 8)
            post(b, t, "repost", "", parent=p, planted="bot_ring")
    for b in bots:
        for _ in range(rng.randint(1, 3)):
            tg = ["#BayTruth", "#SaveTheBay"] if rng.random() < 0.5 else ["#BayTruth"]
            p = post(b, daytime(rng), "post", rng.choice(BOT_TEXT), tg, planted="bot_ring")
            t = p["created_utc"]
            for o in rng.sample(bots, 8):
                if o != b:
                    t += rng.randint(2, 9)
                    post(o, t, "repost", "", parent=p, planted="bot_ring")
    # organic fast fans: a few real accounts repost the big "no" influencers within a minute, now and then
    fans = pick(members["no"], 15)
    for p in originals:
        if p["author"] in influencers["no"] and rng.random() < 0.5:
            t = p["created_utc"] + rng.randint(15, 90)
            for f in rng.sample(fans, 3):
                t += rng.randint(3, 40)
                post(f, t, "repost", "", parent=p)

    posts.sort(key=lambda p: (p["created_utc"], p["post_id"]))
    ids = {p["post_id"]: f"p{i + 1:05d}" for i, p in enumerate(posts)}
    for p in posts:
        for k in ("post_id", "parent_id", "root_id"):
            if p[k]:
                p[k] = ids[p[k]]

    with open(HERE / "accounts-SIMULATED.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["handle", "created", "followers", "bio", "camp", "role"])
        for a in accounts:
            w.writerow([a["handle"], a["created"], a["followers"], a["bio"], a["camp"], a["role"]])
    with open(HERE / "follows-SIMULATED.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["follower", "followed"])
        w.writerows(sorted(follows))
    cols = ["post_id", "created_at", "created_utc", "author", "kind", "parent_id", "parent_author", "root_id",
            "via", "mentions", "hashtags", "text", "planted"]
    with open(HERE / "posts-SIMULATED.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, cols)
        w.writeheader()
        w.writerows(posts)
    kinds = {}
    for p in posts:
        kinds[p["kind"]] = kinds.get(p["kind"], 0) + 1
    print(f"{len(accounts)} accounts, {len(follows)} follows, {len(posts)} posts {kinds}")


if __name__ == "__main__":
    main()
