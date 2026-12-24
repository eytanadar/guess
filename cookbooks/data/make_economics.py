"""Real datasets for the economic-networks cookbook, built from the authors'
replication packages and public statistics (downloaded by hand; see below).
Sources, citations and licenses are in cookbooks/data/README.md.

    cd py && .venv/bin/python -I ../cookbooks/data/make_economics.py [RAW] [name ...]

RAW is the folder holding the downloads (default below); names pick parts:
village, villages, eurozone, trade, journals, growth, io. The raw files are
not committed. Expected in RAW, as downloaded:

    diffusion.zip            Banerjee, Chandrasekhar, Duflo & Jackson, "The Diffusion of
                             Microfinance" data, version 4.0 (Harvard Dataverse)
    Elliott-Golub-Jackson-DataAndCode.zip      AER 2014 replication files
    Jackson_Nei_DataAndCode_NetworksMilitaryAlliances_PNAS_14Dec_2015.zip
    all.csv, summary.xls     Copic, Jackson & Kirman: web.stanford.edu/~jacksonm/
    JacksonRogers-Data.zip   Jackson & Rogers (AER 2007) data, web.stanford.edu/~jacksonm/
    AllTablesIO.zip          BEA input-output accounts, all tables:
                             https://apps.bea.gov/industry/iTables%20Static%20Files/AllTablesIO.zip

Every layout is GUESS's seeded default, so reruns give the same files.
"""
import csv
import io
import re
import struct
import sys
import zipfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "py"))
RAW = Path("/private/tmp/claude-503/s/521932576949/scratchpad/econdata")

VILLAGE = 19          # 204 households, take-up 21% (the 43 villages' mean is 18.5%), 98% in one component
MF_VILLAGES = [1, 2, 3, 4, 6, 9, 12, 15, 19, 20, 21, 23, 24, 25, 29, 31, 32, 33, 36, 39, 42, 43, 45, 46,
               47, 48, 50, 51, 52, 55, 57, 59, 60, 62, 64, 65, 67, 68, 70, 71, 72, 73, 75]
# merged relation -> the survey's household networks it combines
RELATIONS = {"borrowmoney": ["borrowmoney"], "lendmoney": ["lendmoney"],
             "kerorice": ["keroricego", "keroricecome"], "advice": ["giveadvice", "helpdecision"],
             "rel": ["rel"], "nonrel": ["nonrel"], "visit": ["visitgo", "visitcome"],
             "templecompany": ["templecompany"], "medic": ["medic"]}
TRADE_YEAR, TRADE_MIN = 2009, 10.0       # keep pairs trading at least $10 million a year
ALLIANCE_YEAR = 2000
IO_YEAR, IO_MIN = "2023", 500.0          # keep flows of at least $500 million


def session():
    from guess import Session
    return Session(lambda m: print(m.get("text", "")) if m.get("type") == "error" else None)


def save(s, out, what):
    s.run("frLayout()")
    assert s.run(f"exportGDF({str(HERE / out)!r})"), out
    print(f"  {out}: {len(s.graph.nodes)} {what[0]}, {len(s.graph.edges)} {what[1]}")


def fields(g, kind, spec):
    for name, t in spec.items():
        (g.addNodeField if kind == "node" else g.addEdgeField)(name, t, False if t == "BOOLEAN" else None)


# --- Karnataka villages -----------------------------------------------------

def _diffusion(raw):
    z = zipfile.ZipFile(raw / "diffusion.zip")
    base = "datav4.0/"

    def mat(path, delim=None):
        return np.loadtxt(io.TextIOWrapper(z.open(base + path)), delimiter=delim, ndmin=2)
    adj = lambda rel, v: mat(f"Data/1. Network Data/Adjacency Matrices/adj_{rel}_HH_vilno_{v}.csv", ",")  # noqa: E731
    net = "Matlab Replication/India Networks/"
    return adj, (lambda v: mat(f"{net}MF{v}.csv")[:, 0]), (lambda v: mat(f"{net}HHhasALeader{v}.csv")[:, 1]), \
        (lambda v: mat(f"{net}hhcovariates{v}.csv"))


def village(raw):
    adj, mf, leader, cov = _diffusion(raw)
    v = VILLAGE
    A = {r: sum(adj(x, v) for x in xs) > 0 for r, xs in RELATIONS.items()}
    allrel = adj("allVillageRelationships", v) > 0
    union = sum(A.values()) > 0
    assert (union == allrel).all() and (allrel == allrel.T).all()
    m, ld, c = mf(v), leader(v), cov(v)
    s = session()
    g = s.graph
    fields(g, "node", {"mf": "BOOLEAN", "leader": "BOOLEAN", "rooms": "INTEGER", "beds": "INTEGER",
                       "electricity": "VARCHAR", "latrine": "VARCHAR"})
    fields(g, "edge", {r: "BOOLEAN" for r in RELATIONS} | {"ties": "INTEGER"})
    n = len(m)
    assert len(ld) == len(c) == n == len(allrel)
    for i in range(n):       # hhcovariates: rooms, beds, electricity 1-3, latrine 1-3 (household_characteristics.dta's codes)
        g.addNode(f"h{i + 1}", label=str(i + 1), mf=bool(m[i]), leader=bool(ld[i]), rooms=int(c[i, 0]),
                  beds=int(c[i, 1]), electricity=["private", "government", "none"][int(c[i, 2]) - 1],
                  latrine=["owned", "common", "none"][int(c[i, 3]) - 1])
    for i, j in zip(*np.nonzero(np.triu(allrel, 1))):
        has = {r: bool(a[i, j]) for r, a in A.items()}
        g.addUndirectedEdge(f"h{i + 1}", f"h{j + 1}", ties=sum(has.values()), **has)
    save(s, f"village-{v}-households.gdf", ("households", "pairs"))


def villages(raw):
    """One row per microfinance village. Take-up is among households without a leader;
    leader centrality is the mean eigenvector centrality (unit length, in the largest component
    of the all-relations household network) of the households with a leader in that component. These
    match cross_sectional.dta's mf and eigenvector_centrality_leader (see README)."""
    adj, mf, leader, _ = _diffusion(raw)
    import networkx as nx
    rows = []
    for v in MF_VILLAGES:
        a = (adj("allVillageRelationships", v) > 0).astype(float)
        np.fill_diagonal(a, 0)
        m, ld = mf(v), leader(v)
        n = len(a)
        comp = sorted(max(nx.connected_components(nx.from_numpy_array(a)), key=len))
        ev = np.full(n, np.nan)
        ev[comp] = np.abs(np.linalg.eigh(a[np.ix_(comp, comp)])[1][:, -1])
        rows.append([v, n, int(a.sum() / 2), round(a.sum() / n, 3), len(comp), round(ld.mean(), 4),
                     round(m[ld == 0].mean(), 4), round(np.nanmean(ev[ld == 1]), 4)])
    with open(HERE / "villages-microfinance.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["village", "households", "edges", "mean_degree", "largest_component", "leader_share",
                    "takeup", "leader_eigenvector"])
        w.writerows(rows)
    print(f"  villages-microfinance.csv: {len(rows)} villages")


# --- Elliott, Golub & Jackson: European cross-holdings ---------------------

def eurozone(raw):
    m = zipfile.ZipFile(raw / "Elliott-Golub-Jackson-DataAndCode.zip").read("cascades_europe_aug_28_2014.m").decode()
    nums = lambda key: [float(x) for x in re.search(key + r"\s*=\s*(?:\.\.\.)?\s*\[([^\]]*)\]", m).group(1).replace(";", " ").split()]  # noqa: E731
    names = re.findall(r"'(\w+)'", re.search(r"names\s*=\s*\{([^}]*)\}", m).group(1))
    gdp08, gdp11 = nums("gdp_08"), nums("gdp_11")
    C = np.array(nums("C_raw_transposed")).reshape(len(names), len(names))   # C[i, j]: claims on i held by j's banks
    s = session()
    g = s.graph
    fields(g, "node", {"gdp2008": "DOUBLE", "gdp2011": "DOUBLE"})
    fields(g, "edge", {"claims": "DOUBLE"})
    for k, c in enumerate(names):
        g.addNode(c, label=c, gdp2008=gdp08[k], gdp2011=gdp11[k])
    for i, issuer in enumerate(names):
        for j, holder in enumerate(names):
            if C[i, j] > 0:
                g.addDirectedEdge(holder, issuer, claims=C[i, j], weight=C[i, j])
    save(s, "eurozone-claims-2011.gdf", ("countries", "holdings"))


# --- Jackson & Nei: trade and alliances ------------------------------------

def _jn(raw):
    z = zipfile.ZipFile(raw / "Jackson_Nei_DataAndCode_NetworksMilitaryAlliances_PNAS_14Dec_2015.zip")
    base = "Jackson_Nei_DataAndCode_NetworksMilitaryAlliances_PNAS_14Dec_2015/"
    return lambda f: csv.DictReader(io.TextIOWrapper(z.open(base + f), encoding="latin-1", newline=""))


def _states(rd, year):
    """COW system members in `year`: ccode -> (abbreviation, name)."""
    return {int(r["ccode"]): (r["stateabb"], r["statenme"]) for r in rd("states2011.csv")
            if int(r["styear"]) <= year <= int(r["endyear"])}


def _trade(rd, year):
    """{(c1, c2): total flow both ways, millions of current USD}; -9 (missing) one way counts as 0.
    Hong Kong (code 710.1, not a COW state) is left out."""
    out = {}
    for r in rd("dyadic_trade_3.0.csv"):
        if r["year"] == str(year) and r["ccode1"].isdigit() and r["ccode2"].isdigit():
            f = [x for x in (float(r["flow1"]), float(r["flow2"])) if x >= 0]
            if f:
                out[tuple(sorted((int(r["ccode1"]), int(r["ccode2"]))))] = sum(f)
    return out


def _nmc_pop(rd, year):
    return {int(r["ccode"]): int(r["tpop"]) for r in rd("NMC_v4_0.csv")
            if r.get("year") == str(year) and int(r["tpop"]) >= 0}


def _countries(g, states, pop):
    for c, (abb, name) in sorted(states.items()):
        g.addNode(abb, label=abb, ccode=c, country=name, population=pop.get(c))


def trade(raw):
    rd = _jn(raw)
    states = _states(rd, TRADE_YEAR)
    assert len({a for a, _ in states.values()}) == len(states)
    t = _trade(rd, TRADE_YEAR)
    pop = _nmc_pop(rd, 2007)                              # NMC v4.0 ends in 2007
    s = session()
    g = s.graph
    fields(g, "node", {"ccode": "INTEGER", "country": "VARCHAR", "population": "INTEGER"})
    fields(g, "edge", {"trade": "DOUBLE"})
    _countries(g, states, pop)
    for (a, b), v in sorted(t.items()):
        assert a in states and b in states, (a, b)
        if v >= TRADE_MIN:
            g.addUndirectedEdge(states[a][0], states[b][0], trade=v, weight=v)
    save(s, f"world-trade-{TRADE_YEAR}.gdf", ("countries", "trading pairs"))

    year = ALLIANCE_YEAR
    states = _states(rd, year)
    t = _trade(rd, year)
    pop = _nmc_pop(rd, year)
    kinds = ("defense", "offense", "neutral", "nonagg", "consul")
    s = session()
    g = s.graph
    fields(g, "node", {"ccode": "INTEGER", "country": "VARCHAR", "population": "INTEGER"})
    fields(g, "edge", {k: "BOOLEAN" for k in kinds} | {"traded": "BOOLEAN", "trade": "DOUBLE"})
    _countries(g, states, pop)
    for r in rd("atop3_0dy.csv"):
        if r["year"] == str(year) and r["atopally"] == "1":
            a, b = sorted((int(r["mem1"]), int(r["mem2"])))
            assert a in states and b in states, (a, b)
            v = t.get((a, b), 0.0)
            g.addUndirectedEdge(states[a][0], states[b][0], traded=v > 0, trade=v,
                                **{k: r[k] == "1" for k in kinds})
    save(s, f"alliances-{year}.gdf", ("countries", "allied pairs"))


# --- Copic, Jackson & Kirman: economics journals ----------------------------

FIXES = {"Brooking Papers": "Brookings Papers", "Comparitive": "Comparative",
         "Exploration of Economic History": "Explorations in Economic History"}


def journals(raw):
    M = [[int(x) for x in r] for r in csv.reader(open(raw / "all.csv", newline=""))]   # row cites column
    cells = read_xls(raw / "summary.xls")[0]
    rows = [r for r in range(1, 43)]
    assert len(M) == len(rows) and all(len(r) == len(M) for r in M)
    s = session()
    g = s.graph
    fields(g, "node", {"journal": "VARCHAR", "selfcites": "INTEGER", "articles2003": "INTEGER"})
    fields(g, "edge", {"citations": "INTEGER"})
    names = []
    for i, r in enumerate(rows):
        full = cells[r, 1].strip()
        assert sum(M[i]) - M[i][i] == cells[r, 2] and M[i][i] == cells[r, 4], full   # orientation check
        title, abbr = re.match(r"(.*) \((\w+)\)$", full).groups()
        for a, b in FIXES.items():
            title = title.replace(a, b)
        abbr = abbr + "2" if abbr in names else abbr        # the second CJE and JME, as the sheet does for JLE2 etc.
        names.append(abbr)
        g.addNode(abbr, label=abbr, journal=title, selfcites=M[i][i], articles2003=int(cells[r, 5]))
    for i, a in enumerate(names):
        for j, b in enumerate(names):
            if i != j and M[i][j] > 0:
                g.addDirectedEdge(a, b, citations=M[i][j], weight=M[i][j])
    save(s, "economics-journals.gdf", ("journals", "citing pairs"))


# --- Jackson & Rogers: degree distributions --------------------------------

JR_NAMES = {"Barabasi Albert WWW": "WWW", "Bearman et al Romance": "romance", "ham radio": "ham radio",
            "co-author": "co-author", "prison friendships": "prison", "small-world citations": "citations"}


def growth(raw):
    data = zipfile.ZipFile(raw / "JacksonRogers-Data.zip").read("JacksonRogers-data.xls")
    cells = read_xls(io.BytesIO(data))[0]
    rows = []
    for (r, c), head in sorted(cells.items()):
        if r == 0 and isinstance(head, str) and head.strip() not in ("degree", ""):
            name = JR_NAMES[re.sub(r"^degree\s+", "", head.strip())]
            d, c = (c, c + 1) if head.strip().startswith("degree") else (c - 1, c)   # degrees left of counts
            assert cells[1, d] == 0
            k = 1
            while (k, d) in cells:
                n = cells.get((k, c))
                if isinstance(n, float) and n > 0:
                    rows.append([name, int(cells[k, d]), int(n)])
                k += 1
    assert {r[0] for r in rows} == set(JR_NAMES.values())
    with open(HERE / "growth-degrees.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["network", "degree", "count"])
        w.writerows(rows)
    print(f"  growth-degrees.csv: {len(rows)} rows")


# --- BEA input-output -------------------------------------------------------

def inputoutput(raw):
    inner = zipfile.ZipFile(raw / "AllTablesIO.zip").read("IOUse_Before_Redefinitions_PRO_1997-2023_Summary.xlsx")
    c = read_xlsx_sheet(io.BytesIO(inner), IO_YEAR)
    assert c[3, 0] == IO_YEAR and "Before Redefinitions (Producers' Prices) - Summary" in c[0, 0]
    num = lambda x: x if isinstance(x, float) else 0.0          # noqa: E731  ("..." = suppressed or zero)
    col = {c[5, j]: j for j in range(2, 200) if isinstance(c.get((5, j)), str)}
    row = {c[r, 0]: r for r in range(7, 200) if isinstance(c.get((r, 0)), str)}
    lab = {c[r, 1]: r for r in range(7, 200) if c.get((r, 0)) is None and isinstance(c.get((r, 1)), str)}
    codes = [k for k in col if k in row]                          # the 71 industries
    assert len(codes) == 71
    out = {k: c[lab["Total Industry Output"], col[k]] for k in codes}
    s = session()
    g = s.graph
    fields(g, "node", {"code": "VARCHAR", "industry": "VARCHAR", "output": "DOUBLE", "valueadded": "DOUBLE",
                       "selfuse": "DOUBLE"})
    fields(g, "edge", {"flow": "DOUBLE", "share": "DOUBLE"})
    name = lambda k: k if k[0].isalpha() else "n" + k              # noqa: E731
    for k in codes:
        g.addNode(name(k), label=k, code=k, industry=c[row[k], 1], output=out[k],
                  valueadded=num(c[lab["Total Value Added"], col[k]]), selfuse=num(c[row[k], col[k]]))
    for a in codes:
        for b in codes:
            f = num(c.get((row[a], col[b])))
            if a != b and f >= IO_MIN:
                g.addDirectedEdge(name(a), name(b), flow=f, share=round(f / out[b], 6), weight=f)
    save(s, f"input-output-bea-{IO_YEAR}.gdf", ("industries", "flows"))


# --- spreadsheet readers (no openpyxl/xlrd in the venv) ---------------------

def read_xls(path):
    """Cells of an Excel 97-2003 (.xls, BIFF8) workbook: {sheet index: {(row, col): value}}.
    shortcut: numbers and shared strings only, no CONTINUE-split string tables or DIFAT;
    enough for the two small sheets here, use xlrd for anything bigger."""
    b = path.read() if hasattr(path, "read") else open(path, "rb").read()
    assert b[:8] == bytes.fromhex("D0CF11E0A1B11AE1"), "not an OLE2 file"
    ss = 1 << struct.unpack_from("<H", b, 30)[0]
    nfat, dir0 = struct.unpack_from("<II", b, 44)
    assert struct.unpack_from("<I", b, 72)[0] == 0, "DIFAT sectors not supported"
    sect = lambda i: b[512 + i * ss: 512 + (i + 1) * ss]           # noqa: E731
    fat = []
    for i in struct.unpack_from(f"<{nfat}I", b, 76):
        fat += struct.unpack(f"<{ss // 4}I", sect(i))

    def chain(i):
        out = b""
        while i < 0xFFFFFFFA:
            out += sect(i)
            i = fat[i]
        return out
    d, wb = chain(dir0), None
    for o in range(0, len(d), 128):
        n = struct.unpack_from("<H", d, o + 64)[0]
        if d[o:o + n - 2].decode("utf-16-le") in ("Workbook", "Book"):
            start, size = struct.unpack_from("<II", d, o + 116)
            assert size >= struct.unpack_from("<I", b, 56)[0], "workbook in the mini stream"
            wb = chain(start)[:size]
    sst, sheets, cur, p, prev = [], {}, None, 0, None
    while p + 4 <= len(wb):
        t, n = struct.unpack_from("<HH", wb, p)
        r = wb[p + 4: p + 4 + n]
        p += 4 + n
        if t == 0x0809 and struct.unpack_from("<H", r, 2)[0] == 0x10:      # a worksheet begins
            cur = sheets.setdefault(len(sheets), {})
        elif t == 0x003C:
            assert prev != 0x00FC, "continued string table not supported"
        elif t == 0x00FC:
            q = 8
            for _ in range(struct.unpack_from("<I", r, 4)[0]):
                nc, fl = struct.unpack_from("<HB", r, q)
                q += 3
                runs = ext = 0
                if fl & 8:
                    runs, q = struct.unpack_from("<H", r, q)[0], q + 2
                if fl & 4:
                    ext, q = struct.unpack_from("<I", r, q)[0], q + 4
                w = 2 if fl & 1 else 1
                sst.append(r[q:q + nc * w].decode("utf-16-le" if w == 2 else "latin-1"))
                q += nc * w + 4 * runs + ext
        elif cur is not None and t in (0x0203, 0x027E, 0x00BD, 0x00FD):
            row, col = struct.unpack_from("<HH", r)
            if t == 0x0203:
                cur[row, col] = struct.unpack_from("<d", r, 6)[0]
            elif t == 0x027E:
                cur[row, col] = _rk(struct.unpack_from("<I", r, 6)[0])
            elif t == 0x00BD:
                for j in range((n - 6) // 6):
                    cur[row, col + j] = _rk(struct.unpack_from("<I", r, 6 + 6 * j)[0])
            else:
                cur[row, col] = sst[struct.unpack_from("<I", r, 6)[0]]
        prev = t
    return sheets


def _rk(v):
    if v & 2:
        x = float((v >> 2) - (1 << 30) if v & 0x80000000 else v >> 2)
    else:
        x = struct.unpack("<d", struct.pack("<Q", (v & 0xFFFFFFFC) << 32))[0]
    return x / 100 if v & 1 else x


def read_xlsx_sheet(path, name):
    """Cells of one sheet of an .xlsx workbook: {(row, col): value}, 0-based."""
    import xml.etree.ElementTree as ET
    m = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    z = zipfile.ZipFile(path)
    rid = next(s.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
               for s in ET.fromstring(z.read("xl/workbook.xml")).iter(m + "sheet") if s.get("name") == name)
    target = next(r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels")) if r.get("Id") == rid)
    target = target.lstrip("/") if target.startswith("/") else "xl/" + target
    sst = []
    if "xl/sharedStrings.xml" in z.namelist():
        sst = ["".join(t.text or "" for t in si.iter(m + "t")) for si in ET.fromstring(z.read("xl/sharedStrings.xml"))]
    cells = {}
    for c in ET.fromstring(z.read(target)).iter(m + "c"):
        letters, row = re.match(r"([A-Z]+)(\d+)", c.get("r")).groups()
        j = 0
        for ch in letters:
            j = j * 26 + ord(ch) - 64
        t, v = c.get("t"), c.find(m + "v")
        if t == "inlineStr":
            val = "".join(x.text or "" for x in c.iter(m + "t"))
        elif v is None:
            continue
        else:
            val = sst[int(v.text)] if t == "s" else v.text if t in ("str", "e") else float(v.text)
        cells[int(row) - 1, j - 1] = val.strip() if isinstance(val, str) else val
    return cells


PARTS = {"village": village, "villages": villages, "eurozone": eurozone, "trade": trade,
         "journals": journals, "growth": growth, "io": inputoutput}

if __name__ == "__main__":
    args = sys.argv[1:]
    raw = Path(args.pop(0)) if args and args[0] not in PARTS else RAW
    for p in args or PARTS:
        PARTS[p](raw)
