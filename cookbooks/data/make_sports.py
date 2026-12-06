"""Data for the Sports cookbook, from the Wyscout soccer-logs of
L. Pappalardo et al., "A public data set of spatio-temporal match events in
soccer competitions", Scientific Data 6:236 (2019), CC BY 4.0, on figshare
(doi:10.6084/m9.figshare.c.4415000). Changes: passes extracted, receivers
inferred, names decoded, as described below.

    py/.venv/bin/python cookbooks/data/make_sports.py [folder]

downloads the files (about 80 MB; or reads them from folder, if they're there)
and writes:

france-passes.csv
    every accurate pass France made at the 2018 World Cup (7 matches, from the
    group to the final), one row per pass: game (1-7), opponent, stage, half,
    minute, possession, seq, Source (passer), Target (receiver), end, and
    x1, y1, x2, y2 (where the pass started and ended, metres on a 105 x 68
    pitch, attacking left to right, y from the top touchline).
    Wyscout doesn't record who received a pass: the receiver is the next
    France player on the ball within the same possession. A possession is a
    run of France events that no opponent event (other than a duel) or the
    end of a half interrupts; `seq` numbers its passes and `end` says how it
    ended: goal, shot or lost (lost also covers the ball going out, fouls and
    the final whistle).
france-players.csv
    the France players with events: Id (short name), name, role
    (Goalkeeper, Defender, Midfielder, Forward), games (matches with events),
    px, py (average position of their events, metres) and x, y (where GUESS
    draws them on pitch.svg, 10 px per metre).
premier-league-2017-18.csv
    the 380 results of the 2017/18 Premier League: matchday, home, away,
    home_goals, away_goals.
pitch.svg
    a 1050 x 680 pitch to put behind a passing network.
"""
import codecs
import csv
import json
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILES = {"players.json": 15073721, "teams.json": 15073697, "matches.zip": 14464622, "events.zip": 14464685}
FRANCE = 4418
STAGES = {4165363: "group", 4165364: "round of 16", 4165365: "quarter-final", 4165366: "semi-final", 4165368: "final"}
START = {"1H": 0, "2H": 45, "E1": 90, "E2": 105}


def fetch(folder):
    for name, fid in FILES.items():
        f = folder / name
        if not f.exists():
            print("downloading", name)
            urllib.request.urlretrieve(f"https://ndownloader.figshare.com/files/{fid}", f)
    with zipfile.ZipFile(folder / "matches.zip") as z:
        matches = json.loads(z.read("matches_World_Cup.json")) + json.loads(z.read("matches_England.json"))
    with zipfile.ZipFile(folder / "events.zip") as z:
        events = json.loads(z.read("events_World_Cup.json"))
    return (json.loads((folder / "players.json").read_text()), json.loads((folder / "teams.json").read_text()),
            matches, events)


def text(s):
    """Wyscout's names hold literal \\u escapes."""
    return codecs.decode(s, "unicode_escape") if "\\u" in s else s


def shot(e):
    return e["eventName"] == "Shot" or e["subEventName"] in ("Free kick shot", "Penalty")


def metres(p):
    return round(p["x"] * 1.05, 1), round(p["y"] * 0.68, 1)


def possessions(evs):
    """Cut a match's events into France's possessions."""
    chains, chain, period = [], [], None
    for e in evs:
        if e["matchPeriod"] != period or (e["teamId"] != FRANCE and e["eventName"] != "Duel"):
            if chain:
                chains.append(chain)
            chain, period = [], e["matchPeriod"]
        if e["teamId"] == FRANCE:
            chain.append(e)
    return chains + ([chain] if chain else [])


def passes(players, teams, matches, events):
    games = sorted((m for m in matches if str(FRANCE) in m["teamsData"]), key=lambda m: m["dateutc"])
    rows, seen, poss = [], {}, 0
    for k, m in enumerate(games, 1):
        opp = text(teams[next(int(t) for t in m["teamsData"] if int(t) != FRANCE)])
        evs = sorted((e for e in events if e["matchId"] == m["wyId"]),
                     key=lambda e: (START[e["matchPeriod"]], e["eventSec"]))
        for chain in possessions(evs):
            end = "lost"
            for e in chain:
                if shot(e):
                    end = "goal" if any(t["id"] == 101 for t in e["tags"]) else "shot"
            out = []
            for i, e in enumerate(chain):
                if e["playerId"] in players:
                    seen.setdefault(e["playerId"], []).append((k, e["positions"][0]))
                if e["eventName"] != "Pass" or not any(t["id"] == 1801 for t in e["tags"]):
                    continue
                nxt = next((x for x in chain[i + 1:] if x["playerId"] != e["playerId"]), None)
                if nxt is None or nxt["playerId"] not in players or e["playerId"] not in players:
                    continue
                out.append([k, opp, STAGES[m["roundId"]], {"1H": 1, "2H": 2}.get(e["matchPeriod"], 3),
                            int(START[e["matchPeriod"]] + e["eventSec"] // 60), 0, 0,
                            text(players[e["playerId"]]["shortName"]), text(players[nxt["playerId"]]["shortName"]),
                            end, *metres(e["positions"][0]), *metres(e["positions"][-1])])
            if out:
                poss += 1
                for s, r in enumerate(out, 1):
                    r[5], r[6] = poss, s
                rows.extend(out)
    return rows, seen


def league(teams, matches):
    rows = []
    for m in matches:
        if m["competitionId"] != 364:                 # the Premier League
            continue
        side = {d["side"]: (text(teams[int(t)]), d["score"]) for t, d in m["teamsData"].items()}
        rows.append([m["gameweek"], side["home"][0], side["away"][0], side["home"][1], side["away"][1]])
    return sorted(rows)


PITCH = """<svg xmlns="http://www.w3.org/2000/svg" width="1050" height="680" viewBox="0 0 1050 680">
<rect width="1050" height="680" fill="#6aa84f"/>
<g fill="none" stroke="#ffffff" stroke-width="3" opacity="0.85">
<rect x="2" y="2" width="1046" height="676"/>
<line x1="525" y1="2" x2="525" y2="678"/>
<circle cx="525" cy="340" r="91.5"/>
<rect x="2" y="138.5" width="165" height="403"/><rect x="883" y="138.5" width="165" height="403"/>
<rect x="2" y="248.5" width="55" height="183"/><rect x="993" y="248.5" width="55" height="183"/>
<path d="M 165 267 A 91.5 91.5 0 0 1 165 413"/><path d="M 885 267 A 91.5 91.5 0 0 0 885 413"/>
</g>
<g fill="#ffffff"><circle cx="525" cy="340" r="4"/><circle cx="110" cy="340" r="4"/><circle cx="940" cy="340" r="4"/></g>
</svg>
"""


def main(folder):
    pl, tm, matches, events = fetch(folder)
    players = {p["wyId"]: p for p in pl}
    teams = {t["wyId"]: t["name"] for t in tm}
    rows, seen = passes(players, teams, matches, events)
    with open(HERE / "france-passes.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["game", "opponent", "stage", "half", "minute", "possession", "seq", "Source", "Target", "end",
                    "x1", "y1", "x2", "y2"])
        w.writerows(rows)
    with open(HERE / "france-players.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["Id", "name", "role", "games", "px", "py", "x", "y"])
        for pid, ev in sorted(seen.items(), key=lambda kv: -len(kv[1])):
            p = players[pid]
            px = round(sum(s[1]["x"] for s in ev) / len(ev) * 1.05, 1)
            py = round(sum(s[1]["y"] for s in ev) / len(ev) * 0.68, 1)
            w.writerow([text(p["shortName"]), f"{text(p['firstName'])} {text(p['lastName'])}", p["role"]["name"],
                        len({s[0] for s in ev}), px, py, round(px * 10), round(py * 10)])
    with open(HERE / "premier-league-2017-18.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["matchday", "home", "away", "home_goals", "away_goals"])
        w.writerows(league(teams, matches))
    (HERE / "pitch.svg").write_text(PITCH)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        main(Path(sys.argv[1]))
    else:
        with tempfile.TemporaryDirectory() as d:
            main(Path(d))
