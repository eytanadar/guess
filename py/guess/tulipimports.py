"""Graphs from BibTeX files, Trivial Graph Format files, folders and numeric
matrices, and three generators (complete trees, random trees, random planar
networks). Written from the formats' descriptions.

    makeFromBibTeX("refs.bib")      co-authorship network
    makeFromTGF("graph.tgf")        Trivial Graph Format
    makeFromFolder(".")             a directory tree
    makeFromMatrix("m.csv")         a numeric adjacency matrix
"""
import csv
import heapq
import os
import random
import re
import unicodedata

from .builders import _ident
from .gexf import mark_respondents
from .model import DOUBLE, INT, STRING, GuessError, note

MAX_ENTRIES = 5000      # makeFromFolder stops after this many files and folders

# ---- BibTeX --------------------------------------------------------------------

_ACCENTS = {"'": "\u0301", "`": "\u0300", "^": "\u0302", '"': "\u0308", "~": "\u0303", "=": "\u0304",
            ".": "\u0307", "c": "\u0327", "v": "\u030c", "u": "\u0306", "H": "\u030b", "k": "\u0328",
            "r": "\u030a"}
_SPECIAL = {"ss": "ß", "o": "ø", "O": "Ø", "ae": "æ", "AE": "Æ", "aa": "å", "AA": "Å", "oe": "œ",
            "OE": "Œ", "l": "ł", "L": "Ł", "i": "ı", "j": "ȷ", "&": "&", "%": "%", "_": "_", "$": "$"}
_ACCENT_RE = re.compile(r"\\([`'^\"~=.]|[cvuHkr](?![A-Za-z]))\s*(?:\{\s*(\\?[A-Za-z])\s*\}|(\\?[A-Za-z]))")


def latex_to_text(s):
    """Plain text from a BibTeX value: accents (\\'e, {\\"o}, \\c{c}) become
    letters, \\ss and friends their characters, other commands and braces go."""
    def accent(m):
        ch = m.group(2) or m.group(3)
        ch = {"\\i": "i", "\\j": "j"}.get(ch, ch.lstrip("\\"))
        return unicodedata.normalize("NFC", ch + _ACCENTS[m.group(1)])
    s = _ACCENT_RE.sub(accent, s)
    s = re.sub(r"\\(ss|o|O|ae|AE|aa|AA|oe|OE|l|L|i|j)(?![A-Za-z])\s?|\\([&%_$])",
               lambda m: _SPECIAL[m.group(1) or m.group(2)], s)
    s = re.sub(r"\\[A-Za-z]+\s*", "", s)        # \emph{x} -> x (the braces go next)
    s = s.replace("{", "").replace("}", "").replace("~", " ").replace("--", "–")
    return re.sub(r"\s+", " ", s).strip()


def _value(text, i, macros):
    """The value starting at text[i] (pieces joined by #) and where it ends."""
    out = []
    n = len(text)
    while True:
        while i < n and text[i].isspace():
            i += 1
        if i >= n:
            break
        c = text[i]
        if c in "{\"":
            depth, j = 0, i
            while j < n:
                if text[j] == "\\":
                    j += 2
                    continue
                if text[j] == "{":
                    depth += 1
                elif text[j] == "}":
                    depth -= 1
                    if c == "{" and depth == 0:
                        break
                elif text[j] == '"' and c == '"' and j > i and depth == 0:
                    break
                j += 1
            out.append(text[i + 1:j])
            i = j + 1
        else:
            m = re.match(r"[^\s,#}\)]+", text[i:])
            word = m.group(0) if m else ""
            out.append(macros.get(word.lower(), word))
            i += len(word)
        while i < n and text[i].isspace():
            i += 1
        if i < n and text[i] == "#":
            i += 1
            continue
        return "".join(out), i
    return "".join(out), i


_ENTRY = re.compile(r"@\s*(\w+)\s*([{(])")
_FIELD = re.compile(r"\s*,?\s*([A-Za-z][\w:.+-]*)\s*=")


def _fields(body, macros):
    """{name: raw value} from the inside of an entry, after its key."""
    out, i, n = {}, 0, len(body)
    while i < n:
        m = _FIELD.match(body, i)
        if not m:
            break
        val, i = _value(body, m.end(), macros)
        out[m.group(1).lower()] = val
    return out


def parse_bibtex(text):
    """[(entry type, key, {field: raw value})] from BibTeX text. @string
    definitions are applied; @comment and @preamble are skipped; damaged
    entries are passed over."""
    macros = {m: m.capitalize() for m in "jan feb mar apr may jun jul aug sep oct nov dec".split()}
    entries = []
    pos = 0
    while True:
        m = _ENTRY.search(text, pos)
        if not m:
            break
        kind, start = m.group(1).lower(), m.end()
        close = "}" if m.group(2) == "{" else ")"
        depth, j = 0, start
        while j < len(text):
            ch = text[j]
            if ch == "{":
                depth += 1
            elif ch == "}" and depth:
                depth -= 1
            elif ch == close and depth == 0:
                break
            j += 1
        body, pos = text[start:j], j + 1           # what's inside a skipped @comment stays skipped
        if kind in ("comment", "preamble"):
            continue
        if kind == "string":
            macros.update({k: v for k, v in _fields(body, macros).items()})
            continue
        key, _, rest = body.partition(",")
        entries.append((kind, key.strip(), _fields(rest, macros)))
    return entries


def split_authors(raw):
    """Names from an author field, split on "and" outside braces."""
    parts, depth, cur = [], 0, ""
    for tok in re.split(r"(\{|\}|\s+and\s+)", raw):
        if tok == "{":
            depth += 1
        elif tok == "}":
            depth -= 1
        if re.fullmatch(r"\s+and\s+", tok or "") and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += tok or ""
    parts.append(cur)
    return [p.strip() for p in parts if p.strip() and p.strip().lower() != "others"]


def display_name(raw):
    """ "Last, First" and "Last, Jr, First" as "First Last [Jr]" in plain text."""
    bits = [b.strip() for b in raw.split(",")]
    if len(bits) == 2:
        raw = f"{bits[1]} {bits[0]}"
    elif len(bits) >= 3:
        raw = f"{bits[2]} {bits[0]} {bits[1]}"
    return latex_to_text(raw)


def name_key(name):
    """Lower case, no accents or punctuation: how two spellings are matched."""
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", s).split())


def _year(fields):
    m = re.search(r"\d{4}", fields.get("year", "") or fields.get("date", ""))
    return int(m.group(0)) if m else None


# ---- generators ------------------------------------------------------------------

def prufer_tree(n, rng):
    """The edges of a uniform random labeled tree on 0..n-1 (decodes a random Prüfer sequence)."""
    if n < 2:
        return []
    seq = [rng.randrange(n) for _ in range(n - 2)]
    deg = [1] * n
    for v in seq:
        deg[v] += 1
    leaves = [v for v in range(n) if deg[v] == 1]
    heapq.heapify(leaves)
    edges = []
    for v in seq:
        leaf = heapq.heappop(leaves)
        edges.append((leaf, v))
        deg[v] -= 1
        if deg[v] == 1:
            heapq.heappush(leaves, v)
    edges.append((heapq.heappop(leaves), heapq.heappop(leaves)))
    return edges


def apollonian(n, rng):
    """A random planar triangulation with n >= 3 nodes and a straight-line drawing:
    each new node goes at a random point inside a random triangular face and is
    joined to its 3 corners. Returns (edges, positions in [0, 1])."""
    xy = [(0.5, 0.0), (0.0, 0.866), (1.0, 0.866)]
    edges = [(0, 1), (1, 2), (0, 2)]
    faces = [(0, 1, 2)]
    for v in range(3, n):
        k = rng.randrange(len(faces))
        a, b, c = faces[k]
        w = [rng.random() + 0.2 for _ in range(3)]       # keep away from the face's edges
        t = sum(w)
        xy.append(tuple(sum(wi * xy[p][d] for wi, p in zip(w, (a, b, c))) / t for d in (0, 1)))
        edges += [(a, v), (b, v), (c, v)]
        faces[k] = (a, b, v)
        faces += [(b, c, v), (a, c, v)]
    return edges, xy


def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def g():
        return session.graph

    def fresh():
        gr = g()
        gr.clear()
        if "weight" not in gr.edge_schema:
            gr.addEdgeField("weight", DOUBLE, 1.0)
        return gr

    def unique(gr, base):
        nm, k = _ident(base), 2
        while nm in gr._nodes:
            nm, k = _ident(f"{base}_{k}"), k + 1
        return nm

    def read(filename):
        if not os.path.isfile(str(filename)):
            raise GuessError(f"no file named {filename!r}")
        with open(filename, encoding="utf-8-sig", errors="replace") as fh:
            return fh.read()

    def layout():
        session.ns["frLayout"]()
        session.scene()

    def build(label, n, edges, root=0, xy=None):
        gr = g()
        gr.clear()
        nodes = [gr.addNode(f"nd{i}") for i in range(n)]
        for a, b in edges:
            gr.addEdge(nodes[a], nodes[b], False)
        if xy is not None:
            for v, (x, y) in zip(nodes, xy):
                v.x, v.y = 50 + 900 * x, 50 + 900 * y
            session.scene()
        elif root is not None and n:
            session.ns["treeLayout"](nodes[root])
            session.scene()
        note(f"generated {label}: {n} nodes, {len(edges)} edges")

    def count(name, v, low):
        if isinstance(v, bool) or int(v) != float(v) or int(v) < low:
            raise GuessError(f"{name} should be a whole number, at least {low}")
        return int(v)

    @cmd
    def makeFromBibTeX(filename, mode="coauthor"):
        """Builds a network from a BibTeX file, replacing the current graph.
        By default it is a co-authorship network: a node per author, linked
        when they wrote a paper together; the edge weight is the number of
        papers they share. Nodes get `papers` (how many papers) and
        `first_year` and `last_year` (from the entries' years). "Last, First"
        and "First Last" are the same person, and LaTeX accents ({\\"u}, \\'e)
        are turned into letters, so Müller, M{\\"u}ller and M\\"uller match. The
        two-mode version links papers and authors, with `kind` ("paper" or
        "author"), ready for bipartiteLayout(kind) or project(kind, "author");
        papers get `title`, `year` and `type` (article, inproceedings, ...).
        @string abbreviations are applied; @comment and @preamble are ignored.

        Arguments:
            filename  the .bib file to read
            mode      "coauthor" (authors linked to each other) or "papers"
                      (a two-mode network of papers and their authors)

        Example: makeFromBibTeX("refs.bib")"""
        if mode not in ("coauthor", "papers"):
            raise GuessError('mode should be "coauthor" or "papers"')
        entries = [e for e in parse_bibtex(read(filename)) if e[2].get("author") or e[2].get("editor")]
        if not entries:
            raise GuessError(f"{filename} has no entries with authors")
        gr = fresh()
        gr.addNodeField("papers", INT, 0)
        if mode == "coauthor":
            gr.addNodeField("first_year", INT, None)
            gr.addNodeField("last_year", INT, None)
        else:
            gr.addNodeField("kind", STRING, None)
            gr.addNodeField("title", STRING, None)
            gr.addNodeField("year", INT, None)
            gr.addNodeField("type", STRING, None)
        people, links = {}, {}

        def person(raw):
            name = display_name(raw)
            key = name_key(name)
            if key not in people:
                n = gr.addNode(unique(gr, name))
                n.label = name
                if mode == "papers":
                    n.kind = "author"
                people[key] = n
            return people[key]

        for kind, key, f in entries:
            year = _year(f)
            authors = list(dict.fromkeys(person(a) for a in split_authors(f.get("author") or f["editor"])))
            for a in authors:
                a.papers += 1
                if year is not None and mode == "coauthor":
                    a.first_year = year if a.first_year is None else min(a.first_year, year)
                    a.last_year = year if a.last_year is None else max(a.last_year, year)
            if mode == "papers":
                p = gr.addNode(unique(gr, key or "paper"))
                title = latex_to_text(f.get("title", "")) or key
                p.label = title if len(title) <= 40 else title[:39] + "…"
                p.kind, p.title, p.year, p.type = "paper", title, year, kind
                for a in authors:
                    gr.addEdge(p, a, False)
            else:
                for i, a in enumerate(authors):
                    for b in authors[i + 1:]:
                        pair = (a, b) if a._id < b._id else (b, a)
                        links[pair] = links.get(pair, 0) + 1
        for (a, b), w in links.items():
            gr.addEdge(a, b, False, weight=float(w))
        layout()
        if mode == "papers":
            print(f"{len(entries)} papers and {len(people)} authors, {len(gr._edges)} links; "
                  'try bipartiteLayout(kind) or project(kind, "author")')
        else:
            print(f"{len(people)} authors of {len(entries)} papers, {len(links)} co-author links (weight = papers together)")

    @cmd
    def makeFromTGF(filename):
        """Reads a Trivial Graph Format file (yEd writes it), replacing the
        current graph: one node per line ("id label"), a line with just #,
        then one edge per line ("source target label"). Edges are directed,
        as yEd reads them; the labels become node and edge labels.

        Arguments:
            filename  the .tgf file to read

        Example: makeFromTGF("graph.tgf")"""
        gr = fresh()
        ids, edges, in_edges = {}, 0, False

        def node(i, label=None):
            if i not in ids:
                ids[i] = gr.addNode(unique(gr, i))
                ids[i].label = i
            if label:
                ids[i].label = label
            return ids[i]

        for line in read(filename).splitlines():
            line = line.strip()
            if not line:
                continue
            if line.startswith("#"):
                in_edges = True
                continue
            parts = line.split(None, 2 if in_edges else 1)
            if in_edges:
                if len(parts) < 2:
                    raise GuessError(f"TGF edge line needs a source and a target: {line!r}")
                e = gr.addEdge(node(parts[0]), node(parts[1]), True)
                if len(parts) > 2:
                    e.label = parts[2]
                edges += 1
            else:
                node(parts[0], parts[1] if len(parts) > 1 else None)
        if not ids:
            raise GuessError(f"{filename} has no nodes")
        layout()
        note(f"loaded {len(ids)} nodes, {edges} edges from {os.path.basename(str(filename))} (TGF)")

    @cmd
    def makeFromFolder(path=".", bundled=False):
        """Draws a folder as a tree, replacing the current graph: a node per
        file and folder, each linked from the folder that holds it. Nodes get
        `kind` ("file" or "folder"), `ext` (".csv", ...) and `size` in bytes
        (a folder's is the total of everything in it). Stops after 5,000
        entries; symbolic links are not followed.

        Arguments:
            path     the folder to draw (default: the current folder, which
                     in the browser holds the files you uploaded with
                     File → Files…)
            bundled  true also shows the datasets that come with GUESS (in
                     the browser; they are hidden otherwise)

        Example: makeFromFolder()"""
        root = os.path.abspath(str(path))
        if not os.path.isdir(root):
            raise GuessError(f"no folder named {path!r}")
        # the browser's /data also holds the app's own datasets: leave them out, as Files… does
        own, where = getattr(session, "bundled_files", (set(), None))
        hide = set() if bundled or where is None else own

        def listed(here):
            return sorted((d for d in os.scandir(here) if not (here == where and d.name in hide)),
                          key=lambda d: d.name)
        if root == where and hide and not listed(root):
            raise GuessError("no uploaded files yet: File → Files… uploads some "
                             "(makeFromFolder(\".\", bundled=true) shows the datasets that come with GUESS)")
        gr = fresh()
        gr.addNodeField("kind", STRING, None)
        gr.addNodeField("ext", STRING, None)
        gr.addNodeField("size", INT, 0)
        top = gr.addNode(unique(gr, os.path.basename(root) or "root"))
        top.label, top.kind, top.ext = os.path.basename(root) or root, "folder", ""
        stack, folders, full = [(root, top)], [top], False
        while stack and not full:
            here, parent = stack.pop()
            try:
                entries = listed(here)
            except OSError:
                continue
            for d in entries:
                if len(gr._nodes) >= MAX_ENTRIES:
                    full = True
                    break
                is_dir = d.is_dir(follow_symlinks=False)
                n = gr.addNode(unique(gr, d.name))
                n.label, n.kind = d.name, "folder" if is_dir else "file"
                n.ext = "" if is_dir else os.path.splitext(d.name)[1].lower()
                if not is_dir:
                    try:
                        n.size = d.stat(follow_symlinks=False).st_size
                    except OSError:
                        pass
                gr.addEdge(parent, n, True)
                if is_dir:
                    stack.append((d.path, n))
                    folders.append(n)
        for f in reversed(folders):                # children come after their parents
            f.size = sum(e._n2.size for e in f._inc.values() if e._n1 is f)
        session.ns["treeLayout"](top)
        session.scene()
        nf = sum(1 for n in gr._nodes.values() if n.kind == "folder")
        print(f"{len(gr._nodes) - nf} files in {nf} folders"
              + (f"; stopped at {MAX_ENTRIES} entries, the rest are left out" if full else ""))

    @cmd
    def makeFromMatrix(filename, directed=None, threshold=0):
        """Reads a square table of numbers (comma, tab or space separated) as
        an adjacency matrix, replacing the current graph: the number in row
        i, column j is the weight of the edge from node i to node j. A first
        row and/or first column of names labels the nodes (otherwise n1, n2,
        ...); R's write.csv matrix (a blank corner, the names across and
        down) works too. The diagonal is ignored. "NA" cells are no tie, and
        a node whose row is all NA gets respondent = false (for imputeTies). (makeFromCSV also reads a matrix whose
        top-left cell is empty and whose first row and column hold the
        names.) A matrix in memory works too: a list of rows or a numpy array
        (nodes 0, 1, ..., as networkx names them), or adjacencyMatrix()'s
        result (which brings its node names).

        Arguments:
            filename   the matrix file to read, or the matrix itself
            directed   true makes directed edges, false undirected ones
                       (default: undirected if the matrix is symmetric,
                       directed if not)
            threshold  cells not above this number make no edge

        Example: makeFromMatrix("matrix.csv")"""
        if not isinstance(filename, str):
            return from_rows(filename, directed, threshold)
        text = read(filename)
        delim = "\t" if "\t" in text else "," if "," in text else None
        if delim:
            rows = [r for r in csv.reader(text.splitlines(), delimiter=delim) if any(c.strip() for c in r)]
        else:
            rows = [ln.split() for ln in text.splitlines() if ln.strip()]

        def num(c):
            try:
                return float(c)
            except ValueError:
                return None
        names = None
        head = [c.strip() for c in rows[0][1:]] if rows else []
        if rows and not rows[0][0].strip() and len(rows) == len(rows[0]) and len(set(head)) == len(head) \
                and head == [r[0].strip() for r in rows[1:]]:
            # R's write.csv: a blank corner, then the same names (1, 2, ... too) across and down
            names, rows = head, [r[1:] for r in rows[1:]]
        elif rows and any(c.strip() and num(c) is None for c in rows[0][1:]):
            names = [c.strip() for c in rows.pop(0)]
        row_names = None
        if rows and any(r[0].strip() and num(r[0]) is None and r[0].strip().upper() != "NA" for r in rows):
            row_names = [r[0].strip() for r in rows]
            rows = [r[1:] for r in rows]
        n = len(rows)
        if names is not None and len(names) == n + 1:
            names = names[1:]                      # the corner cell above the row names
        if not n or any(len(r) != n for r in rows):
            raise GuessError(f"{filename} isn't a square matrix of numbers ({n} rows)")
        try:
            M = [[float(c) if c.strip() and c.strip().upper() != "NA" else 0.0 for c in r] for r in rows]
        except ValueError as ex:
            raise GuessError(f"{filename}: not a number ({ex})") from None
        labels = names if names and len(names) == n else row_names or [f"n{i + 1}" for i in range(n)]
        build_matrix(M, labels, directed, threshold, f"from {os.path.basename(str(filename))} (matrix)", rows)

    def from_rows(matrix, directed, threshold):
        labels = [v._name for v in matrix.nodes] if hasattr(matrix, "nodes") else None
        M = getattr(matrix, "values", matrix)
        try:
            M = [[float(c) for c in r] for r in (M.tolist() if hasattr(M, "tolist") else M)]
        except (TypeError, ValueError):
            raise GuessError("makeFromMatrix: the matrix should hold numbers only") from None
        n = len(M)
        if not n or any(len(r) != n for r in M):
            raise GuessError(f"makeFromMatrix: the matrix isn't square ({n} rows)")
        build_matrix(M, labels or [str(i) for i in range(n)], directed, threshold, "(matrix)")

    def build_matrix(M, labels, directed, threshold, where, cells=None):
        n = len(M)
        sym = all(M[i][j] == M[j][i] for i in range(n) for j in range(i))
        directed = (not sym) if directed is None else bool(directed)
        t = float(threshold)
        gr = fresh()
        nodes = []
        for lab in labels:
            # numbers stay numbers (as makeFromCSV and networkx name them); other labels become identifiers
            v = gr.addNode(lab if lab.isdigit() and lab not in gr._nodes else unique(gr, lab))
            v.label = lab
            nodes.append(v)
        ne = 0
        for i in range(n):
            for j in range(n) if directed else range(i + 1, n):
                if i != j and M[i][j] > t:
                    gr.addEdge(nodes[i], nodes[j], directed, weight=M[i][j])
                    ne += 1
        na = mark_respondents(gr, nodes, cells) if cells else 0
        silent = sum(v._vals.get("respondent") is False for v in nodes) if na else 0
        layout()
        note(f"loaded {n} nodes, {ne} {'directed' if directed else 'undirected'} edges {where}"
             + (f"; {na} NA cells read as no tie" + (f", {silent} all-NA rows have respondent = false" if silent else "")
                if na else ""))

    @cmd
    def makeCompleteTree(depth=3, children=2):
        """Makes a complete (balanced) tree, replacing the current graph:
        every node down to the last level has the same number of children.
        Nodes are nd0 (the root), nd1, ... level by level; drawn with
        treeLayout. At most 100,000 nodes.

        Arguments:
            depth     how many levels below the root (0 or more)
            children  how many children each node has (1 or more)

        Example: makeCompleteTree(3, 2) has 15 nodes"""
        depth, k = count("makeCompleteTree: depth", depth, 0), count("makeCompleteTree: children", children, 1)
        n = sum(k ** d for d in range(depth + 1))
        if n > 100000:
            raise GuessError(f"makeCompleteTree: that is {n} nodes; at most 100,000")
        build(f"complete tree (depth {depth}, {k} children)", n, [((i - 1) // k, i) for i in range(1, n)])

    @cmd
    def makeRandomTree(n=50, seed=None):
        """Makes a random tree, replacing the current graph, every one of the
        n^(n-2) labeled trees equally likely (decoded from a random Prüfer
        sequence). Such trees are long and thin: their height grows like the
        square root of n. Drawn with treeLayout from nd0.

        Arguments:
            n     how many nodes (1 or more)
            seed  any number, to get the same tree again (default: a
                  different tree each time)

        Example: makeRandomTree(50)"""
        n = count("makeRandomTree: n", n, 1)
        build("random tree", n, prufer_tree(n, random.Random(seed)))

    @cmd
    def makeRandomPlanar(n=50, seed=None, drop=0.0):
        """Makes a random planar network, replacing the current graph: start
        from a triangle and repeatedly put a new node inside a randomly
        chosen triangle, joined to its three corners (a random Apollonian
        network). Every face is a triangle, so it has 3n - 6 edges, the most
        a planar network can have; degrees are very uneven (early nodes
        become hubs). It is drawn with no edges crossing.

        Arguments:
            n     how many nodes (3 or more)
            seed  any number, to get the same network again (default: a
                  different one each time)
            drop  fraction of edges to remove at random, between 0 and 1,
                  always keeping the network connected (0.3 removes about
                  30% of them)

        Example: makeRandomPlanar(50, drop=0.3)"""
        n = count("makeRandomPlanar: n", n, 3)
        drop = float(drop)
        if not 0 <= drop <= 1:
            raise GuessError("makeRandomPlanar: drop is a fraction between 0 and 1")
        rng = random.Random(seed)
        edges, xy = apollonian(n, rng)
        if drop:
            # a random spanning tree is always kept; the other edges go with probability drop
            order = edges[:]
            rng.shuffle(order)
            lab = list(range(n))

            def find(x):
                while lab[x] != x:
                    lab[x] = lab[lab[x]]
                    x = lab[x]
                return x
            kept = []
            for a, b in order:
                ra, rb = find(a), find(b)
                if ra != rb:
                    lab[ra] = rb
                    kept.append((a, b))
                elif rng.random() >= drop:
                    kept.append((a, b))
            edges = kept
        build("random planar network", n, edges, xy=xy)
