"""Data for the Organizations cookbook.

Real data (`real()`), from the R package manynet (github.com/stocnet/manynet,
MIT license, pinned below), converted with base R's Rscript (no R packages):

    org-hightech.gdf, org-hightech-perceptions.csv
        Krackhardt (1987) "Cognitive social structures", Social Networks 9:
        21 managers of a high-tech firm; advice, friendship and reports-to.
        The GDF holds each manager's report of their own ties; the CSV holds
        every manager's report of every pair (the cognitive social structure).
    org-lawfirm.gdf
        Lazega (2001) The Collegial Phenomenon: advice, friendship and
        cowork among the 71 attorneys of a New England corporate law firm.

SIMULATED data (`build()`, seeded, so it's the same every time):
org-company-SIMULATED.gdf, a company of 55 invented people with tasks,
knowledge and resources, and org-company-training-SIMULATED.csv. Planted in
the company, and recorded in the node field `planted` so recipes can check
they find them:

    figurehead       the Sales head, whom almost no one asks for advice
    informal leader  a long-serving Sales rep everyone in Sales asks instead
    hidden broker    an Operations staff member who carries nearly all advice
                     between Engineering and the rest of the company
    key person       the only person who knows test automation and holds the
                     test lab, both needed by testing
    overloaded       an Operations manager on five tasks
    unlinked pair    two people (Sales, Operations) on the same task, knowing
                     the same things, with no tie of any kind

Engineering is planted as a silo: its people rarely ask anyone outside.

    cd py && .venv/bin/python ../cookbooks/data/make_organizations.py          # both
    cd py && .venv/bin/python ../cookbooks/data/make_organizations.py real     # just the real data
"""
import csv
import random
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "py"))

# dept: (head, managers, staff)
DEPTS = {
    "Engineering": ("Priya", ["Tomas", "Hana"], "Arjun Bea Cyrus Dana Elif Felix Greta Ivo Jun Kofi Lena Noor Oren".split()),
    "Sales": ("Victor", ["Rosa", "Sami"], "Ada Basil Celia Dev Esme Finn Gil Hugo Iris".split()),
    "Operations": ("Lucia", ["Marco", "Nadia"], "Omar Pia Quinn Ravi Sofia Theo Uma Wren Yusuf".split()),
    "Finance": ("Grace", ["Henrik"], "Ines Jonas Kira Leo Mila".split()),
    "People": ("Zara", ["Amir"], "Bo Cleo Dmitri Eva Faye".split()),
}
SURNAMES = ("Ashdown Brightwell Carrow Dunmere Elsworth Fairleigh Garrick Holloway Ilsley Jarrow Kelling "
            "Lockwood Marchetti Northcott Ormsby Penrose Quillan Redfern Stanhope Thorne Underhill Vossberg "
            "Whitlock Yardley Zeller Abernethy Blackwood Cresswell Dalgety Everard Fenwick Galloway Hartigan "
            "Ingleby Jessop Kinsella Lyndhurst Merriman Nettleton Oakhurst Pemberton Radcliffe Selwyn "
            "Tregarthen Upshaw Varga Wexford Yelland Ziegler Amberley Brookfield Castell Dorrington Elmhurst "
            "Fothergill").split()
KNOW = {"circuit_design": "circuit design", "embedded_c": "embedded C", "test_automation": "test automation",
        "quality_standards": "quality standards", "product_line": "product line", "supply_chain": "supply chain",
        "erp": "ERP system", "crm": "CRM", "customer_accounts": "customer accounts", "contracts": "contracts",
        "accounting": "accounting", "forecasting": "forecasting", "recruiting": "recruiting",
        "payroll_rules": "payroll rules"}
RES = {"test_lab": "test lab", "production_line": "production line", "erp_admin": "ERP admin login",
       "crm_licence": "CRM licence", "budget": "budget authority", "hr_system": "HR system"}
TASKS = {  # task: (label, knowledge needed, resource needed)
    "design": ("product design", ["circuit_design", "product_line"], "budget"),
    "firmware": ("firmware build", ["embedded_c", "circuit_design"], "test_lab"),
    "testing": ("testing", ["test_automation", "quality_standards", "embedded_c"], "test_lab"),
    "production": ("production run", ["supply_chain", "quality_standards", "erp"], "production_line"),
    "fulfilment": ("order fulfilment", ["supply_chain", "erp", "customer_accounts"], "erp_admin"),
    "onboarding": ("customer onboarding", ["customer_accounts", "product_line", "crm"], "crm_licence"),
    "forecast": ("sales forecast", ["forecasting", "crm", "accounting"], "erp_admin"),
    "pricing": ("pricing", ["product_line", "accounting", "contracts"], "budget"),
    "payroll": ("payroll", ["payroll_rules", "accounting"], "hr_system"),
    "hiring": ("hiring", ["recruiting", "contracts"], "hr_system"),
}
PRECEDES = [("design", "firmware"), ("firmware", "testing"), ("testing", "production"),
            ("production", "fulfilment"), ("fulfilment", "onboarding"), ("forecast", "pricing"),
            ("forecast", "production"), ("hiring", "payroll")]
POOL = {  # knowledge, resources and tasks of each department's people
    "Engineering": (["circuit_design", "embedded_c", "quality_standards", "product_line"], [], ["design", "firmware", "testing"]),
    "Sales": (["crm", "customer_accounts", "product_line", "contracts"], ["crm_licence"], ["onboarding", "pricing", "forecast"]),
    "Operations": (["supply_chain", "erp", "quality_standards", "customer_accounts"], ["production_line", "erp_admin"], ["production", "fulfilment", "onboarding"]),
    "Finance": (["accounting", "forecasting", "erp", "contracts"], ["erp_admin", "budget"], ["forecast", "pricing", "payroll"]),
    "People": (["recruiting", "payroll_rules", "contracts"], ["hr_system"], ["hiring", "payroll"]),
}
PLANTED = {"Victor": "figurehead", "Esme": "informal leader", "Wren": "hidden broker", "Noor": "key person",
           "Marco": "overloaded", "Basil": "unlinked pair", "Quinn": "unlinked pair"}


def build(rng):
    from guess import Session
    s = Session(lambda m: print(m.get("text", "")) if m.get("type") == "error" else None)
    g = s.graph
    s.run("addNodeField('nodeclass', VARCHAR, None); addNodeField('dept', VARCHAR, None); "
          "addNodeField('title', VARCHAR, None); addNodeField('level', INTEGER, 0); "
          "addNodeField('tenure', INTEGER, 0); addNodeField('planted', VARCHAR, None); "
          "addEdgeField('relation', VARCHAR, None)")
    surnames = rng.sample(SURNAMES, 55)
    people, boss = [], {}

    def person(name, dept, level, title):
        n = g.addNode(name)
        n.label, n.nodeclass, n.dept, n.level, n.title = f"{name} {surnames[len(people)]}", "agent", dept, level, title
        n.tenure = {1: 12, 2: rng.randint(6, 15), 3: rng.randint(4, 12)}.get(level, rng.randint(1, 8))
        n.planted = PLANTED.get(name)
        people.append(n)
        return n

    ceo = person("Morgan", "Executive", 1, "chief executive")
    heads, members = {}, {}
    for d, (h, ms, staff) in DEPTS.items():
        heads[d] = person(h, d, 2, f"head of {d.lower()}")
        boss[heads[d]] = ceo
        mgrs = [person(m, d, 3, "manager") for m in ms]
        for m in mgrs:
            boss[m] = heads[d]
        st = [person(x, d, 4, "staff") for x in staff]
        for i, x in enumerate(st):
            boss[x] = mgrs[i % len(mgrs)]
        members[d] = [heads[d]] + mgrs + st
    by = {n.name: n for n in people}
    by["Esme"].tenure, by["Wren"].tenure, by["Victor"].tenure = 15, 9, 2

    def tie(a, b, rel, directed=True):
        if a is b:
            return
        if any(e._n2 is b and g.edge_schema["relation"].get(e) == rel for e in a._inc.values() if e._n1 is a) or \
                (not directed and any(e._n1 is b and g.edge_schema["relation"].get(e) == rel for e in a._inc.values())):
            return
        e = (g.addDirectedEdge if directed else g.addUndirectedEdge)(a, b)
        e.relation = rel

    for x, b in boss.items():
        tie(x, b, "reports_to")
    # advice: asker -> advisor
    eng = members["Engineering"]
    rest = [n for n in people if n.dept != "Engineering" and n is not ceo]
    wren, victor, esme = by["Wren"], by["Victor"], by["Esme"]
    for d, ms in members.items():
        for x in ms:
            others = [m for m in ms if m is not x and m is not victor]
            w = [m.tenure + (3 if m.level == 3 else 0) + (80 if m is esme else 0) for m in others]
            for _ in range(rng.randint(2, 4)):
                tie(x, rng.choices(others, w)[0], "advice")
            b = boss[x]
            if rng.random() < (0.15 if b is victor else 0.6):
                tie(x, b, "advice")
            if d == "Engineering" or x is wren:
                continue
            if rng.random() < 0.2:                      # cross-department, outside Engineering
                pool = [m for m in rest if m.dept != d and m is not victor]
                tie(x, rng.choices(pool, [m.tenure for m in pool])[0], "advice")
            if d in ("Sales", "Operations", "Finance") and rng.random() < 0.3:
                tie(x, wren, "advice")                  # product questions go to Wren
    for x in rng.sample(eng[3:], 6):
        tie(x, wren, "advice")
    for x in rng.sample(eng[3:], 4):
        tie(wren, x, "advice")
    tie(rng.choice(eng[3:]), rng.choice(members["Operations"][1:3]), "advice")   # the one other crossing
    hs = list(heads.values())
    for h in hs:
        tie(h, ceo, "advice")
        tie(ceo, h, "advice") if rng.random() < 0.5 else None
        for h2 in hs:
            if h2 is not h and h2 is not victor and rng.random() < 0.25:
                tie(h, h2, "advice")
    # friendship, undirected
    for i, a in enumerate(people):
        for b in people[i + 1:]:
            p = 0.12 if a.dept == b.dept else 0.012
            if rng.random() < p:
                tie(a, b, "friendship", directed=False)
    for x in rng.sample(eng[3:], 3):
        tie(wren, x, "friendship", directed=False)

    # the meta-network: knowledge, resources, tasks
    def thing(name, label, cls):
        n = g.addNode(name)
        n.label, n.nodeclass = label, cls
        return n
    K = {k: thing(k, v, "knowledge") for k, v in KNOW.items()}
    R = {k: thing(k, v, "resource") for k, v in RES.items()}
    T = {k: thing(k, v[0], "task") for k, v in TASKS.items()}

    def link(a, b, rel):
        e = g.addUndirectedEdge(a, b)
        e.relation = rel
    for t, (_l, ks, r) in TASKS.items():
        for k in ks:
            link(T[t], K[k], "needs")
        link(T[t], R[r], "needs")
    for a, b in PRECEDES:
        e = g.addDirectedEdge(T[a], T[b])
        e.relation = "precedes"
    special = {"Noor": (["embedded_c", "test_automation", "quality_standards"], ["test_lab"], ["testing", "firmware"]),
               "Marco": (["supply_chain", "erp", "customer_accounts"], ["production_line"],
                         ["production", "fulfilment", "onboarding", "forecast", "hiring"]),
               "Wren": (["supply_chain", "product_line", "embedded_c"], [], ["production"]),
               "Basil": (["customer_accounts", "product_line", "crm"], ["crm_licence"], ["onboarding"]),
               "Quinn": (["customer_accounts", "product_line", "crm"], [], ["onboarding"]),
               "Morgan": (["product_line", "contracts"], ["budget"], ["pricing"])}
    plan = {}
    for n in people:
        if n.name in special:
            ks, rs, ts = (list(x) for x in special[n.name])
        else:
            kp, rp, tp = POOL[n.dept]
            ks = rng.sample(kp, rng.randint(2, 3))
            rs = [rng.choice(rp)] if rp and rng.random() < 0.4 else []
            ts = rng.sample(tp, 2 if n.level == 3 or rng.random() < 0.25 else 1)
            if n.level == 2:
                rs, ts = ["budget"], list(dict.fromkeys(ts[:1] + ["hiring"]))
        plan[n] = (ks, rs, ts)
    # every task starts fully supplied (only Noor covers testing's needs), and
    # every other resource has at least two holders
    free = [n for n in people if n.name not in special]
    for t, (_l, kneed, rneed) in TASKS.items():
        crew = [n for n in free if t in plan[n][2]]
        for k in kneed:
            if not any(k in plan[n][0] for n in people if t in plan[n][2]):
                plan[rng.choice(crew)][0].append(k)
        if not any(rneed in plan[n][1] for n in people if t in plan[n][2]):
            plan[rng.choice(crew)][1].append(rneed)
    for r in RES:
        while r != "test_lab" and sum(r in plan[n][1] for n in people) < 2:
            plan[rng.choice([n for n in free if r in POOL[n.dept][1]] or free)][1].append(r)
    for n in people:
        ks, rs, ts = plan[n]
        for k in ks:
            link(n, K[k], "knows")
        for r in rs:
            link(n, R[r], "has")
        for t in ts:
            link(n, T[t], "assigned")
    # keep the unlinked pair unlinked
    for e in list(g._edges_list()):
        if {e._n1.name, e._n2.name} == {"Basil", "Quinn"}:
            g.removeEdge(e)
    s.run("frLayout()")
    out = HERE / "org-company-SIMULATED.gdf"
    assert s.run(f"exportGDF({str(out)!r})")
    print(f"  {out.name}: {len(g.nodes)} nodes, {len(g.edges)} edges")


def plans():
    with open(HERE / "org-company-training-SIMULATED.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["person", "skill", "hours"])
        w.writerows([["Jun", "test automation", 40], ["Greta", "test automation", 40],
                     ["Quinn", "supply chain", 16], ["Kira", "forecasting", 16], ["Celia", "accounting", 24],
                     ["Ines", "contracts", 8]])
    print("  org-company-training-SIMULATED.csv")


MANYNET = "https://raw.githubusercontent.com/stocnet/manynet/0850a0d94f3191e8a1e9feca5ff89aaf7eb85d1d/data/"
TO_CSV = """
for (x in c("ison_hightech", "ison_lawfirm")) {
  e <- new.env(); load(file.path(d, paste0(x, ".rda")), envir = e); g <- get(x, envir = e)
  write.csv(as.data.frame(g$nodes), file.path(d, paste0(x, "-nodes.csv")), row.names = FALSE)
  write.csv(as.data.frame(g$ties), file.path(d, paste0(x, "-ties.csv")), row.names = FALSE)
}
"""


def real():
    """Download the two datasets (.rda) from manynet and write them as GDF/CSV."""
    d = Path(tempfile.mkdtemp())
    for x in ("ison_hightech", "ison_lawfirm"):
        urllib.request.urlretrieve(MANYNET + x + ".rda", d / f"{x}.rda")
    subprocess.run(["Rscript", "--vanilla", "-e", f"d <- {str(d)!r}" + TO_CSV], check=True)
    rows = lambda f: list(csv.DictReader(open(d / f)))            # noqa: E731
    from guess import Session
    for x, prefix, out in (("ison_hightech", "m", "org-hightech.gdf"), ("ison_lawfirm", "a", "org-lawfirm.gdf")):
        s = Session(lambda m: print(m.get("text", "")) if m.get("type") == "error" else None)
        g = s.graph
        nodes = rows(f"{x}-nodes.csv")
        for col, v in nodes[0].items():
            num = v.replace(".", "", 1).isdigit()
            s.run(f"addNodeField({col!r}, {'INTEGER' if num else 'VARCHAR'}, None)")
        s.run("addEdgeField('relation', VARCHAR, None)")
        ns = []
        for i, r in enumerate(nodes, start=1):
            n = g.addNode(f"{prefix}{i}")
            n.label = str(i)                                # the study's own number for them
            for col, v in r.items():
                setattr(n, col, int(float(v)) if v.replace(".", "", 1).isdigit() else v)
            ns.append(n)
        if x == "ison_hightech":
            s.run("addNodeField('title', VARCHAR, None)")
            for n in ns:            # Krackhardt's levels: 3 president, 2 vice president, 1 manager
                n.title = {3: "president", 2: "vice president", 1: "manager"}[n.level]
        ties = rows(f"{x}-ties.csv")
        css = []
        for t in ties:
            a, b, rel = int(t["from"]), int(t["to"]), t["layer"]
            by = t.get("by", "NA")
            if by not in ("NA", "", None) and int(by) != a:
                css.append((f"m{by}", f"m{a}", f"m{b}", rel))
                continue                                    # someone else's report: perceptions file only
            if by not in ("NA", "", None):
                css.append((f"m{by}", f"m{a}", f"m{b}", rel))
            e = g.addDirectedEdge(ns[a - 1], ns[b - 1])
            e.relation = rel
        s.run("frLayout()")
        assert s.run(f"exportGDF({str(HERE / out)!r})")
        print(f"  {out}: {len(g.nodes)} nodes, {len(g.edges)} edges")
        if css:
            with open(HERE / "org-hightech-perceptions.csv", "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["perceiver", "Source", "Target", "relation"])
                w.writerows(css)
            print(f"  org-hightech-perceptions.csv: {len(css)} perceived ties")


if __name__ == "__main__":
    if "real" in sys.argv[1:] or len(sys.argv) == 1:
        real()
    if len(sys.argv) == 1:
        build(random.Random(7))
        plans()
