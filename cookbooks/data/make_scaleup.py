"""SIMULATED data for the network scale-up recipe (seeded, so it's the same
every time). The city and its people are invented; the setup follows the
"how many X do you know?" surveys of Killworth, Bernard and McCarty, but never
mistake this for real data.

    cd py && .venv/bin/python ../cookbooks/data/make_scaleup.py

scaleup-SIMULATED.csv
    400 respondents in a city of N = 1,000,000. Columns: respondent, then how
    many people they know in each group: michael (4,800 people in the city),
    nurses (9,500), postal_workers (2,200), twins (21,000), new_mothers
    (12,000), teachers (14,000), and injects_drugs (planted true size 6,000;
    respondents know only 70% of the members they know are in it, so
    visibility is 0.7). true_netsize is each respondent's planted network size,
    drawn log-normally (median 550). Answers are Poisson draws with mean
    true_netsize * group size / N; teachers and injects_drugs have extra
    respondent-to-respondent spread (a gamma multiplier, shape 1.5), as if
    some people moved in those circles and others did not.
"""
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
N = 1_000_000
KNOWN = {"michael": 4800, "nurses": 9500, "postal_workers": 2200, "twins": 21000,
         "new_mothers": 12000, "teachers": 14000}
HIDDEN, HIDDEN_SIZE, VISIBILITY = "injects_drugs", 6000, 0.7
CLUSTERED = {"teachers", HIDDEN}


def main():
    rng = np.random.default_rng(23)
    n = 400
    d = np.exp(rng.normal(np.log(550), 0.6, n))
    cols = {}
    for g, size in list(KNOWN.items()) + [(HIDDEN, HIDDEN_SIZE * VISIBILITY)]:
        lam = d * size / N
        if g in CLUSTERED:
            lam = lam * rng.gamma(1.5, 1 / 1.5, n)
        cols[g] = rng.poisson(lam)
    out = HERE / "scaleup-SIMULATED.csv"
    with open(out, "w") as fh:
        fh.write(",".join(["respondent", *cols, "true_netsize"]) + "\n")
        for i in range(n):
            fh.write(",".join([f"r{i + 1:03d}", *(str(cols[g][i]) for g in cols), str(int(round(d[i])))]) + "\n")
    print(f"  {out.name}: {n} respondents, mean true network size {d.mean():.0f}")


if __name__ == "__main__":
    main()
