"""statnet's example datasets (R's data(faux.mesa.high)), fetched on request from the
statnet packages' GitHub repositories and kept for later: GUESS ships none of them.

Each file is pinned to a commit and checked against its sha256, so a changed or
damaged file is refused rather than loaded."""
import base64
import hashlib
import os

from .model import GuessError

RAW = "https://raw.githubusercontent.com/{repo}/{commit}/data/{file}"
REPOS = {"RSiena": "stocnet/rsiena"}        # packages outside github.com/statnet

# package -> (commit, {file: (sha256, [the R objects in it])}); a package's order is the
# order a name found in two packages (newcomb) is looked up in.
# shortcut: commits pinned on 2026-12-25; bump a commit and its files' sha256 to pick up fixes upstream.
PACKAGES = {
    "ergm": ("0b19ae29f7a10ffc0abeb4ad837a8bba4315f066", {
        "cohab.RData": ("fd6ea373c6964a77032ecc529395ceafec372f0c35141b71103339518170b299", ["cohab_PopWts", "cohab_MixMat"]),
        "ecoli.RData": ("6c8f78d031a7769d4d8790442bdaa99487671906fbb3b8e51c76a012b196a4d4", ["ecoli1", "ecoli2"]),
        "faux.desert.high.RData": ("e930090ec3e4d6822808e6732d4b02401b92426ee9c13f3d9304c7432867dac1", ["faux.desert.high"]),
        "faux.dixon.high.RData": ("799395a0e0f4f908df6eac7cb081f40844bc1b4e7a24cfa6821ad6c24032b778", ["faux.dixon.high"]),
        "faux.magnolia.high.RData": ("a97839898493e5d88b474fc0be0a6e03e2fb9d3a7730e6608e7737ffe134e127", ["faux.magnolia.high"]),
        "faux.mesa.high.RData": ("7057b11cd8f1731ddef3e98c133e29e97c811037142b3543867e3ed6b7474c48", ["faux.mesa.high"]),
        "florentine.RData": ("38de71d36fcc5491e281c87382fa1ab0700c67a59c2ecd96fac0caa69e542d64", ["flomarriage", "flobusiness"]),
        "g4.RData": ("80936ba82067b40cd58f1e2ee6d1539eb01c82e464d48f7be253be46229aca1b", ["g4"]),
        "kapferer.RData": ("8aab212932b1a2894aae08f5deb613bf6c19ab1ee4d6c3c8a02a5749e0da0d68", ["kapferer", "kapferer2"]),
        "molecule.RData": ("b6a7c5f375030c56b30b4e1d0cc2f962eba074158cca16ce4e3723c7ebfbb513", ["molecule"]),
        "samplk.RData": ("12103eaf5615b2ea1cf604b4d53d918456526f0e131c602276af7b53da6f4a6d",
                         ["samplk1", "samplk2", "samplk3", "sampdlk1", "sampdlk2", "sampdlk3"]),
        "sampson.RData": ("acf2c01e38c2cca0b930a34aaac024f194d8021ff51e30a0abaf1ded3133bc4f", ["samplike"]),
    }),
    "ergm.count": ("67ac7135f60d78c75e9a72dcac3c8e255261db3f", {
        "zach.RData": ("2075362925996412fdd7173001642d57669d05feab27d254ce34772344f03478", ["zach"]),
    }),
    "ergm.multi": ("f7bfb2507280ba69ef46b948590768f14c63d83e", {
        "Goeyvaerts.rda": ("8f6d46a34a8963ec79f507d0094c8c54a003b2a4c8a1dd1128a76887acad93c6", ["Goeyvaerts"]),
        "Lazega.rda": ("3cc9a5d259bccfceb2fdbdefce74de87a0896dbb715297f6f22c335d78f91cd7", ["Lazega"]),
    }),
    "networkDynamic": ("3856a71b47fb31407d630d456bf37119cefac77d", {
        "McFarland_cls33_10_16_96.rda": ("9b852f99345ca4f7effb008100cfca73c71e594d49a88679dea32f250132890c", ["cls33_10_16_96"]),
        "nd_test_nets.rda": ("e829aaf29ce2805b2babd5bdec935a04400496234eb2d61f5cc92be1f35be4e3", ["nd_test_nets"]),
        "newcomb.RData": ("b58cf6f93ddf4957fe1656c8c3857f2d4b8255cdca4dbe06adfb2733fe2ddd92", ["newcomb", "newcomb.rank"]),
        "windsurferPanels.rda": ("0141dc706d6b3c4cec5ded267a12856b32edbbd2996af7a75a158796061287d4", ["beach"]),
        "windsurfers.rda": ("f78d1f9c77c90ed4d9600653b49a9f579f2b11d87f17e2a6cf5f5e397b50c472", ["windsurfers"]),
    }),
    "tsna": ("9e4f47c23100b696ec3e4887c4521ec69556817f", {
        "moodyContactSim.rda": ("04ffe2976609fbc24df485dca03dad2ad17d8dfa927781c13c1dd641ef9438ba", ["moodyContactSim"]),
    }),
    "latentnet": ("90429ebda876f25c2f79d1d97202be3342bb2212", {
        "davis.RData": ("7d101974f15829e3885da9b3d2e8d32fb9fc79e300c7cc9f969ec65b1d618215", ["davis"]),
        "tribes.RData": ("cc729635cfd376065d0cdaff439d159cd863996c1eed583dc939350730801b08", ["tribes"]),
    }),
    "ergm.rank": ("5466e9abaffe01648831484c946ff8ced2c4a18d", {
        "newcomb.RData": ("ad60a8e5b7fedf654586eb9496b2494af79592851540ca2ea9d65678582eb3f8", ["newcomb"]),
    }),
    "RSiena": ("1ce44728a0f997048cbeb32cbc1cef65b2a62446", {      # adjacency matrices; s50a, s50s: 50 x 3 tables
        "RSiena.rda": ("2ffc6dc8d8166560032340f2b648d9c1dbd1496c5d49768a5c02aa87f31f8fdc",
                       ["s501", "s502", "s503", "s50a", "s50s", "tmp3", "tmp4", "N3401", "HN3401", "N3403",
                        "HN3403", "N3404", "HN3404", "N3406", "HN3406"]),
    }),
}


def names():
    """Every dataset's name, each once, in the table's order."""
    return list(dict.fromkeys(o for _c, files in PACKAGES.values() for _s, objs in files.values() for o in objs))


def find(name, package=None):
    """(package, file) holding the dataset `name`."""
    hits = [(pkg, f) for pkg, (_c, files) in PACKAGES.items() if package in (None, pkg)
            for f, (_s, objs) in files.items() if name in objs]
    if not hits:
        where = f" in {package}" if package else ""
        if package and package not in PACKAGES:
            raise GuessError(f"no statnet package {package!r} here; there are {', '.join(PACKAGES)}")
        raise GuessError(f"no statnet dataset {name!r}{where}; there are {', '.join(names())}")
    return hits[0]


def _cache_path(pkg, file):
    """Where a downloaded file is kept: in the browser upload/ (kept in IndexedDB as
    uploads are), else (Python, the desktop app) ~/.guess/statnet."""
    from . import hostfs
    from .sandbox import IN_BROWSER
    if IN_BROWSER and not hostfs._base:
        return f"upload/statnet-{pkg}-{file}"
    return os.path.join(os.path.expanduser("~/.guess/statnet"), f"{pkg}-{file}")


def _read(path):
    try:
        with open(path, "rb") as fh:
            return fh.read()
    except OSError:
        return None


def fetch(session, name, package=None, refresh=False):
    """The cached file holding the dataset (downloaded first if it isn't kept yet, or is
    stale, or refresh): (path, package, url, came from cache)."""
    from .connectors import http
    pkg, file = find(name, package)
    commit, files = PACKAGES[pkg]
    sha = files[file][0]
    url = RAW.format(repo=REPOS.get(pkg, f"statnet/{pkg}"), commit=commit, file=file)
    path = _cache_path(pkg, file)
    data = None if refresh else _read(path)
    if data is not None and hashlib.sha256(data).hexdigest() == sha:
        return path, pkg, url, True
    data = http(url, binary=True)
    if hashlib.sha256(data).hexdigest() != sha:
        raise GuessError(f"{url} isn't the file GUESS expects (its sha256 differs): not loaded. "
                         "The repository may have changed it; please report this")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(data)
    if path.startswith("upload/"):
        # the page keeps it in IndexedDB, as an upload (web/src/main.ts, keepFile)
        session.emit({"type": "keepFile", "name": path, "b64": base64.b64encode(data).decode()})
    return path, pkg, url, False
