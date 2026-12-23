"""SIMULATED experience-sampling (ESM) data for the time-series network recipes
(seeded, so it's the same every time). Nobody filled these in: each person's
answers come from a known lag-1 vector autoregression, so recipes can check
what makeFromTimeSeries recovers. Never mistake this for real data.

    cd py && .venv/bin/python ../cookbooks/data/make_esm.py

Six 0-100 slider items, answered at each beep: cheerful, relaxed, sad,
anxious, stressed, tired. A day's first beep doesn't follow on from the night
before; about 8% of beeps were missed (blank answers, the beep number kept).

esm-person-SIMULATED.csv
    one person, 30 days x 7 beeps. Columns day, beep, then the items.
esm-panel-SIMULATED.csv
    60 people, 14 days x 5 beeps each. Columns id, day, beep, then the items.

Planted, beep to next beep (TEMPORAL, the same on average for everyone; in
the panel each person's effects vary around these with SD 0.05):
    each item on itself +0.30 (tired +0.40)
    stressed -> anxious +0.30      sad -> cheerful -0.25
    tired -> sad +0.25             stressed -> relaxed -0.25
At the same beep (CONTEMPORANEOUS partial correlations of the surprises):
    anxious-stressed +0.40  cheerful-sad -0.35  cheerful-relaxed +0.30
    relaxed-stressed -0.30  sad-tired +0.25
Between people in the panel (BETWEEN partial correlations of the person means,
a different pattern on purpose):
    sad-tired +0.45  cheerful-anxious -0.40  relaxed-stressed -0.35
Every other pair is zero at every level.
"""
import csv
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ITEMS = ["cheerful", "relaxed", "sad", "anxious", "stressed", "tired"]
C, R, S, A, ST, T = range(6)


def precision(pairs, p=6):
    """A unit-diagonal precision matrix with the given partial correlations."""
    K = np.eye(p)
    for (i, j), r in pairs.items():
        K[i, j] = K[j, i] = -r
    return K


BETA = np.diag([0.3, 0.3, 0.3, 0.3, 0.3, 0.4])          # BETA[from, to]
for (a, b), v in {(ST, A): 0.30, (S, C): -0.25, (T, S): 0.25, (ST, R): -0.25}.items():
    BETA[a, b] = v
CONTEMP = {(A, ST): 0.40, (C, S): -0.35, (C, R): 0.30, (R, ST): -0.30, (S, T): 0.25}
BETWEEN = {(S, T): 0.45, (C, A): -0.40, (R, ST): -0.35}


def simulate(rng, beta, mean, days, beeps):
    """One person's beeps: a fresh start each morning (40 unseen steps), then
    y_t = mean + (y_{t-1} - mean) @ beta + noise. Values on a 0-100 slider."""
    cov = np.linalg.inv(precision(CONTEMP))
    rows = []
    for d in range(1, days + 1):
        y = np.zeros(6)
        for _ in range(40):
            y = y @ beta + rng.multivariate_normal(np.zeros(6), cov)
        for b in range(1, beeps + 1):
            y = y @ beta + rng.multivariate_normal(np.zeros(6), cov)
            vals = np.clip(np.round(mean + 12 * y), 0, 100)
            missed = rng.random() < 0.08
            rows.append([d, b] + (["" for _ in ITEMS] if missed else [int(v) for v in vals]))
    return rows


def write(name, header, rows):
    with open(HERE / name, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)
    print(f"wrote {name}: {len(rows)} rows")


def main():
    rng = np.random.default_rng(2026)
    write("esm-person-SIMULATED.csv", ["day", "beep"] + ITEMS,
          simulate(rng, BETA, np.full(6, 50.0), days=30, beeps=7))
    means = 50 + 10 * rng.multivariate_normal(np.zeros(6), np.linalg.inv(precision(BETWEEN)), size=60)
    rows = []
    for k in range(60):
        beta = BETA + rng.normal(0, 0.05, (6, 6))
        assert max(abs(np.linalg.eigvals(beta))) < 1
        rows += [[f"p{k + 1:02d}"] + r for r in simulate(rng, beta, means[k], days=14, beeps=5)]
    write("esm-panel-SIMULATED.csv", ["id", "day", "beep"] + ITEMS, rows)


if __name__ == "__main__":
    main()
