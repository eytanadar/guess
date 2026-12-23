"""Fetch the PHQ-9 depression screener answers from NHANES 2017-2018 (needs the
network). NHANES is run by the US CDC's National Center for Health Statistics;
its public files are in the public domain.

    cd py && .venv/bin/python ../cookbooks/data/make_phq9.py

phq9-nhanes.csv   one row per adult who answered all nine items (0 = not at
                  all ... 3 = nearly every day over the last two weeks);
                  "refused" and "don't know" answers drop the person.
"""
import csv
import struct
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
URL = "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/DPQ_J.XPT"
ITEMS = {"DPQ010": "interest", "DPQ020": "depressed", "DPQ030": "sleep", "DPQ040": "tired",
         "DPQ050": "appetite", "DPQ060": "failure", "DPQ070": "concentration", "DPQ080": "motor",
         "DPQ090": "suicidal"}


def ibm(b):
    """An 8-byte IBM mainframe float (SAS transport files) as a Python float; None if missing."""
    if b[1:] == b"\0" * 7 and b[0] in (0x2E, 0x5F) or 0x41 <= b[0] <= 0x5A and b[1:] == b"\0" * 7:
        return None                                   # SAS missing values . ._ .A-.Z
    sign = -1 if b[0] & 0x80 else 1
    frac = int.from_bytes(b[1:], "big") / 2 ** 56
    return sign * frac * 16.0 ** ((b[0] & 0x7F) - 64)


def read_xpt(data):
    """Variables and rows of a one-member SAS XPORT v5 file."""
    i = data.index(b"HEADER RECORD*******NAMESTR HEADER RECORD!!!!!!!")
    nvars = int(data[i + 54:i + 58])
    i += 80
    names, lens = [], []
    for k in range(nvars):
        rec = data[i + 140 * k:i + 140 * (k + 1)]
        lens.append(struct.unpack(">h", rec[4:6])[0])
        names.append(rec[8:16].decode().strip())
    i = data.index(b"HEADER RECORD*******OBS     HEADER RECORD!!!!!!!") + 80
    width = sum(lens)
    rows = []
    while i + width <= len(data):
        rec, row, off = data[i:i + width], [], 0
        if rec.strip(b" ") == b"":
            break                                     # padding at the end
        for n in lens:
            row.append(ibm(rec[off:off + n].ljust(8, b"\0")))
            off += n
        rows.append(row)
        i += width
    return names, rows


def main():
    req = urllib.request.Request(URL, headers={"User-Agent": "guess-cookbook-data/1.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        names, rows = read_xpt(r.read())
    col = {n: k for k, n in enumerate(names)}
    keep = [[int(r[col["SEQN"]])] + [int(r[col[v]]) for v in ITEMS] for r in rows
            if all(r[col[v]] is not None and r[col[v]] <= 3 for v in ITEMS)]
    with open(HERE / "phq9-nhanes.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id"] + list(ITEMS.values()))
        w.writerows(keep)
    print(f"  phq9-nhanes.csv: {len(keep)} of {len(rows)} people")


if __name__ == "__main__":
    main()
