"""Simulated group sightings of a dolphin population, for the ecology cookbook.

    python make_ecology.py      writes dolphin-sightings-SIMULATED.csv

One row per animal per sighting (sighting, day, animal), as field teams record
groups. Seeded and invented, never data. Planted, so recipes can be checked:
three communities (A, B, C: animals mostly join groups of their own), four
bonded pairs that are nearly always seen together (A03+A07, A10+A12, B02+B05,
C04+C09), and three gregarious animals (A01, B01, C01) that join far more
groups than others but prefer nobody in particular.
"""
import csv
import random

PAIRS = [("A03", "A07"), ("A10", "A12"), ("B02", "B05"), ("C04", "C09")]
SOCIAL = {"A01", "B01", "C01"}


def sightings(seed=7, groups=160):
    rng = random.Random(seed)
    sizes = {"A": 14, "B": 12, "C": 12}
    pods = {c: [f"{c}{i:02d}" for i in range(1, k + 1)] for c, k in sizes.items()}
    partner = {a: b for x, y in PAIRS for a, b in ((x, y), (y, x))}
    rows = []
    for s in range(1, groups + 1):
        home = rng.choice("AABBC")
        size = rng.randint(3, 7)
        members = set()
        while len(members) < size:
            pod = home if rng.random() < 0.85 else rng.choice("ABC")
            pool = pods[pod]
            # gregarious animals are three times as likely to be in any group
            weights = [3 if a in SOCIAL else 1 for a in pool]
            a = rng.choices(pool, weights)[0]
            members.add(a)
            if a in partner and rng.random() < 0.9:
                members.add(partner[a])
        day = 1 + (s - 1) // 4
        rows += [(f"S{s:03d}", day, a) for a in sorted(members)]
    return rows


def main():
    with open("dolphin-sightings-SIMULATED.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["sighting", "day", "animal"])
        w.writerows(sightings())


if __name__ == "__main__":
    main()
