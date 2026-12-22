import cProfile, pstats, io, json, sys, signal, multiprocessing as mp
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[3] / "py"))
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import bench
def prof(name):
    from guess.session import Session
    from guess import persist, igr
    igr.ENABLED[0] = True
    s = Session(lambda m: None); persist.load(s, bench.DATA)
    signal.signal(signal.SIGALRM, bench.alarm); signal.alarm(25)
    p = cProfile.Profile(); p.enable()
    try: s.run(f"{name}()")
    except BaseException: pass
    p.disable(); signal.alarm(0)
    st = pstats.Stats(p); rows = []
    for (f, l, fn), (cc, nc, tt, ct, callers) in st.stats.items():
        rows.append((ct, tt, f.split("site-packages/")[-1].split("/py/")[-1], fn))
    # deepest library/guess function with big cumulative time: list top by tottime and top nx/guess by cumulative
    tot = sorted(rows, key=lambda r: -r[1])[:4]
    nxr = sorted([r for r in rows if "networkx" in r[2] and "utils" not in r[2] and "backends" not in r[2]], key=lambda r: -r[0])[:2]
    return name, [(round(t, 1), f"{p}:{fn}") for _c, t, p, fn in tot], [(round(c, 1), f"{p}:{fn}") for c, _t, p, fn in nxr]
if __name__ == "__main__":
    res = json.load(open("res_ig1.json"))
    names = [n for n, t, r in res if t >= 10 and n != "bestLayout"]
    with mp.Pool(6, initializer=bench.setup) as pool:
        for name, tot, nxr in pool.imap_unordered(prof, names):
            print(f"## {name}\n   self: {tot}\n   nx:   {nxr}")
