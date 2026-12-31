"""Getting data in from the web: URLs, SPARQL (Wikidata), NDEx and Neo4j, and
installing extra Python packages.

    makeFromURL("https://example.org/graph.gexf")
    rows = sparql("SELECT ?item WHERE { ... } LIMIT 10")
    makeFromSPARQL(query)              ?source ?target [?sourceLabel ?targetLabel ...]
    makeFromNDEx("<network uuid>")     a public network from ndexbio.org
    neo4jLogin("http://localhost:7474", "neo4j")   asks for the password once (memory only)
    makeFromCypher("MATCH p=()-->() RETURN p LIMIT 200")
    writeToNeo4j([pagerank])           node fields back as properties of the same Neo4j nodes
    makeFromMathGenealogy(18231)       an advisor tree from the Mathematics Genealogy Project
    makeFromGraphQL("{ ... }", endpoint)  objects with an id are nodes, nested ones edges
    makeFromGraphQLSchema(endpoint)    the service's types and how they connect
    installPackage("python-louvain")   pip-install a pure-Python package (micropip)

Requests are made from the browser (a synchronous request inside the Python
worker), so the server must allow cross-origin requests (CORS); Wikidata,
NDEx and Neo4j's HTTP API do.
"""
import base64
import importlib
import json
import os
import platform
import tempfile
import zipfile
from .model import scatter_position, note
import re
import sys
import urllib.parse

from .model import BOOL, DOUBLE, INT, STRING, GuessError


def http(url, method="GET", body=None, headers=None, binary=False):
    """Fetch a URL synchronously and return the response text (bytes if binary)."""
    headers = dict(headers or {})
    try:
        import js  # Pyodide: synchronous XMLHttpRequest is allowed in a worker
    except ImportError:
        js = None
    if js is not None and hasattr(js, "XMLHttpRequest"):
        req = js.XMLHttpRequest.new()
        req.open(method, url, False)
        for k, v in headers.items():
            req.setRequestHeader(k, v)
        if binary:
            req.responseType = "arraybuffer"            # allowed for synchronous requests in a worker
        try:
            req.send(body)
        except Exception as e:  # noqa: BLE001 - network errors surface as JS exceptions
            raise GuessError(f"could not fetch {url}: {e} (the server may not allow cross-origin requests, or a browser extension such as an ad blocker may be blocking it: try a private window)") from None
        if not 200 <= req.status < 300:
            body = "" if binary else str(req.responseText)[:300]
            raise GuessError(f"{url}: HTTP {req.status} {req.statusText} {body}".rstrip())
        return js.Uint8Array.new(req.response).to_bytes() if binary else str(req.responseText)
    import urllib.request
    data = body.encode() if isinstance(body, str) else body
    # outside the browser: some services (Wikidata) refuse urllib's default agent
    headers.setdefault("User-Agent", "GUESS-graph-exploration-system/1.0 (+https://github.com/eytanadar/guess)")
    r = urllib.request.Request(url, data=data, method=method, headers=headers)
    import urllib.error
    try:
        with urllib.request.urlopen(r, timeout=60) as resp:  # noqa: S310 - user-supplied URL by design
            data = resp.read()
            return data if binary else data.decode("utf-8-sig", errors="replace")
    except urllib.error.HTTPError as e:     # as in the browser: the status and the start of what the server said
        raise GuessError(f"{url}: HTTP {e.code} {e.reason} {e.read()[:300].decode('utf-8', 'replace')}".rstrip()) from None


_LOADERS = [(".gdf", "makeFromGDF"), (".gexf", "makeFromGEXF"), (".graphml", "makeFromGraphML"),
            (".xml", "makeFromGraphML"), (".gml", "makeFromGML"), (".dot", "makeFromDOT"), (".gv", "makeFromDOT"), (".mmd", "makeFromMermaid"), (".mermaid", "makeFromMermaid"), (".net", "makeFromPajek"), (".paj", "makeFromPajek"),
            (".dl", "makeFromDL"), (".csv", "makeFromCSV"), (".tsv", "makeFromCSV"),
            (".ttl", "makeFromRDF"), (".nt", "makeFromRDF"), (".n3", "makeFromRDF"), (".rdf", "makeFromRDF"),
            (".owl", "makeFromRDF"),
            (".sif", "makeFromSIF"), (".nnf", "makeFromNNF"), (".cyjs", "makeFromCYJS"), (".json", "makeFromJSON"),
            (".bib", "makeFromBibTeX"), (".tgf", "makeFromTGF"), (".lgl", "makeFromLGL"), (".dimacs", "makeFromDIMACS"), (".vna", "makeFromVNA"), (".gephi", "makeFromGephi"), (".tlp", "makeFromTLP"),
            (".cx", "makeFromCX"), (".cx2", "makeFromCX"), (".xgmml", "makeFromXGMML"),
            (".guess", "makeFromSession"), (".py", "execfile"),
            (".mitab", "makeFromMITAB"), (".psimitab", "makeFromMITAB"), (".mif", "makeFromPSIMI"),
            (".psi", "makeFromPSIMI"), (".sbml", "makeFromSBML"), (".kgml", "makeFromKGML"),
            (".gpml", "makeFromGPML"), (".biopax", "makeFromBioPAX"),
            (".pdb", "makeFromPDB"), (".cif", "makeFromPDB")]


# extensions that don't say which format a file is in: look inside
_AMBIGUOUS = {"", ".xml", ".txt", ".tab", ".json", ".owl", ".rdf", ".dat", ".tsv", ".csv"}


_PACKED = {".gz": "gzip", ".bz2": "bz2", ".xz": "lzma", ".zst": "compression.zstd"}   # zstd: Python 3.14+
_ADDS = {".clu": "readPartition", ".vec": "readVector", ".per": "readPermutation", ".cls": "readCluster"}
_BINARY = {".gt": "makeFromGT", ".xlsx": "makeFromExcel", ".xlsm": "makeFromExcel", ".xpt": "makeFromCSV", ".cys": "makeFromCYS", ".gephi": "makeFromGephi",
           ".rda": "makeFromRData", ".rdata": "makeFromRData", ".rds": "makeFromRData"}


def zip_graphs(path):
    """The graph files in a .zip: what makeFromFile could open, without folders and macOS extras."""
    try:
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
    except (zipfile.BadZipFile, OSError):
        raise GuessError(f"{os.path.basename(path)} isn't a zip archive, or is damaged") from None
    known = set(dict(_LOADERS)) | set(_ADDS) | set(_BINARY) | set(_PACKED)
    return [n for n in names if not n.endswith("/") and not n.startswith("__MACOSX/")
            and not os.path.basename(n).startswith(".") and os.path.splitext(n)[1].lower() in known]


def unpack(path, member=None):
    """For a .gz, .bz2, .xz, .zst or .zip: the path of the graph file inside it, unpacked
    into a temporary folder. None for any other file."""
    base = os.path.basename(path)
    ext = os.path.splitext(path)[1].lower()
    if ext not in _PACKED and ext != ".zip":
        return None
    if not os.path.exists(path):
        raise GuessError(f"no file named {path!r}")
    out = os.path.join(tempfile.gettempdir(), "guess-unpacked")
    os.makedirs(out, exist_ok=True)
    if ext == ".zip":
        inside = zip_graphs(path)
        if member is None:
            if not inside:
                raise GuessError(f"{base} holds no file GUESS can open as a graph")
            if len(inside) > 1:
                raise GuessError(f"{base} holds {len(inside)} graph files; open one with "
                                 + ", ".join(f"makeFromFile({base!r}, {m!r})" for m in inside[:6])
                                 + (", ..." if len(inside) > 6 else ""))
            member = inside[0]
        with zipfile.ZipFile(path) as z:
            if member not in z.namelist():
                raise GuessError(f"{base} has no file {member!r}; it holds " + ", ".join(inside or ["nothing GUESS opens"]))
            data = z.read(member)
        name = os.path.basename(member)
    else:
        try:
            mod = importlib.import_module(_PACKED[ext])
        except ImportError:
            raise GuessError(f"this Python can't read {ext} files (no {_PACKED[ext]} module)") from None
        try:
            with mod.open(path, "rb") as fh:
                data = fh.read()
        except (OSError, EOFError, ValueError) as ex:   # gzip.BadGzipFile, bz2/lzma errors
            raise GuessError(f"{base} isn't a valid {ext} file: {ex}") from None
        name = base[:-len(ext)] or "unpacked"
    target = os.path.join(out, name)
    with open(target, "wb") as fh:
        fh.write(data)
    return target


def detect_format(text, ext, forced=False):
    """The loader extension for a file's text: its own extension when that
    names one format, otherwise what the content looks like (the biological
    formats, XGMML, CX, Cytoscape.js JSON, GEXF, GraphML, RDF, …)."""
    from . import bioformats
    ext = (ext or "").lower()
    if not forced:
        ext = bioformats.sniff(text, ext) or ext       # PSI-MI, SBML, BioPAX, KGML, GPML by content
    if ext in dict(_LOADERS) and (forced or ext not in _AMBIGUOUS - {".csv", ".tsv", ".rdf", ".owl"}):
        return ext
    head = text.lstrip()[:200].lower()
    return (".gexf" if "<gexf" in head else ".graphml" if "<graphml" in head
            else ".xgmml" if "xgmml" in text[:2000].lower()
            else ".cx" if head.startswith("[") and any(k in text[:3000].lower() for k in (
                '"cxversion"', '"numberverification"', '"metadata"', '"attributedeclarations"'))
            else ".cyjs" if head.startswith(("{", "[")) and ('"elements"' in text[:5000] or '"group"' in text[:3000])
            else ".json" if head.startswith("{") and '"nodes"' in text[:20000] and (
                '"key"' in text[:20000] or '"id"' in text[:20000])
            else ".rdf" if "<rdf:rdf" in head
            else ".ttl" if re.match(r"(#[^\n]*\n\s*)*(@prefix|@base|prefix\s)", head)
            else ".gdf" if head.startswith("nodedef") else ".net" if head.startswith("*vertices")
            else ".dl" if re.match(r"dl\s+n\w*\s*=", head)           # UCINET DL (UCINET and Pajek call it .dat)
            else ".gml" if re.match(r"(#[^\n]*\n\s*)*(creator\s|version\s|graph\s*\[)", head)
            else ".dot" if re.match(r"(strict\s+)?(di)?graph\b[^{]*\{", head)
            else ".mmd" if re.match(r"(%%[^\n]*\n\s*)*(---\n.*?\n---\s*)?(flowchart|graph)\s+(tb|td|bt|lr|rl)\b", head, re.S)
            else ".guess" if '"guess-session"' in text[:400]
            else ".sif" if ext in ("", ".txt", ".tab", ".dat") and _looks_like_sif(text)
            else ext if ext in dict(_LOADERS) else ".csv")


def _looks_like_sif(text):
    """Cytoscape SIF: every line one name, or source, type and targets; no
    commas, and no header naming Source/Target columns."""
    lines = [ln for ln in text.splitlines()[:40] if ln.strip()]
    if not lines or "," in "".join(lines):
        return False
    if any(h in lines[0].lower().split() for h in ("source", "target", "id")):
        return False
    sep = "\t" if any("\t" in ln for ln in lines) else None
    rows = [ln.split(sep) for ln in lines]
    counts = [len(r) for r in rows]
    if all(len(r) == 3 and _number(r[1]) and _number(r[2]) for r in rows):
        return False                     # "1 2 1": source, target, weight (an edge list), not a numbered interaction type
    return all(c == 1 or c >= 3 for c in counts) and any(c >= 3 for c in counts)


def _number(t):
    try:
        float(t)
        return True
    except ValueError:
        return False


def install(session):
    g = session.graph

    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def loader(name):
        return session.system[name][0]

    @cmd
    def download(url, filename=None):
        """Saves a text file (CSV, a matrix, a node table, ...) from the web into the
        working folder and returns its name, so any command that reads files can
        use it. In the browser the server must allow cross-origin requests
        (GitHub's raw.githubusercontent.com does).

        Arguments:
            url       web address of the file
            filename  name to save it as (default: the last part of the URL)

        Example: makeFromCSV(download(edges_url), download(nodes_url))"""
        import os
        name = filename or os.path.basename(urllib.parse.urlparse(str(url)).path) or "download.txt"
        text = http(str(url))
        with open(name, "w", encoding="utf-8") as fh:
            fh.write(text)
        note(f"saved {name} ({len(text.splitlines())} lines)")
        return name

    @cmd
    def makeFromURL(url, format=None):
        """Downloads a graph (GDF, GEXF, GraphML, GML, DOT, Pajek, DL, CSV, RDF
        (Turtle, N-Triples, RDF/XML), Cytoscape's SIF, NNF, Cytoscape.js JSON,
        CX/CX2 and XGMML, PSI-MI TAB or XML, SBML, BioPAX, KEGG KGML, WikiPathways
        GPML, a .guess session or a .py script) and opens it.

        Arguments:
            url     web address of the file
            format  the file's extension, e.g. ".gexf", when the URL doesn't end
                    in it (default: from the URL; the biological formats are also
                    recognized by their content)"""
        text = http(url)
        path = urllib.parse.urlparse(url).path
        ext = (format or os.path.splitext(path)[1] or "").lower()
        if not ext.startswith("."):
            ext = "." + ext
        ext = detect_format(text, ext, forced=bool(format))
        name = os.path.basename(path) or "download"
        if not name.lower().endswith(ext):
            name += ext
        with open(name, "w", encoding="utf-8") as fh:
            fh.write(text)
        loader(dict(_LOADERS)[ext])(name)

    @cmd
    def loadStatnetData(name, package=None, refresh=False):
        """Loads one of the statnet packages' (or RSiena's) example datasets, as R's
        data(faux.mesa.high) does: downloads it from the package's GitHub
        repository the first time (a fixed version, checked before it is
        read) and keeps it for later (in the browser with your uploads,
        elsewhere in ~/.guess/statnet), then reads it with makeFromRData. A
        list of networks (Goeyvaerts, newcomb) loads side by side with the
        node field network; a data frame (cohab_PopWts) or a table-shaped
        matrix (RSiena's s50a) comes back as a table.
        The data belong to their packages (GPL) and original studies: cite them.

        Arguments:
            name     the dataset, R's name for it: faux.mesa.high, flomarriage,
                     samplike, windsurfers, Goeyvaerts, RSiena's s501, ...
            package  the statnet package to take it from, when two have it
                     (newcomb: networkDynamic's, or ergm.rank's valued one)
            refresh  download it again even if it is kept

        Example: loadStatnetData("faux.mesa.high")"""
        from . import statnetdata
        path, pkg, url, cached = statnetdata.fetch(session, str(name), package, bool(refresh))
        print(f"{name}: {url}" + (" (kept from before)" if cached else ""))
        print(f"from the R package {pkg} ({'stocnet' if pkg == 'RSiena' else 'statnet'}, GPL): cite the package and the study the data come "
              f"from (in R: citation(\"{pkg}\") and ?{name})")
        return loader("makeFromRData")(path, str(name))

    @cmd
    def makeFromFile(filename, member=None, directed=None):
        """Opens a graph file in any format GUESS reads, choosing the reader from the
        file's extension or, when the extension doesn't say (.xml, .txt, .json,
        ...), from its content: GraphML, XGMML, SBML, PSI-MI, KGML or GPML in .xml;
        PSI-MI TAB, SIF or CSV in .txt; Cytoscape.js JSON or CX in .json. A Pajek
        .clu, .vec, .per or .cls adds a field to the current graph instead
        (readPartition, ...). Compressed files (.gz, .bz2, .xz, .zst, .zip) are unpacked
        first. A SAS transport file (.xpt) is read by makeFromCSV. A zip with an
        __init__.gy is a project: openProject runs it.
        Opening a file in the page (File -> Open, or dropping it) does this.

        Arguments:
            filename  the file to open
            member    for a zip holding several graph files, the one to open
                      (default: the only one)
            directed  true makes the edges of an edge list or table directed
                      (passed to makeFromCSV and the other readers that take
                      it); files that say their direction keep it

        Example: makeFromFile("data.zip", "edges.csv")
        Example: makeFromFile("email-Enron.edges.gz", directed=true)"""
        import inspect

        def open_with(name):
            fn = loader(name)
            if directed is None:
                return fn
            if "directed" not in inspect.signature(fn).parameters:
                raise GuessError(f"directed= is for edge lists and tables; {name} reads the direction from the file")
            return lambda *a: fn(*a, directed=directed)
        name = str(filename)
        if member is None and name.lower().endswith(".zip"):
            from .project import is_project
            if is_project(name):
                return session.system["openProject"][0](name)
        inner = unpack(name, member)
        if inner is not None:
            return loader("makeFromFile")(inner, directed=directed)
        ext = os.path.splitext(name)[1].lower()
        if ext in _BINARY:
            return open_with(_BINARY[ext])(name)
        if ext in _ADDS:                                 # Pajek values: fields for the current graph
            return loader(_ADDS[ext])(name)
        if not os.path.exists(name):
            raise GuessError(f"no file named {name!r}")
        if os.path.isdir(name):
            raise GuessError(f"{name} is a folder; give one of the files in it")
        with open(name, "rb") as fh:
            raw = fh.read(262144)
        if b"\0" in raw[:8192]:                       # not text (a shapefile, an image, ...)
            raise GuessError(f"GUESS can't read {os.path.basename(name)}: it isn't a text file or a graph format GUESS knows"
                             + (" (a shapefile: save its attribute table as CSV)" if ext in (".shp", ".shx", ".dbf") else ""))
        text = raw.decode("utf-8-sig", errors="replace")
        found = detect_format(text, ext)
        if found not in dict(_LOADERS):
            raise GuessError(f"GUESS can't tell what kind of file {name} is")
        if found != ext:
            print(f"{os.path.basename(name)}: reading it as {found[1:].upper()}")
        open_with(dict(_LOADERS)[found])(name)

    # ---- SPARQL ---------------------------------------------------------------
    WIKIDATA = "https://query.wikidata.org/sparql"

    @cmd
    def sparql(query, endpoint=WIKIDATA):
        """Runs a SPARQL query and returns the rows as a list of {variable: value}
        dicts.

        Arguments:
            query     the SPARQL query text
            endpoint  URL of the SPARQL service (default: Wikidata's)"""
        url = f"{endpoint}?{urllib.parse.urlencode({'query': query, 'format': 'json'})}"
        data = json.loads(http(url, headers={"Accept": "application/sparql-results+json"}))
        return [{k: _term(v) for k, v in row.items()} for row in data["results"]["bindings"]]

    @cmd
    def makeFromSPARQL(query, endpoint=WIKIDATA, directed=True):
        """Builds a graph from a SPARQL query whose rows bind ?source and ?target
        (optionally ?sourceLabel / ?targetLabel, used as labels; any other
        variables become edge fields). E.g. a Wikidata query for "influenced by"
        links.

        Arguments:
            query     the SPARQL query text
            endpoint  URL of the SPARQL service (default: Wikidata's)
            directed  true: edges run from ?source to ?target; false: undirected"""
        rows = sparql(query, endpoint)
        if rows and not {"source", "target"} <= set(rows[0]):
            raise GuessError("the query must bind ?source and ?target")
        g.clear()
        extra = sorted({k for r in rows for k in r} - {"source", "target", "sourceLabel", "targetLabel"})
        for k in extra:
            g.addEdgeField(_ident(k), STRING, None)
        for r in rows:
            a = _node(g, r["source"], r.get("sourceLabel"))
            b = _node(g, r["target"], r.get("targetLabel"))
            e = g.addEdge(a, b, bool(directed))
            for k in extra:
                if k in r:
                    setattr(e, _ident(k), str(r[k]))
        _scatter(g)
        session.scene()
        note(f"built {len(g._nodes)} nodes, {len(g._edges)} edges from {len(rows)} rows")

    # ---- NDEx -----------------------------------------------------------------
    @cmd
    def makeFromNDEx(uuid, server="https://www.ndexbio.org"):
        """Opens a public network from the NDEx repository (Cytoscape's network
        commons), with its attributes and layout.

        Arguments:
            uuid    the network's NDEx id
            server  URL of the NDEx server"""
        from . import cyformats
        cx = json.loads(http(f"{server}/v3/networks/{uuid}"))
        net, title = cyformats.cx_net(cx, names="id", directed=True)
        if not net.nodes:
            raise GuessError("no nodes in that network (is it public?)")
        g.clear()
        cyformats.build(g, net, scatter=800)
        session.scene()
        note(f"loaded NDEx network {title or uuid!r}: {len(g._nodes)} nodes, {len(g._edges)} edges")

    @cmd
    def makeFromSTRING(genes, species=9606, score=0.7, add=0, server="https://string-db.org"):
        """Opens the protein interactions among some genes from the STRING database
        (string-db.org). Nodes get `description`, `stringId` and `query` (true for
        the genes you asked for); edges get `score` (also `weight`) and the
        evidence behind it: `experiments`, `databases`, `textmining`,
        `coexpression`, `neighborhood`, `fusion`, `cooccurrence` (each 0..1).
        STRING data are CC BY 4.0: cite it.

        Arguments:
            genes    gene names, a list or one string separated by spaces or
                     commas
            species  NCBI taxon id (9606 human, 10090 mouse, 4932 yeast, 7227 fly,
                     6239 worm, 3702 Arabidopsis, 511145 E. coli)
            score    minimum combined confidence, 0 to 1 (0.4 medium, 0.7 high,
                     0.9 highest)
            add      also bring in this many proteins that interact most with the
                     query
            server   URL of the STRING server

        Example: makeFromSTRING(["TP53", "MDM2", "ATM"])"""
        if isinstance(genes, str):
            genes = [x for x in genes.replace(",", " ").split() if x]
        genes = [str(x) for x in genes]
        if not genes:
            raise GuessError("makeFromSTRING needs some gene names")
        q = urllib.parse.urlencode({"identifiers": "\r".join(genes), "species": int(species),
                                    "limit": 1, "echo_query": 1, "caller_identity": "guess"})
        ids = _tsv(http(f"{server}/api/tsv/get_string_ids?{q}"))
        if not ids:
            raise GuessError(f"STRING knows none of those genes in species {species}")
        asked = {r["stringId"] for r in ids}
        q = urllib.parse.urlencode({"identifiers": "\r".join(asked), "species": int(species),
                                    "required_score": int(round(float(score) * 1000)),
                                    "add_nodes": int(add), "caller_identity": "guess"})
        rows = _tsv(http(f"{server}/api/tsv/network?{q}"))
        g.clear()
        for f, t in (("description", STRING), ("stringId", STRING), ("query", BOOL)):
            g.addNodeField(f, t, None if t != BOOL else False)
        channels = (("experiments", "escore"), ("databases", "dscore"), ("textmining", "tscore"),
                    ("coexpression", "ascore"), ("neighborhood", "nscore"), ("fusion", "fscore"),
                    ("cooccurrence", "pscore"))
        g.addEdgeField("score", DOUBLE, 0.0)
        if "weight" not in g.edge_schema:
            g.addEdgeField("weight", DOUBLE, 1.0)
        for f, _ in channels:
            g.addEdgeField(f, DOUBLE, 0.0)
        nodes = {}

        def node(sid, name, desc=None):
            if sid not in nodes:
                n = g.addNode(_ident(name) if _ident(name) not in g._nodes else _ident(sid))
                n.label = str(name)
                n.stringId = sid
                n.query = sid in asked
                nodes[sid] = n
            if desc:
                nodes[sid].description = desc.split(";")[0][:200]
            return nodes[sid]

        for r in ids:
            node(r["stringId"], r["preferredName"], r.get("annotation"))
        seen = set()
        for r in rows:
            a = node(r["stringId_A"], r["preferredName_A"])
            b = node(r["stringId_B"], r["preferredName_B"])
            key = tuple(sorted((a._id, b._id)))
            if key in seen:
                continue
            seen.add(key)
            e = g.addUndirectedEdge(a, b)
            e.score = e.weight = float(r["score"])
            for f, col in channels:
                e._g.edge_schema[f].set(e, float(r.get(col) or 0))
        _scatter(g)
        session.ns["frLayout"]()
        session.scene()
        print(f"loaded {len(g._nodes)} proteins, {len(g._edges)} interactions from STRING "
              f"(score >= {float(score):g}); data CC BY 4.0, string-db.org")

    @cmd
    def makeFromWikipedia(title, limit=150, lang="en"):
        """Opens a page's link network: the page, the articles it links to, and every
        link among them (directed: linking page -> linked page). Node `hop` is 0
        for the start page and 1 for the others; `indegree` then shows which
        linked articles the neighborhood itself points to most (identifier pages
        such as "Doi (identifier)", linked by citation templates, are left out).
        Wikipedia text is CC BY-SA; the link structure is what's loaded here.

        Arguments:
            title  title of the start page
            limit  most linked articles to include
            lang   language edition, e.g. "en", "de", "fr"

        Example: makeFromWikipedia("Graph drawing")"""
        api = f"https://{lang}.wikipedia.org/w/api.php"

        def links(titles):
            out = {}
            params = {"action": "query", "prop": "links", "titles": "|".join(titles), "plnamespace": 0,
                      "pllimit": "max", "format": "json", "origin": "*", "redirects": 1}
            for _ in range(40):
                data = json.loads(http(f"{api}?{urllib.parse.urlencode(params)}"))
                q = data.get("query", {})
                rename = {r["from"]: r["to"] for r in q.get("redirects", [])}
                for page in q.get("pages", {}).values():
                    if "missing" in page:
                        continue
                    out.setdefault(page["title"], set()).update(l["title"] for l in page.get("links", []))
                if "continue" not in data:
                    break
                params.update(data["continue"])
            return out, rename

        first, rename = links([str(title)])
        if not first:
            raise GuessError(f"no Wikipedia page {title!r} ({lang})")
        root = next(iter(first))
        # citation templates link every article to "Doi (identifier)" etc.: not content
        targets = sorted(t for t in first[root] if not t.endswith("(identifier)"))[: int(limit)]
        found = {root: first[root]}
        for k in range(0, len(targets), 50):
            more, _r = links(targets[k:k + 50])
            found.update(more)
        keep = {root} | set(targets)
        g.clear()
        g.addNodeField("hop", INT, 1)
        names = {}
        for t in [root] + targets:
            n = g.addNode(_ident(t) if _ident(t) not in g._nodes else _ident(t) + "_")
            n.label, n.hop = t, 0 if t == root else 1
            names[t] = n
        count = 0
        for src, dsts in found.items():
            if src not in names:
                continue
            for d in dsts:
                if d in keep and d != src:
                    g.addDirectedEdge(names[src], names[d])
                    count += 1
        _scatter(g)
        session.ns["frLayout"]()
        session.scene()
        print(f"{len(names)} Wikipedia articles around {root!r}, {count} links among them")

    @cmd
    def makeFromOpenAlex(search, limit=200, mode="citations"):
        """Searches OpenAlex (the open catalog of scholarly works, CC0) for works
        with some words in the title, takes the most cited, and opens their
        citation network (citing -> cited) with `title`, `year`, `cites`
        (citations from anywhere), `venue` and `firstauthor`. Ready for
        mainPath(), leidenClusters() and the Text cookbook's recipes.

        Arguments:
            search  words to look for in titles
            limit   how many works to take, most cited first (1 to 1000)
            mode    "citations": the citation network; "authors": a two-mode
                    paper-author network instead (kind = paper or author), ready
                    for project(kind, "author")

        Example: makeFromOpenAlex("graph drawing")"""
        want = max(1, min(int(limit), 1000))
        sel = "id,title,publication_year,cited_by_count,referenced_works,authorships,primary_location"
        works, page = [], 1
        while len(works) < want and page <= 5:
            q = urllib.parse.urlencode({"filter": f"title.search:{search}", "sort": "cited_by_count:desc",
                                        "per-page": min(200, want), "page": page, "select": sel})
            batch = json.loads(http(f"https://api.openalex.org/works?{q}")).get("results", [])
            if not batch:
                break
            works += batch
            page += 1
        works = works[:want]
        if not works:
            raise GuessError(f"no OpenAlex works with {search!r} in the title")
        short = {w["id"]: "W" + w["id"].rsplit("/W", 1)[-1] for w in works}
        g.clear()
        for f, t in (("title", STRING), ("year", INT), ("cites", INT), ("venue", STRING),
                     ("firstauthor", STRING), ("kind", STRING)):
            g.addNodeField(f, t, None)
        for w in works:
            n = g.addNode(short[w["id"]])
            auth = w.get("authorships") or []
            last = auth[0]["author"]["display_name"].split()[-1] if auth else "?"
            n.title = re.sub(r"<[^>]+>", "", w.get("title") or "")[:200]
            n.year, n.cites = int(w.get("publication_year") or 0), int(w.get("cited_by_count") or 0)
            n.venue = (((w.get("primary_location") or {}).get("source") or {}).get("display_name") or "")[:120]
            n.firstauthor, n.kind = last, "paper"
            n.label = f"{last} {n.year}"
        links = 0
        if mode == "authors":
            people = {}
            for w in works:
                for a in (w.get("authorships") or [])[:25]:
                    who = a["author"]["display_name"]
                    if who not in people:
                        p = g.addNode(_ident(who) if _ident(who) not in g._nodes else _ident(who) + "_a")
                        p.label, p.kind = who, "author"
                        people[who] = p
                    g.addUndirectedEdge(short[w["id"]], people[who])
                    links += 1
        else:
            for w in works:
                for r in w.get("referenced_works") or []:
                    if r in short and r != w["id"]:
                        g.addDirectedEdge(short[w["id"]], short[r])
                        links += 1
        _scatter(g)
        session.ns["frLayout"]()
        session.scene()
        what = "authorships" if mode == "authors" else "citations among them"
        print(f"{len(works)} works matching {search!r} (most cited first), {links} {what}; OpenAlex, CC0")

    # ---- Neo4j ------------------------------------------------------------------
    @cmd
    def neo4jLogin(url="http://localhost:7474", user="neo4j"):
        """Asks for the password of a Neo4j server once, so makeFromCypher and
        writeToNeo4j there need no user or password in the script. The password
        stays in this window's memory: it is never shown, kept in history,
        autosaved or saved with the session. Run it in a cell of its own, before
        the commands that use it.

        Arguments:
            url   address of the Neo4j server
            user  user name

        Example: neo4jLogin("http://localhost:7474", "neo4j")"""
        if _LOGINS.get(url.rstrip("/"), (None,))[0] == user:
            note(f"already logged in to {url} as {user}")
            return
        session.emit({"type": "neo4jLogin", "url": url.rstrip("/"), "user": str(user)})

    @cmd
    def makeFromCypher(query, url="http://localhost:7474", user=None, password=None, database="neo4j",
                       key=None, merge=False):
        """Runs a Cypher query on a Neo4j server and builds the graph from the
        nodes, relationships and paths it returns (properties become fields;
        kind holds the labels, neo4j_id the id writeToNeo4j matches by). A query
        that returns only values, such as RETURN n.name AS name, n.score AS
        score, adds them as fields to the nodes of the current graph instead,
        matched by key. Uses Neo4j 5's Query API (/db/<db>/query/v2, as on Aura)
        and falls back to the older transactional API (tx/commit).

        Arguments:
            query     the Cypher query text
            url       address of the Neo4j server
            user      user name (default: the one neo4jLogin gave, else no login)
            password  password for user (default: neo4jLogin's; it is blanked
                      out wherever the code is shown or kept)
            database  name of the database to query
            key       for a query returning values: the column that names the
                      node, matched to the node field of that name (default:
                      the first column)
            merge     true adds the nodes and relationships to the current
                      graph instead of replacing it

        Example: makeFromCypher("MATCH p=()-->() RETURN p LIMIT 200")"""
        fields, rows, nodes, rels = _cypher(url, query, user, password, database)
        if rows and not nodes and not rels:
            return _cypher_table(fields, rows, key)
        if not merge:
            g.clear()
        index = {}
        for nid, nrec in nodes.items():
            n = g._nodes.get(_neo4j_name(nid)) or g.addNode(_neo4j_name(nid))
            props = nrec.get("properties") or {}
            n.label = str(props.get("name") or props.get("title") or (nrec.get("labels") or ["node"])[0])
            g.addNodeField("neo4j_id", STRING, None)
            n.neo4j_id = nid
            if nrec.get("labels"):
                g.addNodeField("kind", STRING, None)
                n.kind = ":".join(nrec["labels"])
            for k, val in props.items():
                _set(n, _own(g.node_schema, k), val, create=g.addNodeField)
            index[nid] = n
        f = g.edge_schema.get("neo4j_id")
        seen = {f.get(e) for e in g._edges_list()} if f is not None else set()
        for rid, r in rels.items():
            if rid in seen or r["start"] not in index or r["end"] not in index:
                continue
            e = g.addEdge(index[r["start"]], index[r["end"]], True)
            g.addEdgeField("type", STRING, None)
            g.addEdgeField("neo4j_id", STRING, None)
            e.type, e.neo4j_id = r.get("type"), rid
            for k, val in (r.get("properties") or {}).items():
                _set(e, _own(g.edge_schema, k), val, create=g.addEdgeField)
        if not merge:
            _scatter(g)
        else:
            for n in index.values():
                if n.x == 0 and n.y == 0:
                    n.x, n.y = scatter_position(n._name)
        session.scene()
        note(f"{'added' if merge else 'loaded'} {len(nodes)} nodes, {len(rels)} relationships from Neo4j")

    def _cypher_table(fields, rows, key):
        key = fields[0] if key is None else str(getattr(key, "name", key))
        if key not in fields:
            raise GuessError(f"makeFromCypher: the query returns no column {key!r} (it returns {', '.join(fields)})")
        f = g.node_schema.get(_own(g.node_schema, key))
        if f is None:
            raise GuessError(f"makeFromCypher: no node field {_own(g.node_schema, key)!r} to match the {key!r} column against")
        by = {}
        for n in g._nodes_list():
            by.setdefault(str(f.get(n)), n)
        hit = 0
        for row in rows:
            n = by.get(str(row[fields.index(key)]))
            if n is None:
                continue
            hit += 1
            for col, val in zip(fields, row):
                if col != key:
                    _set(n, _own(g.node_schema, col), val, create=g.addNodeField)
        note(f"{hit} of {len(rows)} rows matched a node by {key}; fields {', '.join(c for c in fields if c != key)}")

    @cmd
    def writeToNeo4j(fields, url="http://localhost:7474", database="neo4j", key="neo4j_id", user=None, password=None):
        """Writes node fields back to Neo4j as properties of the same nodes (as
        GDS's write mode does). Nodes are matched by the Neo4j id makeFromCypher
        kept, or by a property; only those properties of those nodes change.
        Nodes without a match, and empty values, are skipped. Returns how many
        Neo4j nodes were written.

        Arguments:
            fields    a node field or a list of them, e.g. [pagerank, louvain]
            url       address of the Neo4j server
            database  name of the database
            key       neo4j_id (the default) matches the nodes makeFromCypher
                      loaded; another node field matches the Neo4j property of
                      the same name (name_ matches name)
            user      user name (default: neo4jLogin's)
            password  password for user (default: neo4jLogin's; blanked out
                      wherever the code is shown or kept)

        Example: writeToNeo4j([pagerank, louvain])"""
        names = [str(getattr(x, "name", x)) for x in (fields if isinstance(fields, (list, tuple)) else [fields])]
        if not names or any(x not in g.node_schema for x in names):
            raise GuessError("writeToNeo4j: fields should be node fields, e.g. [pagerank]")
        fs = [g.node_schema[x] for x in names]
        kf = g.node_schema.get(str(getattr(key, "name", key)))
        if kf is None:
            raise GuessError(f"writeToNeo4j: no node field {key!r} (makeFromCypher keeps neo4j_id)")
        prop = kf.name[:-1] if kf.name.endswith("_") and _own(g.node_schema, kf.name[:-1]) == kf.name else kf.name
        rows = []
        for n in g._nodes_list():
            k = kf.get(n)
            props = {f.name: _plain(f.get(n)) for f in fs if f.get(n) is not None}
            if k is not None and props:
                rows.append({"k": _plain(k), "p": props})
        # shortcut: elementId() is Neo4j 5's; Neo4j 4 would need id(n) and integer ids
        match = "elementId(n) = r.k" if kf.name == "neo4j_id" else "n[$prop] = r.k"
        q = f"UNWIND $rows AS r MATCH (n) WHERE {match} SET n += r.p RETURN count(n) AS written"
        written = 0
        for i in range(0, len(rows), 1000):
            _f, out, _n, _r = _cypher(url, q, user, password, database, {"rows": rows[i:i + 1000], "prop": prop})
            written += int(out[0][0]) if out else 0
        note(f"wrote {', '.join(names)} to {written} Neo4j nodes ({len(rows)} sent)")
        return written

    # ---- Mathematics Genealogy Project ------------------------------------------
    @cmd
    def makeFromMathGenealogy(ids, advisors=True, descendants=False):
        """Opens an academic family tree from the Mathematics Genealogy Project
        (mathgenealogy.org), fetched through Geneagrapher's server: an edge runs
        from each advisor to each student. Nodes are named by MGP id (label:
        the person's name) and carry mgp_id, institution, year (of the degree;
        empty when unknown) and start (true for the ids you asked for). In the
        browser the answer arrives after the cell ends (it can take a minute
        for large trees), so run it in a cell of its own. The graph replaces
        the current one and is laid out in layers, oldest at the top.

        Arguments:
            ids          an MGP id (the number in a mathgenealogy.org URL), a
                         list of them, or a JSON file saved by geneagrapher
                         -f json (loads without the network)
            advisors     true follows advisors back from the ids
            descendants  true follows students forward from the ids (can be
                         thousands of people)

        Example: makeFromMathGenealogy(18231)"""
        if isinstance(ids, str) and not ids.strip().isdigit():
            with open(ids, encoding="utf-8-sig") as fh:
                data = json.load(fh)
            # geneagrapher -f json saves the payload; a saved backend reply has it inside
            return genealogy_graph(session, genealogy_reply(data) if isinstance(data, dict) and "kind" in data else data)
        try:
            ids = [int(i) for i in (ids if isinstance(ids, (list, tuple)) else [ids])]
        except (TypeError, ValueError):
            raise GuessError("makeFromMathGenealogy: ids should be MGP ids (numbers), or a geneagrapher JSON file") from None
        if not ids:
            raise GuessError("makeFromMathGenealogy: give at least one MGP id")
        request = {"kind": "build-graph", "options": {"reportingCallback": True},
                   "startNodes": [{"recordId": i, "getAdvisors": bool(advisors),
                                   "getDescendants": bool(descendants)} for i in ids]}
        if sys.platform == "emscripten":      # the page opens the websocket; genealogy_loaded gets the reply
            session.emit({"type": "genealogy", "url": GENEALOGY_URL, "request": request})
            print("asking the Mathematics Genealogy Project (via Geneagrapher); the graph opens when it answers")
            return
        genealogy_graph(session, _genealogy_fetch(request))

    @cmd
    def graphql(query, endpoint, token=None, headers=None, variables=None):
        """Runs a GraphQL query and returns its data as Python dicts and lists.

        Arguments:
            query      the GraphQL query text
            endpoint   URL of the GraphQL service
            token      sent as a Bearer token (default: none)
            headers    a dict of extra HTTP headers
            variables  a dict of values for the query's variables"""
        h = {"Content-Type": "application/json", "Accept": "application/json", **(headers or {})}
        if token:
            h["Authorization"] = f"Bearer {token}"
        res = json.loads(http(endpoint, "POST", json.dumps({"query": query, "variables": variables or {}}), h))
        if res.get("errors") and not res.get("data"):
            raise GuessError(res["errors"][0].get("message", "GraphQL error"))
        return res.get("data") or {}

    @cmd
    def makeFromGraphQL(query, endpoint, token=None, headers=None, variables=None):
        """Builds a graph from a GraphQL answer: every object with an id is a node,
        its plain values are fields, and an object or list inside it is an edge
        (field: the GraphQL field's name). Ask for id (and __typename, which
        becomes kind) on everything you want as a node. An object without an id
        adds its values to the node above it, unless it wraps one object with an
        id (edges { role node }): then its values go on that edge.

        Arguments:
            query      the GraphQL query text
            endpoint   URL of the GraphQL service
            token      sent as a Bearer token (default: none)
            headers    a dict of extra HTTP headers
            variables  a dict of values for the query's variables"""
        data = graphql(query, endpoint, token, headers, variables)
        g.clear()
        made, seen = {}, {}
        builtin = set(g.node_schema) | {"name"}     # GUESS's own fields (x, size, color…): a same-named value gets a _ suffix

        def node(obj):
            key = f"{obj.get('__typename', '')}:{obj['id']}"
            if key not in made:
                n = made[key] = g.addNode(f"q{len(made) + 1}")
                for k in ("nameWithOwner", "name", "login", "username", "title", "label", "symbol", "approvedSymbol"):
                    v = obj.get(k)
                    if isinstance(v, dict):         # AniList: name { full }, title { romaji }
                        v = next((x for x in v.values() if isinstance(x, str) and x), None)
                    if v not in (None, ""):
                        n.label = str(v)
                        break
                else:
                    n.label = str(obj["id"])
                if obj.get("__typename"):
                    _set(n, "kind", obj["__typename"], create=g.addNodeField)
            return made[key]

        def nested(v):
            return any(isinstance(x, dict) for x in (v if isinstance(v, list) else [v]))

        def walk(value, parent, field, prefix=""):
            if isinstance(value, list):
                for v in value:
                    walk(v, parent, field, prefix)
                return
            if not isinstance(value, dict):
                return
            if "id" in value:
                n = node(value)
                if parent is not None and (parent, n, field) not in seen:
                    seen[(parent, n, field)] = e = g.addEdge(parent, n, True)
                    _set(e, "field", field, create=g.addEdgeField)
                parent, prefix, own = n, "", True
            else:
                own = False
                inner = [k for k, v in value.items() if isinstance(v, dict) and "id" in v]
                if parent is not None and len(inner) == 1:
                    # a link object (Relay edges { role node }, rows { score disease }): its values describe the edge
                    target = value[inner[0]]
                    walk(target, parent, field)
                    e, n = seen.get((parent, node(target), field)), node(target)
                    for k, v in value.items():
                        if k == inner[0] or k == "__typename":
                            continue
                        if nested(v):
                            walk(v, n, k)
                        elif e is not None:
                            _set(e, _ident(k), v, create=g.addEdgeField)
                    return
                if field and parent is not None:
                    prefix = f"{prefix}{field}_"      # an object without an id: its values go on the node above
            for k, v in value.items():
                if k in ("id", "__typename", "pageInfo"):
                    continue
                if nested(v):
                    # inside a wrapper without an id (a connection, a page), children keep the wrapper's field name
                    walk(v, parent, k if own or parent is None else field, prefix)
                elif parent is not None and (own or prefix):
                    f = _ident(prefix + k)
                    _set(parent, f + "_" if f in builtin else f, v, create=g.addNodeField)

        walk(data, None, None)
        if not made:
            raise GuessError("no objects with an id in the answer: ask for id on the things you want as nodes")
        _scatter(g)
        session.scene()
        note(f"loaded {len(g._nodes)} nodes, {len(g._edges)} edges from GraphQL")

    @cmd
    def makeFromGraphQLSchema(endpoint, token=None, headers=None):
        """Maps a GraphQL service: each object, interface, union, enum or input type
        is a node, and each field whose type is another of them is an edge (field:
        the field's name; many: whether it holds many). A guide to what
        makeFromGraphQL can ask for.

        Arguments:
            endpoint  URL of the GraphQL service
            token     sent as a Bearer token (default: none)
            headers   a dict of extra HTTP headers"""
        ref = "name kind ofType { name kind ofType { name kind ofType { name kind ofType { name kind } } } }"
        full = ("{ __schema { types { name kind description fields { name type { %s } } "
                "inputFields { name type { %s } } possibleTypes { name } } } }" % (ref, ref))
        try:
            data = graphql(full, endpoint, token, headers)
        except (GuessError, OSError):
            # some servers cap query depth: without ofType, list and required fields (named null) drop out
            data = graphql(full.replace(ref, "name kind"), endpoint, token, headers)
            print("note: the server refused the full schema query; fields that are lists or required are missing")
        types = [t for t in data["__schema"]["types"] if not t["name"].startswith("__") and t["kind"] != "SCALAR"]
        g.clear()
        for f in ("kind", "description"):
            g.addNodeField(f, STRING, None)
        g.addNodeField("fields", INT, 0)
        g.addEdgeField("field", STRING, None)
        g.addEdgeField("many", BOOL, False)
        made = {}
        for t in types:
            n = made[t["name"]] = g.addNode(_ident(t["name"]))
            n.label, n.kind, n.description = t["name"], t["kind"], t.get("description") or ""
            n.fields = len(t.get("fields") or t.get("inputFields") or [])
        for t in types:
            for f in (t.get("fields") or []) + (t.get("inputFields") or []):
                r, many = f["type"], False
                while r.get("ofType"):
                    many = many or r["kind"] == "LIST"
                    r = r["ofType"]
                if r.get("name") in made:
                    e = g.addEdge(made[t["name"]], made[r["name"]], True)
                    e.field, e.many = f["name"], many
            for p in t.get("possibleTypes") or []:
                if p["name"] in made:
                    e = g.addEdge(made[t["name"]], made[p["name"]], True)
                    e.field = "possibleType"
        _scatter(g)
        session.scene()
        note(f"loaded {len(made)} types, {len(g._edges)} links from the GraphQL schema")

    # ---- extra packages ------------------------------------------------------
    @cmd
    def installPackage(name):
        """Installs a Python package into this session (pure-Python wheels from PyPI,
        or Pyodide's own packages such as scipy), in the background; a note
        appears when it's ready to import.

        Arguments:
            name  the package's name, e.g. scipy"""
        session.emit({"type": "install", "name": str(name)})
        print(f"installing {name}…")


def _term(v):
    t, val = v.get("type"), v.get("value")
    if t == "literal" and v.get("datatype", "").endswith(("#integer", "#int", "#long")):
        try:
            return int(val)
        except ValueError:
            return val
    if t == "literal" and v.get("datatype", "").endswith(("#double", "#decimal", "#float")):
        try:
            return float(val)
        except ValueError:
            return val
    return val


_LOGINS = {}       # Neo4j url -> (user, password) from neo4jLogin: this window's memory only
_QUERY_API = {}    # Neo4j url -> False once its Query API answered 404 (older servers): tx/commit then


def remember_login(url, user, password):
    """neo4jLogin's answer, from the page."""
    _LOGINS[str(url).rstrip("/")] = (str(user), str(password))


GENEALOGY_URL = "wss://ggrphr.davidalber.net"     # David Alber's Geneagrapher backend (it crawls mathgenealogy.org politely)


def genealogy_reply(reply):
    """The graph payload of a Geneagrapher backend reply ({"kind": "graph", ...})."""
    if not isinstance(reply, dict) or reply.get("kind") != "graph":
        raise GuessError(f"makeFromMathGenealogy: the Geneagrapher server failed: {json.dumps(reply)[:200]}")
    return reply.get("payload")


def _genealogy_fetch(request):
    """Outside the browser: ask the backend over a websocket and wait for the graph."""
    try:
        from websockets.exceptions import WebSocketException
        from websockets.sync.client import connect
    except ImportError:
        raise GuessError("makeFromMathGenealogy: fetching needs the websockets package (pip install websockets); "
                         "or load a file saved by geneagrapher -f json: makeFromMathGenealogy(\"tree.json\")") from None
    try:
        from .extensions import GUESS_VERSION
        # the backend's author asks clients to name themselves (github.com/davidalber/geneagrapher/issues/38)
        agent = (f"Python/{platform.python_version()} GUESS/{'.'.join(map(str, GUESS_VERSION))} "
                 "(+https://cond.org/guess)")
        with connect(GENEALOGY_URL, open_timeout=20, user_agent_header=agent) as ws:
            ws.send(json.dumps(request))
            while True:
                reply = json.loads(ws.recv(timeout=600))
                if reply.get("kind") != "progress":
                    return genealogy_reply(reply)
    except (OSError, TimeoutError, WebSocketException) as e:
        raise GuessError(f"makeFromMathGenealogy: the Geneagrapher server is unavailable ({e})") from None


def genealogy_graph(session, payload):
    """Build the graph from Geneagrapher's {start_nodes, nodes, status} (its JSON output)."""
    nodes = payload.get("nodes") if isinstance(payload, dict) else None
    if not isinstance(nodes, dict):
        raise GuessError("makeFromMathGenealogy: not Geneagrapher JSON (expected start_nodes, nodes and status)")
    nodes = {str(k): r for k, r in nodes.items()}
    starts = {str(i) for i in payload.get("start_nodes") or []}
    missing = sorted(starts - set(nodes))
    if missing:
        raise GuessError(f"makeFromMathGenealogy: no Mathematics Genealogy Project record {', '.join(missing)}")
    g = session.graph
    g.clear()
    for name, t, default in (("mgp_id", INT, None), ("institution", STRING, None), ("year", INT, None),
                             ("start", BOOL, False)):
        g.addNodeField(name, t, default)
    for k, r in nodes.items():
        n = g.addNode(k)
        n.label = r.get("name") or k
        n.mgp_id, n.institution, n.year, n.start = int(k), r.get("institution") or None, r.get("year"), k in starts
    links = {(str(a), k) for k, r in nodes.items() for a in r.get("advisors") or [] if str(a) in nodes}
    links |= {(k, str(d)) for k, r in nodes.items() for d in r.get("descendants") or [] if str(d) in nodes}
    for a, b in sorted(links):
        g.addDirectedEdge(g._nodes[a], g._nodes[b])
    _scatter(g)
    if links:
        session.ns["sugiyamaLayout"]()
    session.scene()
    truncated = payload.get("status") == "truncated"
    print(f"{len(nodes)} people, {len(links)} advisor links{' (truncated)' if truncated else ''}; "
          "data: Mathematics Genealogy Project via Geneagrapher")
    if truncated:
        print("warning: the tree is truncated (Geneagrapher stops large requests): ask for fewer ids or no descendants")


def genealogy_loaded(session, text):
    """The page's websocket got the backend's reply (makeFromMathGenealogy in the browser):
    build the graph between commands, as streamFrom's events are (no undo step), and
    save the tree so makeFromMathGenealogy(file) loads it again without the network."""
    from .session import _Writer
    old, sys.stdout = sys.stdout, _Writer(session)
    g = session.graph
    saved, g.journal = g.journal, None
    try:
        payload = genealogy_reply(json.loads(text))
        genealogy_graph(session, payload)
        name = "mgp-" + "-".join(str(i) for i in payload.get("start_nodes") or []) + ".json"
        with open(name, "w", encoding="utf-8") as fh:
            json.dump(payload, fh)
        print(f"saved as {name}: makeFromMathGenealogy({name!r}) opens it again offline")
    except GuessError as e:
        session.emit({"type": "error", "text": str(e)})
    finally:
        g.journal = saved
        sys.stdout = old
        session.flush()


def _plain(v):
    return v if v is None or isinstance(v, (bool, int, float, str)) else str(v)


def _own(schema, k):
    """The field a Neo4j property goes in: name_ for name, as GUESS's own fields keep theirs."""
    f = _ident(k)
    return f + "_" if f in schema and schema[f].builtin else f


def _neo4j_name(nid):
    """n12 for a node whose id is 12 or whose elementId ends in :12."""
    return "n" + str(nid).rsplit(":", 1)[-1]


def _cypher(url, query, user, password, database, params=None):
    """Run one Cypher statement: (columns, rows, {node id: node}, {rel id: rel}).
    Nodes are {labels, properties}; relationships {type, start, end, properties};
    ids are elementIds where the server gives them (Neo4j 5)."""
    base = str(url).rstrip("/")
    if password is None and base in _LOGINS and user in (None, _LOGINS[base][0]):
        user, password = _LOGINS[base]
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if user is not None:
        headers["Authorization"] = "Basic " + base64.b64encode(f"{user}:{password or ''}".encode()).decode()
    nodes, rels = {}, {}
    if _QUERY_API.get(base, True):
        try:
            res = json.loads(http(f"{base}/db/{database}/query/v2", "POST",
                                  json.dumps({"statement": query, "parameters": params or {}}), headers))
        except GuessError as e:
            if "HTTP 401" in str(e):
                raise GuessError(f"Neo4j at {base} wants a login: neo4jLogin({base!r}, \"neo4j\") asks for the password") from None
            if "HTTP 404" not in str(e):
                raise
            _QUERY_API[base] = False
        else:
            if res.get("errors"):
                raise GuessError(res["errors"][0].get("message", "Cypher error"))
            data = res.get("data") or {}

            def walk(v):           # nodes and relationships anywhere in a value (paths are lists of them)
                if isinstance(v, list):
                    for x in v:
                        walk(x)
                elif isinstance(v, dict) and "elementId" in v:
                    if "startNodeElementId" in v:
                        rels[v["elementId"]] = {"type": v.get("type"), "start": v["startNodeElementId"],
                                                "end": v["endNodeElementId"], "properties": v.get("properties")}
                    else:
                        nodes[v["elementId"]] = {"labels": v.get("labels"), "properties": v.get("properties")}
                elif isinstance(v, dict):    # a map, or a path given as {nodes, relationships}
                    for x in v.values():
                        walk(x)
            rows = data.get("values") or []
            walk(rows)
            return data.get("fields") or [], rows, nodes, rels
    body = json.dumps({"statements": [{"statement": query, "parameters": params or {},
                                       "resultDataContents": ["row", "graph"]}]})
    res = json.loads(http(f"{base}/db/{database}/tx/commit", "POST", body, headers))
    if res.get("errors"):
        raise GuessError(res["errors"][0].get("message", "Cypher error"))
    fields, rows = [], []
    for result in res.get("results", []):
        fields = result.get("columns") or fields
        for row in result.get("data", []):
            rows.append(row.get("row") or [])
            graph = row.get("graph") or {}
            for n in graph.get("nodes", []):
                nodes[n.get("elementId") or str(n["id"])] = n
            for r in graph.get("relationships", []):
                rels[r.get("elementId") or str(r["id"])] = {
                    "type": r.get("type"), "properties": r.get("properties"),
                    "start": r.get("startNodeElementId") or str(r["startNode"]),
                    "end": r.get("endNodeElementId") or str(r["endNode"])}
    return fields, rows, nodes, rels


def _tsv(text):
    import csv
    import io
    return list(csv.DictReader(io.StringIO(text), delimiter="\t"))


def _ident(s):
    import re
    s = re.sub(r"\W", "_", str(s)) or "attr"
    return "_" + s if s[0].isdigit() else s


def _node(g, uri, label=None):
    key = str(uri).rsplit("/", 1)[-1] or str(uri)
    n = g._nodes.get(key) or g.addNode(key)
    if label:
        n.label = str(label)
    return n


def _set(elem, name, value, create=None):
    if isinstance(value, (list, dict)):
        value = json.dumps(value)
    schema = elem._g.node_schema if create is None or create.__name__ == "addNodeField" else elem._g.edge_schema
    if create is not None and name not in schema:
        t = INT if isinstance(value, int) and not isinstance(value, bool) else DOUBLE if isinstance(value, float) else STRING
        create(name, t, None)
    try:
        setattr(elem, name, value)
    except Exception:  # noqa: BLE001 - skip values that don't fit the field
        pass


def _scatter(g):
    for n in g._nodes_list():
        n.x, n.y = scatter_position(n._name)
