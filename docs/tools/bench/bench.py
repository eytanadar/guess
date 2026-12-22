"""Time every zero-argument command on a 3000-node clustered graph, each in a fresh copy."""
import inspect, json, os, signal, sys, time, multiprocessing as mp
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[3] / "py"))
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
SKIP = ("fetch", "open", "import", "load", "export", "save", "read", "write", "upload", "download", "quit", "exit",
        "help", "server", "mcp", "record", "play", "movie", "animate", "wait", "sleep", "repl", "browse", "ask", "llm", "claude")
IG = os.environ.get("IG", "1") == "1"
DATA = None

def setup():
    global DATA
    from guess.session import Session
    from guess import persist, igr
    igr.ENABLED[0] = IG
    s = Session(lambda m: None)
    s.run("import networkx as _nx\n_G = _nx.powerlaw_cluster_graph(3000, 4, 0.3, seed=1)\n"
          "for v in _G: addNode('n%d' % v)\n"
          "for a, b in _G.edges(): addEdge(g._nodes['n%d' % a], g._nodes['n%d' % b])\n"
          "addNodeField('dept', STRING, None)\nfor i, n in enumerate(g.nodes): n.dept = 'd%d' % (i % 7)\nrandomLayout()")
    DATA = json.loads(json.dumps(persist.serialize(s)))

def alarm(*a): raise TimeoutError()

def run(name):
    from guess.session import Session
    from guess import persist, igr
    igr.ENABLED[0] = IG
    s = Session(lambda m: None)
    persist.load(s, DATA)
    signal.signal(signal.SIGALRM, alarm); signal.alarm(30)
    t = time.perf_counter()
    try:
        ok = s.run(f"{name}()")
        r = ("ok" if ok else "err")
    except TimeoutError:
        r = "TIMEOUT"
    except BaseException as e:
        r = "exc"
    finally:
        signal.alarm(0)
    return name, round(time.perf_counter() - t, 2), r

if __name__ == "__main__":
    from guess.session import Session
    s = Session(lambda m: None)
    names = []
    for n, (o, k) in sorted(s.system.items()):
        if k != "command" or not callable(o) or getattr(o, "__name__", n) != n or any(w in n.lower() for w in SKIP):
            continue
        try:
            sig = inspect.signature(o)
        except (TypeError, ValueError):
            continue
        if all(p.default is not p.empty or p.kind in (p.VAR_POSITIONAL, p.VAR_KEYWORD) for p in sig.parameters.values()):
            names.append(n)
    print(len(names), "commands", file=sys.stderr)
    with mp.Pool(6, initializer=setup, maxtasksperchild=20) as pool:
        res = list(pool.imap_unordered(run, names))
    res.sort(key=lambda r: -r[1])
    out = f"res_ig{int(IG)}.json"     # in the current folder; prof.py reads res_ig1.json
    json.dump(res, open(out, "w"))
    for r in res[:45]: print(*r)
